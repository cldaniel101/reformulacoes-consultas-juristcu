# Resultados experimentais

Existem até o momento as **avaliações descritivas de BM25, Dense e Hybrid nas
150 consultas originais oficiais** (`G1`, `G2` e `G3` separadamente, Braço A),
a **validação técnica independente** de Dense e Hybrid e a **avaliação
comparativa preliminar (Caminho B — TCC I)** sobre as 200 formulações do
snapshot `juristcu-reformulacoes-v2` (Braço B sob qrels G3 fixos, sem
bootstrap). Bootstrap pareado, avaliação cruzada G2/G3 e análise condensada
ficam para o TCC II.

## Tabelas-resumo versionadas — BM25 nas consultas originais

Geradas automaticamente por `python scripts/run_bm25_originals.py` na execução
`20261202T014811Z_bm25_originais_ecac93` (UTC; 01/12/2026 no horário local):

- [`bm25_consultas_originais_agregado.csv`](bm25_consultas_originais_agregado.csv)
  — `nDCG@10`, `Recall@10`, `MRR@10`, `Judged@10` e métricas secundárias
  (`SCORE >= 2`) por grupo oficial (`G1`, `G2`, `G3`, `N = 50` cada, `0`
  exclusões), com média, desvio-padrão, mediana, mínimo e máximo.
- [`bm25_consultas_originais_por_consulta.csv`](bm25_consultas_originais_por_consulta.csv)
  — métricas individuais e contagens das 150 consultas oficiais (sem textos do
  corpus).
- [`bm25_consultas_originais_resumo.json`](bm25_consultas_originais_resumo.json)
  — metadados, hashes SHA-256 dos dados, do manifesto experimental congelado,
  dos fontes Python e dos artefatos completos (`ranking.csv` top-100 e
  `ranking_top10.csv` top-10 em `results/runs/`, fora do Git), além do resumo de
  empates e duplicatas.

**Limites de leitura:** nenhuma média mistura `G1`, `G2` e `G3`; a diferença
entre `G2` (qrels G2) e `G3` (qrels G3) pertence ao **Braço A descritivo** e não
mede efeito causal isolado de reformulação; nenhuma das 100 variantes
coloquiais/ruído foi executada. A primeira tabela formatada, o parágrafo único
de interpretação para o TCC I e a análise completa estão em
[`docs/experimentos/baseline-bm25-e-avaliacao.md`](../docs/experimentos/baseline-bm25-e-avaliacao.md).

## Tabelas-resumo versionadas — Dense nas consultas originais

Geradas automaticamente por `python scripts/run_dense_originals.py --local-files-only`
na execução `20261202T121252Z_dense_originais_832145` (UTC; 02/12/2026 no horário
local), sobre a mesma unidade de indexação (`clean_corpus_sha256 = e8a3b917…e977f9`)
e o mesmo conjunto experimental do BM25:

- [`dense_consultas_originais_agregado.csv`](dense_consultas_originais_agregado.csv)
  — `nDCG@10`, `Recall@10`, `MRR@10`, `Judged@10` e métricas secundárias
  (`SCORE >= 2`) por grupo oficial (`G1`, `G2`, `G3`, `N = 50` cada, `0`
  exclusões), com média, desvio-padrão, mediana, mínimo e máximo.
- [`dense_consultas_originais_por_consulta.csv`](dense_consultas_originais_por_consulta.csv)
  — métricas individuais e contagens das 150 consultas oficiais (sem textos do
  corpus).
- [`dense_consultas_originais_resumo.json`](dense_consultas_originais_resumo.json)
  — metadados, revisão e SHA-256 dos pesos do `intfloat/multilingual-e5-base`,
  hashes dos dados, do manifesto, dos fontes Python, dos embeddings e dos
  artefatos completos em `results/runs/` (fora do Git), além dos diagnósticos de
  truncamento e empates.
- [`dense_documentos_truncados.csv`](dense_documentos_truncados.csv) — os 4
  `KEY`s do corpus acima de 512 tokens com o total de tokens antes do
  truncamento e a quantidade descartada (nenhum presente nos qrels nem no
  top-10).

A documentação completa e a leitura lado a lado com o BM25 estão em
[`docs/experimentos/dense-e5-e-avaliacao.md`](../docs/experimentos/dense-e5-e-avaliacao.md).

## Tabelas-resumo versionadas — Hybrid (RRF) nas consultas originais

Geradas automaticamente por `python scripts/run_hybrid_originals.py --local-files-only`
na execução `20261202T123115Z_hybrid_originais_2f4783` (UTC; 02/12/2026 no horário
local), combinando por RRF (`k = 60`, pesos iguais, entradas top-100) exatamente
as mesmas entradas de BM25 e Dense (conferidas 150/150 contra as execuções salvas):

- [`hybrid_consultas_originais_agregado.csv`](hybrid_consultas_originais_agregado.csv)
  — `nDCG@10`, `Recall@10`, `MRR@10`, `Judged@10` e métricas secundárias
  (`SCORE >= 2`) por grupo oficial (`G1`, `G2`, `G3`, `N = 50` cada, `0`
  exclusões), com média, desvio-padrão, mediana, mínimo e máximo.
- [`hybrid_consultas_originais_por_consulta.csv`](hybrid_consultas_originais_por_consulta.csv)
  — métricas individuais e contagens das 150 consultas oficiais (sem textos do
  corpus).
- [`hybrid_consultas_originais_resumo.json`](hybrid_consultas_originais_resumo.json)
  — metadados, parâmetros RRF, conferência exata contra as runs de BM25 e Dense,
  hashes dos dados, do manifesto, dos fontes Python, dos embeddings e dos
  artefatos completos em `results/runs/` (fora do Git), além dos diagnósticos de
  composição da fusão, truncamentos e empates.

A estratégia de combinação, decisões de implementação e leitura comparativa
descritiva dos três métodos estão em
[`docs/experimentos/hybrid-rrf-e-avaliacao.md`](../docs/experimentos/hybrid-rrf-e-avaliacao.md).

## Relatório versionado de validação técnica — Dense e Hybrid

- [`validacao_dense_hybrid_resumo.json`](validacao_dense_hybrid_resumo.json) —
  gerado por `python scripts/validate_dense_hybrid.py`; registra a conferência
  independente de integridade SHA-256 dos artefatos de BM25/Dense/Hybrid,
  invariantes dos rankings top-100/top-10, recálculo independente de Dense e
  Hybrid RRF (150/150 exatas) e compatibilidade com o pipeline de avaliação
  (`max_abs_diff = 0,0` em 1.800 valores `@10`). Ver
  [`docs/experimentos/validacao-dense-e-hybrid.md`](../docs/experimentos/validacao-dense-e-hybrid.md).

## Tabelas-resumo preliminares — Variantes `juristcu-reformulacoes-v2` (Caminho B — TCC I)

Geradas por `python scripts/run_v2_variants_preliminary.py --local-files-only`
sobre as 200 formulações (50 necessidades × 4 variantes: `ORIGINAL_G3`,
`CURTA`, `COLOQUIAL`, `RUIDO_ORTOGRAFICO`) sob qrels G3 fixos, para BM25,
Dense e Hybrid:

- [`variantes_v2_preliminar_agregado.csv`](variantes_v2_preliminar_agregado.csv)
  — médias, desvios-padrão, diferenças absolutas pareadas contra `ORIGINAL_G3`,
  variações relativas complementares, `Judged@10`, `Overlap@10` e contagens de
  necessidades melhoradas/pioradas/empatadas por método e variante.
- [`variantes_v2_preliminar_deltas_por_necessidade.csv`](variantes_v2_preliminar_deltas_por_necessidade.csv)
  — métricas individuais, deltas pareados e `Overlap@10` das 600 combinações
  `(método, necessidade, variante)` (sem textos do corpus).
- [`variantes_v2_preliminar_resumo.json`](variantes_v2_preliminar_resumo.json)
  — metadados, `run_id`s em `results/runs/`, verificação 50/50 das âncoras
  `ORIGINAL_G3`, hashes e lista explícita das etapas reservadas ao TCC II.

Tabela formatada e parágrafo de interpretação preliminar em
[`docs/experimentos/variantes-v2-preliminar.md`](../docs/experimentos/variantes-v2-preliminar.md).

O [manifesto de elegibilidade da etapa curta](../data/manifests/pareamento-g2-g3-elegibilidade-experimental.csv)
registra 50 necessidades elegíveis, 46 pares oficiais elegíveis para a
avaliação cruzada e 37 pares no subconjunto concordante. O snapshot
`juristcu-reformulacoes-v2` foi liberado e executado de forma preliminar no
Braço B em 02/12/2026; a avaliação cruzada G2/G3 (46/37 pares), o bootstrap e a
análise condensada ficam para o TCC II.

## Registrador automático de execuções (implementado em 01/12/2026)

O registrador (`src/robustez_recuperacao/run_registry.py`) cria uma pasta
identificada `results/runs/<UTC>_<método>_<rótulo>_<6 hex>/` por execução, sem
exigir anotação manual. Cada pasta contém `config.json`, `provenance.json`,
`run_manifest.json` (estado, horários e SHA-256 dos artefatos) e os artefatos do
método: `ranking.csv`, `queries.csv`, `metrics_per_query.csv`,
`metrics_aggregate.csv`, `alignment_report.json`, `duplicate_text_groups.csv`,
`content_ties_in_rankings.csv`, `score_ties.csv`, `diagnostics_summary.json` e
`ranking_top10.csv` (top-10 explícito por consulta), além de artefatos específicos
do método quando aplicável (no Dense: `dense_truncated_documents.csv` e
`dense_document_token_lengths.csv`; no Hybrid: também
`hybrid_fusion_diagnostics.csv`). BM25, Dense e Hybrid compartilham exatamente a
mesma infraestrutura (`src/robustez_recuperacao/retrieval_run.py`). A pasta
`results/runs/` é ignorada pelo Git.

A execução `20261202T012434Z_bm25_piloto_22abf4` (UTC) é um **piloto técnico** de
15 consultas oficiais para verificar a infraestrutura; não é resultado
científico e suas métricas não devem ser citadas como tal. Ver
[`docs/experimentos/baseline-bm25-e-avaliacao.md`](../docs/experimentos/baseline-bm25-e-avaliacao.md).

## Tarefa vinculada ao piloto BM25 (concluída em 01/12/2026)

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
condensada aos julgados. Ver [protocolo v0.5](../docs/metodologia/protocolo-experimental.md).

Preferir tabelas pequenas auditáveis no Git; armazenar resultados volumosos,
embeddings e índices em `results/runs/`, que é ignorada pelo Git.

Não apresentar médias, comparações ou gráficos de desempenho sem registrar a execução correspondente. Diferenciar medições reais de exemplos ilustrativos.
