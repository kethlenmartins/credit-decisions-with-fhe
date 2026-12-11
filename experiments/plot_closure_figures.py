"""Generate aggregate research figures from existing private result artifacts."""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "artigo/assets"
N01 = ROOT / "experiments/04_numerical_fidelity/N01_freddie_mac_decision_tree/results/analyses/run-20261127T234733877676Z-e3206070d8354379b66aeb798aa2d2ab/n01_full_test_3_12_policies.json"
TFHE = ROOT / "experiments/07_tfhe_ckks_brazilian_finance/results/runs/run-20261211T202932188213Z-ad855065462442c780d9d76e1c72b23a/tfhe_results.json"


def save(fig, stem: str) -> None:
    ASSETS.mkdir(parents=True, exist_ok=True)
    for suffix in ("svg", "png"):
        path = ASSETS / f"{stem}.{suffix}"
        fig.savefig(path, dpi=180, bbox_inches="tight")
        if suffix == "svg":
            path.write_text("\n".join(line.rstrip() for line in path.read_text(encoding="utf-8").splitlines()) + "\n", encoding="utf-8")
    plt.close(fig)


def main() -> None:
    n01 = json.loads(N01.read_text(encoding="utf-8"))
    bits = list(range(3, 13))
    mae = [n01["results"][str(bit)]["metrics"]["mae"] for bit in bits]
    ddr = [n01["results"][str(bit)]["ddr"]["max"] for bit in bits]
    fig, axes = plt.subplots(2, 1, figsize=(7, 6), sharex=True)
    axes[0].plot(bits, mae, marker="o", color="#126782")
    axes[0].set_ylabel("MAE do escore")
    axes[0].grid(alpha=.25)
    axes[1].plot(bits, ddr, marker="o", color="#b95d16")
    axes[1].set_ylabel("DDR máxima")
    axes[1].set_xlabel("Bits de quantização")
    axes[1].set_xticks(bits)
    axes[1].grid(alpha=.25)
    fig.suptitle("Freddie Mac: fidelidade e decisão no teste de 2021 (n=49.916)")
    save(fig, "fig07_n01_precisao_20261211")

    tfhe = json.loads(TFHE.read_text(encoding="utf-8"))
    input_mae = [tfhe["precision_sweep"][str(bit)]["reference_vs_quantized_input_only"]["mae"] for bit in bits]
    adapted_mae = [tfhe["precision_sweep"][str(bit)]["reference_vs_adapted"]["mae"] for bit in bits]
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.plot(bits, input_mae, marker="o", label="Somente entradas quantizadas")
    ax.plot(bits, adapted_mae, marker="s", label="Modelo adaptado em claro")
    ax.set(xlabel="Bits de quantização", ylabel="MAE do score afim", title="CVM 2024: erro funcional no recorte corrigido (n=434)")
    ax.set_xticks(bits)
    ax.grid(alpha=.25)
    ax.legend()
    save(fig, "fig08_cvm_tfhe_precisao_20261211")


if __name__ == "__main__":
    main()
