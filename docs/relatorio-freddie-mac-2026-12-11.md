# Relatório intermediário — fidelidade e políticas Freddie Mac

## Reprodução integral do N01

O executor registrado reproduziu o N01 com a configuração histórica no Run ID `run-20261211T203411348717Z-45ffe9ad0e164e0c9fdbe247d0e324e4`, estado `COMPLETED` e hashes válidos. Os quatro valores preditivos do teste coincidiram exatamente com o Run ID anterior `run-20261127T234733877676Z-e3206070d8354379b66aeb798aa2d2ab`: ROC-AUC `0,6758737716661918`, AP `0,011571379131236048`, Brier `0,004275598488330677` e log loss `0,027263385085540926`. A configuração histórica ainda seleciona as cinco primeiras linhas para FHE; essa execução foi preservada para reconciliação, sem substituir seus artefatos.

## Origem e método

A análise derivada usa o run N01 existente `run-20261127T234733877676Z-e3206070d8354379b66aeb798aa2d2ab`, com modelo sklearn e matrizes persistidos. O script `experiments/04_numerical_fidelity/N01_freddie_mac_decision_tree/analyze_full_test.py` avaliou as 49.916 observações do teste de 2021 em 3–12 bits; a saída privada está em `results/analyses/<Run ID>/n01_full_test_3_12_policies.json`, SHA-256 `fe62a12044fe610790ab735ffc69f0624ee58bcf3ca7b5d7eeb662e6e42a6761`. Trata-se de **nova análise do run existente**, não de nova execução integral de treinamento N01. A calibração Concrete ML usa 1.000 linhas de treino com semente 42, como no script derivado anterior; os limiares absolutos são quantis 10%, 50% e 90% dos escores da validação de 2019, sem escolha por resultado de 2021.

## Evidência numérica

| Bits | MAE | DDR máxima | Spearman | DDR em fração fixa de 10% |
|---:|---:|---:|---:|---:|
| 3 | 0,002251740 | 1,000000 | indefinido, saída constante | 0,044194 |
| 4 | 0,002251740 | 1,000000 | indefinido, saída constante | 0,044194 |
| 5 | 0,002238429 | 0,998437 | 0,079739 | 0,043874 |
| 6 | 0,001735997 | 0,960273 | 0,421461 | 0,039707 |
| 7 | 0,001603295 | 0,929742 | 0,563865 | 0,036902 |
| 8 | 0,000834411 | 0,725779 | 0,995830 | 0 |
| 9 | 0,000738023 | 0,725779 | 1,000000 | 0 |
| 10 | 0,000069503 | 0,725779 | 1,000000 | 0 |
| 11 | 0,000059014 | 0,725779 | 1,000000 | 0 |
| 12 | 0,000048289 | 0,725779 | 1,000000 | 0 |

A integral exata por intervalos de limiar da DDR coincide com o MAE até erro numérico máximo observado inferior a `9×10⁻¹⁹`. A DDR máxima persiste em um intervalo muito estreito em torno do menor escore de referência; seu valor alto não significa grande erro médio. O JSON registra cada intervalo e as distribuições por folha. Ainda não há ablação que separe causalmente quantização de entrada, mudança de folha e arredondamento da saída.

## Políticas

Limiar absoluto: aprovar quando `p <= τ`. Na validação, os quantis 10% e 50% coincidiram em `0,001006676353552333`, e o quantil 90% foi `0,003755810731767386`, devido aos empates da árvore. No teste, para 8 bits, a DDR nesses limiares foi 0, 0 e 0,206106, respectivamente; para 12 bits, foi 0 nos três. Estes números não foram usados para selecionar os limiares.

Fração fixa: aprovar exatamente `floor(n*f)` observações com menor escore, para `f∈{0,1; 0,5; 0,9}`. Empates são resolvidos pela posição original da linha. Essa regra torna a capacidade determinística, mas a posição da linha é uma convenção operacional, não um sinal de risco. Em 8 bits, as DDRs dessas três frações foram 0, 0 e 0,045076; em 12 bits, foram 0. Frações e regra de empate foram fixadas no script antes da leitura dos resultados do teste.

## Amostra FHE estratificada

O novo Run ID `run-20261211T203820804298Z-11a1806802134107b89b1b832e6ffe7b` terminou `COMPLETED` e passou na verificação de hashes. A configuração `config_stratified.yaml` manteve os anos e o modelo N01, estendeu a varredura em claro a 3–12 bits e compilou a árvore a 8 bits com `p_error=0,001` solicitado. A amostra determinística de **12 observações** cobriu as **seis folhas ocupadas** no teste; as contagens por folha e os índices estão em `fidelity.json`. A seleção incluiu medianas de tercis de score e vizinhanças dos limiares `0,001006676353552333` e `0,003755810731767386`, derivados da validação de 2019.

O `p_error` e `global_p_error` efetivos foram ambos `0,0009911833953914668`. Nas 12 observações, FHE coincidiu exatamente com o modelo quantizado em claro (`MAE=0`), mas diferiu da simulação em uma ou mais saídas (`MAE=0,001305874`). Na simulação das primeiras 10.000 linhas, o MAE em relação ao quantizado em claro foi `0,000137117`. A divergência simulação–FHE **não foi classificada automaticamente como falha criptográfica**, pois a saída FHE coincidiu com a referência do mesmo modelo quantizado em claro nessa amostra.

O Run ID de sensibilidade pareada `run-20261211T204315979322Z-0c753b83864b422eb03ea569b98bf391`, `COMPLETED`, reutilizou os hashes de modelo, matriz e amostra do run estratificado. Para `p_error=0,001`, a simulação diferiu do quantizado em claro em **7 de 1.000** observações (`MAE=0,000094023`); para `p_error=0,00001`, em **0 de 1.000**. Nas mesmas 12 observações selecionadas, nenhuma das duas compilações apresentou diferença entre quantizado em claro, simulação e FHE. Os `p_error` efetivos foram `0,0009911833953914668` e `0,0000091059996859`. Os tempos totais de execução FHE foram 38,47 s e 37,86 s; duas medidas não estabelecem relação de custo. O desvio de simulação observado no run anterior não se repetiu nessas 12 linhas, compatível com comportamento dependente de `p_error`; a amostra é insuficiente para estimar taxa de falha criptográfica.

## Limites e próxima ação

O run base é exploratório, com período de treino 2015–2017, validação 2019 e teste 2021; a análise derivada de políticas ainda não recebeu um Run ID próprio do executor. É necessário realizar ablações instrumentadas para atribuir as mudanças a entrada, folha e saída. A amostra FHE por folhas e faixas de risco não alterou os runs históricos.
