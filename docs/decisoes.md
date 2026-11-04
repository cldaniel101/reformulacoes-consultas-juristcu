# Registro de decisões — 03/11/2026

> **Proveniência:** decisões consolidadas e aprovadas pelo **estudante** em seu guia de TCC I. **Ainda pendentes de validação pelo Prof. Angelo Loula.** Não confundir planejamento com experimento realizado.

## Decisões consolidadas pelo estudante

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

## Propostas metodológicas que ainda exigem validação

- G3 como referência e G2 como forma em palavras-chave, condicionadas à conferência do pareamento e dos qrels.
- Variantes coloquiais e com ruído ortográfico, com equivalência semântica verificada.
- Planejamento de 50 necessidades × 4 variantes × 3 métodos.
- RRF como forma inicial de combinar rankings.
- Variação relativa como indicador de robustez, reportando separadamente referências de métrica iguais a zero.

### Decisões metodológicas — protocolo preliminar v0.1 (03/11/2026)

As definições abaixo foram consolidadas como **decisões do estudante para o
desenho planejado**, e não como decisões aprovadas pelo orientador:

| Aspecto | Decisão do estudante |
| --- | --- |
| Consulta de referência | G3 — pergunta completa |
| Pareamento G2/G3 | Candidato `ID_G3 = ID_G2 + 50`, sujeito à conferência dos 50 pares |
| Qrels principais | Utilizar os qrels de G3 para todas as variantes de cada necessidade informacional, após validar o pareamento e a preservação da intenção |
| Texto indexado | `ENUNCIADO`, inicialmente, tanto para BM25 quanto para Dense |
| Pré-processamento | Remover HTML, normalizar Unicode e espaços; preservar acentos, números e negações |
| Relevância binária | `SCORE >= 1`; análise de sensibilidade secundária com `SCORE >= 2` |
| nDCG@10 | Ganho exponencial `2^SCORE - 1`, com desconto logarítmico |
| Recall@10 e MRR@10 | Limiar binário de relevância igual a 1 |
| Não julgados | Ganho zero na avaliação principal, sem equipará-los conceitualmente a irrelevantes; reportar separadamente `Judged@10` |
| Consultas sem positivos | Excluir das médias principais das métricas indefinidas, documentar as exclusões e manter a mesma amostra entre métodos e variantes |
| Análise de robustez | Comparações pareadas entre G3 e as reformulações, usando a mesma referência de relevância |

A seleção dos qrels de G3 define o desenho pretendido, mas **não substitui sua
validação**. Antes do experimento pareado, será necessário conferir os 50 pares,
verificar a preservação da intenção e fundamentar a associação dos julgamentos.
A auditoria estrutural já mostrou que os qrels próprios de G2 e G3 diferem; por
isso, resultados calculados com qrels distintos podem ser reproduzidos por
grupo, mas não serão interpretados diretamente como degradação causada pela
reformulação.

Os fundamentos, as fórmulas e as limitações estão registrados em
`docs/protocolo-experimental.md`.

## Pendências explícitas

- [ ] Validar título, contribuição e viabilidade com o Prof. Angelo Loula.
- [ ] Formalizar a mudança do tema originalmente protocolado (agente tutor com RAG) para o estudo experimental de recuperação; prazo do guia: **12/11/2026**.
- [x] Verificar colunas, contagens, IDs, versão, integridade e licença do JurisTCU.
- [ ] Conferir a correspondência G2/G3, inclusive origem documental e julgamentos.
  A auditoria estrutural encontrou pares textuais candidatos por deslocamento
  de ID `+50`, mas nenhum par tem conjunto idêntico de documentos julgados;
  falta fundamentar o pareamento e o protocolo de relevância.
- [ ] Conferir os 50 pares candidatos e validar que os qrels de G3 podem servir como referência fixa da necessidade compartilhada.
- [ ] Validar com o orientador o uso inicial de `ENUNCIADO` e o pré-processamento comum a BM25 e Dense.
- [ ] Selecionar modelo denso, versões e configurações.
- [ ] Fixar profundidade/parâmetro da fusão RRF.
- [ ] Fixar geração, revisão e controle de equivalência das reformulações.
- [ ] Validar com o orientador e congelar as decisões metodológicas do protocolo preliminar v0.1 antes da execução comparativa.
- [ ] Definir dependências e ambiente Python reproduzível.

## Histórico de mudança de escopo

A proposta de setembro tinha por objeto desenvolver um agente tutor com RAG. O foco atual do estudante passou a ser uma pesquisa experimental sobre a robustez de mecanismos de recuperação, com métodos e métricas comparáveis. Essa mudança **ainda não está registrada aqui como autorizada pelo orientador ou administrativamente regularizada**.

**Como atualizar:** registrar a data, a origem e o motivo de cada decisão nova sem apagar o histórico anterior.
