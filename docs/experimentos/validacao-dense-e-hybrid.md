# Validação técnica dos retrievers Dense e Hybrid e compatibilidade com a avaliação

**Data:** 02/12/2026 (horário local).

**Status:** **validação técnica aprovada** (`validation_passed = true`) sobre as
execuções oficiais das 150 consultas originais de BM25
(`20261202T014811Z_bm25_originais_ecac93`), Dense
(`20261202T121252Z_dense_originais_832145`) e Hybrid
(`20261202T123115Z_hybrid_originais_2f4783`). Este registro documenta
**verificação de integridade, exatidão dos rankings e compatibilidade com o
pipeline de avaliação**; não constitui execução de variantes reformuladas nem
resultado científico comparativo (Braços B e C).

## Escopo e reprodutibilidade da validação

A auditoria foi automatizada e reproduzida sem anotações manuais por meio de:

- [`src/robustez_recuperacao/validation_dense_hybrid.py`](../../src/robustez_recuperacao/validation_dense_hybrid.py) — funções de auditoria independentes;
- [`scripts/validate_dense_hybrid.py`](../../scripts/validate_dense_hybrid.py) — CLI executável que verifica todos os artefatos reais e grava [`results/validacao_dense_hybrid_resumo.json`](../../results/validacao_dense_hybrid_resumo.json);
- [`tests/test_validate_dense_hybrid.py`](../../tests/test_validate_dense_hybrid.py) — testes automatizados cobrindo o avaliador independente em casos-limite, a detecção de adulterações e a compatibilidade de `DenseRetriever` e `HybridRetriever` com `QuerySpec` de variantes (`query_id != qrels_id`) e `Overlap@10`.

```text
.venv\Scripts\python -m pytest -q
.venv\Scripts\python scripts\validate_dense_hybrid.py
```

## Síntese das verificações executadas

| Dimensão validada | O que foi conferido | Resultado observado | Status |
| --- | --- | --- | --- |
| **1. Paridade entre métodos** | `clean_corpus_sha256`, contagem de documentos (`16.045`), revisão do JurisTCU (`3315ff72…`) e `embeddings_sha256` compartilhado entre Dense e Hybrid | `clean_corpus_sha256 = e8a3b917…e977f9` idêntico nos três métodos; `embeddings_sha256 = 147a9ec9…f5f550` idêntico entre Dense e Hybrid | Aprovado |
| **2. Integridade dos artefatos** | `status == completed`, tamanho em bytes e SHA-256 de cada arquivo listado em `run_manifest.json` | `12` arquivos no BM25, `14` no Dense e `15` no Hybrid conferidos sem divergência (`0` erros) | Aprovado |
| **3. Invariantes de `ranking.csv` e `ranking_top10.csv` (Dense)** | Esquema, `validate_rankings` (profundidade 100/10, `KEY`s válidas, posições contíguas, desempate por `KEY`), prefixo exato top-10, faixa de cosseno `[-1, 1]`, `qrels_score`/`judgment_status` e igualdade bit a bit para `ENUNCIADO`s duplicados | `15.000` linhas top-100 e `1.500` top-10; *scores* em `[0,809071; 0,908446]`; `849` grupos de texto idêntico no top-100 com **0** divergências de *score* ou ordenação | Aprovado |
| **4. Invariantes de `ranking.csv` e `ranking_top10.csv` (Hybrid)** | Mesmos invariantes estruturais, faixa RRF `(0; 2/61]` e consistência de `qrels_score`/`judgment_status` | `15.000` linhas top-100 e `1.500` top-10; *scores* em `[0,007246; 0,032787]`; `0` erros | Aprovado |
| **5. Recálculo independente do Dense** | Carregamento direto do `.npy` (`14.612 × 768`, `float32`, erro máximo de norma L2 = `1,52e-7`), recodificação ao vivo das 150 consultas com `intfloat/multilingual-e5-base` (`d1287505…`), produto escalar exato, ordenação em Python puro e recontagem de truncamentos | **150/150** consultas com `(rank, key)` exato; `max_abs_score_diff = 0,0`; mesmos 4 `KEY`s truncados (`144001`, `146140`, `126604`, `16358`) | Aprovado |
| **6. Recálculo independente do Hybrid (RRF)** | Fusão RRF (`k = 60`, pesos iguais, `Fraction`) recalculada do zero diretamente sobre os `ranking.csv` de BM25 e Dense | **150/150** consultas com `(rank, key, score)` exato (`max_abs_score_diff = 0,0`); `0` casos em que `float64` ingênuo alteraria o top-100 nestas 150 consultas | Aprovado |
| **7. Compatibilidade com o pipeline de avaliação (`ir-measures`)** | Recálculo independente em Python puro de `nDCG@10`, `Recall@10`, `RR@10`, `Judged@10`, `Recall@10_rel2` e `RR@10_rel2` comparado a `evaluate_run` (top-100 e top-10), aos CSVs em `results/runs/` e às tabelas versionadas em `results/` | **900/900** valores por método (`1.800` no total) e **18/18** linhas agregadas por método (`36` no total) com diferença máxima **`0,0`** | Aprovado |
| **8. Contrato de variantes (`query_id != qrels_id`) e `Overlap@10`** | Teste automatizado com `QuerySpec` apontando variante (`COLOQUIAL`) para `qrels_id` de `G3`, `execute_retrieval_run`, `overlap_at_k` e separação de agregados por `(group, variant)` | Dense e Hybrid passam integralmente por `validate_alignment`, `execute_retrieval_run` e `overlap_at_k` sem misturar variantes; detecção de adulteração verificada | Aprovado |

## Inspeção amostral de coerência nos top-3 (IDs e notas de relevância)

Sem reproduzir textos do corpus, a conferência amostral de uma consulta por
grupo oficial (`1` em `G1`, `51` em `G2` e `101` em `G3`, registrada em
`sample_top3_inspection` no JSON) confirma o comportamento esperado da fusão RRF:

- **Consulta `1` (`G1`):** o documento `20870` (1º em BM25 e 1º em Dense) mantém
  o 1º lugar no Hybrid; `15740` (`SCORE = 3`, 3º em ambos) sobe ao 2º lugar e
  `53641` (`SCORE = 3`, 2º no BM25) ocupa o 3º.
- **Consulta `51` (`G2`):** o topo do Hybrid combina documentos julgados
  relevantes (`17360` com `SCORE = 2`, `14862` com `SCORE = 3` e `14279` com
  `SCORE = 2`).
- **Consulta `101` (`G3`):** embora o Dense traga dois não julgados nas posições
  2 e 3 (`40888` e `34231`), o RRF promove no top-3 apenas documentos com
  consenso entre as listas (`14862` com `SCORE = 1`, `17360` com `SCORE = 2` e
  `2845` com `SCORE = 3`).

## Conclusão técnica

Os retrievers **Dense** e **Hybrid** estão tecnicamente validados quanto à
exatidão dos rankings gerados, à rastreabilidade de artefatos e à compatibilidade
integral com o pipeline de avaliação (`ir-measures`, `Judged@10`, `Overlap@10` e
separação `query_id`/`qrels_id`). A infraestrutura encontra-se pronta para a
etapa seguinte de execução comparativa sobre o snapshot liberado
`juristcu-reformulacoes-v2` (Braços B e C), mantendo clara a separação entre
validação técnica e resultado científico.
