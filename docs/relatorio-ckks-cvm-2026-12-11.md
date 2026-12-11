# Relatório intermediário — CKKS no recorte CVM corrigido de 2024

O Run ID `run-20261211T202455768459Z-413df478bd7540768a187c6256d1daf8` terminou como `COMPLETED` no executor registrado. Usa os CSVs privados do Run ID contábil `run-20261211T202049934063Z-dd9e79c45963446fb0dd24056e252d8d` como entradas com hashes no manifesto. A saída está em `experiments/07_tfhe_ckks_brazilian_finance/results/runs/<Run ID>/ckks_results.json` e `ckks_predictions_2024.csv`, ambos privados.

A função afim foi passada ao CKKSML sem ajuste de coeficientes: intercepto `-4,3`, coeficientes `[-4,5; 5,7; -0,004]` nas razões `NI/TA`, `(CL+NCL)/TA`, `CA/CL`. O resultado sklearn coincide com a função afim direta do run contábil dentro de `1×10⁻¹⁰`. A compilação usou 429 observações elegíveis de 2023 para calibração; a inferência `execute` cobriu as 434 elegíveis de 2024 em um grupo, com um ciphertext de entrada e um de saída. O run usou CKKSML 0.1.0, packing automático, segurança `128_classic`, dimensão de anel 8192, escala 35, profundidade multiplicativa 1 e 4096 slots. O manifesto registra versões do ambiente e hardware.

| Medida | Valor observado |
|---|---:|
| Compilação | 2,793354 s |
| Geração de chaves | 0,051124 s |
| Cifragem | 0,017763 s |
| Avaliação no servidor | 0,039485 s |
| Decifragem | 0,024089 s |
| Execução total `predict(..., fhe="execute")` | 0,085782 s |
| MAE funcional (`simulate` − função original) | 0,029560076 |
| Erro funcional máximo | 12,829072910 |
| MAE criptográfico (`execute` − `simulate`) | 0,000005378 |
| Erro criptográfico máximo | 0,000023565 |

O CKKSML emitiu `CKKSInputRangeWarning`: **uma das 434 observações** tinha a terceira razão fora da faixa calibrada em 2023 e foi recortada antes da cifragem. O máximo `CA/CL` do treino era 63,371628 e o registro fora da faixa tinha 3334. A comparação linha a linha mostrou erro funcional 12,829073 nessa linha e **zero nas outras 433**; portanto o clipping explica integralmente o MAE funcional observado. A comparação `execute` contra `simulate` isola o erro criptográfico observado do mesmo programa aproximado. Esses tempos locais não são benchmark entre CKKS e TFHE.

O run anterior CVM de uma observação permanece histórico e usa a definição antiga de `BPP[2]/TA`; seus números não foram substituídos. Os dados por companhia e as predições não são destinados à publicação. Uma execução futura com faixa ampliada pode medir o custo de evitar o clipping, desde que sua regra seja declarada como análise de sensibilidade posterior à inspeção do teste.
