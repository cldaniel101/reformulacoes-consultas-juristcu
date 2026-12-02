# JurisTCU — aquisição e proveniência

Este documento registra como obter o benchmark sem versionar uma segunda cópia
do corpus. Os CSVs originais devem permanecer inalterados em `data/raw/`; dados
transformados devem ser gravados em `data/processed/`.

## Fonte e licença

- Repositório oficial: [LeandroRibeiro/JurisTCU](https://huggingface.co/datasets/LeandroRibeiro/JurisTCU)
- Arquivos esperados: `doc.csv`, `query.csv` e `qrel.csv`
- Licença declarada no cartão do dataset: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
- Revisão observada em 03/11/2026: `3315ff726bd0870cf857623a4c88860c9c60ec6a`
- Revisão baixada em 03/11/2026: `3315ff726bd0870cf857623a4c88860c9c60ec6a`

A revisão foi baixada e conferida localmente, mas só deverá ser tratada como a
versão experimental se for mantida nas execuções posteriores.

## Artigo e resultados de referência publicados

O artigo de Fernandes et al. (2026) descreve o JurisTCU com 16.045 documentos,
150 consultas em três grupos e 2.250 julgamentos de relevância. Os autores
relatam 14 experimentos: um baseline BM25, sete configurações de expansão
documental e seis configurações de recuperação semântica.

Para consultas curtas em palavras-chave, os autores publicaram melhorias
superiores a 45% em P@10, R@10 e nDCG@10 com expansão documental lexical em
relação ao BM25 de referência. Os embeddings da OpenAI alcançaram melhorias
próximas de 70% nessas métricas, enquanto nenhum dos modelos baseados em BERT
avaliados superou o baseline. Esses valores pertencem ao artigo; **não são
resultados obtidos neste TCC** nem previsões para meus experimentos.

O estudo avaliou expansão dos documentos com `docT5query` e com sinônimos ou
termos relacionados produzidos por LLMs. Isso é diferente de reformular a
consulta: meu objeto é aplicar formulações semanticamente equivalentes da mesma
necessidade aos recuperadores e observar alterações nos resultados.

### Valores de referência do `BM25 (baseline)` no artigo (Tabelas 5, 6 e 7)

No texto publicado na Springer (*Language Resources and Evaluation*, v. 60,
artigo 23, 2026), os autores reportam os seguintes valores percentuais para o
`BM25 (baseline)` (`ENUNCIADO + EXCERTO`, `k1 = 1,2`, `b = 0,75`, relevância
binária `SCORE != 0`):

| Grupo | Caracterização no artigo (Tabela 3) | `P@10` (%) | `R@10` (%) | `MRR@10` (%) | `nDCG@10` (%) |
| --- | --- | ---: | ---: | ---: | ---: |
| **G1** | 50 consultas reais mais frequentes (*log*), média `3,5` palavras | 23,8 | 19,7 | 53,9 | 27,5 |
| **G2** | 50 consultas sintéticas em palavras-chave, média `6,5` palavras | 37,8 | 31,8 | 86,7 | 51,1 |
| **G3** | 50 perguntas sintéticas completas, média `16,5` palavras | 38,8 | 34,5 | 91,8 | 53,3 |

Na Seção 3.2 (p. 6), o artigo informa comprimento médio de `306` caracteres
(`47` palavras) para `ENUNCIADO` (`SUMMARY`) e de `4.387` caracteres (`660`
palavras) para `EXCERTO` (`EXCERPT`). Na Seção 3.4 e no Apêndice A (Figuras 3 e
8), detalha que cada consulta teve `15` documentos pré-selecionados (`10` do
reranqueador `unicamp-dl/mt5-3B-mmarco-en-pt` sobre a união dos top-300 de BM25
e `rufimelo/Legal-BERTimbau-sts-large-ma-v3`, mais `5` documentos sorteados do
top-1000 do BM25) e anotados pelo GPT-4 exclusivamente sobre `{ENUNCIADO}` na
escala `0` (*irrelevante*), `1` (*relacionado — apenas no tópico*), `2`
(*relevante — responde parcialmente*) e `3` (*altamente relevante*), com revisão
posterior de um especialista que concordou integralmente com as notas
automáticas.

### Limites para comparação com este TCC

Uma comparação com os números publicados exige registrar, no mínimo:

- o artigo indexou `ENUNCIADO` e `EXCERTO` no BM25 (`47 + 660` palavras em
  média), enquanto minha configuração principal usa apenas `ENUNCIADO` em todos
  os métodos (alinhada tanto aos experimentos densos da Seção 4.1.2 quanto ao
  campo avaliado nos qrels da Figura 8);
- o artigo não especifica a biblioteca/*engine* exata do BM25, a limpeza de
  HTML, a remoção de *stopwords*, o *stemming* em português nem a função de
  ganho do `nDCG@10`;
- os experimentos densos do artigo usaram `ENUNCIADO`, mas modelos distintos do
  `intfloat/multilingual-e5-base` que selecionei;
- expansão documental e reformulação de consultas são intervenções diferentes;
- os qrels são incompletos (`15` documentos por consulta) e sua construção pode
  introduzir efeitos de *pooling* e viés de confirmação; não julgados não são
  comprovadamente irrelevantes;
- na Figura 1 do artigo, `KEY` é ilustrada com o prefixo
  `"JURISPRUDENCIA-SELECIONADA-1689"`, ao passo que nos CSVs distribuídos
  (`doc.csv` e `qrel.csv`) `KEY` e `DOC_ID` contêm apenas os dígitos
  (`"1689"`), mantendo correspondência exata entre si;
- o domínio é a jurisprudência do TCU e não autoriza generalização automática
  para outros domínios jurídicos.

Por essas razões, uso os resultados do artigo como referência contextual, não
como baseline numericamente reproduzido sem ressalvas. O confronto detalhado
com minha execução do BM25 nas consultas originais está em
[`../experimentos/baseline-bm25-e-avaliacao.md`](../experimentos/baseline-bm25-e-avaliacao.md).

## Download reproduzível

Na raiz do repositório, executar:

```powershell
python scripts/download_juristcu.py
```

O comando resolve `main` para um commit imutável antes de baixar os arquivos e
grava `data/raw/juristcu-manifest.json` com a revisão, a data, as URLs, os
tamanhos e os hashes SHA-256. CSVs e manifesto ficam ignorados pelo Git.

Para reproduzir exatamente uma revisão já registrada:

```powershell
python scripts/download_juristcu.py --revision <commit-de-40-caracteres>
```

O script não substitui arquivos existentes por padrão. Use `--force` apenas
quando a substituição for intencional; depois, confira e registre a mudança de
revisão.

## Auditoria estrutural executada

Em 03/11/2026, a auditoria local da revisão acima observou:

- `doc.csv`: 94.482.415 bytes, 16.045 linhas e 16.045 `KEY`s únicas;
- `query.csv`: 12.573 bytes, 150 linhas e 150 `ID`s únicos;
- `qrel.csv`: 74.290 bytes e 2.250 linhas;
- `query.csv` contém três blocos de 50 consultas: `search log` (IDs 1–50),
  `expression from LLM question` (IDs 51–100) e `LLM` (IDs 101–150);
- 150 consultas presentes nos qrels, cada uma com 15 julgamentos;
- 1.651 documentos distintos presentes nos qrels;
- nenhum ID vazio, duplicado ou sem correspondência entre os três arquivos;
- nenhum par `QUERY_ID`/`DOC_ID` duplicado;
- notas: 430 julgamentos com `SCORE=0`, 528 com `SCORE=1`, 513 com
  `SCORE=2` e 779 com `SCORE=3`.
- com o limiar preliminar `SCORE >= 1`, todas as 150 consultas possuem ao menos
  um documento relevante julgado; a quantidade varia de 6 a 15 por consulta;
- na análise de sensibilidade proposta com `SCORE >= 2`, todas as consultas
  também possuem positivos julgados, variando de 1 a 15 por consulta.

Hashes SHA-256 conferidos:

```text
doc.csv    5edd78a7e34457a015c345bbdca6b8fee3530423b29cdebfa9a907ce254300a8
query.csv  47a585390b7ea8615710302484223164a702b5a1f0a9a978239e1581fa9f3f64
qrel.csv   f13ce8d99ecbb61400af8f77b9cf96c735c3bd2ccdeaac8345891f828a914118
```

A checagem pode ser repetida com:

```powershell
python scripts/inspect_juristcu.py
```

O relatório estruturado é gravado em
`data/processed/juristcu-inspection.json`, fora do Git. Essa auditoria confirma
integridade e alinhamento estrutural, mas não decide equivalência G2/G3, limiar
de relevância nem tratamento dos não julgados.

### Evidência sobre os pares candidatos e a validação humana

Os textos indicam pares candidatos entre as expressões curtas dos IDs 51–100 e
as perguntas completas dos IDs 101–150, usando deslocamento `+50`. O protocolo
publicado sustenta esse pareamento candidato, e minha revisão humana da
preservação da intenção foi concluída em 01/12/2026. Isso não comprova a
identidade do documento de origem por identificador.

Nos qrels observados, **nenhum dos 50 pares candidatos possui o mesmo conjunto
de 15 documentos julgados**. A interseção por par varia de 2 a 11 documentos,
com média de 5,98; a união varia de 19 a 28, com média de 24,02. Entre os 299
julgamentos compartilhados, 218 (72,91%) mantêm a mesma nota e 81 têm notas
diferentes. Nenhum par possui qrels idênticos quando as notas também são
consideradas. Com `SCORE >= 1`, nenhum par tem o mesmo conjunto de positivos;
com `SCORE >= 2`, isso ocorre apenas nos pares 13, 17, 39 e 41.

Essas contagens não autorizam copiar, mesclar ou compartilhar qrels entre G2 e
G3. Um documento ausente do qrel de uma consulta é não julgado nessa consulta e
não deve receber, por inferência, a nota zero observada ou não observada na
outra formulação.

O artigo descreve G2 e G3 como duas representações da mesma pergunta refinada
para cada um dos 50 documentos mais acessados. Contudo, os arquivos publicados
não contêm a ligação entre os IDs das consultas e o `KEY` do documento usado na
geração. A origem comum é sustentada pelo procedimento publicado e pelo
alinhamento das listas, mas a identidade do documento de origem não pode ser
auditada por identificador com os CSVs atuais.

## Registro antes dos experimentos

Antes dos experimentos, ainda é necessário registrar:

- procedimentos e validação humana das variantes coloquiais e com ruído
  ortográfico; a etapa curta já possui 50 necessidades elegíveis, sendo 46
  pares oficiais elegíveis para avaliação cruzada e 37 no subconjunto
  concordante, conforme o
  [histórico de validação e qrels](../historico/historico-validacao-e-qrels.md);
- aplicar o [protocolo v0.5](../metodologia/protocolo-experimental.md): qrels G3 fixos, sensibilidade
  cruzada nos pares oficiais validados e cobertura; a falta do KEY de origem é
  limitação registrada, não pré-requisito para iniciar;
- manter os qrels originais, sem fusão ou novos julgamentos no escopo principal;
  não julgados têm ganho zero operacional, mas não são irrelevantes comprovados;
- qualquer divergência em relação ao cartão do dataset.

O visualizador agregado do Hugging Face pode falhar porque os três CSVs têm
esquemas diferentes. Isso não demonstra, por si só, que os arquivos individuais
sejam inválidos.
