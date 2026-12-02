"""Piloto técnico BM25: ranking top-100 e avaliação básica com registro automático.

Executa o baseline BM25 sobre um subconjunto pequeno e determinístico de
consultas OFICIAIS (G1, G2, G3), verifica o alinhamento de IDs, avalia com
`ir-measures` e grava tudo em `results/runs/<run_id>/`.

Este script é uma verificação técnica da implementação. Ele não executa as
variantes coloquial/ruído (cuja confirmação humana e congelamento do manifesto
estão pendentes) e não constitui resultado científico.

Uso:
    python scripts/run_bm25_pilot.py                    # 5 consultas por grupo
    python scripts/run_bm25_pilot.py --queries-per-group 3
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from robustez_recuperacao import diagnostics  # noqa: E402
from robustez_recuperacao.bm25_retriever import (  # noqa: E402
    DEFAULT_B,
    DEFAULT_DEPTH,
    DEFAULT_EPSILON,
    DEFAULT_K1,
    BM25Retriever,
)
from robustez_recuperacao.corpus import (  # noqa: E402
    corpus_fingerprint,
    load_corpus,
    write_clean_corpus,
)
from robustez_recuperacao.evaluation import (  # noqa: E402
    GAINS,
    PER_QUERY_METRICS,
    aggregate,
    evaluate_run,
    validate_rankings,
)
from robustez_recuperacao.qrels import (  # noqa: E402
    build_original_specs,
    ensure_valid,
    load_qrels,
    read_queries,
    select_pilot_ids,
    validate_alignment,
)
from robustez_recuperacao.run_registry import (  # noqa: E402
    RunRecorder,
    git_state,
    library_versions,
    verify_data_files,
)
from robustez_recuperacao.text_processing import clean_text, tokenize  # noqa: E402

EVALUATION_ARM = "A_DESCRITIVA"  # protocolo v0.5: avaliação descritiva do benchmark


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--data-dir", type=Path, default=ROOT / "data" / "raw")
    parser.add_argument("--runs-dir", type=Path, default=ROOT / "results" / "runs")
    parser.add_argument(
        "--clean-corpus-path",
        type=Path,
        default=ROOT / "data" / "processed" / "corpus_enunciado_limpo.csv",
    )
    parser.add_argument("--queries-per-group", type=int, default=5)
    parser.add_argument("--depth", type=int, default=DEFAULT_DEPTH)
    parser.add_argument("--label", default="piloto")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    started = time.perf_counter()

    data_provenance = verify_data_files(args.data_dir)
    if not data_provenance["all_match_manifest"]:
        raise SystemExit("Os CSVs de data/raw/ não correspondem ao manifesto.")

    documents = load_corpus(args.data_dir / "doc.csv")
    queries = read_queries(args.data_dir / "query.csv")
    qrels = load_qrels(args.data_dir / "qrel.csv")
    corpus_keys = [document.key for document in documents]
    fingerprint = corpus_fingerprint(documents)
    write_clean_corpus(documents, args.clean_corpus_path)

    pilot_ids = select_pilot_ids(queries, args.queries_per_group)
    specs = build_original_specs(queries, set(pilot_ids))
    alignment = validate_alignment(
        corpus_keys=corpus_keys, queries=queries, qrels=qrels, specs=specs
    )
    ensure_valid(alignment)

    retriever = BM25Retriever(documents)
    config = {
        "kind": "piloto_tecnico_nao_cientifico",
        "method": "BM25",
        "retriever_parameters": retriever.parameters,
        "text_field": "ENUNCIADO",
        "excluded_fields": ["EXCERTO"],
        "chunking": False,
        "preprocessing": "HTML removido, entidades interpretadas, NFC, espaços normalizados; sem correção ortográfica, stopwords ou stemming",
        "clean_corpus_sha256": fingerprint,
        "documents_indexed": len(documents),
        "ranking_depth": args.depth,
        "evaluation_cutoff": 10,
        "evaluation_arm": EVALUATION_ARM,
        "query_selection": {
            "rule": "os menores IDs de cada grupo em ordem numérica (determinística, independente de qrels e resultados)",
            "queries_per_group": args.queries_per_group,
            "query_ids": pilot_ids,
            "variants_executed": ["ORIGINAL"],
        },
        "metrics": {
            "nDCG@10": f"ganho 2^SCORE-1 via mapa {GAINS}, desconto log2",
            "Recall@10": "SCORE >= 1",
            "MRR@10": "média de RR@10 com SCORE >= 1",
            "Judged@10": "julgados no top-10 / 10 (denominador fixo)",
            "secundarias": "Recall@10_rel2 e RR@10_rel2 com SCORE >= 2",
            "nao_julgados": "ganho zero; não tratados como irrelevantes",
        },
        "random_seeds": None,
        "randomness": "nenhuma; execução determinística",
        "model": None,
        "default_parameters": {
            "k1": DEFAULT_K1,
            "b": DEFAULT_B,
            "epsilon": DEFAULT_EPSILON,
        },
    }
    provenance = {
        "data": data_provenance,
        "code": git_state(ROOT),
        "libraries": library_versions(),
    }

    with RunRecorder(
        args.runs_dir,
        method="BM25",
        label=args.label,
        config=config,
        provenance=provenance,
    ) as recorder:
        rankings = {}
        for spec in specs:
            rankings[spec.query_id] = retriever.search(spec.text, depth=args.depth)

        ranking_errors = validate_rankings(
            rankings, specs, corpus_keys, depth=args.depth
        )
        if ranking_errors:
            raise ValueError("Rankings inconsistentes: " + " | ".join(ranking_errors))

        evaluations = evaluate_run(rankings, specs, qrels)
        aggregates = aggregate(evaluations)

        recorder.write_json("alignment_report.json", alignment)

        ranking_rows = []
        for spec in specs:
            judgments = qrels[spec.qrels_id]
            for item in rankings[spec.query_id]:
                ranking_rows.append(
                    {
                        "query_id": spec.query_id,
                        "variant": spec.variant,
                        "qrels_id": spec.qrels_id,
                        "method": "BM25",
                        "rank": item.rank,
                        "key": item.key,
                        "score": repr(item.score),
                        "qrels_score": judgments.get(item.key),
                    }
                )
        recorder.write_csv(
            "ranking.csv",
            ["query_id", "variant", "qrels_id", "method", "rank", "key", "score", "qrels_score"],
            ranking_rows,
        )

        query_rows = []
        for spec, evaluation in zip(specs, evaluations):
            cleaned = clean_text(spec.text)
            query_rows.append(
                {
                    "query_id": spec.query_id,
                    "group": spec.group,
                    "variant": spec.variant,
                    "qrels_id": spec.qrels_id,
                    "evaluation_arm": EVALUATION_ARM,
                    "text": spec.text,
                    "text_clean": cleaned,
                    "n_tokens": len(tokenize(cleaned)),
                    "ranking_length": evaluation.ranking_length,
                    "included_in_aggregates": evaluation.included,
                    "exclusion_reason": evaluation.exclusion_reason,
                }
            )
        recorder.write_csv(
            "queries.csv",
            list(query_rows[0]),
            query_rows,
        )

        metric_rows = []
        for evaluation in evaluations:
            row = {
                "query_id": evaluation.query_id,
                "group": evaluation.group,
                "variant": evaluation.variant,
                "qrels_id": evaluation.qrels_id,
                "evaluation_arm": EVALUATION_ARM,
                "ranking_length": evaluation.ranking_length,
                "num_judged": evaluation.num_judged,
                "num_relevant_score_ge_1": evaluation.num_relevant_rel1,
                "num_relevant_score_ge_2": evaluation.num_relevant_rel2,
                "included_in_aggregates": evaluation.included,
            }
            row.update({name: evaluation.metrics[name] for name in PER_QUERY_METRICS})
            metric_rows.append(row)
        recorder.write_csv("metrics_per_query.csv", list(metric_rows[0]), metric_rows)
        recorder.write_csv(
            "metrics_aggregate.csv",
            ["group", "variant", "metric", "n_queries", "n_excluded", "mean", "stdev"],
            aggregates,
        )

        recorder.write_csv(
            "duplicate_text_groups.csv",
            ["group_id", "n_documents", "keys", "text_length"],
            diagnostics.duplicate_group_rows(documents),
        )
        recorder.write_csv(
            "content_ties_in_rankings.csv",
            ["query_id", "group_id", "keys", "ranks", "reaches_top10"],
            diagnostics.content_tie_rows(rankings, documents),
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
            diagnostics.score_tie_counts(rankings),
        )

        print(f"Execução: {recorder.run_id}")
        print(f"Diretório: {recorder.directory}")
        print(f"Documentos indexados: {len(documents)}  consultas: {len(specs)}")
        print(f"Alinhamento de IDs válido: {alignment['validation_passed']}")
        for warning in alignment["warnings"]:
            print(f"Aviso: {warning}")
        print(f"Tempo total: {time.perf_counter() - started:.1f}s")


if __name__ == "__main__":
    main()
