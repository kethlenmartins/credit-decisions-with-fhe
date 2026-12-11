# Relatório de validação e pendências — 11/12/2026

## Validações executadas

| Verificação | Resultado observado |
|---|---|
| `PYTHONPATH=. venv/bin/python -m pytest -q` fora do sandbox | **50 passed in 11.89s** |
| Mesma suíte dentro do sandbox | 49 passaram, 1 falhou porque o kernel Jupyter não pôde abrir socket local (`PermissionError: Operation not permitted`); repetição fora do sandbox passou |
| `venv/bin/python -m py_compile` nos módulos e scripts novos/alterados | passou |
| `git diff --check` | passou |
| Validação de formato dos notebooks CK02–CK05, N01 e CVM; execução direta das células novas de leitura | seis notebooks válidos; status e agregados lidos dos respectivos artefatos |
| Verificação de hashes pelo executor | seis runs novos abaixo em `COMPLETED`, `valid: true` |

Os seis Run IDs verificados são:

| Escopo | Run ID |
|---|---|
| CVM contabilidade | `run-20261211T202049934063Z-dd9e79c45963446fb0dd24056e252d8d` |
| CVM CKKS 434 linhas | `run-20261211T202455768459Z-413df478bd7540768a187c6256d1daf8` |
| CVM TFHE e varredura | `run-20261211T202932188213Z-ad855065462442c780d9d76e1c72b23a` |
| N01 reprodução histórica | `run-20261211T203411348717Z-45ffe9ad0e164e0c9fdbe247d0e324e4` |
| N01 amostra estratificada | `run-20261211T203820804298Z-11a1806802134107b89b1b832e6ffe7b` |
| N01 sensibilidade `p_error` | `run-20261211T204315979322Z-0c753b83864b422eb03ea569b98bf391` |

As Figuras 7 e 8 foram geradas exclusivamente pelo script Python `experiments/plot_closure_figures.py`. SHA-256 dos PNGs: Figura 7 `02141dbd0d1cb923ad63f9e4d877d1ed1c18a8f766faa53e8778d785fef5acd6`; Figura 8 `192c837e78a43c7df6ae4cf8c17b11768284f011c40d67fd65fc33f6722ed49c`.

## Limitações materiais e tarefas abertas

1. O inventário histórico BR04-C continuava com manifesto `RUNNING` na última leitura desta sessão; seu diretório e processo não foram tocados. A validação definitiva dos 33 ZIPs e 608 membros depende da conclusão desse processo.
2. A análise N01 de políticas e varredura completa é derivada de um run registrado, mas o próprio arquivo `n01_full_test_3_12_policies.json` ainda não recebeu Run ID e manifesto próprios. O script e o Run ID fonte estão registrados no relatório Freddie Mac.
3. A decomposição N01 entre quantização de entrada, mudança de folha e arredondamento da saída não foi isolada por ablações causais. A matriz de folhas e os erros por bit são observacionais.
4. Na CVM histórica, a ablação separou o efeito da quantização de entrada em uma observação; o resíduo de pesos/operações/saída não foi decomposto. A varredura corrigida encontrou erros funcionais elevados em registros extremos.
5. A amostra FHE do N01 contém 12 observações, e a do CVM afim, 13. Nenhuma permite estimar taxa de falha criptográfica. A comparação de `p_error` tem apenas duas configurações e não mede relação geral de desempenho.
6. CKKS processou todas as 434 observações elegíveis de 2024, mas uma entrada foi recortada pela faixa calibrada em 2023. Uma faixa ampliada após inspeção do teste seria análise de sensibilidade posterior e deve ser rotulada assim.
7. Os notebooks CK02–CK05 expõem agregados reais de runs antigos de uma observação cada. N01 e CVM também foram atualizados com os novos Run IDs. A validação das células novas foi direta em Python; a suíte automatizada executou os notebooks históricos, sem reexecutar FHE nestes seis notebooks. CK02–CK05 não foram ampliados para uma avaliação estatística.
8. `artigo/protocolo-experimental.md`, `artigo/trabalhos-relacionados.md` e `artigo/matriz-bibliografica.csv` já estavam marcados como removidos antes desta campanha. A remoção não foi revertida. O adendo metodológico está em `docs/adendo-protocolo-2026-12-11.md`; uma revisão editorial deve decidir como reconciliar esses arquivos.
9. Os resultados não validam concessão real, predição de falência, causalidade ou rentabilidade. DFP/CVM contém demonstrações de companhias abertas; Freddie Mac contém empréstimos historicamente concedidos. A função ZMJ-T candidata não foi demonstrada como reprodução do modelo original de Zmijewski.
10. A triagem para arquivar documentação operacional de agentes não foi concluída. `docs/refactoring/` e `docs/dataset_audit/` contêm também decisões úteis à auditoria, e não foram removidos sem classificação.

Os CSVs por empresa, predições e ZIPs permanecem privados. O usuário autorizou posteriormente um commit local do material científico; não houve push ou PR.

## Arquivos criados ou alterados nesta campanha

- Apresentação e manuscrito: `README.md`, `artigo/artigo.md` e `experiments/07_tfhe_ckks_brazilian_finance/README.md`.
- Protocolo e relatórios: `docs/adendo-protocolo-2026-12-11.md`, `docs/matriz-fechamento-2026-12-11.md`, `docs/relatorio-correcao-contabil-cvm.md`, `docs/relatorio-freddie-mac-2026-12-11.md`, `docs/relatorio-ckks-cvm-2026-12-11.md`, `docs/relatorio-tfhe-diagnostico-cvm-2026-12-11.md` e este relatório.
- Implementação e registro: `src/fhe_credit/experiments/adapters.py`, `src/fhe_credit/experiments/cvm_accounting.py`, `src/fhe_credit/experiments/cvm_ckks.py`, `src/fhe_credit/experiments/cvm_tfhe.py`, `src/fhe_credit/experiments/freddie_tree.py`, `src/fhe_credit/experiments/freddie_sensitivity.py` e `experiments/registry.yaml`.
- Configurações e análise: `configs/experiments/cvm_accounting_2023_2024.yaml`, `configs/experiments/cvm_ckks_affine_2024.yaml`, `configs/experiments/cvm_tfhe_affine_2024.yaml`, `experiments/04_numerical_fidelity/N01_freddie_mac_decision_tree/config_stratified.yaml`, `config_sensitivity.yaml`, `analyze_full_test.py` e `experiments/plot_closure_figures.py`.
- Notebooks: `analysis.ipynb` em CK02, CK03, CK04, CK05 e `experiments/07_tfhe_ckks_brazilian_finance/`; `experiment_public.ipynb` em N01.
- Figuras: `artigo/assets/fig07_n01_precisao_20261211.{png,svg}` e `fig08_cvm_tfhe_precisao_20261211.{png,svg}`.

As alterações locais preexistentes em `docs/dados-cvm.md`, `src/fhe_credit/cvm_data.py`, `src/fhe_credit/experiments/executor.py`, `tests/test_cvm_data.py`, os três arquivos removidos em `artigo/` e os artefatos do BR04-C não foram alterados por esta campanha. A infraestrutura BR04-B/C de código, configuração e relatórios foi incluída no commit autorizado para manter o registro de experimentos coerente; as remoções e os artefatos da execução BR04-C não foram incluídos.
