"""Explicitly registered, dependency-light adapters. No YAML-driven imports occur here."""
from __future__ import annotations

import math
import random
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol

from ..run_manifest import write_json_atomic


class Adapter(Protocol):
    identifier: str
    supports_computational_resume: bool

    def run(self, config: dict[str, Any], output_directory: Path) -> list[str]: ...


@dataclass(frozen=True)
class SyntheticDecisionStabilityAdapter:
    """Infrastructure-only deterministic perturbation check; it has no FHE semantics."""

    identifier: str = "synthetic-decision-stability-v1"
    supports_computational_resume: bool = False

    def run(self, config: dict[str, Any], output_directory: Path) -> list[str]:
        parameters = config["parameters"]
        seed = parameters.get("seed")
        threshold = parameters.get("threshold")
        sample_size = parameters.get("sample_size")
        if not isinstance(seed, int) or not isinstance(threshold, (int, float)) or not isinstance(sample_size, int):
            raise ValueError("synthetic adapter requires integer seed/sample_size and numeric threshold")
        if not 0 < float(threshold) < 1 or not 1 <= sample_size <= 10_000:
            raise ValueError("synthetic adapter parameters are out of the allowed infrastructure range")
        rng = random.Random(seed)
        baseline = [round(rng.uniform(0.01, 0.99), 8) for _ in range(sample_size)]
        perturbed = [round(min(1.0, max(0.0, value + rng.uniform(-0.015, 0.015))), 8) for value in baseline]
        errors = [abs(left - right) for left, right in zip(baseline, perturbed)]
        classes_equal = [(left <= threshold) == (right <= threshold) for left, right in zip(baseline, perturbed)]
        metrics = {
            "scope": "synthetic infrastructure validation only; not credit, FHE, CKKS, TFHE, or policy evidence",
            "sample_size": sample_size,
            "threshold_illustrative": float(threshold),
            "mae": sum(errors) / len(errors),
            "rmse": math.sqrt(sum(error * error for error in errors) / len(errors)),
            "max_absolute_error": max(errors),
            "class_agreement": sum(classes_equal) / len(classes_equal),
        }
        write_json_atomic(output_directory / "metrics.json", metrics)
        write_json_atomic(output_directory / "adapter_output.json", {"baseline": baseline, "perturbed": perturbed, "note": "synthetic vectors for executor validation only"})
        return ["metrics.json", "adapter_output.json"]


@dataclass(frozen=True)
class HistoricalUciPlaintextBaselineAdapter:
    """Faithful isolated implementation of the historical 01_baseline.py behavior."""

    identifier: str = "hist01-uci-plaintext-baseline-v1"
    supports_computational_resume: bool = False

    def run(self, config: dict[str, Any], output_directory: Path) -> list[str]:
        import hashlib

        import pandas as pd
        from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
        from sklearn.model_selection import train_test_split
        from sklearn.tree import DecisionTreeClassifier

        from ..policies import cutoff

        parameters = config["parameters"]
        resolved_inputs = config.get("_resolved_input_paths", {})
        features = pd.read_csv(resolved_inputs.get("features", Path(parameters["data_root"]) / parameters["features_file"]))
        target = pd.read_csv(resolved_inputs.get("target", Path(parameters["data_root"]) / parameters["target_file"])).iloc[:, 0].astype(int)
        selected = features.select_dtypes(include="number").drop(columns=parameters["drop_columns"], errors="ignore")
        split = parameters["split"]
        seed = parameters["seed"]
        X_train, X_hold, y_train, y_hold = train_test_split(selected, target, test_size=split["first_test_size"], stratify=target, random_state=seed)
        X_val, X_test, y_val, y_test = train_test_split(X_hold, y_hold, test_size=split["second_test_size"], stratify=y_hold, random_state=seed)
        model_parameters = parameters["model"]
        model = DecisionTreeClassifier(max_depth=model_parameters["max_depth"], min_samples_leaf=model_parameters["min_samples_leaf"], random_state=model_parameters["random_state"])
        model.fit(X_train, y_train)
        scores = model.predict_proba(X_test)[:, 1]
        threshold = parameters["policy"]["threshold"]
        metrics = {
            "scope": "historical UCI plaintext baseline; not Freddie Mac, FHE, or production underwriting",
            "n_train": len(X_train), "n_validation": len(X_val), "n_test": len(X_test),
            "roc_auc": roc_auc_score(y_test, scores), "average_precision": average_precision_score(y_test, scores),
            "brier": brier_score_loss(y_test, scores), "approval_rate_at_0.2": float(cutoff(scores, threshold).mean()),
        }
        split_hash = lambda index: hashlib.sha256(",".join(map(str, index.tolist())).encode("utf-8")).hexdigest()
        split_summary = {"feature_names": list(selected.columns), "feature_count": len(selected.columns), "train_index_hash": split_hash(X_train.index), "validation_index_hash": split_hash(X_val.index), "test_index_hash": split_hash(X_test.index), "model_parameters": model.get_params(), "seed": seed, "historical_script": "experiments/01_baseline.py"}
        predictions = pd.DataFrame({"y_true": y_test.to_numpy(), "score": scores, "approved_at_0_2": cutoff(scores, threshold)})
        write_json_atomic(output_directory / "metrics.json", metrics)
        write_json_atomic(output_directory / "split_summary.json", split_summary)
        predictions.to_csv(output_directory / "predictions.csv", index=False)
        return ["metrics.json", "split_summary.json", "predictions.csv"]


@dataclass(frozen=True)
class LegacyReportImportAdapter:
    """Import a legacy JSON report without running its historical experiment."""

    identifier: str = "legacy-report-import-v1"
    supports_computational_resume: bool = False

    def run(self, config: dict[str, Any], output_directory: Path) -> list[str]:
        import hashlib
        import json

        source = Path(config["_resolved_input_paths"]["legacy_report"])
        raw = source.read_bytes()
        report = json.loads(raw.decode("utf-8"))
        write_json_atomic(output_directory / "imported_report.json", report)
        write_json_atomic(output_directory / "import_record.json", {
            "kind": "legacy_artifact_import",
            "source_path": str(config["input_artifacts"][0]["path"]),
            "imported_sha256": hashlib.sha256(raw).hexdigest(),
            "hash_semantics": "calculated during import; not recorded by the historical execution",
            "available_metadata": sorted(report.keys()) if isinstance(report, dict) else [],
            "missing_metadata": config["parameters"]["known_missing_metadata"],
            "provenance_limitations": config["parameters"]["provenance_limitations"],
        })
        return ["imported_report.json", "import_record.json"]


@dataclass(frozen=True)
class CvmInventoryAdapter:
    """Run a bounded, registered CVM inventory validation over declared members only."""

    identifier: str = "cvm-inventory-v1"
    supports_computational_resume: bool = False

    def run(self, config: dict[str, Any], output_directory: Path) -> list[str]:
        import csv
        import json
        import time

        from ..cvm_data import build_inventory, compare_inventories, flat_profiles, inventory_selected_members, inventory_summary, write_csv

        parameters = config["parameters"]
        scope = parameters.get("execution_scope")
        if scope not in {"incremental_validation", "definitive_full"}:
            raise ValueError("CVM adapter requires an approved execution_scope")
        selected = parameters.get("selected_members")
        if scope == "incremental_validation" and (not isinstance(selected, list) or not selected):
            raise ValueError("CVM validation requires an explicit non-empty selected_members list")
        raw_root = Path(config["_resolved_input_paths"]["cvm_root_marker"]).parent
        log_path = output_directory / "execution.log"
        started = time.perf_counter()
        with log_path.open("w", encoding="utf-8") as log:
            log.write(f"CVM inventory started scope={scope}\n")
            if scope == "incremental_validation":
                log.write(f"selected_members={len(selected)}\n")
            try:
                data = inventory_selected_members(raw_root, selected) if scope == "incremental_validation" else build_inventory(raw_root, verbose=True)
                profiles = flat_profiles(data)
                issues = [
                    {"source_archive": profile.get("source_archive"), "zip_member": profile.get("zip_member", profile.get("member")),
                     "severity": "error" if profile.get("parsing_status") == "failed" else "warning",
                     "kind": issue.get("kind"), "line": issue.get("line"), "detail": issue.get("detail")}
                    for profile in profiles for issue in profile.get("parsing_issues", [])
                ]
                (output_directory / "inventory.json").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
                fields = sorted({key for profile in profiles for key in profile})
                with (output_directory / "inventory.csv").open("w", encoding="utf-8", newline="") as stream:
                    writer = csv.DictWriter(stream, fieldnames=fields)
                    writer.writeheader()
                    for profile in profiles:
                        writer.writerow({key: json.dumps(value, ensure_ascii=False) if isinstance(value, (dict, list)) else value for key, value in profile.items()})
                with (output_directory / "inventory_issues.csv").open("w", encoding="utf-8", newline="") as stream:
                    writer = csv.DictWriter(stream, fieldnames=["source_archive", "zip_member", "severity", "kind", "line", "detail"])
                    writer.writeheader(); writer.writerows(issues)
                summary = inventory_summary(data) | {"execution_scope": scope, "selected_members": len(selected) if isinstance(selected, list) else None,
                                                       "elapsed_seconds": time.perf_counter() - started,
                                                       "status": "FAILED" if any(issue["severity"] == "error" for issue in issues) else "COMPLETED_WITH_WARNINGS" if issues else "COMPLETED"}
                write_json_atomic(output_directory / "inventory_summary.json", summary)
                if scope == "definitive_full":
                    before_path = Path(config["_resolved_input_paths"]["inventory_before_br04"])
                    corrected_path = Path(config["_resolved_input_paths"]["inventory_br04"])
                    before = json.loads(before_path.read_text(encoding="utf-8"))
                    corrected = json.loads(corrected_path.read_text(encoding="utf-8"))
                    comparison = compare_inventories(corrected, data)
                    write_csv(output_directory / "inventory_diff.csv", comparison["changes"])
                    expected_archives = parameters["expected_archives"]
                    expected_members = parameters["expected_csv_members"]
                    def all_text(column: str) -> bool:
                        return all(column not in profile["columns"] or (profile["semantic_types"].get(column) == "string" and profile["effective_read_types"].get(column) == "string") for profile in profiles)
                    validation = {
                        "schema_version": "1.0", "scope": "definitive full CVM inventory validation",
                        "historical_reference_sha256": {"inventory_before_br04": __import__("hashlib").sha256(before_path.read_bytes()).hexdigest(), "inventory_br04": __import__("hashlib").sha256(corrected_path.read_bytes()).hexdigest()},
                        "reconciliation": {"expected_archives": expected_archives, "observed_archives": len(data["archives"]), "expected_csv_members": expected_members, "observed_csv_members": len(profiles), "historical_rows": sum(p.get("rows", 0) for p in flat_profiles(corrected)), "observed_rows": sum(p.get("rows", 0) for p in profiles)},
                        "criteria": [
                            {"id": "archive_count", "status": "PASS" if len(data["archives"]) == expected_archives else "FAIL"},
                            {"id": "member_count", "status": "PASS" if len(profiles) == expected_members else "FAIL"},
                            {"id": "parsing", "status": "PASS" if not any(p["parsing_status"] == "failed" for p in profiles) else "FAIL"},
                            {"id": "identifier_quality", "status": "PASS" if all(p.get("company_identifier") is None or p.get("identifier_quality") for p in profiles) else "FAIL"},
                            {"id": "text_identifiers_and_accounts", "status": "PASS" if all_text("CD_CVM") and all_text("CNPJ_CIA") and all_text("CD_CONTA") and all_text("DS_CONTA") else "FAIL"},
                            {"id": "structured_provenance", "status": "PASS" if all(p.get("source_archive") and p.get("zip_member") and p.get("family") and p.get("file_year") for p in profiles) else "FAIL"},
                            {"id": "statistic_states", "status": "PASS" if all(p.get("statistic_states") for p in profiles) else "FAIL"},
                        ],
                        "comparison_summary": {key: comparison[key] for key in ("before", "after", "delimiter_changes", "company_count_changes", "schema_changes", "integrity_changes")},
                    }
                    write_json_atomic(output_directory / "inventory_validation.json", validation)
                log.write(f"profiles={len(profiles)} issues={len(issues)} elapsed_seconds={summary['elapsed_seconds']:.6f}\n")
                if summary["status"] == "FAILED":
                    raise RuntimeError("CSV parsing failure recorded; run cannot be completed")
            except Exception as error:
                log.write(f"status=FAILED error={type(error).__name__}\n")
                raise
            log.write("status=COMPLETED\n")
        names = ["inventory.json", "inventory.csv", "inventory_summary.json", "inventory_issues.csv", "execution.log"]
        return [*names, "inventory_diff.csv", "inventory_validation.json"] if scope == "definitive_full" else names


@dataclass(frozen=True)
class FreddieMacDecisionTreeAdapter:
    identifier: str = "freddie-mac-decision-tree-v1"
    supports_computational_resume: bool = False

    def run(self, config: dict[str, Any], output_directory: Path) -> list[str]:
        from .freddie_tree import run_n01
        return run_n01(config, output_directory)


@dataclass(frozen=True)
class CvmAccountingAdapter:
    identifier: str = "cvm-accounting-v1"
    supports_computational_resume: bool = False

    def run(self, config: dict[str, Any], output_directory: Path) -> list[str]:
        from .cvm_accounting import run_accounting
        return run_accounting(config, output_directory)


@dataclass(frozen=True)
class CvmCkksAdapter:
    identifier: str = "cvm-ckks-affine-v1"
    supports_computational_resume: bool = False

    def run(self, config: dict[str, Any], output_directory: Path) -> list[str]:
        from .cvm_ckks import run_ckks
        return run_ckks(config, output_directory)


@dataclass(frozen=True)
class CvmTfheAdapter:
    identifier: str = "cvm-tfhe-affine-v1"
    supports_computational_resume: bool = False

    def run(self, config: dict[str, Any], output_directory: Path) -> list[str]:
        from .cvm_tfhe import run_tfhe
        return run_tfhe(config, output_directory)


@dataclass(frozen=True)
class FreddieSensitivityAdapter:
    identifier: str = "freddie-sensitivity-v1"
    supports_computational_resume: bool = False

    def run(self, config: dict[str, Any], output_directory: Path) -> list[str]:
        from .freddie_sensitivity import run_sensitivity
        return run_sensitivity(config, output_directory)


@dataclass(frozen=True)
class CkksLinearRegressionAdapter:
    """Run a bounded real-CKKS validation without importing CKKSML at module load."""

    identifier: str = "ckks-linear-regression-v1"
    supports_computational_resume: bool = False

    def run(self, config: dict[str, Any], output_directory: Path) -> list[str]:
        import time

        import numpy as np
        from sklearn.datasets import load_diabetes
        from sklearn.linear_model import LinearRegression as SklearnLinearRegression
        from sklearn.model_selection import train_test_split

        from ckksml import __version__ as ckksml_version
        from ckksml.sklearn import LinearRegression

        from ..ckks_validation import error_summary, regression_quality

        parameters = config["parameters"]
        batch_sizes = parameters.get("inference_sample_sizes")
        if batch_sizes not in ([1], [1, 2, 4, 8, 16]):
            raise ValueError("CK01 accepts only the bounded batch schedule [1] or [1, 2, 4, 8, 16]")
        seed = parameters["seed"]
        X, y = load_diabetes(return_X_y=True)
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=parameters["test_size"], random_state=seed
        )

        started = time.perf_counter()
        reference_model = SklearnLinearRegression().fit(X_train, y_train)
        training_seconds = time.perf_counter() - started
        adapted_model = LinearRegression.from_sklearn_model(reference_model)

        started = time.perf_counter()
        circuit = adapted_model.compile(X_train)
        compilation_seconds = time.perf_counter() - started
        started = time.perf_counter()
        adapted_model.keygen()
        key_generation_seconds = time.perf_counter() - started

        from ..ckks_validation import relative_error
        batch_results = []
        for size in batch_sizes:
            sample = X_test[:size]
            reference_output = reference_model.predict(sample)
            adapted_output = adapted_model.predict(sample, fhe="disable")
            simulated_output = adapted_model.predict(sample, fhe="simulate")
            simulation_timing = dict(adapted_model.last_run_)
            started = time.perf_counter()
            fhe_output = adapted_model.predict(sample, fhe="execute")
            execute_total_seconds = time.perf_counter() - started
            execute_timing = dict(adapted_model.last_run_)
            batch_results.append({
                "n_samples": size, "reference_prediction": reference_output.tolist(),
                "fhe_decrypted_prediction": fhe_output.tolist(),
                "fidelity": {"reference_vs_adapted_disable": error_summary(adapted_output, reference_output),
                             "adapted_disable_vs_simulate": error_summary(simulated_output, adapted_output),
                             "simulate_vs_fhe_execute": error_summary(fhe_output, simulated_output),
                             "reference_vs_fhe_execute": error_summary(fhe_output, reference_output),
                             "relative_reference_vs_fhe_execute": relative_error(fhe_output, reference_output)},
                "timing": {"execute_total": execute_total_seconds, **execute_timing},
                "simulation": simulation_timing,
            })
        final = batch_results[-1]

        full_reference = reference_model.predict(X_test)
        metrics = {
            "scope": "technical CKKSML/OpenFHE regression validation; not financial-risk evidence",
            "dataset": "sklearn.datasets.load_diabetes",
            "n_train": int(len(X_train)),
            "n_test": int(len(X_test)),
            "n_fhe_samples": int(batch_sizes[-1]),
            "predictive_quality_reference_test": regression_quality(y_test, full_reference),
            "execution_evidence": {
                "requested_mode": "execute",
                "reported_mode": final["timing"].get("mode"),
                "backend": "OpenFHEBackend (CKKSML implementation)",
                "input_ciphertexts_per_group": final["timing"].get("input_ciphertexts_per_group"),
                "output_ciphertexts_per_group": final["timing"].get("output_ciphertexts_per_group"),
                "groups": final["timing"].get("n_groups"),
                "backend_operation_counts": final["timing"].get("op_counts"),
                "context_and_keys_reused_across_batches": True,
            },
        }
        fidelity = {"output_semantics": "regression prediction", "batches": batch_results,
                    "error_definition": "observed minus reference; all summaries use absolute values except RMSE"}
        timings = {
            "training": training_seconds,
            "compilation": compilation_seconds,
            "key_generation": key_generation_seconds,
            "batches": [{"n_samples": item["n_samples"], "timing": item["timing"]} for item in batch_results],
            "measurement_boundary": "in-process perf_counter; execute timing includes encryption, OpenFHE evaluation and decryption",
            "peak_ram": "not isolated by CKKSML API in this run",
        }
        ckks_configuration = {
            "ckksml_version": ckksml_version,
            "circuit": circuit.describe(),
            "key_sizes_bytes": circuit.key_sizes(),
            "parameter_origin": "CKKSML defaults selected by compile; no security reduction",
            "security_note": "security_level is reported by circuit.describe; this experiment does not alter it",
        }
        write_json_atomic(output_directory / "metrics.json", metrics)
        write_json_atomic(output_directory / "fidelity.json", fidelity)
        write_json_atomic(output_directory / "timings.json", timings)
        write_json_atomic(output_directory / "ckks_configuration.json", ckks_configuration)
        return ["metrics.json", "fidelity.json", "timings.json", "ckks_configuration.json"]


@dataclass(frozen=True)
class CkksModelAdapter:
    """Bounded, registered CKKS executions for the next supported models."""

    identifier: str = "ckks-model-validation-v1"
    supports_computational_resume: bool = False

    def run(self, config: dict[str, Any], output_directory: Path) -> list[str]:
        import time
        import pandas as pd
        from sklearn.datasets import load_diabetes
        from sklearn.ensemble import RandomForestRegressor as SkRandomForestRegressor
        from sklearn.linear_model import LogisticRegression as SkLogisticRegression
        from sklearn.metrics import accuracy_score
        from sklearn.model_selection import train_test_split
        from sklearn.preprocessing import StandardScaler
        from sklearn.tree import DecisionTreeClassifier as SkDecisionTreeClassifier
        from ckksml.sklearn import DecisionTreeClassifier, LogisticRegression, RandomForestRegressor
        from ..ckks_validation import classification_quality, error_summary, regression_quality, relative_error

        p = config["parameters"]; kind = p["model_kind"]; seed = p["seed"]
        if p.get("batch_sizes") not in ([1], [1, 2]):
            raise ValueError("costly CKKS models accept only [1] or [1, 2] in this validation phase")
        if kind in {"tree", "logistic"}:
            X = pd.read_csv("data/raw/features.csv").select_dtypes(include="number").drop(columns=["ID"], errors="ignore").to_numpy(float)
            y = pd.read_csv("data/raw/target.csv").iloc[:, 0].astype(int).to_numpy()
            X_train, X_hold, y_train, y_hold = train_test_split(X, y, test_size=.4, stratify=y, random_state=seed)
            _, X_test, _, y_test = train_test_split(X_hold, y_hold, test_size=.5, stratify=y_hold, random_state=seed)
            if kind == "tree":
                reference = SkDecisionTreeClassifier(max_depth=3, min_samples_leaf=100, random_state=seed).fit(X_train, y_train)
                adapted = DecisionTreeClassifier.from_sklearn_model(reference, n_bits=p.get("n_bits", 6))
                X_calib, X_eval = X_train, X_test
            else:
                scaler = StandardScaler().fit(X_train); X_calib, X_eval = scaler.transform(X_train), scaler.transform(X_test)
                reference = SkLogisticRegression(max_iter=1000, random_state=seed).fit(X_calib, y_train)
                adapted = LogisticRegression.from_sklearn_model(reference, fhe_output="proba")
            reference_proba = reference.predict_proba(X_eval); reference_label = reference.predict(X_eval)
            predictive = classification_quality(y_test, reference_proba, reference_label)
        elif kind in {"rf", "xgb"}:
            X, y = load_diabetes(return_X_y=True)
            X_train, X_eval, y_train, y_test = train_test_split(X, y, test_size=.2, random_state=seed)
            X_calib = X_train
            if kind == "rf":
                reference = SkRandomForestRegressor(n_estimators=2, max_depth=2, random_state=seed, n_jobs=1).fit(X_train, y_train)
                adapted = RandomForestRegressor.from_sklearn_model(reference, n_bits=p.get("n_bits", 6))
            else:
                from xgboost import XGBRegressor
                from ckksml.xgboost import XGBRegressor as CkksXGBRegressor
                reference = XGBRegressor(n_estimators=2, max_depth=2, learning_rate=.1, objective="reg:squarederror", n_jobs=1, random_state=seed).fit(X_train, y_train)
                adapted = CkksXGBRegressor.from_sklearn_model(reference, n_bits=p.get("n_bits", 6))
            predictive = regression_quality(y_test, reference.predict(X_eval))
        else:
            raise ValueError("unknown CKKS model kind")
        t0=time.perf_counter(); circuit=adapted.compile(X_calib); compilation=time.perf_counter()-t0
        t0=time.perf_counter(); adapted.keygen(); keygen=time.perf_counter()-t0
        batches=[]
        for size in p["batch_sizes"]:
            sample=X_eval[:size]
            if kind in {"tree", "logistic"}:
                ref=reference.predict_proba(sample); disabled=adapted.predict_proba(sample, fhe="disable")
                sim=adapted.predict_proba(sample, fhe="simulate"); sim_labels=adapted.classes_[sim.argmax(axis=1)]
                t0=time.perf_counter(); fhe=adapted.predict_proba(sample, fhe="execute"); elapsed=time.perf_counter()-t0
                fhe_labels=adapted.classes_[fhe.argmax(axis=1)]; execute=dict(adapted.last_run_)
                extra={"class_agreement_reference_vs_fhe":float(accuracy_score(reference.predict(sample), fhe_labels)), "simulation_classes":sim_labels.tolist(), "fhe_classes":fhe_labels.tolist()}
            else:
                ref=reference.predict(sample); disabled=adapted.predict(sample, fhe="disable"); sim=adapted.predict(sample, fhe="simulate")
                t0=time.perf_counter(); fhe=adapted.predict(sample, fhe="execute"); elapsed=time.perf_counter()-t0; execute=dict(adapted.last_run_); extra={"relative_reference_vs_fhe":relative_error(fhe,ref)}
            batches.append({"n_samples":size,"reference":ref.tolist(),"fhe_decrypted":fhe.tolist(),"reference_vs_disable":error_summary(disabled,ref),"disable_vs_simulate":error_summary(sim,disabled),"simulate_vs_fhe":error_summary(fhe,sim),"reference_vs_fhe":error_summary(fhe,ref),"execute_total":elapsed,"execute":execute,**extra})
        last=batches[-1]
        write_json_atomic(output_directory / "metrics.json", {"scope":"bounded technical CKKS validation; not financial-risk evidence","model_kind":kind,"n_train":len(X_train),"n_test":len(X_eval),"predictive_quality_reference_test":predictive,"execution_evidence":{"mode":last["execute"].get("mode"),"backend":"OpenFHEBackend","input_ciphertexts":last["execute"].get("input_ciphertexts_per_group"),"output_ciphertexts":last["execute"].get("output_ciphertexts_per_group")}})
        write_json_atomic(output_directory / "fidelity.json", {"batches":batches,"output_semantics":"probabilities for classifiers; predictions for regressors"})
        write_json_atomic(output_directory / "timings.json", {"compilation":compilation,"key_generation":keygen,"batches":[{"n_samples":b["n_samples"],"execute_total":b["execute_total"],"encrypt":b["execute"].get("encrypt"),"server":b["execute"].get("server"),"decrypt":b["execute"].get("decrypt")} for b in batches]})
        write_json_atomic(output_directory / "ckks_configuration.json", {"circuit":circuit.describe(),"key_sizes_bytes":circuit.key_sizes(),"security_note":"defaults retained; no reduction of security level"})
        return ["metrics.json","fidelity.json","timings.json","ckks_configuration.json"]


ADAPTERS: dict[str, Adapter] = {
    SyntheticDecisionStabilityAdapter.identifier: SyntheticDecisionStabilityAdapter(),
    HistoricalUciPlaintextBaselineAdapter.identifier: HistoricalUciPlaintextBaselineAdapter(),
    LegacyReportImportAdapter.identifier: LegacyReportImportAdapter(),
    CvmInventoryAdapter.identifier: CvmInventoryAdapter(),
    FreddieMacDecisionTreeAdapter.identifier: FreddieMacDecisionTreeAdapter(),
    CvmAccountingAdapter.identifier: CvmAccountingAdapter(),
    CvmCkksAdapter.identifier: CvmCkksAdapter(),
    CvmTfheAdapter.identifier: CvmTfheAdapter(),
    FreddieSensitivityAdapter.identifier: FreddieSensitivityAdapter(),
    CkksLinearRegressionAdapter.identifier: CkksLinearRegressionAdapter(),
    CkksModelAdapter.identifier: CkksModelAdapter(),
}


def get_adapter(identifier: str) -> Adapter | None:
    return ADAPTERS.get(identifier)
