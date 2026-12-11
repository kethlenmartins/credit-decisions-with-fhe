# Aquisição dos dados financeiros brasileiros da CVM

## Escopo e proveniência

Este fluxo baixa somente arquivos públicos originais da CVM e monta um inventário
estrutural. Ele não cria variável-alvo, indicadores financeiros, amostra analítica,
escore ou modelo. DFP e ITR têm anos de arquivo distintos dos períodos contábeis:
os períodos observados devem ser lidos de `DT_REFER` no inventário, nunca inferidos
apenas pelo nome do ZIP.

Fontes oficiais:

- [DFP — dados](https://dados.cvm.gov.br/dados/CIA_ABERTA/DOC/DFP/DADOS/)
- [ITR — dados](https://dados.cvm.gov.br/dados/CIA_ABERTA/DOC/ITR/DADOS/)
- [Cadastro](https://dados.cvm.gov.br/dados/CIA_ABERTA/CAD/DADOS/cad_cia_aberta.csv)
- [Metadados DFP](https://dados.cvm.gov.br/dados/CIA_ABERTA/DOC/DFP/META/)
- [Metadados ITR](https://dados.cvm.gov.br/dados/CIA_ABERTA/DOC/ITR/META/)

## Pré-verificação de espaço

O downloader consulta `Content-Length`, quando a CVM o fornece, e compara cada
arquivo individualmente com o espaço livre antes da transferência. A extração para
inventário também usa espaço local temporário; mantenha margem suficiente para o
maior CSV de um ZIP. Os ZIPs **não são extraídos nem alterados**.

## Comandos

Todos os comandos abaixo são executados na raiz do repositório.

```bash
# DFP 2010–2026, ITR 2011–2026, cadastro e dicionários oficiais.
PYTHONPATH=. python3 -m src.fhe_credit.cvm_data download

# Seleção explícita de anos; o tráfego é sequencial por cortesia ao servidor público.
PYTHONPATH=. python3 -m src.fhe_credit.cvm_data download --dfp-years 2023:2024 --itr-years 2023,2024

# Inventário local: não acessa a rede e não faz download.
PYTHONPATH=. python3 -m src.fhe_credit.cvm_data inventory
```

Os ZIPs são transferidos para arquivo `.part`, validados com `ZipFile.testzip()`,
recebem SHA-256 e só então substituem o destino. Se um arquivo existente é válido,
ele é preservado e anotado como `skipped_valid`; não há redownload automático. O
processo usa timeout, até três tentativas e backoff exponencial. Falhas ficam no
manifesto com `status=failed` e fazem o comando retornar código diferente de zero.

## Estrutura e manifesto

```text
datasets/cvm/
├── raw/cadastro/cad_cia_aberta.csv
├── raw/dfp/dfp_cia_aberta_AAAA.zip
├── raw/itr/itr_cia_aberta_AAAA.zip
└── metadata/
    ├── meta_dfp_cia_aberta_txt.zip
    ├── meta_itr_cia_aberta_txt.zip
    ├── meta_cad_cia_aberta.txt
    ├── manifest.jsonl
    └── inventory.json
```

Cada linha JSON em `manifest.jsonl` registra dataset, ano de referência do arquivo,
URL, horário UTC, tamanho, SHA-256, status, integridade, ETag, Last-Modified e
caminho local. ETag/Last-Modified podem ser nulos se o servidor não os enviar.
Como esses valores e caminhos dependem da aquisição local, o manifesto fica
ignorado pelo Git, mas é verificável por recalcular SHA-256 e `ZipFile.testzip()`.

## Inventário e notebook

`inventory.json` lista os membros de cada ZIP, colunas, tipo inferido a partir
dos valores (`integer`, `number`, `date`, `string`, `mixed` ou `missing`), tipo
semântico esperado e tipo efetivo de leitura quando esses campos estiverem
disponíveis na versão do esquema. A leitura preserva identificadores e códigos
como texto, sem coerção silenciosa. O inventário também registra encoding,
delimitador, linhas, `DT_REFER`,
companhias distintas por `CD_CVM` e schemas por série/arquivo. A presença de BPA,
BPP, DRE, DMPL e DFC e as variantes consolidadas/individuais é reportada a partir
dos nomes internos efetivamente adquiridos; não se presume disponibilidade em anos
sem arquivo local.

O notebook [`experiments/05_cvm_data_inventory.ipynb`](../experiments/05_cvm_data_inventory.ipynb)
apenas lê `metadata/inventory.json`; ele não chama o downloader. Caso o inventário
não exista, a mensagem orienta a executar o comando local acima.

O inventário histórico `inventory_br04.json` precede o esquema ampliado de
rastreabilidade; sua validação e as pendências estão em
[`relatorio-encerramento-br04.md`](relatorio-encerramento-br04.md). Ele não deve
ser interpretado como uma execução com Run ID, manifesto de execução ou estados
de parsing por membro.

Para a auditoria incremental posterior de qualidade e disponibilidade contábil,
consulte [BR04 — Auditoria CVM](auditoria-cvm.md).

## Decisões metodológicas pendentes

- Validar com fontes científicas as fórmulas de indicadores antes de qualquer
  transformação financeira.
- Definir, em protocolo posterior, como harmonizar mudanças de schema e períodos
  contábeis, sem excluir automaticamente companhias canceladas.
- Definir a variável-alvo e a estratégia temporal sem usar o teste para escolhas.
