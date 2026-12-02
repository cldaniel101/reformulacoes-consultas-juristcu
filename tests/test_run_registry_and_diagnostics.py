from __future__ import annotations

import csv
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from robustez_recuperacao.bm25_retriever import RankedDocument  # noqa: E402
from robustez_recuperacao.corpus import Document  # noqa: E402
from robustez_recuperacao.diagnostics import (  # noqa: E402
    content_tie_rows,
    duplicate_group_rows,
    score_tie_counts,
)
from robustez_recuperacao.run_registry import (  # noqa: E402
    RunRecorder,
    library_versions,
    sha256_file,
    verify_data_files,
)


class RunRecorderTest(unittest.TestCase):
    def _recorder(self, root: Path) -> RunRecorder:
        return RunRecorder(
            root, method="BM25", label="teste", config={"k1": 1.2}, provenance={"x": 1}
        )

    def test_successful_run_writes_config_provenance_and_manifest(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            with self._recorder(Path(tmp)) as recorder:
                recorder.write_csv("a.csv", ["x", "y"], [{"x": 1, "y": None}])
                recorder.write_json("b.json", {"ação": 1})
                directory = recorder.directory
            manifest = json.loads((directory / "run_manifest.json").read_text("utf-8"))
            self.assertEqual(manifest["status"], "completed")
            self.assertEqual(manifest["run_id"], recorder.run_id)
            self.assertEqual(
                set(manifest["artifacts"]),
                {"config.json", "provenance.json", "a.csv", "b.json"},
            )
            for name, info in manifest["artifacts"].items():
                self.assertEqual(info["sha256"], sha256_file(directory / name))
            self.assertEqual(
                json.loads((directory / "config.json").read_text("utf-8"))["k1"], 1.2
            )
            with (directory / "a.csv").open(encoding="utf-8", newline="") as source:
                self.assertEqual(list(csv.DictReader(source)), [{"x": "1", "y": ""}])

    def test_failed_run_is_marked_as_failed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            recorder = self._recorder(Path(tmp))
            with self.assertRaises(RuntimeError):
                with recorder:
                    raise RuntimeError("falha simulada")
            manifest = json.loads(
                (recorder.directory / "run_manifest.json").read_text("utf-8")
            )
            self.assertEqual(manifest["status"], "failed")
            self.assertIn("falha simulada", manifest["error"])

    def test_run_ids_are_unique_and_directories_are_not_reused(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ids = set()
            for _ in range(5):
                with self._recorder(Path(tmp)) as recorder:
                    ids.add(recorder.run_id)
            self.assertEqual(len(ids), 5)
            self.assertEqual(len(list(Path(tmp).iterdir())), 5)


class ProvenanceTest(unittest.TestCase):
    def test_verify_data_files_compares_with_manifest(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            manifest = {"dataset": "d", "resolved_revision": "r", "files": {}}
            for name, content in (("doc.csv", b"a"), ("query.csv", b"b"), ("qrel.csv", b"c")):
                (root / name).write_bytes(content)
                manifest["files"][name] = {"sha256": sha256_file(root / name)}
            (root / "juristcu-manifest.json").write_text(json.dumps(manifest), "utf-8")
            self.assertTrue(verify_data_files(root)["all_match_manifest"])
            (root / "doc.csv").write_bytes(b"alterado")
            self.assertFalse(verify_data_files(root)["all_match_manifest"])

    def test_library_versions_reports_missing_as_none(self) -> None:
        versions = library_versions(["pacote-que-nao-existe-xyz"])
        self.assertIsNone(versions["pacote-que-nao-existe-xyz"])


class DiagnosticsTest(unittest.TestCase):
    docs = [Document("1", "igual"), Document("2", "igual"), Document("3", "outro")]

    def test_duplicate_group_rows(self) -> None:
        rows = duplicate_group_rows(self.docs)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["keys"], "1 2")
        self.assertEqual(rows[0]["n_documents"], 2)

    def test_content_ties_report_positions_and_top10(self) -> None:
        ranking = [RankedDocument(1, "1", 2.0), RankedDocument(2, "2", 2.0), RankedDocument(3, "3", 1.0)]
        rows = content_tie_rows({"q": ranking}, self.docs)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["keys"], "1 2")
        self.assertEqual(rows[0]["ranks"], "1 2")
        self.assertTrue(rows[0]["reaches_top10"])
        single = content_tie_rows({"q": ranking[:1] + ranking[2:]}, self.docs)
        self.assertEqual(single, [])

    def test_score_ties(self) -> None:
        ranking = [RankedDocument(i, str(i), 5.0 if i <= 11 else 1.0) for i in range(1, 13)]
        row = score_tie_counts({"q": ranking})[0]
        self.assertEqual(row["adjacent_score_ties_top10"], 9)
        self.assertEqual(row["adjacent_score_ties_top100"], 10 + 0)
        self.assertTrue(row["tie_at_top10_boundary"])


if __name__ == "__main__":
    unittest.main()
