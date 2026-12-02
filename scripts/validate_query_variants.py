"""Valida o artefato versionado de variantes sem modificar os dados brutos."""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from robustez_recuperacao.query_variants import validate_variant_rows  # noqa: E402


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as source:
        return list(csv.DictReader(source))


def main() -> None:
    queries = _read_csv(ROOT / "data" / "raw" / "query.csv")
    variants = _read_csv(
        ROOT / "data" / "validation" / "variantes-coloquiais-ruido-validacao-assistida.csv"
    )
    summary = validate_variant_rows(variants, queries)
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
