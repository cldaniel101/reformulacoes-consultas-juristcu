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
continua pendente.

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
[`referencias.md`](referencias.md).

## Minhas decisões metodológicas atuais

Estas escolhas vieram do protocolo preliminar v0.2 de 03/11/2026 e foram
preservadas na atualização documental de 06/11/2026:

| Aspecto | Minha decisão |
| --- | --- |
| Consulta de referência | G3 — pergunta completa |
| Pareamento G2/G3 | Candidato `ID_G3 = ID_G2 + 50`, sujeito à revisão semântica dos 50 pares |
| Qrels principais | Qrels de G3 fixos para todas as variantes da necessidade, somente após validar pareamento e intenção |
| Qrels de sensibilidade | Qrels G2 também fixos, em análise separada; não misturar agregados G2/G3 |
| Unidade e identificador | Um registro de `doc.csv`, identificado por `KEY`, sem *chunking* |
| Texto indexado | Somente `ENUNCIADO` no experimento principal; excluir `EXCERTO` |
| Pré-processamento | Remover HTML, interpretar entidades, normalizar Unicode NFC e espaços; preservar acentos, números, siglas e negações; sem correção ortográfica |
| Profundidades | Gerar rankings top-100 e avaliar top-10 |
| BM25 | `rank-bm25/BM25Okapi`; `k1=1.2`, `b=0.75`, `epsilon=0.25`; `\w+` Unicode em minúsculas; sem *stopwords* ou *stemming* |
| Dense | `intfloat/multilingual-e5-base` com `sentence-transformers`; prefixos `query:`/`passage:`, L2, cosseno, Float32, busca exata e sem *fine-tuning* |
| Hybrid | RRF com `k=60`, top-100 de cada método, pesos iguais e ausência com contribuição zero |
| Empates | Resolver por `KEY` em ordem lexicográfica |
| Relevância binária | `SCORE >= 1`; análise secundária com `SCORE >= 2` |
| nDCG@10 | Ganho exponencial `2^SCORE - 1`, com desconto logarítmico |
| Recall@10 e MRR@10 | Limiar binário de relevância igual a 1 |
| Não julgados | Ganho zero na avaliação principal, sem equipará-los conceitualmente a irrelevantes; reportar `Judged@10` e análise complementar restrita aos julgados |
| Consultas sem positivos | Excluir das médias das métricas indefinidas, documentar e manter a mesma amostra entre métodos e variantes |
| Comparação pareada | Diferença absoluta contra G3 como indicador principal; variação relativa secundária somente para referência positiva |
| Incerteza | Bootstrap pareado de 95%, 10.000 reamostragens por necessidade e semente `42`; limites ainda a fixar |
| Métrica prioritária | nDCG@10, mantendo Recall@10 e MRR@10 como métricas centrais |

Minha seleção de qrels de G3 é uma proposta metodológica condicionada. A
auditoria mostrou conjuntos julgados diferentes entre G2 e G3; por isso, ainda
preciso confirmar a equivalência das intenções e fundamentar o uso de uma
referência fixa. Resultados com qrels próprios distintos não serão interpretados
como efeito causado apenas pela reformulação.

### Evidência de pareamento registrada em 01/12/2026

Concluí uma triagem semântica assistida dos 50 pares candidatos. Ela classificou
37 pares como `EQUIVALENTE`, 13 como `DUVIDOSO` e nenhum como
`NAO_EQUIVALENTE`. Essa classificação é evidência preliminar: os casos
duvidosos e a aceitação metodológica dos demais ainda dependem da minha
validação humana. As justificativas par a par estão em
[`pareamento-g2-g3.md`](pareamento-g2-g3.md).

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

Ainda não decidi se preciso solicitar aos autores a tabela `consulta -> KEY`,
se os 13 pares duvidosos serão excluídos ou analisados separadamente, nem se
uma nova rodada de julgamentos sobre a união dos pools será necessária. Qualquer
variante corrigida será registrada como nova formulação, sem sobrescrever G2.

Escolhi `ENUNCIADO` para todos os métodos para manter a comparabilidade. O
artigo do JurisTCU indexa `ENUNCIADO` e `EXCERTO` no BM25 de referência e apenas
`ENUNCIADO` nos experimentos densos; portanto, meu futuro baseline não será
descrito como reprodução exata do artigo.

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

- [ ] Concluir a formalização administrativa da mudança de tema.
- [x] Concluir a triagem semântica assistida dos 50 pares G2/G3 e registrar
  justificativas e correspondência dos qrels.
- [ ] Validar humanamente os 13 pares duvidosos e a aceitação dos 37 pares
  classificados como equivalentes.
- [ ] Decidir se devo obter dos autores a ligação `consulta -> KEY` dos
  documentos usados para gerar G2/G3.
- [ ] Fundamentar o uso de qrels fixos de G3 e a análise de sensibilidade com G2.
- [ ] Definir geração, parâmetros, sementes e revisão humana das reformulações.
- [ ] Fixar versões das bibliotecas e revisão do `multilingual-e5-base`.
- [ ] Testar tokenização, truncamento, busca exata, RRF e desempates.
- [ ] Fixar o método de construção dos intervalos bootstrap de 95%.
- [ ] Implementar o registrador automático junto com o piloto BM25.
- [ ] Aprofundar as duas trilhas bibliográficas indicadas por Loula.

Ainda não obtive resultados experimentais, não implementei retrievers e não
executei avaliações comparativas.

## Histórico da evolução científica

- **Setembro de 2026:** meu tema anterior tinha outro objeto computacional.
- **03/11/2026:** consolidei o protocolo preliminar v0.2 para estudar a
  “robustez” de mecanismos de recuperação e registrei a necessidade de validar
  o recorte com Loula.
- **06/11/2026:** Loula aprovou a mudança para a pesquisa experimental em IR. A
  caracterização ativa passou a enfatizar impacto, efeitos e resultados diante
  de reformulações. Mantive as decisões técnicas válidas do protocolo v0.2.

Este histórico preserva a evolução do projeto sem manter como atuais decisões
que foram substituídas.
