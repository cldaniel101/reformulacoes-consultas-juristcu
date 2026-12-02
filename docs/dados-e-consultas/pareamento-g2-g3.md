# Revisão do pareamento candidato G2/G3

> **Status:** triagem semântica assistida preservada abaixo. Minha validação humana dos 50 pares e das quatro variantes curtas derivadas foi concluída em 01/12/2026; esta auditoria não é resultado experimental.

Eu gerei esta tabela a partir de `query.csv` do JurisTCU, revisão `3315ff726bd0870cf857623a4c88860c9c60ec6a`, usando somente a regra candidata `ID_G3 = ID_G2 + 50`. Essa regra confirma a disponibilidade e o alinhamento estrutural dos IDs, mas não demonstra que os textos preservam a mesma intenção de consulta.

As anotações versionadas ficam em `data/validation/pareamento-g2-g3-revisao.csv`; a planilha derivada completa fica em `data/processed/g2_g3_pairs_review.csv`. O script combina as anotações com `query.csv` e `qrel.csv`, sem modificar os dados originais.

## Documento de origem

[Fernandes et al. (2026)](https://doi.org/10.1007/s10579-025-09881-w) descrevem que G2 e G3 foram construídos a partir dos mesmos 50 documentos mais acessados. Para cada `ENUNCIADO`, uma pergunta gerada foi refinada e então representada em palavras-chave (G2) e como pergunta completa (G3). Isso sustenta a origem comum pretendida dos pares na ordem publicada.

Entretanto, `query.csv`, `qrel.csv` e `doc.csv` não registram a ligação entre cada consulta sintética e o `KEY` do documento usado para gerá-la. Assim, eu não consigo conferir a igualdade do identificador do documento de origem par a par apenas com os arquivos distribuídos. O campo `RANK` de `qrel.csv` pertence à seleção de candidatos para julgamento e não será tratado como identificador de origem.

## Resumo da triagem assistida

- Total de pares candidatos: **50**.
- Pendentes: **0**.
- Equivalentes: **37**.
- Duvidosos: **13**.
- Não equivalentes: **0**.

## Validação humana e elegibilidade da etapa curta

- G2 oficiais equivalentes na revisão humana: **46**.
- G2 oficiais mantidas como duvidosas: **4**.
- Novas variantes curtas derivadas de G3 e validadas: **4**.
- Concordância entre triagem assistida e revisão humana: **41/50 (82%)**.
- Necessidades elegíveis na etapa curta: **50**.
- Pares oficiais elegíveis para avaliação cruzada G2/G3: **46**.
- Pares no subconjunto concordante: **37**.
- Necessidades ainda pendentes no conjunto completo: **50**.

Os registros humanos permanecem separados da triagem assistida: [`pareamento-g2-g3-validacao-humana.csv`](../../data/validation/pareamento-g2-g3-validacao-humana.csv), [`pareamento-g2-g3-variantes-curtas-validacao-humana.csv`](../../data/validation/pareamento-g2-g3-variantes-curtas-validacao-humana.csv) e [`pareamento-g2-g3-elegibilidade-experimental.csv`](../../data/manifests/pareamento-g2-g3-elegibilidade-experimental.csv). O [histórico metodológico](../historico/historico-validacao-e-qrels.md) registra as decisões e limitações.

As variantes coloquiais e com ruído ortográfico já foram geradas, passaram por revisão assistida e foram preservadas no snapshot imutável `juristcu-reformulacoes-v1`. O conjunto principal completo continua pendente da confirmação humana dessas 100 variantes e da liberação de um manifesto integralmente validado.

## Correspondência dos julgamentos

Cada consulta tem 15 documentos julgados, mas nenhum par possui o mesmo conjunto de documentos nem os mesmos qrels completos.

- Interseção por par: **2 a 11**, com média **5.98**.
- União por par: **19 a 28**, com média **24.02**.
- Entre os **299** julgamentos compartilhados, **218** (72.91%) mantêm a mesma nota e **81** mudam de nota.
- Em **7** pares, todos os documentos compartilhados mantêm a nota; isso não torna os qrels completos iguais.
- Com `SCORE >= 1`, **0** pares têm conjuntos positivos idênticos.
- Com `SCORE >= 2`, os conjuntos positivos são idênticos somente nos pares **13, 17, 39, 41**.

Essas diferenças são compatíveis com pools e julgamentos específicos de cada formulação. Um documento ausente de um qrel é não julgado naquela consulta; a ausência não demonstra irrelevância nem discordância de nota.

## Tabela dos 50 pares

| Par | G2 (palavras-chave) | G3 (pergunta completa) | Revisão | Qrels comuns/união | Notas iguais/diferentes | Observações |
| ---: | --- | --- | --- | ---: | ---: | --- |
| 1 | `51` — concessão remunerada de uso de bens públicos modalidade | `101` — Qual é a modalidade de licitação adequada para a concessão remunerada de uso de bens públicos? | EQUIVALENTE | 5/25 | 3/2 | Mesmo objeto e mesma modalidade solicitada para a concessão remunerada de uso de bens públicos. |
| 2 | `52` — citação válida falecimento | `102` — A citação é considerada válida após o falecimento do responsável se a defesa já foi apresentada? | DUVIDOSO | 7/23 | 6/1 | G2 omite a condição material de a defesa já ter sido apresentada e pode abranger outros cenários de falecimento e citação. |
| 3 | `53` — garantia contratual patrimônio líquido mínimo | `103` — A prestação de garantia contratual é permitida juntamente com a exigência de patrimônio líquido mínimo? | EQUIVALENTE | 6/24 | 1/5 | Mesma compatibilidade entre garantia contratual e exigência de patrimônio líquido mínimo. |
| 4 | `54` — garantia de participação patrimônio líquido mínimo | `104` — A exigência de garantia de participação é permitida juntamente com a exigência de patrimônio líquido mínimo? | EQUIVALENTE | 9/21 | 1/8 | Mesma compatibilidade entre garantia de participação e patrimônio líquido mínimo. |
| 5 | `55` — despesas sem cobertura contratual multa | `105` — Quais são as consequências para os responsáveis que realizam despesas sem cobertura contratual? | DUVIDOSO | 5/25 | 3/2 | G2 explicita multa enquanto G3 pergunta por consequências em sentido mais amplo; a forma curta pode restringir a intenção. |
| 6 | `56` — uso de áreas comerciais em aeroportos pregão | `106` — O pregão é adequado para concessões de uso de áreas comerciais em aeroportos? | EQUIVALENTE | 6/24 | 4/2 | Mesmo objeto e mesma adequação do pregão para uso de áreas comerciais em aeroportos. |
| 7 | `57` — cessão das áreas comerciais de centrais públicas de abastecimento de gêneros alimentícios licitação | `107` — Quais normas devem ser observadas na cessão das áreas comerciais de centrais públicas de abastecimento de gêneros alimentícios? | DUVIDOSO | 2/28 | 2/0 | G2 direciona a licitação enquanto G3 pergunta por todas as normas aplicáveis à cessão das áreas comerciais. |
| 8 | `58` — capacidade bens pertinentes e compatíveis com o objeto da licitação comprovação | `108` — É necessário exigir ao licitante comprovar que já forneceu bens pertinentes e compatíveis com o objeto da licitação? | EQUIVALENTE | 9/21 | 8/1 | Mesma exigência de comprovação de fornecimento anterior de bens pertinentes e compatíveis. |
| 9 | `59` — extrapolação dos limites para alterações consensuais qualitativas de contratos de obras e serviços | `109` — É permitido a extrapolar os limites estabelecidos no art. 65, §§ 1º e 2º, da Lei 8.666/1993 para alterações consensuais qualitativas de contratos de obras e serviços? | EQUIVALENTE | 8/22 | 7/1 | Mesmo permissivo sobre extrapolar limites em alterações consensuais qualitativas de obras e serviços. |
| 10 | `60` — responsabilidade do gestor sucessor omissão do antecessor | `110` — Qual a responsabilidade do gestor sucessor quando o gestor antecessor omitiu o dever de prestar contas? | EQUIVALENTE | 8/22 | 6/2 | Mesma responsabilidade do gestor sucessor diante da omissão de prestação de contas pelo antecessor. |
| 11 | `61` — projeto de parceria público-privada modalidade | `111` — Qual é a modalidade de licitação utilizada para contratar serviços técnicos necessários à estruturação de projeto de parceria público-privada relativo a infraestrutura de rede de iluminação pública? | DUVIDOSO | 2/28 | 0/2 | G2 omite a contratação de serviços técnicos e o recorte de infraestrutura de iluminação pública; pode ser lido como modalidade da própria PPP. |
| 12 | `62` — objeto do certame contrato social licitante | `112` — O que acontece se não houver compatibilidade entre o objeto do certame e as atividades previstas no contrato social da empresa licitante? | DUVIDOSO | 4/26 | 3/1 | G2 não explicita incompatibilidade nem a consequência procurada e pode representar apenas uma relação genérica entre objeto e contrato social. |
| 13 | `63` — responsabilidade gestão dos recursos Fundo Municipal de Saúde | `113` — Quem é responsável pela gestão dos recursos do Fundo Municipal de Saúde? | EQUIVALENTE | 10/20 | 8/2 | Mesma identificação do responsável pela gestão dos recursos do Fundo Municipal de Saúde. |
| 14 | `64` — pesquisa de mercado orçamento fornecedores | `114` — É obrigatória pesquisa de mercado na elaboração do orçamento-base da licitação? | DUVIDOSO | 3/27 | 2/1 | G2 acrescenta fornecedores e pode sugerir uma fonte específica de orçamento; G3 pergunta pela obrigatoriedade geral da pesquisa de mercado. |
| 15 | `65` — pesquisa de preços obrigatória em licitações | `115` — A pesquisa de preços correntes no mercado é obrigatória em licitações? | EQUIVALENTE | 6/24 | 5/1 | Mesma obrigatoriedade da pesquisa de preços correntes em licitações. |
| 16 | `66` — vantajosidade adesão à ata | `116` — O que fazer para verificar a vantajosidade da adesão à ata? | EQUIVALENTE | 9/21 | 8/1 | Mesma verificação de vantajosidade na adesão à ata. |
| 17 | `67` — compensação entre acréscimos e supressões contratos administrativos | `117` — É permitida a compensação entre acréscimos e supressões nos contratos administrativos? | EQUIVALENTE | 11/19 | 10/1 | Mesma possibilidade de compensação entre acréscimos e supressões contratuais. |
| 18 | `68` — vedado restabelecimento item suprimido | `118` — Quais são as condições para que o restabelecimento total ou parcial de quantitativo de item anteriormente suprimido por aditivo contratual não configure compensação vedada pela jurisprudência do TCU? | DUVIDOSO | 2/28 | 1/1 | G2 formula uma vedação geral enquanto G3 procura as condições em que o restabelecimento não configura compensação vedada. |
| 19 | `69` — marca aquisição cartuchos | `119` — A Administração pode indicar preferência por marcas em licitações para aquisição de cartuchos de tinta? | EQUIVALENTE | 8/22 | 7/1 | Mesma possibilidade de preferência ou indicação de marca na aquisição de cartuchos. |
| 20 | `70` — SUS recursos União competência do TCU | `120` — O TCU é responsável pela fiscalização das ações e serviços de saúde pagos com recursos repassados pela União no âmbito do Sistema Único de Saúde? | EQUIVALENTE | 6/24 | 4/2 | Mesma competência fiscalizatória do TCU sobre recursos da União no SUS. |
| 21 | `71` — preços referenciais sistemas oficiais estimativa de custos | `121` — O que deve ser feito se não for possível obter preços referenciais nos sistemas oficiais para estimativa de custos em processos licitatórios? | DUVIDOSO | 3/27 | 2/1 | G2 omite a condição de impossibilidade de obter preços nos sistemas oficiais; pode buscar apenas a regra geral de preços referenciais. |
| 22 | `72` — ponderação técnica e preço | `122` — É necessária ponderação entre a pontuação técnica e a de preço em uma licitação do tipo técnica e preço? | EQUIVALENTE | 11/19 | 10/1 | Mesma necessidade de ponderação entre técnica e preço. |
| 23 | `73` — pontuação desarrazoada licitações técnica e preço | `123` — Como a pontuação desarrazoada pode limitar a competitividade nas licitações do tipo técnica e preço? | EQUIVALENTE | 5/25 | 5/0 | Mesmo efeito de pontuação desarrazoada sobre a competitividade em licitações de técnica e preço. |
| 24 | `74` — prorrogação de contrato administrativo término prazo de vigência | `124` — É possível prorrogar um contrato administrativo fora do término do prazo de vigência? | EQUIVALENTE | 5/25 | 4/1 | Mesma possibilidade de prorrogação após o término da vigência do contrato administrativo. |
| 25 | `75` — atestado de capacidade técnica serviços advocatícios conselho de fiscalização profissional | `125` — Qual é o problema na exigência de atestado de capacidade técnica para contratação de serviços advocatícios por conselho de fiscalização profissional? | EQUIVALENTE | 6/24 | 3/3 | Mesma exigência de atestado de capacidade técnica em serviços advocatícios por conselho profissional. |
| 26 | `76` — reposição de importâncias indevidamente percebidas boa-fé servidores erro escusável por órgão/entidade | `126` — É necessária reposição de importâncias indevidamente percebidas, de boa-fé, por servidores, em virtude de erro escusável de interpretação de lei por parte do órgão/entidade? | EQUIVALENTE | 9/21 | 8/1 | Mesma reposição de valores recebidos de boa-fé em razão de erro escusável de interpretação legal. |
| 27 | `77` — aquisição direta risco a saúde | `127` — É possível aquisição direta quando a falta de produto ou serviço pode colocar em risco a saúde das pessoas? | EQUIVALENTE | 6/24 | 2/4 | Mesma possibilidade de aquisição direta diante de risco à saúde pela falta de produto ou serviço. |
| 28 | `78` — pregão divulgação dos preços estimados no edital | `128` — É obrigatória a divulgação dos preços estimados no edital nos pregões para aquisição de medicamentos? | DUVIDOSO | 7/23 | 5/2 | G2 não preserva o recorte de aquisição de medicamentos e pode abranger divulgação de preços em qualquer pregão. |
| 29 | `79` — instrutor treinamento inexigibilidade de licitação | `129` — A contratação de professores, conferencistas ou instrutores para ministrar cursos de treinamento ou aperfeiçoamento de pessoal se enquadra na inexigibilidade de licitação? | EQUIVALENTE | 4/26 | 3/1 | Mesma inexigibilidade na contratação de instrutores para treinamento ou aperfeiçoamento. |
| 30 | `80` — reajuste de preços e repactuação | `130` — Qual é a diferença entre reajuste de preços e repactuação? | EQUIVALENTE | 7/23 | 3/4 | Mesma distinção entre reajuste de preços e repactuação. |
| 31 | `81` — recomposição reajuste | `131` — É possível a aplicação da recomposição mesmo após a aplicação do reajuste previsto no contrato? | DUVIDOSO | 4/26 | 2/2 | G2 omite a condição de a recomposição ocorrer após o reajuste contratual e expressa apenas uma relação genérica entre os institutos. |
| 32 | `82` — retenção de pagamentos perda da regularidade fiscal | `132` — A retenção de pagamentos é permitida em caso de perda da regularidade fiscal? | EQUIVALENTE | 5/25 | 4/1 | Mesma possibilidade de retenção de pagamentos após perda da regularidade fiscal. |
| 33 | `83` — irregulares despesas desnecessárias e anteriores à celebração do contrato | `133` — Por que despesas desnecessárias e anteriores à celebração do contrato são consideradas irregulares? | EQUIVALENTE | 7/23 | 6/1 | Mesma irregularidade de despesas desnecessárias e anteriores à celebração do contrato. |
| 34 | `84` — vínculo trabalhista ou societário pré-existente competitividade das licitantes | `134` — Como o vínculo trabalhista ou societário pré-existente afeta a competitividade das licitantes no certame licitatório? | EQUIVALENTE | 9/21 | 5/4 | Mesmo efeito de vínculo trabalhista ou societário preexistente sobre a competitividade das licitantes. |
| 35 | `85` — técnica e preço profissionais quadro permanente | `135` — É permitido atribuir pontuação a uma empresa licitante nas licitações de técnica e preço com base na posse de determinados tipos de profissionais em seu quadro permanente? | EQUIVALENTE | 2/28 | 1/1 | Mesma pontuação por profissionais no quadro permanente em licitação de técnica e preço. |
| 36 | `86` — erro material desclassificação da proposta | `136` — Um erro material deve levar à desclassificação antecipada da proposta? | EQUIVALENTE | 7/23 | 7/0 | Mesma consequência de erro material sobre a desclassificação antecipada da proposta. |
| 37 | `87` — vedação à inclusão documento habilitação diligência | `137` — Há vedação à inclusão de novo documento destinado a atestar condição de habilitação preexistente em sede de diligência? | EQUIVALENTE | 6/24 | 5/1 | Mesma possibilidade de incluir em diligência documento de habilitação relativo a condição preexistente. |
| 38 | `88` — exigência comprovação de quantitativos mínimos características semelhantes | `138` — A exigência de comprovação de quantitativos mínimos em obras ou serviços com características semelhantes é legal? | EQUIVALENTE | 8/22 | 6/2 | Mesma legalidade da exigência de quantitativos mínimos em obras ou serviços semelhantes. |
| 39 | `89` — extensão sanção de impedimento de licitar e contratar | `139` — Qual a extensão da sanção de impedimento de licitar e contratar? | EQUIVALENTE | 10/20 | 7/3 | Mesma extensão da sanção de impedimento de licitar e contratar. |
| 40 | `90` — habilitação técnico-operacional obras e serviços de engenharia | `140` — Quais documentos são exigidos para habilitação técnico-operacional em certames de obras e serviços de engenharia? | DUVIDOSO | 3/27 | 3/0 | G2 registra apenas o tema da habilitação técnico-operacional e omite que a necessidade é identificar os documentos exigidos. |
| 41 | `91` — controle adesão | `141` — Qual a finalidade do controle das autorizações de adesão? | DUVIDOSO | 2/28 | 2/0 | G2 é excessivamente genérica e omite autorizações e a finalidade do controle de adesão. |
| 42 | `92` — alvará de funcionamento habilitação jurídica | `142` — Em que situações a apresentação do alvará de funcionamento é permitida na habilitação jurídica? | EQUIVALENTE | 5/25 | 4/1 | Mesmas situações de apresentação de alvará de funcionamento na habilitação jurídica. |
| 43 | `93` — acumulação de cargo secretário municipal professor | `143` — É permitida a acumulação do cargo de secretário municipal com o cargo de professor? | EQUIVALENTE | 8/22 | 7/1 | Mesma possibilidade de acumular os cargos de secretário municipal e professor. |
| 44 | `94` — prescrição da pretensão punitiva julgamento das contas | `144` — A prescrição da pretensão punitiva do TCU afeta o julgamento das contas? | EQUIVALENTE | 6/24 | 6/0 | Mesmo efeito da prescrição da pretensão punitiva sobre o julgamento das contas. |
| 45 | `95` — Banco de Preços em Saúde referência medicamentos | `145` — O Banco de Preços em Saúde é uma referência de preços válida para a aquisição de medicamentos? | EQUIVALENTE | 9/21 | 8/1 | Mesma validade do Banco de Preços em Saúde como referência para aquisição de medicamentos. |
| 46 | `96` — alteração contratual serviços já previstos no edital | `146` — É possível a inclusão de serviços já previstos no edital em uma alteração contratual | EQUIVALENTE | 2/28 | 2/0 | Mesma possibilidade de incluir em alteração contratual serviços já previstos no edital. |
| 47 | `97` — licitação princípio da legalidade estrita afastado | `147` — O princípio da legalidade estrita pode ser afastado em favor de outros princípios no procedimento licitatório? | EQUIVALENTE | 4/26 | 3/1 | Mesmo afastamento da legalidade estrita em favor de outros princípios no procedimento licitatório. |
| 48 | `98` — renovação de contrato serviços de natureza continuada pesquisa de preços | `148` — Quais fontes devem ser prioritárias na pesquisa de preços para a renovação do contrato de serviços de natureza continuada? | EQUIVALENTE | 5/25 | 2/3 | Mesmas fontes prioritárias para pesquisa de preços na renovação de serviços continuados. |
| 49 | `99` — contratações de software cartas de exclusividade | `149` — Devem ser aceitas nas contratações de software as cartas de exclusividade emitidas pelos próprios fabricantes? | EQUIVALENTE | 2/28 | 1/1 | Mesma aceitação de cartas de exclusividade do fabricante em contratações de software. |
| 50 | `100` — assistência médica a servidores | `150` — Qual é a regra geral para a contratação de entidade para prestação de serviços de assistência médica a servidores? | DUVIDOSO | 6/24 | 3/3 | G2 expressa apenas o tema amplo da assistência médica a servidores e omite a contratação de entidade e a regra geral procurada. |

## Critério de decisão

- `EQUIVALENTE`: G2 e G3 expressam essencialmente a mesma necessidade informacional, sem diferença material de escopo, condição ou objeto.
- `DUVIDOSO`: existe ambiguidade ou diferença potencial de especificidade que exige discussão antes de incluir o par no experimento.
- `NAO_EQUIVALENTE`: há mudança material de intenção, escopo, condição ou objeto; o par não deve entrar como reformulação equivalente.

A decisão sobre equivalência não valida automaticamente o compartilhamento de qrels. Os qrels originais continuam separados. A avaliação com referência fixa só se aplica às variantes semanticamente validadas.

## Decisões metodológicas consolidadas — 01/12/2026

1. Não exigir a tabela `consulta -> KEY` como pré-condição; registrar a impossibilidade de verificar a origem documental individual.
2. A validação humana dos pares e das quatro formas curtas derivadas foi concluída antes de observar resultados. Preservar os originais e excluir do principal completo necessidades sem quatro variantes validadas.
3. Usar qrels G3 fixos no principal e avaliação cruzada G2/G3 no subconjunto com par oficial validado, conforme [protocolo v0.5](../metodologia/protocolo-experimental.md). Reportar Judged@10 e Overlap@10 separadamente.
4. Não gerar novos julgamentos jurídicos no escopo principal nem unir automaticamente notas dos qrels. Registrar a incompletude como ameaça à validade.
5. A revisão humana dos 50 pares e das quatro variantes curtas derivadas está registrada separadamente da triagem assistida. O manifesto atual define a elegibilidade da etapa curta. As 100 novas variantes e sua revisão assistida estão em registro separado; o manifesto final ainda depende de confirmação humana.
