"""Auditoria incremental e somente-leitura dos CSVs públicos DFP/ITR da CVM."""
from __future__ import annotations

import argparse
import csv
import io
import json
import zipfile
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

ACCOUNT_CANDIDATES = {
    "ativo_total": [("BPA", "1")],
    "ativo_circulante": [("BPA", "1.01")],
    "passivo_circulante": [("BPP", "2.01")],
    "passivo_exigivel": [("BPP", "2"), ("BPP", "2.02")],
    "patrimonio_liquido": [("BPP", "2.03")],
    "receita_liquida": [("DRE", "3.01")],
    "resultado_operacional": [("DRE", "3.05"), ("DRE", "3.04")],
    "lucro_liquido": [("DRE", "3.11")],
    "lucros_acumulados_reservas": [("DMPL", "5.01"), ("DMPL", "5.02")],
    "estoques": [("BPA", "1.01.04")],
    "disponibilidades": [("BPA", "1.01.01")],
    "despesas_financeiras": [("DRE", "3.06.02")],
}

ACCOUNT_FILES = {"BPA", "BPP", "DRE", "DMPL"}
FIELDS = ("CNPJ_CIA", "CD_CVM", "DT_REFER", "VERSAO", "DT_RECEB", "DT_INI_EXERC", "DT_FIM_EXERC", "MOEDA", "ESCALA_MOEDA")


def write_csv(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = sorted({key for row in rows for key in row}) if rows else []
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader(); writer.writerows(rows)


def decode_member(stream) -> io.TextIOWrapper:
    raw = io.BufferedReader(stream)
    prefix = raw.peek(65536)
    encoding = "utf-8-sig" if prefix.startswith(b"\xef\xbb\xbf") else "latin-1"
    return io.TextIOWrapper(raw, encoding=encoding, newline="")


def member_info(name: str) -> tuple[str, int, str, str]:
    stem = Path(name).stem
    parts = stem.split("_")
    dataset = parts[0].upper()
    year = int(parts[-1])
    statement = next((item for item in ACCOUNT_FILES if f"_{item}_" in f"_{stem.upper()}_"), "OTHER")
    scope = "consolidated" if "_CON_" in stem.upper() else "individual" if "_IND_" in stem.upper() else "not_applicable"
    return dataset, year, statement, scope


def load_registry(path: Path) -> dict[str, dict]:
    with path.open(encoding="latin-1", newline="") as stream:
        return {row["CNPJ_CIA"]: row for row in csv.DictReader(stream, delimiter=";") if row.get("CNPJ_CIA")}


def audit(root: Path, output: Path) -> dict:
    registry = load_registry(root / "raw/cadastro/cad_cia_aberta.csv")
    sources, availability, coverage = [], defaultdict(lambda: {"companies": set(), "descriptions": Counter(), "rows": 0}), defaultdict(set)
    issue_rows, total_rows = [], 0
    for archive_path in sorted((root / "raw").glob("*/*.zip")):
        with zipfile.ZipFile(archive_path) as archive:
            for name in archive.namelist():
                if not name.endswith(".csv"):
                    continue
                dataset, year, statement, scope = member_info(name)
                missing, versions, currencies, scales, periods, received, duplicates = Counter(), Counter(), Counter(), Counter(), Counter(), [], 0
                seen = set()
                rows = 0
                with archive.open(name) as binary:
                    text = decode_member(binary)
                    reader = csv.DictReader(text, delimiter=";")
                    fields = set(reader.fieldnames or [])
                    for row in reader:
                        rows += 1; total_rows += 1
                        for field in FIELDS:
                            if field in fields and not row.get(field, "").strip(): missing[field] += 1
                        for field, target in (("VERSAO", versions), ("MOEDA", currencies), ("ESCALA_MOEDA", scales), ("DT_REFER", periods)):
                            if row.get(field): target[row[field]] += 1
                        if row.get("DT_RECEB"): received.append(row["DT_RECEB"])
                        if statement in ACCOUNT_FILES and row.get("CNPJ_CIA") and row.get("DT_REFER") and row.get("CD_CONTA"):
                            key = (row["CNPJ_CIA"], row["DT_REFER"], row.get("VERSAO", ""), row["CD_CONTA"], row.get("ORDEM_EXERC", ""), row.get("DT_INI_EXERC", ""), row.get("DT_FIM_EXERC", ""))
                            if key in seen: duplicates += 1
                            seen.add(key)
                            for variable, candidates in ACCOUNT_CANDIDATES.items():
                                if (statement, row["CD_CONTA"]) in candidates:
                                    slot = availability[(dataset, year, scope, variable, statement, row["CD_CONTA"])]
                                    slot["rows"] += 1; slot["companies"].add(row["CNPJ_CIA"]); slot["descriptions"][row.get("DS_CONTA", "")] += 1
                                    sector = registry.get(row["CNPJ_CIA"], {}).get("SETOR_ATIV", "SEM_VINCULO_CADASTRO") or "SEM_SETOR"
                                    coverage[(dataset, year, variable, sector)].add(row["CNPJ_CIA"])
                sources.append({"archive": archive_path.name, "member": name, "dataset": dataset, "year": year, "statement": statement, "scope": scope, "rows": rows, "missing": json.dumps(missing, ensure_ascii=False, sort_keys=True), "versions": json.dumps(versions, ensure_ascii=False, sort_keys=True), "currencies": json.dumps(currencies, ensure_ascii=False, sort_keys=True), "scales": json.dumps(scales, ensure_ascii=False, sort_keys=True), "periods": json.dumps(periods, ensure_ascii=False, sort_keys=True), "received_min": min(received) if received else "", "received_max": max(received) if received else "", "duplicate_account_keys": duplicates})
                if duplicates or missing:
                    issue_rows.append({"archive": archive_path.name, "member": name, "issue": "duplicate_account_key" if duplicates else "missing_values", "count": duplicates if duplicates else sum(missing.values()), "detail": json.dumps(missing, ensure_ascii=False, sort_keys=True)})
    matrix = []
    for key, value in sorted(availability.items()):
        dataset, year, scope, variable, statement, code = key
        matrix.append({"dataset": dataset, "year": year, "scope": scope, "variable": variable, "statement": statement, "account_code": code, "rows": value["rows"], "companies": len(value["companies"]), "official_descriptions_observed": " | ".join(sorted(value["descriptions"]))})
    coverage_rows = [{"dataset": d, "year": y, "variable": v, "sector": s, "companies": len(companies)} for (d,y,v,s), companies in sorted(coverage.items())]
    write_csv(output / "source_quality.csv", sources); write_csv(output / "account_availability.csv", matrix); write_csv(output / "coverage_by_company_sector.csv", coverage_rows); write_csv(output / "inconsistencies.csv", issue_rows)
    summary = {"generated_at_utc": datetime.now(timezone.utc).isoformat(), "total_rows": total_rows, "sources": len(sources), "registry_rows": len(registry), "method": "ZIP streaming; raw files unchanged; duplicate keys are diagnostic candidates, not automatic exclusions."}
    (output / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("datasets/cvm")); parser.add_argument("--output", type=Path, default=Path("results/cvm_audit"))
    args = parser.parse_args(argv); print(json.dumps(audit(args.root, args.output), ensure_ascii=False)); return 0


if __name__ == "__main__": raise SystemExit(main())
