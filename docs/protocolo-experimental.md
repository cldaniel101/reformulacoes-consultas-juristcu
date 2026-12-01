# Protocolo experimental — planejamento

**Versão:** preliminar 0.3, atualização documental de 06/11/2026 sobre a base
técnica v0.2 de 03/11/2026.

**Status:** Loula aprovou o tema e o direcionamento científico em Recuperação de
Informação em 06/11/2026. As configurações deste protocolo são decisões
metodológicas que defini para orientar a implementação; a aprovação do tema não
significa aprovação individual de cada detalhe. Este documento não relata
retrievers implementados, índices construídos nem experimentos executados.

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
[`docs/pareamento-g2-g3.md`](pareamento-g2-g3.md), com os textos G2 e G3 lado a
lado, justificativas e diagnósticos dos qrels. A triagem assistida de 01/12/2026
classificou 37 pares como equivalentes e 13 como duvidosos. A planilha derivada
fica em `data/processed/g2_g3_pairs_review.csv` e pode ser recriada com
`python scripts/prepare_g2_g3_review.py`; as anotações versionadas ficam em
`docs/pareamento-g2-g3-revisao.csv`. Os casos duvidosos e a aceitação dos demais
permanecem pendentes de validação humana.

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
| Treinamento | Sem treinamento ou *fine-tuning* com o JurisTCU |
| Reutilização | Uma indexação por configuração, reutilizada entre consultas |
| Profundidade dos rankings | Top-100 por método |
| Profundidade de avaliação | Top-10 |

O [artigo do JurisTCU](https://link.springer.com/article/10.1007/s10579-025-09881-w)
indexa `SUMMARY`/`ENUNCIADO` e `EXCERPT`/`EXCERTO` no BM25 de referência e usa
`SUMMARY`/`ENUNCIADO` nos embeddings densos. A escolha deste TCC de usar somente
`ENUNCIADO` para BM25 e Dense controla o texto comparado entre os métodos, mas
impede apresentar o futuro baseline como reprodução exata do artigo.

### Pré-processamento compartilhado

O texto de documentos e consultas será submetido à mesma limpeza conservadora:

- remover marcações HTML e interpretar entidades HTML;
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

O experimento principal parte de 50 necessidades candidatas de G3:

| Variante | Origem | Papel |
| --- | --- | --- |
| Original | G3 | Pergunta completa de referência |
| Palavras-chave | G2 | Forma curta pareada com G3 |
| Coloquial | A produzir | Reformulação semanticamente equivalente |
| Ruído ortográfico | A produzir | Perturbação controlada sem mudar a intenção |

Somente pares G2/G3 validados semanticamente poderão entrar na comparação
principal. Geração, parâmetros, sementes e revisão humana das novas variantes
deverão ser registrados.

No experimento principal, todas as variantes da mesma necessidade serão
avaliadas contra os qrels da G3 correspondente. Os qrels originais não serão
alterados: uma representação derivada ligará cada variante ao identificador da
necessidade e aos qrels G3.

Como análise de sensibilidade, todas as variantes serão avaliadas novamente
contra os qrels da G2 correspondente, também mantidos fixos dentro da
necessidade. Resultados com qrels G2 e G3 serão apresentados separadamente;
eles não serão misturados em um mesmo agregado. Essa análise também depende da
validação semântica do par e não elimina a incompletude dos julgamentos.

Para referência contextual, métodos poderão ser avaliados separadamente em G2
e G3 com os qrels próprios de cada consulta. Diferenças entre esses dois
resultados não serão interpretadas como efeito da reformulação, pois a referência de
relevância muda junto com a formulação.

### Métricas

| Métrica | Configuração | Interpretação |
| --- | --- | --- |
| nDCG@10 | Ganhos `0:0`, `1:1`, `2:3`, `3:7` e desconto logarítmico | Qualidade do ranking graduado |
| Recall@10 | Relevante quando `SCORE >= 1` | Fração dos relevantes julgados recuperada no top-10 |
| MRR@10 | Relevante quando `SCORE >= 1` | Recíproco da posição do primeiro relevante no top-10 |
| Judged@10 | Proporção julgada no top-10 | Diagnóstico de cobertura dos julgamentos |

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

Documentos não julgados terão contribuição zero na avaliação principal, sem
serem descritos como comprovadamente irrelevantes. Recall@10 será interpretado
como recuperação dos relevantes **conhecidos**, não como recall exaustivo do
corpus. A baixa cobertura dos qrels será tratada como limitação científica.
Também será preparada uma análise complementar restrita aos documentos
julgados, rotulada separadamente porque altera a avaliação e não elimina o viés
de *pooling*. Sua implementação exata deverá ser fixada antes da execução.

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
10.000 reamostragens pareadas por necessidade informacional e semente `42`. O
método de construção dos limites do intervalo deverá ser fixado antes da
execução e não poderá ser escolhido após observar os resultados.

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
implementação, modelos e protocolo.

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
- referência de qrels utilizada (`G3` principal ou `G2` sensibilidade);
- consultas incluídas e excluídas, com motivo;
- `Judged@10` e contagens de truncamento do Dense;
- deltas pareados, dispersão e configuração do bootstrap.

O piloto BM25 deverá inaugurar um registrador automático em `results/runs/`.
Cada execução receberá um identificador único e gravará esses artefatos sem
depender de cópia ou anotação manual. A mesma infraestrutura deverá ser
reutilizada posteriormente por Dense e Hybrid. Resumos pequenos e verificáveis
poderão ser versionados; rankings, índices, embeddings e demais artefatos
volumosos permanecerão fora do Git conforme `.gitignore`.

## Pendências antes da implementação comparativa

- [x] Aprovar com Loula a mudança de tema e o direcionamento científico em IR.
- [ ] Concluir a formalização administrativa da mudança de tema.
- [x] Gerar a tabela dos 50 pares candidatos G2/G3 para revisão.
- [x] Realizar a triagem semântica assistida dos 50 pares e registrar as
  justificativas e a correspondência dos qrels.
- [ ] Validar humanamente os 13 pares duvidosos e a aceitação dos 37 pares
  classificados como equivalentes.
- [ ] Decidir se a ligação `consulta -> KEY` precisa ser obtida com os autores.
- [ ] Definir procedimento e registro de revisão humana das reformulações.
- [ ] Fixar versões de Python, `rank-bm25`, `sentence-transformers`,
  `ir-measures` e dependências transitivas relevantes.
- [ ] Fixar a revisão do modelo `intfloat/multilingual-e5-base`.
- [ ] Testar a conversão HTML, NFC e a tokenização `\w+` em casos-limite.
- [ ] Testar alinhamento `DOC_ID`/`KEY`, métricas, empates e truncamentos.
- [ ] Implementar e testar o registrador automático de execuções junto com o piloto BM25.
- [ ] Fixar o método de construção dos intervalos bootstrap de 95%.
- [ ] Produzir e revisar as variantes coloquial e com ruído ortográfico.

## Entrega mínima de piloto desejável

`JurisTCU preparado -> BM25 -> G3 validada -> ranking top-100 -> métricas top-10`.

O piloto é **desejável**, mas **não uma obrigação regulamentar de TCC I**. Não
preencher tabelas com valores que não vieram de execuções verificáveis.
