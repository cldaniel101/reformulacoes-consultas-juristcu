# Mapa da documentação

Este diretório reúne **exclusivamente documentação em Markdown**, organizada por
função científica e técnica. Dados, planilhas de validação semântica, manifestos
congelados e resultados numéricos ficam fora de `docs/`, em suas pastas próprias
(`data/` e `results/`), para facilitar a navegação humana e por assistentes de
programação.

## Estrutura de `docs/`

```text
docs/
├── README.md                                  # Este índice navegável
├── metodologia/                               # Governança científica, decisões e desenho experimental
│   ├── decisoes.md                            # Registro mestre de decisões, pendências e linha do tempo
│   └── protocolo-experimental.md              # Protocolo experimental v0.5 (métodos, braços A/B/C, métricas)
├── dados-e-consultas/                         # Benchmark JurisTCU, pareamento e variantes de consulta
│   ├── dataset.md                             # Proveniência, integridade, qrels e números de Fernandes et al. (2026)
│   ├── pareamento-g2-g3.md                    # Auditoria e revisão dos 50 pares G2/G3 (gerado por script)
│   ├── variantes-consultas.md                 # Protocolo de geração e revisão assistida de coloquiais e ruído
│   ├── congelamento-conjunto-experimental.md  # Snapshots v1 e v2, hashes e liberação
│   └── revisao-humana-variantes.md            # Roteiro e registro da confirmação humana
├── experimentos/                              # Implementação dos métodos, execuções e análises
│   ├── baseline-bm25-e-avaliacao.md           # Baseline BM25, avaliação, consultas originais e conferência com o artigo
│   ├── dense-e5-e-avaliacao.md                # Retriever Dense (multilingual-e5-base), truncamentos e consultas originais
│   ├── hybrid-rrf-e-avaliacao.md              # Retriever Hybrid (RRF k=60), estratégia de combinação e consultas originais
│   ├── validacao-dense-e-hybrid.md            # Validação técnica independente de rankings e compatibilidade com a avaliação
│   └── variantes-v2-preliminar.md             # Execução preliminar (Caminho B) nas 200 formulações de juristcu-reformulacoes-v2
├── bibliografia/                              # Literatura científica e levantamentos
│   └── referencias.md                         # Referências comentadas e trilhas de busca (BibTeX na raiz)
└── historico/                                 # Registros consolidados e notas operacionais arquivadas
    ├── historico-validacao-e-qrels.md         # Consolidação histórica da validação G2/G3 e controle dos qrels
    └── integracao-pacote-v0.4.md              # Nota operacional arquivada da integração do pacote v0.4 (não ativa)
```

## Onde encontrar artefatos relacionados fora de `docs/`

| Tipo de artefato | Caminho canônico | Versionado no Git? |
| --- | --- | --- |
| Instruções e *guardrails* para assistentes de IA | [`../AGENTS.md`](../AGENTS.md) | Sim |
| Metadados BibTeX | [`../references.bib`](../references.bib) | Sim |
| CSVs originais do JurisTCU (`doc.csv`, `query.csv`, `qrel.csv`) | `../data/raw/` (ver [`../data/README.md`](../data/README.md)) | Não |
| Transformações derivadas do corpus e pares | `../data/processed/` | Não |
| Planilhas imutáveis de triagem assistida e validação humana | `../data/validation/` | Sim |
| Manifestos de elegibilidade e conjunto experimental congelado (`v1`) | `../data/manifests/` | Sim |
| Tabelas-resumo verificáveis de avaliação | `../results/` (ver [`../results/README.md`](../results/README.md)) | Sim |
| Pastas completas de execução (`ranking.csv`, `ranking_top10.csv`, diagnósticos) | `../results/runs/<run_id>/` | Não |

## Ordem recomendada de leitura

1. [`../README.md`](../README.md) — visão geral do TCC, pergunta de pesquisa, objetivos e hipótese.
2. [`metodologia/decisoes.md`](metodologia/decisoes.md) — estado atual, escolhas vigentes e pendências.
3. [`metodologia/protocolo-experimental.md`](metodologia/protocolo-experimental.md) — especificação completa dos recuperadores, braços `A/B/C` e métricas.
4. [`dados-e-consultas/dataset.md`](dados-e-consultas/dataset.md), [`dados-e-consultas/pareamento-g2-g3.md`](dados-e-consultas/pareamento-g2-g3.md), [`dados-e-consultas/variantes-consultas.md`](dados-e-consultas/variantes-consultas.md) e [`dados-e-consultas/congelamento-conjunto-experimental.md`](dados-e-consultas/congelamento-conjunto-experimental.md) — dados, validação semântica, reformulações e identidade do snapshot congelado.
5. [`experimentos/baseline-bm25-e-avaliacao.md`](experimentos/baseline-bm25-e-avaliacao.md), [`experimentos/dense-e5-e-avaliacao.md`](experimentos/dense-e5-e-avaliacao.md) e [`experimentos/hybrid-rrf-e-avaliacao.md`](experimentos/hybrid-rrf-e-avaliacao.md) — implementação de BM25, Dense e Hybrid (RRF), execuções descritivas nas consultas originais, métricas, truncamentos, composição da fusão e conferência com o artigo.
