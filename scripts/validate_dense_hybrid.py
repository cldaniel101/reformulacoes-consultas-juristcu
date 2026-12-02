"""Valida os retrievers Dense e Hybrid, seus rankings e a compatibilidade com a avaliação.

Executa verificações independentes sobre as execuções oficiais de BM25, Dense e
Hybrid nas 150 consultas originais, grava um relatório JSON verificável em
`results/validacao_dense_hybrid_resumo.json` (sem textos do corpus) e sai com
código 0 somente se todas as verificações passarem.

Uso:
    .venv\\Scripts\\python scripts\\validate_dense_hybrid.py
    .venv\\Scripts\\python scripts\\validate_dense_hybrid.py --skip-dense-live
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from robustez_recuperacao.validation_dense_hybrid import run_full_validation  # noqa: E402


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--output-json",
        type=Path,
        default=ROOT / "results" / "validacao_dense_hybrid_resumo.json",
        help="Caminho do relatório JSON verificável de saída.",
    )
    parser.add_argument(
        "--no-write",
        action="store_true",
        help="Não gravar o JSON de saída em disco.",
    )
    parser.add_argument(
        "--skip-dense-live",
        action="store_true",
        help="Pula o recálculo ao vivo das 150 consultas com o modelo E5.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    started = time.perf_counter()

    report = run_full_validation(
        root=ROOT,
        verify_dense_live=not args.skip_dense_live,
        local_files_only=True,
    )
    report["duration_seconds"] = round(time.perf_counter() - started, 3)

    if not args.no_write:
        args.output_json.parent.mkdir(parents=True, exist_ok=True)
        args.output_json.write_text(
            json.dumps(report, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )

    print(f"Validação global aprovada: {report['validation_passed']}")
    print(f"Runs validadas: {report['runs_validated']}")
    print(f"Paridade (corpus + embeddings): {report['parity']['passed']}")
    for method, check in report["artifact_integrity"].items():
        print(
            f"  Integridade de artefatos [{method}]: passed={check['passed']} "
            f"({check['artifacts_checked']} arquivos)"
        )
    for method, check in report["ranking_validation"].items():
        print(
            f"  Rankings [{method}]: passed={check['passed']} "
            f"(top100={check['rows_top100']}, top10={check['rows_top10']}, "
            f"score=[{check['score_min']:.6f}, {check['score_max']:.6f}])"
        )
    for method, check in report["evaluation_compatibility"].items():
        print(
            f"  Avaliação [{method}]: passed={check['passed']} "
            f"({check['per_query_values_checked']} valores, "
            f"max_diff_ref={check['max_abs_diff_vs_pure_python_reference']:.2e}, "
            f"max_diff_top10={check['max_abs_diff_top100_vs_top10']:.2e})"
        )
    dense_re = report["independent_recalculation"]["Dense"]
    hybrid_re = report["independent_recalculation"]["Hybrid_RRF"]
    print(
        f"  Recálculo Dense: passed={dense_re['passed']} "
        f"(queries={dense_re.get('queries_exact_rank_key_match', 'skipped')}, "
        f"max_diff={dense_re.get('max_abs_score_diff', 'skipped')})"
    )
    print(
        f"  Recálculo Hybrid RRF: passed={hybrid_re['passed']} "
        f"(exact={hybrid_re['queries_exact_match']}/{hybrid_re['queries_checked']}, "
        f"naive_float_diffs={hybrid_re['queries_where_naive_float64_would_differ_in_top100']})"
    )
    print(f"Tempo total: {report['duration_seconds']:.1f}s")

    if not report["validation_passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
