# Dados do projeto

**Fonte prevista:** [JurisTCU — Hugging Face](https://huggingface.co/datasets/LeandroRibeiro/JurisTCU). Ver também o [artigo científico](https://link.springer.com/article/10.1007/s10579-025-09881-w) e o registro de aquisição em [`docs/dados-e-consultas/dataset.md`](../docs/dados-e-consultas/dataset.md).

## Estrutura de `data/`

| Subpasta | Conteúdo | Versionada no Git? |
| --- | --- | --- |
| `data/raw/` | CSVs originais do JurisTCU (`doc.csv`, `query.csv`, `qrel.csv`) e `juristcu-manifest.json` | Não (apenas `.gitkeep`) |
| `data/processed/` | Transformações derivadas regeneráveis (`corpus_enunciado_limpo.csv`, `g2_g3_pairs_review.csv`, `juristcu-inspection.json`, `embeddings/`) | Não (apenas `.gitkeep`) |
| `data/validation/` | Planilhas auditáveis e imutáveis de triagem assistida e validação humana (`pareamento-g2-g3-revisao.csv`, `pareamento-g2-g3-validacao-humana.csv`, `pareamento-g2-g3-variantes-curtas-validacao-humana.csv`, `variantes-coloquiais-ruido-validacao-assistida.csv`) | **Sim** (preservar byte a byte) |
| `data/manifests/` | Manifestos experimentais e especificações congeladas (`pareamento-g2-g3-elegibilidade-experimental.csv`, `manifesto-consultas-experimentais-v1.csv`, `conjunto-experimental-v1.json`) | **Sim** |

Baixar **separadamente** `doc.csv`, `query.csv` e `qrel.csv`, pois têm esquemas distintos. A falha da pré-visualização automática não deve ser interpretada como CSVs inválidos.

Guardar os arquivos originais, sem alterações, em `data/raw/`. Colocar arquivos derivados volumosos ou regeneráveis em `data/processed/`. Essas duas pastas não são versionadas, exceto arquivos `.gitkeep`. Planilhas de validação semântica e manifestos experimentais congelados ficam versionados em `data/validation/` e `data/manifests/`.

Ao baixar, documentar data, URL exata/revisão, checksums (por exemplo, SHA-256), licença, tamanhos, esquema, ausência/duplicidade de IDs e distribuição das relevâncias. **Não** adicionar nem redistribuir os CSVs ao GitHub sem conferir as condições de uso.

O download reproduzível pode ser feito, na raiz do repositório, com
`python scripts/download_juristcu.py`. O script fixa o commit resolvido e gera
um manifesto local com hashes; ele não executa a inspeção metodológica dos CSVs.
A auditoria estrutural pode ser repetida com
`python scripts/inspect_juristcu.py`.

O snapshot experimental versionado é identificado por
`juristcu-reformulacoes-v1`. Depois do download, conferir hashes, contagens,
alinhamento das consultas e qrels e correspondência das 200 formulações com:

```text
python scripts/freeze_experimental_set.py --check
```

O comando é somente leitura. O snapshot `v1` não deve ser sobrescrito;
qualquer mudança exige uma nova versão e outro `freeze_id`. A especificação e
o estado de liberação ficam em
[`manifests/conjunto-experimental-v1.json`](manifests/conjunto-experimental-v1.json).

Na revisão registrada em [`docs/dados-e-consultas/dataset.md`](../docs/dados-e-consultas/dataset.md), a inspeção
local confirmou 16.045 documentos, 150 consultas e 2.250 julgamentos, com 15
julgamentos por consulta. Essa cobertura limitada exige cautela na interpretação
de Recall@10 e dos documentos não julgados.

O experimento principal usará um documento por registro, preservará `KEY` e
derivará o texto somente de `ENUNCIADO`, sem alterar os CSVs originais. Texto
limpo ou outras representações derivadas deverão permanecer em
`data/processed/`. O texto limpo de `ENUNCIADO` é gerado pelo piloto em
`data/processed/corpus_enunciado_limpo.csv` (`KEY`, `ENUNCIADO_LIMPO`), não
versionado, com o SHA-256 canônico registrado em cada execução.
