"""Avaliação de rankings com `ir-measures` e diagnósticos de cobertura.

Métricas centrais (protocolo v0.5):

* `nDCG@10`: ganho `2^SCORE - 1` (mapa explícito `0:0, 1:1, 2:3, 3:7`),
  desconto `log2`; o mapa é aplicado explicitamente, sem depender do padrão da
  biblioteca (linear).
* `Recall@10`: relevante quando `SCORE >= 1`; fração dos relevantes
  **julgados** presentes no top-10.
* `MRR@10`: média de `RR@10` (recíproco da posição do primeiro relevante no
  top-10, 0 se ausente) com `SCORE >= 1`.
* `Judged@10`: documentos julgados (inclusive `SCORE = 0`) no top-10 dividido
  por 10. Calculado aqui, e não por `ir-measures`, porque a biblioteca divide
  pelo número de documentos retornados quando o ranking tem menos de 10
  itens, contrariando o denominador 10 fixado no protocolo.
* Secundárias (rotuladas `_rel2`): `Recall@10` e `RR@10` com `SCORE >= 2`.

Documentos não julgados têm ganho zero; não são tratados como irrelevantes.

Consultas sem documento com `SCORE >= 1` são excluídas dos agregados
(métricas indefinidas); as secundárias `_rel2` excluem, além disso, as
consultas sem `SCORE >= 2`, com N próprio.

Empates: `ir-measures`/`pytrec_eval` reordena documentos por *score* e desempata
por identificador em ordem decrescente. Para que a avaliação respeite
exatamente a ordem do ranking (que já resolve empates por `KEY` crescente), o
avaliador substitui os *scores* do método por escores estritamente
decrescentes derivados da posição.
"""

from __future__ import annotations

import statistics
from collections import defaultdict
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass

import ir_measures
from ir_measures import RR, ScoredDoc, R, nDCG

from robustez_recuperacao.bm25_retriever import RankedDocument
from robustez_recuperacao.qrels import Qrels, QuerySpec

CUTOFF = 10
GAINS = {0: 0, 1: 1, 2: 3, 3: 7}  # 2^SCORE - 1

_IR_MEASURES = {
    "nDCG@10": nDCG(dcg="log2", gains=GAINS) @ CUTOFF,
    "Recall@10": R(rel=1) @ CUTOFF,
    "RR@10": RR(rel=1) @ CUTOFF,
    "Recall@10_rel2": R(rel=2) @ CUTOFF,
    "RR@10_rel2": RR(rel=2) @ CUTOFF,
}

# Métricas por consulta (colunas dos CSVs) e agregados reportados.
PER_QUERY_METRICS = (
    "nDCG@10",
    "Recall@10",
    "RR@10",
    "Judged@10",
    "Recall@10_rel2",
    "RR@10_rel2",
)
# Limiar mínimo de relevância exigido para a métrica estar definida.
METRIC_MIN_RELEVANCE = {
    "nDCG@10": 1,
    "Recall@10": 1,
    "RR@10": 1,
    "Judged@10": 1,  # amostra principal, para manter o mesmo N
    "Recall@10_rel2": 2,
    "RR@10_rel2": 2,
}
AGGREGATE_NAMES = {"RR@10": "MRR@10", "RR@10_rel2": "MRR@10_rel2"}

Ranking = Sequence[RankedDocument]


@dataclass(frozen=True)
class QueryEvaluation:
    query_id: str
    qrels_id: str
    group: str
    variant: str
    ranking_length: int
    num_judged: int
    num_relevant_rel1: int
    num_relevant_rel2: int
    metrics: Mapping[str, float]
    included: bool
    exclusion_reason: str


def extract_top_k(
    rankings: Mapping[str, Ranking], k: int = CUTOFF
) -> dict[str, list[RankedDocument]]:
    """Extrai o prefixo top-`k` de cada ranking, preservando posições e ordem."""
    if k < 1:
        raise ValueError("k deve ser positivo.")
    return {query_id: list(ranking[:k]) for query_id, ranking in rankings.items()}


def judgment_status(score: int | None, threshold: int = 1) -> str:
    """Rótulo explícito que distingue não julgados de julgados irrelevantes."""
    if score is None:
        return "NAO_JULGADO"
    if score >= threshold:
        return "JULGADO_RELEVANTE"
    return "JULGADO_IRRELEVANTE"


def judged_at_k(ranking: Ranking, judgments: Mapping[str, int], k: int = CUTOFF) -> float:
    """Judged@k com denominador fixo `k`, inclusive para rankings curtos."""
    return sum(1 for item in ranking[:k] if item.key in judgments) / k


def overlap_at_k(ranking_a: Ranking, ranking_b: Ranking, k: int = CUTOFF) -> float:
    """Overlap@k: |top-k(A) ∩ top-k(B)| / k, independente dos qrels.

    Mantém denominador `k` em rankings curtos (sem completar com documentos
    artificiais).
    """
    top_a = {item.key for item in ranking_a[:k]}
    top_b = {item.key for item in ranking_b[:k]}
    return len(top_a & top_b) / k


def validate_rankings(
    rankings: Mapping[str, Ranking],
    specs: Sequence[QuerySpec],
    corpus_keys: Collection[str],
    depth: int,
) -> list[str]:
    """Confere a coerência dos rankings gerados; retorna a lista de erros.

    Verifica: consultas conhecidas, `KEY`s presentes no corpus, posições
    contíguas iniciadas em 1, profundidade máxima, *scores* não crescentes e
    desempate por `KEY` crescente entre *scores* iguais.
    """
    errors: list[str] = []
    corpus_set = set(corpus_keys)
    spec_ids = {spec.query_id for spec in specs}
    unknown = sorted(set(rankings) - spec_ids)
    if unknown:
        errors.append(f"Rankings de consultas desconhecidas: {unknown}")
    for query_id, ranking in rankings.items():
        if len(ranking) > depth:
            errors.append(f"{query_id}: ranking com {len(ranking)} > {depth} itens")
        if [item.rank for item in ranking] != list(range(1, len(ranking) + 1)):
            errors.append(f"{query_id}: posições não contíguas a partir de 1")
        absent = [item.key for item in ranking if item.key not in corpus_set]
        if absent:
            errors.append(f"{query_id}: KEYs fora do corpus: {absent[:5]}")
        for previous, current in zip(ranking, ranking[1:]):
            if current.score > previous.score:
                errors.append(f"{query_id}: scores crescentes na posição {current.rank}")
                break
            if current.score == previous.score and current.key < previous.key:
                errors.append(
                    f"{query_id}: empate não resolvido por KEY na posição {current.rank}"
                )
                break
    return errors


def _position_scores(ranking: Ranking) -> dict[str, float]:
    total = len(ranking)
    return {item.key: float(total - position) for position, item in enumerate(ranking)}


def evaluate_run(
    rankings: Mapping[str, Ranking],
    specs: Sequence[QuerySpec],
    qrels: Qrels,
) -> list[QueryEvaluation]:
    """Calcula as métricas por consulta para todas as `specs`.

    `rankings` mapeia `query_id` → ranking (pode estar ausente/vazio; as
    métricas valem então 0, e o comprimento 0 fica registrado). Os qrels de cada
    consulta vêm de `spec.qrels_id`; nenhum julgamento é criado ou fundido.
    """
    qrels_for_run: dict[str, dict[str, int]] = {}
    run: list[ScoredDoc] = []
    for spec in specs:
        if spec.qrels_id not in qrels:
            raise KeyError(f"Sem qrels para qrels_id={spec.qrels_id!r}")
        qrels_for_run[spec.query_id] = dict(qrels[spec.qrels_id])
        ranking = rankings.get(spec.query_id, ())
        keys = [item.key for item in ranking]
        if len(set(keys)) != len(keys):
            raise ValueError(f"Documento repetido no ranking de {spec.query_id}")
        for key, score in _position_scores(ranking).items():
            run.append(ScoredDoc(spec.query_id, key, score))

    values: dict[tuple[str, str], float] = {}
    for metric in ir_measures.iter_calc(
        list(_IR_MEASURES.values()), qrels_for_run, run
    ):
        name = next(n for n, m in _IR_MEASURES.items() if m == metric.measure)
        values[(metric.query_id, name)] = float(metric.value)

    evaluations: list[QueryEvaluation] = []
    for spec in specs:
        judgments = qrels_for_run[spec.query_id]
        ranking = rankings.get(spec.query_id, ())
        rel1 = sum(1 for score in judgments.values() if score >= 1)
        rel2 = sum(1 for score in judgments.values() if score >= 2)
        metrics = {
            name: values.get((spec.query_id, name), 0.0) for name in _IR_MEASURES
        }
        metrics["Judged@10"] = judged_at_k(ranking, judgments)
        included = rel1 > 0
        reason = "" if included else "sem documento com SCORE >= 1"
        evaluations.append(
            QueryEvaluation(
                query_id=spec.query_id,
                qrels_id=spec.qrels_id,
                group=spec.group,
                variant=spec.variant,
                ranking_length=len(ranking),
                num_judged=len(judgments),
                num_relevant_rel1=rel1,
                num_relevant_rel2=rel2,
                metrics=metrics,
                included=included,
                exclusion_reason=reason,
            )
        )
    return evaluations


def aggregate(evaluations: Sequence[QueryEvaluation]) -> list[dict[str, object]]:
    """Médias por grupo e métrica, sobre a amostra válida de cada métrica.

    Os grupos (G1, G2, G3, ...) nunca são misturados. Cada linha informa N,
    média e desvio-padrão amostral (`None` com N < 2).
    """
    by_group: dict[tuple[str, str], list[QueryEvaluation]] = defaultdict(list)
    for evaluation in evaluations:
        by_group[(evaluation.group, evaluation.variant)].append(evaluation)

    rows: list[dict[str, object]] = []
    for (group, variant), items in sorted(by_group.items()):
        for metric in PER_QUERY_METRICS:
            minimum = METRIC_MIN_RELEVANCE[metric]
            sample = [
                item
                for item in items
                if item.included
                and (
                    item.num_relevant_rel1 if minimum == 1 else item.num_relevant_rel2
                )
                > 0
            ]
            data = [item.metrics[metric] for item in sample]
            rows.append(
                {
                    "group": group,
                    "variant": variant,
                    "metric": AGGREGATE_NAMES.get(metric, metric),
                    "n_queries": len(data),
                    "n_excluded": len(items) - len(data),
                    "mean": statistics.fmean(data) if data else None,
                    "stdev": statistics.stdev(data) if len(data) > 1 else None,
                    "median": statistics.median(data) if data else None,
                    "min": min(data) if data else None,
                    "max": max(data) if data else None,
                }
            )
    return rows
