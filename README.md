# Fidelidade Numérica e Estabilidade Decisória na Inferência Homomórfica de Modelos de Risco Financeiro: Uma Avaliação Experimental de TFHE e CKKS

**Autoria registrada no manuscrito:** Kethlen Martins da Silva. Pesquisa da eletiva de Criptografia Avançada do Instituto de Tecnologia e Liderança (Inteli).

## Apresentação da pesquisa

Esta pesquisa avalia como adaptações numéricas para inferência homomórfica alteram escores financeiros e decisões **simuladas**. Compara o modelo original em claro, o modelo adaptado em claro, a simulação do circuito e a execução cifrada. O treinamento ocorre em claro; a política é aplicada ao escore obtido após a inferência.

**Pergunta central:** como a precisão de quantização e as aproximações de TFHE e CKKS afetam a fidelidade dos escores, sua ordenação, as decisões por limiar e o custo computacional da inferência cifrada?

## Contribuições científicas

1. Protocolo que distingue erro funcional da adaptação, diferença de simulação e erro criptográfico observado.
2. Identidade matemática entre erro absoluto médio (MAE) e discordância decisória (DDR) integrada sobre os limiares.
3. Avaliação da árvore N01 em 49.916 empréstimos Freddie Mac, com varredura de 3 a 12 bits e cenários de capacidade fixa.
4. Auditoria CVM que distingue passivo total de passivo exigível e avalia uma função afim candidata em 2023–2024.
5. Execuções TFHE em amostras determinísticas e CKKS nas 434 observações CVM elegíveis de 2024, com Run IDs e limites de interpretação.

## Arquitetura experimental

As [configurações](configs/experiments/) e o [registro](experiments/registry.yaml) alimentam o [executor](src/fhe_credit/experiments/). Cada run possui ID, configuração efetiva, ambiente e manifesto com hashes. Artefatos individuais permanecem em diretórios locais ignorados pelo Git; relatórios e figuras agregadas sustentam a apresentação pública. Veja a [arquitetura do executor](docs/refactoring/executor_design.md) e o [guia de reprodução](REPRODUCIBILITY.md).

| Camada | Caminho | Função |
|---|---|---|
| Código científico | [`src/fhe_credit/`](src/fhe_credit/) | Preparação, métricas e adaptadores |
| Infraestrutura | [`configs/`](configs/), [`experiments/registry.yaml`](experiments/registry.yaml) | Configurações e registro |
| Experimentos | [`experiments/`](experiments/) | Unidades, análises e notebooks |
| Evidência pública | [`artigo/`](artigo/), [`docs/`](docs/) | Manuscrito, handover, tabelas agregadas e figuras |
| Resultados locais | `results/runs/` nas unidades | Manifests, modelos, CSVs e predições com restrições de publicação |

## Estudo A — Freddie Mac

O N01 usa uma árvore de decisão sobre empréstimos imobiliários historicamente originados. Treino: 2015–2017; validação: 2019; teste exploratório: 2021. O desfecho operacional e as exclusões estão na [unidade N01](experiments/04_numerical_fidelity/N01_freddie_mac_decision_tree/README.md). A avaliação em claro cobre 49.916 observações de teste em 3–12 bits. A execução FHE usa 12 observações escolhidas para cobrir as seis folhas ocupadas e regiões de limiares derivados da validação.

O [handover](artigo/handover-cientifico-2026-12-11.md) registra a decomposição numérica, a correspondência de folhas, métricas de ordenação, limiares absolutos e cenários experimentais de capacidade de 10%, 25%, 50%, 75% e 90%. Essas capacidades não são políticas bancárias observadas.

![MAE e DDR máxima no teste Freddie Mac; figura gerada em Python.](artigo/assets/fig07_n01_precisao_20261211.png)

## Estudo B — CVM

O estudo brasileiro usa DFP consolidadas locais de 2023 para calibração e 2024 para avaliação. A [auditoria contábil](docs/relatorio-correcao-contabil-cvm.md) verificou que BPP `2` inclui patrimônio líquido no recorte padronizado; o passivo exigível corrigido soma BPP `2.01` e `2.02`. A função **candidata** é

$$
\mathrm{ZMJ\text{-}T}=-4{,}3-4{,}5\frac{NI}{TA}+5{,}7\frac{CL+NCL}{TA}-0{,}004\frac{CA}{CL}.
$$

Ela não é reprodução comprovada do Zmijewski original nem probabilidade calibrada de insolvência. No recorte corrigido, 429 observações de 2023 e 434 de 2024 foram elegíveis. A varredura TFHE em claro cobre as 434 linhas; a execução cifrada usa 13 linhas determinísticas. O CKKS processa as 434 em lote. Consulte a [unidade CVM](experiments/07_tfhe_ckks_brazilian_finance/README.md), o [relatório TFHE](docs/relatorio-tfhe-diagnostico-cvm-2026-12-11.md) e o [relatório CKKS](docs/relatorio-ckks-cvm-2026-12-11.md).

![Erro funcional TFHE por precisão no recorte CVM; figura gerada em Python.](artigo/assets/fig08_cvm_tfhe_precisao_20261211.png)

## Principais resultados

| Achado observado | Evidência |
|---|---|
| A árvore N01 preservou a ordenação e as cinco seleções por capacidade a partir de 9 bits neste teste; limiares absolutos ainda puderam discordar. | [Tabelas e Run IDs](artigo/handover-cientifico-2026-12-11.md) |
| A DDR máxima do N01 foi `0,725779` de 8 a 12 bits em um intervalo estreito; a DDR integrada coincidiu numericamente com o MAE. | [Relatório Freddie Mac](docs/relatorio-freddie-mac-2026-12-11.md) |
| `BPP[2]/TA=1` nas contas completas e pareadas de 2023–2024; a definição anterior incluía patrimônio líquido. | [Correção contábil](docs/relatorio-correcao-contabil-cvm.md) |
| No CKKS CVM, uma razão `CA/CL=3334` excedeu a faixa calibrada e concentrou o erro funcional; o MAE criptográfico completo foi `5,3782574×10⁻⁶`. | [Relatório CKKS](docs/relatorio-ckks-cvm-2026-12-11.md) |
| BR04-C terminou com 33 ZIPs, 608 CSVs internos e 68.119.565 linhas; não produziu uma população empresa-ano vinculada. | [Síntese BR04-C](artigo/sintese-dados-cvm-br04c.md) |

## Fundamentação matemática

Para escores de referência `r_i` e adaptados `q_i`, `MAE = (1/n) Σ_i |q_i-r_i|`. Sob aprovação por limiar absoluto `τ`, `DDR(τ) = (1/n) Σ_i 1{(r_i≤τ) ≠ (q_i≤τ)}`. Integrando sobre todo o domínio dos escores, `∫ DDR(τ)dτ = MAE`. Uma integral pequena pode coexistir com DDR alta em um intervalo estreito. Para capacidade `k`, aprovam-se os `k` menores escores com desempate pelo índice original. [Definições de Overlap@k e Jaccard](artigo/handover-cientifico-2026-12-11.md) e demonstração detalhada estão no handover e no [manuscrito](artigo/artigo.md).

## Organização do repositório e índice dos experimentos

O [índice científico](artigo/README.md), o [índice da documentação](docs/README.md) e o [índice dos experimentos](experiments/README.md) orientam a navegação. Caminhos de runs e manuscritos históricos foram preservados.

| Unidade | Escopo |
|---|---|
| [N01](experiments/04_numerical_fidelity/N01_freddie_mac_decision_tree/README.md) | Árvore Freddie Mac, Concrete ML, decisões simuladas |
| [CVM 2023–2024](experiments/07_tfhe_ckks_brazilian_finance/README.md) | Contabilidade, TFHE e CKKS |
| [BR04-B/C](experiments/05_cvm_data_inventory/README.md) | Inventário estrutural CVM |
| [CK01–CK05](experiments/02_library_validation/README.md) | Verificações técnicas CKKS limitadas |
| [HIST01–HIST03](experiments/historical/README.md) | Baseline e smoke tests históricos |

## Instalação e reprodutibilidade

Use ambientes separados para baseline, Concrete ML e CKKSML. Versões e compatibilidade constam de [docs/ambiente.md](docs/ambiente.md), dos arquivos `requirements-*.txt` e dos manifests. A execução FHE documentada usou Linux x86_64. Dados e condições de obtenção: [UCI](docs/dados.md), [Freddie Mac](docs/dataset_audit/freddie_mac_sample_vs_full.md) e [CVM](docs/dados-cvm.md). ZIPs locais, CSVs por companhia e predições individuais não são publicados aqui.

```bash
python3.12 -m venv venv
venv/bin/python -m pip install -r requirements-base.txt
PYTHONPATH=src venv/bin/python -m fhe_credit.experiments list
PYTHONPATH=src venv/bin/python -m fhe_credit.experiments validate --config configs/experiments/cvm_accounting_2023_2024.yaml
PYTHONPATH=. venv/bin/python -m pytest -q
```

Para reproduzir um run, obtenha os insumos da unidade, execute explicitamente `run --execute` e depois `verify --run-id RUN_ID`. **Consultar ou validar não reexecuta FHE.** O [guia passo a passo](REPRODUCIBILITY.md) distingue ambientes e runs históricos.

## Limitações

Freddie Mac contém empréstimos já concedidos, sem contrafactual de rejeição. DFP/CVM não contém rótulo validado de inadimplência ou insolvência para esta função. As políticas são simuladas. As amostras TFHE cifradas são pequenas e não estimam taxa de falha; os tempos locais não formam comparação controlada entre TFHE e CKKS. A equivalência de segurança das configurações não foi demonstrada. BR04-C é estrutural e não autoriza modelagem longitudinal sem vinculação adicional. Veja as [pendências](artigo/handover-cientifico-2026-12-11.md) e a [validação BR04-C](docs/br04c/relatorio-final.md).

## Documentação científica e artigo oficial

O [manuscrito oficial em Markdown](artigo/artigo.md) é a versão textual atual. O [handover](artigo/handover-cientifico-2026-12-11.md) reúne tabelas, Run IDs e definições. O [adendo metodológico](docs/adendo-protocolo-2026-12-11.md) registra as definições da campanha final. A [estrutura LaTeX para Overleaf](artigo/latex/README.md) é um **modelo de migração**, sem a fundamentação LIT01–LIT09/SYN01 incorporada; não substitui o manuscrito.

## Citação

Para citar esta versão, use o título acima, a autora indicada no [manuscrito](artigo/artigo.md), o repositório e o commit consultado. DOI, licença e publicação formal não estão declarados neste repositório.
