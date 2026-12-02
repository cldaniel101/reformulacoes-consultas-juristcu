# Execução preliminar nas 200 formulações de `juristcu-reformulacoes-v2` (Caminho B — TCC I)

**Data:** 02/12/2026 (horário local).

**Status:** **execução experimental preliminar concluída (Braço B — qrels G3 fixos)**
para os três métodos (**BM25**, **Dense** e **Hybrid**) sobre o snapshot
congelado e liberado `juristcu-reformulacoes-v2` (`50` necessidades × `4`
variantes = `200` formulações: `ORIGINAL_G3`, `CURTA`, `COLOQUIAL` e
`RUIDO_ORTOGRAFICO`).

> **Escopo deliberado para o relatório parcial de TCC I:** esta entrega reúne as
> médias por método e categoria, as diferenças absolutas pareadas contra
> `ORIGINAL_G3` (`delta_M`), a variação relativa secundária, `Judged@10` e
> `Overlap@10`, acompanhadas de uma interpretação inicial cautelosa. A análise
> estatística com bootstrap pareado (10.000 reamostragens, IC 95% percentil,
> semente `42`), a avaliação cruzada G2/G3 (Braço C — 46 pares oficiais e
> subconjunto concordante de 37), a análise condensada restrita aos documentos
> julgados, os gráficos definitivos e a discussão científica aprofundada
> permanecem planejados para o **TCC II**.

## Execuções registradas e verificações de integridade

Executado via `.venv\Scripts\python scripts\run_v2_variants_preliminary.py --local-files-only`
sobre árvore Git limpa (`dirty: False`, dados conferidos contra o manifesto do
JurisTCU e snapshot `juristcu-reformulacoes-v2` verificado com `0` validações
humanas pendentes):

| Método | `run_id` (em `results/runs/`, fora do Git) | `clean_corpus_sha256` | Âncora `ORIGINAL_G3` vs. run oficial anterior |
| --- | --- | --- | --- |
| **BM25** | `20261202T132445Z_bm25_variantes_v2_preliminar_e2c6a3` | `e8a3b917…e977f9` | 50/50 exatas |
| **Dense** | `20261202T132459Z_dense_variantes_v2_preliminar_85b575` | `e8a3b917…e977f9` | 50/50 exatas |
| **Hybrid (RRF)** | `20261202T132507Z_hybrid_variantes_v2_preliminar_25f836` | `e8a3b917…e977f9` | 50/50 exatas |

Artefatos-resumo verificáveis versionados em [`../../results/`](../../results/README.md):
- [`variantes_v2_preliminar_agregado.csv`](../../results/variantes_v2_preliminar_agregado.csv)
- [`variantes_v2_preliminar_deltas_por_necessidade.csv`](../../results/variantes_v2_preliminar_deltas_por_necessidade.csv)
- [`variantes_v2_preliminar_resumo.json`](../../results/variantes_v2_preliminar_resumo.json)

## Tabela comparativa preliminar (Braço B — qrels G3 fixos, `N = 50`, `0` exclusões)

Avaliação no corte `@10` com ganho `2^SCORE - 1` no `nDCG@10`, limiar binário
`SCORE >= 1` em `Recall@10` e `MRR@10`, não julgados com ganho operacional zero
(mantidos distintos de irrelevantes). `Δ` denota a média da diferença absoluta
pareada `M_variante − M_ORIGINAL_G3` (indicador principal do protocolo); o valor
entre parênteses após `Δ` indica a variação relativa sobre as médias agregadas
(`Δ_médio / média_G3`, complementar).

| Método | Variante | nDCG@10 | Δ nDCG@10 (rel.) | Recall@10 | Δ Recall@10 | MRR@10 | Δ MRR@10 | Judged@10 | Overlap@10 vs. G3 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **BM25** | `ORIGINAL_G3` | 0,6428 | — | 0,3855 | — | 0,9900 | — | 0,4360 | 1,0000 |
| **BM25** | `CURTA` | 0,6185 | −0,0243 (−3,8%) | 0,3835 | −0,0021 | 0,9467 | −0,0433 | 0,4320 | 0,5500 |
| **BM25** | `COLOQUIAL` | 0,4791 | **−0,1637 (−25,5%)** | 0,2846 | −0,1010 | 0,8332 | −0,1568 | 0,3200 | 0,4360 |
| **BM25** | `RUIDO_ORTOGRAFICO` | 0,5798 | −0,0629 (−9,8%) | 0,3521 | −0,0334 | 0,9350 | −0,0550 | 0,4020 | 0,8340 |
| **Dense** | `ORIGINAL_G3` | 0,5579 | — | 0,3359 | — | 0,9122 | — | 0,3780 | 1,0000 |
| **Dense** | `CURTA` | 0,5014 | −0,0565 (−10,1%) | 0,2982 | −0,0376 | 0,8762 | −0,0360 | 0,3300 | 0,4940 |
| **Dense** | `COLOQUIAL` | 0,5106 | **−0,0473 (−8,5%)** | 0,3032 | −0,0326 | 0,8742 | −0,0381 | 0,3440 | 0,6920 |
| **Dense** | `RUIDO_ORTOGRAFICO` | 0,5353 | **−0,0226 (−4,1%)** | 0,3229 | −0,0130 | 0,8867 | −0,0256 | 0,3660 | 0,8540 |
| **Hybrid (RRF)** | `ORIGINAL_G3` | **0,6664** | — | **0,4278** | — | **0,9900** | — | 0,4840 | 1,0000 |
| **Hybrid (RRF)** | `CURTA` | 0,5981 | −0,0683 (−10,3%) | 0,3780 | −0,0498 | 0,9133 | −0,0767 | 0,4280 | 0,5740 |
| **Hybrid (RRF)** | `COLOQUIAL` | **0,6010** | −0,0654 (−9,8%) | **0,3780** | −0,0498 | **0,9333** | −0,0567 | 0,4300 | 0,5820 |
| **Hybrid (RRF)** | `RUIDO_ORTOGRAFICO` | **0,6420** | −0,0244 (−3,7%) | **0,4063** | −0,0214 | **0,9700** | −0,0200 | 0,4640 | 0,8240 |

Contagem de necessidades (`N = 50`) em que a variante melhorou / piorou /
empatou em `nDCG@10` frente a `ORIGINAL_G3`:
- **BM25:** `CURTA` 17 / 29 / 4; `COLOQUIAL` 8 / 38 / 4; `RUIDO_ORTOGRAFICO` 7 / 26 / 17.
- **Dense:** `CURTA` 14 / 31 / 5; `COLOQUIAL` 12 / 24 / 14; `RUIDO_ORTOGRAFICO` 10 / 23 / 17.
- **Hybrid:** `CURTA` 11 / 35 / 4; `COLOQUIAL` 11 / 35 / 4; `RUIDO_ORTOGRAFICO` 15 / 25 / 10.

*(Nota sobre variação relativa por necessidade: em `BM25` e `Hybrid`, todas as 50
necessidades tiveram `nDCG@10 > 0` em `ORIGINAL_G3`; em `Dense`, `49` de `50`
tiveram referência positiva, sendo a consulta com referência zero excluída apenas
da média relativa por necessidade, conforme o protocolo.)*

## Parágrafo preliminar de interpretação (para o relatório parcial de TCC I)

> Na avaliação preliminar sobre as 200 formulações do snapshot
> `juristcu-reformulacoes-v2` (50 necessidades avaliadas sob qrels fixos de G3),
> todos os tipos de reformulação reduziram as médias de `nDCG@10`, `Recall@10` e
> `MRR@10` nos três métodos, mas a magnitude das alterações variou de forma
> acentuada conforme o tipo de reformulação e a estratégia de recuperação. Sob
> paráfrase coloquial, o BM25 apresentou a queda média mais severa em `nDCG@10`
> (`−0,1637`, passando de `0,6428` para `0,4791`, com `Overlap@10 = 0,4360`),
> enquanto o Dense sofreu redução substancialmente menor (`−0,0473`, de `0,5579`
> para `0,5106`, superando o BM25 em valor absoluto nessa condição) e o Hybrid
> (RRF) manteve o maior desempenho absoluto (`0,6010`, queda de `−0,0654`). Sob
> ruído ortográfico em um único token, o padrão se repetiu em menor escala: a
> queda do BM25 (`−0,0629`) foi mais que o dobro das variações observadas em
> Dense (`−0,0226`) e Hybrid (`−0,0244`). Em contrapartida, nas consultas curtas
> em palavras-chave (`CURTA`), o BM25 exibiu a menor queda aparente sob qrels de
> G3 (`−0,0243`, contra `−0,0565` no Dense e `−0,0683` no Hybrid), possivelmente
> favorecido pela preservação de termos jurídicos literais nas 46 formulações
> curtas oficiais oriundas de G2. Esses achados permanecem preliminares: a
> redução concomitante de `Judged@10` nas variantes (especialmente em
> `COLOQUIAL` no BM25, de `0,4360` para `0,3200`, e em `CURTA` no Dense, de
> `0,3780` para `0,3300`) indica que parte das quedas pode refletir perda de
> cobertura dos julgamentos fixos de G3, tornando indispensáveis, no TCC II, os
> intervalos de confiança via bootstrap pareado, a avaliação cruzada G2/G3 e a
> análise condensada restrita aos documentos julgados antes de conclusões
> definitivas sobre a hipótese de pesquisa.

## O que permanece reservado ao TCC II

1. Bootstrap pareado de 95% (10.000 reamostragens por necessidade, semente `42`,
   intervalo percentil 2,5%–97,5%) sobre os deltas de `nDCG@10`, `Recall@10`,
   `MRR@10` e contrastes entre métodos.
2. Avaliação cruzada G2/G3 (Braço C — matriz 2 × 2 com qrels G3 e G2 fixos) nos
   46 pares oficiais validados e no subconjunto concordante de 37 pares.
3. Análise condensada restrita aos documentos julgados (Sakai, 2007) para
   separar perda efetiva de desempenho de perda de cobertura (`Judged@10`).
4. Gráficos comparativos definitivos, diagnósticos lexicais/tokenização e
   discussão científica aprofundada.
