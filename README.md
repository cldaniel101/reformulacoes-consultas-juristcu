# Robustez de estratégias de recuperação de informação em português brasileiro

> **Título do TCC:** Análise da robustez de estratégias de recuperação de informação em português brasileiro diante de reformulações de consultas.

**Autor:** Cláudio Daniel  
**Instituição:** Universidade Estadual de Feira de Santana (UEFS) — Engenharia de Computação  
**Orientador:** Prof. Angelo Loula  
**Etapa:** TCC I (TEC518), semestre 2026.2, com continuidade prevista no TCC II (TEC519)

> **Situação em 03/11/2026:** o estudante consolidou a proposta, mas o novo recorte **ainda depende de validação pelo orientador e de regularização administrativa da mudança de tema**. Este repositório documenta uma pesquisa em planejamento; não apresenta resultados experimentais concluídos.

## Visão geral

Este projeto investiga como estratégias de **recuperação de informação** (*information retrieval*) respondem a diferentes formas de expressar a mesma necessidade informacional em **português brasileiro**. O foco é a robustez do **ranking de documentos recuperados**, e não a geração de respostas por modelos de linguagem.

Serão comparadas três famílias de estratégias: recuperação **lexical (BM25)**, **densa (Dense)** e **híbrida (Hybrid)**. O benchmark inicial é o [JurisTCU](https://huggingface.co/datasets/LeandroRibeiro/JurisTCU), composto por documentos e consultas de jurisprudência do Tribunal de Contas da União (TCU).

## Pergunta de pesquisa

**Como diferentes estratégias de recuperação de informação — lexical, densa e híbrida — são afetadas por reformulações semanticamente equivalentes de consultas em português brasileiro?**

## Objetivos

**Objetivo geral:** Avaliar a robustez de estratégias lexicais, densas e híbridas de recuperação de informação diante de reformulações de consultas em português brasileiro, utilizando o benchmark JurisTCU.

**Objetivos específicos:**

1. Caracterizar o benchmark JurisTCU e suas avaliações de relevância.
2. Implementar e configurar estratégias de recuperação lexical (BM25), densa e híbrida.
3. Estabelecer conjuntos controlados de consultas originais e reformuladas.
4. Avaliar o desempenho das estratégias utilizando métricas de recuperação.
5. Comparar a degradação de desempenho e identificar quais estratégias são mais robustas às diferentes reformulações.

## Hipótese

> Estratégias de recuperação densa e híbrida apresentam menor degradação de desempenho que a recuperação lexical diante de determinadas reformulações que preservam a intenção semântica da consulta.

**A hipótese ainda não foi testada.** Os resultados poderão confirmá-la, refutá-la ou mostrar comportamentos diferentes conforme o tipo de reformulação.

## Dados: JurisTCU

O planejamento registra **16.045 documentos**, **150 consultas** (50 por grupo G1, G2 e G3) e **2.250 julgamentos de relevância** (15 documentos julgados por consulta). Esses quantitativos serão conferidos diretamente nos CSVs quando os dados forem baixados.

| Arquivo | Conteúdo |
| --- | --- |
| `doc.csv` | Corpus documental |
| `query.csv` | Consultas e seus grupos |
| `qrel.csv` | Julgamentos de relevância |

- **G1:** consultas reais de usuários em palavras-chave.
- **G2:** consultas sintéticas em palavras-chave.
- **G3:** perguntas completas sintéticas, derivadas da mesma seleção documental de G2.

**Cuidados:** baixar os três arquivos separadamente; verificar esquemas, IDs e correspondência G2/G3. O pareamento de consultas **não autoriza, por si só, compartilhar julgamentos de relevância**: isso requer uma definição e uma justificativa metodológica. Documentos não julgados não devem ser automaticamente tratados como comprovadamente irrelevantes.

Consulte [`data/README.md`](data/README.md) para a política de dados do repositório.

## Métodos e avaliação

| Estratégia | Abordagem prevista |
| --- | --- |
| **BM25** | Recuperação lexical; primeiro baseline a implementar |
| **Dense** | Embeddings de consultas e documentos com similaridade vetorial; modelo ainda a selecionar |
| **Hybrid** | Fusão dos rankings lexical e denso; *Reciprocal Rank Fusion* (RRF) é a opção inicial em estudo |

O campo textual inicial será `ENUNCIADO` tanto para BM25 quanto para Dense. A
transformação compartilhada removerá HTML, normalizará Unicode e espaços e
preservará acentos, números e negações. Essa configuração foi escolhida pelo
estudante e ainda depende de validação metodológica.

**Métricas principais:** `nDCG@10`, `Recall@10` e `MRR@10`. O
[protocolo experimental](docs/protocolo-experimental.md#protocolo-de-avaliação-preliminar-v01--03112026)
registra, como proposta preliminar, `SCORE >= 1` para as métricas binárias,
ganho exponencial para o nDCG e `Judged@10` como diagnóstico da cobertura dos
julgamentos. Essas escolhas ainda dependem de validação metodológica e deverão
ser congeladas antes da análise comparativa.

**Variantes de consulta propostas**, ainda sujeitas à validação metodológica:

1. **Original / pergunta completa (G3)** — consulta de referência.
2. **Palavras-chave (G2)** — versão curta, quando comprovadamente pareada com G3.
3. **Coloquial** — reformulação que conserva a necessidade informacional.
4. **Ruído ortográfico** — pequena perturbação controlada, sem mudança de intenção.

O desenho inicial considera **50 necessidades informacionais × 4 variantes = 200 consultas**, aplicadas a **3 métodos (600 avaliações consulta–método)**. Esse total é um planejamento, não uma execução já realizada.

A comparação de robustez observará a diferença de desempenho entre consultas pareadas. Para uma métrica `M`:

```text
Variação relativa (%) = 100 × (M_reformulada − M_original) / M_original
```

Quando `M_original = 0`, o caso deverá ser reportado separadamente para evitar divisão por zero e interpretações indevidas.

## Escopo

**Incluído:** ranking documental, BM25, recuperação densa, fusão híbrida, reformulações semanticamente equivalentes e avaliação de recuperação no domínio JurisTCU.

**Fora do escopo mínimo:** interface de agente tutor, geração de respostas por LLM, avaliação pedagógica de RAG, reranking e múltiplos benchmarks. Extensões dependerão de decisão explícita e alinhamento com o orientador.

## Organização do repositório

```text
.
├── README.md                     # Apresentação do TCC e da pesquisa
├── AGENTS.md                     # Instruções de contexto para assistentes de código
├── .gitignore                    # Arquivos que não devem ser versionados
├── docs/
│   ├── decisoes.md              # Decisões tomadas e pendências
│   ├── dataset.md               # Aquisição, versão e integridade do JurisTCU
│   └── protocolo-experimental.md # Planejamento metodológico e verificações
├── data/
│   ├── README.md                # Origem e tratamento dos dados
│   ├── raw/                     # CSVs originais (não versionados)
│   └── processed/               # Dados transformados (não versionados)
├── src/                         # Código Python reutilizável
├── scripts/                     # Aquisição e inspeção do benchmark
├── tests/                       # Testes automatizados pequenos
└── results/
    ├── README.md                # Política de resultados
    └── runs/                    # Execuções grandes (não versionadas)
```

Os scripts atuais usam apenas a biblioteca padrão do Python para adquirir e
auditar o JurisTCU. **Ainda não existe um experimento de recuperação executável.**
Dependências adicionais só serão escolhidas quando o ambiente dos métodos for
definido.

## Próximos passos

- [ ] Validar o recorte com o Prof. Angelo Loula e regularizar a mudança de tema.
- [x] Baixar os arquivos do JurisTCU, registrar versão/revisão, inspecionar IDs e graus de relevância.
- [ ] Conferir os 50 pares candidatos G2/G3 e validar o uso dos qrels de G3 como referência compartilhada.
- [ ] Validar e congelar o protocolo preliminar de avaliação, o campo `ENUNCIADO` e o pré-processamento comum.
- [ ] Implementar e avaliar um piloto **BM25** (se viável durante o TCC I).
- [ ] No TCC II, evoluir para Dense, Hybrid, reformulações, avaliação pareada e análise dos resultados.

## Referências iniciais

- [JurisTCU — dados](https://huggingface.co/datasets/LeandroRibeiro/JurisTCU)
- [JurisTCU — artigo científico](https://link.springer.com/article/10.1007/s10579-025-09881-w)
- [Introduction to Information Retrieval — Manning, Raghavan e Schütze](https://nlp.stanford.edu/IR-book/)
- [Dense Passage Retrieval — Karpukhin et al. (2020)](https://aclanthology.org/2020.emnlp-main.550/)
- [Reciprocal Rank Fusion — Cormack, Clarke e Büttcher (2009)](https://cormack.uwaterloo.ca/cormack/cormacksigir09-rrf.pdf)
- [ir-measures — documentação](https://ir-measur.es/en/latest/)

Para a trilha das decisões e incertezas, consulte [`docs/decisoes.md`](docs/decisoes.md) e [`docs/protocolo-experimental.md`](docs/protocolo-experimental.md).
