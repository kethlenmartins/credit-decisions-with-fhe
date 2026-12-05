# CKKSML: operação e compatibilidade

## Escopo e fonte primária

Esta nota descreve a instalação local do CKKSML 0.1.0 e o que foi verificado no
wheel `ckksml-0.1.0-py3-none-any.whl` e nos PDFs fornecidos junto a ele. Não
substitui a documentação da biblioteca. O wheel permanece em `ckksml/`, caminho
ignorado pelo Git, e tem SHA-256
`6e2388aa1a36241a874c67f11b5eb48d1ab6537a10c0d0c3dcd9b9dc511dce50` nesta
máquina.

O metadado do wheel declara CKKSML 0.1.0, licença BSD-3-Clause, Python >=3.12,
Linux/POSIX e dependência `openfhe>=1.6`. A documentação local recomenda
OpenFHE 1.6.1.0.24.4 para Ubuntu 24.04. O ambiente criado para esta etapa usa
Python 3.12.3, CKKSML 0.1.0 e OpenFHE 1.6.1.0.24.4, isolado em `.venv-ckks/`;
ele não modifica `.venv-fhe/`.

## Semântica confirmada

Após `fit` em texto claro, `compile(X_calib)` cria o programa e o contexto.
`keygen()` gera as chaves de forma explícita (a biblioteca também aceita geração
preguiçosa). As modalidades observadas são:

| Modo | Implementação observada | Uso no CK01 |
|---|---|---|
| `disable` | estimador sklearn encapsulado | referência adaptada em claro |
| `simulate` | mesmo programa com `NumpyBackend` | isola aproximações/programa sem ruído CKKS |
| `execute` | cifra, avalia em `OpenFHEBackend` e decifra | inferência CKKS real |

Em `execute`, o CKKSML registra `encrypt`, `server` e `decrypt` em `last_run_`,
além de contagens de ciphertexts e operações. A análise deve tratá-los como
tempos exploratórios do processo local, não benchmark generalizável.

## Matriz inicial de compatibilidade

“Documentado” e “implementado” referem-se ao wheel/documentação local;
“validado” exige uma execução deste repositório e não deve ser inferido da mera
existência da classe.

| Modelo | Documentado/implementado no CKKSML local | Validado em claro | Simulação | CKKS real | Estado atual |
|---|---:|---:|---:|---:|---|
| LinearRegression | sim | sim | sim | sim | validado no Run ID `run-20261205T010628500516Z-4c088e65e6584de0a0e6090a70790ff2` |
| DecisionTreeClassifier | sim | sim | sim | sim | CK02, UCI, 1 observação |
| LogisticRegression | sim | sim | sim | sim | CK03, UCI padronizado no cliente, 1 observação |
| RandomForestRegressor | sim | sim | sim | sim | CK04, 2 árvores/profundidade 2, 1 observação |
| XGBRegressor | sim, requer extra XGBoost | sim | sim | sim | CK05, 2 árvores/profundidade 2, 1 observação |

`DecisionTreeRegressor`, `RandomForestClassifier` e `XGBClassifier` também
aparecem na documentação local, mas não foram testados neste repositório.

No Run ID CK01, a referência e `disable` coincidiram, assim como `disable` e
`simulate`, para uma observação. O erro absoluto entre referência e a saída
decriptada de `execute` foi 0,0020279578. O manifesto terminou como
`COMPLETED` e sua verificação de hashes retornou válida. Esse único valor não é
uma distribuição nem estabelece tolerância para os modelos seguintes.

## Configurações CKKS observadas

`CKKSParams` expõe `security_level`, `ring_dim`, `scaling_mod_size`,
`first_mod_size`, `multiplicative_depth`, `depth_margin`, `batch_size`,
`scaling_technique`, `key_switch_technique`, `num_large_digits`,
`secret_key_dist` e `n_threads`. `compile` mede a profundidade do programa e,
quando esses valores ficam automáticos, seleciona a menor dimensão de anel que
satisfaz o nível de segurança e a cadeia de módulos. A API também expõe os
valores efetivos em `fhe_circuit.describe()`.

Não há equivalência direta entre bits de quantização de TFHE e esses parâmetros.
Para árvores, `n_bits` é a largura de quantização de entrada e as comparações
no grid são descritas como exatas; para modelos lineares, `fhe_output="score"`
não usa aproximação polinomial. CK01 mantém os valores padrão documentados e
não reduz `security_level`.

O CKKSML documenta que não usa bootstrapping; portanto, profundidade, cadeia de
módulos e dimensão de anel restringem os modelos executáveis. Entradas além da
faixa de calibração podem ser recortadas e gerar `CKKSInputRangeWarning`; isso
precisa ser avaliado antes de comparar predições.

## Limites operacionais

Executar uma única compilação por vez, começar por uma observação e preservar
cada Run ID antes de aumentar lote. O CK01 não serializa chaves, ciphertexts ou
predições individuais. A API atual não isola pico de RAM; essa lacuna é
registrada no artefato de tempos. CK02--CK05 foram limitados por `timeout 120s`
no processo chamador e por uma observação: não são benchmarks extensivos nem
uma campanha comparativa TFHE--CKKS. XGBoost 1.6.2 exigiu
`setuptools==80.10.2` para fornecer `pkg_resources`; esse pacote emite aviso de
API depreciada ao importar e permanece uma limitação de ambiente.

## Auditoria de encerramento

### Runs e parâmetros efetivos

Todos os seis manifests abaixo estão em estado `COMPLETED` e passaram em
`fhe_credit.experiments verify`. O run CK05
`run-20261205T011928826510Z-e68e6c1d0f9b42c09047ecbd5190d33d` permanece como
evidência de falha (`NameError` por `pkg_resources` ausente); não possui
artefatos de resultado e não entra na matriz de validação.

| Unidade | Run ID | Modelo / saída | Segurança, anel, profundidade, escala |
|---|---|---|---|
| CK01 inicial | `run-20261205T010628500516Z-4c088e65e6584de0a0e6090a70790ff2` | linear / score | 128_classic, 8192, 1, 35 |
| CK01 em lotes | `run-20261205T011743973373Z-e390d93252794537b24c924887d6018a` | linear / score | 128_classic, 8192, 1, 35 |
| CK02 | `run-20261205T011757291042Z-ae64a570cd9e4fe99f3a08bbe8fca844` | árvore / per_tree | 128_classic, 32768, 10, 50 |
| CK03 | `run-20261205T011840890236Z-72b01eba7d234785aea1d88110b4146f` | logística / proba | 128_classic, 32768, 8, 50 |
| CK04 | `run-20261205T011858806677Z-e5bf80abd817458580299e7bbfa03aa8` | floresta / per_tree | 128_classic, 32768, 9, 45 |
| CK05 | `run-20261205T012008570435Z-6a2b05adbbdc4ebb9665d5fd70d36f93` | XGBoost / per_tree | 128_classic, 32768, 9, 50 |

O packing linear foi automático: CK01 processou 1, 2, 4, 8 e 16 observações
com um ciphertext de entrada e um de saída por grupo, reutilizando o mesmo
contexto e as mesmas chaves. As árvores usam `comparison="bits"`, `n_bits=6` e
blocos de folhas: CK02 usou 138 vetores de entrada por grupo; CK04 e CK05,
60. `per_tree` preserva saídas por árvore para pós-processamento local; a
representação não é equivalente ao formato TFHE do Concrete ML.

### Classificação de capacidades

| Funcionalidade | Estado | Evidência / limite |
|---|---|---|
| Inferência CKKS real dos cinco modelos | verificada | seis manifests completos, backend OpenFHE e contagens de ciphertexts |
| Referência, `disable`, `simulate`, `execute` | verificada | artefatos `fidelity.json` registram os quatro estágios e erros pareados |
| Sigmoid logística | verificada | CK03: `fhe_output="proba"`, Chebyshev grau 59; aproximação separada do erro FHE |
| Lote e reuso de chaves linear | verificada | CK01 em 1--16; um contexto/chave por run |
| Batching dos modelos custosos | parcialmente verificada | somente uma observação em CK02--CK05 |
| Controle declarativo de lote e `n_bits` | parcialmente verificada | schedules limitados no código; não há controlador geral de CKKSParams |
| Complexidade RF/XGB | parcialmente verificada | valores estão codificados em 2 árvores/profundidade 2, não parametrizados no YAML |
| Novo dataset sem código | não verificada | adaptador seleciona UCI ou Diabetes por `model_kind` |
| Modelo sklearn/XGBoost externo previamente treinado | parcialmente verificada | CKKSML `from_sklearn_model` foi exercido, mas o adaptador não aceita objeto/artefato externo |
| Bootstrapping | não suportada nesta validação | CKKSML documenta que não o utiliza |

### CKKSML e Concrete ML: diferenças relevantes

Concrete ML usa `fhe="disable"`, `"simulate"` e `"execute"`, mas para modelos
quantizados em TFHE; bits de quantização e seus custos não são parâmetros CKKS.
CKKSML mantém os modos, porém `compile` seleciona contexto OpenFHE e expõe
anel, profundidade, cadeia de módulos, packing e chaves. Para árvores CKKSML
quantiza as entradas (`n_bits`) e representa comparações por bits; em CK01
linear não há quantização nem aproximação no score. Para a logística CKKSML
aproxima sigmoid por Chebyshev e, portanto, `disable`--`simulate` mede também a
aproximação, enquanto `simulate`--`execute` isola o ruído/execução CKKS. Uma
comparação futura deve congelar pré-processamento, modelo, saída e fronteira de
medição; não pode atribuir a diferença apenas ao esquema criptográfico.
