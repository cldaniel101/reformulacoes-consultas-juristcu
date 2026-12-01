"""Gera e atualiza a planilha de revisão semântica dos pares G2/G3."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPOSITORY_ROOT / "src"))

from robustez_recuperacao.query_pairing import (  # noqa: E402
    attach_qrel_audit,
    build_candidate_pairs,
    merge_existing_reviews,
    read_existing_review,
    read_qrels,
    read_queries,
    render_review_markdown,
    write_review_csv,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Prepara os 50 pares candidatos G2/G3 para revisão humana."
    )
    parser.add_argument(
        "--query-file",
        type=Path,
        default=REPOSITORY_ROOT / "data" / "raw" / "query.csv",
    )
    parser.add_argument(
        "--qrel-file",
        type=Path,
        default=REPOSITORY_ROOT / "data" / "raw" / "qrel.csv",
    )
    parser.add_argument(
        "--review-file",
        type=Path,
        default=REPOSITORY_ROOT / "docs" / "pareamento-g2-g3-revisao.csv",
    )
    parser.add_argument(
        "--manifest",
        type=Path,
        default=REPOSITORY_ROOT / "data" / "raw" / "juristcu-manifest.json",
    )
    parser.add_argument(
        "--csv-output",
        type=Path,
        default=(
            REPOSITORY_ROOT / "data" / "processed" / "g2_g3_pairs_review.csv"
        ),
    )
    parser.add_argument(
        "--markdown-output",
        type=Path,
        default=REPOSITORY_ROOT / "docs" / "pareamento-g2-g3.md",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    try:
        queries = read_queries(args.query_file)
        pairs = build_candidate_pairs(queries)
        pairs = merge_existing_reviews(pairs, read_existing_review(args.review_file))
        pairs = attach_qrel_audit(pairs, read_qrels(args.qrel_file))
        manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
        revision = manifest.get("resolved_revision", "não registrada")

        write_review_csv(args.csv_output, pairs)
        args.markdown_output.parent.mkdir(parents=True, exist_ok=True)
        args.markdown_output.write_text(
            render_review_markdown(pairs, revision), encoding="utf-8"
        )
        print(f"{len(pairs)} pares gravados em {args.csv_output.resolve()}")
        print(f"Tabela Markdown gravada em {args.markdown_output.resolve()}")
        return 0
    except (OSError, ValueError, json.JSONDecodeError) as error:
        print(f"Erro: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
