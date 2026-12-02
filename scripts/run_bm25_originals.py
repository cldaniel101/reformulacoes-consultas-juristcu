"""Executa o baseline BM25 nas consultas originais oficiais do JurisTCU.

Gera rankings até profundidade 100 (`ranking.csv`), materializa explicitamente o
top-10 por consulta (`ranking_top10.csv`) e calcula `nDCG@10`, `Recall@10` e
`MRR@10` (além do diagnóstico `Judged@10` e das métricas secundárias com
`SCORE >= 2`), mantendo os grupos oficiais (`G1`, `G2`, `G3`) estritamente
separados conforme o protocolo experimental v0.5:

* **Braço A (avaliação descritiva):** `G1` (IDs 1–50), `G2` (IDs 51–100) e `G3`
  (IDs 101–150) avaliados com seus qrels oficiais próprios, sem misturar médias
  entre grupos e sem interpretar diferenças `G2` vs. `G3` como efeito isolado de
  reformulação.
* **Âncora de G3 (`ORIGINAL_G3`):** os valores de `G3` (IDs 101–150) coincidem
  com as 50 consultas de referência `ORIGINAL_G3` do manifesto congelado
  `data/manifests/manifesto-consultas-experimentais-v1.csv` (conferido automaticamente por
  SHA-256 e igualdade textual). Nenhuma variante derivada (curta derivada,
  coloquial ou ruído ortográfico) é executada aqui.

Artefatos volumosos e rankings permanecem em `results/runs/<run_id>/` (fora do
Git); tabelas-resumo pequenas e verificáveis são gravadas em `results/`.

Uso:
    .venv\\Scripts\\python scripts\\run_bm25_originals.py
    .venv\\Scripts\\python scripts\\run_bm25_originals.py --groups G3 --no-write-summary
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
from robustez_recuperacao.evaluation import PER_QUERY_METRICS  # noqa: E402
from robustez_recuperacao.qrels import (  # noqa: E402
    GROUP_ID_RANGES,
    build_original_specs,
    ensure_valid,
    load_qrels,
    read_queries,
    select_group_ids,
    validate_alignment,
    verify_g3_against_manifest,
)
from robustez_recuperacao.retrieval_run import (  # noqa: E402
    AGGREGATE_FIELDS,
    execute_retrieval_run,
)
from robustez_recuperacao.run_registry import (  # noqa: E402
    git_state,
    library_versions,
    sha256_file,
    verify_data_files,
)

EVALUATION_ARM = "A_DESCRITIVA_E_ANCORA_G3"
CENTRAL_METRICS = ("nDCG@10", "Recall@10", "MRR@10")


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
        "--experimental-set-json",
        type=Path,
        default=ROOT / "data" / "manifests" / "conjunto-experimental-v1.json",
    )
    parser.add_argument(
        "--experimental-manifest-csv",
        type=Path,
        default=(
            ROOT / "data" / "manifests" / "manifesto-consultas-experimentais-v1.csv"
        ),
    )
    parser.add_argument(
        "--groups",
        nargs="+",
        default=["G1", "G2", "G3"],
        choices=list(GROUP_ID_RANGES),
        help="Grupos oficiais de query.csv a executar (padrão: G1 G2 G3).",
    )
    parser.add_argument("--depth", type=int, default=DEFAULT_DEPTH)
    parser.add_argument("--label", default=None)
    parser.add_argument(
        "--no-write-summary",
        action="store_true",
        help="Não atualizar as tabelas-resumo versionáveis em results/.",
    )
    return parser.parse_args()


def _verify_experimental_manifest(
    queries: list[dict[str, str]],
    experimental_json_path: Path,
    manifest_csv_path: Path,
) -> dict[str, object]:
    """Confere integridade do manifesto experimental congelado e alinhamento G3."""
    manifest_sha256 = sha256_file(manifest_csv_path)
    spec_json = json.loads(experimental_json_path.read_text(encoding="utf-8"))
    expected_sha256 = spec_json["queries"]["manifest"]["sha256"]
    g3_check = verify_g3_against_manifest(queries, manifest_csv_path)
    if manifest_sha256 != expected_sha256:
        raise ValueError(
            "SHA-256 de manifesto-consultas-experimentais-v1.csv difere de "
            "conjunto-experimental-v1.json."
        )
    if not g3_check["matches_query_csv"]:
        raise ValueError(
            "Consultas ORIGINAL_G3 do manifesto diferem de query.csv: "
            + " | ".join(map(str, g3_check["errors"]))
        )
    return {
        "freeze_id": spec_json.get("freeze_id"),
        "frozen_on": spec_json.get("frozen_on"),
        "comparison_release": spec_json.get("status", {}).get("comparison_release"),
        "manifest_csv": manifest_csv_path.relative_to(ROOT).as_posix()
        if manifest_csv_path.is_relative_to(ROOT)
        else str(manifest_csv_path),
        "manifest_sha256": manifest_sha256,
        "matches_experimental_set_json": True,
        "g3_alignment": g3_check,
        "derived_or_assisted_variants_executed": False,
    }


def _write_csv(
    path: Path, fieldnames: list[str], rows: list[dict[str, object]]
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as target:
        writer = csv.DictWriter(target, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow(
                {k: ("" if row.get(k) is None else row.get(k)) for k in fieldnames}
            )


def main() -> None:
    args = parse_args()
    started = time.perf_counter()

    ordered_groups = list(dict.fromkeys(args.groups))
    is_full_official_set = set(ordered_groups) == {"G1", "G2", "G3"} and args.depth == DEFAULT_DEPTH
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

    retriever = BM25Retriever(documents)
    result = execute_retrieval_run(
        retriever=retriever,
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
        },
        clean_corpus_sha256=fingerprint,
        provenance=provenance,
        depth=args.depth,
        extra_config={
            "default_parameters": {
                "k1": DEFAULT_K1,
                "b": DEFAULT_B,
                "epsilon": DEFAULT_EPSILON,
            },
            "methodological_boundaries": [
                "Agregados separados por grupo (G1, G2, G3); nenhuma média mistura os 150 IDs.",
                "Diferenças entre G2 (qrels G2) e G3 (qrels G3) pertencem ao Braço A descritivo e não medem efeito causal isolado de reformulação.",
                "G3 (IDs 101-150) coincide com ORIGINAL_G3 do manifesto congelado juristcu-reformulacoes-v1; o N efetivo do Braço B completo dependerá da validação humana pendente das 100 variantes coloquiais/ruído.",
                "Indexação restrita a ENUNCIADO (sem EXCERTO) para comparabilidade com Dense; não é reprodução numérica exata do BM25 de Fernandes et al. (2026).",
            ],
        },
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
            args.results_dir / "bm25_consultas_originais_agregado.csv",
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
            args.results_dir / "bm25_consultas_originais_por_consulta.csv",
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
            "method": "BM25",
            "evaluation_arm": EVALUATION_ARM,
            "started_at_utc": run_manifest["started_at_utc"],
            "finished_at_utc": run_manifest["finished_at_utc"],
            "duration_seconds": run_manifest["duration_seconds"],
            "dataset": {
                "name": data_provenance["dataset"],
                "resolved_revision": data_provenance["resolved_revision"],
                "all_match_manifest": data_provenance["all_match_manifest"],
                "documents_indexed": len(documents),
                "clean_corpus_sha256": fingerprint,
            },
            "experimental_manifest": manifest_verification,
            "retriever_parameters": retriever.parameters,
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
                "Nenhuma média mistura G1, G2 e G3. Diferenças entre G2 e G3 sob qrels próprios não representam efeito causal isolado de reformulação.",
                "As 100 variantes coloquiais e com ruído ortográfico não foram executadas; seus textos já estavam congelados no manifesto juristcu-reformulacoes-v1 antes desta execução.",
            ],
        }
        summary_path = args.results_dir / "bm25_consultas_originais_resumo.json"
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
    for group in ordered_groups:
        items = {
            str(r["metric"]): r
            for r in result.aggregates
            if r["group"] == group
        }
        ndcg = items["nDCG@10"]["mean"]
        recall = items["Recall@10"]["mean"]
        mrr = items["MRR@10"]["mean"]
        judged = items["Judged@10"]["mean"]
        n_q = items["nDCG@10"]["n_queries"]
        print(
            f"  {group} (N={n_q}): nDCG@10={ndcg:.4f}  Recall@10={recall:.4f}  "
            f"MRR@10={mrr:.4f}  Judged@10={judged:.4f}"
        )
    print(f"Tempo total: {time.perf_counter() - started:.1f}s")


if __name__ == "__main__":
    main()
