# BR04-B — validação da infraestrutura de execução científica

## Decisão

BR04-C **não foi iniciado**. A infraestrutura foi validada em uma execução
incremental, privada e rastreável, com Run ID
`run-20261207T134458245174Z-e8f329d7d9bf42fca8b2c6d0a4113f18`.

O executor, Run ID, manifest imutável, configuração efetiva, ambiente, hashes,
transições de estado, bloqueio concorrente e diretório de resultados existentes
foram reutilizados. Não foi criada infraestrutura paralela. O novo adaptador
registrado apenas conecta o inventário CVM a esse executor.

## Evidência incremental

A execução leu seis membros reais de quatro ZIPs locais, sem download: BPA
consolidado de 2010, DRE consolidada de 2025, parecer DFP 2026, composição de
capital DFP 2026, DFC MD consolidada vazia de 2026 e BPP consolidado ITR 2023.
Foram observadas 396.294 linhas em 35,31 s e nenhuma falha ou advertência de
parsing. O arquivo DFC MD vazio teve `rows=0` e `companies=0`, sem ser
classificado como falha. Parecer e composição usaram `CNPJ_CIA`; os demais,
`CD_CVM`.

O manifesto registra horários UTC, commit, working tree sujo, configuração,
ambiente, versões de pacotes, hashes das cinco entradas declaradas e hashes dos
sete artefatos requeridos. A verificação posterior do Run ID retornou
`COMPLETED` e hashes válidos.

## Matriz de aceitação

| Critério | Status | Evidência |
| --- | --- | --- |
| Run ID, estado e horários UTC | PASS | `manifest.json` da execução incremental |
| Configuração, ambiente, Git e hashes | PASS | `effective_config.json`, `environment.json` e manifesto |
| Log e artefatos de saída | PASS | `execution.log`, inventário JSON/CSV, resumo e issues |
| Parsing explícito e tipos separados | PASS | `inferred_types`, `semantic_types`, `effective_read_types`, `parsing_status` |
| CNPJ/CD_CVM, vazio e zero | PASS | seis membros reais da validação incremental |
| Interrupção/falha sem sucesso | PASS | testes automatizados do executor para `FAILED` e `INTERRUPTED` |
| Hashes das 33 entradas de BR04-C | PASS (planejamento) | configuração BR04-C declara cadastro e 33 ZIPs |
| Execução completa 33 ZIPs/608 membros | NOT_APPLICABLE | proibida nesta etapa; requer autorização BR04-C |
| Comparação final e critérios BR04 | NOT_APPLICABLE | dependem da futura execução completa |

## Preparação de BR04-C

A configuração definitiva está em
`configs/experiments/cvm_inventory_br04c.yaml`; ela declara 33 ZIPs, o cadastro
e a expectativa de 608 membros CSV. O comando, a ser usado somente após nova
autorização, é:

```bash
PYTHONPATH=. python3 -m src.fhe_credit.experiments --project-root . run \
  --config configs/experiments/cvm_inventory_br04c.yaml --execute
```

Como referência empírica local, `inventory_br04.json` registra 2.911,387 s para
uma execução anterior de 33 ZIPs. A nova execução deve ser planejada para pelo
menos essa ordem de grandeza, mais o cálculo de hashes e a escrita de artefatos;
não há estimativa precisa validada ainda. No momento da validação havia cerca de
24 GB livres. A execução lê os insumos e grava somente resultados novos, mas a
suficiência desse espaço para os artefatos finais deve ser reavaliada imediatamente
antes de BR04-C.

## Pendências e bloqueadores

- Autorizar explicitamente BR04-C.
- Executar todos os 33 ZIPs e 608 membros sem falhas não tratadas.
- Produzir e revisar a comparação contra `inventory_br04.json`.
- Validar os hashes finais das entradas e saídas e classificar as inconsistências.
- Não liberar BR05 antes desses passos.
