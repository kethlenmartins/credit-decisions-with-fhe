# Estrutura LaTeX para importação no Overleaf

`main.tex` é o ponto de entrada. `sections/` contém apenas a estrutura e as referências de origem; o conteúdo do [manuscrito em Markdown](../artigo.md) **não foi migrado nem substituído**. `figures/` contém cópias das duas figuras agregadas da campanha de fechamento; `tables/` indica a origem das tabelas. `referencias.bib` aguarda a fundamentação LIT01–LIT09 e SYN01. A versão LaTeX atual é um **modelo de migração**, não o artigo científico concluído.

| Seção LaTeX | Conteúdo existente a revisar e reutilizar |
|---|---|
| Resumo e introdução | [Manuscrito](../artigo.md), resumo e seção 1 |
| Fundamentação | [Manuscrito](../artigo.md), seções 2–3; referências pendentes de verificação |
| Metodologia | [Manuscrito](../artigo.md), seção 4; [adendo](../../docs/adendo-protocolo-2026-12-11.md); [handover](../handover-cientifico-2026-12-11.md) |
| Resultados e discussão | [Manuscrito](../artigo.md), seções 5–8; [handover](../handover-cientifico-2026-12-11.md) |
| Conclusão | [Manuscrito](../artigo.md), seção 9 |

As duas figuras foram produzidas por [`experiments/plot_closure_figures.py`](../../experiments/plot_closure_figures.py) a partir dos artefatos descritos no handover. São cópias para facilitar a importação como uma única pasta; se forem regeneradas, atualizar as cópias e conferir os hashes. As Figuras 1–6 do manuscrito histórico não foram copiadas porque seu gerador final não foi identificado nesta auditoria.

Para importar, carregue a pasta `latex/` no Overleaf mantendo sua estrutura e selecione `main.tex` como arquivo principal. A compilação local, quando houver TeX instalado, pode ser testada com `pdflatex -halt-on-error main.tex` dentro de `artigo/latex/`. Não há URL do Overleaf, DOI, licença ou bibliografia BibTeX declarados.
