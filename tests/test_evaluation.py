from __future__ import annotations

import math
import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import ir_measures  # noqa: E402
from ir_measures import Judged, ScoredDoc  # noqa: E402

from robustez_recuperacao.bm25_retriever import RankedDocument  # noqa: E402
from robustez_recuperacao.evaluation import (  # noqa: E402
    aggregate,
    evaluate_run,
    judged_at_k,
    overlap_at_k,
    validate_rankings,
)
from robustez_recuperacao.qrels import QuerySpec  # noqa: E402

GAIN = {0: 0, 1: 1, 2: 3, 3: 7}


def ranking(*keys: str, score: float = 1.0) -> list[RankedDocument]:
    return [RankedDocument(i, key, score - i * 0.001) for i, key in enumerate(keys, 1)]


def ref_metrics(keys: list[str], judgments: dict[str, int], k: int = 10) -> dict[str, float]:
    """Referência independente (Python puro) das métricas do protocolo."""
    top = keys[:k]
    dcg = sum(GAIN[judgments.get(key, 0)] / math.log2(i + 2) for i, key in enumerate(top))
    ideal = sorted((GAIN[s] for s in judgments.values()), reverse=True)[:k]
    idcg = sum(g / math.log2(i + 2) for i, g in enumerate(ideal))
    out = {"nDCG@10": dcg / idcg if idcg else 0.0}
    for suffix, level in (("", 1), ("_rel2", 2)):
        relevant = {d for d, s in judgments.items() if s >= level}
        hits = [key for key in top if key in relevant]
        out[f"Recall@10{suffix}"] = len(hits) / len(relevant) if relevant else 0.0
        first = next((i for i, key in enumerate(top, 1) if key in relevant), None)
        out[f"RR@10{suffix}"] = 1 / first if first else 0.0
    out["Judged@10"] = sum(1 for key in top if key in judgments) / k
    return out


def spec(query_id: str = "q1", group: str = "G3", qrels_id: str | None = None) -> QuerySpec:
    return QuerySpec(query_id, "texto", qrels_id or query_id, group)


class EvaluateRunTest(unittest.TestCase):
    def test_hand_computed_example(self) -> None:
        qrels = {"q1": {"a": 3, "b": 1, "c": 2, "d": 0}}
        rank = ranking("x", "a", "b", "d", "c")  # x não julgado
        result = evaluate_run({"q1": rank}, [spec()], qrels)[0]
        dcg = 7 / math.log2(3) + 1 / math.log2(4) + 3 / math.log2(6)
        idcg = 7 / math.log2(2) + 3 / math.log2(3) + 1 / math.log2(4)
        self.assertAlmostEqual(result.metrics["nDCG@10"], dcg / idcg, places=9)
        self.assertAlmostEqual(result.metrics["Recall@10"], 1.0)
        self.assertAlmostEqual(result.metrics["RR@10"], 0.5)
        self.assertAlmostEqual(result.metrics["Judged@10"], 0.4)  # 4 julgados / 10
        self.assertAlmostEqual(result.metrics["Recall@10_rel2"], 1.0)
        self.assertAlmostEqual(result.metrics["RR@10_rel2"], 0.5)

    def test_matches_independent_reference_on_random_rankings(self) -> None:
        rng = random.Random(0)
        docs = [f"d{i}" for i in range(40)]
        qrels, rankings, specs = {}, {}, []
        for index in range(30):
            judged = rng.sample(docs, 15)
            qrels[f"q{index}"] = {d: rng.choice([0, 1, 2, 3]) for d in judged}
            qrels[f"q{index}"]["d0"] = qrels[f"q{index}"].get("d0", 3)
            qrels[f"q{index}"][judged[0]] = 3  # garante positivo
            keys = rng.sample(docs, rng.randint(0, 40))
            rankings[f"q{index}"] = ranking(*keys)
            specs.append(spec(f"q{index}"))
        for evaluation in evaluate_run(rankings, specs, qrels):
            keys = [item.key for item in rankings[evaluation.query_id]]
            expected = ref_metrics(keys, qrels[evaluation.query_id])
            for name, value in expected.items():
                self.assertAlmostEqual(evaluation.metrics[name], value, places=9, msg=f"{evaluation.query_id} {name}")

    def test_first_relevant_beyond_cutoff_scores_zero(self) -> None:
        qrels = {"q1": {"r": 3, "s": 2}}
        keys = [f"n{i}" for i in range(10)] + ["r", "s"]
        result = evaluate_run({"q1": ranking(*keys)}, [spec()], qrels)[0]
        for name in ("nDCG@10", "Recall@10", "RR@10", "Recall@10_rel2", "RR@10_rel2"):
            self.assertEqual(result.metrics[name], 0.0, name)

    def test_order_given_by_ranking_is_respected_with_equal_scores(self) -> None:
        # pytrec_eval desempataria por docno decrescente; o avaliador deve
        # preservar a ordem recebida (KEY crescente: "1" antes de "2").
        qrels = {"q1": {"2": 3, "1": 0}}
        tied = [RankedDocument(1, "1", 5.0), RankedDocument(2, "2", 5.0)]
        result = evaluate_run({"q1": tied}, [spec()], qrels)[0]
        self.assertAlmostEqual(result.metrics["RR@10"], 0.5)

    def test_unjudged_are_zero_gain_not_irrelevant_filtered(self) -> None:
        qrels = {"q1": {"a": 3}}
        with_unjudged = evaluate_run({"q1": ranking("u1", "u2", "a")}, [spec()], qrels)[0]
        self.assertAlmostEqual(with_unjudged.metrics["RR@10"], 1 / 3)
        self.assertAlmostEqual(with_unjudged.metrics["Judged@10"], 0.1)

    def test_empty_or_missing_ranking_gives_zero_and_is_recorded(self) -> None:
        qrels = {"q1": {"a": 3}, "q2": {"a": 3}}
        results = evaluate_run({"q1": []}, [spec("q1"), spec("q2")], qrels)
        for result in results:
            self.assertEqual(result.ranking_length, 0)
            self.assertTrue(result.included)
            self.assertTrue(all(v == 0.0 for v in result.metrics.values()))

    def test_variant_uses_referenced_qrels(self) -> None:
        qrels = {"101": {"a": 3}}
        variant = QuerySpec("101_COLOQUIAL", "t", "101", "G3", "COLOQUIAL")
        result = evaluate_run({"101_COLOQUIAL": ranking("a")}, [variant], qrels)[0]
        self.assertEqual(result.metrics["RR@10"], 1.0)
        self.assertEqual(result.qrels_id, "101")

    def test_query_without_positive_is_excluded(self) -> None:
        qrels = {"q1": {"a": 0, "b": 0}}
        result = evaluate_run({"q1": ranking("a")}, [spec()], qrels)[0]
        self.assertFalse(result.included)
        self.assertIn("SCORE >= 1", result.exclusion_reason)

    def test_duplicate_document_in_ranking_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            evaluate_run({"q1": ranking("a", "a")}, [spec()], {"q1": {"a": 1}})


class JudgedAtKTest(unittest.TestCase):
    def test_fixed_denominator_for_short_rankings(self) -> None:
        judgments = {"a": 0, "b": 2}
        self.assertAlmostEqual(judged_at_k(ranking("a", "x"), judgments), 0.1)
        self.assertAlmostEqual(judged_at_k(ranking(), judgments), 0.0)

    def test_counts_score_zero_as_judged(self) -> None:
        self.assertAlmostEqual(judged_at_k(ranking("a"), {"a": 0}), 0.1)

    def test_agrees_with_ir_measures_for_full_top10(self) -> None:
        judgments = {"a": 1, "b": 0, "c": 3}
        keys = ["a", "x", "b", "y", "z", "c", "w", "v", "u", "t"]
        run = [ScoredDoc("q", key, 10.0 - i) for i, key in enumerate(keys)]
        expected = list(ir_measures.iter_calc([Judged @ 10], {"q": judgments}, run))[0].value
        self.assertAlmostEqual(judged_at_k(ranking(*keys), judgments), expected)


class OverlapTest(unittest.TestCase):
    def test_overlap_and_fixed_denominator(self) -> None:
        a = ranking(*[f"d{i}" for i in range(10)])
        b = ranking(*[f"d{i}" for i in range(5, 15)])
        self.assertAlmostEqual(overlap_at_k(a, b), 0.5)
        self.assertAlmostEqual(overlap_at_k(a, a), 1.0)
        self.assertAlmostEqual(overlap_at_k(ranking("d0"), ranking("d0")), 0.1)
        self.assertEqual(overlap_at_k(a, []), 0.0)


class AggregateTest(unittest.TestCase):
    def test_groups_are_not_mixed_and_excluded_queries_are_dropped(self) -> None:
        qrels = {
            "1": {"a": 3},
            "2": {"a": 0},  # sem positivo: excluída
            "101": {"a": 2, "b": 1},
        }
        specs = [spec("1", "G1"), spec("2", "G1"), spec("101", "G3")]
        rankings = {"1": ranking("a"), "2": ranking("a"), "101": ranking("x", "a")}
        rows = aggregate(evaluate_run(rankings, specs, qrels))
        table = {(r["group"], r["metric"]): r for r in rows}
        self.assertEqual(table[("G1", "MRR@10")]["n_queries"], 1)
        self.assertEqual(table[("G1", "MRR@10")]["n_excluded"], 1)
        self.assertAlmostEqual(table[("G1", "MRR@10")]["mean"], 1.0)
        self.assertAlmostEqual(table[("G3", "MRR@10")]["mean"], 0.5)
        self.assertNotIn(("TODOS", "MRR@10"), table)

    def test_rel2_metrics_exclude_queries_without_score_two(self) -> None:
        qrels = {"101": {"a": 1}, "102": {"a": 2}}
        specs = [spec("101", "G3"), spec("102", "G3")]
        rankings = {"101": ranking("a"), "102": ranking("a")}
        rows = aggregate(evaluate_run(rankings, specs, qrels))
        table = {(r["group"], r["metric"]): r for r in rows}
        self.assertEqual(table[("G3", "MRR@10")]["n_queries"], 2)
        self.assertEqual(table[("G3", "MRR@10_rel2")]["n_queries"], 1)

    def test_stdev_is_none_for_single_query(self) -> None:
        rows = aggregate(
            evaluate_run({"101": ranking("a")}, [spec("101")], {"101": {"a": 3}})
        )
        self.assertTrue(all(r["stdev"] is None for r in rows))


class ValidateRankingsTest(unittest.TestCase):
    keys = {"a", "b", "c"}

    def test_valid_ranking(self) -> None:
        errors = validate_rankings({"q1": ranking("a", "b")}, [spec()], self.keys, 100)
        self.assertEqual(errors, [])

    def test_detects_unknown_key_depth_rank_and_order_problems(self) -> None:
        self.assertTrue(validate_rankings({"q1": ranking("zzz")}, [spec()], self.keys, 100))
        self.assertTrue(validate_rankings({"q1": ranking("a", "b")}, [spec()], self.keys, 1))
        self.assertTrue(validate_rankings({"x": ranking("a")}, [spec()], self.keys, 100))
        bad_rank = [RankedDocument(2, "a", 1.0)]
        self.assertTrue(validate_rankings({"q1": bad_rank}, [spec()], self.keys, 100))
        increasing = [RankedDocument(1, "a", 1.0), RankedDocument(2, "b", 2.0)]
        self.assertTrue(validate_rankings({"q1": increasing}, [spec()], self.keys, 100))
        tie_wrong = [RankedDocument(1, "b", 1.0), RankedDocument(2, "a", 1.0)]
        self.assertTrue(validate_rankings({"q1": tie_wrong}, [spec()], self.keys, 100))


if __name__ == "__main__":
    unittest.main()
