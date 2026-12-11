# Handover científico — fechamento experimental em 11/12/2026

## Escopo, proveniência e leitura

Este documento reúne os resultados **observados** dos estudos N01 (Freddie Mac) e CVM 2023–2024. É um registro para redação de metodologia, resultados e discussão, não uma validação de concessão de crédito. Nenhum limiar foi ajustado com o teste de 2021. Os dados por empréstimo e por companhia, além de predições individuais, permanecem locais e fora da publicação. As análises desta missão derivam de runs existentes e **não receberam Run ID próprio do executor**; o Run ID indicado é o da fonte, e o JSON derivado guarda hashes SHA-256 das entradas persistidas.

| Símbolo | Run ID | Configuração e artefato principal |
|---|---|---|
| A | `run-20261211T202049934063Z-dd9e79c45963446fb0dd24056e252d8d` | `configs/experiments/cvm_accounting_2023_2024.yaml`; `experiments/07_tfhe_ckks_brazilian_finance/results/runs/<A>/accounting_summary.json` |
| C | `run-20261211T202455768459Z-413df478bd7540768a187c6256d1daf8` | `configs/experiments/cvm_ckks_affine_2024.yaml`; `.../results/runs/<C>/ckks_results.json` e `ckks_predictions_2024.csv` |
| T | `run-20261211T202932188213Z-ad855065462442c780d9d76e1c72b23a` | `configs/experiments/cvm_tfhe_affine_2024.yaml`; `.../results/runs/<T>/tfhe_results.json` |
| N | `run-20261211T203820804298Z-11a1806802134107b89b1b832e6ffe7b` | `experiments/04_numerical_fidelity/N01_freddie_mac_decision_tree/config_stratified.yaml`; `.../results/runs/<N>/fidelity.json` |
| S | `run-20261211T204315979322Z-0c753b83864b422eb03ea569b98bf391` | `experiments/04_numerical_fidelity/N01_freddie_mac_decision_tree/config_sensitivity.yaml`; `.../results/runs/<S>/sensitivity.json` |

Os nomes entre `<...>` são substituídos pelo Run ID da linha. As análises N01 detalhadas estão em `experiments/04_numerical_fidelity/N01_freddie_mac_decision_tree/results/analyses/<N>/n01_components_3_12.json` e `n01_capacity_5_scenarios.json`, geradas por `decompose_components.py` e `analyze_capacity.py`. A varredura anterior de limiares está em `.../results/analyses/run-20261127T234733877676Z-e3206070d8354379b66aeb798aa2d2ab/n01_full_test_3_12_policies.json`. Manifests e versões de ambiente acompanham cada run do executor. O commit de referência é `04cf473e2f2834dd12a4733752f10d42bbb8cca5`.

| Artefato complementar N01 | SHA-256 |
|---|---|
| `n01_components_3_12.json` | `d112692d8b4178b32a1ab4bba188700b4a12ef1d2cbb1505cd56989c82bf71c6` |
| `n01_capacity_5_scenarios.json` | `7b26ac5696333bfd1082e324aa0926421f2802267e897c44a5619da1d0b7e993` |
| `decompose_components.py` | `b59ab9633906f0f59112f4cea2fe6fdf5fc669a1df8358896e3a746dc4e89f6e` |
| `analyze_capacity.py` | `4bc0e4281c7fc91bc97f86acb29088ba038ea8119ae7fa70f82e3fa02e368e49` |

Os dois JSONs complementares guardam também SHA-256 de `prepared_dataset.npz` e `sklearn_model.joblib`; o ambiente observado usou Concrete ML `1.9.0`. Esses JSONs são locais e não substituem os manifests do executor.

## Definições das métricas

Para escores de referência `r_i` e comparação `q_i`, `MAE = n⁻¹ Σ|q_i-r_i|`; o máximo absoluto é `max_i |q_i-r_i|`. Para limiar absoluto `τ`, aprova-se quando `score ≤ τ` e `DDR(τ) = n⁻¹ Σ 1{(r_i≤τ) ≠ (q_i≤τ)}`. Em domínio não negativo, `∫ DDR(τ)dτ = MAE`; a integral foi calculada pelos intervalos entre valores distintos, sem escolha de limiar pelo teste. Para capacidade experimental `f`, `k=floor(nf)`; escolhem-se os `k` menores escores, desempatando pelo índice original da linha. `DDR_k=|A_r Δ A_q|/n`, `Overlap@k=|A_r∩A_q|/k` e `Jaccard=|A_r∩A_q|/|A_r∪A_q|`. Spearman e Kendall usam ranks com tratamento de empates da SciPy; ficam indefinidos para saída constante. Grupo de empate é um valor de escore compartilhado por pelo menos duas linhas; empate na fronteira é dividido quando parte do grupo é aprovada.

## Freddie Mac — N01

A reprodução histórica pelo executor (`run-20261211T203411348717Z-45ffe9ad0e164e0c9fdbe247d0e324e4`) coincidiu nos quatro indicadores preditivos com o run anterior: ROC-AUC `0,6758737716661918`, AP `0,011571379131236048`, Brier `0,004275598488330677` e log loss `0,027263385085540926`. O teste completo contém 49.916 observações de 2021. A calibração Concrete ML usa 1.000 linhas de treino sorteadas sem reposição com semente 42. Os limiares absolutos vieram dos quantis 10%, 50% e 90% da validação de 2019: `0,001006676353552333`, `0,001006676353552333` e `0,003755810731767386`.

Na decomposição, o grafo ONNX adaptado preservou a ordem dos sete nós internos e das oito folhas da árvore sklearn (IDs `3,4,6,7,10,11,13,14`). Reconstruímos a rota usando os quantizadores de entrada e os limiares inteiros do ONNX e aplicamos os valores de folha quantizados do mesmo grafo. Em **cada precisão 3–12**, os 49.916 escores reconstruídos coincidiram com `predict_proba(..., fhe="disable")` até `1×10⁻¹²` (resíduo máximo observado zero). Assim, neste modelo e nestas linhas, a identidade é verificada:

`f_Q(x)-f(x) = [c_folha_adaptada-c_folha_original] + [c_folha_quantizada_adaptada-c_folha_adaptada]`.

As parcelas de entrada, limiar e interação são **contrafactuais** na topologia sklearn: quantiza-se só a entrada; altera-se só o limiar; o resto é interação. Elas somam a parcela de caminho, mas não representam etapas internas isoladas do Concrete ML. O JSON detalha todas as correspondências de folhas, sete limiares por bit, coeficientes de folha, escalas, zero points e contagem fora da faixa por variável. A igualdade verificada aplica-se ao modelo e à versão testados, não a toda implementação Concrete ML.

| Bits | MAE só entrada | MAE só limiar | MAE interação | MAE caminho | MAE folha quantizada | MAE total | Fração muda folha | DDR máx. | Identidade verificada |
|---|---|---|---|---|---|---|---|---|---|
| 3 | 0.000332 | 0.000878 | 0.001290 | 0.000432 | 0.002680 | 0.002252 | 0.143040 | 1.000000 | sim |
| 4 | 0.000059 | 0.000369 | 0.000540 | 0.000572 | 0.002810 | 0.002252 | 0.126613 | 1.000000 | sim |
| 5 | 0.000183 | 0.000045 | 0.000250 | 0.000122 | 0.002335 | 0.002238 | 0.023359 | 0.998437 | sim |
| 6 | 0.000000 | 0.000166 | 0.000147 | 0.000118 | 0.001759 | 0.001736 | 0.030611 | 0.960273 | sim |
| 7 | 0.000032 | 0.000000 | 0.000031 | 0.000032 | 0.001604 | 0.001603 | 0.008033 | 0.929742 | sim |
| 8 | 0.000000 | 0.000000 | 0.000016 | 0.000016 | 0.000822 | 0.000834 | 0.002144 | 0.725779 | sim |
| 9 | 0.000000 | 0.000000 | 0.000000 | 0.000000 | 0.000738 | 0.000738 | 0.000000 | 0.725779 | sim |
| 10 | 0.000000 | 0.000000 | 0.000000 | 0.000000 | 0.000070 | 0.000070 | 0.000000 | 0.725779 | sim |
| 11 | 0.000000 | 0.000000 | 0.000000 | 0.000000 | 0.000059 | 0.000059 | 0.000000 | 0.725779 | sim |
| 12 | 0.000000 | 0.000000 | 0.000000 | 0.000000 | 0.000048 | 0.000048 | 0.000000 | 0.725779 | sim |

`MAE caminho` e `MAE folha quantizada` são médias dos valores absolutos de cada parcela; por cancelamento, sua soma não precisa ser igual ao MAE total. Até 8 bits ocorrem mudanças de folha; a partir de 9 bits, nenhuma linha mudou de folha, embora os valores quantizados das folhas ainda produzam erro numérico. A DDR máxima permanece alta em intervalo estreito próximo do menor escore e não descreve o erro médio. A identidade da DDR integrada com o MAE teve resíduo máximo inferior a `9×10⁻¹⁹` na análise anterior.

### Políticas de decisão simuladas

| Bits | Quantil da validação | Limiar | Aprovação ref. | Aprovação quant. | DDR |
|---|---|---|---|---|---|
| 3 | 0.1 | 0.001007 | 0.725779 | 1.000000 | 0.274221 |
| 3 | 0.5 | 0.001007 | 0.725779 | 1.000000 | 0.274221 |
| 3 | 0.9 | 0.003756 | 0.931886 | 1.000000 | 0.068114 |
| 4 | 0.1 | 0.001007 | 0.725779 | 1.000000 | 0.274221 |
| 4 | 0.5 | 0.001007 | 0.725779 | 1.000000 | 0.274221 |
| 4 | 0.9 | 0.003756 | 0.931886 | 1.000000 | 0.068114 |
| 5 | 0.1 | 0.001007 | 0.725779 | 0.998437 | 0.272698 |
| 5 | 0.5 | 0.001007 | 0.725779 | 0.998437 | 0.272698 |
| 5 | 0.9 | 0.003756 | 0.931886 | 0.998437 | 0.067273 |
| 6 | 0.1 | 0.001007 | 0.725779 | 0.960273 | 0.234574 |
| 6 | 0.5 | 0.001007 | 0.725779 | 0.960273 | 0.234574 |
| 6 | 0.9 | 0.003756 | 0.931886 | 0.960273 | 0.036081 |
| 7 | 0.1 | 0.001007 | 0.725779 | 0.929742 | 0.203963 |
| 7 | 0.5 | 0.001007 | 0.725779 | 0.929742 | 0.203963 |
| 7 | 0.9 | 0.003756 | 0.931886 | 0.929742 | 0.002144 |
| 8 | 0.1 | 0.001007 | 0.725779 | 0.725779 | 0.000000 |
| 8 | 0.5 | 0.001007 | 0.725779 | 0.725779 | 0.000000 |
| 8 | 0.9 | 0.003756 | 0.931886 | 0.725779 | 0.206106 |
| 9 | 0.1 | 0.001007 | 0.725779 | 0.000000 | 0.725779 |
| 9 | 0.5 | 0.001007 | 0.725779 | 0.000000 | 0.725779 |
| 9 | 0.9 | 0.003756 | 0.931886 | 0.725779 | 0.206106 |
| 10 | 0.1 | 0.001007 | 0.725779 | 0.725779 | 0.000000 |
| 10 | 0.5 | 0.001007 | 0.725779 | 0.725779 | 0.000000 |
| 10 | 0.9 | 0.003756 | 0.931886 | 0.725779 | 0.206106 |
| 11 | 0.1 | 0.001007 | 0.725779 | 0.725779 | 0.000000 |
| 11 | 0.5 | 0.001007 | 0.725779 | 0.725779 | 0.000000 |
| 11 | 0.9 | 0.003756 | 0.931886 | 0.725779 | 0.206106 |
| 12 | 0.1 | 0.001007 | 0.725779 | 0.725779 | 0.000000 |
| 12 | 0.5 | 0.001007 | 0.725779 | 0.725779 | 0.000000 |
| 12 | 0.9 | 0.003756 | 0.931886 | 0.931886 | 0.000000 |

As cinco frações abaixo são **cenários experimentais**, não políticas bancárias observadas. A coluna `empate fronteira` informa a quantidade de linhas no grupo de escore que atravessa o limite de aprovação do modelo quantizado. A regra pelo índice original é reproduzível, mas não contém informação de risco.

| Bits | Escores distintos | Grupos de empate | Maior grupo |
|---:|---:|---:|---:|
| Referência float | 6 | 6 | 36.228 |
| 3 | 1 | 1 | 49.916 |
| 4 | 1 | 1 | 49.916 |
| 5 | 2 | 2 | 49.838 |
| 6 | 3 | 3 | 47.933 |
| 7 | 4 | 4 | 46.409 |
| 8 | 5 | 5 | 36.228 |
| 9 | 6 | 6 | 36.228 |
| 10 | 6 | 6 | 36.228 |
| 11 | 6 | 6 | 36.228 |
| 12 | 6 | 6 | 36.228 |

| Bits | Fração | k | DDR | Overlap@k | Jaccard | Spearman | Kendall | Empate fronteira quant. |
|---|---|---|---|---|---|---|---|---|
| 3 | 0.10 | 4991 | 0.044194 | 0.779002 | 0.638005 | indefinido | indefinido | 4991/49916 |
| 3 | 0.25 | 12479 | 0.110866 | 0.778267 | 0.637020 | indefinido | indefinido | 12479/49916 |
| 3 | 0.50 | 24958 | 0.246614 | 0.753386 | 0.604345 | indefinido | indefinido | 24958/49916 |
| 3 | 0.75 | 37437 | 0.345621 | 0.769586 | 0.625469 | indefinido | indefinido | 37437/49916 |
| 3 | 0.90 | 44924 | 0.136990 | 0.923894 | 0.858552 | indefinido | indefinido | 44924/49916 |
| 4 | 0.10 | 4991 | 0.044194 | 0.779002 | 0.638005 | indefinido | indefinido | 4991/49916 |
| 4 | 0.25 | 12479 | 0.110866 | 0.778267 | 0.637020 | indefinido | indefinido | 12479/49916 |
| 4 | 0.50 | 24958 | 0.246614 | 0.753386 | 0.604345 | indefinido | indefinido | 24958/49916 |
| 4 | 0.75 | 37437 | 0.345621 | 0.769586 | 0.625469 | indefinido | indefinido | 37437/49916 |
| 4 | 0.90 | 44924 | 0.136990 | 0.923894 | 0.858552 | indefinido | indefinido | 44924/49916 |
| 5 | 0.10 | 4991 | 0.043874 | 0.780605 | 0.640158 | 0.079739 | 0.077604 | 4991/49838 |
| 5 | 0.25 | 12479 | 0.110385 | 0.779229 | 0.638309 | 0.079739 | 0.077604 | 12479/49838 |
| 5 | 0.50 | 24958 | 0.245693 | 0.754307 | 0.605532 | 0.079739 | 0.077604 | 24958/49838 |
| 5 | 0.75 | 37437 | 0.344058 | 0.770628 | 0.626847 | 0.079739 | 0.077604 | 37437/49838 |
| 5 | 0.90 | 44924 | 0.135788 | 0.924561 | 0.859706 | 0.079739 | 0.077604 | 44924/49838 |
| 6 | 0.10 | 4991 | 0.039707 | 0.801443 | 0.668673 | 0.421461 | 0.410296 | 4991/47933 |
| 6 | 0.25 | 12479 | 0.100930 | 0.798141 | 0.664089 | 0.421461 | 0.410296 | 12479/47933 |
| 6 | 0.50 | 24958 | 0.224537 | 0.775463 | 0.633270 | 0.421461 | 0.410296 | 24958/47933 |
| 6 | 0.75 | 37437 | 0.307436 | 0.795042 | 0.659809 | 0.421461 | 0.410296 | 37437/47933 |
| 6 | 0.90 | 44924 | 0.093758 | 0.947912 | 0.900982 | 0.421461 | 0.410296 | 44924/47933 |
| 7 | 0.10 | 4991 | 0.036902 | 0.815468 | 0.688430 | 0.563865 | 0.553234 | 4991/46409 |
| 7 | 0.25 | 12479 | 0.093277 | 0.813447 | 0.685554 | 0.563865 | 0.553234 | 12479/46409 |
| 7 | 0.50 | 24958 | 0.205185 | 0.794815 | 0.659497 | 0.563865 | 0.553234 | 24958/46409 |
| 7 | 0.75 | 37437 | 0.272618 | 0.818255 | 0.692412 | 0.563865 | 0.553234 | 37437/46409 |
| 7 | 0.90 | 44924 | 0.049002 | 0.972776 | 0.946995 | 0.563865 | 0.553234 | 44924/46409 |
| 8 | 0.10 | 4991 | 0.000000 | 1.000000 | 1.000000 | 0.995830 | 0.983456 | 4991/36228 |
| 8 | 0.25 | 12479 | 0.000000 | 1.000000 | 1.000000 | 0.995830 | 0.983456 | 12479/36228 |
| 8 | 0.50 | 24958 | 0.000000 | 1.000000 | 1.000000 | 0.995830 | 0.983456 | 24958/36228 |
| 8 | 0.75 | 37437 | 0.004848 | 0.996768 | 0.993557 | 0.995830 | 0.983456 | 1209/11840 |
| 8 | 0.90 | 44924 | 0.045076 | 0.974958 | 0.951139 | 0.995830 | 0.983456 | 8696/11840 |
| 9 | 0.10 | 4991 | 0.000000 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 4991/36228 |
| 9 | 0.25 | 12479 | 0.000000 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 12479/36228 |
| 9 | 0.50 | 24958 | 0.000000 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 24958/36228 |
| 9 | 0.75 | 37437 | 0.000000 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 1209/10288 |
| 9 | 0.90 | 44924 | 0.000000 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 8696/10288 |
| 10 | 0.10 | 4991 | 0.000000 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 4991/36228 |
| 10 | 0.25 | 12479 | 0.000000 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 12479/36228 |
| 10 | 0.50 | 24958 | 0.000000 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 24958/36228 |
| 10 | 0.75 | 37437 | 0.000000 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 1209/10288 |
| 10 | 0.90 | 44924 | 0.000000 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 8696/10288 |
| 11 | 0.10 | 4991 | 0.000000 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 4991/36228 |
| 11 | 0.25 | 12479 | 0.000000 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 12479/36228 |
| 11 | 0.50 | 24958 | 0.000000 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 24958/36228 |
| 11 | 0.75 | 37437 | 0.000000 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 1209/10288 |
| 11 | 0.90 | 44924 | 0.000000 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 8696/10288 |
| 12 | 0.10 | 4991 | 0.000000 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 4991/36228 |
| 12 | 0.25 | 12479 | 0.000000 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 12479/36228 |
| 12 | 0.50 | 24958 | 0.000000 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 24958/36228 |
| 12 | 0.75 | 37437 | 0.000000 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 1209/10288 |
| 12 | 0.90 | 44924 | 0.000000 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 8696/10288 |

Todas as cinco capacidades apresentaram DDR zero, Overlap@k e Jaccard iguais a 1 a partir de 9 bits, com Spearman e Kendall iguais a 1. Isso verifica a hipótese **neste teste, modelo, calibração e regra de desempate**; não é garantia para outras árvores. Em 8 bits, 10%, 25% e 50% já eram estáveis, mas 75% e 90% ainda apresentavam diferenças. As 3 e 4 bits, a saída quantizada foi constante e as medidas de correlação ficaram indefinidas.

A estabilidade de capacidade **não implica** estabilidade em limiar absoluto: em 9 bits a DDR no limiar `0,001006676353552333` foi `0,725779`, pois os valores das folhas deslocaram os escores para o outro lado desse corte, embora a ordenação e as cinco seleções por capacidade tenham sido preservadas.

## CVM — contabilidade e função afim

Nos DFP consolidados locais, anual em 31/12, `ORDEM_EXERC=ÚLTIMO`, moeda REAL, as contas foram pareadas por `CD_CVM`, versão e escala. As descrições padronizadas observadas são: BPA `1` Ativo Total, BPA `1.01` Ativo Circulante, BPP `2` Passivo Total, `2.01` Passivo Circulante, `2.02` Passivo Não Circulante e `2.03` Patrimônio Líquido Consolidado; DRE `3.11` admite somente descrições consolidadas de lucro/prejuízo. Descrições diferentes foram registradas e excluídas do pareamento. No recorte completo, `TA=BPP[2]` e `BPP[2]=BPP[2.01]+BPP[2.02]+BPP[2.03]` tiveram resíduo máximo zero em 431 empresas de 2023 e 437 de 2024. Portanto, `BPP[2]/TA=1` e inclui patrimônio líquido neste recorte.

O procedimento histórico selecionava a maior versão por conta separadamente, usava `BPP[2]/TA` e produzia 440 linhas em 2023 e 436 em 2024 após denominadores inválidos. O recorte corrigido retira chaves duplicadas por conta e exige versão/escala comuns para sete contas. A comparação por ID encontrou **11 empresas antigas ausentes em 2023 e 2 em 2024**, sem novas empresas na seleção corrigida; a inspeção das 13 mostrou chaves duplicadas nas contas exigidas. Isso explica a diferença de população; não se deve atribuí-la somente à troca de fórmula. Após o pareamento, 2/431 em 2023 e 3/437 em 2024 tinham `TA≤0` ou `CL≤0`, restando 429 e 434 elegíveis. Identidades inválidas: zero. O JSON contábil registra as contagens de contas ausentes, descrições divergentes e duplicidades por conta. Os CSVs por empresa ficam privados.

`ZMJ-T = -4,3 - 4,5(NI/TA) + 5,7((CL+NCL)/TA) - 0,004(CA/CL)` é uma **formulação candidata**. A avaliação direta da função afim concordou com o cálculo por razões até `5,68×10⁻¹⁴` em 2023 e `7,11×10⁻¹⁵` em 2024. Ela não é reprodução comprovada do Zmijewski original nem modelo calibrado de insolvência.

| Ano | Pareadas | Denom. inválidos | Elegíveis | Identidade inválida | Score antigo médio | Score corrigido médio | MAE correção | Resíduo afim máx. |
|---|---|---|---|---|---|---|---|---|
| 2023 | 431 | 2 | 429 | 0 | 1.493912 | 2.950972 | 5.552801 | 5.68e-14 |
| 2024 | 437 | 3 | 434 | 0 | 1.709036 | 3.771716 | 6.061049 | 7.11e-15 |

| Ano | n | Mín. | P1 | P10 | Mediana | P90 | P99 | Máx. | Razão >1 |
|---|---|---|---|---|---|---|---|---|---|
| 2023 | 429 | 0.007153 | 0.101502 | 0.342384 | 0.668008 | 0.993720 | 4.610267 | 165.236188 | 42 |
| 2024 | 434 | 0.000014 | 0.095246 | 0.330243 | 0.671269 | 1.028429 | 5.683301 | 197.688047 | 47 |

As faixas de calibração de 2023 e os extremos de avaliação de 2024 foram:

| Variável | Calib. mín. | P1 | P50 | P99 | Calib. máx. | Teste mín. | Teste máx. |
|---|---|---|---|---|---|---|---|
| NI/TA | -19.361507 | -0.525736 | 0.030655 | 0.386266 | 1.670236 | -29.643302 | 0.486326 |
| (CL+NCL)/TA | 0.007153 | 0.101502 | 0.668008 | 4.610267 | 165.236188 | 0.000014 | 197.688047 |
| CA/CL | 0.011483 | 0.034993 | 1.492869 | 15.357471 | 63.371628 | 0.007909 | 3334.000000 |

### Diagnóstico numérico Concrete ML

No run histórico com `BPP[2]/TA`, uma observação apresentou diferença assinada de `0,366775211485` entre sklearn float e Concrete ML adaptado a 8 bits. A ablação em sklearn com entradas quantizadas e reconstruídas atribuiu `0,3523535072` à entrada; o restante `0,0144217042` agrega pesos, operações e saída. A entrada `NI/TA=0,0783372510` foi reconstruída como zero pelo quantizador compartilhado, com faixa `[-19,3615069476; 63,3716278737]`, escala `0,32444366597`, zero point `-68` e offset `128`. O extremo de teste `CA/CL=3334` **não é** essa observação. O experimento não separou causalmente os três componentes do resíduo.

No recorte corrigido, a varredura de 3–12 bits mantém coeficientes fixos `[-4,5; 5,7; -0,004]` e intercepto `-4,3`, sem refit. Os erros da tabela são nas 434 linhas de 2024 e incluem extremos fora da faixa; não são erro criptográfico.

| Bits | MAE só entrada | MAE adaptado | Máx. adaptado | Range mín. | Range máx. | Escala | Zero point |
|---|---|---|---|---|---|---|---|
| 3 | 5.097073 | 2.803962 | 218.400091 | -19.361507 | 165.236188 | 26.371099 | -3.0 |
| 4 | 4.884829 | 8.996300 | 276.808309 | -19.361507 | 165.236188 | 12.306513 | -6.0 |
| 5 | 4.573812 | 4.245245 | 244.910749 | -19.361507 | 165.236188 | 5.954764 | -13.0 |
| 6 | 4.130124 | 4.110979 | 237.376120 | -19.361507 | 165.236188 | 2.930122 | -25.0 |
| 7 | 3.367846 | 3.371340 | 230.355201 | -19.361507 | 165.236188 | 1.453525 | -51.0 |
| 8 | 1.568886 | 1.573293 | 228.537821 | -19.361507 | 165.236188 | 0.723913 | -101.0 |
| 9 | 1.118617 | 1.119597 | 230.132095 | -19.361507 | 165.236188 | 0.361248 | -202.0 |
| 10 | 0.854044 | 0.855748 | 230.706204 | -19.361507 | 165.236188 | 0.180447 | -405.0 |
| 11 | 0.710488 | 0.709983 | 231.212438 | -19.361507 | 165.236188 | 0.090180 | -809.0 |
| 12 | 0.638726 | 0.638728 | 231.409899 | -19.361507 | 165.236188 | 0.045079 | -1618.0 |

### CKKS: todas as 434 observações elegíveis de 2024

O run C usa CKKSML `0.1.0`, packing `auto`, segurança `128_classic`, anel `8192`, `4096` slots, escala `35`, profundidade multiplicativa `1`, uma operação `mul`, duas `rotate` e dois `wsum` por grupo. Foram um grupo, um ciphertext de entrada e um de saída; calibração com 429 linhas de 2023. Compilação `2,793354 s`, geração de chaves `0,051124 s`, cifragem `0,017763 s`, avaliação `0,039485 s`, decifragem `0,024089 s`, execução total `0,085782 s`. Os tempos são locais, não comparáveis diretamente com TFHE.

O `CKKSInputRangeWarning` correspondeu a **uma linha com `CA/CL=3334`**, acima do máximo calibrado `63,371628`. `simulate` e `adapted_clear` coincidiram, e o erro funcional de `12,829072910` dessa linha explica o MAE funcional completo. Mantém-se o resultado completo como principal:

| Conjunto | n | MAE funcional | MAE simulação | MAE criptográfico | MAE total | Máx. total |
|---|---|---|---|---|---|---|
| Principal: 434 linhas | 434 | 0.029560 | 0.029560 | 0.000005378 | 0.029565 | 12.829078 |
| Diagnóstico: 433 sem clipping | 433 | 0.000000 | 0.000000 | 0.000005378 | 0.000005 | 0.000024 |

Definições: funcional = `simulate − referência afim`; simulação = `simulate − adapted_clear`; criptográfico = `execute − simulate`; total = `execute − referência afim`. O resultado sem a linha recortada é análise diagnóstica **posterior**, não uma população principal alternativa nem justificativa para recalibrar com o teste.

### TFHE e parâmetros criptográficos

N01 selecionou deterministicamente 12 linhas cobrindo as seis folhas ocupadas no teste, faixas de score e proximidade dos limiares de validação. CVM selecionou 13 linhas por tercis de score e proximidade de zero/quartis de 2023; a função afim não tem folhas. Em ambos, `p_error` solicitado e efetivo e `global_p_error` efetivo foram registrados. O número de operações PBS e parâmetros de circuito além desses valores **não foram expostos nos artefatos persistidos**; não há contagem verificada a apresentar. A API de alto nível TFHE não separou geração de chaves, cifragem, avaliação e decifragem. As duas configurações não estimam probabilidade de falha nem tendência de custo.

| Estudo | Run | p solicitado | p efetivo | global p efetivo | n sim./FHE | Compilação (s) | FHE total (s) | Sim. difere quant. | MAE sim.−quant. | FHE difere quant. | PBS |
|---|---|---|---|---|---|---|---|---|---|---|---|
| N01 | N | 0.001000 | 0.000991183395 | 0.000991183395 | 1000/12 | 3.290009 | 38.471622 | 7/1000 | 0.000094 | 0/12 | indisponível |
| N01 | N | 0.000010 | 9.10599969e-06 | 9.10599969e-06 | 1000/12 | 3.934398 | 37.863968 | 0/1000 | 0.000000 | 0/12 | indisponível |
| CVM | T | 0.001000 | 0.000999452947 | 0.000999452947 | 13/13 | 0.826816 | 0.257316 | 0/13 | 0.000000 | 0/13 | indisponível |
| CVM | T | 0.000010 | 8.41279355e-06 | 8.41279355e-06 | 13/13 | 0.494903 | 0.187723 | 0/13 | 0.000000 | 0/13 | indisponível |

Na CVM, simulação e FHE coincidiram nas 13 linhas nas duas configurações; o MAE de adaptação em relação à função afim foi `19,375576` na amostra e `1,573293` nas 434 linhas a 8 bits. No N01, o run estratificado inicial observou diferença simulação–FHE, mas FHE coincidiu com o quantizado em claro nas 12 linhas. A repetição pareada S encontrou 7/1000 divergências entre simulação e quantizado com `p_error=0,001`, zero com `0,00001`, e 0/12 divergências FHE–quantizado nas duas. Nenhuma divergência foi classificada como falha criptográfica observada. Fidelidade funcional (`quantizado − float`) e criptográfica (`FHE − quantizado` ou, explicitamente, `FHE − simulação`) são medidas distintas.

## Figuras, matriz de feedbacks e limitações

Figuras reproduzidas exclusivamente em Python por `experiments/plot_closure_figures.py`: `artigo/assets/fig07_n01_precisao_20261211.{png,svg}` e `artigo/assets/fig08_cvm_tfhe_precisao_20261211.{png,svg}`. Seus SHA-256 dos PNGs e validações constam de `docs/relatorio-validacao-2026-12-11.md`.

| Exigência | Estado verificável | Evidência e limitação |
|---|---|---|
| Reproduzir N01 e reconciliar artigo | Executado | Run histórico reproduzido; quatro indicadores idênticos; `docs/relatorio-freddie-mac-2026-12-11.md`. |
| Separar entrada, rota/folha e valor da folha | Executado neste N01 | `n01_components_3_12.json`; reconstrução exata em claro, contrafactuais de entrada e limiar com interação; não extrapolar para outros modelos. |
| Políticas absolutas e capacidades 10/25/50/75/90% | Executado | JSON de políticas e `n01_capacity_5_scenarios.json`; cenários experimentais, empates por índice. |
| Corrigir CVM e auditar exclusões | Executado | Run A, CSVs privados e resumo contábil; 13 exclusões adicionais associadas a chaves duplicadas. |
| Diagnosticar diferença CVM de ~0,367 | Parcialmente isolado | Ablação da entrada em uma observação; resíduo de `0,0144217042` sem separação de pesos/operações/saída. |
| Varredura CVM e TFHE estratificado | Executado no escopo indicado | Run T, 434 linhas em claro, 13 cifradas; duas configurações, sem estimativa de taxa de falha. |
| CKKS integral 2024 e clipping | Executado | Run C, 434 linhas e análise de 433 sem a afetada; uma observação recortada. |
| Parâmetros criptográficos e PBS | Parcial | `p_error`, `global_p_error`, parâmetros CKKS e tempos persistidos; PBS TFHE indisponível nos artefatos. |
| Inventário BR04-C | Em execução externa na última evidência | Não foi interrompido nem usado para bloquear o recorte 2023–2024; consultar seu manifesto para estado atual. |

Limites centrais: não há rótulo de insolvência CVM, validação causal ou políticas bancárias observadas; a amostra TFHE é pequena; as análises derivadas N01 não têm Run ID próprio do executor; comparações de tempo entre bibliotecas não são benchmark controlado. `artigo/protocolo-experimental.md`, `artigo/trabalhos-relacionados.md` e `artigo/matriz-bibliografica.csv` aparecem como **três exclusões locais preexistentes** em relação ao commit de referência, sem staging; foram inspecionadas no Git e não restauradas nem removidas por esta missão. O adendo metodológico publicado está em `docs/adendo-protocolo-2026-12-11.md`. A decisão editorial sobre essas exclusões permanece aberta.

Validação desta missão: `venv/bin/python -m py_compile` nos dois scripts complementares passou; `git diff --check` passou; `PYTHONPATH=. venv/bin/python -m pytest -q` passou com **50 testes em 12,36 s** quando o kernel Jupyter pôde abrir socket local. No sandbox, 49 testes passaram e um teste de notebook foi bloqueado por `PermissionError` ao criar o socket, sem evidência de falha de lógica. A reconstrução N01 comparou todas as 49.916 saídas por bit. Nenhum commit ou push foi realizado nesta missão.
