"""Minimal real-FHE comparison on local CVM DFP consolidated statements.

It deliberately uses a tiny, fixed yearly slice and does not invoke the CVM
inventory. Results, model and selected observations remain local/ignored.
"""
from __future__ import annotations

import argparse
import json
import time
import zipfile
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression


ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "experiments/07_tfhe_ckks_brazilian_finance/results/runs/emergency-zmijewski-v1"
YEARS = (2023, 2024)
ACCOUNTS = {
    "assets": ("BPA", "1", "Ativo Total"),
    "current_assets": ("BPA", "1.01", "Ativo Circulante"),
    "liabilities": ("BPP", "2", "Passivo Total"),
    "current_liabilities": ("BPP", "2.01", "Passivo Circulante"),
    "net_income": ("DRE", "3.11", None),
}


def write(name: str, payload: dict) -> None:
    RESULTS.mkdir(parents=True, exist_ok=True)
    (RESULTS / name).write_text(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def statement(year: int, group: str) -> pd.DataFrame:
    archive = ROOT / f"datasets/cvm/raw/dfp/dfp_cia_aberta_{year}.zip"
    member = f"dfp_cia_aberta_{group}_con_{year}.csv"
    with zipfile.ZipFile(archive).open(member) as stream:
        return pd.read_csv(stream, sep=";", encoding="latin1", usecols=["CD_CVM", "DT_REFER", "VERSAO", "ORDEM_EXERC", "CD_CONTA", "DS_CONTA", "VL_CONTA", "MOEDA", "ESCALA_MOEDA"])


def yearly_frame(year: int) -> tuple[pd.DataFrame, dict]:
    rows = []
    exclusions = {"non_annual": 0, "non_standard_account": 0, "duplicate": 0, "invalid_denominator": 0}
    for feature, (group, code, label) in ACCOUNTS.items():
        data = statement(year, group)
        base = data[(data["DT_REFER"] == f"{year}-12-31") & (data["ORDEM_EXERC"] == "ÚLTIMO") & (data["MOEDA"] == "REAL") & (data["CD_CONTA"].astype(str) == code)].copy()
        exclusions["non_annual"] += int(len(data) - len(base))
        if label is not None:
            valid = base["DS_CONTA"] == label
        else:
            valid = base["DS_CONTA"].str.contains("Lucro|Prejuízo", regex=True, na=False) & base["DS_CONTA"].str.contains("Consolidado", na=False)
        exclusions["non_standard_account"] += int((~valid).sum()); base = base[valid]
        before = len(base); base = base.sort_values("VERSAO").drop_duplicates("CD_CVM", keep="last")
        exclusions["duplicate"] += before - len(base)
        rows.append(base[["CD_CVM", "VL_CONTA"]].rename(columns={"VL_CONTA": feature}))
    frame = rows[0]
    for row in rows[1:]: frame = frame.merge(row, on="CD_CVM", how="inner")
    valid = (frame[["assets", "current_liabilities"]] > 0).all(axis=1)
    exclusions["invalid_denominator"] = int((~valid).sum()); frame = frame[valid].copy()
    frame["x1_net_income_assets"] = frame.net_income / frame.assets
    frame["x2_liabilities_assets"] = frame.liabilities / frame.assets
    frame["x3_current_ratio"] = frame.current_assets / frame.current_liabilities
    frame["zmijewski_formula"] = -4.3 - 4.5 * frame.x1_net_income_assets + 5.7 * frame.x2_liabilities_assets - .004 * frame.x3_current_ratio
    return frame, exclusions


def prepare() -> None:
    train, ex_train = yearly_frame(YEARS[0]); test, ex_test = yearly_frame(YEARS[1])
    features = ["x1_net_income_assets", "x2_liabilities_assets", "x3_current_ratio"]
    model = LinearRegression().fit(train[features], train.zmijewski_formula)
    RESULTS.mkdir(parents=True, exist_ok=True); joblib.dump(model, RESULTS / "sklearn_linear.joblib")
    np.savez(RESULTS / "prepared.npz", X_train=train[features].to_numpy(float), y_train=train.zmijewski_formula.to_numpy(float), X_test=test[features].to_numpy(float), y_test=test.zmijewski_formula.to_numpy(float), formula_test=test.zmijewski_formula.to_numpy(float))
    write("dataset_summary.json", {"source": "CVM DFP consolidated BPA/BPP/DRE local ZIPs", "years": list(YEARS), "features": features, "formula": "-4.3 - 4.5*x1 + 5.7*x2 - 0.004*x3", "n_train_2023": len(train), "n_test_2024": len(test), "exclusions": {"2023": ex_train, "2024": ex_test}, "account_equivalence": ACCOUNTS})


def summarize(reference, adapted, simulated, fhe, timings, backend):
    def err(value, base):
        e = np.asarray(value) - np.asarray(base); return {"mae": float(np.abs(e).mean()), "rmse": float(np.sqrt((e * e).mean())), "max_abs": float(np.abs(e).max())}
    write(f"{backend}.json", {"backend": backend, "reference_formula": reference.tolist(), "adapted_clear": adapted.tolist(), "simulation": simulated.tolist(), "fhe_decrypted": fhe.tolist(), "errors": {"adaptation": err(adapted, reference), "simulation": err(simulated, adapted), "execution": err(fhe, simulated), "total": err(fhe, reference)}, "timings_seconds": timings})


def run_tfhe(samples: int) -> None:
    from concrete.ml.sklearn import LinearRegression as ConcreteLinear
    data = np.load(RESULTS / "prepared.npz"); source = joblib.load(RESULTS / "sklearn_linear.joblib")
    model=ConcreteLinear.from_sklearn_model(source, data["X_train"], n_bits=8)
    t=time.perf_counter(); model.compile(data["X_train"]); compile_time=time.perf_counter()-t
    X=data["X_test"][:samples]; ref=source.predict(X); t=time.perf_counter(); clear=model.predict(X, fhe="disable"); clear_time=time.perf_counter()-t
    t=time.perf_counter(); sim=model.predict(X, fhe="simulate"); sim_time=time.perf_counter()-t
    t=time.perf_counter(); fhe=model.predict(X, fhe="execute"); execute_time=time.perf_counter()-t
    summarize(ref, clear, sim, fhe, {"compile":compile_time,"clear":clear_time,"simulate":sim_time,"execute_total":execute_time,"key_encryption_evaluation_decryption":"not separated by Concrete ML high-level API"}, "tfhe_concrete_ml")


def run_ckks(samples: int) -> None:
    from ckksml.sklearn import LinearRegression as CkksLinear
    data = np.load(RESULTS / "prepared.npz"); source = joblib.load(RESULTS / "sklearn_linear.joblib")
    # Concrete's sklearn 1.5 artifact cannot be passed directly to sklearn 1.9.
    # Rehydrate only the already fitted affine parameters; no fit is performed here.
    compatible = LinearRegression()
    compatible.coef_ = np.asarray(source.coef_).copy(); compatible.intercept_ = np.asarray(source.intercept_).copy()
    compatible.n_features_in_ = data["X_train"].shape[1]
    model=CkksLinear.from_sklearn_model(compatible); t=time.perf_counter(); circuit=model.compile(data["X_train"]); compile_time=time.perf_counter()-t
    t=time.perf_counter(); model.keygen(); key_time=time.perf_counter()-t
    X=data["X_test"][:samples]; ref=compatible.predict(X); clear=model.predict(X, fhe="disable"); sim=model.predict(X, fhe="simulate")
    t=time.perf_counter(); fhe=model.predict(X, fhe="execute"); execute_time=time.perf_counter()-t
    timings={"compile":compile_time,"keygen":key_time,"execute_total":execute_time,**model.last_run_}; summarize(ref,clear,sim,fhe,timings,"ckks_openfhe")
    write("ckks_parameters.json", {"circuit":circuit.describe(),"key_sizes_bytes":circuit.key_sizes()})


def main():
    parser=argparse.ArgumentParser(); parser.add_argument("mode", choices=["prepare","tfhe","ckks"]); parser.add_argument("--samples", type=int, default=1); args=parser.parse_args()
    if args.mode == "prepare": prepare()
    elif args.mode == "tfhe": run_tfhe(args.samples)
    else: run_ckks(args.samples)


if __name__ == "__main__": main()
