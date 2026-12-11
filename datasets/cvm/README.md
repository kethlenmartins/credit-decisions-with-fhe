# Dados públicos da CVM (armazenamento local)

Esta pasta é a raiz local da aquisição de dados de companhias abertas da CVM.
O conteúdo em `raw/`, `metadata/` e `processed/` é gerado localmente e permanece
ignorado pelo Git, inclusive o manifesto e o inventário: eles carregam caminhos,
datas de aquisição e hashes específicos de cada execução.

```text
datasets/cvm/
├── raw/                 # ZIPs DFP/ITR e cadastro sem modificação
├── metadata/            # dicionários, manifest.jsonl e inventory.json locais
└── processed/           # reservado; não criado por esta entrega
```

Para adquirir os arquivos e então produzir o inventário, consulte
[`docs/dados-cvm.md`](../../docs/dados-cvm.md). Não coloque arquivos brutos ou
resultados derivados sob versionamento.
