# BR04-B/C — inventário estrutural CVM

Esta unidade usa o executor experimental compartilhado e somente membros locais
declarados na configuração. Não baixa dados, não calcula indicadores e não
substitui os inventários históricos.

Resultados privados ficam em `results/runs/<Run ID>/`. As configurações são
[`cvm_inventory_br04b.yaml`](../../configs/experiments/cvm_inventory_br04b.yaml)
e [`cvm_inventory_br04c.yaml`](../../configs/experiments/cvm_inventory_br04c.yaml).
BR04-C foi concluído no Run ID
`run-20261211T195610950394Z-b77c11447572446c9dbe5dfb794cf559`;
o [relatório final](../../docs/br04c/relatorio-final.md) registra a verificação de
hashes, 33 ZIPs, 608 membros CSV e 68.119.565 linhas. A execução não produziu
uma população empresa-ano vinculada nem liberou BR05.

O script [`analyze_br04c.py`](analyze_br04c.py) produz tabelas e figuras
agregadas a partir do run concluído, sem reler membros dos ZIPs nem executar o
inventário novamente. A [síntese científica](../../artigo/sintese-dados-cvm-br04c.md)
descreve os limites de interpretação.
