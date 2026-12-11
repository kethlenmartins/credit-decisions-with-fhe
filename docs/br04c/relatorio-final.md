# BR04-C — validação final do inventário histórico CVM

## Integridade da execução

- Run ID: `run-20261211T195610950394Z-b77c11447572446c9dbe5dfb794cf559`; estado do manifesto: `COMPLETED`; `status.json` e `inventory_summary.json`: `COMPLETED`.
- Início: 2026-12-11T19:56:10.967237Z; término: 2026-12-11T21:11:08.549377Z; duração de parede: 4,497.582 s (74.96 min). O processamento interno registrou 4,497.469 s; a diferença cobre etapas externas ao cronômetro do inventário.
- Configuração efetiva: `configuration_id=cfg-br04c-cvm-inventory-v1`, `execution_scope=definitive_full`, 33 ZIPs e 608 membros esperados, adaptador `cvm-inventory-v1`, publicação `PRIVATE`. Consulte `effective_config.json` para a lista integral de entradas. Git `6289ee55201332b17aeda99df997232a0653bad4`, árvore suja `True`; hash do código efetivo `7b0554598fc0c0eccc34a3c911109b2bed393ec8486f954ba1f125af7c3385c6`.
- Ambiente registrado: CPython 3.12.3, Linux x86_64, CPU 13th Gen Intel(R) Core(TM) i5-1335U, 12 núcleos lógicos, 15.31 GiB instalados. Versões relevantes: Python acima, pandas 2.3.3, numpy 1.26.4, matplotlib 3.11.2. A lista integral de 88 entradas de pacotes está em `environment.json`.
- Hashes SHA-256: 46 verificados contra o manifesto (37 entradas, 9 saídas); 0 falhas. Detalhes em [verificação de hashes](verificacao-hashes.csv). O manifesto não contém hash de si próprio; a verificação prova igualdade dos bytes atuais com os hashes registrados, não autenticidade externa do manifesto.
- Processamento: 33 ZIPs válidos, 608 membros CSV concluídos, 68,119,565 linhas; 0 warnings/issues de parsing e 0 falhas registradas. `execution.log` confirma conclusão; não há erro registrado.

## Reconciliação com o inventário anterior

ZIPs 33 → 33; membros CSV 608 → 608; linhas DFP/ITR 68.119.565 → 68.119.565. As 608 chaves `(ZIP, membro)` coincidem; não houve inclusão ou exclusão. O cadastro tinha 2.682 linhas no inventário histórico, mas a saída BR04-C não inclui perfil cadastral: a linha cadastral foi apenas declarada e hasheada como entrada. Portanto, a igualdade da contagem cadastral **não foi verificada** nesta execução.

O `inventory_diff.csv` privado do run tem 526 diferenças, todas de tipo inferido de `CD_CONTA` e classificadas `requires_review`. O inventário anterior registrava `string`; a nova inferência captura valores de aparência numérica ou mistos, enquanto o tipo semântico e a leitura efetiva permanecem `string`. Não há mudança em linhas, esquema de colunas, delimitador, períodos ou contagem de empresas. A classificação requer esta interpretação explícita; o resumo automático com listas vazias de alterações estruturais não a substitui. Consulte [comparação tabular](comparacao-inventarios.csv).

## Critérios de aceitação BR04

| Critério histórico | Status | Evidência |
| --- | --- | --- |
| `comparison_keys` | PASS | 608 chaves ZIP/membro idênticas; totais reconciliados. |
| `delimiter_multicolumn` | PASS | 608 membros com delimitador `;`; 0 divergências de delimitador. |
| `company_counts` | PASS | 606 perfis observados; 2 zeros em membros vazios. |
| `cd_conta_existing` | PASS | Leitura efetiva textual de CD_CONTA nos perfis não vazios; tipos-campos.csv. |
| `identifier_semantics_existing` | PASS | Tipos inferidos, semânticos e efetivos separados; CD_CVM/CNPJ_CIA semânticos textuais. |
| `ds_conta_existing` | PASS | DS_CONTA com leitura efetiva textual; tipos-campos.csv. |
| `provenance` | PASS | Proveniência estruturada e SHA-256 do ZIP em cada perfil. |
| `silent_parsing_failures` | PASS | 608 completed, 0 issues, 0 failures; inventory_summary.json. |
| `zero_missing_failure_semantics` | PASS | statistic_states registra 606 observed e 2 zero_observed; tipos/estados separados. |
| `run_traceability` | PASS | Run ID, horários, configuração, ambiente, log e manifesto persistidos. |
| `raw_input_hashes_for_execution` | PASS | Hashes de entradas recalculados; verificacao-hashes.csv. |
| `historical_execution_tests` | NOT_VERIFIED | Manifesto não registra testes executados como parte do run histórico; testes atuais não provam isso retroativamente. |

## Decisão sobre BR05

**Não liberar BR05 com a evidência atual.** Os 11 critérios verificáveis acima passaram e os hashes atuais conferem, mas a contagem anual de empresas distintas e a reconciliação cadastral de 2.682 registros não estão demonstradas pela saída BR04-C. O décimo segundo critério permanece `NOT_VERIFIED`: não há registro de testes da própria execução histórica. Para um BR05 que dependa de população empresa-ano, confirmar união de identificadores por ano e ligação ao cadastro a partir de uma etapa própria, preservando este run. A conclusão do processo, sozinha, não constitui aprovação metodológica.

Veja [qualidade dos dados](qualidade-dados.md), [resumo por ano e documento](resumo-ano-documento.csv), [matriz CSV](matriz-criterios.csv) e [síntese para o artigo](../../artigo/sintese-dados-cvm-br04c.md).
