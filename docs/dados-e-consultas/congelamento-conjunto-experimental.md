# Congelamento do conjunto experimental

## Versão liberada

Em 02/12/2026, revisei as 100 variantes coloquiais e ortográficas e aceitei
todas como equivalentes às suas consultas G3. Minha confirmação está
registrada por ID no
[CSV de validação humana](../../data/validation/variantes-coloquiais-ruido-validacao-humana.csv).

Liberei o [snapshot v2](../../data/manifests/conjunto-experimental-v2.json)
com 50 necessidades e 200 formulações para o Braço B. O Braço C tem
46 pares oficiais e o subconjunto concordante tem 37. Os textos e as
referências de qrels são os mesmos do v1.

```text
python scripts/freeze_experimental_set.py --check --spec data/manifests/conjunto-experimental-v2.json
```

## Snapshot histórico v1

**Freeze ID:** `juristcu-reformulacoes-v1`  
**Data do snapshot:** 01/12/2026  
**Verificação automatizada:** 02/12/2026  
**Especificação canônica:**
[`conjunto-experimental-v1.json`](../../data/manifests/conjunto-experimental-v1.json)

## Estado

Congelei o snapshot `v1` dos dados que definem o experimento. A especificação
versionada fixa, por caminho, tamanho e SHA-256, a revisão do JurisTCU, os três
CSVs originais, os registros de validação e o manifesto com as quatro
formulações de cada necessidade. Qualquer mudança de texto, mapeamento, corpus,
qrels ou status exigirá outro `freeze_id` e uma nova versão; o `v1` não será
sobrescrito.

Esse congelamento garante a identidade e a rastreabilidade dos artefatos, mas
não converte revisão assistida em validação humana. As 50 variantes coloquiais
e as 50 com ruído ortográfico continuam com `VALIDACAO_HUMANA=PENDENTE`.
Portanto, o snapshot está congelado, mas sua liberação para a comparação de
desempenho permanece `PENDENTE_VALIDACAO_HUMANA`. Não executei rankings nem
calculei métricas para essas variantes nesta etapa.

## Dados fixados

| Componente | Versão ou regra congelada |
| --- | --- |
| Dataset | `LeandroRibeiro/JurisTCU` |
| Revisão resolvida | `3315ff726bd0870cf857623a4c88860c9c60ec6a` |
| Corpus | 16.045 registros de `doc.csv` |
| Unidade de indexação | Um registro por documento, identificado por `KEY` |
| Texto indexado | Somente `ENUNCIADO`; `EXCERTO` excluído |
| Segmentação | Sem *chunking* |
| Consultas oficiais | 150 registros de `query.csv` |
| Qrels | 2.250 registros de `qrel.csv`, 15 por consulta |
| Necessidades do experimento principal | 50, ancoradas em G3 (`101`–`150`) |
| Variantes por necessidade | `ORIGINAL_G3`, `CURTA`, `COLOQUIAL`, `RUIDO_ORTOGRAFICO` |
| Linhas do manifesto | 200 (50 de cada tipo) |
| Qrels principais | ID G3 fixo da necessidade |
| Sensibilidade | Qrels G2 somente nos 46 pares oficiais validados |

Os arquivos originais permanecem em `data/raw/` e fora do Git. A versão exata
é recuperável pelas URLs ancoradas na revisão e verificável pelos hashes abaixo:

| Arquivo | SHA-256 |
| --- | --- |
| `doc.csv` | `5edd78a7e34457a015c345bbdca6b8fee3530423b29cdebfa9a907ce254300a8` |
| `query.csv` | `47a585390b7ea8615710302484223164a702b5a1f0a9a978239e1581fa9f3f64` |
| `qrel.csv` | `f13ce8d99ecbb61400af8f77b9cf96c735c3bd2ccdeaac8345891f828a914118` |
| `manifesto-consultas-experimentais-v1.csv` | `75635b42843b1e390ed2c22e95bf35d81e6c648cac485aaf07c8c39f4e1804cc` |

## Verificação reproduzível

Depois de baixar os CSVs brutos com `python scripts/download_juristcu.py`, a
integridade completa do snapshot pode ser conferida com:

```text
python scripts/freeze_experimental_set.py --check
```

O verificador é somente leitura. Ele confere:

1. tamanho e SHA-256 dos CSVs brutos, do manifesto e dos cinco artefatos-fonte;
2. contagens, unicidade de `KEY` e alinhamento `DOC_ID -> KEY` e
   `QUERY_ID -> ID`;
3. correspondência das consultas oficiais com `query.csv`;
4. correspondência das variantes curtas, coloquiais e ortográficas com seus
   registros de validação;
5. quatro variantes por necessidade, qrels G3 fixos e a elegibilidade da
   sensibilidade G2;
6. coerência entre as 100 validações humanas pendentes e o bloqueio de
   liberação experimental.

Em 02/12/2026, executei esse comando sobre os arquivos locais e todas as
verificações passaram. Isso é uma validação de integridade e alinhamento, não
uma execução experimental nem um resultado científico.
