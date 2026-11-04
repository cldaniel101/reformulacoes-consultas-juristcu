# Resultados experimentais

Ainda **não há resultados experimentais**.

## Tarefa vinculada ao piloto BM25

Ao implementar o BM25, também vou implementar o registrador automático de
execuções. Cada teste deverá criar uma pasta identificada em `results/runs/` e
salvar configurações, proveniência, rankings, métricas e logs sem exigir que eu
copie ou anote resultados manualmente. Dense e Hybrid deverão reutilizar a
mesma infraestrutura.

Quando houver execuções, registrar: data, commit Git, revisão/checksum do
JurisTCU, método/modelo, parâmetros, sementes, versões, revisão do modelo,
definições de métricas, referência de qrels e arquivos de saída. Salvar rankings
top-100 por consulta, método e variante, métricas individuais e agregadas,
`Judged@10`, exclusões, truncamentos e configuração do bootstrap. Identificar
se a execução usa qrels G3 (principal) ou G2 (sensibilidade), sem misturar os
agregados, e rotular separadamente mudanças de limiar ou avaliação restrita aos
documentos julgados.

Preferir tabelas pequenas auditáveis no Git; armazenar resultados volumosos,
embeddings e índices em `results/runs/`, que é ignorada pelo Git.

Não apresentar médias, comparações ou gráficos de desempenho sem registrar a execução correspondente. Diferenciar medições reais de exemplos ilustrativos.
