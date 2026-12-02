# Registro de decisões

Este documento separa decisões de direcionamento, minhas escolhas
metodológicas, propostas ainda abertas, pendências e resultados efetivamente
obtidos. Aprovação do tema, implementação de código, execução experimental e
resultado científico são estados distintos.

## Reunião com Loula — 06/11/2026

### Direcionamento aprovado

- Loula aprovou a mudança do meu tema para uma pesquisa experimental em
  Recuperação de Informação.
- Loula confirmou o foco em recuperação de documentos jurídicos, com o
  JurisTCU em português brasileiro como benchmark inicial.
- Loula indicou combinar duas contribuições: o benchmark e os resultados de
  referência de Fernandes et al. (2026), e o desenho de variações de consultas
  de Penha, Câmara e Hauff (2022).
- Loula recomendou que título, pergunta e objetivo enfatizem os resultados da
  recuperação e os efeitos das reformulações.
- A caracterização ativa da pesquisa deixou de usar “robustez”. Esse termo fica
  preservado apenas no histórico e no título original de Penha, Câmara e Hauff.

Minha formulação de referência, consolidada a partir dessas recomendações, é:

- **Título:** Impacto de reformulações de consultas nos resultados da
  recuperação de documentos jurídicos em português brasileiro.
- **Pergunta:** Como reformulações que preservam o significado das consultas
  afetam os resultados da recuperação de documentos jurídicos em português
  brasileiro?
- **Objetivo geral:** Analisar os efeitos de diferentes reformulações
  semanticamente equivalentes de consultas sobre os resultados da recuperação
  de documentos jurídicos em português brasileiro, comparando o desempenho de
  estratégias lexicais, densas e híbridas utilizando o benchmark JurisTCU.

Essa aprovação cobre a mudança de tema e o direcionamento científico. Ela não
significa que Loula aprovou individualmente a redação exata do título, cada
parâmetro, modelo ou decisão técnica. A formalização administrativa da mudança
de tema já foi concluída e enviada ao coordenador (registrado em 02/12/2026).

### Orientação científica e autonomia

Loula acompanha e aconselha o trabalho, mantendo suas responsabilidades
acadêmicas de orientação. Tenho autonomia para tomar decisões experimentais e
documentá-las sem exigir nova consulta a Loula para cada detalhe. As decisões
técnicas registradas permanecem vigentes até que eu as altere explicitamente e
justifique a mudança.

### Articulação dos dois trabalhos principais

Minha proposta é adaptar ao JurisTCU o desenho de Penha, Câmara e Hauff para
variações que preservam a necessidade informacional. Aplicarei consultas
originais e reformuladas às mesmas estratégias, calcularei diferenças pareadas
e compararei o comportamento de BM25, Dense e Hybrid.

A adaptação não implica reprodução direta dos números publicados. Idioma,
domínio, modelos, estratégias, métricas e julgamentos de relevância são
distintos. Também devo separar expansão documental — estudada no artigo do
JurisTCU — de reformulação de consultas — meu objeto de análise.

### Observação de Loula sobre vocabulário e representação

Loula relatou uma pesquisa antiga que orientou com sinônimos e WordNet. Segundo
o relato, algumas substituições geravam termos sem representação no vocabulário
do modelo da época, e essa limitação tecnológica prejudicou o estudo. Ainda não
identifiquei bibliograficamente esse trabalho com segurança; portanto, registro
o episódio como observação de Loula, não como resultado científico publicado.

Para analisar a relevância atual dessa preocupação, preciso distinguir:

1. termo ausente do vocabulário fechado de um modelo;
2. termo ausente do corpus indexado, com prejuízo à correspondência lexical;
3. termo representável, mas semanticamente interpretado de forma inadequada.

Tokenização por subpalavras e abordagens como fastText reduzem certos problemas
de ausência de representação, mas não garantem preservação do significado
jurídico. WordNet não passa a ser ferramenta obrigatória; sua eventual adoção
exige decisão metodológica posterior.

### Levantamentos bibliográficos indicados

Loula encaminhou duas pesquisas no Google Scholar sobre recuperação documental
com embeddings e representações vetoriais em português. Registrei-as como
trilhas de levantamento, e não como referências científicas, em
[`../bibliografia/referencias.md`](../bibliografia/referencias.md).

## Minhas decisões metodológicas atuais

Estas escolhas vieram do protocolo v0.2 de 03/11/2026, atualizado em
06/11/2026, consolidado quanto ao pareamento e qrels no v0.4 e atualizado com
o protocolo de variantes no v0.5, ambos em 01/12/2026:

| Aspecto | Minha decisão |
| --- | --- |
| Consulta de referência | G3 — pergunta completa |
| Pareamento G2/G3 | Candidato `ID_G3 = ID_G2 + 50`; revisão humana concluída: 46 G2 oficiais aceitas e quatro mantidas como duvidosas |
| Qrels principais | Qrels de G3 fixos para todas as variantes validadas da necessidade |
| Qrels de sensibilidade | Avaliação cruzada com G2/G3 fixos nos 46 pares oficiais aceitos; não misturar agregados |
| Documento de origem | Origem comum pretendida sustentada pelo artigo; KEY não verificável; não condicionar experimento à obtenção da tabela dos autores |
| Pares não validados | Usar as quatro formas curtas derivadas de G3 já validadas, com IDs próprios; excluir do principal completo se alguma das demais variantes não for validada |
| Variante coloquial | Uma paráfrase derivada de cada G3, em registro cotidiano, sem omitir intenção, entidades, condições, exceções, escopo ou polaridade |
| Ruído ortográfico | Uma única perturbação em um token de cada G3; deleção, transposição adjacente, remoção de diacrítico ou duplicação; preservar números, siglas, negações e referências legais |
| Revisão das 100 variantes | Confirmei a equivalência das 100 variantes em 02/12/2026 e liberei o snapshot `v2` para comparação |
| Novos julgamentos | Fora do escopo principal; preservar qrels originais sem fusão de notas |
| Estabilidade | Overlap@10 complementar, sem substituir efetividade |
| Unidade e identificador | Um registro de `doc.csv`, identificado por `KEY`, sem *chunking* |
| Texto indexado | Somente `ENUNCIADO` no experimento principal; excluir `EXCERTO` |
| Relevância documental | Avaliar `DOC_ID` dos qrels contra `KEY`; não criar relevância por trecho |
| Pré-processamento | Remover HTML, interpretar entidades, normalizar Unicode NFC e espaços; preservar acentos, números, siglas e negações; sem correção ortográfica |
| Profundidades | Gerar rankings top-100 e avaliar top-10 |
| BM25 | `rank-bm25/BM25Okapi`; `k1=1.2`, `b=0.75`, `epsilon=0.25`; `\w+` Unicode em minúsculas; sem *stopwords* ou *stemming* |
| Dense | `intfloat/multilingual-e5-base` com `sentence-transformers`; prefixos `query:`/`passage:`, L2, cosseno, Float32, busca exata e sem *fine-tuning* |
| Revisão inicial do Dense | `d128750597153bb5987e10b1c3493a34e5a4502a` |
| Hybrid | RRF com `k=60`, top-100 de cada método, pesos iguais e ausência com contribuição zero |
| Empates | Resolver por `KEY` em ordem lexicográfica |
| Relevância binária | `SCORE >= 1`; análise secundária com `SCORE >= 2` |
| nDCG@10 | Ganho exponencial `2^SCORE - 1`, com desconto logarítmico |
| Recall@10 e MRR@10 | Limiar binário de relevância igual a 1 |
| Não julgados | Ganho zero na avaliação principal, sem equipará-los conceitualmente a irrelevantes; reportar `Judged@10` e análise complementar restrita aos julgados |
| Consultas sem positivos | Excluir das médias das métricas indefinidas, documentar e manter a mesma amostra entre métodos e variantes |
| Comparação pareada | Diferença absoluta contra G3 como indicador principal; variação relativa secundária somente para referência positiva |
| Incerteza | Bootstrap pareado de 95%, 10.000 reamostragens por necessidade e semente `42`; intervalo percentil (2,5% e 97,5%) |
| Métrica prioritária | nDCG@10, mantendo Recall@10 e MRR@10 como métricas centrais |

A seleção dos qrels fixos de G3 está definida metodologicamente em 01/12/2026.
Minha revisão semântica humana da etapa curta foi concluída antes da observação
de resultados: 46 G2 oficiais foram aceitas e quatro formas curtas derivadas de
G3 foram validadas para substituir as G2 mantidas como duvidosas. Resultados
com qrels próprios distintos não serão interpretados como efeito causado apenas
pela reformulação. O [protocolo v0.5](protocolo-experimental.md) especifica a
matriz cruzada 2 × 2, os contrastes e a interação, a avaliação descritiva
separada, a cobertura e a análise condensada.

### Geração e revisão assistida das variantes — 01/12/2026

Gerei 50 variantes coloquiais e 50 com ruído ortográfico a partir das consultas
G3, sem observar resultados de recuperação. Para as coloquiais, mantive os seis
critérios usados na revisão dos pares: intenção, entidades, condições,
exceções, escopo e polaridade. Para o ruído, decidi alterar exatamente um token
por consulta, mantendo todo o restante idêntico a G3. Essa intensidade única
isola melhor a perturbação e reduz o risco de mudar a necessidade, embora não
represente a frequência natural de erros de usuários.

Usei o Codex baseado em GPT-5. O identificador exato da revisão do modelo e os
parâmetros de amostragem não foram expostos pela interface; não configurei
semente. Registrei essas ausências em vez de inventar metadados. O procedimento,
as instruções e as contagens estão em
[`../dados-e-consultas/variantes-consultas.md`](../dados-e-consultas/variantes-consultas.md), e os textos e checklists em
[`data/validation/variantes-coloquiais-ruido-validacao-assistida.csv`](../../data/validation/variantes-coloquiais-ruido-validacao-assistida.csv).

As 100 variantes foram classificadas como equivalentes em revisão assistida.
Também implementei uma verificação que exige 50 registros de cada tipo, IDs
únicos, alinhamento com G3 e alteração de exatamente um token em cada variante
ortográfica. Não apresento essa etapa como validação humana: o mesmo sistema
auxiliou a geração e a revisão. O snapshot `juristcu-reformulacoes-v1`
preserva por hash os textos submetidos à minha confirmação posterior.

### Congelamento verificável do conjunto experimental — 02/12/2026

**Status:** arquivei o snapshot `v1` como registro anterior à minha
confirmação humana. A versão liberada é a `v2`.

Fixei em [`conjunto-experimental-v1.json`](../../data/manifests/conjunto-experimental-v1.json)
a revisão `3315ff726bd0870cf857623a4c88860c9c60ec6a` do JurisTCU, hashes e tamanhos
dos CSVs brutos, unidade documental por `KEY`, uso exclusivo de `ENUNCIADO`,
ausência de *chunking*, 150 consultas oficiais, 2.250 qrels e o manifesto de
200 formulações. O `freeze_id` é `juristcu-reformulacoes-v1`; não o
sobrescreverei. Mudanças exigirão uma nova versão.

Implementei `python scripts/freeze_experimental_set.py --check`, que confere
hashes, contagens, unicidade e alinhamento de IDs, textos oficiais, variantes e
referências de qrels. A verificação passou em 02/12/2026, assim como os testes
automatizados. O comando confirma integridade e rastreabilidade, não validade
semântica humana nem resultado científico. O registro completo está em
[`../dados-e-consultas/congelamento-conjunto-experimental.md`](../dados-e-consultas/congelamento-conjunto-experimental.md).

### Evidência de pareamento registrada em 01/12/2026

Concluí uma triagem semântica assistida dos 50 pares candidatos. Ela classificou
37 pares como `EQUIVALENTE`, 13 como `DUVIDOSO` e nenhum como
`NAO_EQUIVALENTE`. Em seguida, revisei humanamente os 50 pares: classifiquei 46
como equivalentes e mantive quatro como duvidosos. Houve concordância em 41/50
casos (82%); esse valor não representa concordância entre especialistas
independentes. As justificativas e os limites da revisão estão no
[histórico de validação e qrels](../historico/historico-validacao-e-qrels.md), e os registros
humanos permanecem separados da triagem assistida.

O procedimento publicado por Fernandes et al. (2026) sustenta que as versões
G2 e G3 de cada necessidade vieram da mesma pergunta refinada e do mesmo
`ENUNCIADO`. Os CSVs distribuídos, porém, não fornecem a ligação de cada
consulta ao `KEY` do documento de origem. Portanto, ainda não tratei a igualdade
do identificador documental como verificada par a par.

A comparação dos qrels confirmou 15 julgamentos por consulta e encontrou, por
par, de 2 a 11 documentos compartilhados, com média 5,98. Dos 299 julgamentos
compartilhados, 218 mantêm a mesma nota e 81 têm notas diferentes. Nenhum par
tem o mesmo conjunto completo de documentos julgados ou os mesmos qrels. Essas
diferenças não serão interpretadas como irrelevância dos documentos ausentes.

Decidi não condicionar a análise à tabela `consulta -> KEY` nem realizar
novos julgamentos jurídicos no escopo principal. Para os quatro pares mantidos
como duvidosos, criei e validei uma variante curta de G3 com ID próprio,
preservando G2 e seus qrels. A etapa curta tem 50 necessidades elegíveis; a
sensibilidade com qrels G2 fica restrita aos 46 pares oficiais aceitos, e o
subconjunto concordante contém 37 pares. Somente necessidades com as quatro
variantes validadas entrarão na amostra principal completa. Registrei revisor,
data, justificativas disponíveis, origem e elegibilidade antes de observar
resultados. A subseção
**Validação do pareamento das consultas e ameaças à validade experimental**
será incluída no TCC, com limitações de rastreabilidade, equivalência e pooling.

Escolhi `ENUNCIADO` para todos os métodos para manter a comparabilidade. O
artigo do JurisTCU indexa `ENUNCIADO` e `EXCERTO` no BM25 de referência e apenas
`ENUNCIADO` nos experimentos densos; portanto, meu futuro baseline não será
descrito como reprodução exata do artigo.

### Auditoria da unidade de indexação e do limite do Dense — 01/12/2026

**Status da tarefa:** decisão metodológica concluída. A implementação que
materializa o texto limpo (`data/processed/corpus_enunciado_limpo.csv`) e
registra seu *hash* para verificar igualdade entre os retrievers foi feita em
01/12/2026 (ver mais abaixo); a verificação efetiva para Dense e Hybrid
permanece pendente, e as contagens de duplicados e de tokens abaixo foram
obtidas com uma regra preliminar de limpeza.

Inspecionei os 16.045 documentos da revisão
`3315ff726bd0870cf857623a4c88860c9c60ec6a` do JurisTCU com o tokenizador do
`intfloat/multilingual-e5-base` na revisão
`d128750597153bb5987e10b1c3493a34e5a4502a`. A contagem incluiu o prefixo
`passage:` e os tokens especiais. Esta foi uma auditoria de preparação do
corpus, não uma execução de recuperação nem um resultado científico.

- `ENUNCIADO` possui mediana de 67 tokens, percentil 95 de 135 e máximo de 871.
- Apenas 4 documentos excedem 512 tokens (0,02% do corpus). Nenhum dos 1.651
  documentos distintos presentes nos qrels e nenhum dos 507 documentos
  positivos distintos de G3 excede esse limite.
- `ENUNCIADO + EXCERTO` excederia 512 tokens em 12.569 documentos (78,34%), o
  que tornaria o conteúdo efetivamente observado pelo Dense muito diferente do
  conteúdo do BM25 sem introduzir segmentação ou outro modelo.
- Há 987 grupos de `ENUNCIADO` limpo duplicado, envolvendo 2.409 `KEY`s
  (15,01% do corpus). Duzentos documentos presentes nos qrels pertencem a esses
  grupos. Em oito consultas, documentos julgados com o mesmo `ENUNCIADO` limpo
  recebem notas diferentes.

Com base nessa evidência, mantenho um registro de `doc.csv` como documento,
`KEY` como identificador, somente `ENUNCIADO` como conteúdo e ausência de
*chunking* no experimento principal. O Dense truncará somente os quatro casos
acima de 512 tokens; não os excluirei e registrarei `KEY`, comprimento antes do
truncamento e quantidade descartada. BM25 e Dense receberão exatamente a mesma
string limpa antes das tokenizações próprias de cada método.

A relevância será documental: `DOC_ID` nos qrels deve corresponder a `KEY`.
Como não haverá trechos, não criarei IDs de trecho nem regras de agregação de
trechos para documentos. Manterei documentos com texto duplicado como unidades
distintas, porque os qrels distinguem seus `KEY`s; os empates continuarão sendo
resolvidos por `KEY`. Registrarei grupos de texto idêntico e empates que atinjam
os rankings avaliados como ameaça à validade: usando apenas `ENUNCIADO`, o
retriever não dispõe de evidência textual para diferenciar esses documentos.
Não acrescentarei `EXCERTO` ou metadados apenas para romper os empates, pois
isso alteraria o conteúdo experimental e, no caso de `EXCERTO`, criaria
truncamento generalizado no Dense.

### Implementação do baseline BM25 e do pipeline de avaliação — 01/12/2026

**Status:** implementação e verificação técnica concluídas; piloto executado
apenas como teste da infraestrutura. Não há resultado científico. O registro
completo está em
[`../experimentos/baseline-bm25-e-avaliacao.md`](../experimentos/baseline-bm25-e-avaliacao.md).

Implementei o BM25 (`BM25Okapi`, `k1=1.2`, `b=0.75`, `epsilon=0.25`) sobre
`ENUNCIADO` limpo, a verificação de alinhamento de IDs entre corpus, consultas e
qrels, a avaliação com `ir-measures` e o registrador automático de execuções
em `results/runs/`. Autorizei a mim mesmo a tomar as decisões de engenharia
abaixo, sem consultar Loula, por não alterarem o protocolo; todas estão
justificadas no documento de implementação:

- **I1** — HTML removido com `html.parser`: marcações de bloco viram espaço;
  marcações em linha somem sem espaço (evita partir `<b>N</b>ão`).
- **I2** — consultas recebem a mesma limpeza dos documentos.
- **I3** — BM25 devolve só *score* `> 0`; empates por `KEY` em ordem
  lexicográfica de *strings* (`"10" < "9"`).
- **I4** — termos repetidos na consulta contam repetidamente, como em
  `rank-bm25`.
- **I5** — o avaliador converte o ranking em *scores* por posição antes de
  chamar `ir-measures`, pois `pytrec_eval` desempata por identificador
  decrescente, contrariando meu desempate por `KEY` crescente.
- **I6** — nDCG@10 com `dcg='log2'` e mapa explícito `{0:0, 1:1, 2:3, 3:7}`;
  Recall e RR com `rel=1` (secundárias `rel=2`).
- **I7** — `Judged@10` calculado no projeto com denominador fixo 10: o
  `ir-measures` divide pelo número de documentos retornados em rankings curtos
  (1 julgado em 2 retornados = 0,5), o que contraria o protocolo.
- **I8** — `Overlap@10` implementado e testado, sem completar rankings curtos.
- **I9** — agregados por grupo e variante, sem misturar; exclusão de consultas
  sem positivo com N explícito; métricas `_rel2` com N próprio; ranking vazio
  vale zero.
- **I10** — `QuerySpec` separa `query_id` de `qrels_id`, para que variantes
  apontem para os qrels de G3 sem criar julgamentos.
- **I11** — piloto com as cinco menores IDs de cada grupo (15 consultas),
  somente consultas oficiais. Não executei coloquial/ruído antes da confirmação
  humana e do congelamento do manifesto.
- **I12** — corpus limpo materializado em `data/processed/` com SHA-256
  canônico registrado em cada execução.
- **I13** — registrador: pasta única por execução, `config.json`,
  `provenance.json` (hashes conferidos contra o manifesto, *commit*, estado da
  árvore, versões) e `run_manifest.json` com hashes dos artefatos.
- **I14** — diagnósticos de texto duplicado e de empates em cada execução.
- **I15** — ambiente `.venv` com versões fixadas em `requirements.txt` e
  `requirements-lock.txt`; a pilha do Dense continua por fixar.

**Divergência a corrigir no histórico:** com a regra final de limpeza (I1) há 997
grupos de `ENUNCIADO` duplicado, 2.430 `KEY`s e 202 documentos dos qrels, e não
987, 2.409 e 200, valores obtidos com uma regra preliminar que trocava toda
marcação por espaço. Os valores do código passam a ser os vigentes; a decisão de
manter os documentos distintos permanece. A auditoria de tokens do Dense deve
ser refeita ao implementar o Dense.

**Piloto:** a execução `20261202T012434Z_bm25_piloto_22abf4` (UTC) usou 15
consultas oficiais e validou o alinhamento e a coerência dos rankings. Rodou com
a árvore Git não commitada, o que ficou registrado na proveniência; execuções
oficiais devem ocorrer depois do *commit*. Não reproduzo as métricas do piloto
em tabelas do TCC.

### Execução do BM25 nas consultas originais — 01/12/2026

**Status:** execução experimental descritiva do baseline BM25 nas **150
consultas oficiais originais** concluída (`20261202T014811Z_bm25_originais_ecac93`,
UTC). Ainda **não** existem resultados comparativos sobre o impacto das
reformulações (Braços B e C), nem execuções de Dense ou Hybrid. Tabelas
verificáveis em [`results/`](../../results/README.md) e análise completa em
[`../experimentos/baseline-bm25-e-avaliacao.md`](../experimentos/baseline-bm25-e-avaliacao.md).

Tomei e registrei mais cinco decisões de engenharia (**I16–I20**, sem exigir
nova consulta a Loula):

- **I16** — interpretei "consultas originais" de modo abrangente e separado por
  grupo: executei as 150 consultas oficiais de `query.csv` (`G1`, `G2` e `G3`,
  `N = 50` cada, sem misturar médias), conferindo automaticamente que as 50
  consultas de `G3` (`ID` 101–150) são idênticas às linhas `ORIGINAL_G3` de
  [`manifesto-consultas-experimentais-v1.csv`](../../data/manifests/manifesto-consultas-experimentais-v1.csv)
  (`sha256: 75635b42…`). Isso entrega simultaneamente o **Braço A descritivo** e
  a **âncora `ORIGINAL_G3` do BM25**, sem executar nenhuma variante derivada ou
  assistida.
- **I17** — materializei em cada execução tanto `ranking.csv` (top-100, regra do
  protocolo e entrada futura do RRF Hybrid) quanto `ranking_top10.csv` (top-10
  explícito), verificando automaticamente a igualdade numérica exata das
  métricas `@10` entre ambos.
- **I18** — adicionei `judgment_status` (`NAO_JULGADO`, `JULGADO_IRRELEVANTE`,
  `JULGADO_RELEVANTE`) aos CSVs de ranking para explicitar a distinção entre não
  julgados e irrelevantes.
- **I19** — versionei somente tabelas-resumo pequenas e verificáveis em
  `results/` (`bm25_consultas_originais_agregado.csv`,
  `bm25_consultas_originais_por_consulta.csv` e
  `bm25_consultas_originais_resumo.json`, incluindo `median`, `min` e `max`),
  mantendo `ranking.csv` e `ranking_top10.csv` fora do Git em `results/runs/`.
- **I20** — gravei `source_files_sha256` de todos os `.py` em `src/` e
  `scripts/` na proveniência e registrei a salvaguarda metodológica: os textos
  das 100 variantes coloquiais/ruído já estavam congelados por hash (`75635b42…`)
  antes desta execução, nenhuma variante foi executada, e minha confirmação
  humana pendente das 100 variantes permanecerá cega aos escores de recuperação.

**Métricas descritivas observadas no BM25 (`@10`, `SCORE >= 1` para binárias,
`2^SCORE - 1` para `nDCG@10`, `N = 50` por grupo, `0` exclusões):**

- **G3 (`ORIGINAL_G3`, IDs 101–150):** `nDCG@10 = 0,6428` (± 0,1625),
  `Recall@10 = 0,3855` (± 0,1976), `MRR@10 = 0,9900` (± 0,0707),
  `Judged@10 = 0,4360` (± 0,2174).
- **G2 (IDs 51–100, qrels G2 próprios):** `nDCG@10 = 0,6738` (± 0,1508),
  `Recall@10 = 0,4004` (± 0,1871), `MRR@10 = 0,9667` (± 0,1347),
  `Judged@10 = 0,4840` (± 0,2074).
- **G1 (IDs 1–50, qrels G1 próprios):** `nDCG@10 = 0,3390` (± 0,2369),
  `Recall@10 = 0,2421` (± 0,1725), `MRR@10 = 0,6024` (± 0,3973),
  `Judged@10 = 0,2940` (± 0,1994).

Esses valores descrevem o baseline BM25 nas consultas oficiais sob qrels
próprios; a diferença entre G2 e G3 aqui **não** representa efeito causal isolado
de reformulação, e a hipótese comparativa do TCC **continua não testada**.

### Conferência do baseline BM25 com Fernandes et al. (2026) — 01/12/2026

Conferi minha execução `20261202T014811Z_bm25_originais_ecac93` diretamente
contra o texto integral publicado na Springer (*Language Resources and
Evaluation*, v. 60, artigo 23, 2026, Seções 3, 4.1 e 4.2, Tabelas 3–7 e
Apêndice A, Figuras 7–8; registro completo em
[`../experimentos/baseline-bm25-e-avaliacao.md`](../experimentos/baseline-bm25-e-avaliacao.md) e
[`../dados-e-consultas/dataset.md`](../dados-e-consultas/dataset.md)):

- **Comparabilidade direta:** as configurações de BM25 **não são diretamente
  comparáveis em valores absolutos**. Embora coincidam em corpus (`16.045`),
  consultas (`150` em `G1`/`G2`/`G3`), qrels (`2.250`), `k1 = 1,2`, `b = 0,75`,
  corte `@10` e limiar binário (`SCORE != 0` ≡ `SCORE >= 1`), o artigo indexa
  `ENUNCIADO + EXCERTO` no BM25 (`47 + 660` palavras em média), omite detalhes
  de analisador/*stopwords*/*stemming*/HTML/*engine* e não explicita a fórmula de
  ganho do `nDCG@10`, enquanto meu protocolo indexa somente `ENUNCIADO`.
- **Confronto numérico e verificação de consistência da comparação:** meu BM25 sobre
  `ENUNCIADO` supera o `BM25 (baseline)` publicado (`ENUNCIADO + EXCERTO`) nos
  três grupos em `R@10`, `MRR@10` e `nDCG@10` (`G1`: `24,2% / 60,2% / 33,9%` vs.
  `19,7% / 53,9% / 27,5%`; `G2`: `40,0% / 96,7% / 67,4%` vs.
  `31,8% / 86,7% / 51,1%`; `G3`: `38,6% / 99,0% / 64,3%` vs.
  `34,5% / 91,8% / 53,3%`), preservando os mesmos padrões qualitativos (`G1 <<
  G2, G3` e `MRR@10` com ordenação `G3 > G2 > G1`). Uma verificação auxiliar
  sobre o mesmo `ranking_top10.csv` para `P@10` (`29,4% / 48,2% / 43,4%` vs.
  `23,8% / 37,8% / 38,8%`) e para `nDCG@10` com ganho linear (`33,8% / 63,2% /
  59,6%`) mostrou que a diferença não vem da função de ganho `2^SCORE - 1`.
- **Fundamento documental identificado no Apêndice A:** as Figuras 7 e 8 do
  artigo confirmam que tanto a geração de `G2`/`G3` quanto o julgamento de
  relevância `0–3` dos qrels pelo GPT-4 usaram exclusivamente `{ENUNCIADO}`, sem
  `{EXCERTO}`. Concatenar `EXCERTO` (`14×` mais longo) dilui a tese jurídica no
  BM25 do artigo; além disso, a escala da Figura 8 (`1 = relacionado — apenas no
  tópico`; `2 = relevante — responde parcialmente`; `3 = altamente relevante`)
  confirma a utilidade da minha análise secundária com `SCORE >= 2`.
- **Decisão mantida (Regra 1 de validade experimental):** mantenho inalteradas
  todas as escolhas do meu protocolo (somente `ENUNCIADO`, limpeza conservadora,
  `BM25Okapi` sem *stopwords*/*stemming*, `k1=1,2`, `b=0,75`, `epsilon=0,25` e
  métricas centrais). Os números de Fernandes et al. (2026) ficam registrados
  como referência contextual, com todas as diferenças documentadas.

### Implementação do retriever Dense e execução nas consultas originais — 02/12/2026

**Status:** implementação, verificação técnica e **execução experimental descritiva
do Dense (`intfloat/multilingual-e5-base`) nas 150 consultas oficiais originais**
concluídas (`20261202T121252Z_dense_originais_832145`, UTC), sobre a mesma unidade
de indexação (um registro de `doc.csv` por `KEY`, somente `ENUNCIADO` limpo, sem
*chunking*) e o mesmo conjunto experimental do BM25 (SHA-256 do corpus limpo
idêntico: `e8a3b917…e977f9`). Ainda **não** existem Hybrid nem resultados
comparativos sobre o impacto das reformulações (Braços B e C). Registro completo em
[`../experimentos/dense-e5-e-avaliacao.md`](../experimentos/dense-e5-e-avaliacao.md).

Tomei e registrei dez decisões de engenharia (**D1–D10**), sem necessidade de
consultar Loula por não alterarem o protocolo:

- **D1** — CPU e Float32 (apesar de haver GPU): reprodutibilidade; `--device` é
  parâmetro e fica registrado.
- **D2** — modelo resolvido pela revisão fixada e verificado pelo nome do *snapshot*;
  SHA-256 de `model.safetensors` gravado na configuração
  (`a18a44fa…de09a7`).
- **D3** — cada texto limpo distinto é codificado uma única vez (14.612 de 16.045
  documentos), para que documentos duplicados tenham *scores* idênticos e o desempate
  por `KEY` do protocolo seja realmente aplicado, sem ser decidido por ruído numérico.
- **D4** — `batch_size = 1`: em amostra de 457 documentos (sem consultas nem qrels) teve
  o mesmo tempo que batch 32 (≈26 s) e eliminou a dependência do *padding* (diferença
  máxima de 4,5e-7 por componente).
- **D5** — prefixos (`passage: ` e `query: `) aplicados explicitamente no código;
  comprimento medido com o tokenizador, com prefixo e tokens especiais, sem truncar.
- **D6** — sempre os 100 maiores cossenos, sem corte por valor; consulta vazia após a
  limpeza devolve ranking vazio.
- **D7** — *cache* de embeddings em `data/processed/embeddings/` (fora do Git),
  validado por *hashes*; será reutilizado pelo Hybrid e pelas variantes.
- **D8** — diagnósticos de truncamento no registrador existente; execução oficial só
  após o *commit* `c16441c` (árvore limpa).
- **D9** — pilha fixada (`sentence-transformers 6.3.0`, `torch 2.15.0` CPU,
  `transformers 5.25.0`, `huggingface-hub 2.5.0`); `setuptools` foi atualizado de
  65.5.0 para 84.2.1 como dependência transitiva do `torch`.
- **D10** — BM25, seu script e seus resultados permaneceram intactos.

A auditoria de tokens que eu havia deixado pendente foi refeita com a limpeza final:
mesmos 4 documentos acima de 512 tokens (`144001`, `146140`, `126604`, `16358`; 618
tokens descartados no total), nenhum nos qrels nem no top-10 do Dense, e nenhuma
consulta truncada (máximo de 47 tokens). A divergência numérica de I1 só afetava as
contagens de duplicados, que já estavam corrigidas.

**Métricas descritivas observadas no Dense (`@10`, `SCORE >= 1` para binárias,
`2^SCORE - 1` para `nDCG@10`, `N = 50` por grupo, `0` exclusões):**

- **G3 (`ORIGINAL_G3`, IDs 101–150):** `nDCG@10 = 0,5579` (± 0,1965),
  `Recall@10 = 0,3359` (± 0,1730), `MRR@10 = 0,9122` (± 0,2327),
  `Judged@10 = 0,3780` (± 0,1898).
- **G2 (IDs 51–100, qrels G2 próprios):** `nDCG@10 = 0,5911` (± 0,1832),
  `Recall@10 = 0,3537` (± 0,1718), `MRR@10 = 0,9167` (± 0,2188),
  `Judged@10 = 0,4240` (± 0,1857).
- **G1 (IDs 1–50, qrels G1 próprios):** `nDCG@10 = 0,3902` (± 0,2304),
  `Recall@10 = 0,2843` (± 0,1603), `MRR@10 = 0,6663` (± 0,3542),
  `Judged@10 = 0,3560` (± 0,2021).

Nas mesmas consultas, o Dense ficou abaixo do BM25 em G2 e G3 e acima em G1 (diferença
média de nDCG@10: `−0,0827`, `−0,0849` e `+0,0512`), com `Overlap@10` médio entre os
dois métodos de 0,378, 0,330 e 0,270. Isso é uma observação descritiva sem intervalos
de incerteza. O `Judged@10` menor do Dense em G2 e G3 indica que parte da diferença
pode vir da cobertura dos qrels (pré-seleção com BM25 na construção); por isso **não
concluo qual método é melhor** antes da análise condensada aos julgados. Também **não
apresento isso como confirmação ou refutação da hipótese**, que continua não testada.

### Implementação do retriever Hybrid (RRF) e execução nas consultas originais — 02/12/2026

**Status:** implementação, verificação técnica e **execução experimental descritiva
do Hybrid (RRF) nas 150 consultas oficiais originais** concluídas
(`20261202T123115Z_hybrid_originais_2f4783`, UTC), combinando os top-100 de BM25
e Dense sobre a mesma unidade de indexação (`clean_corpus_sha256` idêntico:
`e8a3b917…e977f9`) e o mesmo conjunto experimental. Ainda **não** existem
resultados comparativos sobre o impacto das reformulações (Braços B e C).
Registro completo em
[`../experimentos/hybrid-rrf-e-avaliacao.md`](../experimentos/hybrid-rrf-e-avaliacao.md).

A estratégia de combinação segue exatamente o protocolo: **Reciprocal Rank Fusion
(RRF)** com `k = 60`, pesos iguais (`1`, `1`), entradas top-100 de BM25 e Dense,
contribuição zero para documento ausente de uma lista, retorno top-100 (avaliado
no top-10) e desempate por `KEY` em ordem lexicográfica crescente, sem reranker,
filtros adicionais ou calibração de pesos sobre o conjunto de avaliação.

Tomei e registrei oito decisões de engenharia (**H1–H8**), sem necessidade de
consultar Loula por não alterarem o protocolo:

- **H1** — composição viva `HybridRetriever(bm25, dense)` conforme
  `RetrieverProtocol`, apoiada pela função pura `fuse_rrf`.
- **H2** — aritmética racional exata (`fractions.Fraction`) na soma RRF e na
  ordenação antes de converter para `float`: elimina 11 pares de somas
  racionalmente iguais no intervalo 1–100 (`k = 60`) que difeririam por 1 ULP em
  `float64` ingênuo, preservando o desempate exato por `KEY`.
- **H3** — `input_depth = 100` desacoplado do `depth` de saída.
- **H4** — validação estrita das listas de entrada (posições contíguas iniciadas
  em 1, sem `KEY` duplicada).
- **H5** — tratamento explícito de listas/consultas vazias (preserva o outro
  retriever se só um estiver vazio; retorna `[]` se ambos ou a consulta limpa
  forem vazios).
- **H6** — conferência automática das entradas top-100 contra os `ranking.csv`
  das execuções oficiais salvas de BM25 (`20261202T014811Z_bm25_originais_ecac93`)
  e Dense (`20261202T121252Z_dense_originais_832145`): 150/150 idênticas nos dois
  métodos.
- **H7** — diagnósticos da fusão no registrador existente
  (`hybrid_fusion_diagnostics.csv`, colunas de origem/interseção em `queries.csv`
  e resumo `hybrid_*` em `diagnostics_summary.json`).
- **H8** — execução oficial sobre *commit* limpo (`ceb001a`, `dirty: False`),
  reutilizando o *cache* validado de embeddings do Dense.

**Métricas descritivas observadas no Hybrid (`@10`, `SCORE >= 1` para binárias,
`2^SCORE - 1` para `nDCG@10`, `N = 50` por grupo, `0` exclusões):**

- **G3 (`ORIGINAL_G3`, IDs 101–150):** `nDCG@10 = 0,6664` (± 0,1479),
  `Recall@10 = 0,4278` (± 0,1829), `MRR@10 = 0,9900` (± 0,0707),
  `Judged@10 = 0,4840` (± 0,1983).
- **G2 (IDs 51–100, qrels G2 próprios):** `nDCG@10 = 0,6795` (± 0,1423),
  `Recall@10 = 0,4161` (± 0,1780), `MRR@10 = 0,9467` (± 0,1630),
  `Judged@10 = 0,5000` (± 0,1969).
- **G1 (IDs 1–50, qrels G1 próprios):** `nDCG@10 = 0,4271` (± 0,2511),
  `Recall@10 = 0,2955` (± 0,1800), `MRR@10 = 0,7222` (± 0,3895),
  `Judged@10 = 0,3600` (± 0,2080).

Na média das 150 consultas, `9,85` dos 10 itens no top-10 do Hybrid aparecem em
ambas as listas top-100 (`0,07` só BM25, `0,08` só Dense). Como o `Judged@10` do
Hybrid também é o maior nos três grupos (efeito possível do *pooling* lexical +
semântico dos qrels), **não concluo superioridade entre métodos** antes da
análise condensada aos julgados e dos intervalos bootstrap. A hipótese comparativa
sobre reformulações **continua não testada**.

### Validação técnica independente de Dense e Hybrid — 02/12/2026

**Status:** **validação técnica aprovada** (`scripts/validate_dense_hybrid.py`,
relatório em [`results/validacao_dense_hybrid_resumo.json`](../../results/validacao_dense_hybrid_resumo.json)
e registro em [`../experimentos/validacao-dense-e-hybrid.md`](../experimentos/validacao-dense-e-hybrid.md)).
Não é resultado científico comparativo sobre reformulações.

Conferi de forma independente, sobre as execuções oficiais de BM25, Dense e
Hybrid nas 150 consultas originais:

- paridade integral de corpus (`clean_corpus_sha256` idêntico nos três métodos)
  e de embeddings (`embeddings_sha256` idêntico entre Dense e Hybrid);
- integridade de todos os 41 artefatos registrados em `run_manifest.json`
  (`12` BM25, `14` Dense, `15` Hybrid) por tamanho e SHA-256;
- invariantes de `ranking.csv` (15.000 linhas/método) e `ranking_top10.csv`
  (1.500 linhas/método), faixas de *score*, `qrels_score`/`judgment_status` e
  igualdade bit a bit nos `849` grupos de `ENUNCIADO` duplicado no top-100 do
  Dense (`0` divergências);
- recálculo independente do Dense (matriz Float32 `14.612 × 768`, erro máximo de
  norma L2 `1,52e-7`, `150/150` consultas exatas com `max_abs_score_diff = 0,0`
  e mesmos `4` `KEY`s truncados) e do Hybrid RRF (`150/150` consultas exatas a
  partir dos `ranking.csv` de BM25 e Dense, `max_abs_score_diff = 0,0`);
- compatibilidade com o pipeline de avaliação: recálculo em Python puro de
  `900` valores por método (`1.800` no total) e `36` linhas agregadas com
  diferença máxima `0,0` frente a `ir-measures`, aos CSVs em `results/runs/` e
  às tabelas versionadas em `results/`, além de teste automatizado do contrato
  `QuerySpec(query_id != qrels_id)` e `Overlap@10`.

### Execução preliminar sobre `juristcu-reformulacoes-v2`, formalização e expansão bibliográfica — 02/12/2026

**Status:** concluí o recorte enxuto (**Caminho B**) para o relatório parcial de
TCC I:

1. **Formalização administrativa:** registrei que a formalização da mudança de
   tema já foi concluída e enviada ao coordenador.
2. **Base bibliográfica:** expandi [`references.bib`](../../references.bib) de 3
   para **16 referências verificadas** (cobrindo RI clássica, BM25, embeddings
   densos/Sentence-BERT/DPR/Multilingual E5, fusão RRF, modelos/benchmarks em
   português como BERTimbau e mMARCO, variabilidade de consultas, nDCG,
   avaliação sob julgamentos incompletos/listas condensadas e bootstrap) e
   organizei suas funções no TCC em [`../bibliografia/referencias.md`](../bibliografia/referencias.md).
3. **Execução preliminar nas 200 formulações de `juristcu-reformulacoes-v2`:**
   executei BM25 (`20261202T132445Z_bm25_variantes_v2_preliminar_e2c6a3`), Dense
   (`20261202T132459Z_dense_variantes_v2_preliminar_85b575`) e Hybrid
   (`20261202T132507Z_hybrid_variantes_v2_preliminar_25f836`) sobre as 50
   necessidades × 4 variantes (`ORIGINAL_G3`, `CURTA`, `COLOQUIAL`,
   `RUIDO_ORTOGRAFICO`) sob qrels G3 fixos (Braço B), conferindo 50/50 exatas
   nas âncoras `ORIGINAL_G3`. Registro completo, tabela comparativa preliminar
   e parágrafo cauteloso para o TCC I em
   [`../experimentos/variantes-v2-preliminar.md`](../experimentos/variantes-v2-preliminar.md).

**Decisão de recorte TCC I vs. TCC II:** para priorizar a escrita do relatório
parcial (entrega em 07/12/2026), mantenho nesta etapa apenas as médias,
diferenças absolutas pareadas, variação relativa complementar, `Judged@10` e
`Overlap@10`. Bootstrap pareado (10.000 reamostragens, IC 95%), avaliação
cruzada G2/G3 (46 pares / 37 concordantes), análise condensada aos julgados,
gráficos definitivos e discussão científica aprofundada ficam para o **TCC II**.

### Organização estrutural de `docs/` e `data/` — 01/12/2026

Para separar estritamente documentação em prosa de artefatos de dados e
facilitar a localização por humanos e assistentes de IA:

- organizei `docs/` em cinco subpastas temáticas com um índice central em
  [`../README.md`](../README.md): `metodologia/`, `dados-e-consultas/`,
  `experimentos/`, `bibliografia/` e `historico/` (arquivando `INTEGRACAO.md` em
  `historico/integracao-pacote-v0.4.md` com aviso explícito de que não contém
  instruções ativas);
- movi os quatro CSVs imutáveis de revisão semântica para `data/validation/` e
  os dois CSVs de manifesto mais `conjunto-experimental-v1.json` para
  `data/manifests/`, preservando **byte a byte** os seis arquivos CSV e seus
  hashes SHA-256 originais (atualizando apenas os campos `"path"` em
  `conjunto-experimental-v1.json` e os caminhos padrão nos scripts).

## Diagnósticos adicionais propostos

Sem tratá-los como aprovados ou executados, posso acrescentar análises
explicativas de:

- cobertura lexical de termos originais e reformulados no corpus;
- alterações de tokenização e quantidade de subpalavras;
- presença de tokens desconhecidos, quando aplicável;
- truncamento de consultas e documentos;
- preservação do significado das reformulações;
- mudanças em nDCG@10, Recall@10 e MRR@10;
- relação entre mudanças lexicais ou semânticas e alterações nos resultados.

Esses diagnósticos são complementares e não mudam o objeto central da pesquisa.

## Pendências explícitas

- [x] Concluir a formalização administrativa da mudança de tema e enviá-la ao
  coordenador (registrado em 02/12/2026).
- [x] Concluir a triagem semântica assistida dos 50 pares G2/G3 e registrar
  justificativas e correspondência dos qrels.
- [x] Validar humanamente os 50 pares oficiais.
- [x] Gerar e validar as quatro variantes curtas derivadas e registrar a
  elegibilidade das amostras 50/46/37.
- [x] Definir que a ligação `consulta -> KEY` não é pré-requisito; registrar limitação.
- [x] Fundamentar qrels G3 fixos, avaliação cruzada e cobertura; não gerar novos qrels no escopo principal.
- [x] Definir e auditar a unidade de indexação, o campo textual comum e a
  unidade documental de relevância.
- [ ] Implementar e testar avaliação cruzada, Judged@10 e Overlap@10. Parcial:
  `Judged@10` e `Overlap@10` implementados e testados; falta a avaliação
  cruzada, que depende do manifesto das variantes congelado.
- [x] Definir e registrar geração, metadados disponíveis e revisão assistida
  das variantes coloquiais e com ruído ortográfico.
- [x] Gerar 50 variantes coloquiais e 50 com ruído e validar sua estrutura.
- [x] Congelar e verificar o snapshot `juristcu-reformulacoes-v1`, fixando
  corpus, unidade de indexação, consultas, variantes, qrels e hashes.
- [x] Confirmar humanamente as 100 variantes e liberar o manifesto
  `juristcu-reformulacoes-v2` para comparação.
- [x] Fixar versões das bibliotecas: Python 3.11.9, `rank-bm25`, `ir-measures`,
  `pytrec-eval-terrier`, `numpy`, `scipy`, `sentence-transformers 6.3.0`,
  `torch 2.15.0` (CPU), `transformers 5.25.0` e `huggingface-hub 2.5.0` em
  `requirements.txt`/`requirements-lock.txt`; revisão do `multilingual-e5-base`:
  `d128750597153bb5987e10b1c3493a34e5a4502a`.
- [x] Testar tokenização, truncamento, busca exata, RRF e desempates:
  limpeza HTML/NFC, tokenização `\w+`, desempate por `KEY`, BM25, Dense
  (truncamento em 512 tokens, busca exata, prefixos, duplicatas e *cache*) e
  Hybrid (RRF `k=60`, aritmética racional exata, listas vazias e diagnósticos)
  testados (128 testes passando).
- [x] Implementar o retriever Dense sobre a mesma unidade de indexação e o mesmo
  conjunto experimental do BM25 e executá-lo nas 150 consultas originais
  oficiais (`20261202T121252Z_dense_originais_832145`).
- [x] Implementar o Hybrid (RRF) sobre os top-100 de BM25 e Dense e executá-lo
  nas 150 consultas originais oficiais
  (`20261202T123115Z_hybrid_originais_2f4783`).
- [x] Fixar o método percentil dos intervalos bootstrap de 95%.
- [x] Implementar o registrador automático junto com o piloto BM25.
- [x] Implementar o baseline BM25 e executar um piloto técnico pequeno (15
  consultas oficiais) para verificar o ranking.
- [x] Implementar o pipeline de avaliação com `ir-measures` e verificar o
  alinhamento de IDs entre consultas, documentos e qrels.
- [x] Gerar rankings top-100 e top-10 do BM25 para as 150 consultas originais
  oficiais (`G1`, `G2`, `G3` separadamente) e calcular `nDCG@10`, `Recall@10`,
  `MRR@10` e `Judged@10` (`20261202T014811Z_bm25_originais_ecac93`).
- [x] Conferir resultados do BM25 com Fernandes et al. (2026) e documentar
  diferenças de indexação, pré-processamento, parâmetros e métricas.
- [x] Produzir a primeira tabela de métricas e um parágrafo coeso de
  interpretação do BM25 nas consultas originais.
- [x] Validar independentemente Dense e Hybrid, seus rankings e a
  compatibilidade com o pipeline de avaliação (`scripts/validate_dense_hybrid.py`).
- [x] Executar BM25, Dense e Hybrid sobre todas as 200 formulações de
  `juristcu-reformulacoes-v2` (`ORIGINAL_G3`, `CURTA`, `COLOQUIAL` e
  `RUIDO_ORTOGRAFICO`) e produzir tabela comparativa preliminar e parágrafo de
  interpretação inicial para o TCC I (`docs/experimentos/variantes-v2-preliminar.md`).
- [x] Expandir a base bibliográfica verificada (`references.bib` com 16
  referências).
- [ ] No TCC II: realizar análise estatística com bootstrap pareado (IC 95%),
  avaliação cruzada G2/G3 (Braço C), análise condensada aos julgados, gráficos
  definitivos e discussão científica aprofundada.
- [ ] Aprofundar continuamente as duas trilhas bibliográficas indicadas por Loula.

Obtive as métricas descritivas de BM25, Dense e Hybrid nas consultas oficiais
originais (Braço A) e a avaliação preliminar pareada sobre as 200 formulações de
`juristcu-reformulacoes-v2` (Braço B sem bootstrap). Bootstrap, avaliação
cruzada G2/G3 e análise condensada permanecem para o TCC II.

## Histórico da evolução científica

- **Setembro de 2026:** meu tema anterior tinha outro objeto computacional.
- **03/11/2026:** consolidei o protocolo preliminar v0.2 para estudar a
  “robustez” de mecanismos de recuperação e registrei a necessidade de validar
  o recorte com Loula.
- **06/11/2026:** Loula aprovou a mudança para a pesquisa experimental em IR. A
  caracterização ativa passou a enfatizar impacto, efeitos e resultados diante
  de reformulações. Mantive as decisões técnicas válidas do protocolo v0.2.

- **01/12/2026:** consolidei o protocolo v0.4: G3 fixo, análise cruzada G2/G3,
  cobertura, política de variantes não validadas, limitação de origem e ausência
  de novos julgamentos no escopo principal. Também concluí a revisão humana dos
  50 pares, validei quatro variantes curtas derivadas e defini as amostras
  elegíveis 50/46/37.
- **01/12/2026 — v0.5:** gerei as 50 variantes coloquiais e as 50 com ruído,
  concluí a revisão semântica assistida e a validação estrutural e documentei o
  procedimento. A confirmação humana e a execução experimental permanecem
  pendentes.
- **02/12/2026 — congelamento v1:** registrei e verifiquei o snapshot imutável
  `juristcu-reformulacoes-v1`, incluindo corpus, consultas, variantes, qrels e
  hashes. Naquele snapshot, minha confirmação humana permanecia pendente.
- **02/12/2026 — liberação v2:** confirmei a equivalência das 50 variantes
  coloquiais e das 50 com ruído. Registrei minhas 100 decisões e liberei
  50 necessidades para a comparação principal e 46 pares oficiais para
  a sensibilidade G2/G3. O subconjunto concordante tem 37 pares.
- **01/12/2026 — implementação:** implementei o BM25, o pipeline de avaliação e
  o registrador de execuções, com testes e um piloto técnico de 15 consultas
  oficiais. Registrei 15 decisões de engenharia (I1–I15) e uma divergência nas
  contagens de texto duplicado. Nenhum resultado científico foi produzido.
- **01/12/2026 — consultas originais no BM25:** executei o BM25 nas 150
  consultas oficiais originais (`G1`, `G2`, `G3` separados, incluindo a âncora
  `ORIGINAL_G3`), gerei `ranking_top10.csv` e `ranking.csv`, versionei os
  resumos verificáveis em `results/` e registrei as decisões I16–I20. As
  variantes derivadas/assistidas, Hybrid e a comparação pareada continuam
  pendentes.
- **02/12/2026 — Dense:** implementei o retriever Dense (`multilingual-e5-base`),
  fixei a pilha de bibliotecas, executei-o nas mesmas 150 consultas originais e na
  mesma unidade de indexação do BM25 (`20261202T121252Z_dense_originais_832145`)
  e registrei as decisões D1–D10.
- **02/12/2026 — Hybrid:** implementei o retriever Hybrid (RRF `k=60`, pesos
  iguais, entradas top-100 de BM25 e Dense com aritmética racional exata),
  executei-o nas mesmas 150 consultas originais
  (`20261202T123115Z_hybrid_originais_2f4783`) com conferência 100% exata contra
  as execuções oficiais de BM25 e Dense, e registrei as decisões H1–H8.
- **02/12/2026 — Validação técnica Dense e Hybrid:** implementei e executei
  auditoria independente de proveniência, rankings, recálculo de cosseno/RRF e
  compatibilidade com `ir-measures`/`QuerySpec` (diferença máxima `0,0` nos
  1.800 valores de métricas `@10`).
- **02/12/2026 — Formalização, bibliografia e execução preliminar `v2` (Caminho B):**
  registrei o envio da formalização administrativa da mudança de tema ao
  coordenador, expandi `references.bib` para 16 referências verificadas e
  executei BM25, Dense e Hybrid nas 200 formulações de
  `juristcu-reformulacoes-v2` (`ORIGINAL_G3`, `CURTA`, `COLOQUIAL`,
  `RUIDO_ORTOGRAFICO`), gerando a tabela preliminar e o parágrafo cauteloso para
  o TCC I. Bootstrap, avaliação cruzada G2/G3, análise condensada e gráficos
  definitivos ficam para o TCC II.

Este histórico preserva a evolução do projeto sem manter como atuais decisões
que foram substituídas.
