# Artigo e evidência científica

O [manuscrito em Markdown](artigo.md) é o texto científico atual. O [handover experimental](handover-cientifico-2026-12-11.md) reúne tabelas completas, definições de métricas, Run IDs, configurações, figuras e limitações. A [síntese do inventário BR04-C](sintese-dados-cvm-br04c.md) documenta a caracterização estrutural dos dados CVM.

## Figuras

As [Figuras 7 e 8](assets/) são agregados reais produzidos por [`experiments/plot_closure_figures.py`](../experiments/plot_closure_figures.py) a partir de runs identificados no handover. As Figuras 1–6 também estão preservadas em `assets/` e são citadas no manuscrito; não foi localizado nesta auditoria um script que reproduza seus arquivos finais pelo nome, portanto não são apresentadas como figuras reproduzidas pela campanha de fechamento. O inventário BR04-C possui [figuras próprias](../docs/br04c/figures/) geradas por [`analyze_br04c.py`](../experiments/05_cvm_data_inventory/analyze_br04c.py).

## Protocolo, bibliografia e LaTeX

O [adendo metodológico](../docs/adendo-protocolo-2026-12-11.md) documenta as definições experimentais vigentes. O [protocolo anterior](protocolo-experimental.md), a [revisão anterior](trabalhos-relacionados.md) e a [matriz bibliográfica](matriz-bibliografica.csv) foram preservados no Git para auditoria; podem aparecer como excluídos em uma árvore de trabalho local que já continha essas exclusões. Seus conteúdos precisam de conciliação editorial com o adendo. A [estrutura LaTeX](latex/README.md) prepara a migração para Overleaf e aguarda a fundamentação LIT01–LIT09/SYN01.
