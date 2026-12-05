import csv
import zipfile

from src.fhe_credit.cvm_audit import audit, member_info


def test_member_info_identifies_account_statement_and_scope():
    assert member_info("dfp_cia_aberta_BPA_con_2024.csv") == ("DFP", 2024, "BPA", "consolidated")


def test_audit_streams_zip_and_writes_availability_and_sector_coverage(tmp_path):
    root = tmp_path / "cvm"
    registry = root / "raw/cadastro/cad_cia_aberta.csv"; registry.parent.mkdir(parents=True)
    registry.write_text("CNPJ_CIA;SETOR_ATIV\n001;Financeiro\n", encoding="latin-1")
    archive_path = root / "raw/dfp/dfp_cia_aberta_2024.zip"; archive_path.parent.mkdir()
    content = "CNPJ_CIA;DT_REFER;VERSAO;CD_CONTA;DS_CONTA;ORDEM_EXERC;DT_INI_EXERC;DT_FIM_EXERC;MOEDA;ESCALA_MOEDA\n001;2024-12-31;1;1;Ativo Total;ÚLTIMO;2024-01-01;2024-12-31;REAL;MIL\n"
    with zipfile.ZipFile(archive_path, "w") as archive: archive.writestr("dfp_cia_aberta_BPA_con_2024.csv", content)
    output = tmp_path / "out"; summary = audit(root, output)
    assert summary["total_rows"] == 1
    with (output / "account_availability.csv").open(encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    assert rows[0]["variable"] == "ativo_total"
    assert rows[0]["official_descriptions_observed"] == "Ativo Total"
