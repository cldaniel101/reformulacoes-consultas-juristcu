# Protocolo experimental — rascunho para validação

**Status:** em especificação; não executar comparações finais antes de fixar as decisões metodológicas. Consulte `docs/decisoes.md`.

## Unidade experimental proposta

Uma **necessidade de informação** com suas variantes de consulta semanticamente equivalentes. A comparabilidade entre variantes e julgamentos deve ser demonstrada, não pressuposta.

## Etapas planejadas

1. **Auditoria do JurisTCU:** baixar `doc.csv`, `query.csv`, `qrel.csv` individualmente e registrar origem, data/revisão, hashes, esquemas, tamanhos, IDs, duplicidades e distribuições de relevância e grupos.
2. **Pareamento de consultas:** estabelecer e verificar correspondências G2–G3. Confirmar se a unidade comum compartilha julgamentos válidos; caso contrário, revisar o plano antes de avaliar variantes.

   **Evidência da auditoria de 03/11/2026:** os 50 pares candidatos por
   deslocamento de ID `+50` não compartilham conjuntos idênticos de documentos
   julgados. A sobreposição varia de 2 a 11 documentos entre os 15 julgados por
   consulta (média 5,98). Isso não resolve a equivalência das intenções e impede
   a reutilização automática dos qrels sem protocolo fundamentado.
3. **Corpus indexado:** selecionar campos/unidade documental e documentar tratamentos de texto, tokenização e filtragem.
4. **Baseline BM25:** documentar implementação, parâmetros e saída de ranking para cada consulta de referência.
5. **Avaliação inicial:** gerar top-10 e aferir nDCG@10, Recall@10 e MRR@10, documentando definições e interpretação de documentos sem julgamento.
6. **Dense:** escolher e fixar o modelo adequado ao português, versão, normalização, semelhança e demais parâmetros.
7. **Hybrid:** usar RRF como opção inicial; fixar parâmetro e profundidade.
8. **Reformulações:** gerar variantes controladas (G3, G2, coloquial, ruído ortográfico) e documentar a revisão da equivalência semântica.
9. **Análise de robustez:** comparar diferenças pareadas por necessidade, variação relativa, dispersão e exemplos qualitativos.

## Escolhas a fixar antes dos resultados

- [ ] Revisão exata do benchmark e licença para uso/redistribuição.
- [ ] Correspondências de IDs e mapa de julgamentos por necessidade informacional.
- [ ] Campo(s) textual(is) e unidade de indexação.
- [ ] Pré-processamento, tokenização e configuração BM25.
- [ ] Modelo Dense e versão.
- [ ] Constante e profundidade do RRF.
- [ ] Processo de reformulação, seed e revisão humana.
- [ ] Limiar de relevância para Recall@10 e MRR@10; definição de nDCG@10.
- [ ] Como os documentos não julgados entram na avaliação.
- [ ] Tratamento de `M_original = 0` na variação relativa.

## Entrega mínima de piloto desejável

`JurisTCU carregado → BM25 → consultas originais → ranking top-10 → métricas`.

O piloto é **desejável**, mas **não uma obrigação regulamentar de TCC I**. Não preencher tabelas com valores que não vieram de execuções verificáveis.
