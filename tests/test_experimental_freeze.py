from __future__ import annotations

import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from robustez_recuperacao.experimental_freeze import (  # noqa: E402
    _resolve_registered_path,
    validate_experimental_freeze,
)


SPEC = ROOT / "data" / "manifests" / "conjunto-experimental-v1.json"
RAW_FILES = [ROOT / "data" / "raw" / name for name in ("doc.csv", "query.csv", "qrel.csv")]


class RegisteredPathTest(unittest.TestCase):
    def test_rejects_path_outside_repository(self) -> None:
        with self.assertRaises(ValueError):
            _resolve_registered_path(ROOT, "../fora.csv")

    def test_accepts_repository_relative_path(self) -> None:
        resolved = _resolve_registered_path(
            ROOT, "data/manifests/conjunto-experimental-v1.json"
        )
        self.assertEqual(resolved, SPEC.resolve())


class FrozenSetIntegrationTest(unittest.TestCase):
    @unittest.skipUnless(
        SPEC.exists() and all(path.exists() for path in RAW_FILES),
        "snapshot ou CSVs brutos do JurisTCU ausentes",
    )
    def test_frozen_v1_is_internally_consistent(self) -> None:
        report = validate_experimental_freeze(ROOT, SPEC)
        self.assertEqual(report["status"], "ok")
        self.assertEqual(report["freeze_id"], "juristcu-reformulacoes-v1")
        self.assertEqual(report["dataset"]["documents"], 16045)
        self.assertEqual(report["queries"]["rows"], 200)
        self.assertEqual(report["queries"]["human_validation_pending"], 100)
        self.assertFalse(report["comparison_ready"])


if __name__ == "__main__":
    unittest.main()
