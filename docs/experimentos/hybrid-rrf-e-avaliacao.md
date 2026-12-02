# Retriever Hybrid (RRF) e avaliação nas consultas originais

**Data:** 02/12/2026 (horário local).

**Status:** implementação, verificação técnica e **avaliação descritiva do
Hybrid (RRF) nas 150 consultas originais oficiais** concluídas, sobre exatamente
a mesma unidade de indexação e o mesmo conjunto experimental de BM25 e Dense.
Ainda **não** há resultados comparativos sobre o impacto das reformulações
(Braços B e C).

Este documento separa **estratégia metodológica de combinação** (já fixada no
[protocolo](../metodologia/protocolo-experimental.md)), **implementação**
(código e testes), **execução experimental descritiva** (150 consultas oficiais
de `query.csv`) e **resultado**. As decisões de engenharia que tomei por não
estarem especificadas no protocolo estão em
[Decisões de implementação](#decisões-de-implementação) e resumidas em
[`../metodologia/decisoes.md`](../metodologia/decisoes.md), sem necessidade de
consultar Loula por não alterarem o protocolo.

## Estratégia de combinação entre BM25 e Dense

A combinação entre o retriever lexical (**BM25**) e o retriever semântico
(**Dense**) utiliza **Reciprocal Rank Fusion (RRF)**:

$$\text{RRF}(d) = \sum_{m \in \{\text{BM25},\,\text{Dense}\}} \frac{w_m}{k + \text{rank}_m(d)}$$

| Parâmetro da estratégia | Decisão adotada |
| --- | --- |
| Método de fusão | Reciprocal Rank Fusion (RRF), sem reranker e sem filtros adicionais |
| Constante de amortecimento (`k`) | `60` (valor clássico de Cormack, Clarke e Buettcher, 2009) |
| Pesos (`w_BM25`, `w_Dense`) | Iguais (`1`, `1`), sem ajuste ou calibração no conjunto de avaliação |
| Profundidade das listas de entrada | Top-100 do BM25 e Top-100 do Dense (`input_depth = 100`) |
| Documento ausente em uma lista | Contribuição `0` nessa lista |
| Posições (`rank_m`) | Inteiras, contíguas, iniciadas em `1` |
| Profundidade de retorno | Até `100` documentos fundidos (avaliados no corte `@10`) |
| Critério de desempate | `KEY` em ordem lexicográfica crescente (`"10" < "9"`) |

### Por que RRF e não interpolação linear de *scores*

1. **Escalas incompatíveis:** o BM25 produz *scores* não limitados e dependentes
   do comprimento e do IDF da consulta, enquanto o Dense produz similaridades de
   cosseno em `[-1, 1]` concentradas em uma faixa estreita. Somar ou ponderar
   esses *scores* diretamente exigiria normalização (ex.: min-max ou z-score)
   sensível a *outliers* e à distribuição de cada consulta.
2. **Sem ajuste de hiperparâmetros sobre a avaliação:** a interpolação linear
   costuma depender de um peso `\alpha` calibrado por validação. Como meu
   protocolo proíbe ajustar parâmetros com base no conjunto de avaliação do
   JurisTCU, o RRF com `k = 60` e pesos iguais evita vazamento metodológico e
   mantém a comparação limpa entre as três famílias de recuperação.
3. **Promoção de consenso sem descartar recuperação unilateral:** um documento
   presente em ambas as listas recebe duas parcelas positivas; um documento
   recuperado com força por apenas um método continua elegível (contribuição
   zero na outra lista), preservando o comportamento de *fallback* quando o BM25
   retorna ranking curto ou vazio.

## Mesma unidade de indexação e mesmo conjunto experimental de BM25 e Dense

| Aspecto | BM25 | Dense | Hybrid (RRF) | Como foi garantido |
| --- | --- | --- | --- | --- |
| Unidade de recuperação | 1 registro de `doc.csv` (`KEY`) | idem | idem | mesmo `load_corpus` |
| Campo textual | `ENUNCIADO` limpo (`EXCERTO` excluído) | idem | idem | mesma lista de `Document` |
| *Chunking* | nenhum | nenhum | nenhum | sem IDs de trecho |
| Corpus limpo (`SHA-256`) | `e8a3b917…e977f9` | `e8a3b917…e977f9` | `e8a3b917…e977f9` | SHA-256 idêntico nas três execuções |
| Embeddings Dense | — | `147a9ec9…f5f550` | `147a9ec9…f5f550` | reutilizado do *cache* validado por SHA-256 |
| Consultas | 150 oficiais (`G1`, `G2`, `G3`) | idem | idem | mesmo manifesto congelado e mesma seleção |
| Qrels e avaliador | `qrel.csv`, `ir-measures` `@10` | idem | idem | mesmo `execute_retrieval_run` |
| Entradas da fusão | — | — | 150/150 idênticas às runs oficiais | verificado automaticamente contra `20261202T014811Z_bm25_originais_ecac93` e `20261202T121252Z_dense_originais_832145` |

## O que foi implementado

| Componente | Arquivo | Função |
| --- | --- | --- |
| Retriever Hybrid e fusão RRF | [`hybrid_retriever.py`](../../src/robustez_recuperacao/hybrid_retriever.py) | `fuse_rrf`, `fuse_rrf_with_stats` (aritmética racional exata, validação das listas de entrada) e `HybridRetriever` (conforme `RetrieverProtocol`, ganchos de diagnóstico para o orquestrador) |
| Script das consultas originais | [`run_hybrid_originals.py`](../../scripts/run_hybrid_originals.py) | Espelha `run_bm25_originals.py` e `run_dense_originals.py`, reutiliza o *cache* do Dense e confere as listas de entrada contra as execuções oficiais de BM25 e Dense |
| Testes automatizados | [`test_hybrid_retriever.py`](../../tests/test_hybrid_retriever.py) | 11 testes: fórmula RRF, ausência com ganho zero, empates simétricos e de 1 vs. 2 listas, empate racional sem deriva IEEE-754, desacoplamento `input_depth`/`depth`, listas vazias, entradas inválidas e integração com `execute_retrieval_run` |

Suíte completa do repositório: **128 testes passando**.

## Decisões de implementação

| # | Decisão | Justificativa |
| --- | --- | --- |
| H1 | **Implementação em composição viva (`HybridRetriever(bm25, dense)`) com função pura `fuse_rrf` desacoplada.** | `HybridRetriever` implementa `RetrieverProtocol` e opera sobre qualquer consulta (necessário para as reformulações dos Braços B e C), enquanto `fuse_rrf` permite fusão e testes determinísticos sem depender dos modelos. |
| H2 | **Aritmética racional exata (`fractions.Fraction`) na soma RRF e na ordenação**, com conversão para `float` apenas ao gravar `RankedDocument.score`. | No domínio `k = 60` e posições `1..100`, verifiquei que existem **11 somas racionalmente iguais** cujos valores em `float64` ingênuo diferem por 1 ULP — por exemplo, `1/(60+10) + 1/(60+66) = 1/45` (`0,02222222222222222`) vs. `1/(60+30) + 1/(60+30) = 1/45` (`0,022222222222222223`), o que quebraria o desempate por `KEY`. Todas as 5.078 frações distintas mapeiam para 5.078 *floats* distintos, preservando a ordem total. |
| H3 | **`input_depth = 100` desacoplado do `depth` de saída.** | Mesmo quando se solicita um corte menor (ex.: `depth = 10`), a fusão lê os top-100 de BM25 e Dense, porque um documento fora do top-10 em ambos (ex.: posição 12 nas duas listas) obtém `2/72 > 1/61` e pode alcançar o topo fundido. |
| H4 | **Validação estrita das listas de entrada** em `fuse_rrf`: posições contíguas iniciadas em 1, ausência de `KEY` repetida na mesma lista e truncamento explícito a `[:input_depth]`. | Impede que rankings corrompidos ou com duplicatas inflem silenciosamente o *score* RRF. |
| H5 | **Tratamento de listas vazias e consultas vazias:** se apenas um retriever retorna vazio (ex.: BM25 sem correspondência lexical), a fusão preserva o ranking do outro com contribuição zero do ausente; se a consulta for vazia após `clean_text` (ou ambas as listas vazias), retorna `[]`. | Mantém coerência com BM25, Dense e com a regra de contribuição zero do protocolo. |
| H6 | **Conferência automática contra as execuções oficiais salvas:** `run_hybrid_originals.py` verifica que os top-100 `(rank, key)` produzidos internamente por BM25 e Dense coincidem 100% com `ranking.csv` de `20261202T014811Z_bm25_originais_ecac93` e `20261202T121252Z_dense_originais_832145`. | Garante rastreabilidade e elimina divergência silenciosa entre a execução do Hybrid e as execuções individuais já registradas. |
| H7 | **Diagnósticos de composição da fusão no registrador existente:** `hybrid_fusion_diagnostics.csv`, colunas `bm25_input_length`, `dense_input_length`, `rrf_union_candidates`, `rrf_intersection_candidates`, `top10_from_both`, `top10_bm25_only` e `top10_dense_only` em `queries.csv`, além de resumo `hybrid_*` (e diagnósticos `dense_*` herdados) em `diagnostics_summary.json`. | Permite auditar de onde vêm os documentos promovidos ao top-10 sem alterar os arquivos de BM25 ou Dense. |
| H8 | **Execução oficial sobre *commit* limpo (`ceb001a`, `dirty: False`)** reutilizando o *cache* validado de embeddings em `data/processed/embeddings/`. | Mantém a regra de reprodutibilidade herdada de I13/D8 e evita recomputar 15 min de embeddings em CPU. |

## Avaliação descritiva nas consultas originais (`20261202T123115Z_hybrid_originais_2f4783`)

Execução: 150 consultas oficiais, `N = 50` por grupo e `0` exclusões; qrels
próprios de cada grupo; corte `@10`; relevância binária `SCORE >= 1`; `nDCG@10`
com ganho `2^SCORE - 1`; não julgados com ganho operacional zero. Média
(± desvio-padrão amostral):

| Grupo | nDCG@10 | Recall@10 | MRR@10 | Judged@10 |
| --- | ---: | ---: | ---: | ---: |
| **G1** (consultas reais) | 0,4271 (± 0,2511) | 0,2955 (± 0,1800) | 0,7222 (± 0,3895) | 0,3600 (± 0,2080) |
| **G2** (palavras-chave) | 0,6795 (± 0,1423) | 0,4161 (± 0,1780) | 0,9467 (± 0,1630) | 0,5000 (± 0,1969) |
| **G3** (perguntas completas; âncora `ORIGINAL_G3`) | 0,6664 (± 0,1479) | 0,4278 (± 0,1829) | 0,9900 (± 0,0707) | 0,4840 (± 0,1983) |

Métricas secundárias (`SCORE >= 2`, `N = 50` por grupo, `0` exclusões):
- **G1:** `Recall@10_rel2 = 0,3771` (± 0,2389), `MRR@10_rel2 = 0,7069` (± 0,3934).
- **G2:** `Recall@10_rel2 = 0,6123` (± 0,2143), `MRR@10_rel2 = 0,9467` (± 0,1630).
- **G3:** `Recall@10_rel2 = 0,5589` (± 0,2229), `MRR@10_rel2 = 0,9700` (± 0,1199).

Tabelas verificáveis em [`../../results/`](../../results/README.md):
`hybrid_consultas_originais_agregado.csv`,
`hybrid_consultas_originais_por_consulta.csv` e
`hybrid_consultas_originais_resumo.json`.

### Leitura descritiva lado a lado — BM25, Dense e Hybrid (Braço A e âncora `ORIGINAL_G3`)

| Grupo | Método | nDCG@10 | Recall@10 | MRR@10 | Judged@10 |
| --- | --- | ---: | ---: | ---: | ---: |
| **G1** | BM25 | 0,3390 | 0,2421 | 0,6024 | 0,2940 |
| **G1** | Dense | 0,3902 | 0,2843 | 0,6663 | 0,3560 |
| **G1** | **Hybrid (RRF)** | **0,4271** | **0,2955** | **0,7222** | **0,3600** |
| **G2** | BM25 | 0,6738 | 0,4004 | **0,9667** | 0,4840 |
| **G2** | Dense | 0,5911 | 0,3537 | 0,9167 | 0,4240 |
| **G2** | **Hybrid (RRF)** | **0,6795** | **0,4161** | 0,9467 | **0,5000** |
| **G3** | BM25 | 0,6428 | 0,3855 | **0,9900** | 0,4360 |
| **G3** | Dense | 0,5579 | 0,3359 | 0,9122 | 0,3780 |
| **G3** | **Hybrid (RRF)** | **0,6664** | **0,4278** | **0,9900** | **0,4840** |

Diferença média pareada descritiva em `nDCG@10` (sem intervalos bootstrap nem
testes de hipótese):
- **G1:** Hybrid − BM25 = `+0,0881` (35 melhor, 13 pior, 2 iguais); Hybrid − Dense = `+0,0369` (27 melhor, 22 pior, 1 igual).
- **G2:** Hybrid − BM25 = `+0,0057` (27 melhor, 20 pior, 3 iguais); Hybrid − Dense = `+0,0884` (36 melhor, 12 pior, 2 iguais).
- **G3:** Hybrid − BM25 = `+0,0236` (30 melhor, 17 pior, 3 iguais); Hybrid − Dense = `+0,1085` (37 melhor, 11 pior, 2 iguais).

### Composição da fusão e `Overlap@10` (diagnósticos independentes dos qrels)

| Grupo | União média (top-100) | Interseção média (top-100) | Top-10 de ambos | Top-10 só BM25 | Top-10 só Dense | Overlap@10 (Hybrid, BM25) | Overlap@10 (Hybrid, Dense) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **G1** | 167,80 | 31,12 | 9,92 | 0,04 | 0,04 | 0,5720 | 0,5140 |
| **G2** | 166,60 | 33,40 | 9,86 | 0,08 | 0,06 | 0,6240 | 0,5900 |
| **G3** | 172,34 | 27,66 | 9,76 | 0,10 | 0,14 | 0,5760 | 0,5460 |

Na média geral das 150 consultas, `9,85` dos 10 documentos no topo do Hybrid
aparecem simultaneamente nos top-100 de BM25 e Dense (`0,07` só no BM25 e `0,08`
só no Dense). Isso decorre diretamente da fórmula do RRF com `k = 60`: a soma de
duas contribuições moderadas supera facilmente `1/61` de um documento recuperado
por apenas um método.

### Interpretação e limites

- **Cobertura (`Judged@10`) mais alta no Hybrid nos três grupos:** parte do
  ganho aparente em `nDCG@10` e `Recall@10` pode refletir maior cobertura do
  *pool* de qrels, porque os qrels do JurisTCU foram construídos combinando
  recuperação lexical (BM25) e semântica, favorecendo documentos de consenso.
  Por isso, **não concluo superioridade entre métodos** antes da análise
  condensada restrita aos documentos julgados e dos intervalos de incerteza.
- **Empates por conteúdo e de *score*:** 75 consultas têm grupos de `ENUNCIADO`
  idêntico alcançando o top-10 do Hybrid (BM25: 73; Dense: 77), embora apenas 17
  tenham empate exato de *score* RRF no top-10 e 2 na fronteira do top-10
  (`68` e `97`). A redução dos empates exatos de *score* não elimina a ameaça à
  validade: documentos com `ENUNCIADO` idêntico recebem posições consecutivas
  ordenadas por `KEY` em BM25 e Dense, de modo que sua ordem relativa no RRF
  continua sendo herdada do desempate por `KEY`.
- **Escopo estritamente descritivo:** as diferenças entre G2 e G3 usam qrels
  distintos (Braço A) e não medem efeito causal isolado de reformulação. Nenhuma
  variante (curta derivada, coloquial ou ruído ortográfico) foi executada; a
  hipótese comparativa do TCC **continua não testada**.

## Como reproduzir

```text
.venv\Scripts\python -m pytest -q
.venv\Scripts\python scripts\run_hybrid_originals.py --local-files-only
```

A execução grava `config.json`, `provenance.json` (dados conferidos, *commit*
`ceb001a…`, árvore limpa, versões), `run_manifest.json`, `ranking.csv`,
`ranking_top10.csv`, `queries.csv`, métricas, diagnósticos de empate/duplicata,
`hybrid_fusion_diagnostics.csv` e `dense_truncated_documents.csv` em
`results/runs/20261202T123115Z_hybrid_originais_2f4783/`.

## Limitações e pendências

- Nenhum parâmetro do Hybrid (`k = 60`, pesos iguais, `input_depth = 100`) foi
  ajustado com base nas métricas observadas.
- As execuções comparativas sobre o snapshot congelado liberado
  (`juristcu-reformulacoes-v2`, 50 necessidades × 4 variantes × 3 métodos), a
  avaliação cruzada G2/G3 (46 pares), a análise condensada aos julgados e os
  intervalos bootstrap pareados seguem como próxima etapa.
