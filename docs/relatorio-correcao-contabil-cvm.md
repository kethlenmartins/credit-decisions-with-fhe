# Relatório intermediário — correção contábil CVM 2023–2024

## Execução e proveniência

Run ID `run-20261211T202049934063Z-dd9e79c45963446fb0dd24056e252d8d`, estado `COMPLETED`. Configuração `configs/experiments/cvm_accounting_2023_2024.yaml`, com manifest, ambiente e hashes no diretório privado `experiments/07_tfhe_ckks_brazilian_finance/results/runs/<Run ID>/`. ZIPs de entrada SHA-256: 2023 `449331031acec7cadbe288f52c8216ef7b523e91c6a2102dc242f7b168c24345`; 2024 `63e9b8dea9970b1b513df0ab1d8e45918dd772b85049d3295575c8c33ab15f3a`.

Foram lidos BPA, BPP e DRE consolidados, data de referência 31/12, `ORDEM_EXERC=ÚLTIMO` e moeda REAL. As contas são pareadas por `CD_CVM`, `VERSAO` e `ESCALA_MOEDA`; conserva-se a última versão comum. Linhas com chaves duplicadas são retiradas; descrições não padronizadas são registradas e não tratadas como equivalentes. Denominadores `TA<=0` ou `CL<=0` são excluídos do escore. Identidades inconsistentes são sinalizadas sem exclusão automática.

## Evidência contábil

Nos registros padronizados observados, `2` é “Passivo Total”, `2.01` é “Passivo Circulante”, `2.02` é “Passivo Não Circulante” e `2.03` é “Patrimônio Líquido Consolidado”. Os BPPs também contêm descrições diferentes em algumas companhias, portanto os códigos não são universalmente intercambiáveis. No recorte completo e pareado, `Ativo Total = Passivo Total` e `Passivo Total = 2.01 + 2.02 + 2.03`, com resíduos máximos absolutos zero em ambos os anos. Isso demonstra empiricamente que usar `2/TA` como passivo exigível inclui patrimônio líquido nesse recorte.

| Medida | 2023 | 2024 |
|---|---:|---:|
| Empresas com todas as contas na mesma versão | 431 | 437 |
| Identidades válidas | 431 | 437 |
| Denominadores inválidos | 2 | 3 |
| Elegíveis para o escore | 429 | 434 |
| Média do score com `2/TA` no recorte corrigido | 1,4939118037 | 1,7090359958 |
| Média do score com `(2.01+2.02)/TA` | 2,9509723154 | 3,7717163196 |
| MAE da correção, por empresa | 5,5528008929 | 6,0610488094 |
| Diferença máxima entre cálculo por razões e função afim direta | 5,68×10⁻¹⁴ | 7,11×10⁻¹⁵ |

O MAE grande reflete mudanças de sinal e magnitude de patrimônio líquido em companhias específicas; a média assinada da mudança é diferente do MAE. Não se inferiu efeito preditivo ou de política a partir disso.

## Reprodução do procedimento anterior

O código anterior calcula `TL*/TA = BPP[2]/BPA[1]` e seleciona a maior `VERSAO` **independentemente para cada conta** antes do pareamento por companhia. A reexecução local de `yearly_frame` retornou 440 linhas em 2023 e 436 em 2024, com média do score antigo 1,4864455244 e 1,7070598792. A nova seleção exige versão e escala comuns e usa também `2.02` e `2.03`, portanto as contagens e médias não são diretamente comparáveis como efeito puro da troca de fórmula. As colunas `score_legacy` e `score_corrected` dos novos CSVs fornecem a comparação pareada válida.

## Limitações e próxima ação

As linhas com contas faltantes ou descrições fora do padrão não receberam imputação; os totais por conta e as descrições efetivamente observadas constam no JSON privado. A regra de versão comum altera o universo em relação ao experimento anterior. Não há rótulo de insolvência, calibração probabilística nem avaliação de crédito. O próximo passo é usar somente o recorte corrigido nos novos runs TFHE/CKKS e manter o run antigo como evidência histórica da definição anterior.
