# Retriever Dense (`multilingual-e5-base`) e avaliação nas consultas originais

**Data:** 02/12/2026 (horário local).

**Status:** implementação, verificação técnica e **avaliação descritiva do
Dense nas 150 consultas originais oficiais** concluídas, sobre a mesma unidade de
indexação e o mesmo conjunto experimental do BM25. Ainda **não** há Hybrid nem
resultados comparativos sobre o impacto das reformulações (Braços B e C).

Este documento separa **decisão metodológica** (já fixada no
[protocolo](../metodologia/protocolo-experimental.md)), **implementação** (código e
testes), **execução experimental descritiva** (150 consultas de `query.csv`) e
**resultado**. As decisões de engenharia que tomei por não estarem fixadas no
protocolo estão em [Decisões de implementação](#decisões-de-implementação) e foram
resumidas em [`../metodologia/decisoes.md`](../metodologia/decisoes.md). Não consultei Loula para
elas, pois não alteram o protocolo.

## Mesma unidade de indexação e mesmo conjunto experimental do BM25

| Aspecto | BM25 | Dense | Como foi garantido |
| --- | --- | --- | --- |
| Unidade de recuperação | 1 registro de `doc.csv` = 1 documento (`KEY`) | idem | mesmo `load_corpus` |
| Campo textual | `ENUNCIADO` limpo; `EXCERTO` excluído | idem | a mesma lista de `Document` alimenta os dois retrievers |
| *Chunking* | nenhum | nenhum | sem IDs de trecho |
| Limpeza | HTML, entidades, NFC, espaços | idem | `clean_text` única; consultas recebem a mesma limpeza (I2) |
| Corpus limpo | `clean_corpus_sha256 = e8a3b917…e977f9` | `e8a3b917…e977f9` | SHA-256 idêntico, conferido nas duas execuções |
| Consultas | 150 oficiais (`G1`, `G2`, `G3`, 50 cada) | idem | mesmo `select_group_ids`/`build_original_specs` e mesma conferência de `ORIGINAL_G3` contra o manifesto congelado |
| Qrels | próprios de cada grupo | idem | mesmo `qrel.csv` conferido contra o manifesto do dataset |
| Profundidade | top-100 gerado, top-10 avaliado | idem | mesmo orquestrador (`execute_retrieval_run`) e mesmo avaliador (`ir-measures`) |
| Empates | `KEY` em ordem lexicográfica | idem | mesma regra |
| Variantes | nenhuma executada | nenhuma executada | só consultas oficiais |

Essa tabela vale para a execução `20261202T014811Z_bm25_originais_ecac93` (BM25) e
a execução `20261202T121252Z_dense_originais_832145` (Dense, UTC).

## O que foi implementado

| Componente | Arquivo | Função |
| --- | --- | --- |
| Retriever Dense | [`dense_retriever.py`](../../src/robustez_recuperacao/dense_retriever.py) | `E5Encoder` (`sentence-transformers`, revisão fixada, 512 tokens, L2, Float32), `DenseRetriever` (busca exata por cosseno, *cache* de embeddings, diagnósticos de truncamento) |
| Orquestrador | [`retrieval_run.py`](../../src/robustez_recuperacao/retrieval_run.py) | Ganhou três ganchos opcionais (`describe_query`, `extra_artifacts`, `run_summary`); BM25 não os define e seu comportamento não mudou |
| Script | [`run_dense_originals.py`](../../scripts/run_dense_originals.py) | Espelha `run_bm25_originals.py` (reutiliza sua verificação do manifesto e seu escritor de CSV) |
| Testes | [`test_dense_retriever.py`](../../tests/test_dense_retriever.py) | 25 testes: busca exata contra referência independente, prefixos, empates, duplicatas, truncamento, *cache*, normalização, orquestrador e modelo real (pulado se o modelo não estiver no *cache* local) |
| Dependências | `requirements.txt`, `requirements-lock.txt` | `sentence-transformers 6.3.0`, `torch 2.15.0` (CPU), `transformers 5.25.0`, `huggingface-hub 2.5.0` |

Suíte completa: 117 testes passando.

## Configuração do Dense (conforme o protocolo)

| Parâmetro | Valor |
| --- | --- |
| Modelo | `intfloat/multilingual-e5-base` |
| Revisão | `d128750597153bb5987e10b1c3493a34e5a4502a` (diretório do *snapshot* verificado) |
| SHA-256 de `model.safetensors` | `a18a44fad1d0b46ded15928144138cff1135d5cc8233bdd90be5f18822de09a7` |
| Prefixos | `passage: ` (documentos) e `query: ` (consultas), antes da tokenização |
| Limite | 512 tokens, incluindo tokens especiais |
| Vetores | 768 dimensões, L2, Float32 |
| Similaridade | Cosseno (produto escalar de vetores normalizados), busca exata, sem ANN |
| Treinamento | Nenhum *fine-tuning* |
| Retorno | Top-100 (os 100 maiores cossenos; sem corte por valor) |
| Ambiente | CPU, `batch_size = 1`, `torch 2.15.0+cpu`, Python 3.11.9 |

## Decisões de implementação

| # | Decisão | Justificativa |
| --- | --- | --- |
| D1 | **CPU e Float32**, apesar de haver GPU (RTX 4050) na máquina. O dispositivo é parâmetro (`--device`) e fica registrado em cada execução. | Reprodutibilidade: a CPU evita *kernels* CUDA e a variação entre *drivers*; o custo (≈15 min para indexar) é aceitável para um índice reutilizado. |
| D2 | O modelo é resolvido por `snapshot_download(revision=…)`, verificando que o diretório do *snapshot* tem o nome do *commit* fixado; `SentenceTransformer` carrega esse caminho local. O SHA-256 de `model.safetensors` é gravado. | Garante que a revisão registrada é a executada; o *hash* dos pesos permite auditar mesmo sem rede. |
| D3 | **Cada texto limpo distinto é codificado uma única vez** (14.612 de 16.045 documentos); documentos duplicados reutilizam vetor e *score*. | Com 997 grupos duplicados (2.430 `KEY`s), codificar cada cópia poderia gerar vetores diferindo em ~1e-7 por ordem de *batch*/*padding*, e o desempate por `KEY` passaria a ser decidido por ruído. Com um único vetor os *scores* são idênticos bit a bit e o desempate do protocolo é de fato aplicado. Os documentos continuam distintos por `KEY`. |
| D4 | `batch_size = 1` por padrão. | Em amostra de 457 documentos (sem consultas nem qrels), batch 1 e batch 32 levaram o mesmo tempo (≈26 s) e diferiram no máximo 4,5e-7 por componente (cosseno mínimo 0,99999988). Batch 1 torna o vetor independente do *padding* sem custo. |
| D5 | Prefixos aplicados no código, explicitamente (não via `prompts` do `sentence-transformers`); comprimento medido com o tokenizador, com prefixo e tokens especiais, **sem truncar**. | Torna o prefixo e o limite auditáveis e não dependentes de configuração do pacote do modelo. |
| D6 | O Dense devolve sempre os 100 maiores cossenos (o cosseno pode ser negativo; não há "sem correspondência"). Scores calculados sobre a matriz de textos únicos e depois mapeados aos documentos. Consulta vazia após a limpeza devolve ranking vazio (como no BM25). | Coerente com "top-100" do protocolo; o mapeamento posterior garante *scores* idênticos para textos idênticos independentemente do *kernel* de multiplicação. |
| D7 | *Cache* de embeddings em `data/processed/embeddings/` (`.npy` + `.json`), fora do Git, validado por modelo, revisão, limite, prefixo, quantidade e SHA-256 dos textos prefixados e SHA-256 da própria matriz; qualquer divergência invalida o *cache* e re-codifica. | O Hybrid e as variantes futuras reutilizarão o mesmo índice sem 15 minutos de recomputação, e o `.json` guarda o SHA-256 dos embeddings (`147a9ec9…f5f550`) para auditoria. |
| D8 | Diagnósticos do Dense entram pelo registrador existente: `dense_truncated_documents.csv`, `dense_document_token_lengths.csv`, colunas `model_tokens`/`model_truncated` em `queries.csv` e contagens em `diagnostics_summary.json`. A execução oficial só ocorreu após o *commit* do código (`c16441c`), com árvore limpa. | Protocolo: registrar truncamentos de documentos e consultas; regra herdada de I13 (execução oficial sobre *commit*). |
| D9 | Dependências fixadas em `requirements.txt` e `requirements-lock.txt` (instalação do PyPI; `torch` é a build CPU). O `pip` atualizou `setuptools` (65.5.0 → 84.2.1) por exigência do `torch`. | Fecha a pendência de fixar a pilha do Dense; a atualização do `setuptools` é transitiva e não afeta BM25. |
| D10 | Os mesmos valores numéricos do BM25 não foram alterados: o script do BM25, seus resultados e seu resumo continuam intactos. | Evita contaminar o baseline já documentado. |

## Verificações técnicas

- Alinhamento de IDs entre corpus, consultas e qrels: válido (mesmo
  `validate_alignment`).
- Rankings validados (posições contíguas, *scores* não crescentes, desempate por
  `KEY`); 150 rankings de 100 documentos; avaliação do top-100 e do
  `ranking_top10.csv` numericamente idêntica.
- Testes contra uma referência independente de cosseno (*encoder* determinístico) e
  contra o modelo real: vetores `float32`, 768 dimensões, norma 1; texto de 700
  tokens truncado em 512; ordenação semântica coerente; ranking idêntico com batch 1
  e 4.

## Auditoria de comprimento refeita com a regra final de limpeza

A auditoria de 01/12/2026 usou uma regra preliminar de limpeza. Refiz as contagens
nesta execução com a limpeza final (I1), `passage: ` e tokens especiais:

- mediana de 67 tokens, percentil 95 de 135 e máximo de 871 (iguais aos da
  auditoria preliminar);
- **4 documentos acima de 512 tokens**, mantidos no corpus e truncados:

| `KEY` | Tokens antes do truncamento | Descartados |
| --- | ---: | ---: |
| `144001` | 699 | 187 |
| `146140` | 582 | 70 |
| `126604` | 514 | 2 |
| `16358` | 871 | 359 |

  Total descartado: 618 tokens. Nenhum desses `KEY`s aparece nos qrels e nenhum
  chegou ao top-10 do Dense; somam 4 ocorrências nos rankings top-100;
- nenhuma das 150 consultas excedeu 512 tokens (máximo de 47).

A divergência pendente em [`decisoes.md`](../metodologia/decisoes.md) sobre a contagem de tokens fica,
assim, resolvida: os quatro documentos truncados se mantêm.

## Avaliação descritiva nas consultas originais (`20261202T121252Z_dense_originais_832145`)

Execução: 150 consultas oficiais, `N = 50` por grupo e 0 exclusões; qrels próprios de
cada grupo; `@10`; relevância binária `SCORE >= 1`; nDCG@10 com ganho `2^SCORE - 1`;
não julgados com ganho zero. Média (± desvio-padrão amostral):

| Grupo | nDCG@10 | Recall@10 | MRR@10 | Judged@10 |
| --- | ---: | ---: | ---: | ---: |
| **G1** (consultas reais) | 0,3902 (± 0,2304) | 0,2843 (± 0,1603) | 0,6663 (± 0,3542) | 0,3560 (± 0,2021) |
| **G2** (palavras-chave) | 0,5911 (± 0,1832) | 0,3537 (± 0,1718) | 0,9167 (± 0,2188) | 0,4240 (± 0,1857) |
| **G3** (perguntas completas; âncora `ORIGINAL_G3`) | 0,5579 (± 0,1965) | 0,3359 (± 0,1730) | 0,9122 (± 0,2327) | 0,3780 (± 0,1898) |

Tabelas verificáveis em [`../../results/`](../../results/README.md):
`dense_consultas_originais_agregado.csv`, `dense_consultas_originais_por_consulta.csv`,
`dense_consultas_originais_resumo.json` e `dense_documentos_truncados.csv`.

### Leitura lado a lado com o BM25 (descritiva)

Médias do BM25 (`20261202T014811Z_bm25_originais_ecac93`) e do Dense nas mesmas
consultas e sob os mesmos qrels:

| Grupo | Método | nDCG@10 | Recall@10 | MRR@10 | Judged@10 |
| --- | --- | ---: | ---: | ---: | ---: |
| G1 | BM25 | 0,3390 | 0,2421 | 0,6024 | 0,2940 |
| G1 | Dense | 0,3902 | 0,2843 | 0,6663 | 0,3560 |
| G2 | BM25 | 0,6738 | 0,4004 | 0,9667 | 0,4840 |
| G2 | Dense | 0,5911 | 0,3537 | 0,9167 | 0,4240 |
| G3 | BM25 | 0,6428 | 0,3855 | 0,9900 | 0,4360 |
| G3 | Dense | 0,5579 | 0,3359 | 0,9122 | 0,3780 |

Diferença média pareada por consulta (Dense − BM25) em nDCG@10: `+0,0512` em G1 (Dense
melhor em 27 de 50 consultas e pior em 23), `−0,0827` em G2 (20 melhor, 29 pior, 1
igual) e `−0,0849` em G3 (19 melhor, 30 pior, 1 igual). Essas diferenças são
descritivas: não calculei intervalos bootstrap nem testes, e o desenho principal do
TCC usa a diferença contra G3 por reformulação, não a diferença entre métodos.
`Overlap@10` entre os top-10 de BM25 e Dense (diagnóstico independente dos qrels):
`0,270` (G1), `0,378` (G2) e `0,330` (G3); os dois métodos recuperam conjuntos
majoritariamente diferentes.

### Interpretação e limites

- Em G2 e G3, o Dense com `multilingual-e5-base` ficou abaixo do BM25 sobre
  `ENUNCIADO`; em G1 (consultas curtas reais), ficou acima. Esse padrão é coerente com a
  observação do artigo de que modelos densos baseados em BERT não superaram o BM25 de
  referência, mas **não é comparável numericamente**: o artigo usou modelos diferentes
  do que escolhi (não há valor publicado para o `multilingual-e5-base`), indexou
  `ENUNCIADO + EXCERTO` no BM25 e usa métricas com detalhes não especificados. Não
  apresento essa coincidência qualitativa como confirmação de nada.
- **`Judged@10` do Dense é menor que o do BM25 em G2 e G3** (e maior em G1). Como não julgados têm
  ganho zero, parte da diferença para o BM25 pode refletir cobertura dos qrels (pooling),
  e não pior recuperação. Os qrels foram construídos com pré-seleção que incluía o BM25
  (artigo, Seção 3.4), o que pode favorecê-lo. Esta é uma ameaça à validade que preciso
  tratar na análise com cobertura (nDCG@10 condensado aos julgados, ainda não
  implementado) antes de qualquer conclusão sobre qual método é melhor.
- As diferenças entre G2 e G3 continuam sendo comparações de qrels distintos (Braço A
  descritivo), não efeito causal isolado de reformulação.
- **Empates por conteúdo:** 77 das 150 consultas têm documentos de texto idêntico no
  top-10 do Dense (BM25: 73), e 7 têm empate de *score* na fronteira do top-10 (BM25: 14).
  A ordem desses documentos é decidida só por `KEY`, conforme o protocolo; é uma ameaça
  à validade já registrada para ambos os métodos.
- Nenhuma variante (curta derivada, coloquial ou com ruído) foi executada; a hipótese
  comparativa do TCC **continua não testada**.

## Como reproduzir

```text
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m pytest -q
.venv\Scripts\python scripts\run_dense_originals.py            # baixa o modelo na revisão fixada
.venv\Scripts\python scripts\run_dense_originals.py --local-files-only
```

A primeira execução leva ≈15 minutos para codificar o corpus (CPU, batch 1); as
seguintes reutilizam `data/processed/embeddings/`. A execução gravou em
`results/runs/20261202T121252Z_dense_originais_832145/` `config.json`,
`provenance.json` (dados conferidos, *commit* `c16441c…`, árvore limpa, versões),
`run_manifest.json`, `ranking.csv`, `ranking_top10.csv`, `queries.csv`, métricas,
diagnósticos de empate/duplicata e de truncamento.

## Limitações e pendências

- Resultados dependem da pilha numérica, do dispositivo e do tamanho de *batch*
  registrados; outra CPU pode alterar *scores* em ~1e-7, o que só afetaria a ordem de
  documentos com *scores* quase idênticos e distintos.
- Hybrid (RRF) ainda não foi implementado; ele reutilizará o top-100 de BM25 e Dense e o
  *cache* de embeddings.
- Dense e BM25 ainda não foram executados nas variantes (Braços B e C), em qrels G3
  fixos nem em avaliação cruzada.
- Nenhum parâmetro do Dense foi ajustado com base nas métricas.
