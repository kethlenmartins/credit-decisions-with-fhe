import json
import zipfile

from src.fhe_credit.cvm_data import (
    build_inventory,
    download_artifact,
    inventory_selected_members,
    is_valid_zip,
    parse_years,
    planned_artifacts,
)


def test_parse_years_accepts_ranges_and_rejects_outside_bounds():
    assert parse_years("2011:2013,2015", 2011, 2026) == [2011, 2012, 2013, 2015]
    try:
        parse_years("2010", 2011, 2026)
    except ValueError as exc:
        assert "fora do intervalo" in str(exc)
    else:
        raise AssertionError("ano fora dos limites deveria falhar")


def test_planned_artifacts_use_official_naming(tmp_path):
    artifacts = planned_artifacts(tmp_path, [2010], [2011], dictionaries=True)
    assert any(item["url"].endswith("dfp_cia_aberta_2010.zip") for item in artifacts)
    assert any(item["url"].endswith("itr_cia_aberta_2011.zip") for item in artifacts)
    assert any(item["dataset"] == "META_DFP" for item in artifacts)


def test_valid_zip_is_skipped_and_manifest_contains_hash(tmp_path):
    destination = tmp_path / "sample.zip"
    with zipfile.ZipFile(destination, "w") as archive:
        archive.writestr("data.csv", "CD_CVM;DT_REFER\n1;2024-12-31\n")
    manifest = tmp_path / "manifest.jsonl"
    assert is_valid_zip(destination)
    record = download_artifact(dataset="TEST", year=2024, url="https://example.invalid/sample.zip",
                               destination=destination, manifest=manifest)
    assert record["status"] == "skipped_valid"
    saved = json.loads(manifest.read_text(encoding="utf-8"))
    assert saved["sha256"] == record["sha256"]


def test_inventory_reports_zip_members_columns_periods_and_companies(tmp_path):
    root = tmp_path / "cvm"
    archive_path = root / "raw" / "dfp" / "dfp_cia_aberta_2024.zip"
    archive_path.parent.mkdir(parents=True)
    with zipfile.ZipFile(archive_path, "w") as archive:
        archive.writestr("dfp_cia_aberta_DRE_con_2024.csv", "CD_CVM;DT_REFER;VL_CONTA\n1;2024-12-31;12.5\n2;2024-12-31;9\n")
    result = build_inventory(root)
    profile = result["archives"][0]["csv_profiles"][0]
    assert profile["rows"] == 2
    assert profile["companies"] == 2
    assert profile["accounting_periods"] == ["2024-12-31"]
    assert "DRE" in result["archives"][0]["members"][0]
    assert result["statement_availability"]["DRE"][0]["scope"] == "consolidated"


def test_csv_profile_prefers_semicolon_header_over_commas_in_free_text(tmp_path):
    from src.fhe_credit.cvm_data import csv_profile
    path = tmp_path / "parecer.csv"
    path.write_text("CNPJ_CIA;TXT_PARECER_DECL\n00.000.000/0001-00;texto, com vírgulas\n", encoding="latin-1")
    profile = csv_profile(path)
    assert profile["delimiter"] == ";"
    assert profile["company_identifier"] == "CNPJ_CIA"
    assert profile["companies"] == 1


def test_csv_profile_keeps_account_and_cnpj_identifiers_as_strings(tmp_path):
    from src.fhe_credit.cvm_data import csv_profile
    path = tmp_path / "accounts.csv"
    path.write_text("CNPJ_CIA;CD_CONTA;CD_CVM\n001;1.01;123\n", encoding="utf-8")
    profile = csv_profile(path)
    assert profile["observed_types"]["CNPJ_CIA"] == "string"
    assert profile["observed_types"]["CD_CONTA"] == "string"


def test_csv_profile_reports_raw_semantic_and_effective_types(tmp_path):
    from src.fhe_credit.cvm_data import csv_profile
    path = tmp_path / "semantic.csv"
    path.write_text(
        "CNPJ_CIA;CD_CVM;DS_CONTA;VERSAO;VL_CONTA;DT_REFER\n"
        "12.345.678/0001-95;00123;Conta 1.01;2;1,25;2024-12-31\n",
        encoding="utf-8",
    )
    profile = csv_profile(path)
    assert profile["inferred_types"]["CD_CVM"] == "integer"
    assert profile["semantic_types"]["CD_CVM"] == "string"
    assert profile["effective_read_types"]["CD_CVM"] == "string"
    assert profile["semantic_types"]["DS_CONTA"] == "string"
    assert profile["semantic_types"]["VERSAO"] == "integer"
    assert profile["semantic_types"]["VL_CONTA"] == "number"
    assert profile["semantic_types"]["DT_REFER"] == "date"


def test_incremental_inventory_reads_only_declared_realistic_member_shape(tmp_path):
    root = tmp_path / "cvm"
    archive_path = root / "raw" / "dfp" / "dfp_cia_aberta_2026.zip"
    archive_path.parent.mkdir(parents=True)
    with zipfile.ZipFile(archive_path, "w") as archive:
        archive.writestr("dfp_cia_aberta_parecer_2026.csv", "CNPJ_CIA;DT_REFER\n12.345.678/0001-95;2026-03-31\n")
        archive.writestr("other.csv", "unused;column\n1;2\n")
    result = inventory_selected_members(root, [{"archive": "dfp/dfp_cia_aberta_2026.zip", "member": "dfp_cia_aberta_parecer_2026.csv"}])
    profile = result["archives"][0]["csv_profiles"][0]
    assert len(result["archives"][0]["csv_profiles"]) == 1
    assert profile["company_identifier"] == "CNPJ_CIA"
    assert profile["source_archive"] == "dfp_cia_aberta_2026.zip"
