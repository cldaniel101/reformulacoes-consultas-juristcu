"""Retriever Hybrid por Reciprocal Rank Fusion (RRF) entre BM25 e Dense.

Estratégia fixada no protocolo experimental:

* **Método:** Reciprocal Rank Fusion (RRF), combinando posições (iniciadas em 1)
  sem comparar *scores* lexicais e vetoriais em escalas distintas.
* **Fórmula:** ``RRF(d) = w_BM25 / (k + rank_BM25(d)) + w_Dense / (k + rank_Dense(d))``
  com ``k = 60`` e pesos iguais (``1``, ``1``).
* **Entradas:** top-100 do BM25 e top-100 do Dense (``input_depth = 100``).
* **Ausência:** documento ausente de uma lista contribui ``0`` nessa lista.
* **Retorno:** até ``depth`` (padrão ``100``) documentos fundidos.
* **Empates:** resolvidos por ``KEY`` em ordem lexicográfica crescente.
* **Sem reranker, filtros adicionais ou ajuste de pesos** sobre o conjunto de
  avaliação.

As decisões de engenharia (**H1–H8**) estão registradas em
`docs/experimentos/hybrid-rrf-e-avaliacao.md`. Em especial:

* a soma RRF é calculada com aritmética racional exata (:class:`fractions.Fraction`)
  antes da conversão para ``float``, evitando que 11 somas matematicamente iguais
  no intervalo de posições 1–100 (com ``k = 60``) sejam desempatadas por ruído de
  arredondamento IEEE-754;
* ``input_depth = 100`` é desacoplado de ``depth``: mesmo que o chamador peça
  top-10, a fusão lê os top-100 de cada lista, porque um documento fora do top-10
  em ambas as listas pode alcançar o top-10 fundido;
* os diagnósticos de composição da fusão (origem dos itens no top-100 e no top-10:
  ambas as listas, só BM25 ou só Dense; interseção e união das entradas) são
  gravados automaticamente pelo orquestrador de execuções.
"""

from __future__ import annotations

import statistics
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from fractions import Fraction

from robustez_recuperacao.bm25_retriever import DEFAULT_DEPTH, RankedDocument
from robustez_recuperacao.retrieval_run import RetrieverProtocol
from robustez_recuperacao.text_processing import clean_text

DEFAULT_RRF_K = 60
DEFAULT_INPUT_DEPTH = 100
DEFAULT_BM25_WEIGHT = 1.0
DEFAULT_DENSE_WEIGHT = 1.0

FUSION_DETAILS_FIELDS = (
    "query_clean",
    "bm25_input_length",
    "dense_input_length",
    "union_candidates",
    "intersection_candidates",
    "fused_length",
    "top10_from_both",
    "top10_bm25_only",
    "top10_dense_only",
    "top100_from_both",
    "top100_bm25_only",
    "top100_dense_only",
)

Artifact = tuple[Sequence[str], list[dict[str, object]]]


@dataclass(frozen=True)
class FusionQueryStats:
    """Estatísticas de composição da fusão RRF para uma consulta."""

    query_clean: str
    bm25_input_length: int
    dense_input_length: int
    union_candidates: int
    intersection_candidates: int
    fused_length: int
    top10_from_both: int
    top10_bm25_only: int
    top10_dense_only: int
    top100_from_both: int
    top100_bm25_only: int
    top100_dense_only: int


def _to_exact_positive(value: int | float, name: str) -> Fraction:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{name} deve ser numérico.")
    if value <= 0:
        raise ValueError(f"{name} deve ser positivo.")
    return Fraction(value) if isinstance(value, int) else Fraction(str(value))


def _validate_input_ranking(
    ranking: Sequence[RankedDocument],
    *,
    source_name: str,
    input_depth: int,
) -> dict[str, int]:
    """Extrai ``{key: rank}`` até ``input_depth``, validando posições e unicidade."""
    sliced = ranking[:input_depth]
    ranks: dict[str, int] = {}
    for expected_rank, item in enumerate(sliced, start=1):
        if item.rank != expected_rank:
            raise ValueError(
                f"Ranking de {source_name} com posição {item.rank} onde se esperava "
                f"{expected_rank}."
            )
        if item.key in ranks:
            raise ValueError(
                f"KEY duplicada no ranking de entrada de {source_name}: {item.key!r}"
            )
        ranks[item.key] = item.rank
    return ranks


def fuse_rrf(
    bm25_ranking: Sequence[RankedDocument],
    dense_ranking: Sequence[RankedDocument],
    *,
    k: int | float = DEFAULT_RRF_K,
    weight_bm25: int | float = DEFAULT_BM25_WEIGHT,
    weight_dense: int | float = DEFAULT_DENSE_WEIGHT,
    input_depth: int = DEFAULT_INPUT_DEPTH,
    depth: int = DEFAULT_DEPTH,
) -> list[RankedDocument]:
    """Combina dois rankings por Reciprocal Rank Fusion (RRF).

    Usa aritmética racional exata (:class:`fractions.Fraction`) para detectar
    empates matemáticos exatos antes de desempatar por ``KEY`` em ordem
    lexicográfica crescente e converter o *score* final para ``float``.
    """
    fused, _ = fuse_rrf_with_stats(
        bm25_ranking,
        dense_ranking,
        query_clean="",
        k=k,
        weight_bm25=weight_bm25,
        weight_dense=weight_dense,
        input_depth=input_depth,
        depth=depth,
    )
    return fused


def fuse_rrf_with_stats(
    bm25_ranking: Sequence[RankedDocument],
    dense_ranking: Sequence[RankedDocument],
    *,
    query_clean: str = "",
    k: int | float = DEFAULT_RRF_K,
    weight_bm25: int | float = DEFAULT_BM25_WEIGHT,
    weight_dense: int | float = DEFAULT_DENSE_WEIGHT,
    input_depth: int = DEFAULT_INPUT_DEPTH,
    depth: int = DEFAULT_DEPTH,
) -> tuple[list[RankedDocument], FusionQueryStats]:
    """Combina rankings BM25 e Dense por RRF e devolve estatísticas de origem."""
    if input_depth < 1:
        raise ValueError("input_depth deve ser positivo.")
    if depth < 1:
        raise ValueError("depth deve ser positivo.")
    exact_k = _to_exact_positive(k, "k")
    exact_w_bm25 = _to_exact_positive(weight_bm25, "weight_bm25")
    exact_w_dense = _to_exact_positive(weight_dense, "weight_dense")

    bm25_ranks = _validate_input_ranking(
        bm25_ranking, source_name="BM25", input_depth=input_depth
    )
    dense_ranks = _validate_input_ranking(
        dense_ranking, source_name="Dense", input_depth=input_depth
    )

    all_keys = set(bm25_ranks) | set(dense_ranks)
    if not all_keys:
        empty_stats = FusionQueryStats(
            query_clean=query_clean,
            bm25_input_length=0,
            dense_input_length=0,
            union_candidates=0,
            intersection_candidates=0,
            fused_length=0,
            top10_from_both=0,
            top10_bm25_only=0,
            top10_dense_only=0,
            top100_from_both=0,
            top100_bm25_only=0,
            top100_dense_only=0,
        )
        return [], empty_stats

    scored: list[tuple[Fraction, str]] = []
    for key in all_keys:
        total = Fraction(0)
        rank_bm25 = bm25_ranks.get(key)
        if rank_bm25 is not None:
            total += exact_w_bm25 / (exact_k + rank_bm25)
        rank_dense = dense_ranks.get(key)
        if rank_dense is not None:
            total += exact_w_dense / (exact_k + rank_dense)
        scored.append((total, key))

    # Score decrescente; empate exato resolvido por KEY lexicográfica crescente.
    scored.sort(key=lambda pair: (-pair[0], pair[1]))
    selected = scored[:depth]

    fused = [
        RankedDocument(rank=position, key=key, score=float(exact_score))
        for position, (exact_score, key) in enumerate(selected, start=1)
    ]

    def _source_counts(items: Sequence[RankedDocument]) -> tuple[int, int, int]:
        both = bm25_only = dense_only = 0
        for item in items:
            in_b = item.key in bm25_ranks
            in_d = item.key in dense_ranks
            if in_b and in_d:
                both += 1
            elif in_b:
                bm25_only += 1
            else:
                dense_only += 1
        return both, bm25_only, dense_only

    top10_both, top10_bm25, top10_dense = _source_counts(fused[:10])
    top100_both, top100_bm25, top100_dense = _source_counts(fused[:100])
    stats = FusionQueryStats(
        query_clean=query_clean,
        bm25_input_length=len(bm25_ranks),
        dense_input_length=len(dense_ranks),
        union_candidates=len(all_keys),
        intersection_candidates=len(set(bm25_ranks) & set(dense_ranks)),
        fused_length=len(fused),
        top10_from_both=top10_both,
        top10_bm25_only=top10_bm25,
        top10_dense_only=top10_dense,
        top100_from_both=top100_both,
        top100_bm25_only=top100_bm25,
        top100_dense_only=top100_dense,
    )
    return fused, stats


class HybridRetriever:
    """Retriever Hybrid que combina BM25 e Dense por Reciprocal Rank Fusion."""

    method = "Hybrid"

    def __init__(
        self,
        bm25_retriever: RetrieverProtocol,
        dense_retriever: RetrieverProtocol,
        *,
        k: int | float = DEFAULT_RRF_K,
        input_depth: int = DEFAULT_INPUT_DEPTH,
        weight_bm25: int | float = DEFAULT_BM25_WEIGHT,
        weight_dense: int | float = DEFAULT_DENSE_WEIGHT,
    ) -> None:
        if input_depth < 1:
            raise ValueError("input_depth deve ser positivo.")
        _to_exact_positive(k, "k")
        _to_exact_positive(weight_bm25, "weight_bm25")
        _to_exact_positive(weight_dense, "weight_dense")
        self._bm25 = bm25_retriever
        self._dense = dense_retriever
        self.k = k
        self.input_depth = input_depth
        self.weight_bm25 = weight_bm25
        self.weight_dense = weight_dense
        self._stats_by_clean_query: dict[str, FusionQueryStats] = {}
        self._last_inputs_by_clean_query: dict[
            str, tuple[list[RankedDocument], list[RankedDocument]]
        ] = {}

    @property
    def parameters(self) -> dict[str, object]:
        return {
            "algorithm": "Reciprocal Rank Fusion (RRF)",
            "formula": "RRF(d) = w_BM25 / (k + rank_BM25(d)) + w_Dense / (k + rank_Dense(d))",
            "k": self.k,
            "input_depth": self.input_depth,
            "weights": {"BM25": self.weight_bm25, "Dense": self.weight_dense},
            "missing_document_contribution": 0.0,
            "score_arithmetic": "racional exata (fractions.Fraction) na ordenação e empates, convertida para float64 na saída",
            "reranker": False,
            "additional_filters": False,
            "tie_break": "KEY em ordem lexicográfica crescente",
            "returns": "até `depth` documentos fundidos da união dos top-`input_depth` de BM25 e Dense",
            "components": {
                "BM25": dict(self._bm25.parameters),
                "Dense": dict(self._dense.parameters),
            },
        }

    def search(self, query: str, depth: int = DEFAULT_DEPTH) -> list[RankedDocument]:
        """Executa BM25 e Dense até ``input_depth`` e funde via RRF até ``depth``."""
        if depth < 1:
            raise ValueError("depth deve ser positivo.")
        cleaned = clean_text(query)
        if not cleaned:
            self._stats_by_clean_query[cleaned] = FusionQueryStats(
                query_clean=cleaned,
                bm25_input_length=0,
                dense_input_length=0,
                union_candidates=0,
                intersection_candidates=0,
                fused_length=0,
                top10_from_both=0,
                top10_bm25_only=0,
                top10_dense_only=0,
                top100_from_both=0,
                top100_bm25_only=0,
                top100_dense_only=0,
            )
            self._last_inputs_by_clean_query[cleaned] = ([], [])
            return []
        bm25_ranking = self._bm25.search(query, depth=self.input_depth)
        dense_ranking = self._dense.search(query, depth=self.input_depth)
        fused, stats = fuse_rrf_with_stats(
            bm25_ranking,
            dense_ranking,
            query_clean=cleaned,
            k=self.k,
            weight_bm25=self.weight_bm25,
            weight_dense=self.weight_dense,
            input_depth=self.input_depth,
            depth=depth,
        )
        self._stats_by_clean_query[cleaned] = stats
        self._last_inputs_by_clean_query[cleaned] = (bm25_ranking, dense_ranking)
        return fused

    def component_rankings(
        self, query: str
    ) -> tuple[list[RankedDocument], list[RankedDocument]] | None:
        """Retorna os rankings de entrada ``(bm25, dense)`` da última busca de ``query``."""
        return self._last_inputs_by_clean_query.get(clean_text(query))

    # ----- ganchos opcionais consumidos pelo orquestrador (retrieval_run.py) -----
    def describe_query(self, query: str) -> dict[str, object]:
        """Metadados da fusão RRF para `queries.csv`."""
        cleaned = clean_text(query)
        stats = self._stats_by_clean_query.get(cleaned)
        info: dict[str, object] = {}
        describe_dense = getattr(self._dense, "describe_query", None)
        if callable(describe_dense):
            info.update(describe_dense(query))
        if stats is not None:
            info.update(
                {
                    "bm25_input_length": stats.bm25_input_length,
                    "dense_input_length": stats.dense_input_length,
                    "rrf_union_candidates": stats.union_candidates,
                    "rrf_intersection_candidates": stats.intersection_candidates,
                    "top10_from_both": stats.top10_from_both,
                    "top10_bm25_only": stats.top10_bm25_only,
                    "top10_dense_only": stats.top10_dense_only,
                }
            )
        return info

    def extra_artifacts(self) -> dict[str, Artifact]:
        """Artefatos de diagnóstico da fusão e dos componentes (ex.: truncamentos)."""
        artifacts: dict[str, Artifact] = {}
        dense_artifacts = getattr(self._dense, "extra_artifacts", None)
        if callable(dense_artifacts):
            artifacts.update(dense_artifacts())
        rows: list[dict[str, object]] = [
            {
                "query_clean": stats.query_clean,
                "bm25_input_length": stats.bm25_input_length,
                "dense_input_length": stats.dense_input_length,
                "union_candidates": stats.union_candidates,
                "intersection_candidates": stats.intersection_candidates,
                "fused_length": stats.fused_length,
                "top10_from_both": stats.top10_from_both,
                "top10_bm25_only": stats.top10_bm25_only,
                "top10_dense_only": stats.top10_dense_only,
                "top100_from_both": stats.top100_from_both,
                "top100_bm25_only": stats.top100_bm25_only,
                "top100_dense_only": stats.top100_dense_only,
            }
            for stats in self._stats_by_clean_query.values()
        ]
        artifacts["hybrid_fusion_diagnostics.csv"] = (FUSION_DETAILS_FIELDS, rows)
        return artifacts

    def run_summary(self) -> dict[str, object]:
        """Resumo agregado da fusão (mais resumo do Dense, quando presente)."""
        summary: dict[str, object] = {}
        dense_summary = getattr(self._dense, "run_summary", None)
        if callable(dense_summary):
            summary.update(dense_summary())
        stats_list = list(self._stats_by_clean_query.values())
        if stats_list:
            summary.update(
                {
                    "hybrid_rrf_k": self.k,
                    "hybrid_input_depth": self.input_depth,
                    "hybrid_queries_fused": len(stats_list),
                    "hybrid_mean_union_candidates": round(
                        statistics.fmean(s.union_candidates for s in stats_list), 4
                    ),
                    "hybrid_mean_intersection_candidates": round(
                        statistics.fmean(s.intersection_candidates for s in stats_list), 4
                    ),
                    "hybrid_mean_top10_from_both": round(
                        statistics.fmean(s.top10_from_both for s in stats_list), 4
                    ),
                    "hybrid_mean_top10_bm25_only": round(
                        statistics.fmean(s.top10_bm25_only for s in stats_list), 4
                    ),
                    "hybrid_mean_top10_dense_only": round(
                        statistics.fmean(s.top10_dense_only for s in stats_list), 4
                    ),
                    "hybrid_queries_with_empty_bm25_input": sum(
                        1 for s in stats_list if s.bm25_input_length == 0
                    ),
                    "hybrid_queries_with_empty_dense_input": sum(
                        1 for s in stats_list if s.dense_input_length == 0
                    ),
                }
            )
        return summary
