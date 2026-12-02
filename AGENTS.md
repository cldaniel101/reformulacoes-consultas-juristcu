# Contexto e instruções para assistentes de programação

Leia `README.md`, `docs/README.md`, `docs/metodologia/decisoes.md` e
`docs/metodologia/protocolo-experimental.md` antes de propor alterações.

## Identidade do projeto

Este é meu TCC de Engenharia de Computação da UEFS. Meu tema de referência é
**Impacto de reformulações de consultas nos resultados da recuperação de
documentos jurídicos em português brasileiro**.

Loula aprovou a mudança de tema e o direcionamento científico em Recuperação de
Informação na reunião de 06/11/2026. Essa aprovação não implica aprovação
individual de todas as escolhas técnicas nem conclusão da formalização
administrativa da mudança.

Tenho autonomia para tomar e documentar decisões de pesquisa sem consultar
Loula continuamente. Loula acompanha e aconselha o trabalho, mantendo suas
responsabilidades acadêmicas de orientação. As decisões técnicas documentadas
devem ser respeitadas até que eu as altere explicitamente.

## Voz da documentação

- Escreva as referências a mim e às minhas decisões sempre na primeira pessoa
  (`eu`, `meu`, `minha`), sem referências em terceira pessoa.
- Chame meu professor de **Loula** em todas as documentações.

## Guardrails científicos

1. Estudar **recuperação documental**. Este trabalho não é um projeto de RAG,
   chatbot ou agente tutor.
2. Benchmark inicial: **JurisTCU**. Métodos centrais: **BM25, Dense, Hybrid**.
   Métricas centrais: **nDCG@10, Recall@10, MRR@10**; `Judged@10` é diagnóstico
   de cobertura.
3. Ordem de implementação: inspeção de dados → BM25 → avaliação básica → Dense
   → Hybrid → análise de reformulações.
4. Nunca invente resultados, métricas, validações, experimentos executados,
   referências ou aprovações acadêmicas.
5. Diferencie sempre **proposta**, **decisão metodológica**, **implementação**,
   **execução experimental** e **resultado científico**.
6. Não assuma equivalência entre G2/G3 nem reutilização de qrels sem verificação
   de IDs, revisão semântica e protocolo de relevância fundamentado.
7. Considere **não julgados** separadamente de irrelevantes; documente o
   tratamento adotado.
8. Mantenha iguais, entre os métodos, as escolhas de texto/identificadores e as
   condições de comparação, salvo justificativa registrada.
9. Antes de calcular métricas, explicite os limiares de relevância binária, o
   significado de cada métrica e o tratamento dos casos sem relevantes
   julgados.
10. Reformulações devem preservar a intenção de consulta; documente geração,
    parâmetros, sementes aleatórias e revisão humana. Não introduza mudanças
    metodológicas silenciosas.
11. Use “impacto”, “efeitos”, “variação de desempenho” ou “alterações nos
    resultados” na caracterização ativa da pesquisa. Preserve “robustness”
    apenas em títulos bibliográficos reais e “robustez” no histórico quando
    necessário para registrar a evolução do projeto.
12. Trate ampliações do escopo como propostas até que eu as decida e documente;
    não atribua a Loula aprovação de detalhes que ele não aprovou
    individualmente.

## Minhas decisões metodológicas atuais

Estas escolhas que defini orientam a implementação. A aprovação do tema por
Loula não deve ser apresentada como aprovação individual destes detalhes:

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
- Na análise do impacto das reformulações, usar qrels G3 fixos entre as
  variantes da necessidade validada; avaliação cruzada com qrels G2 fixos
  somente no subconjunto de pares oficiais validados. Não misturar agregados.
- Não exigir tabela de origem `consulta -> KEY`, mas registrar a limitação.
  Se G2 oficial não for validada, gerar variante curta derivada de G3 com ID
  próprio, sem herdar qrels G2. Validar humanamente todas as variantes antes
  da comparação; manter amostra principal completa e registrar exclusões.
- Não produzir novos qrels no escopo principal nem fundir notas. Reportar
  Judged@10, Overlap@10 e contrastes cruzados conforme protocolo v0.4.
- Usar ganho `2^SCORE - 1` no nDCG@10 e `SCORE >= 1` em Recall@10 e MRR@10.
  A diferença absoluta pareada contra G3 é o indicador principal; a variação
  relativa é secundária e exige referência positiva.
- Planejar bootstrap pareado de 95%, 10.000 reamostragens por necessidade e
  semente `42`; intervalo percentil (2,5% e 97,5%).
- Não ajustar parâmetros com base no conjunto principal de avaliação.

## Práticas de engenharia

- Utilize Python e código modular em `src/` e execuções reprodutíveis em
  `scripts/`.
- Inclua testes pequenos em `tests/` para alinhamento de IDs, métricas e
  casos-limite antes de experimentos extensos.
- As famílias de bibliotecas e o modelo inicial já foram selecionados; fixe e
  registre versões e revisão do modelo antes de implementar ou executar.
- Preserve CSVs originais em `data/raw/` sem modificá-los; transformações devem
  ir a `data/processed/`.
- Não versione datasets, índices vetoriais grandes, caches, segredos,
  credenciais ou arquivos `.env`.
- Registre configuração, revisão do dataset, modelo, sementes, parâmetros e
  data em cada execução.
- Ao implementar o piloto BM25, implemente no mesmo trabalho o registrador
  automático de execuções em `results/runs/`; não dependa de anotações manuais
  e reutilize essa infraestrutura em Dense e Hybrid.
- Prefira saídas CSV/JSON estruturadas e tabelas de avaliação verificáveis;
  gráficos são complementares.
- Atualize `README.md` e `docs/metodologia/decisoes.md` ao incorporar decisões
  novas e justifique alterações relevantes.

## Mapa de diretórios (referência rápida para IA)

- `docs/metodologia/`: `decisoes.md` e `protocolo-experimental.md` (regras e
  decisões ativas).
- `docs/dados-e-consultas/`: `dataset.md`, `pareamento-g2-g3.md` e
  `variantes-consultas.md`.
- `docs/experimentos/`: relatórios técnicos e conferências de métodos
  (`baseline-bm25-e-avaliacao.md`, `dense-e5-e-avaliacao.md`,
  `hybrid-rrf-e-avaliacao.md`).
- `docs/bibliografia/`: `referencias.md` (`references.bib` fica na raiz).
- `docs/historico/`: consolidações históricas e notas operacionais arquivadas
  (não usar como instruções ativas).
- `data/validation/`: CSVs versionados e imutáveis de triagem assistida e
  validação humana (preservar byte a byte).
- `data/manifests/`: manifestos experimentais versionados
  (`pareamento-g2-g3-elegibilidade-experimental.csv`,
  `manifesto-consultas-experimentais-v1.csv`, `conjunto-experimental-v1.json`).
- `data/raw/` e `data/processed/`: dados brutos e derivados regeneráveis (fora do
  Git).
- `results/`: resumos pequenos verificáveis versionados; `results/runs/` guarda
  execuções completas e rankings (fora do Git).

## Estado atual

O repositório contém auditoria estrutural do dataset, o baseline BM25, o
retriever Dense (`intfloat/multilingual-e5-base`), o retriever Hybrid (RRF
`k=60`, pesos iguais, entradas top-100 de BM25 e Dense com aritmética racional
exata), o pipeline de avaliação (`ir-measures`, `Judged@10`, `Overlap@10`) com
verificação de alinhamento de IDs e o registrador automático de execuções
(`docs/experimentos/baseline-bm25-e-avaliacao.md`,
`docs/experimentos/dense-e5-e-avaliacao.md` e
`docs/experimentos/hybrid-rrf-e-avaliacao.md`). BM25, Dense e Hybrid já foram
executados nas 150 consultas originais oficiais (`G1`, `G2` e `G3` separados,
sobre a mesma unidade de indexação — `clean_corpus_sha256` idêntico — com
top-100 e top-10 em `results/runs/` e tabelas-resumo verificáveis em
`results/`), cobrindo o Braço A descritivo e a âncora `ORIGINAL_G3`; o BM25
também conta com a conferência com Fernandes et al. (2026) e a primeira tabela e
parágrafo de interpretação para o TCC I. Resultados comparativos sobre o impacto
das reformulações (Braços B e C) ainda não existem. A revisão humana dos 50
pares G2/G3 foi concluída: 46 G2 oficiais foram aceitas, quatro permaneceram
duvidosas e receberam variantes curtas derivadas de G3, também validadas. A
etapa curta tem 50 necessidades elegíveis, a avaliação cruzada tem 46 pares e o
subconjunto concordante tem 37. Em 02/12/2026, também foram confirmadas
humanamente as 50 variantes coloquiais e as 50 com ruído ortográfico, liberando
o snapshot `juristcu-reformulacoes-v2` para comparação. Os CSVs em
`data/validation/` e `data/manifests/` são registros de auditoria e devem ser
preservados. A prioridade acadêmica imediata também inclui formalizar
administrativamente a mudança de tema. O piloto BM25 é desejável, não
obrigatório no TCC I.
