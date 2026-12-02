# Referências e trilhas de levantamento bibliográfico

Este documento distingue publicações científicas verificadas, recursos de
dados/código e consultas exploratórias em mecanismos de busca. Todos os
metadados BibTeX (29 referências (16 preservadas e 13 acrescentadas em 02/12/2026)) estão em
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
  - **Função no TCC:** relatório técnico (preprint) da família de modelos `intfloat/multilingual-e5` (da qual deriva o `multilingual-e5-base` empregado no retriever Dense), incluindo o uso assimétrico dos prefixos `query:` e `passage:`.
- **CORMACK, CLARKE e BÜTTCHER (2009)** (`cormack2009rrf`) — *Reciprocal Rank Fusion Outperforms Condorcet and Individual Rank Learning Methods*. SIGIR 2009, p. 758–759. DOI: [10.1145/1571941.1572114](https://doi.org/10.1145/1571941.1572114).
  - **Função no TCC:** fundamenta a estratégia de combinação do retriever Hybrid (RRF com `k = 60` e pesos iguais, sem comparação direta de *scores* em escalas incompatíveis).

## 3. Modelos de linguagem, subpalavras e recuperação em português brasileiro

- **SOUZA, NOGUEIRA e LOTUFO (2020)** (`souza2020bertimbau`) — *BERTimbau: Pretrained BERT Models for Brazilian Portuguese*. BRACIS 2020, p. 403–417. DOI: [10.1007/978-3-030-61377-8_28](https://doi.org/10.1007/978-3-030-61377-8_28).
  - **Função no TCC:** referência de modelos BERT pré-treinados para o português brasileiro, contextualizando também os modelos avaliados e utilizados na construção do *pool* do JurisTCU (como variantes jurídicas derivadas do BERTimbau).
- **BONIFACIO et al. (2021)** (`bonifacio2021mmarco`) — *mMARCO: A Multilingual Version of the MS MARCO Passage Ranking Dataset*. arXiv:2108.13897. URL: [https://arxiv.org/abs/2108.13897](https://arxiv.org/abs/2108.13897).
  - **Função no TCC:** preprint de referência em recuperação neural multilíngue com português, baseado em tradução automática (inclusive base do reranqueador `unicamp-dl/mt5-3B-mmarco-en-pt` usado por Fernandes et al. na criação do *pool* do JurisTCU).
- **BOJANOWSKI, GRAVE, JOULIN e MIKOLOV (2017)** (`bojanowski2017enriching`) — *Enriching Word Vectors with Subword Information*. TACL, v. 5, p. 135–146. DOI: [10.1162/tacl_a_00051](https://doi.org/10.1162/tacl_a_00051).
  - **Função no TCC:** apoia a discussão sobre representações por subpalavras e tratamento de termos fora de vocabulário/variações ortográficas, sem presumir preservação automática do sentido jurídico.

## 4. Avaliação de recuperação, julgamentos incompletos e incerteza estatística

- **JÄRVELIN e KEKÄLÄINEN (2002)** (`jarvelin2002cumulated`) — *Cumulated Gain-Based Evaluation of IR Techniques*. *ACM Transactions on Information Systems*, v. 20, n. 4, p. 422–446. DOI: [10.1145/582415.582418](https://doi.org/10.1145/582415.582418).
  - **Função no TCC:** fundamenta o `nDCG@k` para julgamentos graduados (`0–3` no JurisTCU) e o desconto logarítmico por posição.
- **BUCKLEY e VOORHEES (2004)** (`buckley2004incomplete`) — *Retrieval Evaluation with Incomplete Information*. SIGIR 2004, p. 25–32. DOI: [10.1145/1008992.1009000](https://doi.org/10.1145/1008992.1009000).
  - **Função no TCC:** fundamenta os riscos metodológicos da avaliação sob qrels incompletos (15 documentos julgados por consulta no JurisTCU) e do viés de *pooling*.
- **SAKAI (2007)** (`sakai2007alternatives`) — *Alternatives to Bpref*. SIGIR 2007, p. 71–78. DOI: [10.1145/1277741.1277756](https://doi.org/10.1145/1277741.1277756).
  - **Função no TCC:** fundamenta a análise complementar em listas condensadas (restrita aos documentos julgados) prevista no protocolo v0.5 para investigar a influência de diferenças de cobertura (`Judged@10`).
- **EFRON e TIBSHIRANI (1993)** (`efron1993bootstrap`) — *An Introduction to the Bootstrap*. Chapman & Hall/CRC, Monographs on Statistics and Applied Probability, v. 57. ISBN 978-0-412-04231-7.
  - **Função no TCC:** fundamenta o método de reamostragem bootstrap e o intervalo de confiança percentil (2,5% e 97,5%) planejados para a análise estatística pareada no TCC II.

## 5. Complementação metodológica — variabilidade, ruído, comparação e avaliação

- **BAILEY et al. (2017)** (`bailey2017consistency`) — *Retrieval Consistency in the Presence of Query Variations*. SIGIR, p. 395–404. [DOI](https://doi.org/10.1145/3077136.3080839).
  - **Prioridade alta (TCC I):** investiga a consistência de rankings de cinco sistemas sob variantes sintáticas de 100 tópicos do UQV100. Permite distinguir eficácia (nDCG, Recall, MRR) de estabilidade dos resultados. O artigo usa RBO em relação a um ranking centróide; meu Overlap@10 é outro diagnóstico, não uma implementação de RBO.
- **ZHUANG e ZUCCON (2021)** (`zhuang2021typos`) — *Dealing with Typos for BERT-based Passage Retrieval and Ranking*. EMNLP, p. 2836–2842. [ACL Anthology](https://aclanthology.org/2021.emnlp-main.225/).
  - **Prioridade alta (TCC I):** demonstra experimentalmente que erros de digitação também prejudicam recuperadores densos e reranqueadores BERT no MS MARCO. Sustenta a análise do meu braço de ruído ortográfico e impede presumir invariância por subpalavras. O treinamento proposto pelos autores não faz parte do meu protocolo; idioma, perturbações, dados e modelos diferem.
- **THAKUR et al. (2021)** (`thakur2021beir`) — *BEIR: A Heterogeneous Benchmark for Zero-shot Evaluation of Information Retrieval Models*. NeurIPS Datasets and Benchmarks. [Anais](https://datasets-benchmarks-proceedings.neurips.cc/paper_files/paper/2021/hash/65b9eea6e1cc6bb9f0cd2a47751a186f-Abstract-round2.html).
  - **Prioridade alta (TCC I):** comparação de famílias de recuperadores em conjuntos heterogêneos sem ajuste específico ao domínio; contextualiza o uso de BM25 como baseline competitivo e a importância da avaliação empírica de Dense. Não estabelece desempenho esperado em português jurídico.
- **ZHAO et al. (2024)** (`zhao2024dense`) — *Dense Text Retrieval Based on Pretrained Language Models: A Survey*. ACM TOIS, v. 42, n. 4, art. 89. [DOI](https://doi.org/10.1145/3637870).
  - **Prioridade alta (TCC I):** revisão de arquiteturas, treinamento, indexação e integração na recuperação densa. Ajuda a delimitar bi-encoders, busca vetorial e combinação com modelos lexicais; distingue minha configuração sem ajuste fino de técnicas mais complexas.
- **MACAVANEY, MACDONALD e OUNIS (2022)** (`macavaney2022irmeasures`) — *Streamlining Evaluation with ir-measures*. ECIR, LNCS 13186, p. 305–310. [DOI](https://doi.org/10.1007/978-3-030-99739-7_38).
  - **Prioridade alta (TCC I):** citação do software de avaliação efetivamente empregado. A biblioteca padroniza interfaces e parametrização; não substitui a descrição dos ganhos, limiares, corte, referências de qrels e verificações independentes. [Documentação técnica](https://ir-measur.es/en/latest/).
- **SMUCKER, ALLAN e CARTERETTE (2007)** (`smucker2007comparison`) — *A Comparison of Statistical Significance Tests for Information Retrieval Evaluation*. CIKM, p. 623–632. [DOI](https://doi.org/10.1145/1321440.1321528).
  - **Prioridade alta (TCC II):** referência específica de IR sobre testes de comparação de sistemas, incluindo bootstrap e randomização. Complementa Efron e Tibshirani; não confundir teste de hipótese com IC percentil. Meu protocolo mantém reamostragem pareada por necessidade informacional (não por cada uma das 200 formulações independentemente), com 10.000 reamostragens e semente 42. Inferência e contrastes ainda não executados.

## 6. Levantamento em recuperação documental e jurídica em português

### 6.1. Trabalhos diretamente relacionados ao domínio

- **VAN OPIJNEN e SANTOS (2017)** (`vanopijnen2017relevance`) — *On the concept of relevance in legal information retrieval*. Artificial Intelligence and Law, v. 25, p. 65–87. [DOI](https://doi.org/10.1007/s10506-017-9195-8).
  - **Prioridade alta:** fundamentação conceitual das dimensões de relevância jurídica e das necessidades de busca. Sustenta a cautela com equivalência semântica, qrels fixos e generalização dos julgamentos; não propõe meu desenho específico.
- **DA SILVA JUNIOR, DE OLIVEIRA e PAES (2025)** (`silvajunior2025legal`) — *Evaluating text representations for unsupervised legal semantic textual similarity in Brazilian Portuguese*. Discover Data, v. 3, art. 23. [DOI](https://doi.org/10.1007/s44248-025-00052-4).
  - **Prioridade alta:** compara 16 métodos de representação/similaridade em textos jurídicos PT-BR. Os métodos retornam conjuntos distintos, e TF-IDF/BM25 permanecem úteis. A tarefa usa documento-âncora e critérios de similaridade, não as consultas ad hoc pareadas do JurisTCU; não equiparar suas métricas às minhas.
- **MENTZINGEN, ANTÓNIO e BACAO (2025)** (`mentzingen2025precedents`) — *Effectiveness in retrieving legal precedents: exploring text summarization and cutting-edge language models toward a cost-efficient approach*. Artificial Intelligence and Law. [DOI](https://doi.org/10.1007/s10506-025-09440-2).
  - **Prioridade alta:** estuda embeddings e representações documentais por sumarização em dados de tribunal administrativo brasileiro. Mostra a importância da extensão do texto e da representação na busca de precedentes. Minha comparação mantém ENUNCIADO fixo, sem sumarização nova, para isolar as formulações da consulta.
- **PEREIRA, Lucas, et al. (2026)** (`pereira2026nugget`) — *Legal Nugget Extraction for Granular Retrieval over Long Jurisprudential Texts*. STIL, p. 305–316. [ACL Anthology](https://aclanthology.org/2026.stil-1.26/).
  - **Prioridade alta:** trabalho publicado em outubro de 2026 que avalia recuperação de unidades jurídicas granulares, agregadas em rankings documentais, em quatro coleções, incluindo o próprio JurisTCU. Relata ganhos em coleções jurisprudenciais, mas não em todos os cenários. É uma comparação de representação/segmentação documental, não de reformulação da consulta. Ajuda a justificar a delimitação do meu objeto e a evitar comparações numéricas diretas entre pipelines.
- **PEREIRA, Jayr, et al. (2026)** (`pereira2026jua`) — *JUÁ — A Benchmark for Information Retrieval in Brazilian Legal Text Collections*. [arXiv:2604.06098](https://arxiv.org/abs/2604.06098). **Preprint.**
  - **Prioridade alta:** benchmark de recuperação jurídica brasileira que reúne diferentes regimes de busca, com métricas e protocolos compartilhados. Contextualiza JurisTCU, jurisprudência, normas e busca orientada por perguntas; discute diferenças entre recuperadores lexicais e densos conforme a coleção. Não substitui meu benchmark nem constitui validação independente das reformulações.
- **FERNANDES et al. (2026)** (`fernandes2026normastcu`) — *NormasTCU — A Brazilian Portuguese IR Dataset and an Evaluation of LLM-as-a-Judge for Relevance Assessment*. [arXiv:2608.27746](https://arxiv.org/abs/2608.27746). **Preprint de agosto de 2026.** A [versão editorial](https://doi.org/10.1016/j.ipm.2026.105151) aparece associada à edição de fevereiro de 2027; mantenho uma única entrada, na versão de 2026 disponível nesta revisão.
  - **Prioridade alta:** coleção de 14.469 documentos normativos, 46 consultas e 3.048 julgamentos humanos sobre 812 pares consulta-documento. Útil para discutir custo de anotação e limites de qrels em português jurídico. Não adoto LLM-as-a-judge nem uso NormasTCU para gerar julgamentos adicionais.

### 6.2. Recuperação em português fora do domínio jurídico

- **DE OLIVEIRA et al. (2024)** (`oliveira2024quati`) — *Quati: A Brazilian Portuguese Information Retrieval Dataset from Native Speakers*. STIL, p. 185–195. [ACL Anthology](https://aclanthology.org/2024.stil-1.19/).
  - **Prioridade alta:** coleção de IR com necessidades informacionais formuladas por falantes nativos de português brasileiro e avaliação de recuperadores, com anotação de relevância assistida por LLM. Complementa mMARCO, que se baseia em tradução automática. Domínio web geral, não jurídico; não atribuir os julgamentos a avaliadores exclusivamente humanos.

## 7. Mapa de uso para a escrita do relatório parcial

| Seção | Referências prioritárias | O que sustentam |
| --- | --- | --- |
| Problema e justificativa | Fernandes et al. (2026, JurisTCU); Penha et al. (2022); Bailey et al. (2016, 2017); van Opijnen e Santos (2017) | Variabilidade da consulta, busca jurídica e relevância |
| Recuperação lexical, densa e híbrida | Manning et al. (2008); Robertson e Zaragoza (2009); Zhao et al. (2024); Wang et al. (2024); Cormack et al. (2009); Thakur et al. (2021) | Fundamentos, modelos efetivamente usados e baseline competitivo |
| Trabalhos relacionados em PT-BR | de Oliveira et al. (2024); da Silva Junior et al. (2025); Mentzingen et al. (2025); Pereira, Lucas, et al. (2026); Pereira, Jayr, et al. (2026); Fernandes et al. (2026, NormasTCU) | Representação documental, recuperação jurídica e coleções nativas |
| Metodologia das variantes | Penha et al. (2022); Bailey et al. (2017); Zhuang e Zuccon (2021) | Preservação de necessidade, estabilidade, ruído e comparação |
| Avaliação e limitações | Järvelin e Kekäläinen (2002); Manning et al. (2008); Buckley e Voorhees (2004); MacAvaney et al. (2022); Sakai (2007) | Métricas, implementação e julgamentos incompletos |
| TCC II | Efron e Tibshirani (1993); Smucker et al. (2007); Sakai (2007) | Inferência pareada e análises de sensibilidade |

**Referências complementares, não núcleo obrigatório:** BERTimbau, Sentence-BERT, DPR, fastText e mMARCO contextualizam representações, modelos e recursos relacionados, mas não significam que eu usei essas arquiteturas específicas, treinamento ou benchmarks adicionais no experimento. O modelo efetivamente usado é multilingual-e5-base. Os 29 itens são um acervo de trabalho, não uma lista de citações obrigatórias; no relatório cito somente as fontes efetivamente utilizadas no argumento. Distinguir os dois trabalhos de Fernandes et al. (2026) e os dois de Pereira et al. (2026) por título/chave; o estilo bibliográfico determinará a desambiguação.

**Síntese do posicionamento:** o diferencial do meu estudo não é propor um novo recuperador nem segmentar/expandir documentos, e sim comparar os efeitos de formulações semanticamente equivalentes sobre BM25, Dense e Hybrid no JurisTCU, com referência de relevância fixa e análise pareada. A literatura anterior sustenta a pertinência dessa interseção; não permite alegar que o trabalho é o primeiro no mundo sem levantamento sistemático mais amplo. Resultados preliminares são descritivos e não confirmam significância.

**Registro da revisão (02/12/2026):** levantamento dirigido (não revisão sistemática) com buscas por recuperação documental/jurídica brasileira, embeddings, variações de consultas, erros ortográficos, relevância e avaliação pareada. Metadados e pertinência dos 13 acréscimos conferidos em páginas acadêmicas/editoriais, ACL Anthology, anais NeurIPS, índices bibliográficos e arXiv. O nível de inspeção variou entre resumo, metadados e trechos do texto; não equivale a fichamento integral. Preservei as 16 chaves anteriores para não quebrar citações. Preprints foram mantidos como tais; para NormasTCU não antecipei o ano da edição editorial. Não alterei protocolo, resultados, dados ou implementação.

## 8. Observação de Loula ainda sem referência identificada

Loula relatou uma pesquisa antiga, orientada por ele, que utilizou sinônimos e
WordNet e sofreu com limitações de vocabulário dos modelos disponíveis à época.
Como ainda não identifiquei bibliograficamente o trabalho com segurança, não o
incluo em `references.bib` nem o apresento como evidência publicada. WordNet
permanece contexto histórico, não ferramenta obrigatória do meu protocolo.

## 9. Trilhas de levantamento encaminhadas por Loula (para aprofundamento contínuo no TCC II)

Os links abaixo são consultas do Google Scholar encaminhadas por Loula; servem
como ponto de partida para expandir os trabalhos relacionados sobre recuperação
documental com embeddings em português, sem serem citados diretamente como
publicações:

- [document retrieval method embeddings portuguese](https://scholar.google.com.br/scholar?hl=pt-BR&as_sdt=0,5&authuser=1&q=document+retrieval+method+embeddings+portuguese&btnG=&ntpr=&sgst=1793972009_AUjE6Y7tD7KPcZJoB7zJDUoTMaWC6nX535KOKaVAykf-PJ5fVA)
- [document retrieval method vector representation portuguese](https://scholar.google.com.br/scholar?hl=pt-BR&as_sdt=0%2C5&authuser=1&q=document+retrieval+method+vector+representation+portuguese&btnG=)

Antes de incorporar qualquer nova publicação encontrada nessas buscas, conferirei
o texto original, metadados, idioma, domínio e relação com meu protocolo.
