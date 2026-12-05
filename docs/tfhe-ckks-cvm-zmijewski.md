# Comparação emergencial TFHE--CKKS em DFP/CVM

## Método

Foram usados ZIPs DFP locais da CVM, sem download ou inventário novo: BPA, BPP e
DRE consolidados, `DT_REFER=31/12`, `ORDEM_EXERC=ÚLTIMO` e moeda REAL. Foram
validadas as contas `1`/Ativo Total, `1.01`/Ativo Circulante,
`2`/Passivo Total, `2.01`/Passivo Circulante e `3.11`/Lucro ou Prejuízo
Consolidado. Exclusões e denominadores inválidos constam em
`dataset_summary.json` privado.

As variáveis são `x1=lucro líquido/ativo total`, `x2=passivo total/ativo total`
e `x3=ativo circulante/passivo circulante`. A referência direta é
`-4,3 - 4,5*x1 + 5,7*x2 - 0,004*x3`. Uma `LinearRegression` foi ajustada em
2023 e persistida. O objeto foi entregue a Concrete ML e CKKSML por
`from_sklearn_model`; CKKS reidratou os coeficientes no sklearn 1.9 porque o
artefato sklearn 1.5 não é diretamente compatível.

## Resultado executado: uma observação de 2024

| Estágio | TFHE/Concrete ML | CKKS/CKKSML |
|---|---:|---:|
| Fórmula / referência sklearn | 1,035966521 | 1,035966521 |
| Adaptado em claro | 1,402741732 | 1,035966521 |
| Simulação | 1,402741732 | 1,035966521 |
| FHE decriptado | 1,402741732 | 1,035961615 |
| Erro adaptação | 0,366775211 | 0 |
| Erro execução | 0 | 0,000004905 |
| Erro total | 0,366775211 | 0,000004905 |
| Compilação (s) | 1,003 | 5,665 |
| Execução total (s) | 0,035 | 0,056 |

TFHE usou `fhe="execute"`; sua API de alto nível não separou chaves,
cifragem, avaliação e decifragem. CKKS registrou cifragem 0,0098 s, avaliação
0,0273 s e decifragem 0,0174 s. O circuito CKKS usou `128_classic`, anel 8192,
profundidade 1, escala 35, packing automático e um ciphertext de entrada/saída.

## Limitações

É um teste de fidelidade de fórmula, não validação de insolvência, crédito ou
rentabilidade. A diferença TFHE é de adaptação quantizada, pois
claro/simulação/execute coincidiram. Não se executou lote de cinco ou Altman:
não ampliar a campanha após evidência real. Tempos não são benchmark entre
esquemas, pois implementações e fronteiras de medição diferem.
