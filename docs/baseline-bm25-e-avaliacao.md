# Baseline BM25 e pipeline de avaliação — implementação e verificação

**Data:** 01/12/2026 (horário local).

**Status:** implementação e verificação técnica concluídas. A execução do piloto
descrito abaixo é uma **verificação técnica da implementação**, não um
experimento científico: não há resultado científico deste TCC.

Este documento separa, conforme as diretrizes do projeto, **decisão
metodológica** (já registrada no [protocolo](protocolo-experimental.md)),
**implementação** (código e testes), **execução** (piloto) e **resultado
científico** (inexistente até aqui). As decisões de engenharia que tomei nesta
etapa, por não estarem definidas no protocolo, estão na seção
[Decisões de implementação](#decisões-de-implementação).

## O que foi implementado

| Componente | Arquivo | Função |
| --- | --- | --- |
| Limpeza compartilhada | [`text_processing.py`](../src/robustez_recuperacao/text_processing.py) | HTML, entidades, NFC, espaços; tokenização `\w+` em minúsculas |
| Corpus | [`corpus.py`](../src/robustez_recuperacao/corpus.py) | Carga de `doc.csv` (`KEY` + `ENUNCIADO` limpo), impressão digital do corpus, grupos duplicados |
| BM25 | [`bm25_retriever.py`](../src/robustez_recuperacao/bm25_retriever.py) | `BM25Okapi` (`k1=1.2`, `b=0.75`, `epsilon=0.25`), top-100, desempate por `KEY` |
| Consultas e qrels | [`qrels.py`](../src/robustez_recuperacao/qrels.py) | Carga, `QuerySpec`, seleção do piloto e **verificação de alinhamento de IDs** |
| Avaliação | [`evaluation.py`](../src/robustez_recuperacao/evaluation.py) | Métricas com `ir-measures`, `Judged@10`, `Overlap@10`, agregação, validação de rankings |
| Diagnósticos | [`diagnostics.py`](../src/robustez_recuperacao/diagnostics.py) | Grupos de `ENUNCIADO` duplicado e empates que alcançam os rankings |
| Registrador | [`run_registry.py`](../src/robustez_recuperacao/run_registry.py) | Pasta única por execução em `results/runs/`, proveniência e hashes |
| Piloto | [`run_bm25_pilot.py`](../scripts/run_bm25_pilot.py) | Orquestra tudo em um comando |

Testes: `tests/test_text_processing.py`, `test_corpus.py`, `test_bm25_retriever.py`,
`test_qrels.py`, `test_evaluation.py` e `test_run_registry_and_diagnostics.py`.

## Como reproduzir

```text
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m pytest -q
.venv\Scripts\python scripts\run_bm25_pilot.py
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
[`decisoes.md`](decisoes.md).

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

## Limitações e pendências

- Avaliação cruzada G2/G3, matriz 2 × 2, contrastes, interação, avaliação
  condensada aos julgados, deltas pareados e *bootstrap* continuam **não
  implementados** (dependem do manifesto das variantes congelado).
- `Judged@10` e `Overlap@10` já têm funções testadas, mas `Overlap@10` ainda
  não é gravado por nenhuma execução; o item "avaliação cruzada, Judged@10 e
  Overlap@10" permanece **parcialmente** pendente.
- A avaliação descritiva completa (150 consultas oficiais) **ainda não foi
  executada**.
- O BM25 deste TCC (apenas `ENUNCIADO`) não reproduz exatamente o BM25 do
  artigo do JurisTCU (que também indexa `EXCERTO`).
- Dense, Hybrid, bootstrap e a análise pareada seguem pendentes.
