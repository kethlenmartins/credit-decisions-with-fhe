# BR04 — validação final do inventário CVM corrigido

## Escopo e evidências

Esta verificação comparou, sem reprocessar dados brutos, os artefatos locais
`datasets/cvm/metadata/inventory_before_br04.json` e
`datasets/cvm/metadata/inventory_br04.json`. A chave de comparação é
`(nome do ZIP, membro CSV)`. Os hashes SHA-256 dos quatro artefatos de referência
e todos os resultados desta auditoria estão em
`results/cvm_audit/br04_validation/inventory_validation.json`.

O inventário original (`inventory.json`) e `inventory_before_br04.json` são
idênticos: SHA-256 `e00277670b09ec2dfda06f0864cdaf727ce7e43635204af88dbbef8bfa4c2106`.
O inventário corrigido possui SHA-256
`ed618ace12fa9c9877175f987273aa08b37169e69e9af7ebe0516425e74759db`.

## Resultado da comparação

| Métrica | Original | Corrigido |
| --- | ---: | ---: |
| ZIPs | 33 | 33 |
| Membros CSV | 608 | 608 |
| Linhas | 68.119.565 | 68.119.565 |
| Membros adicionados/removidos | 0/0 | 0/0 |

Foram persistidas 1.138 diferenças no CSV de auditoria. Todas têm uma causa
identificada: 561 registram apenas a inclusão do metadado de identificador;
527 registram `CD_CONTA` como texto; 47 recuperam empresas em arquivos de
parecer ou composição de capital por `CNPJ_CIA`; uma corrige delimitador, colunas
e períodos do parecer DFP 2026.

A causa raiz do problema de delimitador foi a predominância de vírgulas no texto
livre do parecer, que induzia a inferência genérica a ignorar o cabeçalho
separado por `;`. A causa raiz das contagens zero foi assumir `CD_CVM` em membros
que só expõem `CNPJ_CIA`. Não houve evidência de mudança de linhas nem de
arquivos de entrada entre os dois inventários.

## Critérios

Passaram: comparabilidade por ZIP/membro; delimitador nos 608 CSVs multicoluna;
contagens de empresa em membros com linhas; preservação observada de `CD_CONTA`
em membros não vazios; e rastreabilidade mínima por `archive` e `member`.

Falharam ou não puderam ser verificados no artefato histórico: a distinção entre
tipo inferido, semântico e efetivo para `CD_CVM` e `DS_CONTA`; estados explícitos
de parsing; distinção persistida entre zero, ausência, não aplicável e falha;
Run ID, parâmetros, timestamps de início/fim, ambiente, hashes de entrada/saída,
manifest e log da execução. Dois membros DFC MD de 2026 têm zero linhas e zero
empresas; isto é um zero observado em arquivo vazio, não uma empresa ausente.

## Decisão sobre nova execução

Não foi iniciada nova execução. `inventory_br04.json` é suficiente como evidência
das correções de delimitador, CNPJ alternativo e `CD_CONTA`, mas não é suficiente
para encerrar BR04 sob os requisitos atuais de semântica e rastreabilidade.

Antes de qualquer nova execução, o código deve persistir por membro: tipos
inferidos, esperados e efetivos; qualidade dos identificadores; estado e falhas
de parsing; proveniência estruturada; e métricas temporais. Também deve criar um
diretório imutável por Run ID com manifest, log e hashes. Como essas mudanças
alteram o esquema de todos os membros, a reexecução posterior deverá ser completa
(33 ZIPs, 608 membros), sem download e somente após testes de regressão.

Recomendação: **não liberar BR05 ainda**. Liberar somente após a correção do
esquema/rastreabilidade, validação dirigida e uma execução completa auditável.
