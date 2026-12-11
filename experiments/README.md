# Índice dos experimentos

Cada unidade reúne seu contexto científico, configuração, notebook e resultados privados. Código reutilizável permanece em `src/fhe_credit/`; dados não são copiados para unidades experimentais.

O registro ativo está em `experiments/registry.yaml`. As unidades históricas são `HIST01` (baseline em claro), `HIST02` (smoke sintético FHE) e `HIST03` (smoke FHE UCI); scripts numerados históricos permanecem nos caminhos originais.

| Área | Unidades | Evidência pública |
|---|---|---|
| Validação de bibliotecas | [CK01–CK05](02_library_validation/README.md) | Runs técnicos CKKS de escopo limitado |
| Fidelidade numérica | [N01 Freddie Mac](04_numerical_fidelity/N01_freddie_mac_decision_tree/README.md) | [Resultados e políticas](../docs/relatorio-freddie-mac-2026-12-11.md) |
| Inventário de dados | [BR04-B/C CVM](05_cvm_data_inventory/README.md) | [Validação BR04-C](../docs/br04c/relatorio-final.md) |
| Contabilidade e FHE | [CVM 2023–2024](07_tfhe_ckks_brazilian_finance/README.md) | [Handover](../artigo/handover-cientifico-2026-12-11.md) |
| Histórico | [HIST01–HIST03](historical/README.md) | Baseline e smoke tests preservados |
| Auditoria de dados | [Scripts](dataset_audit/) | [Documentação](../docs/dataset_audit/README.md) |

`00_research_overview.ipynb`, `05_cvm_data_inventory.ipynb` e `06_cvm_accounting_audit.ipynb` são notebooks de navegação e análise. `01_baseline.py`, `02_fhe_smoke.py` e `03_fhe_uci_smoke.py` são scripts legados. [`plot_closure_figures.py`](plot_closure_figures.py) gera as Figuras 7 e 8 a partir dos JSONs locais identificados no artigo; não executa FHE.

Resultados ficam em `results/runs/` de cada unidade e são ignorados pelo Git. Use Run IDs explicitamente: o executor não escolhe a execução mais recente. A documentação, figuras e tabelas agregadas publicáveis são separadas dos resultados privados.

## Criar uma unidade futura

1. Defina um `experiment_id` estável, em minúsculas, no registro único `experiments/registry.yaml`.
2. Crie `experiments/<área>/<unidade>/` com `README.md`, `config.yaml`, `experiment.ipynb` a partir de `templates/experiment_template.ipynb` e `results/public/.gitkeep`.
3. Preserve no notebook o modo `analyze`, um Run ID explícito, proveniência, limitações e a separação entre resultados e análise derivada.
4. Declare a configuração com status, dependências, parâmetros já aprovados, entradas e classificação de publicação; valide com `validate` e planeje com `plan`.
5. Registre a unidade apontando para um adaptador explicitamente permitido. Reutilize o executor; YAML não pode escolher código arbitrário.
6. Execute somente com `--execute` quando houver autorização metodológica. Localize, verifique e analise o Run ID retornado antes de concluir.
7. Referencie artefatos de outra unidade pelo Run ID e hash verificado; não selecione a execução mais recente e não copie dados privados para o Git.
8. Documente conclusões como condicionais ao escopo, distinguindo resultado original, reprodução e análise derivada.
