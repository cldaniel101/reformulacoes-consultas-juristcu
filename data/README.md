# Dados do projeto

**Fonte prevista:** [JurisTCU — Hugging Face](https://huggingface.co/datasets/LeandroRibeiro/JurisTCU). Ver também o [artigo científico](https://link.springer.com/article/10.1007/s10579-025-09881-w).

Baixar **separadamente** `doc.csv`, `query.csv` e `qrel.csv`, pois têm esquemas distintos. A falha da pré-visualização automática não deve ser interpretada como CSVs inválidos.

Guardar os arquivos originais, sem alterações, em `data/raw/`. Colocar arquivos derivados em `data/processed/`. Essas pastas não são versionadas, exceto arquivos `.gitkeep`.

Ao baixar, documentar data, URL exata/revisão, checksums (por exemplo, SHA-256), licença, tamanhos, esquema, ausência/duplicidade de IDs e distribuição das relevâncias. **Não** adicionar nem redistribuir os CSVs ao GitHub sem conferir as condições de uso.

Os materiais de planejamento mencionam 16.045 documentos, 150 consultas e 2.250 julgamentos. Esses números ainda devem ser confirmados após a inspeção local. A limitação de 15 documentos julgados por consulta exige cautela na interpretação de Recall@10 e de documentos não julgados.
