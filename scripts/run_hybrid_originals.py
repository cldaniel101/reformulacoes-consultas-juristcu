"""Executa o retriever Hybrid (RRF) nas consultas originais oficiais do JurisTCU.

Espelha `scripts/run_bm25_originals.py` e `scripts/run_dense_originals.py` para
garantir que BM25, Dense e Hybrid operem sobre exatamente o mesmo conjunto
experimental, a mesma unidade de indexação (um registro de `doc.csv` por `KEY`,
somente `ENUNCIADO` limpo, sem *chunking*), as mesmas 150 consultas oficiais de
`query.csv` (`G1`, `G2` e `G3` separados, incluindo a âncora `ORIGINAL_G3`), os
mesmos qrels, a mesma profundidade (top-100 gerado, top-10 avaliado) e o mesmo
avaliador e registrador de execuções.

Estratégia de combinação fixada no protocolo: Reciprocal Rank Fusion (RRF) com
`k = 60`, pesos iguais (`1`, `1`), entradas top-100 de BM25 e Dense, contribuição
zero para documento ausente de uma lista e desempate por `KEY` em ordem
lexicográfica crescente.

Nenhuma variante derivada, coloquial ou com ruído é executada aqui.

Uso:
    .venv\\Scripts\\python scripts\\run_hybrid_originals.py --local-files-only
    .venv\\Scripts\\python scripts\\run_hybrid_originals.py --groups G3 --no-write-summary --local-files-only
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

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
from robustez_recuperacao.dense_retriever import (  # noqa: E402
    DEFAULT_BATCH_SIZE,
    MAX_SEQ_LENGTH,
    MODEL_NAME,
    MODEL_REVISION,
    PASSAGE_PREFIX,
    QUERY_PREFIX,
    DenseRetriever,
    E5Encoder,
)
from robustez_recuperacao.evaluation import PER_QUERY_METRICS  # noqa: E402
from robustez_recuperacao.hybrid_retriever import (  # noqa: E402
    DEFAULT_BM25_WEIGHT,
    DEFAULT_DENSE_WEIGHT,
    DEFAULT_INPUT_DEPTH,
    DEFAULT_RRF_K,
    HybridRetriever,
)
from robustez_recuperacao.qrels import (  # noqa: E402
    GROUP_ID_RANGES,
    build_original_specs,
    ensure_valid,
    load_qrels,
    read_queries,
    select_group_ids,
    validate_alignment,
)
from robustez_recuperacao.retrieval_run import (  # noqa: E402
    AGGREGATE_FIELDS,
    execute_retrieval_run,
)
from robustez_recuperacao.run_registry import (  # noqa: E402
    git_state,
    library_versions,
    verify_data_files,
)
from run_bm25_originals import (  # noqa: E402
    CENTRAL_METRICS,
    EVALUATION_ARM,
    _verify_experimental_manifest,
    _write_csv,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--data-dir", type=Path, default=ROOT / "data" / "raw")
    parser.add_argument("--runs-dir", type=Path, default=ROOT / "results" / "runs")
    parser.add_argument("--results-dir", type=Path, default=ROOT / "results")
    parser.add_argument(
        "--clean-corpus-path",
        type=Path,
        default=ROOT / "data" / "processed" / "corpus_enunciado_limpo.csv",
    )
    parser.add_argument(
        "--embeddings-cache-dir",
        type=Path,
        default=ROOT / "data" / "processed" / "embeddings",
        help="Cache de embeddings do Dense (fora do Git).",
    )
    parser.add_argument(
        "--experimental-set-json",
        type=Path,
        default=ROOT / "data" / "manifests" / "conjunto-experimental-v1.json",
    )
    parser.add_argument(
        "--experimental-manifest-csv",
        type=Path,
        default=ROOT / "data" / "manifests" / "manifesto-consultas-experimentais-v1.csv",
    )
    parser.add_argument(
        "--groups",
        nargs="+",
        default=["G1", "G2", "G3"],
        choices=list(GROUP_ID_RANGES),
        help="Grupos oficiais de query.csv a executar (padrão: G1 G2 G3).",
    )
    parser.add_argument("--depth", type=int, default=DEFAULT_DEPTH)
    parser.add_argument("--device", default="cpu", help="Dispositivo do torch (padrão: cpu).")
    parser.add_argument("--batch-size", type=int, default=DEFAULT_BATCH_SIZE)
    parser.add_argument(
        "--local-files-only",
        action="store_true",
        help="Não acessa a rede: usa somente o modelo já presente no cache do Hugging Face.",
    )
    parser.add_argument("--label", default=None)
    parser.add_argument(
        "--no-write-summary",
        action="store_true",
        help="Não atualizar as tabelas-resumo versionáveis em results/.",
    )
    return parser.parse_args()


def _load_saved_rank_keys(ranking_csv: Path) -> dict[str, list[tuple[int, str]]]:
    by_query: dict[str, list[tuple[int, str]]] = {}
    with ranking_csv.open("r", encoding="utf-8", newline="") as source:
        for row in csv.DictReader(source):
            by_query.setdefault(row["query_id"], []).append(
                (int(row["rank"]), row["key"])
            )
    return by_query


def _verify_against_saved_runs(
    *,
    hybrid: HybridRetriever,
    specs: list,
    results_dir: Path,
    runs_dir: Path,
) -> dict[str, object]:
    """Confere se as entradas BM25/Dense usadas no Hybrid coincidem com as execuções salvas."""
    report: dict[str, object] = {}
    for method_key, summary_name, index_in_tuple in (
        ("BM25", "bm25_consultas_originais_resumo.json", 0),
        ("Dense", "dense_consultas_originais_resumo.json", 1),
    ):
        summary_path = results_dir / summary_name
        if not summary_path.exists():
            report[method_key] = {"checked": False, "reason": "resumo ausente"}
            continue
        summary = json.loads(summary_path.read_text(encoding="utf-8"))
        ref_run_id = summary.get("run_id")
        ranking_path = runs_dir / str(ref_run_id) / "ranking.csv"
        if not ranking_path.exists():
            report[method_key] = {
                "checked": False,
                "reference_run_id": ref_run_id,
                "reason": "ranking.csv da execução de referência ausente localmente",
            }
            continue
        saved = _load_saved_rank_keys(ranking_path)
        mismatches: list[str] = []
        for spec in specs:
            components = hybrid.component_rankings(spec.text)
            if components is None:
                mismatches.append(f"{spec.query_id}: ranking de entrada ausente")
                continue
            live = [(item.rank, item.key) for item in components[index_in_tuple]]
            ref = saved.get(spec.query_id, [])
            if live != ref:
                mismatches.append(spec.query_id)
        if mismatches:
            raise RuntimeError(
                f"Divergência entre entrada {method_key} do Hybrid e a execução "
                f"oficial {ref_run_id} nas consultas: {mismatches[:10]}"
            )
        report[method_key] = {
            "checked": True,
            "reference_run_id": ref_run_id,
            "queries_verified": len(specs),
            "exact_rank_key_match": True,
        }
    return report


def main() -> None:
    args = parse_args()
    started = time.perf_counter()

    ordered_groups = list(dict.fromkeys(args.groups))
    is_full_official_set = (
        set(ordered_groups) == {"G1", "G2", "G3"} and args.depth == DEFAULT_DEPTH
    )
    label = args.label or (
        "originais"
        if set(ordered_groups) == {"G1", "G2", "G3"}
        else "originais_" + "_".join(g.lower() for g in ordered_groups)
    )

    data_provenance = verify_data_files(args.data_dir)
    if not data_provenance["all_match_manifest"]:
        raise SystemExit("Os CSVs de data/raw/ não correspondem ao manifesto.")

    documents = load_corpus(args.data_dir / "doc.csv")
    queries = read_queries(args.data_dir / "query.csv")
    qrels = load_qrels(args.data_dir / "qrel.csv")
    manifest_verification = _verify_experimental_manifest(
        queries, args.experimental_set_json, args.experimental_manifest_csv
    )

    corpus_keys = [document.key for document in documents]
    fingerprint = corpus_fingerprint(documents)
    write_clean_corpus(documents, args.clean_corpus_path)

    selected_ids = select_group_ids(queries, ordered_groups)
    specs = build_original_specs(queries, set(selected_ids))
    alignment = validate_alignment(
        corpus_keys=corpus_keys, queries=queries, qrels=qrels, specs=specs
    )
    ensure_valid(alignment)

    code_provenance = git_state(ROOT)
    libs = library_versions()
    provenance = {
        "data": data_provenance,
        "experimental_manifest": manifest_verification,
        "code": code_provenance,
        "libraries": libs,
    }

    setup_started = time.perf_counter()
    bm25 = BM25Retriever(documents)
    encoder = E5Encoder(
        device=args.device,
        batch_size=args.batch_size,
        local_files_only=args.local_files_only,
    )
    dense = DenseRetriever(
        documents,
        encoder,
        cache_dir=args.embeddings_cache_dir,
        corpus_sha256=fingerprint,
    )
    hybrid = HybridRetriever(
        bm25,
        dense,
        k=DEFAULT_RRF_K,
        input_depth=DEFAULT_INPUT_DEPTH,
        weight_bm25=DEFAULT_BM25_WEIGHT,
        weight_dense=DEFAULT_DENSE_WEIGHT,
    )
    setup_seconds = time.perf_counter() - setup_started
    print(
        f"Índices BM25 + Dense prontos em {setup_seconds:.1f}s "
        f"(Dense: {dense.embeddings_source}; RRF k={DEFAULT_RRF_K}, "
        f"input_depth={DEFAULT_INPUT_DEPTH})"
    )

    result = execute_retrieval_run(
        retriever=hybrid,
        documents=documents,
        specs=specs,
        qrels=qrels,
        alignment=alignment,
        runs_dir=args.runs_dir,
        label=label,
        kind="avaliacao_descritiva_consultas_originais",
        evaluation_arm=EVALUATION_ARM,
        query_selection={
            "rule": (
                "todas as consultas oficiais de query.csv nos grupos selecionados, "
                "avaliadas separadamente com seus qrels oficiais próprios"
            ),
            "groups": ordered_groups,
            "n_queries_total": len(specs),
            "query_ids": selected_ids,
            "variants_executed": ["ORIGINAL"],
            "unvalidated_variants_executed": False,
            "same_experimental_set_as": (
                "run_bm25_originals.py e run_dense_originals.py (150 consultas oficiais)"
            ),
        },
        clean_corpus_sha256=fingerprint,
        provenance=provenance,
        depth=args.depth,
        extra_config={
            "model": dict(encoder.info),
            "random_seeds": None,
            "randomness": (
                "nenhuma amostragem; fusão RRF determinística em aritmética racional "
                "exata sobre as listas determinísticas do BM25 e do Dense"
            ),
            "default_parameters": {
                "fusion": "RRF",
                "k": DEFAULT_RRF_K,
                "input_depth": DEFAULT_INPUT_DEPTH,
                "weight_bm25": DEFAULT_BM25_WEIGHT,
                "weight_dense": DEFAULT_DENSE_WEIGHT,
                "bm25": {
                    "k1": DEFAULT_K1,
                    "b": DEFAULT_B,
                    "epsilon": DEFAULT_EPSILON,
                },
                "dense": {
                    "model": MODEL_NAME,
                    "revision": MODEL_REVISION,
                    "query_prefix": QUERY_PREFIX,
                    "passage_prefix": PASSAGE_PREFIX,
                    "max_seq_length": MAX_SEQ_LENGTH,
                },
            },
            "methodological_boundaries": [
                "Mesmo corpus limpo (SHA-256 idêntico aos de BM25 e Dense), mesmas consultas, mesmos qrels e mesmo avaliador.",
                "Fusão exclusivamente por RRF (k=60, pesos iguais, top-100 de cada lista, contribuição zero na ausência); sem reranker, filtros ou ajuste de pesos.",
                "Agregados separados por grupo (G1, G2, G3); nenhuma média mistura os 150 IDs.",
                "Diferenças entre G2 (qrels G2) e G3 (qrels G3) pertencem ao Braço A descritivo e não medem efeito causal isolado de reformulação.",
                "Nenhuma variante derivada, coloquial ou com ruído foi executada.",
            ],
        },
    )

    component_verification = _verify_against_saved_runs(
        hybrid=hybrid,
        specs=specs,
        results_dir=args.results_dir,
        runs_dir=args.runs_dir,
    )

    run_manifest = json.loads(
        (result.directory / "run_manifest.json").read_text(encoding="utf-8")
    )

    if is_full_official_set and not args.no_write_summary:
        agg_fields = ["run_id", "evaluation_arm", *AGGREGATE_FIELDS]
        agg_rows = [
            {"run_id": result.run_id, "evaluation_arm": EVALUATION_ARM, **row}
            for row in result.aggregates
        ]
        _write_csv(
            args.results_dir / "hybrid_consultas_originais_agregado.csv",
            agg_fields,
            agg_rows,
        )

        per_query_fields = [
            "run_id",
            "query_id",
            "group",
            "variant",
            "qrels_id",
            "evaluation_arm",
            "ranking_length",
            "top10_length",
            "num_judged",
            "num_relevant_score_ge_1",
            "num_relevant_score_ge_2",
            "included_in_aggregates",
            *PER_QUERY_METRICS,
        ]
        per_query_rows = []
        for evaluation in result.evaluations:
            row: dict[str, object] = {
                "run_id": result.run_id,
                "query_id": evaluation.query_id,
                "group": evaluation.group,
                "variant": evaluation.variant,
                "qrels_id": evaluation.qrels_id,
                "evaluation_arm": EVALUATION_ARM,
                "ranking_length": evaluation.ranking_length,
                "top10_length": len(result.top10_rankings[evaluation.query_id]),
                "num_judged": evaluation.num_judged,
                "num_relevant_score_ge_1": evaluation.num_relevant_rel1,
                "num_relevant_score_ge_2": evaluation.num_relevant_rel2,
                "included_in_aggregates": evaluation.included,
            }
            row.update({name: evaluation.metrics[name] for name in PER_QUERY_METRICS})
            per_query_rows.append(row)
        _write_csv(
            args.results_dir / "hybrid_consultas_originais_por_consulta.csv",
            per_query_fields,
            per_query_rows,
        )

        central_by_group: dict[str, dict[str, object]] = {}
        for row in result.aggregates:
            group = str(row["group"])
            metric = str(row["metric"])
            if metric in (*CENTRAL_METRICS, "Judged@10"):
                central_by_group.setdefault(group, {})[metric] = {
                    "n_queries": row["n_queries"],
                    "n_excluded": row["n_excluded"],
                    "mean": row["mean"],
                    "stdev": row["stdev"],
                    "median": row["median"],
                    "min": row["min"],
                    "max": row["max"],
                }

        summary_payload = {
            "run_id": result.run_id,
            "kind": "avaliacao_descritiva_consultas_originais",
            "method": "Hybrid",
            "evaluation_arm": EVALUATION_ARM,
            "started_at_utc": run_manifest["started_at_utc"],
            "finished_at_utc": run_manifest["finished_at_utc"],
            "duration_seconds": run_manifest["duration_seconds"],
            "index_setup_seconds": round(setup_seconds, 3),
            "dataset": {
                "name": data_provenance["dataset"],
                "resolved_revision": data_provenance["resolved_revision"],
                "all_match_manifest": data_provenance["all_match_manifest"],
                "documents_indexed": len(documents),
                "clean_corpus_sha256": fingerprint,
            },
            "experimental_manifest": manifest_verification,
            "component_run_verification": component_verification,
            "retriever_parameters": hybrid.parameters,
            "ranking_depth_generated": args.depth,
            "top_k_materialized": 10,
            "evaluation_cutoff": 10,
            "groups_evaluated_separately": ordered_groups,
            "central_metrics_and_coverage_by_group": central_by_group,
            "all_aggregates": result.aggregates,
            "diagnostics_summary": result.diagnostics_summary,
            "run_directory_artifacts": run_manifest["artifacts"],
            "code": code_provenance,
            "libraries": libs,
            "notes": [
                "Rankings completos (ranking.csv, top-100) e top-10 (ranking_top10.csv) ficam em results/runs/<run_id>/, fora do Git conforme protocolo.",
                "Mesmo corpus limpo (clean_corpus_sha256), consultas, qrels, profundidade e avaliador das execuções oficiais de BM25 e Dense.",
                "Fusão por RRF (k=60, pesos iguais 1 e 1, entradas top-100 de BM25 e Dense, contribuição zero na ausência, desempate por KEY crescente).",
                "Nenhuma média mistura G1, G2 e G3. Diferenças entre G2 e G3 sob qrels próprios não representam efeito causal isolado de reformulação.",
                "As 100 variantes coloquiais e com ruído ortográfico e as quatro curtas derivadas não foram executadas.",
            ],
        }
        summary_path = args.results_dir / "hybrid_consultas_originais_resumo.json"
        summary_path.write_text(
            json.dumps(summary_payload, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )

    print(f"Execução: {result.run_id}")
    print(f"Diretório: {result.directory}")
    print(
        f"Documentos indexados: {len(documents)}  consultas: {len(specs)} "
        f"({', '.join(ordered_groups)})"
    )
    print(f"Alinhamento de IDs válido: {alignment['validation_passed']}")
    print(f"Conferência com runs BM25/Dense: {component_verification}")
    summary = result.diagnostics_summary
    print(
        f"RRF top-10 médio — ambos: {summary['hybrid_mean_top10_from_both']:.2f}, "
        f"só BM25: {summary['hybrid_mean_top10_bm25_only']:.2f}, "
        f"só Dense: {summary['hybrid_mean_top10_dense_only']:.2f}"
    )
    for group in ordered_groups:
        items = {
            str(r["metric"]): r for r in result.aggregates if r["group"] == group
        }
        print(
            f"  {group} (N={items['nDCG@10']['n_queries']}): "
            f"nDCG@10={items['nDCG@10']['mean']:.4f}  "
            f"Recall@10={items['Recall@10']['mean']:.4f}  "
            f"MRR@10={items['MRR@10']['mean']:.4f}  "
            f"Judged@10={items['Judged@10']['mean']:.4f}"
        )
    print(f"Tempo total: {time.perf_counter() - started:.1f}s")


if __name__ == "__main__":
    main()
