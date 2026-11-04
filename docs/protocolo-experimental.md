# Protocolo experimental — rascunho para validação

**Status:** em especificação; não executar comparações finais antes de fixar as decisões metodológicas. Consulte `docs/decisoes.md`.

## Unidade experimental proposta

Uma **necessidade de informação** com suas variantes de consulta semanticamente equivalentes. A comparabilidade entre variantes e julgamentos deve ser demonstrada, não pressuposta.

## Etapas planejadas

1. **Auditoria do JurisTCU:** baixar `doc.csv`, `query.csv`, `qrel.csv` individualmente e registrar origem, data/revisão, hashes, esquemas, tamanhos, IDs, duplicidades e distribuições de relevância e grupos.
2. **Pareamento de consultas:** conferir os 50 pares candidatos definidos por `ID_G3 = ID_G2 + 50`. Confirmar a preservação da intenção e se a unidade comum admite os qrels de G3 como referência válida; caso contrário, revisar o plano antes de avaliar variantes.

   **Evidência da auditoria de 03/11/2026:** os 50 pares candidatos por
   deslocamento de ID `+50` não compartilham conjuntos idênticos de documentos
   julgados. A sobreposição varia de 2 a 11 documentos entre os 15 julgados por
   consulta (média 5,98). Isso não resolve a equivalência das intenções e impede
   a reutilização automática dos qrels sem protocolo fundamentado.
3. **Corpus indexado:** usar inicialmente `ENUNCIADO`, com a mesma transformação para BM25 e Dense; documentar unidade documental, tratamento de texto, tokenização e filtragem.
4. **Baseline BM25:** documentar implementação, parâmetros e saída de ranking para cada consulta de referência.
5. **Avaliação inicial:** gerar top-10 e aferir nDCG@10, Recall@10 e MRR@10, documentando definições e interpretação de documentos sem julgamento.
6. **Dense:** escolher e fixar o modelo adequado ao português, versão, normalização, semelhança e demais parâmetros.
7. **Hybrid:** usar RRF como opção inicial; fixar parâmetro e profundidade.
8. **Reformulações:** gerar variantes controladas (G3, G2, coloquial, ruído ortográfico) e documentar a revisão da equivalência semântica.
9. **Análise de robustez:** comparar diferenças pareadas por necessidade, variação relativa, dispersão e exemplos qualitativos.

## Protocolo de avaliação preliminar v0.1 — 03/11/2026

Esta seção registra escolhas **decididas pelo estudante para o planejamento**, ainda sujeitas à
validação do orientador. Ela não descreve resultados experimentais nem autoriza
o compartilhamento de qrels antes da conferência do pareamento G2/G3.

### Configuração documental e das consultas

- **Consulta de referência:** G3, em formato de pergunta completa.
- **Pareamento candidato:** `ID_G3 = ID_G2 + 50`, a conferir nos 50 pares.
- **Campo indexado inicial:** `ENUNCIADO`, tanto para BM25 quanto para Dense.
- **Identificador documental:** preservar `KEY` em todos os métodos e saídas.
- **Pré-processamento comum:** remover marcação HTML, normalizar Unicode e
  espaços e preservar acentos, números e negações.

A mesma função de transformação deverá alimentar os dois métodos. Eventuais
tratamentos específicos exigidos pelo tokenizador do modelo denso deverão ser
registrados separadamente e não poderão alterar silenciosamente o conteúdo
comparado. O texto bruto em `data/raw/` permanecerá inalterado; qualquer versão
materializada do texto transformado irá para `data/processed/`.
Antes da implementação, deverão ser fixados a forma de normalização Unicode e
o comportamento da conversão de HTML para texto, com testes para acentos,
números, negações e separação entre trechos.

### 1. Limiar de relevância binária

Para `Recall@10` e `MRR@10`, a avaliação principal deverá considerar relevante
todo documento julgado com `SCORE >= 1`:

| `SCORE` | Tratamento binário principal |
| --- | --- |
| 0 | Irrelevante |
| 1 | Relevante |
| 2 | Relevante |
| 3 | Relevante |

Essa escolha preserva a convenção do
[artigo do JurisTCU](https://link.springer.com/article/10.1007/s10579-025-09881-w),
que usa a escala de 0 a 3 e considera relevante, em algum grau, todo documento
com nota diferente de zero. Como análise de sensibilidade, as métricas binárias
também deverão ser calculadas com `SCORE >= 2`. A comparação principal e a
análise secundária deverão ser identificadas separadamente nas saídas.

Na terminologia do `ir-measures`, o limiar é inclusivo. Assim, a configuração
conceitual é `R(rel=1)@10` para Recall@10 e `RR(rel=1)@10`, agregado entre
consultas, para MRR@10; na análise secundária, `rel=2`. A sintaxe exata deverá
ser testada e registrada junto com a versão da dependência escolhida.

### 2. Ganho do nDCG

O nDCG@10 proposto usa relevância graduada, ganho exponencial e desconto
logarítmico:

```text
g(rel) = 2^rel - 1

DCG@10 = soma, para i de 1 a 10, de (2^rel_i - 1) / log2(i + 1)
nDCG@10 = DCG@10 / IDCG@10
```

O mapa de ganhos é `0 -> 0`, `1 -> 1`, `2 -> 3` e `3 -> 7`. O `IDCG@10` é o
DCG do melhor ordenamento possível dos documentos julgados para a necessidade
de informação. Essa é uma escolha proposta para este estudo; não foi tratada
como confirmação da configuração usada no artigo original. A
[documentação do `ir-measures`](https://ir-measur.es/en/latest/measures.html#ndcg)
permite configurar a formulação do DCG e ganhos personalizados.

### 3. Documentos não julgados

O JurisTCU contém 15 julgamentos por consulta em um corpus de 16.045 documentos.
Na avaliação principal:

- documento julgado com `SCORE = 0` terá ganho zero e será irrelevante;
- documento julgado com `SCORE >= 1` terá relevância positiva;
- documento não julgado terá contribuição zero no cálculo, mas será registrado
  como **não julgado**, e não descrito como comprovadamente irrelevante.

Essa convenção viabiliza a avaliação tradicional, mas pode penalizar métodos
que recuperem documentos relevantes fora do conjunto julgado e favorecer
sistemas semelhantes aos usados para formar o conjunto de candidatos. O risco
é especialmente importante ao comparar BM25 e Dense.

Cada execução deverá reportar `Judged@10`, isto é, a proporção dos dez primeiros
resultados que possuem julgamento. Também deverá incluir uma análise de
sensibilidade baseada somente nos documentos julgados. Essa análise será
identificada como complementar, pois altera a lista avaliada e não elimina por
si só o viés de *pooling*. A implementação exata deverá ser congelada e testada
antes da comparação final.

### 4. Consultas sem documentos relevantes julgados

Para cada limiar, o pipeline deverá identificar previamente as consultas sem
qualquer documento relevante julgado. Elas não deverão receber artificialmente
zero em métricas cujo denominador ou ranking ideal não esteja definido. O
protocolo proposto é:

1. excluí-las das médias comparativas principais das métricas indefinidas;
2. registrar os IDs e a quantidade de exclusões;
3. usar o mesmo conjunto de necessidades em todos os métodos e variantes da
   comparação pareada;
4. distinguir esses casos daqueles em que há relevantes julgados, mas nenhum é
   recuperado no top 10 — situação em que a métrica pode valer zero.

Na revisão `3315ff726bd0870cf857623a4c88860c9c60ec6a` auditada em 03/11/2026,
as 150 consultas têm entre 6 e 15 positivos para `SCORE >= 1` e entre 1 e 15
para `SCORE >= 2`; portanto, essa regra é uma salvaguarda do protocolo e não
relata exclusões já realizadas.

### 5. Qrels para G2 e G3

Serão mantidos dois protocolos com objetivos distintos:

**Protocolo A — reprodução por grupo.** Avaliar BM25, Dense e Hybrid em G2 e G3
com os qrels próprios de cada consulta. Isso permite comparar métodos dentro de
cada grupo e produzir resultados de referência, mas a diferença entre G2 e G3
não será interpretada diretamente como efeito da reformulação.

**Protocolo B — experimento principal de robustez.** Avaliar todas as variantes
da mesma necessidade informacional — G3, G2, coloquial e ruído ortográfico —
contra um único conjunto fixo de qrels. O estudante definiu os qrels de G3 como
referência principal porque G3 é a consulta original planejada. A execução
dessa decisão permanece condicionada a:

1. confirmar os 50 pares candidatos `ID_G3 = ID_G2 + 50`;
2. revisar se cada par preserva a mesma intenção informacional;
3. analisar as divergências entre os qrels próprios de G2 e G3;
4. definir como tratar conflitos, inclusive se será necessária revisão humana;
5. obter validação metodológica do orientador.

Usar um conjunto fixo isola melhor o efeito da forma da consulta, mas não cria
novos julgamentos nem resolve a baixa cobertura dos qrels. Se essas condições
não forem satisfeitas, o Protocolo B deverá ser revisto antes de qualquer
afirmação sobre robustez.

### Saídas mínimas de avaliação

Cada tabela ou arquivo agregado deverá identificar: revisão do dataset, limiar
binário, mapa de ganhos, política para não julgados, conjunto de qrels, consultas
incluídas/excluídas, versão da biblioteca de métricas e se o resultado pertence
ao protocolo A, ao protocolo B ou a uma análise de sensibilidade.

## Escolhas a fixar antes dos resultados

- [ ] Revisão exata do benchmark e licença para uso/redistribuição.
- [ ] Confirmar os 50 pares candidatos e o mapa de julgamentos por necessidade informacional.
- [ ] Validar com o orientador `ENUNCIADO` como campo inicial comum e `KEY` como identificador documental.
- [ ] Validar o pré-processamento comum; fixar a forma Unicode, a conversão de HTML, a tokenização e a configuração BM25.
- [ ] Modelo Dense e versão.
- [ ] Constante e profundidade do RRF.
- [ ] Processo de reformulação, seed e revisão humana.
- [ ] Validar e congelar `SCORE >= 1` no resultado principal e `SCORE >= 2` na análise de sensibilidade.
- [ ] Validar e congelar o ganho exponencial e o desconto logarítmico do nDCG@10.
- [ ] Validar e congelar o tratamento de não julgados, `Judged@10` e a análise de sensibilidade.
- [ ] Implementar e testar a política para consultas sem positivos julgados.
- [ ] Tratamento de `M_original = 0` na variação relativa.

## Entrega mínima de piloto desejável

`JurisTCU carregado → BM25 → consultas originais → ranking top-10 → métricas`.

O piloto é **desejável**, mas **não uma obrigação regulamentar de TCC I**. Não preencher tabelas com valores que não vieram de execuções verificáveis.
