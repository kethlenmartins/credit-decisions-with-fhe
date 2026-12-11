# CVM 2023–2024 — função afim, TFHE e CKKS

Recorte técnico de DFP consolidadas locais da CVM, 2023 para calibração e
2024 para teste. Não é um modelo de inadimplência observado ou risco real.

```bash
PYTHONPATH=. .venv-fhe/bin/python experiments/07_tfhe_ckks_brazilian_finance/run.py prepare
timeout 180s env PYTHONPATH=. .venv-fhe/bin/python experiments/07_tfhe_ckks_brazilian_finance/run.py tfhe --samples 1
timeout 180s env PYTHONPATH=. .venv-ckks/bin/python experiments/07_tfhe_ckks_brazilian_finance/run.py ckks --samples 1
```

Os artefatos privados ficam em `results/runs/emergency-zmijewski-v1/`. O script
lê ZIPs locais, não baixa nem reexecuta inventário.

## Campanha corrigida de 11/12/2026

O bloco acima é histórico e usa `BPP[2]/TA`. A nova campanha usa `(BPP[2.01]+BPP[2.02])/TA` após validar descrições e identidades. Execute cada configuração pelo executor; os caminhos dos CSVs contábeis no YAML apontam para o Run ID já executado e devem ser atualizados somente se houver uma nova execução contábil validada:

```bash
PYTHONPATH=. venv/bin/python -m src.fhe_credit.experiments --project-root . run --config configs/experiments/cvm_accounting_2023_2024.yaml --execute
PYTHONPATH=. .venv-ckks/bin/python -m src.fhe_credit.experiments --project-root . run --config configs/experiments/cvm_ckks_affine_2024.yaml --execute
PYTHONPATH=. .venv-fhe/bin/python -m src.fhe_credit.experiments --project-root . run --config configs/experiments/cvm_tfhe_affine_2024.yaml --execute
```

Relatórios: [correção contábil](../../docs/relatorio-correcao-contabil-cvm.md),
[CKKS](../../docs/relatorio-ckks-cvm-2026-12-11.md),
[TFHE](../../docs/relatorio-tfhe-diagnostico-cvm-2026-12-11.md) e
[handover científico](../../artigo/handover-cientifico-2026-12-11.md).
O [notebook de análise](analysis.ipynb) consulta resultados existentes; CSVs por
companhia, predições e artefatos de biblioteca permanecem locais e privados.
