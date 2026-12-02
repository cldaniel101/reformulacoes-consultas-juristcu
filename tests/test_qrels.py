from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from robustez_recuperacao.corpus import load_corpus  # noqa: E402
from robustez_recuperacao.qrels import (  # noqa: E402
    QuerySpec,
    build_original_specs,
    ensure_valid,
    group_of,
    load_qrels,
    read_queries,
    select_pilot_ids,
    validate_alignment,
)

RAW = Path(__file__).resolve().parents[1] / "data" / "raw"
SOURCES = {"G1": "search log", "G2": "expression from LLM question", "G3": "LLM"}


def _queries() -> list[dict[str, str]]:
    rows = []
    for query_id in list(range(1, 51)) + list(range(51, 101)) + list(range(101, 151)):
        rows.append(
            {
                "ID": str(query_id),
                "TEXT": f"consulta {query_id}",
                "SOURCE": SOURCES[group_of(str(query_id))],
            }
        )
    return rows


def _qrels() -> dict[str, dict[str, int]]:
    return {str(i): {"d1": 3, "d2": 0, "d3": 1} for i in range(1, 151)}


def _validate(**overrides):
    queries = overrides.pop("queries", _queries())
    qrels = overrides.pop("qrels", _qrels())
    corpus_keys = overrides.pop("corpus_keys", ["d1", "d2", "d3", "d4"])
    specs = overrides.pop("specs", build_original_specs(queries, {"1", "51", "101"}))
    return validate_alignment(
        corpus_keys=corpus_keys, queries=queries, qrels=qrels, specs=specs
    )


class GroupTest(unittest.TestCase):
    def test_group_ranges(self) -> None:
        self.assertEqual(
            [group_of(i) for i in ("1", "50", "51", "100", "101", "150")],
            ["G1", "G1", "G2", "G2", "G3", "G3"],
        )
        for invalid in ("0", "151", "x"):
            with self.assertRaises(ValueError):
                group_of(invalid)

    def test_pilot_selection_is_deterministic_and_balanced(self) -> None:
        ids = select_pilot_ids(_queries(), 3)
        self.assertEqual(ids, ["1", "2", "3", "51", "52", "53", "101", "102", "103"])
        self.assertEqual(ids, select_pilot_ids(list(reversed(_queries())), 3))


class AlignmentTest(unittest.TestCase):
    def test_consistent_inputs_pass(self) -> None:
        report = _validate()
        self.assertTrue(report["validation_passed"], report["errors"])
        ensure_valid(report)
        self.assertEqual(report["qrels_rows"], 450)

    def test_qrel_doc_missing_from_corpus_fails(self) -> None:
        qrels = _qrels()
        qrels["1"]["fantasma"] = 2
        report = _validate(qrels=qrels)
        self.assertFalse(report["validation_passed"])
        self.assertEqual(report["qrels_docs_missing_from_corpus"], ["fantasma"])
        with self.assertRaises(ValueError):
            ensure_valid(report)

    def test_ids_are_compared_exactly_not_after_strip_or_numeric_cast(self) -> None:
        qrels = _qrels()
        qrels["1"]["d1 "] = 1
        report = _validate(qrels=qrels)
        self.assertFalse(report["validation_passed"])
        self.assertTrue(any("strip()" in e for e in report["errors"]))
        qrels = _qrels()
        qrels["2"]["0d1"] = 1
        self.assertFalse(_validate(qrels=qrels)["validation_passed"])

    def test_qrel_query_missing_from_query_csv_fails(self) -> None:
        qrels = _qrels()
        qrels["999"] = {"d1": 1}
        self.assertFalse(_validate(qrels=qrels)["validation_passed"])

    def test_query_without_qrels_fails(self) -> None:
        qrels = _qrels()
        del qrels["150"]
        report = _validate(qrels=qrels)
        self.assertEqual(report["queries_without_qrels"], ["150"])
        self.assertFalse(report["validation_passed"])

    def test_invalid_score_fails(self) -> None:
        qrels = _qrels()
        qrels["1"]["d4"] = 4
        self.assertFalse(_validate(qrels=qrels)["validation_passed"])

    def test_source_must_agree_with_id_range(self) -> None:
        queries = _queries()
        queries[0]["SOURCE"] = "LLM"
        self.assertFalse(_validate(queries=queries)["validation_passed"])

    def test_duplicate_query_ids_fail(self) -> None:
        queries = _queries() + [dict(_queries()[0])]
        self.assertFalse(_validate(queries=queries)["validation_passed"])

    def test_spec_pointing_to_missing_qrels_fails(self) -> None:
        spec = QuerySpec("101_COLOQUIAL", "texto", "999", "G3", "COLOQUIAL")
        self.assertFalse(_validate(specs=[spec])["validation_passed"])

    def test_variant_spec_may_reference_g3_qrels(self) -> None:
        spec = QuerySpec("G3_101_COLOQUIAL_DERIVADA", "texto", "101", "G3", "COLOQUIAL")
        self.assertTrue(_validate(specs=[spec])["validation_passed"])

    def test_original_spec_must_use_its_own_qrels(self) -> None:
        spec = QuerySpec("1", "consulta 1", "101", "G1")
        self.assertFalse(_validate(specs=[spec])["validation_passed"])

    def test_query_without_positive_is_reported_as_warning(self) -> None:
        qrels = _qrels()
        qrels["1"] = {"d1": 0, "d2": 0}
        report = _validate(qrels=qrels)
        self.assertTrue(report["validation_passed"])
        self.assertEqual(report["specs_without_positive_score_ge_1"], ["1"])
        self.assertTrue(report["warnings"])

    def test_scores_below_two_are_reported_for_secondary_metrics(self) -> None:
        qrels = _qrels()
        qrels["51"] = {"d1": 1, "d2": 0}
        report = _validate(qrels=qrels)
        self.assertEqual(report["specs_without_positive_score_ge_1"], [])
        self.assertEqual(report["specs_without_positive_score_ge_2"], ["51"])


class LoadQrelsTest(unittest.TestCase):
    def test_load_and_reject_repeated_pairs_or_bad_scores(self) -> None:
        header = "QUERY_ID,DOC_ID,SCORE,ENGINE,RANK\n"
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "qrel.csv"
            path.write_text(header + "1,a,3,x,1\n1,b,0,x,2\n", encoding="utf-8")
            self.assertEqual(load_qrels(path), {"1": {"a": 3, "b": 0}})
            path.write_text(header + "1,a,3,x,1\n1,a,2,x,2\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                load_qrels(path)
            path.write_text(header + "1,a,tres,x,1\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                load_qrels(path)


@unittest.skipUnless(
    all((RAW / name).exists() for name in ("doc.csv", "query.csv", "qrel.csv")),
    "CSVs do JurisTCU ausentes em data/raw/",
)
class RealDataAlignmentTest(unittest.TestCase):
    """Alinhamento DOC_ID/KEY e QUERY_ID/ID nos arquivos reais (somente leitura)."""

    def test_real_ids_align_exactly(self) -> None:
        documents = load_corpus(RAW / "doc.csv")
        queries = read_queries(RAW / "query.csv")
        qrels = load_qrels(RAW / "qrel.csv")
        specs = build_original_specs(queries)
        report = validate_alignment(
            corpus_keys=[d.key for d in documents],
            queries=queries,
            qrels=qrels,
            specs=specs,
        )
        self.assertTrue(report["validation_passed"], report["errors"])
        self.assertEqual(len(documents), 16045)
        self.assertEqual(len(specs), 150)
        self.assertEqual(report["qrels_rows"], 2250)
        self.assertEqual(report["judgments_per_query"], {"minimum": 15, "maximum": 15})
        self.assertEqual(report["specs_without_positive_score_ge_1"], [])
        self.assertEqual(report["specs_without_positive_score_ge_2"], [])


if __name__ == "__main__":
    unittest.main()
