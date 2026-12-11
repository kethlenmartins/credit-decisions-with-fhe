# Adendo ao protocolo experimental — 11/12/2026

Este adendo registra as mudanças metodológicas executadas nesta data. O arquivo `artigo/protocolo-experimental.md` está marcado como removido na árvore de trabalho preexistente e não foi restaurado nem sobrescrito nesta sessão. O protocolo histórico, se recuperado, precisa ser conciliado com este adendo antes da entrega.

## Correção contábil CVM

A definição antiga `TL*/TA = BPP[2]/BPA[1]` foi preservada como comparação histórica. Nos registros padronizados de DFP consolidado em 2023 e 2024, `BPP[2]` inclui `BPP[2.03]` (patrimônio líquido). A definição corrigida de passivo exigível é `BPP[2.01]+BPP[2.02]`, validada pelas descrições observadas e pelas identidades patrimoniais. A função candidata é `ZMJ-T=-4,3-4,5 NI/TA+5,7(CL+NCL)/TA-0,004 CA/CL`. Ela é avaliada diretamente, sem ajuste de coeficientes, no baseline matemático e nas implementações homomórficas. Sua origem em formulação posterior não autoriza chamá-la de reprodução comprovada dos coeficientes originais de Zmijewski.

Os arquivos de 2023 calibram as representações numéricas; os de 2024 são avaliados sem seleção de limiares por resultado do teste. As linhas são pareadas por empresa, versão e escala monetária, conservando a maior versão comum. Denominadores não positivos são excluídos; identidades inconsistentes são sinalizadas. O run contábil não alterou nem aguardou o inventário BR04-C completo.

## Freddie Mac N01

A análise derivada do N01 existente cobre bits 3–12 em todas as 49.916 observações do teste. A calibração de 1.000 linhas usa treino e semente 42. Os limiares absolutos são quantis 10%, 50% e 90% da **validação** de 2019. A análise inicial de fração fixa usou 10%, 50% e 90%; a investigação complementar acrescentou 25% e 75%, identificando todas as cinco como cenários experimentais. Ordena-se por score crescente; empates são desfeitos pelo índice original da linha. A integral da DDR é calculada sobre os intervalos definidos pela união dos escores de referência e quantizados e comparada ao MAE. Os arquivos derivados ainda não têm Run ID próprio; sua fonte é o run N01 registrado.

A investigação complementar reconstrói, por bit, as rotas, limiares e valores das folhas do grafo ONNX adaptado, verificando a igualdade com `predict_proba(..., fhe="disable")` na população de teste. A decomposição caminho mais valor da folha só é considerada exata quando essa verificação passa. Os efeitos isolados de quantizar apenas entradas ou apenas limiares são contrafactuais na topologia sklearn, com termo de interação, e não uma alegação sobre etapas internas independentes do Concrete ML. Resultados e correspondências completas estão no handover `artigo/handover-cientifico-2026-12-11.md` e nos JSONs nele referenciados.

## Fidelidade funcional e criptográfica

Para TFHE, a referência é a função afim em float; `disable` mede a adaptação quantizada; `simulate` mede o mesmo circuito sem cifragem; `execute` mede a execução cifrada. A varredura 3–12 bits em claro cobre a população elegível de 2024. A amostra cifrada de 13 linhas é determinística, cobrindo tercis de score e vizinhança de zero e quartis de 2023. O modelo afim não possui folhas; o N01, separadamente, cobriu as seis folhas ocupadas com 12 linhas. Foram solicitados `p_error` de 0,001 e 0,00001 a 8 bits, registrando valores efetivos. Ausência de discordância observada em 13 linhas não estima confiavelmente probabilidade de falha.

Para CKKS, `disable` representa o modelo original encapsulado, `simulate` o programa sem cifragem e `execute` a inferência cifrada. A execução cobriu as 434 observações elegíveis de 2024 com packing automático. Uma observação excedeu a faixa de calibração de 2023 e foi recortada; o erro correspondente é funcional. Tempos foram medidos por `perf_counter` no processo local e não constituem benchmark comparativo entre esquemas.

Na árvore N01, a nova configuração de 8 bits escolhe até 12 observações do teste com cobertura de folhas ocupadas, medianas de tercis de score e proximidade a limiares derivados da validação. Ela registra índices, cobertura e `p_error` solicitado e efetivo. A divergência entre simulação e FHE não é automaticamente classificada como falha criptográfica; compara-se também cada uma com o modelo quantizado em claro.

## Publicação

Os ZIPs CVM, CSVs por empresa, predições individuais e artefatos CKKSML permanecem locais/privados. Documentação e figuras publicáveis contêm apenas agregados e Run IDs. As políticas de crédito descritas são simulações contrafactuais; não há validação causal ou de rentabilidade de concessão real.
