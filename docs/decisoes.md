# Registro de decisões — 03/11/2026

> **Proveniência:** decisões que consolidei e aprovei em meu guia de TCC I. **Ainda preciso validá-las com Loula.** Não confundir meu planejamento com experimento realizado.

## Minhas decisões consolidadas

| Tema | Decisão |
| --- | --- |
| Título | Análise da robustez de estratégias de recuperação de informação em português brasileiro diante de reformulações de consultas. |
| Pergunta | Como diferentes estratégias de recuperação de informação — lexical, densa e híbrida — são afetadas por reformulações semanticamente equivalentes de consultas em português brasileiro? |
| Objeto | Robustez da recuperação/ranking, sem avaliar respostas geradas por chatbot |
| Idioma | Português brasileiro |
| Domínio | Jurisprudência do TCU, sem generalização automática para outros domínios |
| Benchmark inicial | JurisTCU |
| Métodos | BM25, Dense e Hybrid |
| Métricas | nDCG@10, Recall@10 e MRR@10 |
| Hipótese | Densa e híbrida podem degradar menos que lexical em determinadas reformulações semanticamente equivalentes; hipótese a testar |
| Limites | Sem RAG, interface de tutor, reranker ou outros benchmarks no escopo mínimo |
| Ordem de implementação | Inspeção de dados, piloto BM25, Dense, Hybrid, reformulações, análises |
| Política de dados | Preservar os CSVs originais em `data/raw/`, fora do Git; versionar o código de aquisição e registrar revisão e hashes |

## Minhas decisões metodológicas que ainda preciso validar

- G3 como referência e G2 como forma em palavras-chave, condicionadas à conferência do pareamento e dos qrels.
- Variantes coloquiais e com ruído ortográfico, com equivalência semântica verificada.
- Planejamento de 50 necessidades × 4 variantes × 3 métodos.
- RRF com `k=60` e pesos iguais como forma de combinar os rankings top-100.
- Diferença absoluta pareada como indicador principal de robustez; variação relativa como complemento quando a referência for positiva.

### Decisões metodológicas — protocolo preliminar v0.2 (03/11/2026)

Consolidei as definições abaixo como **minhas decisões para o desenho
planejado**; elas ainda não foram aprovadas por Loula:

| Aspecto | Minha decisão |
| --- | --- |
| Consulta de referência | G3 — pergunta completa |
| Pareamento G2/G3 | Candidato `ID_G3 = ID_G2 + 50`, sujeito à conferência dos 50 pares |
| Qrels principais | Utilizar os qrels de G3 para todas as variantes de cada necessidade informacional, após validar o pareamento e a preservação da intenção |
| Qrels de sensibilidade | Reavaliar todas as variantes com os qrels G2 fixos, separadamente dos resultados principais |
| Unidade e identificador | Um registro de `doc.csv`, identificado por `KEY`, sem *chunking* |
| Texto indexado | Somente `ENUNCIADO` no experimento principal, tanto para BM25 quanto para Dense; excluir `EXCERTO` |
| Pré-processamento | Remover HTML, interpretar entidades, normalizar Unicode NFC e espaços; preservar acentos, números, siglas e negações; sem correção ortográfica |
| Profundidades | Gerar rankings top-100 e avaliar top-10 |
| BM25 | `rank-bm25/BM25Okapi`; `k1=1.2`, `b=0.75`, `epsilon=0.25`; `\w+` Unicode em minúsculas; sem *stopwords* ou *stemming* |
| Dense | `intfloat/multilingual-e5-base` com `sentence-transformers`; prefixos `query:`/`passage:`, L2, cosseno, Float32, busca exata e sem *fine-tuning* |
| Hybrid | RRF com `k=60`, top-100 de cada método, pesos iguais e ausência com contribuição zero |
| Empates | Resolver por `KEY` em ordem lexicográfica |
| Relevância binária | `SCORE >= 1`; análise de sensibilidade secundária com `SCORE >= 2` |
| nDCG@10 | Ganho exponencial `2^SCORE - 1`, com desconto logarítmico |
| Recall@10 e MRR@10 | Limiar binário de relevância igual a 1 |
| Não julgados | Ganho zero na avaliação principal, sem equipará-los conceitualmente a irrelevantes; reportar `Judged@10` e análise complementar restrita aos julgados |
| Consultas sem positivos | Excluir das médias principais das métricas indefinidas, documentar as exclusões e manter a mesma amostra entre métodos e variantes |
| Análise de robustez | Diferença absoluta pareada contra G3 como indicador principal; variação relativa secundária somente para referência positiva |
| Incerteza | Bootstrap pareado de 95%, 10.000 reamostragens por necessidade e semente `42`; forma do intervalo ainda a fixar |
| Métrica prioritária | nDCG@10, mantendo Recall@10 e MRR@10 como métricas centrais |

Minha seleção dos qrels de G3 define o desenho pretendido, mas **não substitui
sua validação**. Antes do experimento pareado, ainda preciso conferir os 50 pares,
verificar a preservação da intenção e fundamentar a associação dos julgamentos.
A auditoria estrutural já mostrou que os qrels próprios de G2 e G3 diferem; por
isso, resultados calculados com qrels distintos podem ser reproduzidos por
grupo, mas não serão interpretados diretamente como degradação causada pela
reformulação.

Escolhi usar somente `ENUNCIADO` em todos os métodos para manter a
comparabilidade. O artigo indexa `ENUNCIADO` e `EXCERTO` no BM25 de referência;
portanto, o futuro baseline não será descrito como reprodução exata do artigo.

Os fundamentos, as fórmulas e as limitações estão registrados em
`docs/protocolo-experimental.md`.

## Pendências explícitas

- [ ] Validar título, contribuição e viabilidade com Loula.
- [ ] Formalizar a mudança do tema originalmente protocolado (agente tutor com RAG) para o estudo experimental de recuperação; prazo do guia: **12/11/2026**.
- [x] Verificar colunas, contagens, IDs, versão, integridade e licença do JurisTCU.
- [ ] Conferir a correspondência G2/G3, inclusive origem documental e julgamentos.
  A auditoria estrutural encontrou pares textuais candidatos por deslocamento
  de ID `+50`, mas nenhum par tem conjunto idêntico de documentos julgados;
  falta fundamentar o pareamento e o protocolo de relevância.
- [x] Gerar a tabela auditável dos 50 pares candidatos com G2 e G3 lado a lado; a tabela está em [`docs/pareamento-g2-g3.md`](pareamento-g2-g3.md) e a planilha editável é gerada em `data/processed/g2_g3_pairs_review.csv`.
- [ ] Concluir minha revisão semântica dos 50 pares e validar que os qrels de G3 podem servir como referência fixa da necessidade compartilhada.
- [ ] Validar com Loula o uso exclusivo de `ENUNCIADO`, o pré-processamento comum e a exclusão de `EXCERTO`.
- [ ] Fixar versões das bibliotecas e revisão do modelo `intfloat/multilingual-e5-base`.
- [ ] Testar tokenização, truncamento, busca exata, RRF e desempates determinísticos.
- [ ] Fixar geração, revisão e controle de equivalência das reformulações.
- [ ] Fixar o método de construção dos intervalos bootstrap de 95%.
- [ ] Implementar o registrador automático de execuções como parte do piloto BM25, antes de gerar resultados experimentais.
- [ ] Validar com Loula e congelar minhas decisões metodológicas do protocolo preliminar v0.2 antes da execução comparativa.
- [ ] Registrar dependências e ambiente Python reproduzível antes da implementação.

## Histórico de mudança de escopo

Minha proposta de setembro tinha por objeto desenvolver um agente tutor com RAG. Meu foco atual passou a ser uma pesquisa experimental sobre a robustez de mecanismos de recuperação, com métodos e métricas comparáveis. **Loula ainda não autorizou formalmente essa mudança, e eu ainda não a regularizei administrativamente.**

**Como atualizar:** registrar a data, a origem e o motivo de cada decisão nova sem apagar o histórico anterior.
