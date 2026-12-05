# CK01 — LinearRegression com CKKSML

Validação **PRELIMINARY** de inferência CKKS real com `LinearRegression`, no
dataset Diabetes distribuído pelo scikit-learn. O dataset é público, real e
pequeno; é usado apenas como carga técnica de regressão, sem relação com risco
financeiro empresarial, concessão de crédito ou os dados CVM.

O experimento treina `sklearn.linear_model.LinearRegression` em texto claro,
preserva essa instância como referência e usa
`ckksml.sklearn.LinearRegression.from_sklearn_model` para adaptar uma cópia do
mesmo modelo. A calibração usa exclusivamente o split de treino. A avaliação
completa a qualidade preditiva é feita na partição de teste, e a execução CKKS
real começa com uma única observação predefinida (`test[:1]`).

```bash
PYTHONPATH=src .venv-ckks/bin/python -m fhe_credit.experiments plan \
  --config experiments/02_library_validation/CK01_ckks_linear_regression/config.yaml
PYTHONPATH=src .venv-ckks/bin/python -m fhe_credit.experiments run \
  --config experiments/02_library_validation/CK01_ckks_linear_regression/config.yaml --execute
```

O Run ID retornado identifica os artefatos privados em `results/runs/`. O
adaptador persiste `metrics.json`, `fidelity.json`, `ckks_configuration.json` e
`timings.json`; não persiste chaves, ciphertexts, modelo serializado ou
predições individuais. Para o mesmo Run ID:

```bash
PYTHONPATH=src .venv-ckks/bin/python -m fhe_credit.experiments verify --run-id RUN_ID
PYTHONPATH=src .venv-ckks/bin/python -m fhe_credit.experiments analyze --run-id RUN_ID
```

`fhe="disable" chama o estimador sklearn encapsulado; `fhe="simulate"` usa o
programa CKKS com backend NumPy; `fhe="execute"` cifra, avalia com OpenFHE e
decifra localmente. A evidência de execução real inclui o modo `execute`, a
configuração do circuito, contagens de ciphertexts e operações registradas pelo
backend OpenFHE.

Execução inicial concluída: Run ID
`run-20261205T010628500516Z-4c088e65e6584de0a0e6090a70790ff2`, com manifesto
íntegro. Em uma observação, a referência e a simulação coincidiram; a diferença
absoluta entre referência e execução CKKS decriptada foi 0,0020279578. Esse
resultado é uma verificação técnica pontual, não um benchmark ou uma métrica de
qualidade financeira.
