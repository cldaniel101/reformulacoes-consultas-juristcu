"""Orquestração reprodutível de uma execução de recuperação e avaliação.

Centraliza a sequência exigida pelo protocolo experimental para qualquer método
(BM25, Dense ou Hybrid):

1. gerar rankings até profundidade `depth` (padrão 100) e validá-los;
2. extrair e validar o `ranking_top10.csv` explícito (posições 1..10);
3. avaliar no corte `@10` (`nDCG@10`, `Recall@10`, `MRR@10`, `Judged@10` e
   secundárias `_rel2`) e conferir que a avaliação sobre `ranking_top10` é
   numericamente idêntica à avaliação sobre o ranking completo;
4. gravar rankings, métricas e diagnósticos de empates/duplicatas via
   :class:`RunRecorder`, sem depender de cópia manual.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from robustez_recuperacao import diagnostics
from robustez_recuperacao.bm25_retriever import DEFAULT_DEPTH, RankedDocument
from robustez_recuperacao.corpus import Document
from robustez_recuperacao.evaluation import (
    CUTOFF,
    GAINS,
    PER_QUERY_METRICS,
    QueryEvaluation,
    aggregate,
    evaluate_run,
    extract_top_k,
    judgment_status,
    validate_rankings,
)
from robustez_recuperacao.qrels import Qrels, QuerySpec
from robustez_recuperacao.run_registry import RunRecorder
from robustez_recuperacao.text_processing import clean_text, tokenize

RANKING_FIELDS = (
    "query_id",
    "group",
    "variant",
    "qrels_id",
    "method",
    "rank",
    "key",
    "score",
    "qrels_score",
    "judgment_status",
)

AGGREGATE_FIELDS = (
    "group",
    "variant",
    "metric",
    "n_queries",
    "n_excluded",
    "mean",
    "stdev",
    "median",
    "min",
    "max",
)


class RetrieverProtocol(Protocol):
    method: str

    @property
    def parameters(self) -> Mapping[str, object]: ...

    def search(self, query: str, depth: int = DEFAULT_DEPTH) -> list[RankedDocument]: ...


@dataclass(frozen=True)
class RetrievalRunResult:
    run_id: str
    directory: Path
    rankings: dict[str, list[RankedDocument]]
    top10_rankings: dict[str, list[RankedDocument]]
    evaluations: list[QueryEvaluation]
    aggregates: list[dict[str, object]]
    diagnostics_summary: dict[str, object]


def metric_definitions() -> dict[str, str]:
    return {
        "nDCG@10": f"ganho 2^SCORE-1 via mapa {GAINS}, desconto log2",
        "Recall@10": "fração dos relevantes julgados (SCORE >= 1) recuperada no top-10",
        "MRR@10": "média de RR@10 (recíproco da posição do 1º relevante no top-10, SCORE >= 1)",
        "Judged@10": "documentos julgados no top-10 / 10 (denominador fixo 10, inclui SCORE = 0)",
        "secundarias": "Recall@10_rel2 e MRR@10_rel2 com SCORE >= 2 (rotuladas separadamente)",
        "nao_julgados": "ganho operacional zero; mantidos distintos de irrelevantes (NAO_JULGADO)",
    }


def _ranking_rows(
    specs: Sequence[QuerySpec],
    rankings: Mapping[str, Sequence[RankedDocument]],
    qrels: Qrels,
    method: str,
) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    for spec in specs:
        judgments = qrels[spec.qrels_id]
        for item in rankings[spec.query_id]:
            qrel_score = judgments.get(item.key)
            rows.append(
                {
                    "query_id": spec.query_id,
                    "group": spec.group,
                    "variant": spec.variant,
                    "qrels_id": spec.qrels_id,
                    "method": method,
                    "rank": item.rank,
                    "key": item.key,
                    "score": repr(item.score),
                    "qrels_score": qrel_score,
                    "judgment_status": judgment_status(qrel_score),
                }
            )
    return rows


def execute_retrieval_run(
    *,
    retriever: RetrieverProtocol,
    documents: Sequence[Document],
    specs: Sequence[QuerySpec],
    qrels: Qrels,
    alignment: Mapping[str, object],
    runs_dir: Path,
    label: str,
    kind: str,
    evaluation_arm: str,
    query_selection: Mapping[str, object],
    clean_corpus_sha256: str,
    provenance: Mapping[str, object],
    depth: int = DEFAULT_DEPTH,
    cutoff: int = CUTOFF,
    extra_config: Mapping[str, object] | None = None,
) -> RetrievalRunResult:
    """Executa busca, validação, extração top-10, avaliação @10 e gravação."""
    if cutoff != CUTOFF:
        raise ValueError(f"O protocolo fixa corte de avaliação em {CUTOFF}.")
    if depth < cutoff:
        raise ValueError(f"depth ({depth}) não pode ser menor que o corte ({cutoff}).")

    corpus_keys = [document.key for document in documents]
    config: dict[str, object] = {
        "kind": kind,
        "method": retriever.method,
        "retriever_parameters": dict(retriever.parameters),
        "text_field": "ENUNCIADO",
        "excluded_fields": ["EXCERTO"],
        "chunking": False,
        "preprocessing": (
            "HTML removido (bloco->espaço, inline->vazio), entidades interpretadas, "
            "Unicode NFC, espaços normalizados; sem correção ortográfica, stopwords "
            "ou stemming"
        ),
        "clean_corpus_sha256": clean_corpus_sha256,
        "documents_indexed": len(documents),
        "ranking_depth": depth,
        "top_k_materialized": cutoff,
        "evaluation_cutoff": cutoff,
        "evaluation_arm": evaluation_arm,
        "query_selection": dict(query_selection),
        "metrics": metric_definitions(),
        "random_seeds": None,
        "randomness": "nenhuma; execução determinística",
        "model": None,
    }
    if extra_config:
        config.update(extra_config)

    with RunRecorder(
        runs_dir,
        method=retriever.method,
        label=label,
        config=config,
        provenance=provenance,
    ) as recorder:
        rankings = {
            spec.query_id: retriever.search(spec.text, depth=depth) for spec in specs
        }
        ranking_errors = validate_rankings(rankings, specs, corpus_keys, depth=depth)
        if ranking_errors:
            raise ValueError("Rankings inconsistentes: " + " | ".join(ranking_errors))

        top10_rankings = extract_top_k(rankings, k=cutoff)
        top10_errors = validate_rankings(
            top10_rankings, specs, corpus_keys, depth=cutoff
        )
        if top10_errors:
            raise ValueError(
                "Rankings top-10 inconsistentes: " + " | ".join(top10_errors)
            )

        evaluations = evaluate_run(rankings, specs, qrels)
        top10_evaluations = evaluate_run(top10_rankings, specs, qrels)
        for full_eval, top_eval in zip(evaluations, top10_evaluations, strict=True):
            for metric_name in PER_QUERY_METRICS:
                if abs(full_eval.metrics[metric_name] - top_eval.metrics[metric_name]) > 1e-12:
                    raise RuntimeError(
                        f"Divergência entre avaliação @10 do ranking top-{depth} e do "
                        f"top-{cutoff} em {full_eval.query_id}/{metric_name}."
                    )

        aggregates = aggregate(evaluations)
        dup_rows = diagnostics.duplicate_group_rows(documents)
        content_ties = diagnostics.content_tie_rows(rankings, documents)
        score_ties = diagnostics.score_tie_counts(rankings)

        recorder.write_json("alignment_report.json", alignment)
        recorder.write_csv(
            "ranking.csv",
            RANKING_FIELDS,
            _ranking_rows(specs, rankings, qrels, retriever.method),
        )
        recorder.write_csv(
            "ranking_top10.csv",
            RANKING_FIELDS,
            _ranking_rows(specs, top10_rankings, qrels, retriever.method),
        )

        query_rows = []
        describe_query = getattr(retriever, "describe_query", None)
        for spec, evaluation in zip(specs, evaluations, strict=True):
            cleaned = clean_text(spec.text)
            row = {
                "query_id": spec.query_id,
                "group": spec.group,
                "variant": spec.variant,
                "qrels_id": spec.qrels_id,
                "evaluation_arm": evaluation_arm,
                "text": spec.text,
                "text_clean": cleaned,
                "n_tokens": len(tokenize(cleaned)),
                "ranking_length": evaluation.ranking_length,
                "top10_length": len(top10_rankings[spec.query_id]),
                "included_in_aggregates": evaluation.included,
                "exclusion_reason": evaluation.exclusion_reason,
            }
            if callable(describe_query):
                # Diagnóstico opcional do retriever (ex.: tokens e truncamento do Dense).
                row.update(describe_query(spec.text))
            query_rows.append(row)
        recorder.write_csv("queries.csv", list(query_rows[0]), query_rows)

        metric_rows = []
        for evaluation in evaluations:
            row: dict[str, object] = {
                "query_id": evaluation.query_id,
                "group": evaluation.group,
                "variant": evaluation.variant,
                "qrels_id": evaluation.qrels_id,
                "evaluation_arm": evaluation_arm,
                "ranking_length": evaluation.ranking_length,
                "top10_length": len(top10_rankings[evaluation.query_id]),
                "num_judged": evaluation.num_judged,
                "num_relevant_score_ge_1": evaluation.num_relevant_rel1,
                "num_relevant_score_ge_2": evaluation.num_relevant_rel2,
                "included_in_aggregates": evaluation.included,
            }
            row.update({name: evaluation.metrics[name] for name in PER_QUERY_METRICS})
            metric_rows.append(row)
        recorder.write_csv("metrics_per_query.csv", list(metric_rows[0]), metric_rows)
        recorder.write_csv("metrics_aggregate.csv", AGGREGATE_FIELDS, aggregates)

        recorder.write_csv(
            "duplicate_text_groups.csv",
            ["group_id", "n_documents", "keys", "text_length"],
            dup_rows,
        )
        recorder.write_csv(
            "content_ties_in_rankings.csv",
            ["query_id", "group_id", "keys", "ranks", "reaches_top10"],
            content_ties,
        )
        recorder.write_csv(
            "score_ties.csv",
            [
                "query_id",
                "ranking_length",
                "adjacent_score_ties_top100",
                "adjacent_score_ties_top10",
                "tie_at_top10_boundary",
            ],
            score_ties,
        )

        queries_with_top10_content_tie = sorted(
            {str(row["query_id"]) for row in content_ties if row["reaches_top10"]},
            key=lambda x: (len(x), x),
        )
        queries_with_boundary_tie = sorted(
            [str(row["query_id"]) for row in score_ties if row["tie_at_top10_boundary"]],
            key=lambda x: (len(x), x),
        )
        short_rankings = sorted(
            [
                evaluation.query_id
                for evaluation in evaluations
                if evaluation.ranking_length < cutoff
            ],
            key=lambda x: (len(x), x),
        )
        diagnostics_summary = {
            "duplicate_text_groups_corpus": len(dup_rows),
            "duplicate_text_documents_corpus": sum(
                int(row["n_documents"]) for row in dup_rows
            ),
            "content_tie_occurrences_top100": len(content_ties),
            "queries_with_content_tie_reaching_top10": len(
                queries_with_top10_content_tie
            ),
            "query_ids_with_content_tie_reaching_top10": queries_with_top10_content_tie,
            "queries_with_score_tie_in_top10": sum(
                1 for row in score_ties if int(row["adjacent_score_ties_top10"]) > 0
            ),
            "queries_with_tie_at_top10_boundary": len(queries_with_boundary_tie),
            "query_ids_with_tie_at_top10_boundary": queries_with_boundary_tie,
            "queries_with_fewer_than_10_results": len(short_rankings),
            "query_ids_with_fewer_than_10_results": short_rankings,
        }
        # Artefatos e resumo opcionais do próprio retriever (ex.: truncamentos
        # do Dense). Gravados antes do resumo para que ele os inclua.
        extra_artifacts = getattr(retriever, "extra_artifacts", None)
        if callable(extra_artifacts):
            for name, (fields, rows) in extra_artifacts().items():
                recorder.write_csv(name, fields, rows)
        run_summary = getattr(retriever, "run_summary", None)
        if callable(run_summary):
            diagnostics_summary.update(run_summary())
        recorder.write_json("diagnostics_summary.json", diagnostics_summary)
        run_id = recorder.run_id
        directory = recorder.directory

    return RetrievalRunResult(
        run_id=run_id,
        directory=directory,
        rankings=rankings,
        top10_rankings=top10_rankings,
        evaluations=evaluations,
        aggregates=aggregates,
        diagnostics_summary=diagnostics_summary,
    )
