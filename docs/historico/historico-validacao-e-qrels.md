# Histórico de decisões — validação das consultas e controle dos qrels

**Data de consolidação:** 01/12/2026  
**Autor da validação humana:** Cláudio Daniel  
**Protocolo de referência:** v0.5<br>
**Tema:** Impacto de reformulações de consultas nos resultados da recuperação de documentos jurídicos em português brasileiro.

Este registro reúne a evolução metodológica desde a auditoria dos pares G2/G3, as decisões que tomei para controlar os julgamentos de relevância, minha validação humana e a aprovação das quatro novas variantes curtas. Não representa resultados de recuperação nem aprovação individual dessas decisões por Loula. O direcionamento científico do tema já havia sido aprovado em 06/11/2026.

## 1. Origem do problema — auditoria inicial

O JurisTCU fornece 16.045 documentos, 150 consultas (50 em cada grupo G1, G2 e G3) e 2.250 julgamentos, com 15 por consulta. G1 contém consultas reais em palavras-chave; G2 contém consultas sintéticas em palavras-chave; G3 contém perguntas completas sintéticas. A regra candidata de pareamento é `ID_G3 = ID_G2 + 50`. A publicação descreve a origem comum pretendida dos pares G2/G3 a partir da mesma pergunta refinada e do mesmo documento; os CSVs não expõem a relação consulta → KEY do documento de origem. Assim, a identidade documental individual não é verificável por identificador. O campo RANK dos qrels não é um substituto dessa relação.

A triagem assistida, registrada em 01/12/2026 no commit `b54df3adf28ffd0d79cd46171c58ba36d0a391b6`, encontrou:

- 37 pares inicialmente equivalentes; 13 duvidosos (2, 5, 7, 11, 12, 14, 18, 21, 28, 31, 40, 41 e 50); nenhum definitivamente não equivalente.
- Interseção de 2 a 11 documentos julgados por par (média 5,98); união de 19 a 28 (média 24,02).
- 299 julgamentos compartilhados: 218 notas iguais (72,91%) e 81 diferentes (27,09%). Nenhum par possui qrels completos idênticos.
- Com SCORE ≥ 1, nenhum par tem o mesmo conjunto de positivos; com SCORE ≥ 2, somente os pares 13, 17, 39 e 41 apresentam conjuntos positivos idênticos, conforme a auditoria versionada.

Essas estatísticas provêm da auditoria anterior do repositório, não de nova execução sobre os CSVs brutos nesta consolidação. A triagem semântica assistida original permanece preservada.

### Problema científico identificado

A comparação direta entre G2 e G3 com seus próprios qrels altera ao mesmo tempo a formulação da consulta e a referência de relevância. Uma diferença na métrica pode decorrer de mudança no ranking, da cobertura ou das notas dos julgamentos, ou da interação desses fatores. Uma reformulação que altera a necessidade informacional também não constitui uma intervenção textual semanticamente equivalente. Por isso, separei três dimensões: variação textual (objeto da pesquisa), variação semântica (controle de validade) e variação de julgamentos (controle de avaliação).

## 2. Decisões metodológicas consolidadas — protocolos v0.4 e v0.5

As decisões foram registradas no commit `a9c40a4671899fa1fbe32b63cd8e3c3722d512da` em 01/12/2026. Mantive o tema, a questão de pesquisa, o corpus, os três recuperadores e as métricas centrais.

| Questão | Decisão | Fundamentação |
| --- | --- | --- |
| Origem documental | Não condicionar a análise à obtenção da tabela consulta → KEY dos autores. | A origem comum pretendida e o alinhamento estrutural são evidências de pareamento candidato, não comprovação documental. Registrar a limitação. |
| Validação semântica | Revisar os 50 pares e todas as variantes antes de observar resultados. | Preservar intenção, entidades, condições, exceções, escopo e polaridade; evitar seleção baseada no desempenho. |
| Pares não validados | Gerar nova variante curta a partir de G3, com ID próprio; preservar G2 oficial. | Manter a necessidade informacional sem alterar o benchmark. Excluir do conjunto completo somente se não for possível validar as quatro formulações. |
| Qrels principais | G3 fixos por necessidade informacional. | A mesma referência permite comparar o impacto das reformulações mantendo o gabarito constante; não se presume que G3 seja mais correto ou exaustivo. |
| Sensibilidade aos julgamentos | Avaliar os mesmos rankings com qrels G2 e G3 fixos, em análises separadas, apenas nos pares oficiais semanticamente aceitos. | Identificar quanto as conclusões dependem da referência; comparar amostras iguais e registrar interação. |
| Novos julgamentos jurídicos | Fora do escopo principal; sem união automática, máximo, mínimo ou média das notas. | Preservar viabilidade e integridade dos julgamentos disponíveis; não inferir irrelevância de ausência. |
| Cobertura | Judged@10; ganho zero operacional para não julgados nas métricas principais; avaliação condensada complementar. | Diagnosticar incompletude e viés de pooling, não eliminar esses vieses. |
| Estabilidade | Overlap@10 complementar, independente de qrels. | Separar mudança de documentos recuperados da qualidade medida por relevância. |
| Estatística | Deltas absolutos pareados contra G3; bootstrap percentil 95%, 10.000 reamostragens por necessidade, semente 42. | Não tratar avaliações consulta–método como independentes; variação relativa somente para referência positiva. |

### Avaliação em três braços

- **A — Descritivo:** 150 consultas oficiais (G1, G2 e G3), cada uma com seus próprios qrels. Não interpretar diferenças entre grupos como efeito isolado da reformulação. Com três métodos, 450 combinações consulta–método planejadas; rankings podem ser reaproveitados.
- **B — Principal:** quatro formulações por necessidade (G3, palavras-chave, coloquial, ruído ortográfico), avaliadas com qrels G3 fixos, nos mesmos métodos e mesma amostra validada. Meta: 50 × 4 × 3 = 600 combinações consulta–método; não é número de treinamentos nem de execuções já realizadas.
- **C — Sensibilidade:** usar os mesmos rankings e as referências G2 e G3 separadamente, apenas no subconjunto cujo G2 oficial foi aceito. Recalcular os resultados principais no mesmo subconjunto para comparação justa.

Matriz de avaliação cruzada para cada método, par e métrica:

| Ranking | Qrels G3 | Qrels G2 |
| --- | --- | --- |
| G3 | A | B |
| G2 oficial | C | D |

- Efeito da reformulação sob G3: C − A; sob G2: D − B.
- Efeito da mudança do gabarito com ranking G3 fixo: B − A; com ranking G2 fixo: D − C.
- Interação: (D − B) − (C − A).
- Contraste convencional D − A = (C − A) + (D − C), ou (B − A) + (D − B). A decomposição depende do caminho na presença de interação; não representa uma parcela causal universal.

### Configurações mantidas

BM25 (rank-bm25/BM25Okapi, k1=1,2, b=0,75, epsilon=0,25), Dense (intfloat/multilingual-e5-base, busca exata por cosseno e normalização L2), Hybrid (RRF, k=60, pesos iguais, top-100 de cada método). Unidade: KEY, apenas ENUNCIADO, sem chunking. Limpeza conservadora conforme protocolo; sem correção ortográfica ou expansão. Empates por KEY. Rankings top-100, avaliação top-10. nDCG@10 prioritária com ganho 2^SCORE − 1; Recall@10 e MRR@10 com SCORE ≥ 1, sensibilidade binária SCORE ≥ 2. Judged@10 = julgados no top-10 / 10 (inclusive nota zero); Overlap@10 = interseção dos IDs no top-10 / 10. Na avaliação condensada, remover não julgados do ranking top-100 e avaliar os primeiros dez julgados na ordem preservada; relatar comprimento e cobertura. Essas definições devem ser testadas na implementação; a auditoria não constitui uma execução de recuperação.

## 3. Minha revisão humana dos 50 pares — 01/12/2026

Revisei as consultas G2 e G3 lado a lado, com três classificações (EQUIVALENTE, DUVIDOSO, NAO_EQUIVALENTE). A interface de revisão não exibia as classificações do Codex durante o preenchimento; porém, tive contato anterior com a triagem e com exemplos, portanto não caracterizo o processo como completamente cego ou independente. Registrei justificativas nos casos em que considerei necessário. As justificativas representam minha avaliação, não verificações jurídicas independentes. A ausência de justificativa textual não foi preenchida artificialmente.

| Classificação | Triagem assistida | Revisão humana |
| --- | ---: | ---: |
| EQUIVALENTE | 37 | 46 |
| DUVIDOSO | 13 | 4 |
| NAO_EQUIVALENTE | 0 | 0 |
| Total | 50 | 50 |

| Codex / revisão humana | EQUIVALENTE | DUVIDOSO |
| --- | ---: | ---: |
| EQUIVALENTE | 37 | 0 |
| DUVIDOSO | 9 | 4 |

Concordância observada: 41/50 (82%); divergência: 9/50 (18%). Não é medida de concordância entre dois especialistas independentes e não comprova validade semântica objetiva. As nove divergências foram DUVIDOSO → EQUIVALENTE: **5, 7, 12, 18, 21, 31, 40, 41 e 50**. Mantive integralmente as classificações e justificativas submetidas no arquivo de revisão humana, separado da triagem assistida.

### Divergências — síntese interpretativa (não substitui as justificativas originais)

| Par | Tema | Motivo resumido da aceitação humana |
| --- | --- | --- |
| 5 | Despesas sem cobertura contratual | Multa entendida como penalidade típica da controvérsia. |
| 7 | Cessão de áreas comerciais de centrais de abastecimento | Licitação entendida como convergente com as normas procuradas. |
| 12 | Objeto do certame e contrato social | Termos identificam os elementos centrais da controvérsia. |
| 18 | Restabelecimento de item suprimido | Termos remetem à compensação vedada e às suas condições. |
| 21 | Preços referenciais em sistemas oficiais | Termos remetem à pesquisa subsidiária na ausência de referências oficiais. |
| 31 | Recomposição e reajuste | Termos identificam a controvérsia sobre a coexistência dos institutos. |
| 40 | Habilitação técnico-operacional | Instituto e domínio delimitam a busca. |
| 41 | Controle de adesão | Expressão entendida como referente ao controle das autorizações de adesão. |
| 50 | Assistência médica a servidores | Objeto entendido como referente à contratação de serviços de saúde funcional. |

Algumas justificativas recorrem à expectativa de encontrar a mesma tese jurisprudencial. Isso é uma hipótese interpretativa de equivalência, e não prova de que os recuperadores produzirão a mesma resposta ou ranking. Como diagnóstico adicional, o manifesto identifica os 37 pares classificados como equivalentes por ambas as revisões. Compararei, separadamente e de forma descritiva, a sensibilidade dos resultados nos 46 pares oficiais aceitos e nesse subconjunto de 37, sem substituir a amostra principal nem selecionar pares após observar métricas.

## 4. Quatro pares duvidosos e novas variantes aprovadas — 01/12/2026

Os pares 2, 11, 14 e 28 permaneceram duvidosos na revisão humana. Criei novas formas curtas derivadas de G3. Os textos oficiais e suas classificações permanecem inalterados; as novas variantes foram avaliadas separadamente e todas foram aprovadas como EQUIVALENTE. A redação do par 2 foi ajustada por mim durante a validação, removendo “já”. As quatro justificativas adicionais foram deixadas vazias por mim.

| Par | ID G2 | ID G3 | Motivo da dúvida inicial |
| --- | --- | --- | --- |
| 2 | 52 | 102 | Ausência da condição de defesa previamente apresentada. |
| 11 | 61 | 111 | Contratação de serviços técnicos preparatórios versus modalidade da PPP. |
| 14 | 64 | 114 | Pesquisa com fornecedores versus obrigatoriedade da pesquisa de mercado. |
| 28 | 78 | 128 | Ausência do recorte de aquisição de medicamentos. |

| ID derivado | Variante curta validada |
| --- | --- |
| G3_102_CURTA_DERIVADA | validade citação falecimento responsável defesa apresentada |
| G3_111_CURTA_DERIVADA | modalidade licitação contratação serviços técnicos estruturação projeto PPP infraestrutura iluminação pública |
| G3_114_CURTA_DERIVADA | obrigatoriedade pesquisa de mercado elaboração orçamento-base licitação |
| G3_128_CURTA_DERIVADA | obrigatoriedade divulgação preços estimados edital pregão aquisição medicamentos |

Procedimento de geração: propostas assistidas por ChatGPT a partir do texto G3, revisadas e aceitas por mim; nenhuma recuperação ou métrica foi utilizada na escolha. Não houve registro de prompt automatizado, semente ou parâmetros de amostragem para essas quatro propostas manuais assistidas. A reprodução se apoia no texto final versionado e na trilha de validação, sem inventar metadados não disponíveis. Cada variante derivada usa qrels G3 como referência; não herda qrels G2.

### Variantes coloquiais e com ruído — revisão assistida de 01/12/2026

Gerei 50 variantes coloquiais e 50 variantes com ruído ortográfico a partir de
G3, sem consultar qrels, rankings ou métricas. Nas coloquiais, preservei
intenção, entidades, condições, exceções, escopo e polaridade. No ruído,
mantive o texto G3 e alterei exatamente um token por consulta: 27 deleções de
caractere, 15 transposições adjacentes, sete remoções de diacrítico e uma
duplicação de caractere. A distribuição é uma escolha de controle, não uma
estimativa de erros reais de usuários.

As 100 variantes foram classificadas como equivalentes em revisão semântica
assistida e passaram por validação estrutural automatizada. O Codex auxiliou a
geração e a revisão; portanto, essa conferência não é independente nem humana.
O registro usa `ASSISTIDA_NAO_HUMANA` e mantém `VALIDACAO_HUMANA=PENDENTE`.
Minha confirmação humana continua obrigatória antes de congelar o manifesto e
observar rankings ou métricas. O procedimento completo está em
[`../dados-e-consultas/variantes-consultas.md`](../dados-e-consultas/variantes-consultas.md).

## 5. Elegibilidade experimental consolidada

| Conjunto | Amostra | Estado |
| --- | ---: | --- |
| A — consultas oficiais | 150 consultas | Dados disponíveis; recuperação não executada |
| B — etapa de palavras-chave | 50 necessidades (46 G2 oficiais + 4 derivadas de G3) | Validação de palavras-chave concluída |
| B — conjunto completo de quatro variantes | Meta de 50 necessidades / 200 consultas | 100 variantes geradas e revisadas de forma assistida; confirmação humana e congelamento pendentes |
| C — avaliação cruzada | 46 pares oficiais aceitos | Elegibilidade definida; implementação e execução pendentes |
| Diagnóstico adicional | 37 pares concordantes como equivalentes | Subconjunto definido; análise pendente |

Os quatro pares cujas consultas curtas foram substituídas não participam da avaliação cruzada com os qrels G2 oficiais. O status do experimento principal completo permanece pendente para todas as 50 necessidades. Não confundir os 50 pares da etapa curta com a aprovação de 200 consultas nem com a execução de 600 avaliações.

## 6. Rastreabilidade e arquivos

Após a reorganização estrutural de 01/12/2026, os CSVs de auditoria e manifestos
passaram a residir em `data/validation/` e `data/manifests/` (preservados byte a
byte, com os mesmos hashes SHA-256):

- [`data/validation/pareamento-g2-g3-revisao.csv`](../../data/validation/pareamento-g2-g3-revisao.csv): triagem assistida original (50 registros), manter sem alterações.
- [`data/validation/pareamento-g2-g3-validacao-humana.csv`](../../data/validation/pareamento-g2-g3-validacao-humana.csv): revisão humana dos pares oficiais (50 registros, com data de submissão e justificativas originais).
- [`data/validation/pareamento-g2-g3-variantes-curtas-validacao-humana.csv`](../../data/validation/pareamento-g2-g3-variantes-curtas-validacao-humana.csv): quatro variantes derivadas, com IDs próprios e referência G3.
- [`data/manifests/pareamento-g2-g3-elegibilidade-experimental.csv`](../../data/manifests/pareamento-g2-g3-elegibilidade-experimental.csv): manifesto de elegibilidade da etapa curta (50 registros), origem da variante, referências de qrels, elegibilidade cruzada e subconjunto de concordância; foi preservado como registro da etapa v0.4.
- [`data/validation/variantes-coloquiais-ruido-validacao-assistida.csv`](../../data/validation/variantes-coloquiais-ruido-validacao-assistida.csv): 100 variantes derivadas, checklists, justificativas e metadados da revisão assistida; não é o manifesto final congelado.
- [`docs/dados-e-consultas/variantes-consultas.md`](../dados-e-consultas/variantes-consultas.md): protocolo, instruções, parâmetros disponíveis, decisões e limitações da geração.

Todos os CSVs de validação foram conferidos pelas chaves aplicáveis
(`NUMERO_PAR`, `ID_G2`, `ID_G3` e `ID_VARIANTE`), contagens, classificações e
referências de qrels. Os arquivos de origem foram preservados byte a byte nesta
consolidação. Não foram executados retrievers, testes do código de recuperação
nem nova auditoria dos CSVs brutos do JurisTCU.

### SHA-256 dos arquivos conferidos

- `pareamento-g2-g3-revisao.csv`: `22f384a715442a7a9f44feb4403d706c6257e8317576f36d7907cfc37c7e298e`
- `pareamento-g2-g3-validacao-humana.csv`: `9e935aa64a8e927be659d0c80b58ccaec1bbf8e290334774da063a72710809d0`
- `pareamento-g2-g3-variantes-curtas-validacao-humana.csv`: `107ab4cec385e1d8ed87af0ce0d0a0358a7fb04917270e78ea54ea443699a40a`
- `pareamento-g2-g3-elegibilidade-experimental.csv`: `9c33c7b253391de9e02ce3ff6efb3cf95144da3e2c2306043ac74b3301d1e4ee`
- `variantes-coloquiais-ruido-validacao-assistida.csv`: `8c0a1050454fedb136cac7872664f77a291a965b3085c139313ee24738e1d9b9`

## 7. Checklist atualizado

- [x] Auditar estrutura do JurisTCU e registrar revisão/IDs.
- [x] Construir tabela dos 50 pares candidatos.
- [x] Realizar triagem semântica assistida e auditoria de qrels.
- [x] Definir tratamento da ausência da ligação consulta → KEY.
- [x] Consolidar protocolo v0.4: qrels G3 fixos, avaliação cruzada, cobertura e não criação de novos julgamentos.
- [x] Validar humanamente todos os 50 pares oficiais.
- [x] Gerar e validar as quatro novas variantes curtas.
- [x] Registrar separadamente as revisões humana e assistida; comparar e identificar divergências.
- [x] Definir elegibilidade da etapa curta, cruzada e subconjunto de concordância.
- [x] Incorporar os três CSVs e este histórico à documentação local versionável.
- [ ] Criar o commit, enviar ao repositório remoto e sincronizar o checklist do Notion (a confirmar por gravação).
- [x] Definir e documentar o procedimento de geração, os parâmetros disponíveis e a revisão assistida das variantes coloquiais e ortográficas.
- [x] Gerar 50 variantes coloquiais e 50 com ruído ortográfico e validar sua estrutura.
- [ ] Confirmar humanamente as 100 variantes antes de observar rankings ou métricas.
- [ ] Consolidar e congelar manifesto final, amostras, versões das dependências, revisão do modelo e configurações antes da comparação.
- [ ] Implementar e testar métricas, avaliação cruzada, cobertura, Overlap@10, bootstrap e registrador automático.
- [ ] Implementar piloto BM25; posteriormente Dense e Hybrid.
- [ ] Executar e analisar os experimentos; produzir tabelas e discussão de resultados.
- [ ] Retomar a subseção “Validação do pareamento das consultas e ameaças à validade experimental” na redação do TCC.

## 8. Subsídios para a redação acadêmica (rascunho metodológico)

Para investigar os efeitos de reformulações textuais que preservam a necessidade informacional, foi realizada uma revisão dos pares G2/G3 do JurisTCU. A auditoria identificou que, embora a construção do benchmark descreva uma origem documental comum pretendida, os conjuntos de julgamentos de relevância disponíveis para as duas formulações não coincidem. Essa característica compromete uma interpretação direta das diferenças entre métricas calculadas com os qrels próprios de cada consulta, uma vez que a reformulação e a referência de relevância variam simultaneamente.

A triagem assistida inicial classificou 37 dos 50 pares como equivalentes e 13 como duvidosos. A revisão humana subsequente classificou 46 como equivalentes e manteve quatro como duvidosos. Para estes últimos, foram construídas e validadas novas variantes curtas a partir das consultas G3, preservando as consultas oficiais e atribuindo identificadores distintos às derivações. Desse modo, as 50 necessidades informacionais possuem uma variante curta aceita. As variantes coloquiais e ortográficas também foram geradas e revisadas de forma assistida, mas o conjunto completo depende de sua confirmação humana e do congelamento do manifesto.

O protocolo principal estabelece os julgamentos de G3 como referência fixa por necessidade informacional. Complementarmente, prevê uma avaliação cruzada dos qrels G2 e G3 para os 46 pares oficiais aceitos e o diagnóstico de cobertura por Judged@10. Essa estratégia permite examinar a variação de desempenho sob uma referência constante e a sensibilidade à escolha do gabarito, sem pressupor que os julgamentos disponíveis sejam exaustivos. A ausência de identificadores de origem por consulta, a incompletude dos julgamentos, a natureza interpretativa da revisão semântica e o recorte jurídico do TCU serão explicitados como ameaças à validade.

**Nota:** este texto descreve auditoria e preparação concluídas e protocolo de avaliação planejado. Atualizar os tempos verbais somente após execução verificável. Não afirmar que a fixação de qrels elimina todo viés nem que a concordância comprova a equivalência de modo objetivo.

## 9. Referências e trilha histórica

- Fernandes et al. (2026). JurisTCU: a Brazilian Portuguese information retrieval dataset with query relevance judgments. https://doi.org/10.1007/s10579-025-09881-w
- Penha, Câmara e Hauff (2022). Evaluating the Robustness of Retrieval Pipelines with Query Variation Generators. https://doi.org/10.1007/978-3-030-99736-6_27
- Dataset: https://huggingface.co/datasets/LeandroRibeiro/JurisTCU
- Auditoria inicial: https://github.com/cldaniel101/reformulacoes-consultas-juristcu/commit/b54df3adf28ffd0d79cd46171c58ba36d0a391b6
- Protocolo v0.4: https://github.com/cldaniel101/reformulacoes-consultas-juristcu/commit/a9c40a4671899fa1fbe32b63cd8e3c3722d512da
