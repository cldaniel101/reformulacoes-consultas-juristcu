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

## Pendências explícitas

- [ ] Validar título, contribuição e viabilidade com o Prof. Angelo Loula.
- [ ] Formalizar a mudança do tema originalmente protocolado (agente tutor com RAG) para o estudo experimental de recuperação; prazo do guia: **12/11/2026**.
- [x] Verificar colunas, contagens, IDs, versão, integridade e licença do JurisTCU.
- [ ] Conferir a correspondência G2/G3, inclusive origem documental e julgamentos.
  A auditoria estrutural encontrou pares textuais candidatos por deslocamento
  de ID `+50`, mas nenhum par tem conjunto idêntico de documentos julgados;
  falta fundamentar o pareamento e o protocolo de relevância.
- [ ] Definir o que conta como uma necessidade de informação compartilhada e como será associado cada qrel.
- [ ] Fixar unidade/campos de indexação e pré-processamento idêntico ou justificável entre métodos.
- [ ] Selecionar modelo denso, versões e configurações.
- [ ] Fixar profundidade/parâmetro da fusão RRF.
- [ ] Fixar geração, revisão e controle de equivalência das reformulações.
- [ ] Fixar definições de avaliação e tratamento de não julgados antes da execução.
- [ ] Definir dependências e ambiente Python reproduzível.

## Histórico de mudança de escopo

A proposta de setembro tinha por objeto desenvolver um agente tutor com RAG. O foco atual do estudante passou a ser uma pesquisa experimental sobre a robustez de mecanismos de recuperação, com métodos e métricas comparáveis. Essa mudança **ainda não está registrada aqui como autorizada pelo orientador ou administrativamente regularizada**.

**Como atualizar:** registrar a data, a origem e o motivo de cada decisão nova sem apagar o histórico anterior.
