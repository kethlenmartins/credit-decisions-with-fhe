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
INVENTORY_SCHEMA_VERSION = "2.0"
SEMANTIC_TYPES = {
    "CD_CONTA": "string", "CNPJ_CIA": "string", "CD_CVM": "string",
    "DS_CONTA": "string", "VERSAO": "integer", "VL_CONTA": "number",
}
DATE_COLUMNS = {"DT_REFER", "DT_INI_EXERC", "DT_FIM_EXERC", "DT_RECEB"}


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
            # A primeira linha lógica é a fonte de verdade.  Em pareceres, texto
            # livre contém vírgulas (e pode ter novas linhas), mas o cabeçalho CVM
            # usa ponto e vírgula.  ``csv.reader`` preserva aspas corretamente.
            header = next(csv.reader(io.StringIO(sample), delimiter=";"), [])
            if len(header) > 1:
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


def semantic_type(column: str) -> str | None:
    if column in DATE_COLUMNS or column.startswith("DT_"):
        return "date"
    return SEMANTIC_TYPES.get(column)


def valid_cnpj(value: str) -> bool:
    """Valida CNPJ sem convertê-lo para número, preservando zeros à esquerda."""
    digits = re.sub(r"\D", "", value or "")
    if len(digits) != 14 or len(set(digits)) == 1:
        return False
    weights = ((5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2), (6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2))
    check = []
    for group in weights:
        total = sum(int(digit) * weight for digit, weight in zip(digits, group))
        check.append("0" if total % 11 < 2 else str(11 - total % 11))
    return digits[-2:] == "".join(check)


def identifier_status(value: str | None, identifier: str) -> str:
    value = (value or "").strip()
    if not value:
        return "missing"
    if identifier == "CD_CVM":
        return "valid" if value.isdigit() else "invalid"
    return "valid" if valid_cnpj(value) else "invalid"


def member_provenance(archive: Path, member: str) -> dict:
    """Identificação estável baseada no arquivo CVM, não no caminho temporário."""
    family = "DFP" if archive.name.lower().startswith("dfp_") else "ITR" if archive.name.lower().startswith("itr_") else None
    year_match = re.search(r"_(20\d{2})\.zip$", archive.name, re.I)
    member_match = re.search(r"cia_aberta_([^_]+)(?:_(con|ind))?_", Path(member).name, re.I)
    return {
        "source_archive": archive.name, "zip_member": member, "family": family,
        "file_year": int(year_match.group(1)) if year_match else None,
        "statement_type": member_match.group(1).upper() if member_match else None,
        "scope": {"con": "consolidated", "ind": "individual"}.get(member_match.group(2).lower() if member_match and member_match.group(2) else "", "not_applicable"),
    }


def csv_profile_stream(binary, *, source: str, provenance: dict | None = None) -> dict:
    buffered = io.BufferedReader(binary)
    encoding, delimiter = sniff_csv_bytes(buffered.peek(65536))
    if encoding == "unknown":
        return {"path": source, "error": "encoding_or_delimiter_not_detected"}
    with io.TextIOWrapper(buffered, encoding=encoding, newline="") as stream:
        reader = csv.DictReader(stream, delimiter=delimiter, restkey="__extra_fields__")
        columns = reader.fieldnames or []
        rows = 0
        periods, identifiers = set(), {key: set() for key in ("CD_CVM", "CNPJ_CIA") if key in columns}
        nonempty_identifiers = {key: set() for key in identifiers}
        identifier_quality = {key: Counter() for key in identifiers}
        date_values = {key: set() for key in columns if semantic_type(key) == "date"}
        conversion_failures, parsing_issues = Counter(), []
        type_sets = {column: set() for column in columns}
        try:
            for line_number, row in enumerate(reader, start=2):
                rows += 1
                if row.get("__extra_fields__") is not None:
                    parsing_issues.append({"kind": "extra_fields", "line": line_number, "detail": "registro possui mais campos que o cabeçalho"})
                for column in columns:
                    value = row.get(column, "") or ""
                    inferred = infer_value_type(value)
                    type_sets[column].add(inferred)
                    expected = semantic_type(column)
                    if expected == "integer" and value.strip() and inferred != "integer":
                        conversion_failures[column] += 1
                    elif expected == "number" and value.strip() and inferred not in {"integer", "number"}:
                        conversion_failures[column] += 1
                    elif expected == "date" and value.strip() and inferred != "date":
                        conversion_failures[column] += 1
                    if expected == "date" and inferred == "date":
                        date_values[column].add(value.strip())
                if row.get("DT_REFER"):
                    periods.add(row["DT_REFER"].strip())
                for identifier, values in identifiers.items():
                    value = (row.get(identifier) or "").strip()
                    status = identifier_status(value, identifier)
                    identifier_quality[identifier][status] += 1
                    if value:
                        nonempty_identifiers[identifier].add(value)
                    if status == "valid":
                        values.add(value)
        except csv.Error as exc:
            parsing_issues.append({"kind": "csv_error", "line": reader.line_num, "detail": str(exc)})
        # A contagem histórica usa identificadores não vazios; a validade é
        # informada separadamente e não é ocultada por uma coerção numérica.
        counts = {key: len(value) for key, value in nonempty_identifiers.items()}
        quality = {key: {state: identifier_quality[key].get(state, 0) for state in ("valid", "missing", "invalid")} for key in identifiers}
        primary = "CD_CVM" if "CD_CVM" in columns else "CNPJ_CIA" if "CNPJ_CIA" in columns else None
    inferred_types = {column: observed_type(types) for column, types in type_sets.items()}
    observed_types = {column: ("string" if semantic_type(column) == "string" else value) for column, value in inferred_types.items()}
    return {"path": source, **(provenance or {}), "encoding": encoding, "delimiter": delimiter, "columns": columns,
            "inferred_types": inferred_types, "observed_types": observed_types,
            "semantic_types": {column: semantic_type(column) for column in columns if semantic_type(column)},
            "effective_read_types": {column: "string" for column in columns},
            "conversion_failures": dict(conversion_failures), "rows": rows,
            "accounting_periods": sorted(value for value in periods if re.fullmatch(r"\d{4}-\d{2}-\d{2}", value)),
            "temporal_coverage": {key: {"observed": sorted(values), "min": min(values) if values else None, "max": max(values) if values else None,
                                      "invalid_values": conversion_failures.get(key, 0)} for key, values in date_values.items()},
            "company_identifier": primary, "company_counts_by_identifier": counts,
            "identifier_quality": quality, "companies": counts.get(primary) if primary else None,
            "companies_status": "not_applicable" if primary is None else "zero_observed" if rows == 0 else "identifier_values_missing" if counts.get(primary, 0) == 0 and quality[primary]["missing"] else "identifier_values_invalid" if counts.get(primary, 0) == 0 and quality[primary]["invalid"] else "observed",
            "statistic_states": {"rows": "zero_observed" if rows == 0 else "observed", "companies": "not_applicable" if primary is None else "zero_observed" if rows == 0 else "identifier_values_missing" if counts.get(primary, 0) == 0 and quality[primary]["missing"] else "identifier_values_invalid" if counts.get(primary, 0) == 0 and quality[primary]["invalid"] else "observed"},
            "parsing_status": "failed" if any(item["kind"] == "csv_error" for item in parsing_issues) else "completed_with_issues" if parsing_issues else "completed",
            "parsing_issues": parsing_issues[:100], "parsing_issue_count": len(parsing_issues)}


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
                    profiles.append(csv_profile_stream(source, source=f"{path.name}!{name}", provenance=member_provenance(path, name)) | {"member": name})
                if verbose:
                    print(f"  [CSV fim] {path.name} :: {name} em {time.perf_counter() - member_started:.1f}s", flush=True)
        if verbose:
            print(f"[ZIP fim] {path.name} em {time.perf_counter() - started:.1f}s", flush=True)
        return {"archive": str(path), "source_archive": path.name, "sha256": sha256(path), "integrity": "valid_zip" if archive.testzip() is None else "invalid_zip",
                "members": files, "csv_profiles": profiles}


def inventory_selected_members(root: Path, selected_members: list[dict[str, str]]) -> dict:
    """Inventaria membros explicitamente autorizados, sem percorrer o acervo todo."""
    started = time.perf_counter()
    archives: dict[str, list[str]] = {}
    for selection in selected_members:
        archive = selection.get("archive")
        member = selection.get("member")
        if not isinstance(archive, str) or not isinstance(member, str):
            raise ValueError("each selected member requires archive and member strings")
        archives.setdefault(archive, []).append(member)
    result = {"inventory_schema_version": INVENTORY_SCHEMA_VERSION, "generated_at_utc": utc_now(),
              "scope": "incremental structural validation; no financial score or target", "archives": [], "csv_files": []}
    for archive_name, members in sorted(archives.items()):
        path = root / "raw" / archive_name
        if not path.is_file():
            raise FileNotFoundError(f"selected archive is absent: {path}")
        with zipfile.ZipFile(path) as archive:
            available = set(archive.namelist())
            profiles = []
            for member in members:
                if member not in available:
                    raise FileNotFoundError(f"selected member is absent: {archive_name}!{member}")
                with archive.open(member) as source:
                    profiles.append(csv_profile_stream(source, source=f"{path.name}!{member}", provenance=member_provenance(path, member)) | {"member": member})
            result["archives"].append({"archive": str(path), "source_archive": path.name, "sha256": sha256(path),
                                        "integrity": "valid_zip" if archive.testzip() is None else "invalid_zip",
                                        "members": members, "csv_profiles": profiles})
    result["processing_seconds"] = time.perf_counter() - started
    return result


def build_inventory(root: Path, *, verbose: bool = False) -> dict:
    started = time.perf_counter()
    raw = root / "raw"
    result = {"inventory_schema_version": INVENTORY_SCHEMA_VERSION, "generated_at_utc": utc_now(), "scope": "structural inventory; no financial score or target", "archives": [], "csv_files": []}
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
    delimiter_changes = [{"change_type": "delimiter", "archive": key[0], "member": key[1], "before": old[key].get("delimiter"), "after": new[key].get("delimiter"), "classification": "requires_review"}
                         for key in sorted(old.keys() & new.keys()) if old[key].get("delimiter") != new[key].get("delimiter")]
    schema_changes = [{"change_type": "columns", "archive": key[0], "member": key[1], "before": old[key].get("columns"), "after": new[key].get("columns"), "classification": "requires_review"}
                      for key in sorted(old.keys() & new.keys()) if old[key].get("columns") != new[key].get("columns")]
    company_changes = [{"change_type": "companies", "archive": key[0], "member": key[1], "before_identifier": old[key].get("company_identifier", "CD_CVM"), "after_identifier": new[key].get("company_identifier"), "before_companies": old[key].get("companies"), "after_companies": new[key].get("companies"), "classification": "resolved" if old[key].get("companies") in (0, None) and new[key].get("companies") not in (0, None) else "requires_review"}
                       for key in sorted(old.keys() & new.keys()) if old[key].get("companies") != new[key].get("companies") or old[key].get("company_identifier", "CD_CVM") != new[key].get("company_identifier")]
    def totals(data):
        return {"archives": len(data["archives"]), "csv_members": sum(len(a["csv_profiles"]) for a in data["archives"]), "rows": sum(p.get("rows", 0) for a in data["archives"] for p in a["csv_profiles"]), "valid_archives": sum(a.get("integrity") == "valid_zip" for a in data["archives"])}
    added = [{"change_type": "added", "archive": key[0], "member": key[1], "classification": "requires_review"} for key in sorted(new.keys() - old.keys())]
    removed = [{"change_type": "removed", "archive": key[0], "member": key[1], "classification": "requires_review"} for key in sorted(old.keys() - new.keys())]
    row_changes = [{"change_type": "rows", "archive": key[0], "member": key[1], "before": old[key].get("rows"), "after": new[key].get("rows"), "classification": "requires_review"} for key in sorted(old.keys() & new.keys()) if old[key].get("rows") != new[key].get("rows")]
    period_changes = [{"change_type": "periods", "archive": key[0], "member": key[1], "before": old[key].get("accounting_periods"), "after": new[key].get("accounting_periods"), "classification": "requires_review"} for key in sorted(old.keys() & new.keys()) if old[key].get("accounting_periods") != new[key].get("accounting_periods")]
    type_changes = [{"change_type": "types", "archive": key[0], "member": key[1], "before": old[key].get("inferred_types", old[key].get("observed_types")), "after": new[key].get("inferred_types", new[key].get("observed_types")), "classification": "requires_review"} for key in sorted(old.keys() & new.keys()) if old[key].get("inferred_types", old[key].get("observed_types")) != new[key].get("inferred_types", new[key].get("observed_types"))]
    integrity = [{"change_type": "integrity", "archive": Path(a["archive"]).name, "before": next((x.get("integrity") for x in before["archives"] if Path(x["archive"]).name == Path(a["archive"]).name), None), "after": a.get("integrity"), "classification": "requires_review"} for a in after["archives"] if next((x.get("integrity") for x in before["archives"] if Path(x["archive"]).name == Path(a["archive"]).name), None) != a.get("integrity")]
    return {"before_generated_at_utc": before.get("generated_at_utc"), "after_generated_at_utc": after.get("generated_at_utc"), "before": totals(before), "after": totals(after), "before_processing_seconds": before.get("processing_seconds"), "after_processing_seconds": after.get("processing_seconds"), "delimiter_changes": delimiter_changes, "company_count_changes": company_changes, "schema_changes": schema_changes, "integrity_changes": integrity, "changes": [*added, *removed, *delimiter_changes, *schema_changes, *row_changes, *company_changes, *period_changes, *type_changes, *integrity]}


def write_csv(path: Path, rows: list[dict]) -> None:
    fields = sorted({key for row in rows for key in row}) or ["status"]
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({key: json.dumps(value, ensure_ascii=False) if isinstance(value, (dict, list)) else value for key, value in row.items()})


def flat_profiles(data: dict) -> list[dict]:
    rows = []
    for archive in data["archives"]:
        for profile in archive["csv_profiles"]:
            rows.append({"archive_sha256": archive.get("sha256"), "archive_integrity": archive.get("integrity"), **profile})
    return rows


def inventory_summary(data: dict) -> dict:
    profiles = flat_profiles(data)
    return {"inventory_schema_version": INVENTORY_SCHEMA_VERSION, "archives": len(data["archives"]), "csv_members": len(profiles),
            "rows": sum(profile.get("rows", 0) for profile in profiles), "parsing_failures": sum(profile.get("parsing_status") == "failed" for profile in profiles),
            "parsing_issue_count": sum(profile.get("parsing_issue_count", 0) for profile in profiles),
            "companies_status": dict(Counter(profile.get("companies_status", "unknown") for profile in profiles)),
            "file_years": sorted({profile.get("file_year") for profile in profiles if profile.get("file_year") is not None}),
            "note_2026": "O ano 2026 foi inventariado; a presença de registros não estabelece completude de exercício."}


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
