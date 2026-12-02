# Revisão humana das variantes coloquiais e ortográficas

**Revisão concluída em 02/12/2026.** Li e aceitei as 100 variantes listadas
abaixo. Registrei minha decisão `EQUIVALENTE` para cada ID no
[CSV de validação humana](../../data/validation/variantes-coloquiais-ruido-validacao-humana.csv).
Os campos em branco abaixo compõem o roteiro que usei na leitura.

Preciso revisar **100 variantes do snapshot `juristcu-reformulacoes-v1`**, duas por consulta G3 de 101 a 150. Uso a G3 como referência e registro uma decisão para cada variante. As formas curtas já passaram pela revisão humana. Nesta etapa, uso apenas os textos e mantenho a revisão cega aos rankings e às métricas.

## Como revisar

1. Leio a G3 e comparo separadamente cada variante com os seis critérios abaixo.
2. Na **coloquial**, confiro se a linguagem ficou mais cotidiana e se a pergunta continua pedindo a mesma informação.
3. No **ruído ortográfico**, confiro a palavra indicada. A mudança deve afetar exatamente um token, que precisa continuar reconhecível. Confiro também a preservação de números, siglas, negações e referências legais.
4. Preencho cada campo **Decisão** com `EQUIVALENTE`, `DUVIDOSO` ou `NAO_EQUIVALENTE`. Se houver dúvida ou rejeição, anoto qual critério foi afetado e o trecho que motivou a decisão. Se tiver uma sugestão de correção, registro em **Observação** para revisão posterior.

Preencho o nome e a data ao concluir. Se uma variante precisar de substituição, registro a nova versão com ID próprio e reviso novamente. Se alguma das quatro formulações de uma necessidade ficar sem validação, registro o motivo para excluir essa necessidade da amostra principal completa.

- **Revisor** `___`
- **Data da revisão** `____-__-__`

## Seis critérios de equivalência

- **Intenção** — A variante pede a mesma informação jurídica?
- **Entidades** — Mantém os mesmos sujeitos, órgãos, institutos, objetos e referências pertinentes?
- **Condições** — Mantém os requisitos, circunstâncias, prazos e demais qualificadores?
- **Exceções** — Mantém as ressalvas e as hipóteses em que a regra muda?
- **Escopo** — Abrange os mesmos casos e mantém o mesmo grau de generalidade?
- **Polaridade** — Preserva negações, permissões, proibições e obrigações?

Consulte o [protocolo de geração e revisão](variantes-consultas.md) e o [registro de origem das variantes](../../data/validation/variantes-coloquiais-ruido-validacao-assistida.csv).

## Blocos de revisão


- [G3 101 a 110](#g3-101-a-110)
- [G3 111 a 120](#g3-111-a-120)
- [G3 121 a 130](#g3-121-a-130)
- [G3 131 a 140](#g3-131-a-140)
- [G3 141 a 150](#g3-141-a-150)

## G3 101 a 110

### G3 101

**Original G3** — Qual é a modalidade de licitação adequada para a concessão remunerada de uso de bens públicos?

**Coloquial** `G3_101_COLOQUIAL_DERIVADA`

Qual tipo de licitação deve ser usado para conceder, em troca de pagamento, o uso de bens públicos?

- **Decisão** `___`
- **Observação**

**Ruído ortográfico** `G3_101_RUIDO_DERIVADA`

Qual é a modalidade de licitaçao adequada para a concessão remunerada de uso de bens públicos?

Alteração registrada — `licitação` → `licitaçao` (remoção de diacrítico).

- **Decisão** `___`
- **Observação**

### G3 102

**Original G3** — A citação é considerada válida após o falecimento do responsável se a defesa já foi apresentada?

**Coloquial** `G3_102_COLOQUIAL_DERIVADA`

Se o responsável morreu, mas a defesa já tinha sido apresentada, a citação continua válida?

- **Decisão** `___`
- **Observação**

**Ruído ortográfico** `G3_102_RUIDO_DERIVADA`

A citação é considerada válida após o faleciemnto do responsável se a defesa já foi apresentada?

Alteração registrada — `falecimento` → `faleciemnto` (transposição adjacente).

- **Decisão** `___`
- **Observação**

### G3 103

**Original G3** — A prestação de garantia contratual é permitida juntamente com a exigência de patrimônio líquido mínimo?

**Coloquial** `G3_103_COLOQUIAL_DERIVADA`

Pode exigir garantia contratual e patrimônio líquido mínimo ao mesmo tempo?

- **Decisão** `___`
- **Observação**

**Ruído ortográfico** `G3_103_RUIDO_DERIVADA`

A prestação de garantia contrattual é permitida juntamente com a exigência de patrimônio líquido mínimo?

Alteração registrada — `contratual` → `contrattual` (duplicação de caractere).

- **Decisão** `___`
- **Observação**

### G3 104

**Original G3** — A exigência de garantia de participação é permitida juntamente com a exigência de patrimônio líquido mínimo?

**Coloquial** `G3_104_COLOQUIAL_DERIVADA`

Pode exigir garantia para participar da licitação e patrimônio líquido mínimo ao mesmo tempo?

- **Decisão** `___`
- **Observação**

**Ruído ortográfico** `G3_104_RUIDO_DERIVADA`

A exigência de garantia de particpação é permitida juntamente com a exigência de patrimônio líquido mínimo?

Alteração registrada — `participação` → `particpação` (deleção de caractere).

- **Decisão** `___`
- **Observação**

### G3 105

**Original G3** — Quais são as consequências para os responsáveis que realizam despesas sem cobertura contratual?

**Coloquial** `G3_105_COLOQUIAL_DERIVADA`

O que acontece com os responsáveis que fazem despesas sem cobertura de contrato?

- **Decisão** `___`
- **Observação**

**Ruído ortográfico** `G3_105_RUIDO_DERIVADA`

Quais são as consequências para os resposáveis que realizam despesas sem cobertura contratual?

Alteração registrada — `responsáveis` → `resposáveis` (deleção de caractere).

- **Decisão** `___`
- **Observação**

### G3 106

**Original G3** — O pregão é adequado para concessões de uso de áreas comerciais em aeroportos?

**Coloquial** `G3_106_COLOQUIAL_DERIVADA`

Dá para usar pregão na concessão de áreas comerciais em aeroportos?

- **Decisão** `___`
- **Observação**

**Ruído ortográfico** `G3_106_RUIDO_DERIVADA`

O pregão é adequado para concesões de uso de áreas comerciais em aeroportos?

Alteração registrada — `concessões` → `concesões` (deleção de caractere).

- **Decisão** `___`
- **Observação**

### G3 107

**Original G3** — Quais normas devem ser observadas na cessão das áreas comerciais de centrais públicas de abastecimento de gêneros alimentícios?

**Coloquial** `G3_107_COLOQUIAL_DERIVADA`

Quais regras precisam ser seguidas para ceder áreas comerciais de centrais públicas de abastecimento de alimentos?

- **Decisão** `___`
- **Observação**

**Ruído ortográfico** `G3_107_RUIDO_DERIVADA`

Quais normas devem ser obsevradas na cessão das áreas comerciais de centrais públicas de abastecimento de gêneros alimentícios?

Alteração registrada — `observadas` → `obsevradas` (transposição adjacente).

- **Decisão** `___`
- **Observação**

### G3 108

**Original G3** — É necessário exigir ao licitante comprovar que já forneceu bens pertinentes e compatíveis com o objeto da licitação?

**Coloquial** `G3_108_COLOQUIAL_DERIVADA`

É preciso exigir que o licitante prove que já forneceu bens pertinentes e compatíveis com o objeto licitado?

- **Decisão** `___`
- **Observação**

**Ruído ortográfico** `G3_108_RUIDO_DERIVADA`

É necessário exigir ao licitatne comprovar que já forneceu bens pertinentes e compatíveis com o objeto da licitação?

Alteração registrada — `licitante` → `licitatne` (transposição adjacente).

- **Decisão** `___`
- **Observação**

### G3 109

**Original G3** — É permitido a extrapolar os limites estabelecidos no art. 65, §§ 1º e 2º, da Lei 8.666/1993 para alterações consensuais qualitativas de contratos de obras e serviços?

**Coloquial** `G3_109_COLOQUIAL_DERIVADA`

Dá para ultrapassar os limites do art. 65, §§ 1º e 2º, da Lei 8.666/1993 em alterações qualitativas de contratos de obras e serviços feitas por acordo?

- **Decisão** `___`
- **Observação**

**Ruído ortográfico** `G3_109_RUIDO_DERIVADA`

É permitido a extrapolar os limites estabelecids no art. 65, §§ 1º e 2º, da Lei 8.666/1993 para alterações consensuais qualitativas de contratos de obras e serviços?

Alteração registrada — `estabelecidos` → `estabelecids` (deleção de caractere).

- **Decisão** `___`
- **Observação**

### G3 110

**Original G3** — Qual a responsabilidade do gestor sucessor quando o gestor antecessor omitiu o dever de prestar contas?

**Coloquial** `G3_110_COLOQUIAL_DERIVADA`

Qual é a responsabilidade de quem assume a gestão quando o gestor anterior não prestou contas como deveria?

- **Decisão** `___`
- **Observação**

**Ruído ortográfico** `G3_110_RUIDO_DERIVADA`

Qual a responsabilidade do gestor sucessor quando o gestor antecesor omitiu o dever de prestar contas?

Alteração registrada — `antecessor` → `antecesor` (deleção de caractere).

- **Decisão** `___`
- **Observação**

## G3 111 a 120

### G3 111

**Original G3** — Qual é a modalidade de licitação utilizada para contratar serviços técnicos necessários à estruturação de projeto de parceria público-privada relativo a infraestrutura de rede de iluminação pública?

**Coloquial** `G3_111_COLOQUIAL_DERIVADA`

Qual modalidade de licitação deve ser usada para contratar os serviços técnicos necessários à estruturação de uma PPP de infraestrutura da rede de iluminação pública?

- **Decisão** `___`
- **Observação**

**Ruído ortográfico** `G3_111_RUIDO_DERIVADA`

Qual é a modalidade de licitação utilizada para contratar serviços técnicos necessáros à estruturação de projeto de parceria público-privada relativo a infraestrutura de rede de iluminação pública?

Alteração registrada — `necessários` → `necessáros` (deleção de caractere).

- **Decisão** `___`
- **Observação**

### G3 112

**Original G3** — O que acontece se não houver compatibilidade entre o objeto do certame e as atividades previstas no contrato social da empresa licitante?

**Coloquial** `G3_112_COLOQUIAL_DERIVADA`

O que ocorre quando o objeto da licitação não combina com as atividades previstas no contrato social da empresa licitante?

- **Decisão** `___`
- **Observação**

**Ruído ortográfico** `G3_112_RUIDO_DERIVADA`

O que acontece se não houver compatibilidae entre o objeto do certame e as atividades previstas no contrato social da empresa licitante?

Alteração registrada — `compatibilidade` → `compatibilidae` (deleção de caractere).

- **Decisão** `___`
- **Observação**

### G3 113

**Original G3** — Quem é responsável pela gestão dos recursos do Fundo Municipal de Saúde?

**Coloquial** `G3_113_COLOQUIAL_DERIVADA`

Quem cuida da gestão dos recursos do Fundo Municipal de Saúde?

- **Decisão** `___`
- **Observação**

**Ruído ortográfico** `G3_113_RUIDO_DERIVADA`

Quem é resposnável pela gestão dos recursos do Fundo Municipal de Saúde?

Alteração registrada — `responsável` → `resposnável` (transposição adjacente).

- **Decisão** `___`
- **Observação**

### G3 114

**Original G3** — É obrigatória pesquisa de mercado na elaboração do orçamento-base da licitação?

**Coloquial** `G3_114_COLOQUIAL_DERIVADA`

É obrigatório fazer pesquisa de mercado para montar o orçamento-base da licitação?

- **Decisão** `___`
- **Observação**

**Ruído ortográfico** `G3_114_RUIDO_DERIVADA`

É obrigaória pesquisa de mercado na elaboração do orçamento-base da licitação?

Alteração registrada — `obrigatória` → `obrigaória` (deleção de caractere).

- **Decisão** `___`
- **Observação**

### G3 115

**Original G3** — A pesquisa de preços correntes no mercado é obrigatória em licitações?

**Coloquial** `G3_115_COLOQUIAL_DERIVADA`

É obrigatório pesquisar os preços praticados no mercado em uma licitação?

- **Decisão** `___`
- **Observação**

**Ruído ortográfico** `G3_115_RUIDO_DERIVADA`

A pesquisa de preços corentes no mercado é obrigatória em licitações?

Alteração registrada — `correntes` → `corentes` (deleção de caractere).

- **Decisão** `___`
- **Observação**

### G3 116

**Original G3** — O que fazer para verificar a vantajosidade da adesão à ata?

**Coloquial** `G3_116_COLOQUIAL_DERIVADA`

Como verificar se vale a pena aderir à ata?

- **Decisão** `___`
- **Observação**

**Ruído ortográfico** `G3_116_RUIDO_DERIVADA`

O que fazer para verificar a vantajosiade da adesão à ata?

Alteração registrada — `vantajosidade` → `vantajosiade` (deleção de caractere).

- **Decisão** `___`
- **Observação**

### G3 117

**Original G3** — É permitida a compensação entre acréscimos e supressões nos contratos administrativos?

**Coloquial** `G3_117_COLOQUIAL_DERIVADA`

Pode compensar acréscimos e supressões em contratos administrativos?

- **Decisão** `___`
- **Observação**

**Ruído ortográfico** `G3_117_RUIDO_DERIVADA`

É permitida a compesação entre acréscimos e supressões nos contratos administrativos?

Alteração registrada — `compensação` → `compesação` (deleção de caractere).

- **Decisão** `___`
- **Observação**

### G3 118

**Original G3** — Quais são as condições para que o restabelecimento total ou parcial de quantitativo de item anteriormente suprimido por aditivo contratual não configure compensação vedada pela jurisprudência do TCU?

**Coloquial** `G3_118_COLOQUIAL_DERIVADA`

Em quais condições dá para restabelecer, total ou parcialmente, a quantidade de um item antes suprimido por aditivo sem caracterizar a compensação proibida pela jurisprudência do TCU?

- **Decisão** `___`
- **Observação**

**Ruído ortográfico** `G3_118_RUIDO_DERIVADA`

Quais são as condições para que o restabeleciemnto total ou parcial de quantitativo de item anteriormente suprimido por aditivo contratual não configure compensação vedada pela jurisprudência do TCU?

Alteração registrada — `restabelecimento` → `restabeleciemnto` (transposição adjacente).

- **Decisão** `___`
- **Observação**

### G3 119

**Original G3** — A Administração pode indicar preferência por marcas em licitações para aquisição de cartuchos de tinta?

**Coloquial** `G3_119_COLOQUIAL_DERIVADA`

A Administração pode dizer que prefere certas marcas em licitações para comprar cartuchos de tinta?

- **Decisão** `___`
- **Observação**

**Ruído ortográfico** `G3_119_RUIDO_DERIVADA`

A Adminsitração pode indicar preferência por marcas em licitações para aquisição de cartuchos de tinta?

Alteração registrada — `Administração` → `Adminsitração` (transposição adjacente).

- **Decisão** `___`
- **Observação**

### G3 120

**Original G3** — O TCU é responsável pela fiscalização das ações e serviços de saúde pagos com recursos repassados pela União no âmbito do Sistema Único de Saúde?

**Coloquial** `G3_120_COLOQUIAL_DERIVADA`

Cabe ao TCU fiscalizar as ações e os serviços de saúde pagos com recursos repassados pela União no SUS?

- **Decisão** `___`
- **Observação**

**Ruído ortográfico** `G3_120_RUIDO_DERIVADA`

O TCU é responsável pela fiscalizção das ações e serviços de saúde pagos com recursos repassados pela União no âmbito do Sistema Único de Saúde?

Alteração registrada — `fiscalização` → `fiscalizção` (deleção de caractere).

- **Decisão** `___`
- **Observação**

## G3 121 a 130

### G3 121

**Original G3** — O que deve ser feito se não for possível obter preços referenciais nos sistemas oficiais para estimativa de custos em processos licitatórios?

**Coloquial** `G3_121_COLOQUIAL_DERIVADA`

O que deve ser feito quando não dá para encontrar preços de referência nos sistemas oficiais para estimar custos de uma licitação?

- **Decisão** `___`
- **Observação**

**Ruído ortográfico** `G3_121_RUIDO_DERIVADA`

O que deve ser feito se não for possível obter preços referencais nos sistemas oficiais para estimativa de custos em processos licitatórios?

Alteração registrada — `referenciais` → `referencais` (deleção de caractere).

- **Decisão** `___`
- **Observação**

### G3 122

**Original G3** — É necessária ponderação entre a pontuação técnica e a de preço em uma licitação do tipo técnica e preço?

**Coloquial** `G3_122_COLOQUIAL_DERIVADA`

Em uma licitação de técnica e preço, é preciso equilibrar a pontuação técnica com a de preço?

- **Decisão** `___`
- **Observação**

**Ruído ortográfico** `G3_122_RUIDO_DERIVADA`

É necessária poderação entre a pontuação técnica e a de preço em uma licitação do tipo técnica e preço?

Alteração registrada — `ponderação` → `poderação` (deleção de caractere).

- **Decisão** `___`
- **Observação**

### G3 123

**Original G3** — Como a pontuação desarrazoada pode limitar a competitividade nas licitações do tipo técnica e preço?

**Coloquial** `G3_123_COLOQUIAL_DERIVADA`

Como uma pontuação sem razoabilidade pode reduzir a concorrência em licitações de técnica e preço?

- **Decisão** `___`
- **Observação**

**Ruído ortográfico** `G3_123_RUIDO_DERIVADA`

Como a pontuação desarazoada pode limitar a competitividade nas licitações do tipo técnica e preço?

Alteração registrada — `desarrazoada` → `desarazoada` (deleção de caractere).

- **Decisão** `___`
- **Observação**

### G3 124

**Original G3** — É possível prorrogar um contrato administrativo fora do término do prazo de vigência?

**Coloquial** `G3_124_COLOQUIAL_DERIVADA`

Dá para prorrogar um contrato administrativo depois que o prazo de vigência terminou?

- **Decisão** `___`
- **Observação**

**Ruído ortográfico** `G3_124_RUIDO_DERIVADA`

É possível prorrogar um contrato adminstrativo fora do término do prazo de vigência?

Alteração registrada — `administrativo` → `adminstrativo` (deleção de caractere).

- **Decisão** `___`
- **Observação**

### G3 125

**Original G3** — Qual é o problema na exigência de atestado de capacidade técnica para contratação de serviços advocatícios por conselho de fiscalização profissional?

**Coloquial** `G3_125_COLOQUIAL_DERIVADA`

Qual é o problema de exigir atestado de capacidade técnica ao contratar serviços advocatícios por um conselho de fiscalização profissional?

- **Decisão** `___`
- **Observação**

**Ruído ortográfico** `G3_125_RUIDO_DERIVADA`

Qual é o problema na exigência de atestado de capaciade técnica para contratação de serviços advocatícios por conselho de fiscalização profissional?

Alteração registrada — `capacidade` → `capaciade` (deleção de caractere).

- **Decisão** `___`
- **Observação**

### G3 126

**Original G3** — É necessária reposição de importâncias indevidamente percebidas, de boa-fé, por servidores, em virtude de erro escusável de interpretação de lei por parte do órgão/entidade?

**Coloquial** `G3_126_COLOQUIAL_DERIVADA`

Servidores precisam devolver valores recebidos indevidamente, mas de boa-fé, por causa de um erro justificável do órgão ou entidade ao interpretar a lei?

- **Decisão** `___`
- **Observação**

**Ruído ortográfico** `G3_126_RUIDO_DERIVADA`

É necessária reposição de importâncias indevidamnte percebidas, de boa-fé, por servidores, em virtude de erro escusável de interpretação de lei por parte do órgão/entidade?

Alteração registrada — `indevidamente` → `indevidamnte` (deleção de caractere).

- **Decisão** `___`
- **Observação**

### G3 127

**Original G3** — É possível aquisição direta quando a falta de produto ou serviço pode colocar em risco a saúde das pessoas?

**Coloquial** `G3_127_COLOQUIAL_DERIVADA`

É possível comprar diretamente quando a falta de um produto ou serviço pode colocar a saúde das pessoas em risco?

- **Decisão** `___`
- **Observação**

**Ruído ortográfico** `G3_127_RUIDO_DERIVADA`

É possível aquisiçao direta quando a falta de produto ou serviço pode colocar em risco a saúde das pessoas?

Alteração registrada — `aquisição` → `aquisiçao` (remoção de diacrítico).

- **Decisão** `___`
- **Observação**

### G3 128

**Original G3** — É obrigatória a divulgação dos preços estimados no edital nos pregões para aquisição de medicamentos?

**Coloquial** `G3_128_COLOQUIAL_DERIVADA`

Nos pregões para comprar medicamentos, é obrigatório informar no edital os preços estimados?

- **Decisão** `___`
- **Observação**

**Ruído ortográfico** `G3_128_RUIDO_DERIVADA`

É obrigatória a divugação dos preços estimados no edital nos pregões para aquisição de medicamentos?

Alteração registrada — `divulgação` → `divugação` (deleção de caractere).

- **Decisão** `___`
- **Observação**

### G3 129

**Original G3** — A contratação de professores, conferencistas ou instrutores para ministrar cursos de treinamento ou aperfeiçoamento de pessoal se enquadra na inexigibilidade de licitação?

**Coloquial** `G3_129_COLOQUIAL_DERIVADA`

Contratar professores, conferencistas ou instrutores para dar cursos de treinamento ou aperfeiçoamento de pessoal pode ser caso de inexigibilidade de licitação?

- **Decisão** `___`
- **Observação**

**Ruído ortográfico** `G3_129_RUIDO_DERIVADA`

A contratação de professores, conferencitsas ou instrutores para ministrar cursos de treinamento ou aperfeiçoamento de pessoal se enquadra na inexigibilidade de licitação?

Alteração registrada — `conferencistas` → `conferencitsas` (transposição adjacente).

- **Decisão** `___`
- **Observação**

### G3 130

**Original G3** — Qual é a diferença entre reajuste de preços e repactuação?

**Coloquial** `G3_130_COLOQUIAL_DERIVADA`

Na prática, qual é a diferença entre reajuste de preços e repactuação?

- **Decisão** `___`
- **Observação**

**Ruído ortográfico** `G3_130_RUIDO_DERIVADA`

Qual é a diferença entre reajuste de preços e repactuaçao?

Alteração registrada — `repactuação?` → `repactuaçao?` (remoção de diacrítico).

- **Decisão** `___`
- **Observação**

## G3 131 a 140

### G3 131

**Original G3** — É possível a aplicação da recomposição mesmo após a aplicação do reajuste previsto no contrato?

**Coloquial** `G3_131_COLOQUIAL_DERIVADA`

Dá para aplicar a recomposição mesmo depois de ter sido aplicado o reajuste previsto no contrato?

- **Decisão** `___`
- **Observação**

**Ruído ortográfico** `G3_131_RUIDO_DERIVADA`

É possível a aplicação da recomposiçao mesmo após a aplicação do reajuste previsto no contrato?

Alteração registrada — `recomposição` → `recomposiçao` (remoção de diacrítico).

- **Decisão** `___`
- **Observação**

### G3 132

**Original G3** — A retenção de pagamentos é permitida em caso de perda da regularidade fiscal?

**Coloquial** `G3_132_COLOQUIAL_DERIVADA`

Pode reter pagamentos quando a empresa perde a regularidade fiscal?

- **Decisão** `___`
- **Observação**

**Ruído ortográfico** `G3_132_RUIDO_DERIVADA`

A retenção de pagamentos é permitida em caso de perda da regularidae fiscal?

Alteração registrada — `regularidade` → `regularidae` (deleção de caractere).

- **Decisão** `___`
- **Observação**

### G3 133

**Original G3** — Por que despesas desnecessárias e anteriores à celebração do contrato são consideradas irregulares?

**Coloquial** `G3_133_COLOQUIAL_DERIVADA`

Por que gastos desnecessários feitos antes de o contrato ser celebrado são irregulares?

- **Decisão** `___`
- **Observação**

**Ruído ortográfico** `G3_133_RUIDO_DERIVADA`

Por que despesas desnecessárias e anteriores à celebrção do contrato são consideradas irregulares?

Alteração registrada — `celebração` → `celebrção` (deleção de caractere).

- **Decisão** `___`
- **Observação**

### G3 134

**Original G3** — Como o vínculo trabalhista ou societário pré-existente afeta a competitividade das licitantes no certame licitatório?

**Coloquial** `G3_134_COLOQUIAL_DERIVADA`

Como um vínculo trabalhista ou societário que já existia afeta a concorrência entre as licitantes no certame?

- **Decisão** `___`
- **Observação**

**Ruído ortográfico** `G3_134_RUIDO_DERIVADA`

Como o vínculo trabalhista ou societário pré-existnete afeta a competitividade das licitantes no certame licitatório?

Alteração registrada — `pré-existente` → `pré-existnete` (transposição adjacente).

- **Decisão** `___`
- **Observação**

### G3 135

**Original G3** — É permitido atribuir pontuação a uma empresa licitante nas licitações de técnica e preço com base na posse de determinados tipos de profissionais em seu quadro permanente?

**Coloquial** `G3_135_COLOQUIAL_DERIVADA`

Em licitações de técnica e preço, pode dar pontos a uma empresa porque ela mantém certos tipos de profissionais no quadro permanente?

- **Decisão** `___`
- **Observação**

**Ruído ortográfico** `G3_135_RUIDO_DERIVADA`

É permitido atribuir pontuação a uma empresa licitante nas licitações de técnica e preço com base na posse de determiandos tipos de profissionais em seu quadro permanente?

Alteração registrada — `determinados` → `determiandos` (transposição adjacente).

- **Decisão** `___`
- **Observação**

### G3 136

**Original G3** — Um erro material deve levar à desclassificação antecipada da proposta?

**Coloquial** `G3_136_COLOQUIAL_DERIVADA`

Um erro material já é motivo para desclassificar a proposta de imediato?

- **Decisão** `___`
- **Observação**

**Ruído ortográfico** `G3_136_RUIDO_DERIVADA`

Um erro material deve levar à desclassificaçao antecipada da proposta?

Alteração registrada — `desclassificação` → `desclassificaçao` (remoção de diacrítico).

- **Decisão** `___`
- **Observação**

### G3 137

**Original G3** — Há vedação à inclusão de novo documento destinado a atestar condição de habilitação preexistente em sede de diligência?

**Coloquial** `G3_137_COLOQUIAL_DERIVADA`

É proibido juntar, durante uma diligência, um novo documento que comprove uma condição de habilitação que já existia?

- **Decisão** `___`
- **Observação**

**Ruído ortográfico** `G3_137_RUIDO_DERIVADA`

Há vedação à inclusão de novo documento destinado a atestar condição de habilitação preexsitente em sede de diligência?

Alteração registrada — `preexistente` → `preexsitente` (transposição adjacente).

- **Decisão** `___`
- **Observação**

### G3 138

**Original G3** — A exigência de comprovação de quantitativos mínimos em obras ou serviços com características semelhantes é legal?

**Coloquial** `G3_138_COLOQUIAL_DERIVADA`

É legal exigir prova de quantidades mínimas em obras ou serviços com características parecidas?

- **Decisão** `___`
- **Observação**

**Ruído ortográfico** `G3_138_RUIDO_DERIVADA`

A exigência de comprovação de quantitaitvos mínimos em obras ou serviços com características semelhantes é legal?

Alteração registrada — `quantitativos` → `quantitaitvos` (transposição adjacente).

- **Decisão** `___`
- **Observação**

### G3 139

**Original G3** — Qual a extensão da sanção de impedimento de licitar e contratar?

**Coloquial** `G3_139_COLOQUIAL_DERIVADA`

Até onde se aplica a sanção que impede alguém de licitar e contratar?

- **Decisão** `___`
- **Observação**

**Ruído ortográfico** `G3_139_RUIDO_DERIVADA`

Qual a extensão da sanção de impedimnto de licitar e contratar?

Alteração registrada — `impedimento` → `impedimnto` (deleção de caractere).

- **Decisão** `___`
- **Observação**

### G3 140

**Original G3** — Quais documentos são exigidos para habilitação técnico-operacional em certames de obras e serviços de engenharia?

**Coloquial** `G3_140_COLOQUIAL_DERIVADA`

Que documentos são necessários para a habilitação técnico-operacional em licitações de obras e serviços de engenharia?

- **Decisão** `___`
- **Observação**

**Ruído ortográfico** `G3_140_RUIDO_DERIVADA`

Quais documentos são exigidos para habilitação técnico-operacioanl em certames de obras e serviços de engenharia?

Alteração registrada — `técnico-operacional` → `técnico-operacioanl` (transposição adjacente).

- **Decisão** `___`
- **Observação**

## G3 141 a 150

### G3 141

**Original G3** — Qual a finalidade do controle das autorizações de adesão?

**Coloquial** `G3_141_COLOQUIAL_DERIVADA`

Para que serve controlar as autorizações de adesão?

- **Decisão** `___`
- **Observação**

**Ruído ortográfico** `G3_141_RUIDO_DERIVADA`

Qual a finalidade do controle das autorizaçoes de adesão?

Alteração registrada — `autorizações` → `autorizaçoes` (remoção de diacrítico).

- **Decisão** `___`
- **Observação**

### G3 142

**Original G3** — Em que situações a apresentação do alvará de funcionamento é permitida na habilitação jurídica?

**Coloquial** `G3_142_COLOQUIAL_DERIVADA`

Em quais casos o alvará de funcionamento pode ser apresentado na habilitação jurídica?

- **Decisão** `___`
- **Observação**

**Ruído ortográfico** `G3_142_RUIDO_DERIVADA`

Em que situações a apresentação do alvará de funcionamnto é permitida na habilitação jurídica?

Alteração registrada — `funcionamento` → `funcionamnto` (deleção de caractere).

- **Decisão** `___`
- **Observação**

### G3 143

**Original G3** — É permitida a acumulação do cargo de secretário municipal com o cargo de professor?

**Coloquial** `G3_143_COLOQUIAL_DERIVADA`

Dá para acumular o cargo de secretário municipal com o de professor?

- **Decisão** `___`
- **Observação**

**Ruído ortográfico** `G3_143_RUIDO_DERIVADA`

É permitida a acumulação do cargo de secretráio municipal com o cargo de professor?

Alteração registrada — `secretário` → `secretráio` (transposição adjacente).

- **Decisão** `___`
- **Observação**

### G3 144

**Original G3** — A prescrição da pretensão punitiva do TCU afeta o julgamento das contas?

**Coloquial** `G3_144_COLOQUIAL_DERIVADA`

Quando prescreve a pretensão punitiva do TCU, isso interfere no julgamento das contas?

- **Decisão** `___`
- **Observação**

**Ruído ortográfico** `G3_144_RUIDO_DERIVADA`

A prescriçao da pretensão punitiva do TCU afeta o julgamento das contas?

Alteração registrada — `prescrição` → `prescriçao` (remoção de diacrítico).

- **Decisão** `___`
- **Observação**

### G3 145

**Original G3** — O Banco de Preços em Saúde é uma referência de preços válida para a aquisição de medicamentos?

**Coloquial** `G3_145_COLOQUIAL_DERIVADA`

O Banco de Preços em Saúde pode ser usado como referência válida para comprar medicamentos?

- **Decisão** `___`
- **Observação**

**Ruído ortográfico** `G3_145_RUIDO_DERIVADA`

O Banco de Preços em Saúde é uma referênica de preços válida para a aquisição de medicamentos?

Alteração registrada — `referência` → `referênica` (transposição adjacente).

- **Decisão** `___`
- **Observação**

### G3 146

**Original G3** — É possível a inclusão de serviços já previstos no edital em uma alteração contratual

**Coloquial** `G3_146_COLOQUIAL_DERIVADA`

Dá para incluir, por alteração contratual, serviços que já estavam previstos no edital?

- **Decisão** `___`
- **Observação**

**Ruído ortográfico** `G3_146_RUIDO_DERIVADA`

É possível a inclusão de serviços já previstos no edital em uma alteação contratual

Alteração registrada — `alteração` → `alteação` (deleção de caractere).

- **Decisão** `___`
- **Observação**

### G3 147

**Original G3** — O princípio da legalidade estrita pode ser afastado em favor de outros princípios no procedimento licitatório?

**Coloquial** `G3_147_COLOQUIAL_DERIVADA`

Em uma licitação, dá para deixar de aplicar a legalidade estrita para privilegiar outros princípios?

- **Decisão** `___`
- **Observação**

**Ruído ortográfico** `G3_147_RUIDO_DERIVADA`

O princípio da legaliade estrita pode ser afastado em favor de outros princípios no procedimento licitatório?

Alteração registrada — `legalidade` → `legaliade` (deleção de caractere).

- **Decisão** `___`
- **Observação**

### G3 148

**Original G3** — Quais fontes devem ser prioritárias na pesquisa de preços para a renovação do contrato de serviços de natureza continuada?

**Coloquial** `G3_148_COLOQUIAL_DERIVADA`

Quais fontes devem ser consultadas primeiro na pesquisa de preços para renovar contrato de serviços continuados?

- **Decisão** `___`
- **Observação**

**Ruído ortográfico** `G3_148_RUIDO_DERIVADA`

Quais fontes devem ser prioriárias na pesquisa de preços para a renovação do contrato de serviços de natureza continuada?

Alteração registrada — `prioritárias` → `prioriárias` (deleção de caractere).

- **Decisão** `___`
- **Observação**

### G3 149

**Original G3** — Devem ser aceitas nas contratações de software as cartas de exclusividade emitidas pelos próprios fabricantes?

**Coloquial** `G3_149_COLOQUIAL_DERIVADA`

Em contratações de software, devem ser aceitas cartas de exclusividade emitidas pelos próprios fabricantes?

- **Decisão** `___`
- **Observação**

**Ruído ortográfico** `G3_149_RUIDO_DERIVADA`

Devem ser aceitas nas contratações de software as cartas de exclusivdade emitidas pelos próprios fabricantes?

Alteração registrada — `exclusividade` → `exclusivdade` (deleção de caractere).

- **Decisão** `___`
- **Observação**

### G3 150

**Original G3** — Qual é a regra geral para a contratação de entidade para prestação de serviços de assistência médica a servidores?

**Coloquial** `G3_150_COLOQUIAL_DERIVADA`

Em geral, como deve ser feita a contratação de uma entidade para prestar assistência médica a servidores?

- **Decisão** `___`
- **Observação**

**Ruído ortográfico** `G3_150_RUIDO_DERIVADA`

Qual é a regra geral para a contratação de entidade para prestação de serviços de assistênica médica a servidores?

Alteração registrada — `assistência` → `assistênica` (transposição adjacente).

- **Decisão** `___`
- **Observação**
