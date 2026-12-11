# Relatório de organização final do repositório — 11/12/2026

## Escopo e decisão de organização

A auditoria cobriu instruções de `AGENTS.md`, árvore rastreada e local, README principal e das unidades, `experiments/registry.yaml` (17 unidades), configurações, 23 manifests locais, notebooks, scripts de figuras, manuscrito, documentação científica e histórico recente do Git. A organização foi **incremental**: caminhos usados pelo executor, configs, runs e notebooks foram preservados. Nenhum experimento pesado ou BR05 foi executado nesta etapa.

O commit de referência mais recente observado no início foi `d5ac409` (`docs: validar inventário histórico BR04-C`). Havia três exclusões locais preexistentes em `artigo/` e arquivos de datasets/prompts não rastreados. Na correção para publicação, as três versões anteriores foram preservadas no Git sem restaurar a árvore de trabalho; datasets e prompts foram retirados do índice, permanecendo no disco. `artigo/artigo.md` é o manuscrito científico atual; suas versões anteriores permanecem no histórico Git. A pasta LaTeX é uma preparação, sem substituir esse manuscrito.

## Classificação do acervo

| Classe | Caminhos e situação | Decisão |
|---|---|---|
| Código científico | `src/fhe_credit/`, análises em `experiments/04_numerical_fidelity/`, `experiments/07_tfhe_ckks_brazilian_finance/` | Preservado; nenhum algoritmo alterado. |
| Infraestrutura experimental | `configs/`, `experiments/registry.yaml`, executor, manifests e notebooks | Preservada; acrescentado o diretório de navegação já referenciado pelo registro sintético. |
| Documentação científica | `artigo/handover-cientifico-2026-12-11.md`, `artigo/sintese-dados-cvm-br04c.md`, adendo e relatórios em `docs/` | Indexada por tema. |
| Resultados públicos | Figuras agregadas em `artigo/assets/` e `docs/br04c/figures/`; tabelas CSV agregadas em `docs/br04c/` | Preservados; duas figuras Python verificadas foram copiadas para LaTeX. |
| Resultados privados | `experiments/**/results/runs/`, `experiments/**/results/analyses/`, `data/raw/`, ZIPs e CSVs locais em `datasets/` | Mantidos nos caminhos locais ignorados pelo Git; não copiados para a área pública. |
| Manuscritos | `artigo/artigo.md`; versões anteriores no Git | Preservados; `artigo/latex/` é apenas modelo de migração. |
| Documentação histórica | `experiments/historical/`, relatórios BR04-B e CVM anterior, `docs/refactoring/` | Mantida e identificada nos índices, sem substituir evidência mais recente. |
| Arquivos operacionais de agentes | `AGENTS.md`, `docs/dataset_audit/sintese_para_agente_principal.md`, prompts locais não rastreados | Identificados separadamente no índice `docs/`; caminhos preservados. |
| Redundantes, obsoletos ou divergentes | `configs/registry/experiments.yaml` é redirecionamento de compatibilidade; README BR04-C tinha status desatualizado; README principal tinha links para três arquivos removidos | Redirecionamento preservado; READMEs corrigidos. Figuras 1–6 mantidas, mas seu gerador final pelo nome não foi localizado. |

## Árvore final de navegação

```text
fhe-credit-decision/
├── README.md                         apresentação pública e índice
├── REPRODUCIBILITY.md               comandos de reprodução
├── AGENTS.md                        instruções operacionais dos agentes
├── artigo/
│   ├── README.md                     índice científico
│   ├── artigo.md                     manuscrito atual
│   ├── handover-cientifico-2026-12-11.md
│   ├── sintese-dados-cvm-br04c.md
│   ├── assets/                       figuras históricas e atuais
│   └── latex/
│       ├── main.tex, referencias.bib, README.md
│       ├── sections/, figures/, tables/
├── docs/
│   ├── README.md                     índice por tema e status
│   ├── br04c/                       relatório, tabelas e figuras públicas
│   ├── dataset_audit/               auditoria científica e handoff operacional identificado
│   └── refactoring/                 histórico técnico da infraestrutura
├── configs/                          configurações e esquema
├── experiments/
│   ├── README.md                     índice das unidades
│   ├── 02_library_validation/       CK01–CK05 e smoke sintético
│   ├── 04_numerical_fidelity/       N01 Freddie Mac
│   ├── 05_cvm_data_inventory/       BR04-B/C
│   ├── 07_tfhe_ckks_brazilian_finance/  CVM 2023–2024
│   └── historical/                   HIST01–HIST03
├── src/fhe_credit/                   código e executor
└── tests/                            testes automatizados
```

As três exclusões locais preexistentes são `artigo/protocolo-experimental.md`, `artigo/trabalhos-relacionados.md` e `artigo/matriz-bibliografica.csv`. Suas versões rastreadas foram mantidas no commit corrigido; a ausência local não foi revertida. O adendo metodológico vigente está em `docs/adendo-protocolo-2026-12-11.md`.

## Arquivos alterados, adicionados, copiados e preservados

- **Reescrito:** `README.md`, com título da pesquisa, estudos, resultados rastreáveis, matemática, reprodução, limites e citação sem DOI ou licença inventados.
- **Atualizados:** `experiments/README.md` e os READMEs de N01, CVM e inventário BR04-B/C; o status BR04-C foi reconciliado com o run concluído.
- **Adicionados como índices:** `artigo/README.md`, `docs/README.md`, `docs/dataset_audit/README.md`, `docs/refactoring/README.md`, `experiments/02_library_validation/README.md`, `experiments/historical/README.md` e `experiments/02_library_validation/synthetic_executor_smoke/README.md`.
- **Adicionada estrutura LaTeX:** `artigo/latex/main.tex`, `sections/`, `figures/`, `tables/`, `referencias.bib` e `README.md`. A bibliografia está vazia, aguardando LIT01–LIT09/SYN01. O manuscrito Markdown não foi migrado.
- **Copiadas para LaTeX:** Figuras 7 e 8, produzidas por `experiments/plot_closure_figures.py`. Os SHA-256 das cópias são iguais aos originais: `02141dbd0d1cb923ad63f9e4d877d1ed1c18a8f766faa53e8778d785fef5acd6` e `192c837e78a43c7df6ae4cf8c17b11768284f011c40d67fd65fc33f6722ed49c`.
- **Não movidos:** configurações, runs, notebooks, manuscrito, relatórios históricos, arquivos operacionais preexistentes e datasets. A síntese para agente continua no caminho anterior porque um prompt local não rastreado a referencia.

## Validação estrutural e de evidências

O registro possui 17 unidades. As 17 configurações passaram por `plan_config`; o único caminho de diretório ausente era o smoke sintético, que recebeu um README no caminho já declarado. Os 23 manifests locais passaram na validação de esquema: 20 `COMPLETED`, 1 `INTERRUPTED`, 1 `RUNNING` histórico e 1 `FAILED`; esses estados foram **preservados**, sem normalização. Não havia artefato de saída declarado ausente. Os hashes de saída dos runs de contabilidade CVM, CKKS CVM, TFHE CVM, N01 estratificado e sensibilidade N01 conferiram. O BR04-C já possui 46 verificações de hash `PASS` no [relatório público](br04c/relatorio-final.md); os ZIPs não foram rehasheados nesta organização.

Os links relativos Markdown foram verificados na árvore local. Os arquivos rastreados sob `data/`, `datasets/` e `results/` são apenas `.gitkeep` e `datasets/cvm/README.md`; os dados locais não foram adicionados ao Git. A compilação LaTeX não foi executada porque `pdflatex` não está instalado neste ambiente.

## Pendências científicas e editoriais

1. Receber e verificar a fundamentação bibliográfica LIT01–LIT09/SYN01 antes de preencher `referencias.bib` ou acrescentar citações ao LaTeX.
2. Revisar a divergência de autoria: o manuscrito identifica Kethlen Martins da Silva, enquanto o README anterior também citava Daniel Augusto. O novo README segue o manuscrito até confirmação editorial.
3. Conciliar editorialmente os três documentos históricos de `artigo/` com o adendo vigente; as exclusões da árvore de trabalho local permanecem até decisão do usuário.
4. Identificar um gerador reproduzível para as Figuras 1–6 ou classificá-las definitivamente como artefatos históricos; as Figuras 7 e 8 e as figuras BR04-C possuem scripts Python identificados.
5. Migrar o texto revisado do manuscrito para LaTeX e conferir títulos, citações, figuras e tabelas antes de usar o modelo como artigo oficial.
6. Preservar as limitações científicas do [handover](../artigo/handover-cientifico-2026-12-11.md): resíduo CVM histórico não totalmente isolado, pequenas amostras TFHE, ausência de taxa de falha estimada, ausência de rótulo CVM e BR04-C sem população empresa-ano vinculada. BR05 não foi iniciado.

## Comandos de validação finais

Os resultados de testes automatizados, verificação final de links, referências e `git diff --check` serão registrados após a execução nesta árvore organizada.
