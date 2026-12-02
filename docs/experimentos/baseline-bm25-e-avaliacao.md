# Baseline BM25 e pipeline de avaliação — implementação, piloto e consultas originais

**Data:** 01/12/2026 (horário local).

**Status:** implementação, verificação técnica e **avaliação descritiva do
baseline BM25 nas 150 consultas originais oficiais** concluídas. Ainda **não**
há resultados comparativos sobre o impacto das reformulações (Braços B e C),
nem execuções de Dense ou Hybrid.

Este documento separa, conforme as diretrizes do projeto, **decisão
metodológica** (já registrada no [protocolo](../metodologia/protocolo-experimental.md)),
**implementação** (código e testes), **execução de verificação** (piloto de 15
consultas) e **execução experimental descritiva** (150 consultas originais de
`query.csv`, separadas em `G1`, `G2` e `G3`, incluindo a âncora `ORIGINAL_G3`).
As decisões de engenharia que tomei nesta etapa, por não estarem definidas no
protocolo, estão na seção [Decisões de implementação](#decisões-de-implementação).

## O que foi implementado

| Componente | Arquivo | Função |
| --- | --- | --- |
| Limpeza compartilhada | [`text_processing.py`](../../src/robustez_recuperacao/text_processing.py) | HTML, entidades, NFC, espaços; tokenização `\w+` em minúsculas |
| Corpus | [`corpus.py`](../../src/robustez_recuperacao/corpus.py) | Carga de `doc.csv` (`KEY` + `ENUNCIADO` limpo), impressão digital do corpus, grupos duplicados |
| BM25 | [`bm25_retriever.py`](../../src/robustez_recuperacao/bm25_retriever.py) | `BM25Okapi` (`k1=1.2`, `b=0.75`, `epsilon=0.25`), top-100, desempate por `KEY` |
| Consultas e qrels | [`qrels.py`](../../src/robustez_recuperacao/qrels.py) | Carga, `QuerySpec`, seleção por grupo/piloto, conferência de `ORIGINAL_G3` contra o manifesto congelado e **verificação de alinhamento de IDs** |
| Avaliação | [`evaluation.py`](../../src/robustez_recuperacao/evaluation.py) | Métricas com `ir-measures`, extração de top-10, `judgment_status`, `Judged@10`, `Overlap@10`, agregação e validação de rankings |
| Diagnósticos | [`diagnostics.py`](../../src/robustez_recuperacao/diagnostics.py) | Grupos de `ENUNCIADO` duplicado e empates que alcançam os rankings |
| Registrador | [`run_registry.py`](../../src/robustez_recuperacao/run_registry.py) | Pasta única por execução em `results/runs/`, proveniência, hashes dos dados e dos fontes Python |
| Orquestrador | [`retrieval_run.py`](../../src/robustez_recuperacao/retrieval_run.py) | Execução reutilizável (top-100 + `ranking_top10.csv` + avaliação @10 + checagem de consistência) |
| Piloto técnico | [`run_bm25_pilot.py`](../../scripts/run_bm25_pilot.py) | Verificação rápida com 5 consultas oficiais por grupo |
| Consultas originais | [`run_bm25_originals.py`](../../scripts/run_bm25_originals.py) | Gera top-100 e top-10 e calcula `nDCG@10`, `Recall@10` e `MRR@10` nas 150 consultas originais |

Testes: `tests/test_text_processing.py`, `test_corpus.py`, `test_bm25_retriever.py`,
`test_qrels.py`, `test_evaluation.py`, `test_run_registry_and_diagnostics.py` e
`test_retrieval_run.py` (92 testes automatizados no repositório).

## Como reproduzir

```text
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m pytest -q
.venv\Scripts\python scripts\run_bm25_pilot.py
.venv\Scripts\python scripts\run_bm25_originals.py
```

`requirements.txt` fixa as dependências diretas e `requirements-lock.txt`
registra o `pip freeze` completo (Python 3.11.9). A pilha do Dense
(`sentence-transformers` e dependências) **ainda não foi fixada**; será fixada
quando o Dense for implementado.

## Verificação de IDs (consultas, documentos e qrels)

`validate_alignment` compara os identificadores **exatamente** (strings, sem
`strip` nem conversão numérica) e interrompe a execução se encontrar erro. As
verificações são:

1. `KEY` não vazia, sem espaços nas extremidades e única no corpus.
2. `ID` de consulta único; coluna `SOURCE` coerente com o grupo inferido pela
   faixa de ID (G1 = 1–50, G2 = 51–100, G3 = 101–150).
3. Todo `QUERY_ID` dos qrels existe em `query.csv` e toda consulta tem qrels.
4. Todo `DOC_ID` dos qrels existe como `KEY` no corpus; `DOC_ID`s que só
   coincidiriam após `strip()` são tratados como erro, não corrigidos.
5. `SCORE` inteiro em {0, 1, 2, 3} (escala necessária ao mapa de ganhos) e
   nenhum par `QUERY_ID`/`DOC_ID` repetido.
6. Cada `QuerySpec` aponta para um `qrels_id` existente; consultas `ORIGINAL`
   usam os próprios qrels.
7. Contagem de consultas sem documento com `SCORE >= 1` e sem `SCORE >= 2`
   (registradas como aviso, aplicando a regra de exclusão do protocolo).

Depois de gerar os rankings, `validate_rankings` verifica: consultas
conhecidas, `KEY`s presentes no corpus, posições contíguas iniciadas em 1,
profundidade máxima, *scores* não crescentes e desempate por `KEY` crescente.

Nos arquivos reais (revisão `3315ff72…`), o teste
`RealDataAlignmentTest` confirma: 16.045 `KEY`s únicas, 150 consultas, 2.250
julgamentos, 15 por consulta, todos os `DOC_ID` presentes no corpus e todas as
consultas com positivos em `SCORE >= 1` e `SCORE >= 2`. Isso coincide com a
auditoria estrutural anterior.

## Decisões de implementação

Registro aqui o que decidi sem consultar Loula, por serem escolhas de
engenharia que não alteram o protocolo. Também as resumi em
[`../metodologia/decisoes.md`](../metodologia/decisoes.md).

| # | Decisão | Justificativa |
| --- | --- | --- |
| I1 | **Remoção de HTML com `html.parser`:** marcações de bloco (`p`, `br`, `table`, `tr`, `td`, `li` etc.) viram um espaço; marcações em linha (`b`, `i`, `u`, `s` e as próprias do corpus, como `acordao_decisao_tcu`) são removidas sem espaço; entidades são interpretadas na extração do texto. | Evita colar blocos distintos e evita partir palavras com marcação no meio (`<b>N</b>ão` → `Não`; `<i>capu</i>t` → `caput`). O protocolo não especificava o tratamento de espaços nas marcações. |
| I2 | A consulta recebe a mesma `clean_text` do documento antes da tokenização. | Protocolo: limpeza idêntica para documentos e consultas. |
| I3 | BM25 devolve somente documentos com *score* `> 0`, ordenados por *score* decrescente e `KEY` crescente (ordem lexicográfica de *strings*: `"10" < "9"`). Empate de *score* usa igualdade exata de ponto flutuante. | Segue o protocolo. A ordem lexicográfica (e não numérica) é a literal do protocolo e vale para os demais métodos. |
| I4 | Tokens repetidos na consulta contam repetidamente, como na implementação de `rank-bm25`. | Preservar o comportamento da biblioteca escolhida, sem ajustes silenciosos. |
| I5 | O avaliador **não usa o *score* do método**; converte o ranking em *scores* estritamente decrescentes pela posição antes de chamar `ir-measures`. | `pytrec_eval` reordena documentos e desempata por identificador em ordem **decrescente**, contrariando o desempate por `KEY` crescente do protocolo. Com scores derivados da posição, a avaliação respeita exatamente o ranking gerado (teste dedicado). |
| I6 | nDCG@10 é `nDCG(dcg='log2', gains={0:0,1:1,2:3,3:7})@10`. Recall e MRR usam `R(rel=1)@10` e `RR(rel=1)@10`; as secundárias usam `rel=2`. | Mapa de ganhos explícito (`2^SCORE - 1`), sem depender do padrão linear da biblioteca. Conferido contra uma implementação independente em Python puro. |
| I7 | **`Judged@10` é calculado no projeto**, não por `ir-measures`: julgados no top-10 dividido por 10. | A biblioteca divide pelo número de documentos retornados quando o ranking tem menos de 10 itens (verifiquei: 1 julgado em 2 retornados dá 0,5). O protocolo fixa denominador 10. Para rankings com 10 itens, os dois valores são iguais (teste). |
| I8 | `Overlap@10` implementado como `\|top-10(A) ∩ top-10(B)\| / 10`, sem completar rankings curtos. | Protocolo. Ainda não é usado pelo piloto, pois não há variantes executadas. |
| I9 | Agregados por **grupo e variante**, nunca misturados; cada métrica informa N, N excluído, média e desvio-padrão amostral. Consulta sem `SCORE >= 1` sai de todos os agregados; as métricas `_rel2` também excluem consultas sem `SCORE >= 2`, com N próprio. Ranking vazio conta como 0 e registra comprimento 0. | Protocolo (não misturar agregados; mesma amostra válida) e nenhum documento artificial para completar rankings. |
| I10 | `QuerySpec` separa `query_id` (consulta executada) de `qrels_id` (referência). | Permite que as variantes futuras apontem para os qrels de G3 (ou de G2 na avaliação cruzada) sem criar julgamentos nem alterar `qrel.csv`. |
| I11 | O piloto usa as **5 menores IDs de cada grupo** (1–5, 51–55, 101–105: 15 consultas), apenas consultas **oficiais**. Regra determinística, independente de qrels e resultados. | O pedido era um conjunto pequeno para verificar o ranking. Não executo coloquial/ruído para respeitar a regra de confirmar e congelar o manifesto antes de observar rankings das variantes. |
| I12 | O corpus limpo é materializado em `data/processed/corpus_enunciado_limpo.csv` (não versionado) e seu SHA-256 canônico (`clean_corpus_sha256`) é gravado em cada execução. | Permitirá provar que Dense e Hybrid usam a mesma *string* limpa. |
| I13 | Cada execução cria `results/runs/<UTC>_<método>_<rótulo>_<6 hex>/` com `config.json`, `provenance.json`, artefatos e `run_manifest.json` (estado `completed` ou `failed`, horários, SHA-256 dos artefatos). A proveniência registra hashes dos CSVs conferidos contra `juristcu-manifest.json`, *commit* Git, **estado sujo** da árvore e versões das bibliotecas. | Protocolo: registro automático, sem anotação manual, reutilizável por Dense e Hybrid. O estado sujo é registrado, não ocultado. |
| I14 | Diagnósticos por execução: `duplicate_text_groups.csv`, `content_ties_in_rankings.csv` e `score_ties.csv`. | Saídas mínimas do protocolo (grupos duplicados e empates que alcançam os rankings). |
| I15 | Ambiente em `.venv` (ignorado pelo Git) com versões fixadas em `requirements.txt` e `requirements-lock.txt`. | Atende parcialmente a pendência de fixar versões. |
| I16 | **Escopo de "consultas originais":** executar todas as **150 consultas oficiais de `query.csv`** (`G1`, `G2` e `G3`, 50 por grupo), mantendo cada grupo estritamente separado. Além disso, o script confere automaticamente que as 50 consultas de `G3` (IDs 101–150) coincidem 100% em ID, `QRELS_PRINCIPAL_ID` e texto com as linhas `ORIGINAL_G3` de [`manifesto-consultas-experimentais-v1.csv`](../../data/manifests/manifesto-consultas-experimentais-v1.csv) (`sha256: 75635b42…`). | Atende sem ambiguidade às duas leituras possíveis de "consultas originais": (a) todas as consultas oficiais do benchmark (**Braço A — avaliação descritiva** com qrels próprios) e (b) as 50 consultas de referência `ORIGINAL_G3` do desenho de reformulações, sem misturar agregados e sem tocar nas variantes derivadas. |
| I17 | **Geração conjunta de `ranking.csv` (top-100) e `ranking_top10.csv` (top-10):** o retriever busca até profundidade 100 e o orquestrador extrai o prefixo top-10 em `ranking_top10.csv`, conferindo em tempo de execução que avaliar `ranking_top10.csv` produz exatamente os mesmos valores por consulta que avaliar `ranking.csv` no corte `@10`. | Concilia a tarefa explícita de gerar o top-10 das consultas originais com a regra metodológica do protocolo ("gerar rankings até profundidade 100 e avaliar os dez primeiros"), preservando a entrada top-100 exigida futuramente pelo RRF Hybrid. |
| I18 | **Coluna `judgment_status` nos rankings:** cada item de `ranking.csv` e `ranking_top10.csv` recebe `NAO_JULGADO` (`qrels_score` vazio), `JULGADO_IRRELEVANTE` (`SCORE = 0`) ou `JULGADO_RELEVANTE` (`SCORE >= 1`). | Torna explícita nos artefatos a separação conceitual entre documento não julgado e documento julgado irrelevante. |
| I19 | **Tabelas-resumo versionadas em `results/` e rankings fora do Git:** `bm25_consultas_originais_agregado.csv`, `bm25_consultas_originais_por_consulta.csv` (somente IDs, contagens e métricas numéricas) e `bm25_consultas_originais_resumo.json` ficam versionados em `results/`; `ranking.csv` e `ranking_top10.csv` ficam apenas em `results/runs/<run_id>/`. Os agregados passaram a incluir `median`, `min` e `max` além de `mean` e `stdev`. | Segue literalmente o protocolo ("resumos pequenos e verificáveis poderão ser versionados; rankings, índices, embeddings e demais artefatos volumosos permanecerão fora do Git") e evita redistribuir textos do corpus. |
| I20 | **Hashes dos fontes Python e salvaguarda sobre a validação humana pendente:** `provenance.json` grava `source_files_sha256` de todos os `.py` em `src/` e `scripts/`. Nenhuma das 100 variantes coloquiais/ruído nem das 4 curtas derivadas foi executada; seus textos já estavam congelados por hash (`75635b42…`) antes desta execução, e minha confirmação humana das 100 variantes permanecerá estritamente semântica, sem usar escores do BM25 em G3/G2 para selecionar ou alterar consultas. | Garante rastreabilidade criptográfica exata do código executado e protege a validade experimental contra viés de seleção pós-observação. |

### Divergência numérica registrada: grupos de `ENUNCIADO` duplicado

A auditoria de 01/12/2026 reportou 987 grupos de texto limpo duplicado, com
2.409 `KEY`s e 200 documentos dos qrels. Com a regra final implementada
(decisão I1), o código encontra **997 grupos, 2.430 `KEY`s e 202 documentos
presentes nos qrels**. A diferença vem de uma regra preliminar de limpeza da
auditoria, que substituía todas as marcações por espaço (reproduzi 987/2.409
com essa regra). Os números do código são os vigentes; a conclusão
metodológica (manter os documentos distintos e registrar empates) não muda. As
contagens de comprimento em tokens do Dense (4 documentos acima de 512)
também foram feitas com a regra preliminar e devem ser **refeitas quando o
Dense for implementado**.

## Execução do piloto

- **Execução:** `20261202T012434Z_bm25_piloto_22abf4` (data/hora em UTC; local:
  01/12/2026 22:24). Os artefatos ficam em `results/runs/`, ignorada pelo Git.
- **Escopo:** 15 consultas oficiais (5 de G1, 5 de G2, 5 de G3); 16.045
  documentos indexados; top-100 por consulta; avaliação no top-10.
- **Proveniência:** CSVs conferidos contra o manifesto (hashes iguais);
  *commit* base `c4331f9`; **árvore com alterações não commitadas** (registrado
  em `provenance.json`), portanto esta execução não é uma execução oficial
  reprodutível a partir de um *commit*. Execuções oficiais devem ocorrer após
  o *commit* do código.
- **Verificações técnicas que passaram:** alinhamento de IDs válido; 15
  rankings com 100 documentos cada; posições contíguas; *scores* não
  crescentes; desempate por `KEY`; todos os `KEY`s no corpus.
- **Diagnósticos observados:** nenhum empate de *score* na fronteira entre as
  posições 10 e 11; 0 a 2 empates adjacentes de *score* no top-10 por consulta;
  em 8 das 15 consultas, pelo menos um grupo de documentos com `ENUNCIADO`
  idêntico apareceu no ranking com 2 ou mais membros e algum deles no top-10.
  Isso confirma, na prática, a ameaça à validade já registrada.
- **Verificação do ranking:** o BM25 foi comparado com uma implementação
  independente (fórmula Okapi com piso de IDF) sobre o corpus completo para as
  consultas 1, 51 e 101 (teste automatizado), com *scores* iguais.

> [!IMPORTANT]
> As métricas por consulta e agregadas do piloto estão somente nos artefatos da
> execução. Não as reproduzo nas tabelas do TCC: são 5 consultas por grupo,
> com parâmetros e métodos ainda não congelados em manifesto completo, e
> servem apenas para testar o pipeline. **Não são resultados científicos.**

## Avaliação descritiva nas consultas originais (`20261202T014811Z_bm25_originais_ecac93`)

- **Execução:** `20261202T014811Z_bm25_originais_ecac93` (início UTC:
  `2026-12-02T01:48:11Z`; local: `01/12/2026 22:48`; duração: `4,524 s`).
- **Artefatos da execução (fora do Git):**
  `results/runs/20261202T014811Z_bm25_originais_ecac93/`, incluindo
  `ranking_top10.csv` (1.500 linhas de dados: 10 documentos para cada uma das
  150 consultas, `sha256: d8778e14…`) e `ranking.csv` (14.946 linhas de dados:
  149 consultas com 100 documentos e a consulta `43` de G1 com 46 documentos de
  *score* positivo, `sha256: c51c96a7…`).
- **Tabelas verificáveis versionadas no Git:**
  [`results/bm25_consultas_originais_agregado.csv`](../../results/bm25_consultas_originais_agregado.csv),
  [`results/bm25_consultas_originais_por_consulta.csv`](../../results/bm25_consultas_originais_por_consulta.csv)
  e [`results/bm25_consultas_originais_resumo.json`](../../results/bm25_consultas_originais_resumo.json).
- **Proveniência:** dataset `LeandroRibeiro/JurisTCU` na revisão
  `3315ff726bd0870cf857623a4c88860c9c60ec6a` (todos os hashes conferidos),
  `clean_corpus_sha256 = e8a3b917ff995012d61ccb37f18326c01977a044e30fff074fc4ca9045e977f9`
  (16.045 documentos, somente `ENUNCIADO`), manifesto experimental
  `juristcu-reformulacoes-v1` conferido (`sha256: 75635b42…`), *commit* base
  `15e5e50` com hashes SHA-256 de todos os `.py` registrados em
  `source_files_sha256` (a árvore continha os novos arquivos desta etapa ainda
  não commitados no instante da execução; após o *commit*, os mesmos hashes de
  código podem ser conferidos diretamente).

### Métricas centrais e cobertura por grupo oficial (`@10`)

Configuração de avaliação conforme protocolo v0.5: `nDCG@10` com ganho
`2^SCORE - 1` (`{0:0, 1:1, 2:3, 3:7}`) e desconto `log2`; `Recall@10` e `MRR@10`
com relevância binária `SCORE >= 1`; `Judged@10` com denominador fixo 10
(incluindo `SCORE = 0`). Nenhuma consulta precisou ser excluída (`N = 50`,
`n_excluded = 0` em cada grupo). **Os grupos nunca são misturados em uma média
única de 150 consultas.**

| Grupo | Papel metodológico | N | `nDCG@10` média (± dp) | `Recall@10` média (± dp) | `MRR@10` média (± dp) | `Judged@10` média (± dp) |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| **G3** (`ID` 101–150) | Braço A descritivo **e** âncora `ORIGINAL_G3` | 50 | **0,6428** (± 0,1625) | **0,3855** (± 0,1976) | **0,9900** (± 0,0707) | 0,4360 (± 0,2174) |
| **G2** (`ID` 51–100) | Braço A descritivo (qrels G2 próprios) | 50 | **0,6738** (± 0,1508) | **0,4004** (± 0,1871) | **0,9667** (± 0,1347) | 0,4840 (± 0,2074) |
| **G1** (`ID` 1–50) | Braço A descritivo (qrels G1 próprios) | 50 | **0,3390** (± 0,2369) | **0,2421** (± 0,1725) | **0,6024** (± 0,3973) | 0,2940 (± 0,1994) |

Métricas secundárias com limiar estrito `SCORE >= 2` (rotuladas separadamente,
`N = 50` em cada grupo):

- **G3:** `Recall@10_rel2 = 0,5127` (± 0,2241), `MRR@10_rel2 = 0,9900` (± 0,0707).
- **G2:** `Recall@10_rel2 = 0,5927` (± 0,2222), `MRR@10_rel2 = 0,9667` (± 0,1347).
- **G1:** `Recall@10_rel2 = 0,3211` (± 0,2656), `MRR@10_rel2 = 0,5924` (± 0,4061).

### Diagnósticos estruturais e limites de interpretação

- **Cobertura incompleta dos qrels no top-10:** em média, 56,4% do top-10 em G3
  (`Judged@10 = 0,4360`), 51,6% em G2 (`0,4840`) e 70,6% em G1 (`0,2940`)
  correspondem a documentos **não julgados** (`NAO_JULGADO`), que recebem ganho
  operacional zero na avaliação principal sem serem comprovadamente
  irrelevantes. Em G3, 49 de 50 consultas posicionam um documento relevante na
  1ª posição (`MRR@10 = 0,9900`), consistente com o fato descrito no artigo de
  que as perguntas sintéticas partiram de documentos do próprio corpus.
- **Empates de conteúdo e de *score*:** nenhuma das 150 consultas retornou menos
  de 10 documentos. Em **73 das 150 consultas** (23 em G1, 22 em G2, 28 em G3),
  ao menos um grupo de documentos com `ENUNCIADO` limpo idêntico teve 2+ membros
  no ranking alcançando o top-10. Houve empate exato de *score* na fronteira
  entre as posições 10 e 11 em **14 consultas** (`10, 14, 17, 19, 22, 27, 42,
  43` em G1; `63, 65, 86` em G2; `127, 140, 147` em G3), resolvido por `KEY`
  lexicográfica.
- **Proibição de inferência causal G2 vs. G3 nesta tabela:** a diferença entre
  G2 (`nDCG@10 = 0,6738`) e G3 (`nDCG@10 = 0,6428`) acima usa **qrels distintos**
  para cada grupo (corresponde a `D − A` no protocolo v0.5, além de incluir os 4
  pares G2 classificados como duvidosos na revisão humana). Ela **não** mede o
  impacto isolado da reformulação de consulta.
- **Comparação com Fernandes et al. (2026):** contextual, não reprodução exata,
  porque indexo somente `ENUNCIADO` (excluindo `EXCERTO` para manter a mesma
  entrada textual do futuro Dense).
- **Amostra de G3 no Braço B futuro:** os valores por consulta de `G3`
  (`101–150`) já são os valores `M_G3` de referência para o BM25; caso alguma
  necessidade venha a ser excluída na confirmação humana pendente das 100
  variantes coloquiais/ruído, `M_G3` será reagregado sobre o `N` efetivo final.

### Síntese pronta para o texto do TCC I (primeira tabela e parágrafo de interpretação)

A subseção abaixo consolida, em formato pronto para incorporação ao texto de TCC
I, a primeira tabela de métricas verificáveis e o parágrafo único de
interpretação:

| Grupo oficial (`query.csv`) | Papel no protocolo | N | `nDCG@10` média (± dp) | `Recall@10` média (± dp) | `MRR@10` média (± dp) | `Judged@10` média (± dp) |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| **G1** (`ID` 1–50, palavras-chave reais) | Braço A — descritivo (qrels G1) | 50 | 0,3390 (± 0,2369) | 0,2421 (± 0,1725) | 0,6024 (± 0,3973) | 0,2940 (± 0,1994) |
| **G2** (`ID` 51–100, palavras-chave sintéticas) | Braço A — descritivo (qrels G2) | 50 | 0,6738 (± 0,1508) | 0,4004 (± 0,1871) | 0,9667 (± 0,1347) | 0,4840 (± 0,2074) |
| **G3** (`ID` 101–150, perguntas completas) | Braço A **e** âncora `ORIGINAL_G3` (qrels G3) | 50 | 0,6428 (± 0,1625) | 0,3855 (± 0,1976) | 0,9900 (± 0,0707) | 0,4360 (± 0,2174) |

*Nota:* Execução `20261202T014811Z_bm25_originais_ecac93` (`BM25Okapi`,
`k1 = 1,2`, `b = 0,75`, `epsilon = 0,25`, indexando exclusivamente `ENUNCIADO`
limpo em `16.045` documentos; `0` consultas excluídas). `nDCG@10` calculado com
ganho `2^SCORE - 1` e desconto `log2`; `Recall@10` e `MRR@10` com limiar binário
`SCORE >= 1`; `Judged@10` mede a fração de documentos julgados no top-10
(incluindo `SCORE = 0`), com denominador fixo `10`.

> Na avaliação descritiva das consultas originais sob seus respectivos
> julgamentos oficiais de relevância, o baseline BM25 indexado sobre `ENUNCIADO`
> apresenta desempenho substancialmente superior nos grupos sintéticos `G2`
> (`nDCG@10 = 0,6738`; `MRR@10 = 0,9667`) e `G3` (`nDCG@10 = 0,6428`;
> `MRR@10 = 0,9900`, posicionando um documento relevante no topo em 49 das 50
> consultas) em relação às consultas reais curtas de `G1` (`nDCG@10 = 0,3390`;
> `MRR@10 = 0,6024`), reproduzindo o padrão estrutural relatado por Fernandes et
> al. (2026), embora com magnitudes superiores às do baseline lexical publicado
> (`nDCG@10` de `0,275`, `0,511` e `0,533`), pois o artigo indexou
> `ENUNCIADO + EXCERTO` — diluindo enunciados médios de 47 palavras em excertos
> de 660 palavras — enquanto meu protocolo restringe a indexação ao `ENUNCIADO`,
> que corresponde tanto ao campo utilizado pelos modelos densos quanto ao único
> texto avaliado na construção dos qrels. Observa-se, contudo, que a cobertura
> média de julgamentos no top-10 é limitada (`Judged@10` entre `0,2940` em `G1`
> e `0,4840` em `G2`, sendo `0,4360` em `G3`), de modo que mais da metade dos
> documentos recuperados nas dez primeiras posições não possui julgamento e
> recebe ganho operacional zero sem poder ser tratada como comprovadamente
> irrelevante, o que também restringe os valores observados de `Recall@10`
> (`0,2421` a `0,4004` sobre os relevantes conhecidos). Por fim, como `G2` e
> `G3` possuem conjuntos distintos de documentos julgados nesta etapa
> descritiva, a diferença numérica entre suas médias (`0,6738` contra `0,6428`
> em `nDCG@10`, influenciada também pela permanência de termos interrogativos
> sem remoção de *stopwords* nas perguntas longas de `G3`) não representa o
> impacto isolado da reformulação de consultas; o grupo `G3` estabelece aqui a
> âncora `ORIGINAL_G3` para as futuras comparações pareadas sob gabarito fixo
> com Dense, Hybrid e as variantes semanticamente validadas.

## Conferência com o artigo original (Fernandes et al., 2026)

Conferi diretamente o texto publicado na Springer (*Language Resources and
Evaluation*, v. 60, artigo 23, 2026, DOI `10.1007/s10579-025-09881-w`, Seções 3,
4.1, 4.1.1, 4.1.2, 4.1.3 e 4.2, Tabelas 3–7 e Apêndice A, Figuras 7–8; também
cotejado com `arXiv:2503.08379v2`, cujas Tabelas 5–7 apresentam os mesmos
valores).

### 1. Diagnóstico de comparabilidade

As configurações de BM25 do artigo e deste TCC **não são diretamente
comparáveis em valores numéricos absolutos**: embora compartilhem o mesmo
corpus (`16.045` documentos), as mesmas `150` consultas oficiais separadas em
`G1`, `G2` e `G3`, os mesmos `2.250` julgamentos de relevância, os parâmetros
`k1 = 1,2` e `b = 0,75`, o corte `@10` e o limiar binário `SCORE >= 1`
(*"documents with a score different from 0 were considered relevant to some
degree"*, Seção 4.2, p. 12), **o artigo indexa `ENUNCIADO + EXCERTO` nos
experimentos lexicais** (Seção 4.1.1, p. 11), enquanto **meu protocolo indexa
exclusivamente `ENUNCIADO`** para manter a mesma entrada textual entre BM25,
Dense e Hybrid. Além disso, o artigo não detalha a biblioteca/*engine*, a
fórmula exata de IDF, o analisador textual (*stopwords*, *stemming*, limpeza de
HTML) nem a função de ganho do `nDCG@10`.

Portanto, a conferência deve ser feita em dois níveis:

- **comparação qualitativa de padrões** entre grupos e métricas (onde há
  alinhamento estrutural); e
- **comparação contextual de magnitudes**, explicando tecnicamente por que a
  mudança de `ENUNCIADO + EXCERTO` para `ENUNCIADO` desloca sistematicamente os
  valores para cima.

### 2. Diferenças de indexação, pré-processamento, parâmetros e avaliação

| Dimensão | Fernandes et al. (2026) — `BM25 (baseline)` | Meu TCC — `BM25` (`20261202T014811Z_bm25_originais_ecac93`) | Impacto na comparabilidade |
| --- | --- | --- | --- |
| **Corpus e consultas** | `16.045` documentos; `150` consultas (`G1`, `G2`, `G3`, `50` cada); `2.250` qrels (`15` por consulta) | Idênticos (`3315ff72…`, hashes conferidos) | Totalmente alinhado |
| **Campos indexados no BM25** | `ENUNCIADO` (`SUMMARY`, média `47` palavras / `306` caracteres) **+** `EXCERTO` (`EXCERPT`, média `660` palavras / `4.387` caracteres) — Seções 3.2 e 4.1.1 | Somente `ENUNCIADO` (`EXCERTO` excluído) | **Diferença estrutural principal:** `EXCERTO` é ~`14×` mais longo que `ENUNCIADO` e altera distribuição de termos e normalização de comprimento |
| **Campos nos modelos densos** | Somente `ENUNCIADO` (`SUMMARY`, Seção 4.1.2, p. 12) | Somente `ENUNCIADO` (planejado para Dense e Hybrid) | Meu TCC elimina a assimetria de campos entre lexical e denso existente no artigo |
| **Campo usado para gerar G2/G3 e julgar qrels** | Somente `{ENUNCIADO}` nos *prompts* de geração de perguntas (Fig. 7) e de avaliação de relevância `0–3` pelo GPT-4 (Fig. 8, p. 20) | Avaliação contra os mesmos `qrel.csv` oficiais | Indexar só `ENUNCIADO` alinha o documento indexado exatamente ao texto avaliado pelo juiz de relevância |
| **Motor / biblioteca BM25** | *"standard BM25 implementation"* (Seção 4.1); nota de rodapé 8 e Ref. `Labs (2023)` citam documentação do Elasticsearch, mas a biblioteca exata e o modo de combinação dos dois campos não são explicitados | Python `rank-bm25` `0.2.2` (`BM25Okapi`) sobre *string* única por `KEY` | Possível diferença na variante de IDF (Lucene `ln(1 + (N-n+0.5)/(n+0.5))` vs. Okapi com piso) e na combinação de campos |
| **Parâmetros BM25** | `k1 = 1,2` e `b = 0,75` (Seção 4.1.3, p. 12); piso de IDF e tratamento de termos repetidos na consulta não informados | `k1 = 1,2`, `b = 0,75` e `epsilon = 0,25` (piso de IDF do `rank-bm25`); termos repetidos na consulta somam contribuição | `k1` e `b` iguais; `epsilon = 0,25` é específico de `rank-bm25` |
| **Pré-processamento e analisador** | Não especificado no artigo (remoção de HTML, tokenização, *stopwords* e *stemming* em português não são descritos) | `html.parser` (`bloco -> espaço`, `inline -> vazio`), entidades interpretadas, Unicode NFC, regex `\w+` em minúsculas, **sem** *stopwords* e **sem** *stemming*, preservando acentos, números e siglas | Analisadores padrão de motores de busca (ex.: analisador `brazilian` do Lucene) removem *stopwords* e aplicam *stemming*, o que afeta sobretudo perguntas longas (`G3`) |
| **Desempate e profundidade** | Avaliação em `@10`; regra de desempate não informada | Ranking top-100 e `ranking_top10.csv` com desempate determinístico por `KEY` lexicográfica crescente | Afeta apenas casos com empate na fronteira `10/11` (`14` consultas na minha execução) |
| **Métricas e escala reportada** | `P@10`, `R@10`, `MRR@10` e `nDCG@10` em `%` (`0–100`), separados por `G1`, `G2`, `G3` (Tabelas 5–7) | `nDCG@10`, `Recall@10` e `MRR@10` como centrais + `Judged@10` diagnóstico e secundárias `SCORE >= 2`, em proporção (`0–1`), separados por `G1`, `G2`, `G3` | Mesmas três métricas centrais (basta multiplicar por `100` para comparar na escala percentual) |
| **Limiar binário e ganho do `nDCG@10`** | Relevante quando `SCORE != 0` (`SCORE >= 1`, Seção 4.2, p. 12); formulação exata do ganho de `nDCG@10` (linear vs. `2^SCORE - 1`) não explicitada | Binário principal `SCORE >= 1` (secundário `SCORE >= 2`); `nDCG@10` explícito com ganho `2^SCORE - 1` (`{0:0, 1:1, 2:3, 3:7}`) e desconto `log2` | Limiar binário idêntico em `R@10` e `MRR@10`; ganho do `nDCG@10` verificado abaixo nas duas variantes |

### 3. Confronto numérico contextual (`G1`, `G2` e `G3`)

Na tabela abaixo, expresso os valores do meu BM25 também em escala percentual
(`100 × média`) apenas para facilitar a leitura lado a lado com as Tabelas 5, 6
e 7 de Fernandes et al. (2026). Como verificação auxiliar sobre o mesmo
`ranking_top10.csv` já gravado (sem alterar o protocolo do TCC), informo entre
colchetes `P@10` (`SCORE >= 1`) e o `nDCG@10` com ganho linear (`SCORE`), para
isolar qualquer efeito de escala ou de definição de ganho.

| Grupo | Configuração | Campo indexado | `P@10` (%) | `Recall@10` / `R@10` (%) | `MRR@10` (%) | `nDCG@10` (%) |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| **G1** | Artigo — `BM25 (baseline)` (Tabela 5) | `ENUNCIADO + EXCERTO` | 23,8 | 19,7 | 53,9 | 27,5 |
| **G1** | Artigo — `BERT.pt.large.legal` / `OpenAI.large` (Tabela 5) | `ENUNCIADO` | 20,2 / 40,8 | 16,3 / 33,2 | 42,4 / 75,4 | 22,6 / 47,3 |
| **G1** | **Meu TCC — `BM25`** (`ecac93`) | `ENUNCIADO` | *[29,4]* | **24,2** (`0,2421`) | **60,2** (`0,6024`) | **33,9** (`0,3390`) *[linear: 33,8]* |
| **G2** | Artigo — `BM25 (baseline)` (Tabela 6) | `ENUNCIADO + EXCERTO` | 37,8 | 31,8 | 86,7 | 51,1 |
| **G2** | Artigo — `BERT.pt.large.legal` / `OpenAI.large` (Tabela 6) | `ENUNCIADO` | 30,2 / 49,2 | 24,8 / 40,8 | 71,3 / 89,2 | 38,5 / 61,8 |
| **G2** | **Meu TCC — `BM25`** (`ecac93`) | `ENUNCIADO` | *[48,2]* | **40,0** (`0,4004`) | **96,7** (`0,9667`) | **67,4** (`0,6738`) *[linear: 63,2]* |
| **G3** | Artigo — `BM25 (baseline)` (Tabela 7) | `ENUNCIADO + EXCERTO` | 38,8 | 34,5 | 91,8 | 53,3 |
| **G3** | Artigo — `BERT.pt.large.legal` / `OpenAI.small` (Tabela 7) | `ENUNCIADO` | 34,8 / 48,2 | 30,7 / 42,5 | 86,8 / 91,7 | 46,0 / 60,9 |
| **G3** | **Meu TCC — `BM25`** (`ecac93`) | `ENUNCIADO` | *[43,4]* | **38,6** (`0,3855`) | **99,0** (`0,9900`) | **64,3** (`0,6428`) *[linear: 59,6]* |

### 4. Interpretação técnica das convergências e divergências

1. **Convergência dos padrões estruturais entre grupos:** tanto no artigo quanto
   na minha execução, há um salto expressivo de desempenho de `G1` (consultas
   reais curtas de *log*, média de `3,5` palavras) para `G2` e `G3` (consultas
   sintéticas derivadas diretamente dos enunciados mais acessados), e o
   `MRR@10` atinge patamares muito altos nas consultas sintéticas, respeitando a
   mesma ordenação `G3 > G2 > G1` (`91,8% > 86,7% > 53,9%` no artigo;
   `99,0% > 96,7% > 60,2%` no meu BM25).
2. **A diferença de magnitude não é artefato da fórmula de `nDCG@10`:** mesmo
   usando `R@10`, `MRR@10` e `P@10` — que dependem apenas do limiar binário
   comum `SCORE >= 1` — ou recalculando `nDCG@10` com ganho linear (`33,8%`,
   `63,2%` e `59,6%`), o BM25 sobre `ENUNCIADO` permanece acima do `BM25
   (baseline)` do artigo (`27,5%`, `51,1%` e `53,3%`) nos três grupos.
3. **Explicação documental para o ganho de indexar apenas `ENUNCIADO`:** a
   leitura conjunta das Seções 3.2–3.4 e das Figuras 7 e 8 do artigo mostra que
   (a) as consultas `G2` e `G3` foram geradas exclusivamente a partir de
   `{ENUNCIADO}` e (b) os julgamentos de relevância dos qrels (`0` a `3`) foram
   atribuídos pelo GPT-4 (e revisados pelo especialista) avaliando apenas o par
   `{QUERY}` e `{ENUNCIADO}`, sem exibir `EXCERTO`. Quando `EXCERTO` (média de
   `660` palavras) é indexado junto com `ENUNCIADO` (média de `47` palavras) no
   BM25 do artigo, o texto conciso da tese jurídica é diluído em um trecho `14×`
   maior com fatos processuais e termos acessórios que competem no ranking e na
   normalização de comprimento (`b = 0,75`). Esse achado reforça tecnicamente
   minha decisão metodológica prévia de usar somente `ENUNCIADO` em BM25, Dense
   e Hybrid: além de evitar truncamento massivo no Dense (`78,34%`), evita uma
   desvantagem artificial do BM25 frente aos métodos densos (que já usavam só
   `ENUNCIADO` no próprio artigo).
4. **Relação entre `G2` e `G3` em `nDCG@10` e `R@10`:** no artigo (`ENUNCIADO +
   EXCERTO`), `G3` supera ligeiramente `G2` (`nDCG@10` de `53,3%` vs. `51,1%`);
   no meu BM25 (`ENUNCIADO` sem remoção de *stopwords* nem *stemming*), `G2`
   fica acima de `G3` em `nDCG@10` (`67,4%` vs. `64,3%`) e `R@10` (`40,0%` vs.
   `38,6%`), embora `G3` lidere em `MRR@10` (`99,0%` vs. `96,7%`). Dois fatores
   observáveis explicam esse comportamento sem inferência causal indevida: (i)
   sem remoção de *stopwords*, perguntas completas de `16,5` palavras em `G3`
   incluem termos interrogativos e funcionais (*"Qual é"*, *"É possível"*,
   *"Quais são"*) que somam peso lexical sobre enunciados curtos (`47`
   palavras), enquanto `G2` concentra apenas `6,5` palavras-chave essenciais; e
   (ii) `G2` e `G3` possuem pools de qrels distintos (`Judged@10` de `48,4%` em
   `G2` contra `43,6%` em `G3`). A comparação controlada entre formulação curta
   e pergunta completa sob o **mesmo** gabarito de relevância caberá aos Braços
   B e C do protocolo.
5. **Relação entre `P@10` e `Judged@10`:** na minha execução, `P@10` (`29,4%`,
   `48,2%`, `43,4%`) praticamente coincide com `Judged@10` (`29,4%`, `48,4%`,
   `43,6%`). A Seção 3.4 do artigo explica por quê: cada consulta teve apenas
   `15` documentos julgados (`10` vindos do topo do reranqueador `mt5-3B` — em
   sua maioria positivos — e `5` sorteados do top-1000 do BM25). Assim, quase
   todo documento julgado que alcança o top-10 tem `SCORE >= 1`, enquanto mais
   da metade das posições do top-10 é ocupada por documentos **não julgados** —
   confirmando a importância de reportar `Judged@10` e a sensibilidade com
   `SCORE >= 2` (já que `SCORE = 1` na Figura 8 significa *"relacionado - o
   enunciado apenas está no tópico da pergunta"*).
6. **Manutenção estrita do protocolo:** em conformidade com a Regra 1 de
   validade experimental, **nenhum parâmetro, campo ou pré-processamento do meu
   protocolo foi alterado** após essa conferência com o artigo.

## Limitações e pendências

- Confirmação humana das 100 variantes coloquiais/ruído e liberação do manifesto
  para comparação pareada permanecem **pendentes**.
- Avaliação cruzada G2/G3 (Braço C, 46 pares oficiais validados), matriz 2 × 2,
  contrastes, interação, avaliação condensada aos julgados, deltas pareados e
  *bootstrap* continuam **não implementados**.
- `Judged@10` já é calculado e reportado; `Overlap@10` já está implementado e
  testado, mas só será gravado nas execuções comparativas entre variantes.
- Dense, Hybrid e a análise pareada das reformulações seguem pendentes.
