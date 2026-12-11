# BR04-C — qualidade dos dados inventariados

Fonte: `inventory.json` do Run ID `run-20261211T195610950394Z-b77c11447572446c9dbe5dfb794cf559`. As unidades abaixo são linhas de CSV ou membros, salvo indicação expressa. O ano do arquivo não equivale necessariamente ao exercício contábil da linha.

## Cobertura e composição

- DFP: 17,114,666 linhas em 313 membros; anos de arquivo 2010–2026; períodos observados 2010-12-31 a 2026-06-30.
- ITR: 51,004,899 linhas em 295 membros; anos de arquivo 2011–2026; períodos observados 2011-03-31 a 2026-09-30.
- Resumo completo por ano, família e tipo: [CSV](resumo-ano-documento.csv). BPA 66 membros; BPP 66; DRE 66; DFC 132; DMPL 66. DFC reúne modalidades MD/MI; há membros consolidados e individuais.
- Empresas distintas **por ano**: `NOT_VERIFIED`. O artefato persiste a quantidade distinta em cada membro, sem os conjuntos de identificadores para fazer a união entre membros. A coluna `company_count_lower_bound` do CSV é apenas o maior valor de um membro em cada grupo, não uma contagem anual. Linhas contábeis também não são observações empresa-ano.

## Identificadores, tipos e parsing

- `CD_CVM`: 0 valores ausentes e 0 inválidos registrados nos membros; `CNPJ_CIA`: 0 ausentes e 0 inválidos. As contagens seguem os validadores do inventário e não demonstram unicidade ou reconciliação cadastral.
- Tipos inferidos, semânticos e efetivos por campo: [CSV](tipos-campos.csv). `CD_CVM`, `CNPJ_CIA`, `CD_CONTA` e `DS_CONTA` são lidos como texto; `CD_CONTA` pode ter inferência numérica/mista sem coerção na leitura efetiva.
- Parsing: 608 membros `completed`; 0 falhas e 0 issues registradas; arquivo `inventory_issues.csv` contém apenas cabeçalho. `conversion_failures` está vazio nos perfis. Isso descreve a execução registrada, não uma validação semântica exaustiva.
- Vazios: 2 membros, ambos DFC MD de DFP 2026: dfp_cia_aberta_DFC_MD_con_2026.csv, dfp_cia_aberta_DFC_MD_ind_2026.csv. Neles `rows=0` e `companies=0` são zeros observados. `missing`, `invalid`, `not_applicable` e falha de parsing são estados distintos; não se deve substituir um pelo outro. `statement_type` ausente em arquivo índice é não aplicável, não DFC ausente. Outros campos sem coluna podem ter tipo `missing`; isso não significa zero.
- Proveniência por membro: `source_archive`, `zip_member`, `family`, `file_year`, `statement_type`, `scope`, SHA-256 do ZIP e `path` composto; o manifesto liga hashes dos insumos e saídas ao Run ID. O cadastro é entrada com hash, porém não há perfil cadastral na saída nova.

![Cobertura histórica](figures/cobertura-historica.png)

![Composição documental](figures/composicao-documental.png)
