# CK01–CK05 — validação de bibliotecas CKKS

| Unidade | Modelo | Escopo |
|---|---|---|
| [CK01](CK01_ckks_linear_regression/README.md) | Regressão linear | Dataset Diabetes, execução CKKS pontual |
| [CK02](CK02_ckks_decision_tree/analysis.ipynb) | Árvore de decisão | UCI, análise de run existente |
| [CK03](CK03_ckks_logistic_regression/analysis.ipynb) | Regressão logística | UCI, análise de run existente |
| [CK04](CK04_ckks_random_forest_regressor/analysis.ipynb) | Floresta | Diabetes, análise de run existente |
| [CK05](CK05_ckks_xgb_regressor/analysis.ipynb) | XGBoost | Diabetes, análise de run existente |

As configurações `config.yaml` ficam em cada unidade. Os notebooks e manifests registram seus Run IDs; CK02–CK05 têm evidência cifrada limitada a uma observação por configuração no fechamento documentado. Não são validação de crédito ou comparação estatística de arquiteturas. Os dados individuais e resultados cifrados permanecem locais.

O [smoke test sintético do executor](synthetic_executor_smoke/README.md) é uma unidade de infraestrutura separada dos estudos empíricos.
