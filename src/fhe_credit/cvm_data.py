"""Aquisição e inventário estrutural dos dados públicos de companhias abertas da CVM.

Este módulo não interpreta indicadores financeiros nem cria uma variável-alvo.  Ele preserva
os arquivos publicados pela CVM, registrando proveniência suficiente para uma auditoria local.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import re
import shutil
import sys
import time
import zipfile
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

BASE_URL = "https://dados.cvm.gov.br/dados/CIA_ABERTA"
CADASTRO_URL = f"{BASE_URL}/CAD/DADOS/cad_cia_aberta.csv"
DATASET_URLS = {
    "DFP": f"{BASE_URL}/DOC/DFP/DADOS",
    "ITR": f"{BASE_URL}/DOC/ITR/DADOS",
}
DICTIONARY_URLS = {
    "DFP": f"{BASE_URL}/DOC/DFP/META/meta_dfp_cia_aberta_txt.zip",
    "ITR": f"{BASE_URL}/DOC/ITR/META/meta_itr_cia_aberta_txt.zip",
    "CADASTRO": f"{BASE_URL}/CAD/META/meta_cad_cia_aberta.txt",
}
USER_AGENT = "fhe-credit-decision-research/1.0 (reproducible academic download)"


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def is_valid_zip(path: Path) -> bool:
    try:
        with zipfile.ZipFile(path) as archive:
            return archive.testzip() is None and bool(archive.namelist())
    except (OSError, zipfile.BadZipFile):
        return False


def is_valid_file(path: Path) -> bool:
    if not path.is_file() or path.stat().st_size == 0:
        return False
    return is_valid_zip(path) if path.suffix.lower() == ".zip" else True


def parse_years(value: str, minimum: int, maximum: int) -> list[int]:
    """Parseia ``2011:2014,2018`` e rejeita anos fora do intervalo oficial."""
    years: set[int] = set()
    for part in value.split(","):
        bounds = [item.strip() for item in part.split(":")]
        try:
            if len(bounds) == 1:
                years.add(int(bounds[0]))
            elif len(bounds) == 2:
                start, end = map(int, bounds)
                if start > end:
                    raise ValueError("intervalo decrescente")
                years.update(range(start, end + 1))
            else:
                raise ValueError("mais de um separador ':'")
        except ValueError as exc:
            raise ValueError(f"intervalo de anos inválido: {part!r}") from exc
    invalid = sorted(year for year in years if not minimum <= year <= maximum)
    if invalid:
        raise ValueError(f"anos fora do intervalo {minimum}-{maximum}: {invalid}")
    return sorted(years)


def available_space(path: Path) -> int:
    return shutil.disk_usage(path).free


def _request(url: str, method: str = "GET"):
    return Request(url, headers={"User-Agent": USER_AGENT}, method=method)


def remote_metadata(url: str, timeout: int) -> dict[str, str | int | None]:
    """Obtém metadados sem baixar o corpo; alguns servidores podem não aceitar HEAD."""
    try:
        with urlopen(_request(url, "HEAD"), timeout=timeout) as response:
            headers = response.headers
    except HTTPError as exc:
        if exc.code not in (405, 501):
            raise
        with urlopen(_request(url), timeout=timeout) as response:
            headers = response.headers
    length = headers.get("Content-Length")
    return {
        "content_length": int(length) if length and length.isdigit() else None,
        "etag": headers.get("ETag"),
        "last_modified": headers.get("Last-Modified"),
    }


def append_manifest(path: Path, record: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as stream:
        stream.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n")


def download_artifact(
    *, dataset: str, year: int | None, url: str, destination: Path, manifest: Path,
    timeout: int = 60, retries: int = 3, backoff: float = 2.0,
) -> dict:
    """Baixa um artefato sequencialmente, com arquivo temporário e registro de resultado."""
    destination.parent.mkdir(parents=True, exist_ok=True)
    record = {"dataset": dataset, "reference_year": year, "url": url,
              "local_path": str(destination), "downloaded_at_utc": utc_now()}
    if is_valid_file(destination):
        record.update({"status": "skipped_valid", "integrity": "valid_zip" if destination.suffix == ".zip" else "nonempty_file",
                       "size_bytes": destination.stat().st_size, "sha256": sha256(destination),
                       "etag": None, "last_modified": None})
        append_manifest(manifest, record)
        return record
    temp = destination.with_name(destination.name + ".part")
    temp.unlink(missing_ok=True)
    try:
        metadata = remote_metadata(url, timeout)
        expected = metadata["content_length"]
        if expected is not None and available_space(destination.parent) < expected:
            raise OSError(f"espaço insuficiente: requer ao menos {expected} bytes livres")
        for attempt in range(1, retries + 1):
            try:
                with urlopen(_request(url), timeout=timeout) as response, temp.open("wb") as output:
                    while chunk := response.read(1024 * 1024):
                        output.write(chunk)
                if not is_valid_file(temp):
                    raise ValueError("arquivo baixado vazio ou ZIP inválido")
                temp.replace(destination)
                record.update({"status": "downloaded", "integrity": "valid_zip" if destination.suffix == ".zip" else "nonempty_file",
                               "size_bytes": destination.stat().st_size, "sha256": sha256(destination),
                               "etag": metadata["etag"], "last_modified": metadata["last_modified"]})
                append_manifest(manifest, record)
                return record
            except (HTTPError, URLError, OSError, ValueError) as exc:
                if attempt == retries:
                    raise RuntimeError(f"falhou após {retries} tentativa(s): {exc}") from exc
                time.sleep(backoff * (2 ** (attempt - 1)))
    except Exception as exc:
        record.update({"status": "failed", "integrity": "not_verified", "error": str(exc),
                       "size_bytes": None, "sha256": None, "etag": None, "last_modified": None})
        append_manifest(manifest, record)
        return record
    finally:
        temp.unlink(missing_ok=True)


def planned_artifacts(root: Path, dfp_years: Iterable[int], itr_years: Iterable[int], dictionaries: bool) -> list[dict]:
    raw = root / "raw"
    artifacts = [
        {"dataset": "CADASTRO", "year": None, "url": CADASTRO_URL, "destination": raw / "cadastro" / "cad_cia_aberta.csv"},
    ]
    for dataset, years in (("DFP", dfp_years), ("ITR", itr_years)):
        for year in years:
            filename = f"{dataset.lower()}_cia_aberta_{year}.zip"
            artifacts.append({"dataset": dataset, "year": year, "url": f"{DATASET_URLS[dataset]}/{filename}",
                              "destination": raw / dataset.lower() / filename})
    if dictionaries:
        for dataset, url in DICTIONARY_URLS.items():
            artifacts.append({"dataset": f"META_{dataset}", "year": None, "url": url,
                              "destination": root / "metadata" / Path(url).name})
    return artifacts


def acquire(args: argparse.Namespace) -> int:
    root = Path(args.root)
    manifest = root / "metadata" / "manifest.jsonl"
    artifacts = planned_artifacts(root, args.dfp_years, args.itr_years, not args.no_dictionaries)
    failed = []
    for artifact in artifacts:  # deliberadamente sequencial: cortesia ao servidor público
        result = download_artifact(**artifact, manifest=manifest, timeout=args.timeout, retries=args.retries, backoff=args.backoff)
        print(f"{result['status']:>13} {result['dataset']} {result['reference_year'] or '-'} {result['local_path']}")
        if result["status"] == "failed":
            failed.append(result)
    print(f"Manifesto: {manifest}")
    return 1 if failed else 0


def sniff_csv_bytes(raw: bytes) -> tuple[str, str]:
    for encoding in ("utf-8-sig", "latin-1"):
        try:
            sample = raw.decode(encoding)
            # O cabeçalho é estrutural; textos livres podem conter muitas vírgulas e
            # induzir ``csv.Sniffer`` a escolher um delimitador incorreto.
            header = sample.splitlines()[0] if sample.splitlines() else ""
            if ";" in header:
                return encoding, ";"
            dialect = csv.Sniffer().sniff(sample, delimiters=";,\t|")
            return encoding, dialect.delimiter
        except (UnicodeDecodeError, csv.Error):
            continue
    return "unknown", "unknown"


def sniff_csv(path: Path) -> tuple[str, str]:
    return sniff_csv_bytes(path.read_bytes()[:65536])


def infer_value_type(value: str) -> str:
    value = value.strip()
    if not value:
        return "missing"
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        return "date"
    if re.fullmatch(r"[+-]?\d+", value):
        return "integer"
    if re.fullmatch(r"[+-]?(\d+[,.]\d+|\d+[eE][+-]?\d+)", value):
        return "number"
    return "string"


def observed_type(types: set[str]) -> str:
    types.discard("missing")
    if not types:
        return "missing"
    if types <= {"integer"}:
        return "integer"
    if types <= {"integer", "number"}:
        return "number"
    if len(types) == 1:
        return next(iter(types))
    return "mixed(" + ",".join(sorted(types)) + ")"


def csv_profile_stream(binary, *, source: str) -> dict:
    buffered = io.BufferedReader(binary)
    encoding, delimiter = sniff_csv_bytes(buffered.peek(65536))
    if encoding == "unknown":
        return {"path": source, "error": "encoding_or_delimiter_not_detected"}
    with io.TextIOWrapper(buffered, encoding=encoding, newline="") as stream:
        reader = csv.DictReader(stream, delimiter=delimiter)
        columns = reader.fieldnames or []
        rows = 0
        periods, companies, company_identifier = set(), set(), None
        if "CD_CVM" in columns:
            company_identifier = "CD_CVM"
        elif "CNPJ_CIA" in columns:
            company_identifier = "CNPJ_CIA"
        type_sets = {column: set() for column in columns}
        for row in reader:
            rows += 1
            periods.add(row.get("DT_REFER", ""))
            if company_identifier:
                companies.add(row.get(company_identifier, ""))
            for column in columns:
                type_sets[column].add("string" if column in {"CD_CONTA", "CNPJ_CIA"} else infer_value_type(row.get(column, "")))
    return {"path": source, "encoding": encoding, "delimiter": delimiter, "columns": columns,
            "observed_types": {column: observed_type(types) for column, types in type_sets.items()}, "rows": rows,
            "accounting_periods": sorted(value for value in periods if value),
            "company_identifier": company_identifier,
            "companies": len({value for value in companies if value}) if company_identifier else None}


def csv_profile(path: Path) -> dict:
    with path.open("rb") as stream:
        return csv_profile_stream(stream, source=str(path))


def inventory_zip(path: Path, *, verbose: bool = False) -> dict:
    with zipfile.ZipFile(path) as archive:
        files = [name for name in archive.namelist() if not name.endswith("/")]
        csv_files = [name for name in files if name.lower().endswith(".csv")]
        started = time.perf_counter()
        if verbose:
            print(f"[ZIP início] {path.name}: {len(csv_files)} CSVs", flush=True)
        profiles = []
        for position, name in enumerate(files, start=1):
            if name.lower().endswith(".csv"):
                member_started = time.perf_counter()
                if verbose:
                    print(f"  [CSV início] {path.name} :: {name} ({position}/{len(files)})", flush=True)
                with archive.open(name) as source:
                    profiles.append(csv_profile_stream(source, source=f"{path}!{name}") | {"member": name})
                if verbose:
                    print(f"  [CSV fim] {path.name} :: {name} em {time.perf_counter() - member_started:.1f}s", flush=True)
        if verbose:
            print(f"[ZIP fim] {path.name} em {time.perf_counter() - started:.1f}s", flush=True)
        return {"archive": str(path), "integrity": "valid_zip" if archive.testzip() is None else "invalid_zip",
                "members": files, "csv_profiles": profiles}


def build_inventory(root: Path, *, verbose: bool = False) -> dict:
    started = time.perf_counter()
    raw = root / "raw"
    result = {"generated_at_utc": utc_now(), "scope": "structural inventory; no financial score or target", "archives": [], "csv_files": []}
    archives = sorted(path for path in raw.rglob("*") if path.suffix.lower() == ".zip")
    if verbose:
        print(f"[inventário] {len(archives)} ZIPs encontrados em {raw}", flush=True)
    for archive_number, path in enumerate(archives, start=1):
        if path.suffix.lower() == ".zip":
            if verbose:
                print(f"[progresso] ZIP {archive_number}/{len(archives)}", flush=True)
            result["archives"].append(inventory_zip(path, verbose=verbose))
        elif path.suffix.lower() == ".csv":
            result["csv_files"].append(csv_profile(path))
    # schemas por arquivo, permitindo detectar mudanças sem inferir semântica contábil.
    schemas = {}
    statements = {"BPA": [], "BPP": [], "DRE": [], "DMPL": [], "DFC": []}
    for archive in result["archives"]:
        for profile in archive["csv_profiles"]:
            key = profile["member"].rsplit("_", 1)[0]
            schemas.setdefault(key, {})[archive["archive"]] = profile.get("columns", [])
            upper_name = profile["member"].upper()
            for statement in statements:
                if f"_{statement}_" in upper_name:
                    statements[statement].append({"archive": archive["archive"], "member": profile["member"],
                                                  "scope": "consolidated" if "_CON_" in upper_name else "individual" if "_IND_" in upper_name else "unknown"})
    result["schema_by_series"] = schemas
    result["schema_changes"] = {
        series: {archive: columns for archive, columns in by_archive.items()}
        for series, by_archive in schemas.items()
        if len({tuple(columns) for columns in by_archive.values()}) > 1
    }
    result["statement_availability"] = statements
    result["processing_seconds"] = time.perf_counter() - started
    return result


def compare_inventories(before: dict, after: dict) -> dict:
    """Compara inventários sem inferir que uma diferença é erro de dado."""
    def profiles(data):
        return {(Path(archive["archive"]).name, profile["member"]): profile
                for archive in data["archives"] for profile in archive["csv_profiles"]}
    old, new = profiles(before), profiles(after)
    delimiter_changes = [{"archive": key[0], "member": key[1], "before": old[key].get("delimiter"), "after": new[key].get("delimiter")}
                         for key in sorted(old.keys() & new.keys()) if old[key].get("delimiter") != new[key].get("delimiter")]
    schema_changes = [{"archive": key[0], "member": key[1], "before": old[key].get("columns"), "after": new[key].get("columns")}
                      for key in sorted(old.keys() & new.keys()) if old[key].get("columns") != new[key].get("columns")]
    company_changes = [{"archive": key[0], "member": key[1], "before_identifier": old[key].get("company_identifier", "CD_CVM"), "after_identifier": new[key].get("company_identifier"), "before_companies": old[key].get("companies"), "after_companies": new[key].get("companies")}
                       for key in sorted(old.keys() & new.keys()) if old[key].get("companies") != new[key].get("companies") or old[key].get("company_identifier", "CD_CVM") != new[key].get("company_identifier")]
    def totals(data):
        return {"archives": len(data["archives"]), "csv_members": sum(len(a["csv_profiles"]) for a in data["archives"]), "rows": sum(p.get("rows", 0) for a in data["archives"] for p in a["csv_profiles"]), "valid_archives": sum(a.get("integrity") == "valid_zip" for a in data["archives"])}
    return {"before_generated_at_utc": before.get("generated_at_utc"), "after_generated_at_utc": after.get("generated_at_utc"), "before": totals(before), "after": totals(after), "before_processing_seconds": before.get("processing_seconds"), "after_processing_seconds": after.get("processing_seconds"), "delimiter_changes": delimiter_changes, "company_count_changes": company_changes, "schema_changes": schema_changes,
            "integrity_changes": [{"archive": Path(a["archive"]).name, "before": next((x.get("integrity") for x in before["archives"] if Path(x["archive"]).name == Path(a["archive"]).name), None), "after": a.get("integrity")} for a in after["archives"] if next((x.get("integrity") for x in before["archives"] if Path(x["archive"]).name == Path(a["archive"]).name), None) != a.get("integrity")]}


def inventory(args: argparse.Namespace) -> int:
    root = Path(args.root)
    result = build_inventory(root, verbose=args.verbose)
    output = Path(args.output) if args.output else root / "metadata" / "inventory.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if args.compare_with:
        before = json.loads(Path(args.compare_with).read_text(encoding="utf-8"))
        comparison = compare_inventories(before, result)
        comparison_path = output.with_name(output.stem + "_comparison.json")
        comparison_path.write_text(json.dumps(comparison, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"Comparação salva em {comparison_path}")
    print(f"Inventário salvo em {output}; ZIPs={len(result['archives'])}, CSVs={len(result['csv_files'])}")
    return 0


def make_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default="datasets/cvm", help="raiz local dos dados CVM")
    subparsers = parser.add_subparsers(dest="command", required=True)
    download = subparsers.add_parser("download", help="baixa dados brutos e metadados")
    download.add_argument("--dfp-years", default="2010:2026")
    download.add_argument("--itr-years", default="2011:2026")
    download.add_argument("--no-dictionaries", action="store_true")
    download.add_argument("--timeout", type=int, default=60)
    download.add_argument("--retries", type=int, default=3)
    download.add_argument("--backoff", type=float, default=2.0)
    inv = subparsers.add_parser("inventory", help="inspeciona somente arquivos já baixados")
    inv.add_argument("--output", help="caminho do inventário gerado")
    inv.add_argument("--compare-with", help="inventário anterior preservado para comparação")
    inv.add_argument("--verbose", action="store_true", help="exibe progresso por ZIP e CSV")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = make_parser()
    args = parser.parse_args(argv)
    if args.command == "download":
        try:
            args.dfp_years = parse_years(args.dfp_years, 2010, 2026)
            args.itr_years = parse_years(args.itr_years, 2011, 2026)
        except ValueError as exc:
            parser.error(str(exc))
        return acquire(args)
    return inventory(args)


if __name__ == "__main__":
    raise SystemExit(main())
