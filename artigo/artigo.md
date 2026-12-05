# Fidelidade Numérica e Estabilidade Decisória na Inferência Homomórfica de Modelos de Risco Financeiro: Uma Avaliação Experimental de TFHE e CKKS

**Kethlen Martins da Silva**
Instituto de Tecnologia e Liderança — Inteli

## Resumo

A avaliação de risco financeiro pode exigir o processamento de informações sensíveis em infraestrutura externa. A criptografia totalmente homomórfica (Fully Homomorphic Encryption — FHE) permite computar sobre dados cifrados, mas exige adaptações na representação numérica e nas operações dos modelos preditivos. Este trabalho examina como essas adaptações afetam a fidelidade das previsões e a estabilidade de decisões financeiras em implementações TFHE e CKKS. A pesquisa reúne dois estudos: uma análise da precisão de quantização de uma árvore de decisão aplicada a 49.916 empréstimos imobiliários do Freddie Mac e uma comparação exploratória entre Concrete ML e CKKSML na inferência de uma função financeira afim inspirada no modelo de Zmijewski, com demonstrações contábeis brasileiras da Comissão de Valores Mobiliários. No primeiro estudo, configurações que preservaram as métricas discriminatórias ainda alcançaram discordância decisória máxima de 72,58%, mesmo com menor erro absoluto médio. No segundo, uma execução pareada separou os erros da adaptação numérica daqueles da avaliação homomórfica. O ponto central é simples: fidelidade numérica, desempenho preditivo, estabilidade decisória e custo computacional precisam ser medidos separadamente em aplicações financeiras de FHE.

**Palavras-chave:** criptografia totalmente homomórfica; TFHE; CKKS; risco financeiro; quantização; estabilidade decisória.

## Abstract

Machine learning models used in financial risk assessment process potentially sensitive information whose confidentiality may be compromised when inference is outsourced to external infrastructures. Fully Homomorphic Encryption (FHE) enables computation over encrypted data, but its application to predictive models requires adaptations in numerical representations and mathematical operations. This study investigates the effects of such adaptations on prediction fidelity and decision stability using TFHE- and CKKS-based implementations. The methodology comprises two experimental studies: an analysis of quantization precision in a decision tree evaluated on 49,916 Freddie Mac mortgage loans, and an exploratory comparison between Concrete ML and CKKSML for evaluating an affine financial function inspired by the Zmijewski model using Brazilian corporate financial statements. In the first study, configurations preserving discrimination metrics exhibited a maximum decision disagreement rate of 72.58%, despite reductions in mean absolute error. In the second, paired encrypted inference revealed distinct contributions from numerical adaptation and homomorphic execution errors. The results highlight the importance of jointly evaluating numerical fidelity, predictive performance, decision stability, and computational cost in financial applications of FHE.

**Keywords:** fully homomorphic encryption; TFHE; CKKS; financial risk; quantization; decision stability.

## 1. Introdução

Avaliar riscos financeiros faz parte de atividades como concessão de crédito, investimento e acompanhamento da saúde financeira de empresas. Modelos estatísticos e computacionais transformam informações contábeis, características contratuais e históricos financeiros em indicadores de apoio à decisão.

Infraestruturas distribuídas e serviços externos de processamento trazem uma dificuldade concreta: quem processa os dados pode precisar recebê-los em texto claro. A criptografia convencional os protege durante armazenamento e transmissão, mas normalmente não durante o cálculo.

A criptografia totalmente homomórfica oferece uma alternativa: permite avaliar funções diretamente sobre dados cifrados. Desde a construção de Gentry (2009), surgiram esquemas com perfis distintos de eficiência e aplicabilidade, entre eles TFHE (Chillotti et al., 2020) e CKKS (Cheon et al., 2017).

Esses esquemas apresentam características distintas quanto à representação numérica e às operações suportadas. Implementações de inferência baseadas em TFHE frequentemente empregam quantização para representar valores originalmente contínuos em domínios discretos, enquanto CKKS permite operações aproximadas sobre valores reais ou complexos.

No contexto financeiro, tais diferenças não se restringem à precisão computacional. Indicadores produzidos por modelos de risco podem ser utilizados em políticas que transformam previsões contínuas em decisões discretas. Uma pequena perturbação numérica pode, portanto, modificar uma decisão quando o resultado se encontra próximo a um limiar operacional.

Por isso, preservar métricas tradicionais de aprendizado de máquina não basta para assegurar equivalência funcional entre um modelo convencional e sua implementação homomórfica.

Diante desse problema, este trabalho investiga a seguinte questão de pesquisa:

**Como as adaptações numéricas necessárias à inferência homomórfica influenciam a fidelidade dos indicadores financeiros e a estabilidade das decisões derivadas desses indicadores?**

A investigação reúne dois estudos. O primeiro analisa como a precisão de quantização afeta previsões e decisões em risco de crédito imobiliário. O segundo compara, de forma exploratória, implementações TFHE e CKKS ao avaliar uma função financeira em dados contábeis brasileiros.

As principais contribuições deste trabalho são:

1. Uma metodologia de avaliação que distingue erros de adaptação numérica, simulação e execução homomórfica.
2. Uma análise matemática da relação entre erro absoluto médio e discordância de decisões por limiar.
3. Uma avaliação empírica da estabilidade decisória de uma árvore de decisão quantizada sobre dados reais de crédito imobiliário.
4. Uma prova de viabilidade da inferência homomórfica pareada com TFHE e CKKS sobre dados financeiros brasileiros.

O trabalho restringe-se à inferência homomórfica, mantendo o treinamento dos modelos em texto claro.

## 2. Fundamentação teórica

### 2.1. Criptografia totalmente homomórfica

Um esquema de criptografia homomórfica permite avaliar funções sobre dados cifrados de modo que o resultado, após a decifragem, corresponda à avaliação da função sobre os dados originais, respeitando as propriedades e limitações do esquema empregado.

Considere um esquema constituído pelos algoritmos de geração de chaves, cifragem, avaliação e decifragem:

$$
(pk,sk,evk)\leftarrow KeyGen(1^\lambda),
$$

$$
c_i\leftarrow Enc(pk,x_i),
$$

$$
c_f\leftarrow Eval(evk,f,c_1,\ldots,c_n),
$$

$$
\hat{y}\leftarrow Dec(sk,c_f),
$$

em que $\lambda$ representa o parâmetro de segurança, $pk$ a chave pública, $sk$ a chave secreta e $evk$ o material criptográfico necessário à avaliação.

A propriedade de correção estabelece que o resultado decriptado deve corresponder à função avaliada no domínio de mensagens do esquema. Para esquemas de aritmética aproximada, a equivalência é expressa em termos de um erro numérico admissível.

A possibilidade de avaliar funções arbitrárias sobre dados cifrados fundamenta a criptografia totalmente homomórfica. Entretanto, a execução prática dessas funções depende de fatores como profundidade multiplicativa, crescimento de ruído, representação das mensagens e parâmetros criptográficos.

### 2.2. TFHE e representação quantizada

O esquema TFHE, desenvolvido a partir de construções baseadas em Learning With Errors e variantes sobre estruturas algébricas, utiliza técnicas de bootstrapping para viabilizar computações homomórficas sobre mensagens cifradas.

Uma característica relevante de implementações modernas dessa família é o programmable bootstrapping, que permite combinar a renovação criptográfica do ciphertext com a avaliação de determinadas funções.

No contexto de aprendizado de máquina, a biblioteca Concrete ML adapta modelos convencionais para representações compatíveis com a computação homomórfica inteira.

Uma transformação de quantização uniforme pode ser representada genericamente por:

$$
q(x)=\operatorname{clip}\left(
\operatorname{round}\left(\frac{x}{s}\right)+z,
q_{\min},q_{\max}
\right),
$$

em que $s$ representa o fator de escala, $z$ o ponto zero e $q_{\min}$ e $q_{\max}$ os limites da representação discreta.

A reconstrução aproximada do valor original é dada por:

$$
\tilde{x}=s(q(x)-z).
$$

O número de bits influencia a quantidade de valores representáveis e, consequentemente, a granularidade da quantização. Contudo, a fidelidade final de um modelo depende também das faixas de calibração, dos parâmetros quantizados, das operações intermediárias e da representação das saídas.

A execução criptográfica pode preservar exatamente o resultado do circuito inteiro, mesmo quando esse resultado difere substancialmente da referência original em ponto flutuante.

### 2.3. CKKS e aritmética aproximada

O esquema CKKS, apresentado por Cheon et al. (2017), foi desenvolvido para permitir computações homomórficas aproximadas sobre valores reais e complexos.

Diferentemente de representações estritamente inteiras, CKKS utiliza uma codificação com fator de escala que permite representar valores contínuos em estruturas polinomiais compatíveis com operações criptográficas.

De maneira simplificada, um valor real $x$ pode ser associado a uma representação escalada:

$$
m\approx\Delta x,
$$

em que $\Delta$ representa o fator de escala.

Durante operações multiplicativas, a escala e o ruído podem crescer. Operações de rescaling permitem controlar esse crescimento, consumindo níveis da cadeia de módulos e introduzindo erros adicionais de aproximação.

A configuração de CKKS envolve parâmetros como dimensão do anel, cadeia de módulos, escala e profundidade multiplicativa.

Outra característica relevante é a possibilidade de packing, que permite representar múltiplos valores em um mesmo ciphertext e realizar operações paralelas sobre esses valores.

Neste trabalho, utiliza-se CKKSML, uma biblioteca de inferência homomórfica com backend OpenFHE. A avaliação experimental considera a versão disponível durante o desenvolvimento da pesquisa.

### 2.4. Comparação entre TFHE e CKKS

| Característica | TFHE / Concrete ML | CKKS / CKKSML |
|---|---|---|
| Representação utilizada | Valores discretos quantizados | Aritmética aproximada |
| Adaptação numérica | Quantização de entradas, parâmetros e operações | Codificação, escala e aproximação de operações |
| Operações características | Circuitos inteiros e funções compatíveis com bootstrapping programável | Operações aritméticas sobre valores codificados |
| Paralelismo | Dependente da implementação e do circuito | Packing de múltiplos valores |
| Fontes de desvio | Adaptação numérica e eventuais falhas de avaliação | Codificação, aproximação e operações criptográficas |
| Parâmetros relevantes | Precisão de quantização e configuração criptográfica | Dimensão do anel, escala, módulos e profundidade |

As diferenças apresentadas referem-se às propriedades dos esquemas e às implementações utilizadas. Não existe equivalência direta entre o número de bits de quantização do Concrete ML e os parâmetros de escala do CKKS.

### 2.5. Avaliação de risco financeiro

A avaliação quantitativa de riscos financeiros possui uma tradição anterior à utilização contemporânea de aprendizado de máquina.

Beaver (1966) investigou a capacidade de indicadores contábeis individuais de distinguir empresas financeiramente saudáveis de empresas em dificuldades. Posteriormente, Altman (1968) utilizou análise discriminante multivariada para combinar diferentes dimensões da saúde financeira empresarial.

A formulação clássica do Z-Score de Altman, expressa com razões em escala decimal, é:

$$
Z_A=1.2X_1+1.4X_2+3.3X_3+0.6X_4+0.999X_5,
$$

em que os indicadores representam capital de giro, lucros retidos, resultado operacional, relação entre valor de mercado do patrimônio e passivo, e giro dos ativos.

Zmijewski (1984), por sua vez, investigou problemas metodológicos associados à estimação de modelos de dificuldades financeiras, particularmente os vieses decorrentes da seleção amostral e da utilização de observações com informações completas.

A formulação Probit associa uma variável latente a uma combinação linear dos indicadores:

$$
Z_m=\beta_0+\boldsymbol{\beta}^{T}\mathbf{x}.
$$

A transformação probabilística correspondente é dada por:

$$
P(Y=1\mid\mathbf{x})=\Phi(Z_m),
$$

em que $\Phi$ representa a função de distribuição acumulada da normal padrão.

A aplicação de coeficientes históricos a uma população distinta não assegura, entretanto, que essa transformação produza probabilidades calibradas para a nova população.

Neste trabalho, Altman constitui fundamentação financeira complementar. A avaliação brasileira utiliza uma função afim inspirada em Zmijewski, sem pretensão de validar sua capacidade preditiva de falência.

## 3. Trabalhos relacionados

A aplicação de criptografia homomórfica à inferência de aprendizado de máquina envolve desafios relacionados à compatibilidade das operações, à precisão numérica e à eficiência computacional.

Frery et al. (2023) investigam a avaliação privada de modelos baseados em árvores utilizando TFHE. A representação quantizada e a utilização de mecanismos de avaliação compatíveis com o esquema permitem adaptar modelos que dependem de comparações e operações discretas.

No domínio financeiro, Yılmaz et al. (2026) investigam a aplicação de Concrete ML à avaliação de indicadores financeiros de companhias abertas turcas. O estudo utiliza modelos de aprendizado de máquina associados a scores financeiros, estabelecendo uma conexão entre técnicas de inferência homomórfica e indicadores derivados de demonstrações contábeis.

A utilização desses indicadores apresenta uma característica particularmente relevante para a avaliação criptográfica: quando sua formulação matemática é conhecida, é possível estabelecer uma referência determinística para medir os desvios introduzidos por diferentes implementações.

| Trabalho | Domínio | Abordagem | Relação com esta pesquisa |
|---|---|---|---|
| Altman (1968) | Dificuldades financeiras | Análise discriminante multivariada | Fundamentação de scores contábeis |
| Zmijewski (1984) | Dificuldades financeiras | Modelos Probit e análise de vieses | Fundamentação da função financeira |
| Cheon et al. (2017) | Criptografia | Aritmética homomórfica aproximada | Fundamentação de CKKS |
| Chillotti et al. (2020) | Criptografia | Computação homomórfica baseada em torus | Fundamentação de TFHE |
| Frery et al. (2023) | Aprendizado de máquina privado | Inferência de árvores com TFHE | Adaptação de modelos quantizados |
| Yılmaz et al. (2026) | Avaliação financeira privada | Concrete ML e indicadores financeiros | Referência experimental financeira |

O presente trabalho combina essas perspectivas ao investigar não apenas a execução homomórfica, mas também a propagação de desvios numéricos até regras de decisão.

Não se pretende estabelecer uma lacuna exaustiva da literatura ou reivindicar ineditismo teórico. A contribuição concentra-se na integração dessas dimensões em um protocolo experimental aplicado a dados financeiros reais.

## 4. Formulação do problema

### 4.1. Decomposição das perturbações numéricas

Seja $f$ um modelo de referência em ponto flutuante. A adaptação desse modelo para inferência homomórfica produz uma implementação $f_a$, cuja representação numérica pode diferir da original.

Definem-se quatro resultados:

$$
p_i=f(x_i),
$$

$$
p_i^{a}=f_a(x_i),
$$

$$
p_i^{s}=f_s(x_i),
$$

$$
p_i^{h}=Dec(sk,Eval(evk,f_a,Enc(pk,x_i))).
$$

Esses resultados correspondem, respectivamente, à referência convencional, à execução adaptada em texto claro, à simulação e à execução homomórfica real.

A perturbação total é dada por:

$$
\varepsilon_i=p_i^{h}-p_i.
$$

Adicionando e subtraindo os resultados intermediários, obtém-se:

$$
\varepsilon_i=
(p_i^{a}-p_i)
+(p_i^{s}-p_i^{a})
+(p_i^{h}-p_i^{s}).
$$

Assim, o erro total pode ser decomposto em:

$$
\varepsilon_i=
\varepsilon_i^{a}+
\varepsilon_i^{s}+
\varepsilon_i^{h},
$$

em que os termos representam, respectivamente, os desvios associados à adaptação, à simulação e à execução criptográfica.

Pela desigualdade triangular:

$$
|\varepsilon_i|\leq
|\varepsilon_i^{a}|+
|\varepsilon_i^{s}|+
|\varepsilon_i^{h}|.
$$

Essa decomposição permite identificar em qual estágio surge uma divergência numérica, embora não isole automaticamente todas as operações internas responsáveis pelo erro.

### 4.2. Estabilidade de decisões financeiras

Considere uma política de decisão por limiar:

$$
d_i(\tau)=\mathbb{1}[p_i\leq\tau].
$$

A decisão correspondente à previsão perturbada é:

$$
\hat{d}_i(\tau)=\mathbb{1}[\hat{p}_i\leq\tau].
$$

Define-se a taxa de discordância decisória (Decision Disagreement Rate — DDR) como:

$$
D(\tau)=\frac{1}{N}
\sum_{i=1}^{N}
\mathbb{1}[d_i(\tau)\neq\hat{d}_i(\tau)].
$$

A métrica representa a proporção de observações cujas decisões diferem entre a referência e a implementação avaliada, para determinado limiar.

A ocorrência de discordância implica que a perturbação atravessou a fronteira decisória. Portanto:

$$
d_i(\tau)\neq\hat{d}_i(\tau)
\Rightarrow
|p_i-\tau|\leq|\hat{p}_i-p_i|.
$$

A estabilidade depende tanto da magnitude do erro quanto da distância entre a previsão e o limiar.

### 4.3. Relação entre fidelidade numérica e discordância integrada

Para uma observação individual, a discordância ocorre quando:

$$
\tau\in
[\min(p_i,\hat{p}_i),\max(p_i,\hat{p}_i)).
$$

O comprimento desse intervalo corresponde ao erro absoluto:

$$
\int_{\mathbb{R}}
\mathbb{1}[d_i(\tau)\neq\hat{d}_i(\tau)]\,d\tau
=
|p_i-\hat{p}_i|.
$$

Somando sobre as observações:

$$
\int_{\mathbb{R}}D(\tau)\,d\tau
=
\frac{1}{N}\sum_{i=1}^{N}|p_i-\hat{p}_i|.
$$

Consequentemente:

$$
\boxed{
\int_{\mathbb{R}}D(\tau)\,d\tau
=\mathrm{MAE}
}
$$

Quando as previsões pertencem ao intervalo $[0,1]$, a integral pode ser restringida a esse domínio.

Essa identidade estabelece uma interpretação decisória para o erro absoluto médio: o MAE corresponde à discordância integrada sobre o domínio dos limiares.

Entretanto, a redução da área sob a função de discordância não implica necessariamente a redução de seu valor máximo.

Em modelos que concentram muitas observações em uma mesma previsão, como árvores de decisão, uma pequena perturbação pode modificar simultaneamente as decisões de um grupo numeroso. Nesse caso, a redução do erro pode diminuir o comprimento do intervalo de discordância sem reduzir sua magnitude máxima.

## 5. Metodologia experimental

### 5.1. Organização dos estudos

A avaliação foi dividida em dois estudos com objetivos complementares.

| Estudo | Dados | Modelo | Implementação | Objetivo |
|---|---|---|---|---|
| A | Freddie Mac | Árvore de decisão | Concrete ML / TFHE | Quantização e estabilidade decisória |
| B | CVM | Regressão linear | Concrete ML / TFHE e CKKSML / CKKS | Comparação da fidelidade numérica |

O Estudo A investiga os efeitos da adaptação numérica em uma população de teste ampla, enquanto o Estudo B constitui uma prova de viabilidade da comparação entre os dois ambientes criptográficos.

Os estudos respondem a perguntas diferentes; seus resultados não formam uma comparação direta de desempenho entre modelos ou bases distintas.

### 5.2. Estudo A — Crédito imobiliário

Foram utilizadas amostras anuais do Freddie Mac Single-Family Loan-Level Dataset, que disponibiliza informações sobre originação e acompanhamento mensal de empréstimos imobiliários.

A variável-alvo corresponde à ocorrência de atraso igual ou superior a 90 dias nos primeiros 12 meses após a data programada do primeiro pagamento.

Observações com acompanhamento insuficiente ou desfecho indeterminado foram excluídas conforme os critérios de elegibilidade experimental.

As variáveis preditoras correspondem a informações disponíveis na originação:

- Escore de crédito;
- Razão entre dívida e renda;
- Razão entre financiamento e valor do imóvel;
- Razão combinada entre financiamento e valor do imóvel;
- Saldo principal original;
- Prazo contratual;
- Número de mutuários.

O conjunto de teste temporal de 2021 compreende 49.916 empréstimos elegíveis, com prevalência aproximada de 0,43% para o evento investigado.

Foi utilizada uma árvore de decisão implementada em scikit-learn, com profundidade máxima igual a três e mínimo de 100 observações por folha.

O modelo foi treinado em texto claro e adaptado ao Concrete ML 1.9.0.

Inicialmente, foram avaliadas configurações de quantização entre 3 e 12 bits sobre um subconjunto de 10.000 observações. Posteriormente, as configurações de 3, 7, 8, 9, 10 e 12 bits foram avaliadas sobre o conjunto de teste completo.

As configurações de 9 e 10 bits também foram submetidas à execução homomórfica real sobre cinco observações selecionadas deterministicamente.

### 5.3. Estudo B — Demonstrações financeiras brasileiras

O segundo estudo utilizou Demonstrações Financeiras Padronizadas (DFP) disponibilizadas pela Comissão de Valores Mobiliários.

Foram consideradas demonstrações consolidadas referentes aos exercícios encerrados em 31 de dezembro de 2023 e 2024, utilizando informações do Balanço Patrimonial Ativo, Balanço Patrimonial Passivo e Demonstração do Resultado do Exercício.

A construção do conjunto experimental considerou os registros identificados como último exercício, expressos em reais, e aplicou critérios de seleção relacionados à disponibilidade das contas, versões das demonstrações e validade dos denominadores.

Após o processamento, foram obtidas 440 observações para 2023 e 436 para 2024.

As contas utilizadas na implementação experimental são apresentadas a seguir.

| Variável | Demonstração | Código | Descrição |
|---|---|---|---|
| $TA$ | BPA | 1 | Ativo total |
| $CA$ | BPA | 1.01 | Ativo circulante |
| $TL^*$ | BPP | 2 | Passivo total, conforme extração experimental |
| $CL$ | BPP | 2.01 | Passivo circulante |
| $NI$ | DRE | 3.11 | Lucro ou prejuízo consolidado |

A função financeira implementada foi:

$$
Z_m^*=-4.3
-4.5\frac{NI}{TA}
+5.7\frac{TL^*}{TA}
-0.004\frac{CA}{CL}.
$$

A notação $TL^*$ distingue a conta utilizada na implementação da definição de passivo exigível requerida pelo indicador convencional de alavancagem.

A conta de passivo total da estrutura brasileira pode incluir o patrimônio líquido. Portanto, a equivalência entre essa conta e o passivo exigível não está estabelecida neste experimento.

Essa limitação não impede a avaliação da fidelidade computacional de uma mesma função de referência, mas impede interpretar o resultado como reprodução contabilmente validada do score original de Zmijewski.

Foi ajustada uma regressão linear utilizando as três razões financeiras como variáveis de entrada e a função calculada como variável-alvo.

A escolha da regressão linear permite controlar a complexidade computacional e utilizar uma referência matemática conhecida. Como a função-alvo é afim, o treinamento não busca descobrir uma relação empírica entre indicadores e falência, mas reproduzir uma função determinística.

Os dados de 2023 foram utilizados no ajuste e os dados de 2024 constituíram o conjunto temporal de teste.

O mesmo conjunto de coeficientes foi adaptado aos dois ambientes criptográficos. Em razão de incompatibilidades de serialização entre as versões 1.5 e 1.9 do scikit-learn, os coeficientes e o intercepto foram reconstituídos no segundo ambiente sem novo treinamento.

O Concrete ML foi configurado com quantização de 8 bits. A configuração CKKS utilizou nível de segurança declarado `128_classic`, dimensão do anel de 8192, profundidade multiplicativa igual a um e parâmetro de escala 35.

A avaliação homomórfica real foi realizada sobre uma observação de 2024, mantendo a mesma referência numérica para os dois ambientes.

### 5.4. Métricas

A avaliação considera quatro dimensões.

| Dimensão | Métricas |
|---|---|
| Desempenho preditivo | ROC-AUC e precisão média |
| Fidelidade numérica | MAE, RMSE, erro absoluto e preservação da ordenação |
| Estabilidade decisória | DDR e DDR máxima |
| Desempenho computacional | Compilação, execução e tamanho reportado das chaves |

O erro absoluto médio é definido por:

$$
\mathrm{MAE}=
\frac{1}{N}\sum_{i=1}^{N}|p_i-\hat{p}_i|.
$$

A raiz do erro quadrático médio é dada por:

$$
\mathrm{RMSE}=
\sqrt{
\frac{1}{N}\sum_{i=1}^{N}(p_i-\hat{p}_i)^2
}.
$$

No Estudo A, a estabilidade também é avaliada por uma versão ponderada da DDR:

$$
D_w(\tau)=
\frac{
\sum_{i=1}^{N}w_i
\mathbb{1}[d_i(\tau)\neq\hat{d}_i(\tau)]
}{
\sum_{i=1}^{N}w_i
},
$$

em que $w_i$ corresponde ao saldo principal original do empréstimo.

Essa métrica representa a proporção do valor original dos empréstimos associada às decisões discordantes, não uma estimativa direta de perdas financeiras.

## 6. Resultados

### 6.1. Influência da quantização no desempenho preditivo

A Tabela 1 apresenta os resultados da inferência quantizada em texto claro sobre o conjunto de teste completo do Estudo A.

**Tabela 1 — Desempenho preditivo e fidelidade numérica (N = 49.916).**

| Bits | ROC-AUC | AP | MAE |
|---:|---:|---:|---:|
| Referência | 0,6759 | 0,01157 | — |
| 3 | 0,5000 | 0,00431 | 0,002252 |
| 7 | 0,6203 | 0,00987 | 0,001603 |
| 8 | 0,6688 | 0,01030 | 0,000834 |
| 9 | 0,6759 | 0,01157 | 0,000738 |
| 10 | 0,6759 | 0,01157 | 0,000070 |
| 12 | 0,6759 | 0,01157 | 0,000048 |

<div align="center"><small>Figura 1 — ROC-AUC da árvore quantizada e referência em função da precisão de quantização.</small></div>

![Figura 1 — ROC-AUC por precisão de quantização.](assets/fig01_auc.png)

<div align="center"><small>Figura 2 — Precisão média (AP) da árvore quantizada e referência em função da precisão de quantização.</small></div>

![Figura 2 — Precisão média por precisão de quantização.](assets/fig02_ap.png)

<div align="center"><small>Figura 3 — Erro absoluto médio em escala logarítmica por precisão de quantização.</small></div>

![Figura 3 — MAE por precisão de quantização.](assets/fig03_mae.png)

Na configuração de 3 bits, todas as previsões assumiram valor igual a zero, eliminando a capacidade discriminatória do modelo.

O aumento da precisão de quantização permitiu recuperar as métricas preditivas e reduzir as diferenças numéricas em relação à referência.

As configurações de 9, 10 e 12 bits preservaram a ordenação das previsões e os valores observados de ROC-AUC e precisão média.

Apesar dessa equivalência discriminatória, o erro absoluto médio apresentou redução de aproximadamente 93,5% entre as configurações de 9 e 12 bits.

Esse resultado evidencia que métricas baseadas na ordenação não são suficientes para caracterizar a fidelidade dos valores individuais.

### 6.2. Estabilidade decisória

A Tabela 2 apresenta os valores máximos de discordância decisória observados sobre o domínio dos limiares.

**Tabela 2 — Discordância decisória máxima.**

| Bits | DDR máxima | DDR ponderada máxima |
|---:|---:|---:|
| 3 | 100,00% | 100,00% |
| 7 | 92,97% | 94,11% |
| 8 | 72,58% | 74,77% |
| 9 | 72,58% | 74,77% |
| 10 | 72,58% | 74,77% |
| 12 | 72,58% | 74,77% |

<div align="center"><small>Figura 4 — Taxas máximas de discordância decisória não ponderada e ponderada por precisão de quantização.</small></div>

![Figura 4 — DDR máxima por precisão de quantização.](assets/fig04_ddr.png)

Apesar da redução do erro absoluto médio, a discordância decisória máxima permaneceu em 72,58% nas configurações de 9, 10 e 12 bits.

A análise da estrutura da árvore identificou uma folha contendo 36.228 observações, correspondentes a aproximadamente 72,58% do conjunto de teste.

A previsão de referência associada a essa folha foi de aproximadamente 0,00100668, enquanto a configuração de 10 bits produziu uma previsão de aproximadamente 0,00097653.

Assim, para limiares situados no intervalo:

$$
[0.00097653,\ 0.00100668),
$$

as decisões correspondentes às observações dessa folha diferem entre a referência e o modelo quantizado.

A extensão desse intervalo é de aproximadamente:

$$
3.015\times10^{-5}.
$$

Embora a perturbação seja pequena, sua ocorrência em uma previsão compartilhada por milhares de observações produz uma elevada concentração de discordâncias.

<div align="center"><small>Figura 5 — Contribuição de uma única folha da árvore para a DDR no intervalo de limiar indicado. Não representa a curva empírica completa de DDR.</small></div>

![Figura 5 — Contribuição de uma folha para a DDR.](assets/fig05_leaf.png)

Esse comportamento é consistente com a relação matemática entre MAE e discordância integrada apresentada na Seção 4.3.

### 6.3. Execução homomórfica com TFHE

As configurações de 9 e 10 bits foram avaliadas mediante execução homomórfica real sobre cinco observações.

**Tabela 3 — Execução homomórfica do modelo de crédito imobiliário.**

| Bits | Compilação (s) | Execução total (s) | MAE frente à referência | MAE frente ao quantizado |
|---:|---:|---:|---:|---:|
| 9 | 3,32 | 13,82 | 0,000631 | 0 |
| 10 | 2,33 | 16,56 | 0,000078 | 0 |

Para as observações avaliadas, as previsões obtidas por simulação e execução homomórfica coincidiram com as previsões quantizadas em texto claro.

Portanto, as divergências em relação ao modelo original já estavam presentes na adaptação numérica.

Entre as configurações de 9 e 10 bits, o tempo total da chamada de inferência aumentou aproximadamente 19,8%, enquanto o tamanho reportado das chaves de bootstrapping passou de aproximadamente 1,00 GB para 1,90 GB.

Esses resultados ilustram um possível compromisso entre fidelidade numérica e custo computacional, sem estabelecer uma relação geral de desempenho entre configurações de quantização.

### 6.4. Comparação exploratória entre TFHE e CKKS

A Tabela 4 apresenta os resultados da execução pareada sobre uma observação financeira brasileira de 2024.

**Tabela 4 — Inferência homomórfica da função financeira brasileira.**

| Estágio | TFHE / Concrete ML | CKKS / CKKSML |
|---|---:|---:|
| Referência | 1,035966521 | 1,035966521 |
| Adaptado em claro | 1,402741732 | 1,035966521 |
| Simulação | 1,402741732 | 1,035966521 |
| FHE decriptado | 1,402741732 | 1,035961615 |
| Erro absoluto de adaptação | 0,366775211 | 0 |
| Erro absoluto de simulação | 0 | 0 |
| Erro absoluto de execução | 0 | 0,000004905 |
| Erro absoluto total | 0,366775211 | 0,000004905 |

<div align="center"><small>Figura 6 — Erro absoluto total em uma única observação cifrada da CVM, em escala logarítmica. Não é benchmark entre os esquemas.</small></div>

![Figura 6 — Erro absoluto total na observação brasileira cifrada.](assets/fig06_cvm_error.png)

No ambiente Concrete ML, o desvio em relação à referência foi introduzido antes da execução homomórfica. A simulação e a avaliação criptográfica preservaram o resultado do modelo adaptado na precisão reportada.

No ambiente CKKSML, a adaptação e a simulação preservaram a referência na precisão apresentada, enquanto a execução homomórfica introduziu um desvio residual de aproximadamente $4,905\times10^{-6}$.

O resultado reforça a necessidade de separar a correção da avaliação criptográfica da fidelidade em relação à função original.

Uma execução homomórfica pode preservar integralmente a função adaptada sem preservar a referência em ponto flutuante. Reciprocamente, uma implementação aproximada pode introduzir erros durante a avaliação criptográfica e, ainda assim, apresentar elevada fidelidade em relação à referência.

### 6.5. Desempenho computacional da comparação brasileira

**Tabela 5 — Tempos observados na execução pareada.**

| Métrica | TFHE / Concrete ML | CKKS / CKKSML |
|---|---:|---:|
| Compilação | 1,003 s | 5,665 s |
| Execução total | 0,035 s | 0,056 s |

O ambiente CKKSML também reportou os seguintes tempos internos:

| Operação | Tempo |
|---|---:|
| Cifragem | 0,0098 s |
| Avaliação homomórfica | 0,0273 s |
| Decifragem | 0,0174 s |

Os tempos de execução foram obtidos por meio das interfaces de alto nível das bibliotecas.

Embora Concrete ML tenha apresentado menores tempos na configuração observada, as fronteiras de medição, a ausência de repetições e a ausência de equivalência demonstrada entre as configurações criptográficas impedem interpretar esses valores como um benchmark conclusivo entre TFHE e CKKS.

## 7. Discussão

### 7.1. Fidelidade criptográfica e fidelidade funcional

Os dois estudos apresentam um comportamento complementar.

No Estudo A, a execução homomórfica preservou as previsões quantizadas para as observações avaliadas, mas a adaptação numérica alterou previsões e decisões em relação ao modelo original.

No Estudo B, a implementação TFHE apresentou novamente um desvio associado à adaptação, enquanto a implementação CKKS apresentou um erro residual durante a execução homomórfica.

Esses resultados reforçam a necessidade de distinguir dois conceitos:

- Fidelidade criptográfica: correspondência entre a execução homomórfica e a função efetivamente representada pelo circuito.
- Fidelidade funcional: correspondência entre a saída homomórfica e a função originalmente utilizada como referência.

Uma avaliação que considere apenas a primeira dimensão pode deixar de identificar diferenças introduzidas durante a preparação do modelo.

### 7.2. Implicações para decisões financeiras

Os resultados do Estudo A demonstram que a preservação das métricas discriminatórias não assegura a preservação das decisões para todos os limiares.

A concentração das previsões em folhas de uma árvore permite que pequenas perturbações afetem simultaneamente um grande número de observações.

No Estudo B, considerando exclusivamente uma regra ilustrativa com limiar igual a zero, os resultados de referência, TFHE e CKKS permaneceram na mesma região decisória.

Essa observação não constitui uma validação financeira do limiar nem uma estimativa da estabilidade em uma população. Entretanto, ilustra que a magnitude do erro numérico, isoladamente, não determina a ocorrência de uma alteração decisória.

Uma avaliação orientada à aplicação deve considerar a distribuição das previsões, a proximidade dos limiares e a concentração das observações em regiões potencialmente afetadas.

### 7.3. Compromissos entre precisão e eficiência

A escolha dos parâmetros utilizados na inferência homomórfica envolve compromissos entre representação numérica, complexidade dos circuitos e custo computacional.

No modelo de crédito imobiliário, o aumento da precisão de quantização reduziu o erro numérico, mas também esteve associado ao aumento do tamanho reportado das chaves e do tempo de execução nas configurações avaliadas.

Na comparação brasileira, as implementações apresentaram diferentes magnitudes de erro e tempos computacionais.

Essas observações motivam a investigação de critérios de configuração que não considerem exclusivamente a minimização do erro médio, mas também a estabilidade das decisões e as restrições computacionais da aplicação.

A determinação de configurações ótimas permanece como trabalho futuro.

## 8. Limitações e ameaças à validade

A avaliação apresenta limitações relacionadas à validade financeira, experimental e computacional.

Quanto à validade financeira, o conjunto Freddie Mac representa empréstimos historicamente originados. Dessa forma, os resultados não permitem estabelecer efeitos causais sobre novas concessões nem validar políticas reais de aprovação.

O saldo principal original utilizado na DDR ponderada não corresponde necessariamente à exposição no momento da inadimplência ou à perda financeira realizada.

No estudo brasileiro, a função financeira implementada possui uma equivalência contábil ainda não validada para a variável de passivo exigível. Os resultados devem, portanto, ser interpretados como avaliação de fidelidade computacional de uma função afim, e não como validação do modelo original de Zmijewski.

Quanto à validade experimental, o Estudo A considera uma única árvore de decisão, e as execuções homomórficas reais foram realizadas sobre subconjuntos reduzidos.

O Estudo B considera uma única observação cifrada, sem repetições, intervalos de confiança ou avaliação de variabilidade. Não é possível generalizar as magnitudes de erro observadas para outras populações, modelos ou configurações.

A origem específica do erro de adaptação observado no Concrete ML não foi isolada. A análise dos efeitos individuais da quantização das entradas, dos coeficientes e das saídas permanece pendente.

Quanto à validade computacional, as configurações TFHE e CKKS não tiveram sua equivalência de segurança demonstrada. Os tempos reportados também não isolam sistematicamente os custos de geração de chaves e demais operações internas.

Por fim, a utilização de demonstrações financeiras públicas permite realizar experimentos reproduzíveis sem expor informações privadas, mas não constitui uma avaliação de segurança operacional de um sistema financeiro implantado.

## 9. Conclusão

Este trabalho examinou a relação entre adaptações numéricas, fidelidade das previsões e estabilidade de decisões financeiras na inferência homomórfica.

A análise experimental de uma árvore de decisão aplicada a empréstimos imobiliários demonstrou que configurações de quantização capazes de preservar a ordenação das previsões e as métricas discriminatórias podem apresentar discordâncias decisórias expressivas em intervalos específicos de limiares.

A formulação matemática apresentada permitiu relacionar o erro absoluto médio à discordância integrada, esclarecendo por que a redução da magnitude das perturbações não implica necessariamente a redução da discordância máxima.

A avaliação complementar sobre demonstrações financeiras brasileiras demonstrou a viabilidade técnica da execução pareada de uma função financeira afim utilizando implementações baseadas em TFHE e CKKS. A decomposição dos resultados permitiu distinguir os desvios introduzidos pela adaptação numérica daqueles associados à avaliação criptográfica.

Em aplicações financeiras de criptografia homomórfica, correção criptográfica e desempenho computacional não bastam. Também importa preservar as propriedades funcionais do modelo e das decisões produzidas a partir de suas saídas.

Os próximos passos são ampliar a comparação entre TFHE e CKKS para outras arquiteturas de aprendizado de máquina, validar as equivalências contábeis dos indicadores financeiros brasileiros e investigar seleção de precisão orientada à estabilidade decisória.

## Referências

ALTMAN, E. I. Financial Ratios, Discriminant Analysis and the Prediction of Corporate Bankruptcy. *The Journal of Finance*, v. 23, n. 4, p. 589–609, 1968. DOI: 10.1111/j.1540-6261.1968.tb00843.x.

BEAVER, W. H. Financial Ratios as Predictors of Failure. *Journal of Accounting Research*, v. 4, p. 71–111, 1966. DOI: 10.2307/2490171.

CHEON, J. H.; KIM, A.; KIM, M.; SONG, Y. Homomorphic Encryption for Arithmetic of Approximate Numbers. *Advances in Cryptology — ASIACRYPT 2017*, p. 409–437, 2017. DOI: 10.1007/978-3-319-70694-8_15.

CHILLOTTI, I.; GAMA, N.; GEORGIEVA, M.; IZABACHÈNE, M. TFHE: Fast Fully Homomorphic Encryption over the Torus. *Journal of Cryptology*, v. 33, p. 34–91, 2020. DOI: 10.1007/s00145-019-09319-x.

COMISSÃO DE VALORES MOBILIÁRIOS. Demonstrações Financeiras Padronizadas de Companhias Abertas. Disponível em: https://dados.cvm.gov.br/dataset/cia_aberta-doc-dfp.

FREDDIE MAC. Single-Family Loan-Level Dataset. Disponível em: https://www.freddiemac.com/research/datasets/sf-loanlevel-dataset.

FRERY, J. et al. Privacy-Preserving Tree-Based Inference with TFHE. 2023. arXiv:2303.01254. Disponível em: https://arxiv.org/abs/2303.01254.

GENTRY, C. Fully Homomorphic Encryption Using Ideal Lattices. *Proceedings of the 41st Annual ACM Symposium on Theory of Computing*, p. 169–178, 2009. DOI: 10.1145/1536414.1536440.

YILMAZ, et al. Homomorphic Encryption in Finance: Training and Inference on Encrypted Data with Concrete ML. 2026. DOI: 10.35414/akufemubid.1686923.

ZMIJEWSKI, M. E. Methodological Issues Related to the Estimation of Financial Distress Prediction Models. *Journal of Accounting Research*, v. 22, p. 59–82, 1984. DOI: 10.2307/2490859.
