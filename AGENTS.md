# Contexto e instruções para assistentes de programação

Leia `README.md`, `docs/decisoes.md` e `docs/protocolo-experimental.md` antes de propor alterações.

## Identidade do projeto

TCC de Engenharia de Computação da UEFS. Tema definido pelo estudante: **Análise da robustez de estratégias de recuperação de informação em português brasileiro diante de reformulações de consultas.** O recorte ainda precisa de validação do orientador e regularização administrativa. Não descreva esta etapa como aprovada pelo professor.

## Guardrails científicos

1. Estudar **recuperação documental**, não criar um chatbot, agente tutor ou pipeline RAG por padrão.
2. Benchmark inicial: **JurisTCU**. Métodos centrais: **BM25, Dense, Hybrid**. Métricas centrais: **nDCG@10, Recall@10, MRR@10**.
3. Ordem de implementação: inspeção de dados → BM25 → avaliação básica → Dense → Hybrid → análise de reformulações.
4. Nunca invente resultados, métricas, validações, experimentos executados, referências ou aprovações acadêmicas.
5. Não assuma equivalência entre G2/G3 nem reutilização de qrels sem verificação de IDs e protocolo de relevância fundamentado.
6. Considere **não julgados** separadamente de irrelevantes; documente o tratamento adotado.
7. Mantenha iguais, entre os métodos, as escolhas de texto/identificadores e as condições de comparação, salvo justificativa registrada.
8. Antes de calcular métricas, explicite os limiares de relevância binária, o significado de cada métrica e o tratamento dos casos sem relevantes julgados.
9. Reformulações devem preservar a intenção de consulta; documente geração, parâmetros, sementes aleatórias e revisão humana. Não introduza mudanças metodológicas silenciosas.
10. Deixe alterações de escopo como **propostas**, e não como decisões já aprovadas.

## Práticas de engenharia

- Utilize Python e código modular em `src/` e execuções reprodutíveis em `scripts/`.
- Inclua testes pequenos em `tests/` para alinhamento de IDs, métricas e casos-limite antes de experimentos extensos.
- Registre dependências e respectivas versões quando forem escolhidas; não presuma bibliotecas ou modelos ainda não selecionados.
- Preserve CSVs originais em `data/raw/` sem modificá-los; transformações devem ir a `data/processed/`.
- Não versione datasets, índices vetoriais grandes, caches, segredos, credenciais ou arquivos `.env`.
- Registre configuração, revisão do dataset, modelo, sementes, parâmetros e data em cada execução.
- Prefira saídas CSV/JSON estruturadas e tabelas de avaliação verificáveis; gráficos são complementares.
- Atualize `README.md` e `docs/decisoes.md` ao incorporar decisões novas e justifique alterações relevantes.

## Estado atual

O repositório é um **esqueleto documental**; não há código funcional nem resultados. A prioridade acadêmica imediata é validar o recorte e formalizar a mudança de tema. O piloto BM25 é desejável, não obrigatório no TCC I.
