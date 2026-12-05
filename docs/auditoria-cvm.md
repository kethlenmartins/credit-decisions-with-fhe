# BR04 — Auditoria de qualidade e disponibilidade contábil da CVM

## Escopo

`src.fhe_credit.cvm_audit` lê os membros dos ZIPs diretamente, linha a linha, e
nunca modifica os dados brutos. Não calcula indicadores, scores, imputações,
amostras analíticas ou exclusões. As saídas agregadas locais ficam em
`results/cvm_audit/`, fora do Git.

```bash
source .venv-fhe/bin/activate
PYTHONPATH=. python -m src.fhe_credit.cvm_data inventory
PYTHONPATH=. python -m src.fhe_credit.cvm_audit
```

## Correções no inventário

O delimitador é agora determinado prioritariamente pelo cabeçalho. Isso corrige
`dfp_cia_aberta_parecer_2026.csv`: o cabeçalho usa `;`, enquanto vírgulas no
texto livre do parecer induziam o detector genérico ao resultado incorreto.

`companies` agora é `null` quando não há identificador empresarial; usa
`CD_CVM` quando disponível e `CNPJ_CIA` como identificador alternativo. Logo,
zero anterior não era evidência de zero empresas em CSVs de parecer ou
composição de capital. `CD_CONTA` e `CNPJ_CIA` são classificados como texto,
inclusive quando seus valores aparentam ser numéricos.

## Saídas e interpretação

- `source_quality.csv`: faltantes por campo, versões, moedas, escalas, períodos,
  intervalo de recebimento e chaves contábeis repetidas por fonte.
- `account_availability.csv`: presença anual de códigos candidatos e descrições
  **observadas**, por demonstração e escopo.
- `coverage_by_company_sector.csv`: empresas distintas por variável candidata e
  setor do cadastro vigente; `SEM_VINCULO_CADASTRO` não é exclusão.
- `inconsistencies.csv`: sinais para revisão, não regras automáticas de remoção.

Os códigos candidatos são mapeamentos a validar com a descrição observada e os
metadados oficiais. Em particular, “passivo exigível” e “resultado operacional”
têm mais de um candidato e não foram harmonizados. A matriz não autoriza somar,
substituir ou tratar contas como equivalentes.

## Limitações e aprovações necessárias

A auditoria descreve versões/reapresentações, moeda, escala, escopo, período,
cadastro e cobertura; a seleção de uma versão, definição de exercício anual,
tratamento de períodos diferentes de 12 meses e regra para setores/cancelamentos
dependem de aprovação metodológica. Datas de recebimento ausentes também são
relatadas, sem inferência de tempestividade.
