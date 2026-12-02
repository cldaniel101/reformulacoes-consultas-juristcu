# Geração e revisão das variantes coloquiais e com ruído

**Data:** 01/12/2026  
**Procedimento:** `CODEX_PROTOCOLO_VARIANTES_V1`  
**Status:** 100 variantes geradas, submetidas a revisão semântica assistida e
preservadas no snapshot imutável `juristcu-reformulacoes-v1`; confirmação
humana e liberação para comparação experimental ainda pendentes.

Este registro documenta uma etapa de preparação das consultas. Não relata
recuperadores executados, métricas calculadas, resultados científicos nem
aprovação individual de decisões técnicas por Loula.

## Artefato e contagens

O arquivo
[`variantes-coloquiais-ruido-validacao-assistida.csv`](../../data/validation/variantes-coloquiais-ruido-validacao-assistida.csv)
contém duas variantes derivadas de cada uma das 50 consultas G3:

| Tipo | Quantidade | ID |
| --- | ---: | --- |
| Coloquial | 50 | `G3_<ID>_COLOQUIAL_DERIVADA` |
| Ruído ortográfico | 50 | `G3_<ID>_RUIDO_DERIVADA` |

Cada registro associa a variante ao `ID_G3` e aos qrels G3 correspondentes,
sem criar ou copiar novos julgamentos. O CSV inclui o texto de origem, o texto
derivado, o checklist semântico, a justificativa, o tipo de revisão e, para o
ruído, o token antes e depois da perturbação.

## Protocolo de geração

Usei o Codex baseado em GPT-5 na sessão interativa de 01/12/2026. A interface
não expôs o identificador exato da revisão do modelo, temperatura, `top_p` ou
demais parâmetros de amostragem. Nenhuma semente foi configurada. Por isso,
esses campos são registrados como indisponíveis, em vez de receberem valores
inventados. Os textos finais versionados, e não uma alegação de regeneração
bit a bit, são a referência reprodutível desta etapa.

### Instrução para a variante coloquial

> Para cada consulta G3, produzir uma única pergunta em português brasileiro
> de registro coloquial. Preservar intenção, entidades, condições, exceções,
> escopo, polaridade, números, siglas e referências jurídicas. Não responder à
> pergunta, explicar, ampliar ou restringir a necessidade informacional. Não
> consultar qrels, rankings ou métricas.

A variante coloquial pode substituir construções formais por expressões
cotidianas, mas não pode omitir qualificadores materiais. Não defini um tamanho
fixo: a preservação semântica prevalece sobre a redução de palavras.

### Instrução para o ruído ortográfico

> Copiar a consulta G3 e introduzir exatamente uma perturbação ortográfica
> localizada em um único token. Manter o token reconhecível e não alterar
> números, siglas, negações, referências legais ou outro conteúdo. Não fazer
> nenhuma segunda mudança.

As operações usadas foram:

| Operação | Quantidade |
| --- | ---: |
| Deleção de caractere | 27 |
| Transposição de caracteres adjacentes | 15 |
| Remoção de diacrítico | 7 |
| Duplicação de caractere | 1 |

Escolhi uma única perturbação por consulta para isolar o fator ortográfico e
reduzir o risco de mudança de intenção. A distribuição entre operações não é
uma amostra estimada de erros reais de usuários e não será interpretada como
tal. Não corrigi as variantes no pré-processamento, pois isso eliminaria a
intervenção experimental.

## Revisão semântica assistida

Comparei cada variante com sua G3 e conferi separadamente:

1. intenção informacional;
2. entidades e institutos;
3. condições;
4. exceções;
5. escopo;
6. polaridade, inclusive negações.

As 100 variantes foram classificadas como `EQUIVALENTE` nessa revisão
assistida. Um validador também confirmou que existem exatamente duas variantes
por `ID_G3`, que os IDs são únicos, que a referência de qrels continua sendo
G3, que todos os checklists estão preenchidos e que cada ruído modifica
exatamente um token. O comando é:

```text
python scripts/validate_query_variants.py
```

Essa classificação não é apresentada como revisão humana nem independente: o
mesmo sistema auxiliou a geração e a revisão. O CSV usa
`TIPO_REVISAO=ASSISTIDA_NAO_HUMANA`, `REVISOR=Codex` e
`VALIDACAO_HUMANA=PENDENTE`. Assim, as 100 variantes estão aptas após a triagem
assistida e seus textos estão congelados por hash, mas as 50 necessidades
continuam fora do conjunto principal **liberado para comparação** até minha
confirmação humana, conforme a decisão metodológica já vigente. Não observarei
rankings ou métricas para aceitar, editar ou excluir variantes nessa
confirmação.

## Regras para a confirmação humana e a liberação

Na confirmação humana, revisarei somente os textos e os seis critérios acima.
Se uma variante for rejeitada, registrarei o motivo, criarei uma nova versão
com ID distinto e repetirei a revisão antes de qualquer comparação de
desempenho. Não sobrescreverei silenciosamente o texto rejeitado. Depois da
confirmação, o manifesto completo deverá reunir G3, variante curta, coloquial e
ruído e informar a amostra efetiva. O snapshot `v1` já preserva os textos
submetidos à confirmação. Depois da confirmação, liberarei um manifesto
integralmente validado antes da execução dos retrievers. Uma rejeição exigirá
ID novo e novo snapshot, sem sobrescrever o `v1`.

## Limitações

- A revisão assistida não equivale a validação humana ou jurídica.
- O gerador e o revisor assistido não são independentes.
- As variantes coloquiais representam uma operacionalização controlada de
  coloquialidade, não uma amostra observacional de consultas reais.
- A escolha de um erro por consulta favorece controle experimental, mas não
  cobre combinações ou frequências naturais de erros.
- Nenhum qrel novo foi produzido e a incompletude dos julgamentos permanece.
