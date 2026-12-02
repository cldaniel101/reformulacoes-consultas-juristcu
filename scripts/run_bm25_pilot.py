"""Piloto técnico BM25: ranking top-100, top-10 e avaliação básica com registro automático.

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
from robustez_recuperacao.qrels import (  # noqa: E402
    build_original_specs,
    ensure_valid,
    load_qrels,
    read_queries,
    select_pilot_ids,
    validate_alignment,
)
from robustez_recuperacao.retrieval_run import execute_retrieval_run  # noqa: E402
from robustez_recuperacao.run_registry import (  # noqa: E402
    git_state,
    library_versions,
    verify_data_files,
)

EVALUATION_ARM = "A_DESCRITIVA"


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
    result = execute_retrieval_run(
        retriever=retriever,
        documents=documents,
        specs=specs,
        qrels=qrels,
        alignment=alignment,
        runs_dir=args.runs_dir,
        label=args.label,
        kind="piloto_tecnico_nao_cientifico",
        evaluation_arm=EVALUATION_ARM,
        query_selection={
            "rule": "os menores IDs de cada grupo em ordem numérica (determinística, independente de qrels e resultados)",
            "queries_per_group": args.queries_per_group,
            "query_ids": pilot_ids,
            "variants_executed": ["ORIGINAL"],
        },
        clean_corpus_sha256=fingerprint,
        provenance={
            "data": data_provenance,
            "code": git_state(ROOT),
            "libraries": library_versions(),
        },
        depth=args.depth,
        extra_config={
            "default_parameters": {
                "k1": DEFAULT_K1,
                "b": DEFAULT_B,
                "epsilon": DEFAULT_EPSILON,
            }
        },
    )

    print(f"Execução: {result.run_id}")
    print(f"Diretório: {result.directory}")
    print(f"Documentos indexados: {len(documents)}  consultas: {len(specs)}")
    print(f"Alinhamento de IDs válido: {alignment['validation_passed']}")
    for warning in alignment["warnings"]:
        print(f"Aviso: {warning}")
    print(f"Tempo total: {time.perf_counter() - started:.1f}s")


if __name__ == "__main__":
    main()
