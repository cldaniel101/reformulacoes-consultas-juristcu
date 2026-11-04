from __future__ import annotations

import sys
import unittest
from pathlib import Path


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from robustez_recuperacao.dataset_audit import audit_candidate_query_pairs, audit_rows


class AuditRowsTest(unittest.TestCase):
    def test_accepts_aligned_unique_ids(self) -> None:
        report = audit_rows(
            documents=[{"KEY": "d1"}],
            queries=[{"ID": "q1", "SOURCE": "test"}],
            qrels=[{"QUERY_ID": "q1", "DOC_ID": "d1", "SCORE": "2"}],
        )

        self.assertTrue(report["validation_passed"])
        self.assertEqual(report["qrels"]["missing_doc_ids"], [])
        self.assertEqual(report["qrels"]["missing_query_ids"], [])

    def test_rejects_duplicate_pair_and_unknown_ids(self) -> None:
        report = audit_rows(
            documents=[{"KEY": "d1"}],
            queries=[{"ID": "q1", "SOURCE": "test"}],
            qrels=[
                {"QUERY_ID": "q2", "DOC_ID": "d2", "SCORE": "1"},
                {"QUERY_ID": "q2", "DOC_ID": "d2", "SCORE": "1"},
            ],
        )

        self.assertFalse(report["validation_passed"])
        self.assertEqual(report["qrels"]["missing_query_ids"], ["q2"])
        self.assertEqual(report["qrels"]["missing_doc_ids"], ["d2"])
        self.assertEqual(report["qrels"]["duplicate_query_doc_pairs"], ["q2/d2"])

    def test_rejects_non_integer_score(self) -> None:
        report = audit_rows(
            documents=[{"KEY": "d1"}],
            queries=[{"ID": "q1", "SOURCE": "test"}],
            qrels=[{"QUERY_ID": "q1", "DOC_ID": "d1", "SCORE": "relevante"}],
        )

        self.assertFalse(report["validation_passed"])
        self.assertEqual(report["qrels"]["invalid_scores"], ["relevante"])

    def test_candidate_pairs_compare_documents_without_asserting_equivalence(self) -> None:
        report = audit_candidate_query_pairs(
            qrels=[
                {"QUERY_ID": "1", "DOC_ID": "d1", "SCORE": "2"},
                {"QUERY_ID": "1", "DOC_ID": "d2", "SCORE": "1"},
                {"QUERY_ID": "2", "DOC_ID": "d2", "SCORE": "1"},
                {"QUERY_ID": "2", "DOC_ID": "d3", "SCORE": "2"},
            ],
            first_ids=[1],
            offset=1,
        )

        self.assertEqual(report["pair_count"], 1)
        self.assertEqual(report["same_judged_document_set_count"], 0)
        self.assertEqual(report["judged_document_intersection"]["mean"], 1.0)


if __name__ == "__main__":
    unittest.main()
