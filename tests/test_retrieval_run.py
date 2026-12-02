from __future__ import annotations

import csv
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from robustez_recuperacao.bm25_retriever import BM25Retriever, RankedDocument  # noqa: E402
from robustez_recuperacao.corpus import Document, corpus_fingerprint  # noqa: E402
from robustez_recuperacao.evaluation import (  # noqa: E402
    extract_top_k,
    judgment_status,
)
from robustez_recuperacao.qrels import (  # noqa: E402
    build_original_specs,
    read_queries,
    select_group_ids,
    validate_alignment,
    verify_g3_against_manifest,
)
from robustez_recuperacao.retrieval_run import execute_retrieval_run  # noqa: E402
from robustez_recuperacao.run_registry import code_hashes  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
MANIFEST_CSV = ROOT / "data" / "manifests" / "manifesto-consultas-experimentais-v1.csv"


class TopKAndJudgmentStatusTest(unittest.TestCase):
    def test_extract_top_k_preserves_prefix_and_short_lists(self) -> None:
        rankings = {
            "q1": [RankedDocument(i, f"d{i}", 100.0 - i) for i in range(1, 25)],
            "q2": [RankedDocument(1, "d1", 2.0)],
            "q3": [],
        }
        top10 = extract_top_k(rankings, k=10)
        self.assertEqual([item.key for item in top10["q1"]], [f"d{i}" for i in range(1, 11)])
        self.assertEqual([item.rank for item in top10["q1"]], list(range(1, 11)))
        self.assertEqual(len(top10["q2"]), 1)
        self.assertEqual(top10["q3"], [])
        with self.assertRaises(ValueError):
            extract_top_k(rankings, k=0)

    def test_judgment_status_distinguishes_unjudged_from_irrelevant(self) -> None:
        self.assertEqual(judgment_status(None), "NAO_JULGADO")
        self.assertEqual(judgment_status(0), "JULGADO_IRRELEVANTE")
        self.assertEqual(judgment_status(1), "JULGADO_RELEVANTE")
        self.assertEqual(judgment_status(3), "JULGADO_RELEVANTE")
        self.assertEqual(judgment_status(1, threshold=2), "JULGADO_IRRELEVANTE")
        self.assertEqual(judgment_status(2, threshold=2), "JULGADO_RELEVANTE")


class GroupSelectionAndManifestTest(unittest.TestCase):
    def test_select_group_ids_orders_each_group_numerically(self) -> None:
        queries = [
            {"ID": "102", "TEXT": "t", "SOURCE": "LLM"},
            {"ID": "101", "TEXT": "t", "SOURCE": "LLM"},
            {"ID": "2", "TEXT": "t", "SOURCE": "search log"},
            {"ID": "1", "TEXT": "t", "SOURCE": "search log"},
            {"ID": "51", "TEXT": "t", "SOURCE": "expression from LLM question"},
        ]
        self.assertEqual(select_group_ids(queries, ["G3"]), ["101", "102"])
        self.assertEqual(
            select_group_ids(queries, ["G1", "G2", "G3"]),
            ["1", "2", "51", "101", "102"],
        )
        with self.assertRaises(ValueError):
            select_group_ids(queries, [])
        with self.assertRaises(ValueError):
            select_group_ids(queries, ["G4"])

    @unittest.skipUnless(
        (RAW / "query.csv").exists() and MANIFEST_CSV.exists(),
        "query.csv ou manifesto experimental ausentes",
    )
    def test_real_manifest_original_g3_matches_query_csv(self) -> None:
        queries = read_queries(RAW / "query.csv")
        report = verify_g3_against_manifest(queries, MANIFEST_CSV)
        self.assertTrue(report["matches_query_csv"], report["errors"])
        self.assertEqual(report["original_g3_rows"], 50)
        self.assertEqual(report["freeze_ids"], ["juristcu-reformulacoes-v1"])

    def test_verify_g3_detects_text_divergence(self) -> None:
        queries = [
            {"ID": str(i), "TEXT": f"pergunta {i}?", "SOURCE": "LLM"}
            for i in range(101, 151)
        ]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "manifest.csv"
            with path.open("w", encoding="utf-8", newline="") as target:
                writer = csv.writer(target)
                writer.writerow(
                    [
                        "FREEZE_ID",
                        "ID_NECESSIDADE_G3",
                        "TIPO_VARIANTE",
                        "ID_VARIANTE",
                        "TEXTO",
                        "ID_CONSULTA_OFICIAL",
                        "QRELS_PRINCIPAL_ID",
                    ]
                )
                for i in range(101, 151):
                    texto = "alterado" if i == 101 else f"pergunta {i}?"
                    writer.writerow(
                        ["v1", str(i), "ORIGINAL_G3", str(i), texto, str(i), str(i)]
                    )
            report = verify_g3_against_manifest(queries, path)
            self.assertFalse(report["matches_query_csv"])
            self.assertTrue(any("101" in err for err in report["errors"]))


class ExecuteRetrievalRunTest(unittest.TestCase):
    def test_writes_top100_and_top10_and_consistent_metrics(self) -> None:
        documents = [
            Document(str(i), f"licitação concessão pública documento {i}")
            for i in range(1, 20)
        ]
        queries = [
            {"ID": str(i), "TEXT": "licitação concessão", "SOURCE": "search log"}
            for i in range(1, 51)
        ] + [
            {
                "ID": str(i),
                "TEXT": "licitação concessão",
                "SOURCE": "expression from LLM question",
            }
            for i in range(51, 101)
        ] + [
            {"ID": str(i), "TEXT": "licitação concessão?", "SOURCE": "LLM"}
            for i in range(101, 151)
        ]
        qrels = {str(i): {"1": 3, "2": 0, "15": 2} for i in range(1, 151)}
        specs = build_original_specs(queries, {"1", "101"})
        alignment = validate_alignment(
            corpus_keys=[d.key for d in documents],
            queries=queries,
            qrels=qrels,
            specs=specs,
        )
        retriever = BM25Retriever(documents)

        with tempfile.TemporaryDirectory() as tmp:
            result = execute_retrieval_run(
                retriever=retriever,
                documents=documents,
                specs=specs,
                qrels=qrels,
                alignment=alignment,
                runs_dir=Path(tmp),
                label="teste",
                kind="teste",
                evaluation_arm="A_DESCRITIVA",
                query_selection={"query_ids": ["1", "101"]},
                clean_corpus_sha256=corpus_fingerprint(documents),
                provenance={"code": {"hashes": code_hashes(ROOT)}},
                depth=15,
            )
            manifest = json.loads(
                (result.directory / "run_manifest.json").read_text(encoding="utf-8")
            )
            self.assertEqual(manifest["status"], "completed")
            self.assertIn("ranking.csv", manifest["artifacts"])
            self.assertIn("ranking_top10.csv", manifest["artifacts"])
            self.assertIn("diagnostics_summary.json", manifest["artifacts"])

            with (result.directory / "ranking.csv").open(encoding="utf-8") as f:
                full_rows = list(csv.DictReader(f))
            with (result.directory / "ranking_top10.csv").open(encoding="utf-8") as f:
                top10_rows = list(csv.DictReader(f))

            self.assertEqual(len(full_rows), 30)  # 2 queries * 15 docs
            self.assertEqual(len(top10_rows), 20)  # 2 queries * 10 docs
            for qid in ("1", "101"):
                q_full = [r for r in full_rows if r["query_id"] == qid][:10]
                q_top10 = [r for r in top10_rows if r["query_id"] == qid]
                self.assertEqual(q_full, q_top10)
            statuses = {r["judgment_status"] for r in top10_rows}
            self.assertTrue(
                statuses <= {"NAO_JULGADO", "JULGADO_IRRELEVANTE", "JULGADO_RELEVANTE"}
            )
            self.assertIn("NAO_JULGADO", statuses)


if __name__ == "__main__":
    unittest.main()
