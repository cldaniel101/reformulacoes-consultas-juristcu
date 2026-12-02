# Resultados experimentais

Ainda **não há resultados experimentais**.

O [manifesto de elegibilidade da etapa curta](../docs/pareamento-g2-g3-elegibilidade-experimental.csv)
registra 50 necessidades elegíveis, 46 pares oficiais elegíveis para a
avaliação cruzada e 37 pares no subconjunto concordante. Essas contagens são de
preparação metodológica, não resultados de recuperação. O manifesto final das
quatro formulações permanece pendente das variantes coloquiais e com ruído
ortográfico.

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
se a execução usa qrels oficiais próprios (descritiva), G3 fixos (principal)
ou G2/G3 fixos (sensibilidade). Salvar o ID da referência, o manifesto de
variantes, os subconjuntos elegíveis, a matriz cruzada 2 × 2, os contrastes e a
interação, Judged@10, Overlap@10 e comprimento dos rankings. Não misturar
agregados ou amostras; rotular separadamente mudanças de limiar e avaliação
condensada aos julgados. Ver [protocolo v0.4](../docs/protocolo-experimental.md).

Preferir tabelas pequenas auditáveis no Git; armazenar resultados volumosos,
embeddings e índices em `results/runs/`, que é ignorada pelo Git.

Não apresentar médias, comparações ou gráficos de desempenho sem registrar a execução correspondente. Diferenciar medições reais de exemplos ilustrativos.
