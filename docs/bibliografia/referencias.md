# Referências e trilhas de levantamento bibliográfico

Este documento distingue publicações científicas, recursos de dados ou código e
consultas exploratórias em mecanismos de busca. Os metadados BibTeX estão em
[`../../references.bib`](../../references.bib).

## Publicações principais

### Benchmark e resultados de referência

FERNANDES, Leandro Carísio; RIBEIRO, Leandro dos Santos; DE CASTRO, Marcos
Vinícius Borela; DA SILVA PACHECO, Leonardo Augusto; DE OLIVEIRA SANDES, Edans
Flávius. **JurisTCU: a Brazilian Portuguese information retrieval dataset with
query relevance judgments**. *Language Resources and Evaluation*, v. 60,
artigo 23, 2026. DOI:
[10.1007/s10579-025-09881-w](https://doi.org/10.1007/s10579-025-09881-w).

Função no TCC: fornecer o benchmark JurisTCU, o contexto jurídico brasileiro,
as consultas, os documentos, os julgamentos de relevância e os resultados
publicados que usarei como referência contextual. O
[dataset](https://huggingface.co/datasets/LeandroRibeiro/JurisTCU) é um recurso
associado, não uma publicação distinta.

### Metodologia de variações de consultas

PENHA, Gustavo; CÂMARA, Arthur; HAUFF, Claudia. **Evaluating the Robustness of
Retrieval Pipelines with Query Variation Generators**. In: *Advances in
Information Retrieval*. Lecture Notes in Computer Science, v. 13185, p.
397–412. Springer International Publishing, 2022. DOI:
[10.1007/978-3-030-99736-6_27](https://doi.org/10.1007/978-3-030-99736-6_27).

Função no TCC: fornecer a principal inspiração metodológica para classificar,
gerar e avaliar variações de consultas que preservam a necessidade
informacional. O
[código dos autores](https://github.com/Guzpenha/query_variation_generators) é
um recurso de implementação, não uma referência científica adicional.

O artigo relata quedas médias de eficácia próximas de 20% nos conjuntos e
pipelines estudados pelos autores. Não tratarei esse valor como previsão
universal nem como resultado do JurisTCU. O título original contém
“Robustness” e deve ser preservado literalmente.

## Apoio técnico sobre subpalavras

BOJANOWSKI, Piotr; GRAVE, Edouard; JOULIN, Armand; MIKOLOV, Tomas. **Enriching
Word Vectors with Subword Information**. *Transactions of the Association for
Computational Linguistics*, v. 5, p. 135–146, 2017. DOI:
[10.1162/tacl_a_00051](https://doi.org/10.1162/tacl_a_00051).

Função no TCC: apoiar a discussão conceitual sobre representações por
subpalavras e a possibilidade de construir vetores para termos não observados
no treinamento. Essa referência não demonstra, por si só, que representações
atuais preservam corretamente o sentido de sinônimos raros ou termos jurídicos.

## Observação de Loula ainda sem referência identificada

Loula relatou uma pesquisa antiga, orientada por ele, que utilizou sinônimos e
WordNet e sofreu com limitações de vocabulário dos modelos disponíveis à época.
Como ainda não identifiquei bibliograficamente o trabalho com segurança, não o
incluo em `references.bib` nem o apresento como evidência publicada. WordNet
permanece contexto histórico, não ferramenta obrigatória do meu protocolo.

## Trilhas de levantamento encaminhadas por Loula

Os links abaixo são consultas do Google Scholar. Eles servem como pontos de
partida para identificar e avaliar publicações; não são artigos científicos e
não devem ser citados como resultados:

- [document retrieval method embeddings portuguese](https://scholar.google.com.br/scholar?hl=pt-BR&as_sdt=0,5&authuser=1&q=document+retrieval+method+embeddings+portuguese&btnG=&ntpr=&sgst=1793972009_AUjE6Y7tD7KPcZJoB7zJDUoTMaWC6nX535KOKaVAykf-PJ5fVA)
- [document retrieval method vector representation portuguese](https://scholar.google.com.br/scholar?hl=pt-BR&as_sdt=0%2C5&authuser=1&q=document+retrieval+method+vector+representation+portuguese&btnG=)

Antes de incorporar qualquer resultado encontrado nessas buscas, preciso ler a
publicação original, verificar metadados, método, idioma, domínio e relação com
meu protocolo.
