# Protocolo experimental — planejamento

**Versão:** 0.5, decisões sobre pareamento e qrels do v0.4 mantidas e protocolo
de geração das variantes consolidado em 01/12/2026; validação humana da etapa
curta concluída, variantes coloquiais e ortográficas geradas com revisão
assistida. Em 02/12/2026, confirmei sua equivalência e liberei o snapshot
`juristcu-reformulacoes-v2` para comparação.

**Status:** Loula aprovou o tema e o direcionamento científico em Recuperação de
Informação em 06/11/2026. As configurações deste protocolo são decisões
metodológicas que defini para orientar a implementação; a aprovação do tema não
significa aprovação individual de cada detalhe. Em 01/12/2026, implementei o
baseline BM25 e o pipeline de avaliação e executei tanto o piloto técnico (15
consultas) quanto a avaliação descritiva nas 150 consultas originais oficiais
(ver [`../experimentos/baseline-bm25-e-avaliacao.md`](../experimentos/baseline-bm25-e-avaliacao.md)). Em
02/12/2026, implementei o retriever Dense (`intfloat/multilingual-e5-base`) sobre
a mesma unidade de indexação e o mesmo conjunto experimental do BM25 e executei a
avaliação descritiva nas mesmas 150 consultas originais oficiais (ver
[`../experimentos/dense-e5-e-avaliacao.md`](../experimentos/dense-e5-e-avaliacao.md)) e
o retriever Hybrid (RRF `k=60`, pesos iguais, entradas top-100 de BM25 e Dense)
sobre as mesmas 150 consultas originais oficiais (ver
[`../experimentos/hybrid-rrf-e-avaliacao.md`](../experimentos/hybrid-rrf-e-avaliacao.md)),
validei tecnicamente Dense e Hybrid
([`../experimentos/validacao-dense-e-hybrid.md`](../experimentos/validacao-dense-e-hybrid.md))
e executei a avaliação preliminar sobre as 200 formulações de
`juristcu-reformulacoes-v2`
([`../experimentos/variantes-v2-preliminar.md`](../experimentos/variantes-v2-preliminar.md)).
Este documento permanece como especificação metodológica; bootstrap, avaliação
cruzada G2/G3 e análise condensada ficam reservados ao TCC II.

## Fundamentação e adaptação proposta

Minha pesquisa combina duas contribuições principais. Fernandes et al. (2026)
fornecem o JurisTCU, seu contexto jurídico em português brasileiro, consultas,
documentos, julgamentos de relevância e resultados de referência. Penha, Câmara
e Hauff (2022) fornecem a principal inspiração metodológica para produzir e
avaliar variações que preservam a necessidade informacional.

Vou adaptar o desenho de variações de consultas ao JurisTCU e aplicar as mesmas
formulações a BM25, Dense e Hybrid. Medirei diferenças pareadas entre a consulta
G3 e cada reformulação e discutirei os achados à luz dos dois trabalhos. A
adaptação não é uma reprodução literal: diferenças de idioma, domínio, modelos,
estratégias, métricas e julgamentos impedem comparação numérica direta. Também
distingo expansão documental, avaliada por Fernandes et al., de reformulação de
consultas, que é o objeto deste protocolo.

Penha, Câmara e Hauff empregam “Robustness” no título original do artigo. Na
caracterização ativa deste TCC, uso “impacto”, “efeitos” e “variação de
desempenho” para descrever as comparações.

## Princípio de comparabilidade

BM25, Dense e Hybrid deverão operar sobre o mesmo corpus, receber as mesmas
consultas e ser avaliados com a mesma referência de relevância em cada análise.
Diferenças de campo textual, identificador, pré-processamento ou amostra só
serão admitidas quando tecnicamente necessárias e explicitamente registradas.

A unidade experimental proposta é uma **necessidade informacional** com suas
variantes semanticamente equivalentes. A comparabilidade entre variantes e
julgamentos deve ser demonstrada, não pressuposta.

## Etapas planejadas

1. **Auditoria do JurisTCU:** registrar origem, revisão, hashes, esquemas,
   tamanhos, IDs, duplicidades e distribuições de relevância e grupos.
2. **Pareamento de consultas:** conferir os 50 pares candidatos definidos por
   `ID_G3 = ID_G2 + 50` e revisar a preservação da intenção.
3. **Preparação do corpus:** transformar `ENUNCIADO` de forma conservadora e
   idêntica para os métodos, preservando `KEY`.
4. **Baseline BM25:** implementar primeiro o registro automático da execução;
   produzir ranking até profundidade 100 e testar a implementação e a avaliação
   básica, sem depender de anotações manuais.
5. **Dense:** produzir embeddings e ranking exato até profundidade 100,
   registrando truncamentos.
6. **Hybrid:** fundir os rankings BM25 e Dense por RRF até profundidade 100.
7. **Reformulações:** preparar e revisar G2, variante coloquial e ruído
   ortográfico para cada G3 validada.
8. **Avaliação:** calcular métricas por consulta e agregadas, além dos
   diagnósticos de cobertura dos julgamentos.
9. **Efeitos das reformulações:** calcular diferenças pareadas, dispersão e
   intervalos de confiança por método e tipo de reformulação.

### Evidência atual sobre o pareamento

Na auditoria atual, os 50 pares candidatos por deslocamento de ID `+50` não
apresentam conjuntos idênticos de documentos julgados. A interseção varia de 2
a 11 documentos entre os 15 julgados por consulta, com média 5,98; a união
varia de 19 a 28, com média 24,02. Dos 299 julgamentos compartilhados, 218
mantêm a mesma nota e 81 têm notas diferentes. Nenhum par possui os mesmos qrels
completos. Isso impede reutilização automática dos qrels sem o protocolo
fundamentado descrito abaixo.

O artigo do JurisTCU descreve que G2 e G3 foram produzidos, para cada um dos 50
documentos mais acessados, a partir da mesma pergunta refinada. Essa descrição
sustenta a origem documental comum pretendida. No entanto, os CSVs não expõem a
ligação `consulta -> KEY`; por isso, a igualdade do identificador do documento
de origem ainda não foi verificada par a par, e `RANK` dos qrels não será usado
como substituto dessa ligação.

Eu gerei a tabela dos 50 pares em
[`../dados-e-consultas/pareamento-g2-g3.md`](../dados-e-consultas/pareamento-g2-g3.md), com os textos G2 e G3 lado a
lado, justificativas e diagnósticos dos qrels. A triagem assistida de 01/12/2026
classificou 37 pares como equivalentes e 13 como duvidosos. A planilha derivada
fica em `data/processed/g2_g3_pairs_review.csv` e pode ser recriada com
`python scripts/prepare_g2_g3_review.py`; as anotações versionadas ficam em
[`data/validation/pareamento-g2-g3-revisao.csv`](../../data/validation/pareamento-g2-g3-revisao.csv). Minha revisão humana posterior aceitou 46
G2 oficiais e manteve quatro como duvidosas. Para esses quatro casos, criei e
validei variantes curtas derivadas de G3. A etapa curta contém 50 necessidades
elegíveis, a avaliação cruzada contém 46 pares oficiais e o subconjunto
concordante contém 37 pares. O
[histórico de validação e qrels](../historico/historico-validacao-e-qrels.md) registra o
procedimento, as limitações e os arquivos de evidência.

## Configuração comum de indexação

| Configuração | Minha decisão |
| --- | --- |
| Benchmark | JurisTCU |
| Corpus | 16.045 documentos na revisão auditada |
| Unidade de recuperação | Um registro de `doc.csv` corresponde a um documento |
| Identificador documental | `KEY`, preservado integralmente |
| Campo textual principal | `ENUNCIADO` |
| Campo `EXCERTO` | Excluído do experimento principal |
| Segmentação | Sem *chunking* |
| Unidade de relevância | Documento: `DOC_ID` dos qrels associado a `KEY` |
| Textos acima do limite Dense | Manter no corpus e truncar em 512 tokens; registrar `KEY` e perda |
| Treinamento | Sem treinamento ou *fine-tuning* com o JurisTCU |
| Reutilização | Uma indexação por configuração, reutilizada entre consultas |
| Profundidade dos rankings | Top-100 por método |
| Profundidade de avaliação | Top-10 |

O [artigo do JurisTCU](https://link.springer.com/article/10.1007/s10579-025-09881-w)
indexa `SUMMARY`/`ENUNCIADO` e `EXCERPT`/`EXCERTO` no BM25 de referência e usa
`SUMMARY`/`ENUNCIADO` nos embeddings densos. A escolha deste TCC de usar somente
`ENUNCIADO` para BM25 e Dense controla o texto comparado entre os métodos, mas
impede apresentar o futuro baseline como reprodução exata do artigo.

Uma auditoria de preparação realizada em 01/12/2026 confirmou que essa escolha
evita uma assimetria textual ampla. Com o tokenizador do
`intfloat/multilingual-e5-base` na revisão
`d128750597153bb5987e10b1c3493a34e5a4502a`, incluindo `passage:` e tokens
especiais, `ENUNCIADO` tem mediana de 67 tokens, percentil 95 de 135 e apenas
4 de 16.045 documentos acima de 512 tokens. Nenhum dos 1.651 documentos
distintos presentes nos qrels é truncado. Se `EXCERTO` fosse concatenado,
12.569 documentos (78,34%) excederiam o limite. Essas contagens caracterizam o
corpus e não constituem resultados de recuperação.

Há também 987 grupos de `ENUNCIADO` limpo duplicado, envolvendo 2.409 `KEY`s.
Os documentos continuarão separados porque a unidade dos qrels é `KEY`. Como
BM25 e Dense não podem distinguir documentos com a mesma string de entrada,
registrarei os grupos duplicados e os empates que alcançarem os rankings
avaliados. Não usarei `EXCERTO` ou metadados apenas para desempatar.

### Pré-processamento compartilhado

O texto de documentos e consultas será submetido à mesma limpeza conservadora:

- remover marcações HTML e interpretar entidades HTML (marcações de bloco, como
  `p`, `br` e `td`, viram um espaço; marcações em linha, como `b`, `i` e `u`,
  são removidas sem espaço para não partir palavras, regra implementada em
  01/12/2026);
- normalizar Unicode em NFC;
- normalizar espaços em branco e remover espaços nas extremidades;
- preservar acentos, números, siglas, negações e conteúdo semântico;
- não corrigir automaticamente erros ortográficos;
- não expandir documentos nem consultas.

O texto transformado será compartilhado pelos métodos. Cada implementação
poderá aplicar sua tokenização obrigatória, mas não poderá alterar
silenciosamente o conteúdo informacional. Os CSVs em `data/raw/` permanecerão
inalterados; materializações derivadas irão para `data/processed/`.

Testes pequenos deverão verificar entidades HTML, NFC, espaços, acentos,
números, negações, separação de trechos e estabilidade de `KEY`.

## Configuração dos métodos

### BM25 — baseline lexical

| Parâmetro | Minha decisão |
| --- | --- |
| Biblioteca/algoritmo | `rank-bm25`, `BM25Okapi` |
| `k1` | `1.2` |
| `b` | `0.75` |
| `epsilon` do IDF | `0.25` |
| Tokenização | Expressão regular Unicode `\w+` |
| Caixa | Converter para minúsculas |
| *Stopwords* | Não remover |
| *Stemming* | Não aplicar |
| Acentos | Preservar |
| Retorno | Até 100 documentos com *score* positivo |

`k1=1.2` e `b=0.75` estão alinhados ao experimento de referência do JurisTCU.
`epsilon=0.25` define o piso de IDF da implementação
[`rank-bm25`](https://github.com/dorianbrown/rank_bm25), e não deve ser
atribuído ao protocolo do artigo. A versão da biblioteca e a semântica da regex
na versão escolhida do Python deverão ser registradas.

Não haverá correção ortográfica, expansão de consulta ou expansão documental,
pois o objetivo é medir sensibilidade às formulações. Empates serão resolvidos
por `KEY` em ordem lexicográfica.

### Dense — recuperação semântica

| Parâmetro | Minha decisão |
| --- | --- |
| Modelo | `intfloat/multilingual-e5-base` |
| Revisão do modelo | `d128750597153bb5987e10b1c3493a34e5a4502a` |
| Biblioteca | `sentence-transformers` |
| Dimensão | 768 |
| Comprimento máximo | 512 tokens |
| Prefixo de documento | `passage: ` |
| Prefixo de consulta | `query: ` |
| Normalização | L2 |
| Similaridade | Cosseno, via produto escalar dos vetores normalizados |
| Precisão | Float32 |
| Busca | Exata, sem ANN |
| Retorno | Top-100 |
| Ajuste no JurisTCU | Nenhum *fine-tuning* |

O [cartão do modelo](https://huggingface.co/intfloat/multilingual-e5-base)
registra embeddings de 768 dimensões, os prefixos próprios para recuperação e
truncamento em 512 tokens. Cada execução deverá registrar a revisão/*commit* do
modelo, versões das bibliotecas e quantidade de documentos e consultas
truncados. Como o corpus tem 16.045 documentos, a configuração inicial adotará
busca vetorial exata para não introduzir erro e parâmetros de ANN.

Aplicarei `passage:` antes da tokenização e configurarei explicitamente o
limite total de 512 tokens, incluindo tokens especiais. Para cada texto,
registrarei o comprimento sem truncamento e o indicador de truncamento. Os
quatro documentos longos permanecerão recuperáveis pela representação
truncada; não criarei trechos nem agregarei *scores* de trechos no experimento
principal.

Empates serão resolvidos por `KEY` em ordem lexicográfica.

### Hybrid — fusão de rankings

| Parâmetro | Minha decisão |
| --- | --- |
| Método | Reciprocal Rank Fusion (RRF) |
| Constante `k` | `60` |
| Entrada lexical | Top-100 BM25 |
| Entrada densa | Top-100 Dense |
| Pesos | Iguais (`1`, `1`) |
| Retorno | Até 100 documentos fundidos |

Para posições iniciadas em 1:

```text
RRF(d) = soma, para m em {BM25, Dense}, de 1 / (60 + rank_m(d))
```

Documento ausente de uma lista contribui zero nessa lista. O RRF combina
posições sem comparar diretamente *scores* lexicais e vetoriais em escalas
distintas. A constante `60` também é a usada no
[trabalho original de RRF](https://cormack.uwaterloo.ca/cormack/cormacksigir09-rrf.pdf).
Empates no *score* fundido serão resolvidos por `KEY` em ordem lexicográfica.

Não serão introduzidos reranker, filtros adicionais ou pesos ajustados com base
no conjunto principal de avaliação.

## Protocolo de avaliação

### Consultas e referência de relevância

O experimento principal parte de 50 necessidades candidatas de G3. G3 é a
âncora textual e de relevância, não uma verdade de referência exaustiva.

| Variante | Origem | Papel |
| --- | --- | --- |
| Original | G3 oficial | Pergunta completa de referência |
| Palavras-chave | G2 oficial validada ou nova variante derivada de G3 | Forma curta |
| Coloquial | Derivada de G3 | Reformulação semanticamente equivalente |
| Ruído ortográfico | Derivada de G3 | Perturbação controlada sem mudar a intenção |

### Validação do pareamento das consultas e ameaças à validade experimental

Em 01/12/2026, defini o protocolo de qrels G3 fixos, avaliação cruzada e
diagnóstico de cobertura. A decisão não certifica a equivalência dos pares.
A regra de deslocamento de IDs e a descrição publicada sustentam o pareamento
candidato; não exigirei obter a ligação consulta -> KEY dos autores como
pré-condição. A ausência dessa ligação será explicitada como limitação; não
afirmarei ter verificado a identidade documental individual.

Revisei humanamente os 50 pares antes de consultar resultados de recuperação,
usando como critério a preservação de intenção, entidades, condições, exceções,
escopo e polaridade. Classifiquei 46 G2 oficiais como equivalentes e mantive
quatro como duvidosas. Para cada uma dessas quatro necessidades, criei uma nova
forma curta a partir de G3 e a revisei com os mesmos critérios. Cada variante
nova tem ID próprio e origem explícita, sem substituir o texto oficial nem
herdar os qrels de G2. Todas as 50 necessidades possuem agora uma forma curta
validada.

Em 01/12/2026, produzi 50 variantes coloquiais e 50 variantes com ruído
ortográfico derivadas de G3, sem consultar qrels, rankings ou métricas. A forma
coloquial preserva intenção, entidades, condições, exceções, escopo e
polaridade. O ruído modifica exatamente um token de G3 por meio de deleção,
transposição adjacente, remoção de diacrítico ou duplicação de caractere; não
altera números, siglas, negações ou referências legais. As 100 variantes foram
classificadas como equivalentes em revisão semântica assistida e passaram pela
validação estrutural automatizada. Essa revisão não é humana nem independente,
pois o Codex auxiliou tanto a geração quanto a conferência. Minha confirmação
humana permanece obrigatória antes da liberação do conjunto para a comparação
de desempenho. O snapshot `v1` preserva os textos submetidos à confirmação e
não será sobrescrito. Se não for possível validar todas as quatro formulações,
excluirei a necessidade do conjunto principal completo, registrarei o motivo e
reportarei o N efetivo. A meta de 50 necessidades no conjunto completo não é
uma garantia.

O manifesto da etapa curta registra IDs G2/G3, ID e texto da forma curta,
origem, status humano, revisor, data, referência de qrels e elegibilidade. O
registro final versionado deverá conter também ID da necessidade (ID_G3),
ID e texto de cada variante, origem (oficial ou derivada), tipo, procedimento de
geração (incluindo modelo/prompt/parâmetros/semente quando aplicável), status
de revisão, revisor humano, data, justificativa e elegibilidade para cada
análise. Preservarei a triagem assistida original separadamente. A revisão
humana e a liberação de um manifesto integralmente validado devem anteceder a
comparação de desempenho; não haverá seleção baseada em notas ou rankings. A
identidade do snapshot `v1`, já congelado, está registrada em
[`../dados-e-consultas/congelamento-conjunto-experimental.md`](../dados-e-consultas/congelamento-conjunto-experimental.md).
O procedimento, as instruções, os metadados disponíveis e as limitações estão
registrados em
[`../dados-e-consultas/variantes-consultas.md`](../dados-e-consultas/variantes-consultas.md). O arquivo
[`data/validation/variantes-coloquiais-ruido-validacao-assistida.csv`](../../data/validation/variantes-coloquiais-ruido-validacao-assistida.csv) é um registro intermediário
versionado, não o manifesto final congelado.

**A — Avaliação descritiva do benchmark:** G1, G2 e G3 com seus qrels oficiais,
separadamente. Não atribuir diferenças entre grupos exclusivamente à
reformulação; a comparação com o artigo é contextual, dadas as configurações
distintas.

**B — Experimento principal:** para cada necessidade validada, todas as
variantes serão avaliadas contra o mesmo mapa de julgamentos da G3
correspondente. Não alterarei os CSVs originais, apenas associarei os IDs das
variantes ao ID_G3. O contraste pareado contra G3 mantém o gabarito constante
e mede a variação de efetividade em relação aos julgamentos disponíveis,
não a relevância exaustiva do corpus.

**C — Sensibilidade aos qrels:** somente nas necessidades cujo G2 oficial
também foi validado semanticamente, avaliarei os mesmos rankings com os qrels
G3 e G2 fixos, separadamente. Para o par original G2/G3, produzirei as quatro
células abaixo por método, necessidade e métrica. Para coloquial, ruído e
outras variantes validadas desse subconjunto, repetirei a comparação pareada
com cada referência fixa; não atribuirei qrels G2 a uma necessidade cuja
consulta G2 original não foi validada.

| Ranking / referência | Qrels G3 | Qrels G2 |
| --- | --- | --- |
| G3 | A | B |
| G2 oficial | C | D |

Contrastes (para cada métrica M):

- Efeito da reformulação sob qrels G3: C − A.
- Efeito da reformulação sob qrels G2: D − B.
- Efeito da troca do gabarito com ranking G3 fixo: B − A.
- Efeito da troca do gabarito com ranking G2 fixo: D − C.
- Interação: (D − B) − (C − A).
- Comparação convencional: D − A = (C − A) + (D − C), ou, pelo outro
  caminho, (B − A) + (D − B).

A decomposição depende do caminho quando existe interação; não interpretarei
a parcela do gabarito como efeito causal universal. Reportarei ambos os
contrastes fixos e a interação, com os mesmos pares e métodos. Para comparar
a sensibilidade com o principal, recalcularei também o resultado G3 no
mesmo subconjunto elegível. Não misturarei agregados G2/G3 nem compararei
amostras distintas como se fossem iguais.

**Cobertura e limitações:** não produzirei novos julgamentos jurídicos no
escopo principal, nem fundirei notas por máximo, mínimo ou média. Os pools
originais e suas lacunas serão preservados. Judged@10 e análise de
sensibilidade mostrarão a dependência dos resultados dos julgamentos
disponíveis; não corrigem por si sós o viés de pooling. A comparação de
rankings por Overlap@10 será complementar e não depende dos qrels. Identificar
ameaças de validade de construto (equivalência), interna (cobertura e notas)
e externa (domínio TCU, tamanho da amostra). Retomar esta subseção na redação
do TCC.

### Métricas

| Métrica | Configuração | Interpretação |
| --- | --- | --- |
| nDCG@10 | Ganhos `0:0`, `1:1`, `2:3`, `3:7` e desconto logarítmico | Qualidade do ranking graduado |
| Recall@10 | Relevante quando `SCORE >= 1` | Fração dos relevantes julgados recuperada no top-10 |
| MRR@10 | Relevante quando `SCORE >= 1` | Recíproco da posição do primeiro relevante no top-10 |
| Judged@10 | Número de documentos julgados entre os primeiros 10 / 10, inclusive SCORE=0 | Diagnóstico de cobertura dos julgamentos |
| Overlap@10 | Interseção dos IDs dos top-10 de G3 e da variante / 10 | Diagnóstico de estabilidade, independente dos qrels |

O nDCG@10 usa ganho `2^SCORE - 1` e será a métrica prioritária na
interpretação. Recall@10 e MRR@10 permanecem métricas centrais. O cálculo será
feito com [`ir-measures`](https://ir-measur.es/en/latest/measures.html), cuja
versão será fixada, e conferido por testes unitários de casos pequenos.

Como análise secundária do limiar binário, Recall@10 e MRR@10 também serão
calculados com `SCORE >= 2`. Esses valores serão identificados separadamente e
não substituirão o resultado principal com `SCORE >= 1`.

Para `ir-measures`, a configuração conceitual é `R(rel=1)@10` e
`RR(rel=1)@10`; a média de RR entre consultas corresponde ao MRR. A sintaxe de
nDCG deverá fixar explicitamente a formulação de DCG e o mapa de ganhos, sem
depender de padrões implícitos da biblioteca.

**Notas de implementação (01/12/2026):** com `ir-measures` 0.4.3, usei
`nDCG(dcg='log2', gains={0:0,1:1,2:3,3:7})@10`, `R(rel=1)@10` e
`RR(rel=1)@10`. Duas particularidades da biblioteca exigiram ajustes que não
alteram o protocolo: (i) `pytrec_eval` desempata *scores* iguais por
identificador decrescente, então o avaliador substitui os *scores* por valores
derivados da posição para preservar o desempate por `KEY` crescente; (ii)
`Judged@10` da biblioteca divide pelo número de documentos retornados em
rankings curtos, então calculo `Judged@10` no projeto com denominador fixo 10,
conferido contra a biblioteca em rankings de 10 itens. Detalhes em
[`../experimentos/baseline-bm25-e-avaliacao.md`](../experimentos/baseline-bm25-e-avaliacao.md).

Documentos não julgados terão contribuição zero na avaliação principal, sem
serem descritos como comprovadamente irrelevantes. Recall@10 será interpretado
como recuperação dos relevantes **conhecidos**, não como recall exaustivo do
corpus. A baixa cobertura dos qrels será tratada como limitação científica.
Também será preparada uma análise complementar restrita aos documentos
julgados, rotulada separadamente porque altera a avaliação e não elimina o viés
de *pooling*. Nessa análise, filtrarei os não julgados do ranking top-100, preservarei a ordem dos restantes e recalcularei as métricas nos primeiros 10 julgados, com o mesmo conjunto de positivos da referência. Reportarei quantos julgados restaram; não confundirei essa avaliação condensada com a avaliação top-10 original. Em rankings curtos, Judged@10 e Overlap@10 mantêm denominador 10; reportarei também o comprimento efetivo para tornar explícita a falta de resultados. Não introduzirei documentos artificiais para completar rankings.

Para cada referência de qrels, consultas sem documentos com `SCORE >= 1` serão
excluídas dos agregados das métricas indefinidas. Seus IDs e quantidades serão
documentados, e todos os métodos e variantes usarão a mesma amostra válida. Na
revisão auditada, todas as 150 consultas têm positivos nesse limiar; a regra é
uma salvaguarda para dados derivados e revisões futuras. Todas também têm ao
menos um positivo com `SCORE >= 2`.

### Indicadores dos efeitos das reformulações

Para método, necessidade, métrica e tipo de reformulação:

```text
delta_M = M_reformulada - M_G3
```

- `delta_M < 0`: degradação;
- `delta_M = 0`: desempenho inalterado;
- `delta_M > 0`: melhoria.

A diferença absoluta pareada será o indicador principal. A variação relativa
será secundária e calculada somente quando `M_G3 > 0`:

```text
variacao_relativa_percentual = 100 * delta_M / M_G3
```

Por método e tipo de reformulação, serão reportadas a média das diferenças
pareadas, medidas de dispersão e intervalos de confiança bootstrap de 95%, com
10.000 reamostragens pareadas por necessidade informacional e semente `42`. Usarei o intervalo percentil (quantis 2,5% e 97,5%, interpolação linear) da média das diferenças reamostradas. Reamostrarei necessidades completas, preservando conjuntamente as variantes, métodos e referências comparadas. Para comparar métodos, calcularei a diferença entre seus deltas por necessidade. A mesma regra vale para os contrastes e interação da avaliação cruzada, na amostra elegível. Reportarei N, média, dispersão e intervalos, sem tratar consulta–método como unidade independente.

### Regras de validade experimental

1. Não alterar configurações após observar resultados para favorecer um método.
2. Não usar qrels na indexação, no ajuste de modelos ou na escolha de
   hiperparâmetros.
3. Gerar rankings até profundidade 100 e avaliar os dez primeiros.
4. Validar a correspondência exata entre `DOC_ID` dos qrels e `KEY` do corpus.
5. Preservar a mesma amostra de necessidades entre métodos e variantes.
6. Salvar rankings por consulta, método e variante, além de métricas individuais
   e agregadas.
7. Registrar revisão e hashes dos dados, *commit* do código, ambiente, versões,
   parâmetros, sementes e revisão do modelo.
8. Não adicionar reranker, expansão, filtros ou pesos aprendidos sem nova
   decisão metodológica documentada.

Resultados do artigo do JurisTCU poderão ser usados como referência contextual.
Comparações numéricas diretas deverão explicitar diferenças de campos,
implementação, modelos e protocolo. A conferência linha a linha do baseline BM25
com as Seções 3 e 4 e as Tabelas 5–7 de Fernandes et al. (2026) foi concluída em
01/12/2026 e registrada em
[`../experimentos/baseline-bm25-e-avaliacao.md`](../experimentos/baseline-bm25-e-avaliacao.md).

## Diagnósticos explicativos possíveis

Como análises complementares, e sem tratá-las como experimentos já aprovados ou
executados, posso registrar:

- cobertura no corpus dos termos das consultas originais e reformuladas;
- mudanças de tokenização e quantidade de subpalavras;
- tokens desconhecidos, quando o modelo ou tokenizador os admitir;
- truncamento de consultas e documentos;
- evidência da revisão humana sobre preservação do significado;
- mudanças em nDCG@10, Recall@10 e MRR@10;
- relação entre alterações lexicais ou semânticas e mudanças nos documentos
  recuperados.

Essas verificações podem ajudar a explicar resultados, mas não alteram o objeto
central nem autorizam introduzir WordNet, expansão ou novos métodos sem decisão
metodológica registrada. É necessário distinguir termo fora do vocabulário do
modelo, termo ausente do corpus e termo representável mas semanticamente mal
interpretado. Representações por subpalavras reduzem certos problemas de OOV,
sem garantir adequação ao vocabulário jurídico.

## Saídas mínimas de cada execução

Cada execução deverá produzir arquivos CSV ou JSON auditáveis com:

- configuração completa e proveniência;
- rankings top-100 com necessidade, variante, método, `KEY`, posição e *score*;
- métricas por necessidade e seus agregados;
- referência de qrels utilizada, ID da consulta de origem e braço A/B/C; manter
  G3 principal e G2 sensibilidade separados;
- manifesto de variantes e amostras elegíveis; matriz cruzada, contrastes e
  interação por necessidade, método e métrica; `Overlap@10` e comprimento do ranking;
- consultas incluídas e excluídas, com motivo;
- `Judged@10` e contagens de truncamento do Dense;
- grupos de `ENUNCIADO` duplicado e empates por conteúdo que alcancem os
  rankings avaliados;
- deltas pareados, dispersão e configuração do bootstrap.

O piloto BM25 deverá inaugurar um registrador automático em `results/runs/`.
Cada execução receberá um identificador único e gravará esses artefatos sem
depender de cópia ou anotação manual. A mesma infraestrutura deverá ser
reutilizada posteriormente por Dense e Hybrid. Resumos pequenos e verificáveis
poderão ser versionados; rankings, índices, embeddings e demais artefatos
volumosos permanecerão fora do Git conforme `.gitignore`.

## Pendências antes da implementação comparativa

- [x] Aprovar com Loula a mudança de tema e o direcionamento científico em IR.
- [x] Concluir a formalização administrativa da mudança de tema e enviá-la ao
  coordenador (registrado em 02/12/2026).
- [x] Gerar a tabela dos 50 pares candidatos G2/G3 para revisão.
- [x] Realizar a triagem semântica assistida dos 50 pares e registrar as
  justificativas e a correspondência dos qrels.
- [x] Validar humanamente os 50 pares oficiais.
- [x] Gerar e validar as quatro variantes curtas derivadas; registrar as
  amostras elegíveis 50/46/37.
- [x] Definir tratamento da ligação `consulta -> KEY`: limitação explícita, sem
  exigir confirmação dos autores.
- [x] Fixar qrels G3, sensibilidade cruzada, cobertura e ausência de novos julgamentos.
- [x] Definir e auditar a unidade de indexação: documento identificado por
  `KEY`, somente `ENUNCIADO`, sem *chunking* e com entrada textual comum aos
  três métodos.
- [ ] Implementar avaliação cruzada, Judged@10, Overlap@10 e testes de casos-limite.
  Parcial (01/12/2026): `Judged@10` (denominador fixo 10) e `Overlap@10`
  implementados com testes de casos-limite. A implementação da avaliação
  cruzada segue pendente.
- [x] Definir e registrar o procedimento de geração e revisão assistida das
  variantes coloquiais e com ruído ortográfico.
- [x] Produzir 50 variantes coloquiais e 50 com ruído; validar completude,
  alinhamento de IDs e alteração de um único token no braço ortográfico.
- [x] Congelar e verificar o snapshot `juristcu-reformulacoes-v1`, com corpus,
  unidade de indexação, consultas, variantes, qrels e hashes.
- [x] Confirmar humanamente as 100 variantes e liberar o manifesto
  `juristcu-reformulacoes-v2` para comparação.
- [x] Fixar versões de Python, `rank-bm25`, `sentence-transformers`,
  `ir-measures` e dependências transitivas relevantes (Python 3.11.9,
  `rank-bm25 0.2.2`, `ir-measures 0.4.3`, `pytrec-eval-terrier 0.5.11`,
  `numpy 2.4.6`, `scipy 1.17.1`, `sentence-transformers 6.3.0`,
  `torch 2.15.0` CPU, `transformers 5.25.0`, `huggingface-hub 2.5.0`).
- [x] Fixar a revisão inicial do modelo `intfloat/multilingual-e5-base`.
- [x] Testar a conversão HTML, NFC e a tokenização `\w+` em casos-limite.
- [x] Testar alinhamento `DOC_ID`/`KEY`, métricas, empates, desempates por `KEY`,
  truncamentos/busca exata do Dense e RRF do Hybrid (128 testes passando).
- [x] Implementar e testar o registrador automático de execuções junto com o
  piloto BM25.
- [x] Executar o baseline BM25 nas 150 consultas originais oficiais (`G1`, `G2`
  e `G3` separadamente, incluindo a âncora `ORIGINAL_G3`), gerando top-100 e
  top-10 e calculando `nDCG@10`, `Recall@10`, `MRR@10` e `Judged@10`.
- [x] Implementar o retriever Dense sobre a mesma unidade de indexação e o mesmo
  conjunto experimental do BM25 e executá-lo nas 150 consultas originais
  oficiais (`20261202T121252Z_dense_originais_832145`).
- [x] Implementar o retriever Hybrid (RRF `k=60`) sobre os top-100 de BM25 e
  Dense e executá-lo nas 150 consultas originais oficiais
  (`20261202T123115Z_hybrid_originais_2f4783`).
- [x] Conferir resultados do BM25 com Fernandes et al. (2026) e consolidar a
  primeira tabela de métricas e o parágrafo de interpretação para o TCC I.
- [x] Fixar o método percentil dos intervalos bootstrap de 95%.

## Entrega mínima de piloto desejável

`JurisTCU preparado -> BM25 -> G3 validada -> ranking top-100 -> métricas top-10`.

Concluída para o BM25 sobre as consultas originais em 01/12/2026
(`20261202T014811Z_bm25_originais_ecac93`; ver
[`../experimentos/baseline-bm25-e-avaliacao.md`](../experimentos/baseline-bm25-e-avaliacao.md)). O piloto é
**desejável**, mas **não uma obrigação regulamentar de TCC I**. Não preencher
tabelas com valores que não vieram de execuções verificáveis.
