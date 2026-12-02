"""Confere a integridade do conjunto experimental congelado e versionado."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from robustez_recuperacao.experimental_freeze import (  # noqa: E402
    FreezeValidationError,
    validate_experimental_freeze,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Verifica hashes, contagens e alinhamentos do snapshot experimental. "
            "O comando é somente leitura."
        )
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="executa a verificação integral do snapshot",
    )
    parser.add_argument(
        "--spec",
        type=Path,
        default=ROOT / "data" / "manifests" / "conjunto-experimental-v1.json",
        help="especificação JSON a verificar",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if not args.check:
        raise SystemExit("Use --check; snapshots congelados não são sobrescritos.")
    try:
        report = validate_experimental_freeze(ROOT, args.spec)
    except FreezeValidationError as exc:
        print(
            json.dumps(
                {"status": "erro", "errors": exc.errors},
                ensure_ascii=False,
                indent=2,
            )
        )
        raise SystemExit(1) from exc
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
