"""Auditable 2023/2024 CVM accounting correction for the exploratory affine score."""
from __future__ import annotations

from pathlib import Path
import zipfile

import pandas as pd

from ..run_manifest import write_json_atomic


ACCOUNTS = {
    "assets": ("BPA", "1", "Ativo Total"),
    "current_assets": ("BPA", "1.01", "Ativo Circulante"),
    "bpp_total": ("BPP", "2", "Passivo Total"),
    "current_liabilities": ("BPP", "2.01", "Passivo Circulante"),
    "noncurrent_liabilities": ("BPP", "2.02", "Passivo Não Circulante"),
    "equity": ("BPP", "2.03", "Patrimônio Líquido Consolidado"),
    "net_income": ("DRE", "3.11", None),
}
KEY = ["CD_CVM", "VERSAO", "ESCALA_MOEDA"]


def read_statement(archive: Path, group: str, year: int) -> pd.DataFrame:
    member = f"dfp_cia_aberta_{group}_con_{year}.csv"
    with zipfile.ZipFile(archive) as source, source.open(member) as stream:
        return pd.read_csv(
            stream, sep=";", encoding="latin1",
            usecols=["CD_CVM", "DT_REFER", "VERSAO", "ORDEM_EXERC", "CD_CONTA", "DS_CONTA", "VL_CONTA", "MOEDA", "ESCALA_MOEDA"],
            dtype={"CD_CVM": "string", "CD_CONTA": "string"},
        )


def year_accounting(archive: Path, year: int) -> tuple[pd.DataFrame, dict]:
    statements = {group: read_statement(archive, group, year) for group in ("BPA", "BPP", "DRE")}
    rows = []
    descriptions = {}
    counts = {}
    for feature, (group, code, expected) in ACCOUNTS.items():
        data = statements[group]
        base = data.loc[
            (data.DT_REFER == f"{year}-12-31") & (data.ORDEM_EXERC == "ÚLTIMO")
            & (data.MOEDA == "REAL") & (data.CD_CONTA == code)
        ].copy()
        descriptions[feature] = {str(k): int(v) for k, v in base.DS_CONTA.value_counts(dropna=False).items()}
        valid = (base.DS_CONTA == expected) if expected else (
            base.DS_CONTA.str.contains("Lucro|Prejuízo", regex=True, na=False)
            & base.DS_CONTA.str.contains("Consolidado", na=False)
        )
        counts[feature] = {"candidate_rows": len(base), "valid_description_rows": int(valid.sum())}
        base = base.loc[valid, KEY + ["VL_CONTA"]]
        duplicates = base.duplicated(KEY, keep=False)
        counts[feature]["duplicate_key_rows"] = int(duplicates.sum())
        base = base.loc[~duplicates].rename(columns={"VL_CONTA": feature})
        rows.append(base)
    frame = rows[0]
    for row in rows[1:]:
        frame = frame.merge(row, on=KEY, how="inner", validate="one_to_one")
    common_versions = len(frame)
    frame = frame.sort_values("VERSAO").drop_duplicates("CD_CVM", keep="last").copy()
    frame["liabilities_payable"] = frame.current_liabilities + frame.noncurrent_liabilities
    frame["identity_total_residual"] = frame.assets - frame.bpp_total
    frame["identity_bpp_residual"] = frame.bpp_total - frame.liabilities_payable - frame.equity
    scale = frame[["assets", "bpp_total"]].abs().max(axis=1).clip(lower=1)
    frame["identity_valid"] = (
        frame.identity_total_residual.abs() <= scale * 1e-6
    ) & (frame.identity_bpp_residual.abs() <= scale * 1e-6)
    denominator_valid = (frame.assets > 0) & (frame.current_liabilities > 0)
    frame["denominator_valid"] = denominator_valid
    eligible = frame.loc[denominator_valid].copy()
    eligible["ni_ta"] = eligible.net_income / eligible.assets
    eligible["tl_ta_legacy"] = eligible.bpp_total / eligible.assets
    eligible["liabilities_ta"] = eligible.liabilities_payable / eligible.assets
    eligible["ca_cl"] = eligible.current_assets / eligible.current_liabilities
    eligible["score_legacy"] = -4.3 - 4.5 * eligible.ni_ta + 5.7 * eligible.tl_ta_legacy - .004 * eligible.ca_cl
    eligible["score_corrected"] = -4.3 - 4.5 * eligible.ni_ta + 5.7 * eligible.liabilities_ta - .004 * eligible.ca_cl
    eligible["score_direct_affine"] = (
        -4.3 - 4.5 * eligible.net_income / eligible.assets
        + 5.7 * (eligible.current_liabilities + eligible.noncurrent_liabilities) / eligible.assets
        - .004 * eligible.current_assets / eligible.current_liabilities
    )
    summary = {
        "year": year, "descriptions": descriptions, "account_counts": counts,
        "n_common_version_rows": common_versions, "n_complete_companies": len(frame),
        "n_invalid_denominator": int((~denominator_valid).sum()),
        "n_identity_valid": int(frame.identity_valid.sum()),
        "n_identity_invalid": int((~frame.identity_valid).sum()),
        "n_eligible": len(eligible),
        "identity_residual_max_abs": {
            "assets_minus_bpp_total": float(frame.identity_total_residual.abs().max()),
            "bpp_total_minus_liabilities_minus_equity": float(frame.identity_bpp_residual.abs().max()),
        },
        "score": {
            "legacy_mean": float(eligible.score_legacy.mean()),
            "corrected_mean": float(eligible.score_corrected.mean()),
            "correction_mae": float((eligible.score_corrected - eligible.score_legacy).abs().mean()),
            "direct_affine_max_abs_difference": float((eligible.score_direct_affine - eligible.score_corrected).abs().max()),
        },
    }
    return eligible, summary


def run_accounting(config: dict, output_directory: Path) -> list[str]:
    root = Path(config["_resolved_input_paths"]["dfp_2023"]).parent
    summaries = []
    for year in (2023, 2024):
        frame, summary = year_accounting(root / f"dfp_cia_aberta_{year}.zip", year)
        frame.to_csv(output_directory / f"accounting_{year}.csv", index=False)
        summaries.append(summary)
    write_json_atomic(output_directory / "accounting_summary.json", {
        "scope": "DFP consolidated, annual, REAL, latest common version per company",
        "formula": "-4.3 - 4.5*NI/TA + 5.7*(CL+NCL)/TA - 0.004*CA/CL",
        "legacy_formula": "-4.3 - 4.5*NI/TA + 5.7*BPP[2]/TA - 0.004*CA/CL",
        "identity_tolerance": "absolute residual <= 1e-6 * max(abs(assets), abs(BPP total), 1)",
        "years": summaries,
    })
    return ["accounting_2023.csv", "accounting_2024.csv", "accounting_summary.json"]
