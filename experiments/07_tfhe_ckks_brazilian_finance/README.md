# Comparação emergencial TFHE--CKKS: Zmijewski em DFP/CVM

Recorte técnico mínimo de DFP consolidadas locais da CVM, 2023 para treino e
2024 para teste. Não é um modelo de inadimplência observado ou risco real.

```bash
PYTHONPATH=. .venv-fhe/bin/python experiments/07_tfhe_ckks_brazilian_finance/run.py prepare
timeout 180s env PYTHONPATH=. .venv-fhe/bin/python experiments/07_tfhe_ckks_brazilian_finance/run.py tfhe --samples 1
timeout 180s env PYTHONPATH=. .venv-ckks/bin/python experiments/07_tfhe_ckks_brazilian_finance/run.py ckks --samples 1
```

Os artefatos privados ficam em `results/runs/emergency-zmijewski-v1/`. O script
lê ZIPs locais, não baixa nem reexecuta inventário.
