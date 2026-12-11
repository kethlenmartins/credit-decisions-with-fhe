# N01 — árvore Freddie Mac: sklearn e Concrete ML

Experimento **EXPLORATORY**. O target é ocorrência observada de status de delinquency `>= 3` dentro de 12 meses desde a First Payment Date. Pré-pagamento (`01`) anterior ao horizonte é negativo; códigos `02`, `03`, `09`, `96`, códigos desconhecidos e seguimento menor que o horizonte são excluídos. Não é uma definição final de risco, nem valida concessão real.

Treino: 2015--2017; validação: 2019; teste exploratório: 2021. As sete features são numéricas de originação e códigos `999`/`9999` são tratados como ausentes. Medianas e clipping são ajustados apenas no treino.

```bash
PYTHONPATH=src .venv-fhe/bin/python -m fhe_credit.experiments run --config experiments/04_numerical_fidelity/N01_freddie_mac_decision_tree/config.yaml --execute
```

O run gera resultados privados por Run ID. Não versionar predições, modelo, dados nem artefatos FHE.

A campanha estratificada usa [`config_stratified.yaml`](config_stratified.yaml);
a sensibilidade de `p_error` usa [`config_sensitivity.yaml`](config_sensitivity.yaml).
[`analyze_full_test.py`](analyze_full_test.py) avalia os 49.916 escores em 3–12 bits;
[`decompose_components.py`](decompose_components.py) verifica a decomposição
por caminho/folha, e [`analyze_capacity.py`](analyze_capacity.py) calcula os cinco
cenários experimentais de capacidade fixa. As duas últimas análises derivam do
run estratificado, não possuem Run ID próprio do executor e guardam hashes das
entradas persistidas. Consulte o [handover](../../../artigo/handover-cientifico-2026-12-11.md)
para os resultados completos, definições e limites.
