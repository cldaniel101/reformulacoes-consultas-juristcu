# Impacto de reformulações de consultas nos resultados da recuperação de documentos jurídicos em português brasileiro

> **Título do TCC:** Impacto de reformulações de consultas nos resultados da
> recuperação de documentos jurídicos em português brasileiro

**Meu nome:** Cláudio Daniel

**Instituição:** Universidade Estadual de Feira de Santana (UEFS) — Engenharia
de Computação

**Orientação:** Loula

**Etapa:** TCC I (TEC518), semestre 2026.2, com continuidade prevista no TCC II
(TEC519)

> **Situação em 02/12/2026:** Loula aprovou a mudança de tema e o direcionamento
> científico em Recuperação de Informação em 06/11/2026, e a formalização
> administrativa da mudança já foi concluída e enviada ao coordenador. A redação
> atual do título e as decisões técnicas documentadas são consolidações minhas e
> não devem ser confundidas com aprovações individuais de Loula. Executei a
> avaliação descritiva de BM25, Dense e Hybrid nas 150 consultas originais
> oficiais e a avaliação preliminar sobre as 200 formulações do snapshot
> `juristcu-reformulacoes-v2` (Caminho B para o relatório parcial de TCC I);
> bootstrap, avaliação cruzada G2/G3, análise condensada e discussão final ficam
> para o TCC II.

## Visão geral

Neste projeto, investigo como reformulações que preservam uma mesma necessidade
informacional afetam os resultados da recuperação de documentos jurídicos em
português brasileiro. Vou comparar três famílias de estratégias — recuperação
**lexical (BM25)**, **densa (Dense)** e **híbrida (Hybrid)** — em experimentos
reproduzíveis com o benchmark
[JurisTCU](https://huggingface.co/datasets/LeandroRibeiro/JurisTCU).

Meu objeto é o ranking de documentos recuperados. O foco analítico está no
impacto das reformulações, nas alterações dos resultados e na variação do
desempenho entre formulações semanticamente equivalentes.

## Justificativa

Uma mesma necessidade informacional pode ser expressa com palavras-chave,
perguntas completas, linguagem coloquial ou pequenas perturbações de escrita.
Se essas formulações levarem a rankings muito diferentes, a qualidade percebida
da busca dependerá não apenas da necessidade do usuário, mas também da forma
como ele a redige. Analisar esse efeito é relevante para compreender os limites
de estratégias lexicais, densas e híbridas.

O JurisTCU torna essa investigação viável em um domínio jurídico brasileiro com
consultas e julgamentos de relevância. Ao adaptar uma metodologia de variações
de consultas ao português brasileiro, pretendo produzir evidência experimental
rastreável sobre um contexto diferente dos conjuntos em inglês estudados por
Penha, Câmara e Hauff, sem presumir que seus resultados se repetirão.

## Pergunta de pesquisa

**Como reformulações que preservam o significado das consultas afetam os
resultados da recuperação de documentos jurídicos em português brasileiro?**

## Objetivos

**Objetivo geral:** Analisar os efeitos de diferentes reformulações
semanticamente equivalentes de consultas sobre os resultados da recuperação de
documentos jurídicos em português brasileiro, comparando o desempenho de
estratégias lexicais, densas e híbridas utilizando o benchmark JurisTCU.

**Objetivos específicos:**

1. Caracterizar o JurisTCU, seus grupos de consultas e seus julgamentos de
   relevância.
2. Implementar e configurar estratégias de recuperação lexical, densa e
   híbrida sob condições comparáveis.
3. Selecionar consultas originais e construir reformulações com preservação da
   necessidade informacional verificada.
4. Avaliar os rankings com métricas de recuperação e diagnósticos de cobertura
   dos julgamentos.
5. Comparar, de forma pareada, as alterações de desempenho produzidas por cada
   tipo de reformulação e por cada estratégia.
6. Relacionar os achados às características do JurisTCU e às tendências
   relatadas na literatura, sem pressupor comparabilidade numérica direta.

## Hipótese

> Reformulações semanticamente equivalentes podem alterar o desempenho da
> recuperação, e a magnitude e a direção dessas alterações podem diferir entre
> estratégias lexicais, densas e híbridas. Como hipótese comparativa, espero
> que estratégias densas e híbridas apresentem menor queda que a estratégia
> lexical em parte das reformulações.

**A hipótese ainda não foi submetida a teste estatístico definitivo.** Há
resultados preliminares pareados sobre as 200 formulações de
`juristcu-reformulacoes-v2` (Braço B sem bootstrap/análise condensada), que
apontam variações distintas por tipo de reformulação e método; a confirmação ou
refutação formal dependerá da análise completa no TCC II.

## Fundamentação da pesquisa

Combino duas contribuições principais:

- [Fernandes et al. (2026)](https://doi.org/10.1007/s10579-025-09881-w)
  fornecem o JurisTCU, o contexto jurídico brasileiro, as consultas, os
  documentos, os julgamentos de relevância e resultados de referência em
  recuperação lexical e semântica.
- [Penha, Câmara e Hauff (2022)](https://doi.org/10.1007/978-3-030-99736-6_27)
  fornecem a principal inspiração metodológica para gerar e avaliar variações
  de consultas que preservam a necessidade informacional.

Vou adaptar o desenho experimental de Penha, Câmara e Hauff ao português
brasileiro e ao domínio jurídico do JurisTCU. A adaptação não é uma reprodução
literal: idioma, domínio, modelos, estratégias, métricas e julgamentos de
relevância impedem a transferência direta dos valores numéricos publicados.
Também distinguirei expansão documental, avaliada no artigo do JurisTCU, de
reformulação de consultas, que é o foco deste TCC.

Os autores do JurisTCU relatam ganhos superiores a 45% em P@10, R@10 e nDCG@10
com expansão documental e ganhos próximos de 70% nessas métricas com embeddings
da OpenAI para consultas curtas; os modelos baseados em BERT avaliados não
superaram o BM25 de referência. Penha, Câmara e Hauff relatam quedas médias
próximas de 20% em seus próprios experimentos. **Esses valores são resultados
publicados pelos autores, não resultados deste projeto nem previsões universais
para o JurisTCU.**

## Dados: JurisTCU

Na revisão auditada, confirmei **16.045 documentos**, **150 consultas** — 50 por
grupo G1, G2 e G3 — e **2.250 julgamentos de relevância**, com 15 documentos
julgados por consulta.

| Arquivo | Conteúdo |
| --- | --- |
| `doc.csv` | Corpus documental |
| `query.csv` | Consultas e seus grupos |
| `qrel.csv` | Julgamentos de relevância |

- **G1:** consultas reais de usuários em palavras-chave.
- **G2:** consultas sintéticas em palavras-chave.
- **G3:** perguntas completas sintéticas.

O pareamento estrutural de G2/G3 não autoriza, por si só, compartilhar
julgamentos de relevância. A auditoria encontrou conjuntos julgados diferentes
em todos os 50 pares candidatos. A triagem semântica assistida de 01/12/2026
classificou 37 pares como equivalentes e 13 como duvidosos; nenhum foi marcado
como definitivamente não equivalente. Minha revisão humana posterior aceitou
46 G2 oficiais e manteve quatro como duvidosas. Para essas quatro necessidades,
criei e validei variantes curtas derivadas de G3, com IDs próprios. Assim, a
etapa curta possui 50 necessidades elegíveis; a avaliação cruzada G2/G3 possui
46 pares oficiais elegíveis, e 37 deles formam o subconjunto concordante entre
as duas revisões. Em 01/12/2026, gerei também 50 variantes coloquiais e 50 com
ruído ortográfico e concluí uma revisão semântica assistida das 100. Em
02/12/2026, confirmei humanamente a equivalência das 100 variantes e liberei
o snapshot `juristcu-reformulacoes-v2` para comparação.

O artigo informa que cada par G2/G3 foi derivado da mesma pergunta refinada e
do mesmo documento entre os 50 mais acessados. Porém, os arquivos distribuídos
não ligam as consultas ao `KEY` do documento de origem, de modo que essa
igualdade não pode ser conferida por identificador. Não exigirei confirmação
dos autores como pré-condição; registrarei a limitação. Documentos não julgados não
serão descritos como comprovadamente irrelevantes.

Consulte [`docs/dados-e-consultas/dataset.md`](docs/dados-e-consultas/dataset.md) para proveniência, integridade,
resultados publicados e limitações de comparação. O
[histórico de validação e qrels](docs/historico/historico-validacao-e-qrels.md) reúne a
trilha metodológica e aponta para os registros humanos e de elegibilidade.

## Métodos e avaliação

| Estratégia | Configuração inicial que defini |
| --- | --- |
| **BM25** | `rank-bm25/BM25Okapi`, `k1=1.2`, `b=0.75`, `epsilon=0.25` |
| **Dense** | `intfloat/multilingual-e5-base`, vetores L2 e busca exata por cosseno |
| **Hybrid** | RRF com `k=60`, pesos iguais e rankings top-100 de BM25 e Dense |

Cada registro de `doc.csv` será uma unidade de recuperação, identificada por
`KEY`, sem *chunking*. O experimento principal usará somente `ENUNCIADO` em
todos os métodos e excluirá `EXCERTO`. A transformação compartilhada removerá
HTML, interpretará entidades, normalizará Unicode NFC e espaços e preservará
acentos, números, siglas e negações, sem correção ortográfica.

Uma auditoria de comprimento realizada em 01/12/2026, ainda como preparação de
dados e não como execução experimental, confirmou essa escolha. Com o
tokenizador do `intfloat/multilingual-e5-base` na revisão
`d128750597153bb5987e10b1c3493a34e5a4502a`, prefixo `passage:` e tokens
especiais, somente 4 de 16.045 `ENUNCIADO`s excedem 512 tokens; nenhum dos
1.651 documentos distintos presentes nos qrels excede o limite. A concatenação
`ENUNCIADO + EXCERTO`, em contraste, excederia 512 tokens em 12.569 documentos
(78,34%). Os quatro casos longos permanecerão no corpus e serão truncados pelo
Dense, com seus `KEY`s e contagens registrados. A relevância continuará sendo
avaliada por documento (`DOC_ID` dos qrels associado a `KEY`), não por trecho.

Os rankings terão profundidade 100 e a avaliação usará o top-10. As métricas
centrais serão `nDCG@10`, `Recall@10` e `MRR@10`; `Judged@10` será um diagnóstico
de cobertura. O [protocolo experimental](docs/metodologia/protocolo-experimental.md) fixa
`SCORE >= 1` para as métricas binárias e ganho `2^SCORE - 1` para nDCG@10.

As variantes planejadas são:

1. **Original / pergunta completa (G3)** — consulta de referência.
2. **Palavras-chave** — G2 oficial validada ou nova forma curta derivada de G3,
   identificada separadamente.
3. **Coloquial** — reformulação que conserva a necessidade informacional.
4. **Ruído ortográfico** — perturbação controlada sem mudança de intenção.

O desenho inicial considera 50 necessidades × 4 variantes × 3 métodos. Esse
total é planejamento, não execução realizada. A variante curta já foi validada
para as 50 necessidades. As 100 variantes restantes já foram geradas e
classificadas como equivalentes em revisão assistida, com uma perturbação em um
único token por consulta no braço de ruído. Após minha confirmação humana,
o Braço B tem 50 necessidades elegíveis e 200 formulações. O
[registro de congelamento](docs/dados-e-consultas/congelamento-conjunto-experimental.md)
documenta a liberação do snapshot `v2`.

**Protocolo v0.5 (01/12/2026):** mantém a avaliação descritiva dos grupos com seus
qrels oficiais; experimento principal com qrels G3 fixos por necessidade;
avaliação cruzada G2/G3 no subconjunto de pares oficiais validados, mantendo
cada referência fixa e os agregados separados. Judged@10 mede cobertura;
Overlap@10 é diagnóstico complementar independente dos qrels. Não produzirei
novos julgamentos jurídicos no escopo principal. A matriz, os contrastes e as
ameaças à validade estão em [protocolo experimental](docs/metodologia/protocolo-experimental.md),
e a geração das novas consultas está em
[geração e revisão das variantes](docs/dados-e-consultas/variantes-consultas.md).

A diferença absoluta pareada contra G3 será o indicador principal dos efeitos
de cada reformulação:

```text
delta_M = M_reformulada - M_G3
```

A variação relativa será complementar e calculada somente quando `M_G3 > 0`.
Planejo intervalos bootstrap de 95%, com 10.000 reamostragens pareadas por
necessidade e semente `42`; usando intervalo percentil (2,5% e 97,5%).

## Organização do repositório

```text
.
├── README.md                      # Apresentação do TCC e da pesquisa
├── AGENTS.md                      # Instruções para assistentes de programação
├── references.bib                 # Referências em BibTeX
├── requirements.txt               # Dependências diretas fixadas
├── requirements-lock.txt          # pip freeze completo do ambiente
├── docs/                          # Documentação em Markdown organizada por tema
│   ├── README.md                  # Índice navegável da documentação
│   ├── metodologia/               # decisoes.md e protocolo-experimental.md
│   ├── dados-e-consultas/         # dataset.md, pareamento-g2-g3.md e variantes-consultas.md
│   ├── experimentos/              # baseline-bm25, dense-e5, hybrid-rrf, validacao e variantes-v2-preliminar
│   ├── bibliografia/              # referencias.md
│   └── historico/                 # historico-validacao-e-qrels.md e notas arquivadas
├── data/
│   ├── README.md                  # Política e mapa dos dados
│   ├── raw/                       # CSVs originais, não versionados
│   ├── processed/                 # Dados derivados e cache de embeddings, não versionados
│   ├── validation/                # Revisões semânticas humanas/assistidas (versionadas)
│   └── manifests/                 # Manifestos experimentais e snapshots congelados (versionados)
├── src/                           # Código Python reutilizável (BM25, Dense, Hybrid, avaliação, validação, variantes)
├── scripts/                       # Aquisição, inspeção, originais (BM25/Dense/Hybrid), validação e variantes v2
├── tests/                         # Testes automatizados pequenos (132 testes)
└── results/                       # Tabelas-resumo verificáveis + runs/ (não versionada)
```

Os scripts adquirem e auditam o JurisTCU, executam BM25, Dense e Hybrid nas 150
consultas originais oficiais, realizam validação técnica independente e executam
os três métodos sobre as 200 formulações do snapshot `juristcu-reformulacoes-v2`
(`ORIGINAL_G3`, `CURTA`, `COLOQUIAL` e `RUIDO_ORTOGRAFICO`, com qrels G3 fixos).
Na execução preliminar sobre `v2` (02/12/2026), os três tipos de reformulação
reduziram as médias de `nDCG@10`, com queda mais acentuada do BM25 em
`COLOQUIAL` (`−0,1637`, vs. `−0,0473` no Dense e `−0,0654` no Hybrid) e em
`RUIDO_ORTOGRAFICO` (`−0,0629`, vs. `−0,0226` no Dense e `−0,0244` no Hybrid),
e menor variação do BM25 em `CURTA` (`−0,0243`, vs. `−0,0565` no Dense e
`−0,0683` no Hybrid). **Bootstrap, avaliação cruzada G2/G3 e análise condensada
ficam para o TCC II.** Tabelas e decisões em
[`docs/experimentos/baseline-bm25-e-avaliacao.md`](docs/experimentos/baseline-bm25-e-avaliacao.md),
[`docs/experimentos/dense-e5-e-avaliacao.md`](docs/experimentos/dense-e5-e-avaliacao.md),
[`docs/experimentos/hybrid-rrf-e-avaliacao.md`](docs/experimentos/hybrid-rrf-e-avaliacao.md),
[`docs/experimentos/validacao-dense-e-hybrid.md`](docs/experimentos/validacao-dense-e-hybrid.md),
[`docs/experimentos/variantes-v2-preliminar.md`](docs/experimentos/variantes-v2-preliminar.md)
e [`results/`](results/README.md).

```text
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m pytest -q
.venv\Scripts\python scripts\freeze_experimental_set.py --check --spec data\manifests\conjunto-experimental-v2.json
.venv\Scripts\python scripts\run_bm25_originals.py
.venv\Scripts\python scripts\run_dense_originals.py --local-files-only
.venv\Scripts\python scripts\run_hybrid_originals.py --local-files-only
.venv\Scripts\python scripts\validate_dense_hybrid.py
.venv\Scripts\python scripts\run_v2_variants_preliminary.py --local-files-only
```

## Próximos passos

- [x] Concluir a formalização administrativa da mudança de tema e enviá-la ao
  coordenador (registrado em 02/12/2026).
- [x] Aprovar com Loula a mudança de tema e o direcionamento científico em IR.
- [x] Baixar o JurisTCU, registrar revisão e inspecionar IDs e relevância.
- [x] Gerar a tabela auditável dos 50 pares candidatos G2/G3.
- [x] Executar a triagem semântica assistida e comparar os qrels dos 50 pares.
- [x] Validar humanamente os 50 pares oficiais.
- [x] Gerar e validar quatro variantes curtas para os pares mantidos como duvidosos.
- [x] Registrar a elegibilidade da etapa curta, da avaliação cruzada e do
  subconjunto concordante.
- [x] Definir a ausência da ligação `consulta -> KEY` como limitação, sem exigir
  confirmação dos autores.
- [x] Fixar qrels G3, avaliação cruzada G2/G3 e cobertura, sem novos julgamentos.
- [x] Definir e auditar a unidade de indexação: um registro por `KEY`, somente
  `ENUNCIADO`, sem *chunking* e com a mesma string limpa para BM25, Dense e
  Hybrid.
- [ ] Implementar e testar avaliação cruzada, Judged@10 e Overlap@10. Parcial:
  `Judged@10` e `Overlap@10` prontos; falta a avaliação cruzada.
- [x] Definir e registrar a geração das variantes coloquiais e com ruído
  ortográfico.
- [x] Gerar 50 variantes coloquiais e 50 com ruído e executar revisão
  semântica assistida e validação estrutural.
- [x] Congelar o snapshot `juristcu-reformulacoes-v1` com corpus, unidade de
  indexação, consultas, variantes, qrels e hashes verificáveis.
- [x] Confirmar humanamente as 100 variantes e liberar o manifesto
  `juristcu-reformulacoes-v2` para comparação.
- [x] Fixar método percentil dos intervalos bootstrap.
- [x] Fixar versões das dependências (BM25, avaliação e pilha do Dense em
  `requirements.txt` e `requirements-lock.txt`).
- [x] Fixar a revisão inicial do `intfloat/multilingual-e5-base`.
- [x] Implementar, junto com o piloto BM25, o registrador automático em
  `results/runs/`.
- [x] Implementar o baseline BM25 e executar um piloto técnico pequeno (15
  consultas oficiais) para verificar o ranking.
- [x] Implementar o pipeline de avaliação com `ir-measures` e verificar o
  alinhamento de IDs entre consultas, documentos e qrels.
- [x] Gerar rankings top-100 e top-10 do BM25 nas 150 consultas originais
  oficiais (`G1`, `G2`, `G3` separadamente) e calcular `nDCG@10`, `Recall@10`,
  `MRR@10` e `Judged@10`.
- [x] Conferir resultados do BM25 com Fernandes et al. (2026) e documentar as
  diferenças de indexação, pré-processamento, parâmetros e avaliação.
- [x] Produzir a primeira tabela de métricas e um parágrafo de interpretação do
  BM25 nas consultas originais.
- [x] Implementar o retriever Dense sobre a mesma unidade de indexação e o mesmo
  conjunto experimental do BM25 e executá-lo nas 150 consultas originais
  oficiais (`20261202T121252Z_dense_originais_832145`).
- [x] Implementar o retriever Hybrid (RRF `k=60`) sobre os top-100 de BM25 e
  Dense e executá-lo nas 150 consultas originais oficiais
  (`20261202T123115Z_hybrid_originais_2f4783`).
- [x] Validar independentemente Dense e Hybrid, seus rankings e a
  compatibilidade com o pipeline de avaliação.
- [x] Executar BM25, Dense e Hybrid nas 200 formulações de
  `juristcu-reformulacoes-v2` (Braço B preliminar — `ORIGINAL_G3`, `CURTA`,
  `COLOQUIAL` e `RUIDO_ORTOGRAFICO`), gerar a tabela comparativa preliminar e
  o parágrafo inicial de interpretação para o TCC I.
- [x] Expandir a base bibliográfica verificada (`references.bib` com 29
  referências e `docs/bibliografia/referencias.md`).
- [ ] No TCC II: executar análise estatística com bootstrap pareado (IC 95%),
  avaliação cruzada G2/G3 (46 pares / 37 concordantes), análise condensada aos
  julgados, gráficos definitivos e discussão aprofundada.
- [ ] Aprofundar continuamente as duas trilhas bibliográficas encaminhadas por Loula.

## Referências

As referências científicas e suas funções no TCC estão em
[`docs/bibliografia/referencias.md`](docs/bibliografia/referencias.md), com metadados BibTeX em
[`references.bib`](references.bib). As duas referências centrais são o artigo
do JurisTCU e o trabalho de Penha, Câmara e Hauff sobre variações de consultas.

Para a trilha das decisões e incertezas, consulte
[`docs/metodologia/decisoes.md`](docs/metodologia/decisoes.md) e
[`docs/metodologia/protocolo-experimental.md`](docs/metodologia/protocolo-experimental.md).
