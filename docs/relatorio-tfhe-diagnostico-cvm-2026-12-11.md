# Relatório intermediário — diagnóstico Concrete ML e TFHE CVM

## Erro de 0,366775 do experimento anterior

O run histórico está em `experiments/07_tfhe_ckks_brazilian_finance/results/runs/emergency-zmijewski-v1/` e usa a definição antiga `BPP[2]/TA`. Sua regressão sklearn tem intercepto `1,4` e coeficientes `[-4,5; 0; -0,004]`, pois `BPP[2]/TA=1` no recorte pareado e o ajuste absorveu o termo `5,7` no intercepto. A observação avaliada tem razões `[0,0783372510; 1; 2,8789624229]`.

No Concrete ML 1.9.0 com 8 bits, o quantizador de entrada é **compartilhado** pelas três features. Faixa de calibração observada `[-19,3615069476; 63,3716278737]`, escala `0,32444366597`, zero point `-68`, offset `128`. A primeira razão daquela observação é reconstruída como zero; a segunda, como `0,9733309979`; a terceira, como `2,9199929937`. Com o modelo sklearn original:

| Etapa | Score da observação | Diferença em relação à etapa anterior |
|---|---:|---:|
| Entrada original, sklearn | 1,0359665208 | — |
| Apenas entrada quantizada e reconstruída, sklearn | 1,3883200280 | 0,3523535072 |
| Concrete ML adaptado em claro | 1,4027417323 | 0,0144217042 |
| Concrete ML simulado e FHE decifrado | 1,4027417323 | 0 |

Assim, **para esta observação** a quantização das entradas explica 0,352354 da diferença assinada de 0,366775. O resíduo de 0,014422 agrega quantização dos pesos, operações e saída; não foi isolado adicionalmente. A coincidência exata de simulação e execução é observação desta pequena execução, não garantia de ausência de falhas futuras. Há extremos no treino e no teste, mas esta ablação, e não sua mera presença, sustenta a atribuição acima. No run antigo, o `CA/CL` máximo do treino foi 63,3716; no teste, 3334. O valor extremo do teste não é a observação usada na comparação de 0,366775.

## Varredura no recorte contábil corrigido

Run ID `run-20261211T202932188213Z-ad855065462442c780d9d76e1c72b23a`, `COMPLETED`. Entradas: os 429 registros de 2023 e 434 de 2024 do Run ID contábil `run-20261211T202049934063Z-dd9e79c45963446fb0dd24056e252d8d`; hashes e versões no manifesto. O modelo agora usa diretamente os coeficientes fixos `[-4,5; 5,7; -0,004]` e intercepto `-4,3`, sem ajuste estatístico. A saída privada `tfhe_results.json` registra os quantis de calibração e avaliação, quantizadores e todos os erros.

| Bits | MAE: só entrada quantizada | MAE: adaptado vs. afim original |
|---:|---:|---:|
| 3 | 5,097073 | 2,803962 |
| 4 | 4,884829 | 8,996300 |
| 5 | 4,573812 | 4,245245 |
| 6 | 4,130124 | 4,110979 |
| 7 | 3,367846 | 3,371340 |
| 8 | 1,568886 | 1,573293 |
| 9 | 1,118617 | 1,119597 |
| 10 | 0,854044 | 0,855748 |
| 11 | 0,710488 | 0,709983 |
| 12 | 0,638726 | 0,638728 |

Os MAEs combinam observações dentro e fora da faixa calibrada; seu valor não deve ser interpretado como erro criptográfico. A decomposição por entrada é contrafactual numérico do mesmo sklearn e não separa pesos de saída. A falta de monotonicidade nos bits baixos impede inferir uma lei simples de precisão.

## Execução cifrada e sensibilidade a `p_error`

A seleção determinística cobriu mínimos, medianas e máximos dos três tercis de score de 2024 e os registros mais próximos de zero e dos quartis de score do treino de 2023. Foram **13 observações únicas** entre 434; os índices e limiares estão no JSON. Cobertura de folhas não se aplica à função afim. Foram feitas duas compilações a 8 bits:

| `p_error` solicitado | `p_error` efetivo | `global_p_error` efetivo | Compilação | FHE total, 13 observações | Discordância simulação–FHE |
|---:|---:|---:|---:|---:|---:|
| 0,001 | 0,0009994529466 | 0,0009994529466 | 0,826816 s | 0,257316 s | 0/13 |
| 0,00001 | 0,0000084127935 | 0,0000084127935 | 0,494903 s | 0,187723 s | 0/13 |

O MAE de adaptação nessa amostra foi 19,375576, com máximo 228,537821, igual nas duas configurações. Simulação e FHE coincidiram nas 13 observações de ambas as compilações; não foi observada falha criptográfica. Diferenças de tempo dessas duas execuções curtas não estabelecem tendência de custo por `p_error`. A API de alto nível usada aqui não separou geração de chaves, cifragem, avaliação e decifragem. Falta medir parâmetros criptográficos efetivos além dos dois valores de erro registrados e aumentar a amostra para estimar probabilidade de falha.
