# Referências e trilhas de levantamento bibliográfico

Este documento distingue publicações científicas verificadas, recursos de
dados/código e consultas exploratórias em mecanismos de busca. Todos os
metadados BibTeX (16 referências verificadas) estão em
[`../../references.bib`](../../references.bib).

## 1. Publicações centrais da pesquisa

### Benchmark e resultados de referência

- **FERNANDES et al. (2026)** (`fernandes2026juristcu`) — *JurisTCU: a Brazilian Portuguese information retrieval dataset with query relevance judgments*. *Language Resources and Evaluation*, v. 60, n. 1, artigo 23. DOI: [10.1007/s10579-025-09881-w](https://doi.org/10.1007/s10579-025-09881-w).
  - **Função no TCC:** fornece o benchmark JurisTCU, o contexto jurídico brasileiro, os grupos `G1`/`G2`/`G3`, os julgamentos de relevância e os resultados publicados usados como referência contextual. O [dataset](https://huggingface.co/datasets/LeandroRibeiro/JurisTCU) é um recurso associado, não uma publicação distinta.

### Variações e reformulações de consultas

- **PENHA, CÂMARA e HAUFF (2022)** (`penha2022evaluating`) — *Evaluating the Robustness of Retrieval Pipelines with Query Variation Generators*. ECIR 2022, LNCS v. 13185, p. 397–412. DOI: [10.1007/978-3-030-99736-6_27](https://doi.org/10.1007/978-3-030-99736-6_27).
  - **Função no TCC:** principal inspiração metodológica para classificar, gerar e avaliar variações que preservam a necessidade informacional. O [código dos autores](https://github.com/Guzpenha/query_variation_generators) é recurso de implementação. Os autores relatam quedas médias de eficácia próximas de 20% em seus próprios conjuntos; não trato esse valor como previsão para o JurisTCU. O título original contém “Robustness” e é preservado literalmente apenas na referência.
- **BAILEY, MOFFAT, SCHOLER e THOMAS (2016)** (`bailey2016uqv100`) — *UQV100: A Test Collection with Query Variability*. SIGIR 2016, p. 725–728. DOI: [10.1145/2911451.2914671](https://doi.org/10.1145/2911451.2914671).
  - **Função no TCC:** fundamenta a relevância científica da variabilidade de consultas em Recuperação de Informação, mostrando que diferentes formulações de uma mesma necessidade informacional alteram substancialmente os resultados de sistemas de busca.

## 2. Fundamentação dos métodos de recuperação (BM25, Dense e Hybrid)

- **MANNING, RAGHAVAN e SCHÜTZE (2008)** (`manning2008introduction`) — *Introduction to Information Retrieval*. Cambridge University Press. ISBN 978-0-521-86571-5.
  - **Função no TCC:** base conceitual de Recuperação de Informação, indexação, modelos lexicais, espaço vetorial e avaliação de rankings.
- **ROBERTSON e ZARAGOZA (2009)** (`robertson2009probabilistic`) — *The Probabilistic Relevance Framework: BM25 and Beyond*. *Foundations and Trends in Information Retrieval*, v. 3, n. 4, p. 333–389. DOI: [10.1561/1500000019](https://doi.org/10.1561/1500000019).
  - **Função no TCC:** referência teórica do modelo probabilístico BM25 e de seus parâmetros `k1` e `b`.
- **REIMERS e GUREVYCH (2019)** (`reimers2019sentencebert`) — *Sentence-BERT: Sentence Embeddings using Siamese BERT-Networks*. EMNLP-IJCNLP 2019, p. 3982–3992. DOI: [10.18653/v1/D19-1410](https://doi.org/10.18653/v1/D19-1410).
  - **Função no TCC:** fundamenta arquiteturas *bi-encoder* para embeddings densos comparáveis por similaridade de cosseno e dá origem à biblioteca `sentence-transformers` usada no Dense.
- **KARPUKHIN et al. (2020)** (`karpukhin2020dense`) — *Dense Passage Retrieval for Open-Domain Question Answering*. EMNLP 2020, p. 6769–6781. DOI: [10.18653/v1/2020.emnlp-main.550](https://doi.org/10.18653/v1/2020.emnlp-main.550).
  - **Função no TCC:** referência seminal da recuperação densa baseada em *dual encoders* e contraste com busca lexical BM25.
- **WANG et al. (2024)** (`wang2024multilinguale5`) — *Multilingual E5 Text Embeddings: A Technical Report*. arXiv:2402.05672. URL: [https://arxiv.org/abs/2402.05672](https://arxiv.org/abs/2402.05672).
  - **Função no TCC:** relatório técnico da família de modelos `intfloat/multilingual-e5` (da qual deriva o `multilingual-e5-base` empregado no retriever Dense), incluindo o uso assimétrico dos prefixos `query:` e `passage:`.
- **CORMACK, CLARKE e BÜTTCHER (2009)** (`cormack2009rrf`) — *Reciprocal Rank Fusion Outperforms Condorcet and Individual Rank Learning Methods*. SIGIR 2009, p. 758–759. DOI: [10.1145/1571941.1572114](https://doi.org/10.1145/1571941.1572114).
  - **Função no TCC:** fundamenta a estratégia de combinação do retriever Hybrid (RRF com `k = 60` e pesos iguais, sem comparação direta de *scores* em escalas incompatíveis).

## 3. Modelos de linguagem, subpalavras e recuperação em português brasileiro

- **SOUZA, NOGUEIRA e LOTUFO (2020)** (`souza2020bertimbau`) — *BERTimbau: Pretrained BERT Models for Brazilian Portuguese*. BRACIS 2020, p. 403–417. DOI: [10.1007/978-3-030-61377-8_28](https://doi.org/10.1007/978-3-030-61377-8_28).
  - **Função no TCC:** referência de modelos BERT pré-treinados para o português brasileiro, contextualizando também os modelos avaliados e utilizados na construção do *pool* do JurisTCU (como variantes jurídicas derivadas do BERTimbau).
- **BONIFACIO et al. (2021)** (`bonifacio2021mmarco`) — *mMARCO: A Multilingual Version of the MS MARCO Passage Ranking Dataset*. arXiv:2108.13897. URL: [https://arxiv.org/abs/2108.13897](https://arxiv.org/abs/2108.13897).
  - **Função no TCC:** referência central em recuperação neural multilíngue com português (inclusive base do reranqueador `unicamp-dl/mt5-3B-mmarco-en-pt` usado por Fernandes et al. na criação do *pool* do JurisTCU).
- **BOJANOWSKI, GRAVE, JOULIN e MIKOLOV (2017)** (`bojanowski2017enriching`) — *Enriching Word Vectors with Subword Information*. TACL, v. 5, p. 135–146. DOI: [10.1162/tacl_a_00051](https://doi.org/10.1162/tacl_a_00051).
  - **Função no TCC:** apoia a discussão sobre representações por subpalavras e tratamento de termos fora de vocabulário/variações ortográficas, sem presumir preservação automática do sentido jurídico.

## 4. Avaliação de recuperação, julgamentos incompletos e incerteza estatística

- **JÄRVELIN e KEKÄLÄINEN (2002)** (`jarvelin2002cumulated`) — *Cumulated Gain-Based Evaluation of IR Techniques*. *ACM Transactions on Information Systems*, v. 20, n. 4, p. 422–446. DOI: [10.1145/582415.582418](https://doi.org/10.1145/582415.582418).
  - **Função no TCC:** fundamenta o `nDCG@k` para julgamentos graduados (`0–3` no JurisTCU) e o desconto logarítmico por posição.
- **BUCKLEY e VOORHEES (2004)** (`buckley2004incomplete`) — *Retrieval Evaluation with Incomplete Information*. SIGIR 2004, p. 25–32. DOI: [10.1145/1008992.1009000](https://doi.org/10.1145/1008992.1009000).
  - **Função no TCC:** fundamenta os riscos metodológicos da avaliação sob qrels incompletos (15 documentos julgados por consulta no JurisTCU) e do viés de *pooling*.
- **SAKAI (2007)** (`sakai2007alternatives`) — *Alternatives to Bpref*. SIGIR 2007, p. 71–78. DOI: [10.1145/1277741.1277756](https://doi.org/10.1145/1277741.1277756).
  - **Função no TCC:** fundamenta a análise complementar em listas condensadas (restrita aos documentos julgados) prevista no protocolo v0.5 para controlar diferenças de cobertura (`Judged@10`).
- **EFRON e TIBSHIRANI (1993)** (`efron1993bootstrap`) — *An Introduction to the Bootstrap*. Chapman & Hall/CRC, Monographs on Statistics and Applied Probability, v. 57. ISBN 978-0-412-04231-7.
  - **Função no TCC:** fundamenta o método de reamostragem bootstrap e o intervalo de confiança percentil (2,5% e 97,5%) planejados para a análise estatística pareada no TCC II.

## 5. Observação de Loula ainda sem referência identificada

Loula relatou uma pesquisa antiga, orientada por ele, que utilizou sinônimos e
WordNet e sofreu com limitações de vocabulário dos modelos disponíveis à época.
Como ainda não identifiquei bibliograficamente o trabalho com segurança, não o
incluo em `references.bib` nem o apresento como evidência publicada. WordNet
permanece contexto histórico, não ferramenta obrigatória do meu protocolo.

## 6. Trilhas de levantamento encaminhadas por Loula (para aprofundamento contínuo no TCC II)

Os links abaixo são consultas do Google Scholar encaminhadas por Loula; servem
como ponto de partida para expandir os trabalhos relacionados sobre recuperação
documental com embeddings em português, sem serem citados diretamente como
publicações:

- [document retrieval method embeddings portuguese](https://scholar.google.com.br/scholar?hl=pt-BR&as_sdt=0,5&authuser=1&q=document+retrieval+method+embeddings+portuguese&btnG=&ntpr=&sgst=1793972009_AUjE6Y7tD7KPcZJoB7zJDUoTMaWC6nX535KOKaVAykf-PJ5fVA)
- [document retrieval method vector representation portuguese](https://scholar.google.com.br/scholar?hl=pt-BR&as_sdt=0%2C5&authuser=1&q=document+retrieval+method+vector+representation+portuguese&btnG=)

Antes de incorporar qualquer nova publicação encontrada nessas buscas, conferirei
o texto original, metadados, idioma, domínio e relação com meu protocolo.
