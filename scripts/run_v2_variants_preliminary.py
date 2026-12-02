"""Executa BM25, Dense e Hybrid nas 200 formulações de `juristcu-reformulacoes-v2`.

Implementa o **Caminho B (Cenário 2 enxuto para o relatório parcial de TCC I)**:

* Valida integralmente o snapshot congelado e liberado
  `data/manifests/conjunto-experimental-v2.json` (`50` necessidades × `4`
  variantes: `ORIGINAL_G3`, `CURTA`, `COLOQUIAL`, `RUIDO_ORTOGRAFICO`);
* Executa BM25, Dense (reutilizando o *cache* validado de embeddings em
  `data/processed/embeddings/`) e Hybrid (RRF `k = 60`, pesos iguais, entradas
  top-100) sobre exatamente o mesmo corpus limpo e o mesmo conjunto experimental,
  usando qrels fixos de G3 (`QRELS_PRINCIPAL_ID`) conforme o Braço B;
* Confere automaticamente se os rankings de `ORIGINAL_G3` nos três métodos
  coincidem 100% com as execuções oficiais anteriores nas consultas originais;
* Gera artefatos completos em `results/runs/<run_id>/` (fora do Git) e grava
  tabelas-resumo preliminares verificáveis em `results/`:
  - `variantes_v2_preliminar_agregado.csv`
  - `variantes_v2_preliminar_deltas_por_necessidade.csv`
  - `variantes_v2_preliminar_resumo.json`

**Escopo explícito:** bootstrap pareado (10.000 reamostragens, IC 95%),
avaliação cruzada G2/G3 (46 pares / 37 concordantes), análise condensada aos
julgados e gráficos definitivos ficam reservados ao TCC II.

Uso:
    .venv\\Scripts\\python scripts\\run_v2_variants_preliminary.py --local-files-only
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

from robustez_recuperacao.bm25_retriever import DEFAULT_DEPTH, BM25Retriever  # noqa: E402
from robustez_recuperacao.corpus import (  # noqa: E402
    corpus_fingerprint,
    load_corpus,
    write_clean_corpus,
)
from robustez_recuperacao.dense_retriever import (  # noqa: E402
    DEFAULT_BATCH_SIZE,
    DenseRetriever,
    E5Encoder,
)
from robustez_recuperacao.hybrid_retriever import (  # noqa: E402
    DEFAULT_BM25_WEIGHT,
    DEFAULT_DENSE_WEIGHT,
    DEFAULT_INPUT_DEPTH,
    DEFAULT_RRF_K,
    HybridRetriever,
)
from robustez_recuperacao.qrels import (  # noqa: E402
    ensure_valid,
    load_qrels,
    read_queries,
    validate_alignment,
)
from robustez_recuperacao.retrieval_run import execute_retrieval_run  # noqa: E402
from robustez_recuperacao.run_registry import (  # noqa: E402
    git_state,
    library_versions,
    verify_data_files,
)
from robustez_recuperacao.variant_experiment import (  # noqa: E402
    PAIRED_NEED_FIELDS,
    PRELIMINARY_AGGREGATE_FIELDS,
    VARIANT_ORDER,
    compute_paired_preliminary_summary,
    load_v2_manifest_specs,
)
from run_bm25_originals import _write_csv  # noqa: E402

EVALUATION_ARM = "B_PRINCIPAL_QRELS_G3_FIXOS_PRELIMINAR_V2"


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
    )
    parser.add_argument(
        "--spec-json",
        type=Path,
        default=ROOT / "data" / "manifests" / "conjunto-experimental-v2.json",
    )
    parser.add_argument("--depth", type=int, default=DEFAULT_DEPTH)
    parser.add_argument("--device", default="cpu")
    parser.add_argument("--batch-size", type=int, default=DEFAULT_BATCH_SIZE)
    parser.add_argument("--local-files-only", action="store_true")
    parser.add_argument("--no-write-summary", action="store_true")
    return parser.parse_args()


def _verify_g3_anchor_matches_originals(
    *,
    method_slug: str,
    rankings: dict,
    results_dir: Path,
    runs_dir: Path,
) -> dict[str, object]:
    """Confere se as 50 âncoras ORIGINAL_G3 coincidem com a execução oficial anterior."""
    summary_path = results_dir / f"{method_slug}_consultas_originais_resumo.json"
    if not summary_path.exists():
        return {"checked": False, "reason": "resumo oficial ausente"}
    ref_run_id = json.loads(summary_path.read_text(encoding="utf-8"))["run_id"]
    ref_csv = runs_dir / ref_run_id / "ranking.csv"
    if not ref_csv.exists():
        return {"checked": False, "reference_run_id": ref_run_id, "reason": "ranking.csv ausente"}
    saved: dict[str, list[tuple[int, str]]] = {}
    with ref_csv.open("r", encoding="utf-8", newline="") as source:
        for row in csv.DictReader(source):
            if row["group"] == "G3":
                saved.setdefault(row["query_id"], []).append((int(row["rank"]), row["key"]))
    mismatches = []
    for qid, ref_items in saved.items():
        live_items = [(item.rank, item.key) for item in rankings[qid]]
        if live_items != ref_items:
            mismatches.append(qid)
    if mismatches:
        raise RuntimeError(
            f"Âncora ORIGINAL_G3 de {method_slug} divergiu de {ref_run_id}: {mismatches[:10]}"
        )
    return {
        "checked": True,
        "reference_run_id": ref_run_id,
        "anchors_verified": len(saved),
        "exact_rank_key_match": True,
    }


def main() -> None:
    args = parse_args()
    started = time.perf_counter()

    data_provenance = verify_data_files(args.data_dir)
    if not data_provenance["all_match_manifest"]:
        raise SystemExit("Os CSVs de data/raw/ não correspondem ao manifesto.")

    documents = load_corpus(args.data_dir / "doc.csv")
    queries = read_queries(args.data_dir / "query.csv")
    qrels = load_qrels(args.data_dir / "qrel.csv")
    specs, manifest_by_qid, freeze_report = load_v2_manifest_specs(
        root=ROOT, spec_json_path=args.spec_json
    )

    fingerprint = corpus_fingerprint(documents)
    write_clean_corpus(documents, args.clean_corpus_path)

    alignment = validate_alignment(
        corpus_keys=[doc.key for doc in documents],
        queries=queries,
        qrels=qrels,
        specs=specs,
    )
    ensure_valid(alignment)

    code_provenance = git_state(ROOT)
    libs = library_versions()
    provenance = {
        "data": data_provenance,
        "experimental_freeze": freeze_report,
        "code": code_provenance,
        "libraries": libs,
    }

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

    retrievers = [
        ("bm25", bm25, {}),
        ("dense", dense, {"model": dict(encoder.info)}),
        ("hybrid", hybrid, {"model": dict(encoder.info)}),
    ]

    all_agg_rows: list[dict[str, object]] = []
    all_paired_rows: list[dict[str, object]] = []
    run_records: dict[str, dict[str, object]] = {}

    for slug, retriever, extra in retrievers:
        t0 = time.perf_counter()
        result = execute_retrieval_run(
            retriever=retriever,
            documents=documents,
            specs=specs,
            qrels=qrels,
            alignment=alignment,
            runs_dir=args.runs_dir,
            label="variantes_v2_preliminar",
            kind="avaliacao_preliminar_variantes_v2",
            evaluation_arm=EVALUATION_ARM,
            query_selection={
                "freeze_id": freeze_report["freeze_id"],
                "n_needs": 50,
                "variants": list(VARIANT_ORDER),
                "n_formulations_total": len(specs),
                "qrels_policy": "qrels G3 fixos (QRELS_PRINCIPAL_ID = ID_NECESSIDADE_G3)",
                "human_validation_pending": 0,
            },
            clean_corpus_sha256=fingerprint,
            provenance=provenance,
            depth=args.depth,
            extra_config={
                **extra,
                "preliminary_scope": (
                    "Caminho B (TCC I): médias, deltas pareados contra ORIGINAL_G3, "
                    "Judged@10 e Overlap@10. Bootstrap (10.000 reamostragens, IC 95%), "
                    "avaliação cruzada G2/G3 (Braço C) e análise condensada ficam para o TCC II."
                ),
            },
        )
        anchor_check = _verify_g3_anchor_matches_originals(
            method_slug=slug,
            rankings=result.rankings,
            results_dir=args.results_dir,
            runs_dir=args.runs_dir,
        )
        agg_rows, paired_rows = compute_paired_preliminary_summary(
            run_id=result.run_id,
            method=retriever.method,
            evaluations=result.evaluations,
            rankings=result.rankings,
            manifest_by_query_id=manifest_by_qid,
        )
        all_agg_rows.extend(agg_rows)
        all_paired_rows.extend(paired_rows)

        manifest_data = json.loads(
            (result.directory / "run_manifest.json").read_text(encoding="utf-8")
        )
        run_records[retriever.method] = {
            "run_id": result.run_id,
            "started_at_utc": manifest_data["started_at_utc"],
            "finished_at_utc": manifest_data["finished_at_utc"],
            "duration_seconds": round(time.perf_counter() - t0, 3),
            "anchor_g3_verification": anchor_check,
            "diagnostics_summary": result.diagnostics_summary,
            "run_directory_artifacts": manifest_data["artifacts"],
        }
        print(
            f"[{retriever.method}] run={result.run_id} ({time.perf_counter() - t0:.1f}s) "
            f"anchor_check={anchor_check['exact_rank_key_match']}"
        )
        for row in agg_rows:
            print(
                f"  {row['variant']:18s} nDCG@10={row['nDCG@10_mean']:.4f} "
                f"(Δ={row['delta_nDCG@10_mean']:+.4f})  "
                f"R@10={row['Recall@10_mean']:.4f} (Δ={row['delta_Recall@10_mean']:+.4f})  "
                f"MRR@10={row['MRR@10_mean']:.4f} (Δ={row['delta_MRR@10_mean']:+.4f})  "
                f"Judged@10={row['Judged@10_mean']:.4f}  "
                f"Overlap@10={row['overlap@10_vs_G3_mean']:.4f}"
            )

    if not args.no_write_summary:
        _write_csv(
            args.results_dir / "variantes_v2_preliminar_agregado.csv",
            list(PRELIMINARY_AGGREGATE_FIELDS),
            all_agg_rows,
        )
        _write_csv(
            args.results_dir / "variantes_v2_preliminar_deltas_por_necessidade.csv",
            list(PAIRED_NEED_FIELDS),
            all_paired_rows,
        )
        summary_payload = {
            "kind": "avaliacao_preliminar_variantes_v2",
            "evaluation_arm": EVALUATION_ARM,
            "freeze": freeze_report,
            "dataset": {
                "name": data_provenance["dataset"],
                "resolved_revision": data_provenance["resolved_revision"],
                "all_match_manifest": data_provenance["all_match_manifest"],
                "documents_indexed": len(documents),
                "clean_corpus_sha256": fingerprint,
            },
            "runs": run_records,
            "preliminary_aggregates": all_agg_rows,
            "code": code_provenance,
            "libraries": libs,
            "pending_for_tcc2": [
                "Bootstrap pareado (10.000 reamostragens, IC 95% percentil, semente 42).",
                "Avaliação cruzada G2/G3 (Braço C: matriz 2x2 nos 46 pares oficiais aceitos e no subconjunto concordante de 37).",
                "Análise condensada restrita aos documentos julgados para controle de cobertura (Judged@10).",
                "Gráficos comparativos definitivos e discussão científica aprofundada.",
            ],
            "total_duration_seconds": round(time.perf_counter() - started, 3),
        }
        (args.results_dir / "variantes_v2_preliminar_resumo.json").write_text(
            json.dumps(summary_payload, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
    print(f"Concluído em {time.perf_counter() - started:.1f}s")


if __name__ == "__main__":
    main()
