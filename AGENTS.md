# Contexto e instruções para assistentes de programação

Leia `README.md`, `docs/decisoes.md` e `docs/protocolo-experimental.md` antes de propor alterações.

## Identidade do projeto

Este é meu TCC de Engenharia de Computação da UEFS. Defini o tema: **Análise da robustez de estratégias de recuperação de informação em português brasileiro diante de reformulações de consultas.** Ainda preciso validar o recorte com Loula e regularizar administrativamente a mudança. Não descreva esta etapa como aprovada por Loula.

## Voz da documentação

- Escreva as referências a mim e às minhas decisões sempre na primeira pessoa
  (`eu`, `meu`, `minha`), sem referências em terceira pessoa.
- Chame meu professor de **Loula** em todas as documentações.

## Guardrails científicos

1. Estudar **recuperação documental**, não criar um chatbot, agente tutor ou pipeline RAG por padrão.
2. Benchmark inicial: **JurisTCU**. Métodos centrais: **BM25, Dense, Hybrid**. Métricas centrais: **nDCG@10, Recall@10, MRR@10**; `Judged@10` é diagnóstico de cobertura.
3. Ordem de implementação: inspeção de dados → BM25 → avaliação básica → Dense → Hybrid → análise de reformulações.
4. Nunca invente resultados, métricas, validações, experimentos executados, referências ou aprovações acadêmicas.
5. Não assuma equivalência entre G2/G3 nem reutilização de qrels sem verificação de IDs e protocolo de relevância fundamentado.
6. Considere **não julgados** separadamente de irrelevantes; documente o tratamento adotado.
7. Mantenha iguais, entre os métodos, as escolhas de texto/identificadores e as condições de comparação, salvo justificativa registrada.
8. Antes de calcular métricas, explicite os limiares de relevância binária, o significado de cada métrica e o tratamento dos casos sem relevantes julgados.
9. Reformulações devem preservar a intenção de consulta; documente geração, parâmetros, sementes aleatórias e revisão humana. Não introduza mudanças metodológicas silenciosas.
10. Deixe alterações de escopo como **propostas**, e não como decisões já aprovadas.

## Minhas decisões metodológicas atuais

Estas escolhas que defini orientam a implementação, mas ainda preciso
validá-las com Loula:

- Um registro de `doc.csv` é um documento, identificado por `KEY`, sem
  *chunking*. Usar somente `ENUNCIADO` no experimento principal; excluir
  `EXCERTO`.
- Remover HTML, interpretar entidades, normalizar Unicode NFC e espaços e
  preservar acentos, números, siglas e negações. Não corrigir ortografia nem
  expandir consultas ou documentos.
- BM25: `rank-bm25/BM25Okapi`, `k1=1.2`, `b=0.75`, `epsilon=0.25`, tokens
  Unicode `\w+` em minúsculas, sem *stopwords* ou *stemming*.
- Dense: `intfloat/multilingual-e5-base` com `sentence-transformers`, prefixos
  `query:`/`passage:`, normalização L2, Float32, cosseno e busca exata; registrar
  truncamentos em 512 tokens; não realizar *fine-tuning*.
- Hybrid: RRF com `k=60`, pesos iguais, entradas top-100 e contribuição zero
  quando o documento estiver ausente de uma lista.
- Resolver empates por `KEY` em ordem lexicográfica. Gerar rankings top-100 e
  avaliar top-10.
- Para robustez, usar qrels G3 fixos entre as variantes da necessidade validada;
  analisar separadamente qrels G2 também fixos. Não misturar os dois agregados.
- Usar ganho `2^SCORE - 1` no nDCG@10 e `SCORE >= 1` em Recall@10 e MRR@10.
  A diferença absoluta pareada contra G3 é o indicador principal; a variação
  relativa é secundária e exige referência positiva.
- Planejar bootstrap pareado de 95%, 10.000 reamostragens por necessidade e
  semente `42`; o método dos limites do intervalo ainda deve ser fixado.
- Não ajustar parâmetros com base no conjunto principal de avaliação.

## Práticas de engenharia

- Utilize Python e código modular em `src/` e execuções reprodutíveis em `scripts/`.
- Inclua testes pequenos em `tests/` para alinhamento de IDs, métricas e casos-limite antes de experimentos extensos.
- As famílias de bibliotecas e o modelo inicial já foram selecionados; fixe e registre versões e revisão do modelo antes de implementar ou executar.
- Preserve CSVs originais em `data/raw/` sem modificá-los; transformações devem ir a `data/processed/`.
- Não versione datasets, índices vetoriais grandes, caches, segredos, credenciais ou arquivos `.env`.
- Registre configuração, revisão do dataset, modelo, sementes, parâmetros e data em cada execução.
- Ao implementar o piloto BM25, implemente no mesmo trabalho o registrador automático de execuções em `results/runs/`; não dependa de anotações manuais e reutilize essa infraestrutura em Dense e Hybrid.
- Prefira saídas CSV/JSON estruturadas e tabelas de avaliação verificáveis; gráficos são complementares.
- Atualize `README.md` e `docs/decisoes.md` ao incorporar decisões novas e justifique alterações relevantes.

## Estado atual

O repositório contém auditoria estrutural do dataset, mas ainda não possui
retrievers funcionais nem resultados experimentais. A prioridade acadêmica
imediata é validar o recorte, formalizar a mudança de tema e conferir
semanticamente os 50 pares G2/G3. O piloto BM25 é desejável, não obrigatório no
TCC I.
