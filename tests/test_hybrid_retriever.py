from __future__ import annotations

import csv
import hashlib
import json
import sys
import tempfile
import unittest
from collections.abc import Mapping, Sequence
from fractions import Fraction
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from robustez_recuperacao.bm25_retriever import BM25Retriever, RankedDocument  # noqa: E402
from robustez_recuperacao.corpus import Document, corpus_fingerprint  # noqa: E402
from robustez_recuperacao.dense_retriever import (  # noqa: E402
    MAX_SEQ_LENGTH,
    MODEL_NAME,
    MODEL_REVISION,
    DenseRetriever,
)
from robustez_recuperacao.evaluation import validate_rankings  # noqa: E402
from robustez_recuperacao.hybrid_retriever import (  # noqa: E402
    DEFAULT_BM25_WEIGHT,
    DEFAULT_DENSE_WEIGHT,
    DEFAULT_INPUT_DEPTH,
    DEFAULT_RRF_K,
    HybridRetriever,
    fuse_rrf,
    fuse_rrf_with_stats,
)
from robustez_recuperacao.qrels import (  # noqa: E402
    build_original_specs,
    validate_alignment,
)
from robustez_recuperacao.retrieval_run import execute_retrieval_run  # noqa: E402
from robustez_recuperacao.run_registry import code_hashes  # noqa: E402
from robustez_recuperacao.text_processing import tokenize  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
DIM = 64


class FakeEncoder:
    """Codificador determinístico local para testes sem dependência do modelo real."""

    @property
    def info(self) -> Mapping[str, object]:
        return {
            "model": MODEL_NAME,
            "revision": MODEL_REVISION,
            "max_seq_length": MAX_SEQ_LENGTH,
            "device": "fake",
        }

    def encode(self, texts: Sequence[str]) -> np.ndarray:
        matrix = np.zeros((len(texts), DIM), dtype=np.float32)
        for row, text in enumerate(texts):
            for token in tokenize(text.split(": ", 1)[-1]):
                digest = hashlib.sha256(token.encode()).digest()
                matrix[row, digest[0] % DIM] += 1.0
        norms = np.linalg.norm(matrix, axis=1, keepdims=True)
        norms[norms == 0] = 1.0
        return (matrix / norms).astype(np.float32)

    def token_lengths(self, texts: Sequence[str]) -> list[int]:
        return [len(text.split()) + 2 for text in texts]


def make_ranking(keys: Sequence[str]) -> list[RankedDocument]:
    """Cria um ranking válido com scores estritamente decrescentes."""
    return [
        RankedDocument(rank=pos, key=key, score=float(len(keys) - pos + 1))
        for pos, key in enumerate(keys, start=1)
    ]


class FuseRRFTest(unittest.TestCase):
    def test_protocol_defaults(self) -> None:
        self.assertEqual(DEFAULT_RRF_K, 60)
        self.assertEqual(DEFAULT_INPUT_DEPTH, 100)
        self.assertEqual(DEFAULT_BM25_WEIGHT, 1.0)
        self.assertEqual(DEFAULT_DENSE_WEIGHT, 1.0)

    def test_exact_rrf_formula_and_zero_contribution_for_missing(self) -> None:
        bm25 = make_ranking(["A", "B", "C"])
        dense = make_ranking(["B", "D", "A"])
        fused, stats = fuse_rrf_with_stats(bm25, dense, k=60, depth=10)

        expected_scores = {
            "A": float(Fraction(1, 61) + Fraction(1, 63)),
            "B": float(Fraction(1, 62) + Fraction(1, 61)),
            "C": float(Fraction(1, 63)),
            "D": float(Fraction(1, 62)),
        }
        # Ordem: B (1/61+1/62) > A (1/61+1/63) > D (1/62) > C (1/63)
        self.assertEqual([item.key for item in fused], ["B", "A", "D", "C"])
        self.assertEqual([item.rank for item in fused], [1, 2, 3, 4])
        for item in fused:
            self.assertEqual(item.score, expected_scores[item.key])

        self.assertEqual(stats.bm25_input_length, 3)
        self.assertEqual(stats.dense_input_length, 3)
        self.assertEqual(stats.union_candidates, 4)
        self.assertEqual(stats.intersection_candidates, 2)
        self.assertEqual(stats.top10_from_both, 2)
        self.assertEqual(stats.top10_bm25_only, 1)
        self.assertEqual(stats.top10_dense_only, 1)

    def test_symmetric_ties_resolved_by_key_lexicographically(self) -> None:
        # "9" está em (1, 3), "10" em (3, 1), "100" em (2, 2)? Não: (1,3) != (2,2).
        # Teste com pares idênticos (1, 2) vs (2, 1), e ausentes na posição 3.
        bm25 = make_ranking(["9", "10", "90"])
        dense = make_ranking(["10", "9", "100"])
        fused = fuse_rrf(bm25, dense, k=60, depth=10)
        # Empate no topo: "10" e "9" ambos com 1/61 + 1/62 => "10" < "9"
        # Empate depois: "100" (Dense=3) e "90" (BM25=3) ambos com 1/63 => "100" < "90"
        self.assertEqual([item.key for item in fused], ["10", "9", "100", "90"])
        self.assertEqual(fused[0].score, fused[1].score)
        self.assertEqual(fused[2].score, fused[3].score)

    def test_exact_rational_tie_avoids_ieee754_rounding_drift(self) -> None:
        # 1/(60+10) + 1/(60+66) = 1/70 + 1/126 = 1/45
        # 1/(60+30) + 1/(60+30) = 1/90 + 1/90  = 1/45
        # Em float64 ingênuo, (1.0/90 + 1.0/90) > (1.0/70 + 1.0/126) por 1 ULP,
        # o que colocaria "9" indevidamente acima de "10"!
        self.assertGreater((1.0 / 90) + (1.0 / 90), (1.0 / 70) + (1.0 / 126))

        bm25_keys = [f"b{i}" for i in range(1, 101)]
        dense_keys = [f"d{i}" for i in range(1, 101)]
        # Coloca "9" nas posições (30, 30) e "10" nas posições (10, 66)
        bm25_keys[29] = "9"
        dense_keys[29] = "9"
        bm25_keys[9] = "10"
        dense_keys[65] = "10"

        fused = fuse_rrf(make_ranking(bm25_keys), make_ranking(dense_keys), k=60, depth=100)
        pos_10 = next(item for item in fused if item.key == "10")
        pos_9 = next(item for item in fused if item.key == "9")
        # Exatamente empatados em Fraction(1, 45) => "10" precede "9"
        self.assertEqual(pos_10.score, pos_9.score)
        self.assertEqual(pos_10.score, float(Fraction(1, 45)))
        self.assertLess(pos_10.rank, pos_9.rank)

    def test_one_list_vs_two_lists_exact_tie(self) -> None:
        # 1/(60+3) = 1/63 == 1/(60+52) + 1/(60+84) = 1/112 + 1/144 = 1/63
        bm25_keys = [f"b{i}" for i in range(1, 101)]
        dense_keys = [f"d{i}" for i in range(1, 101)]
        bm25_keys[2] = "9"  # rank 3 apenas no BM25 -> 1/63
        bm25_keys[51] = "10"  # rank 52 no BM25
        dense_keys[83] = "10"  # rank 84 no Dense -> 1/112 + 1/144 = 1/63

        fused = fuse_rrf(make_ranking(bm25_keys), make_ranking(dense_keys), k=60, depth=100)
        pos_10 = next(item for item in fused if item.key == "10")
        pos_9 = next(item for item in fused if item.key == "9")
        self.assertEqual(pos_10.score, pos_9.score)
        self.assertLess(pos_10.rank, pos_9.rank)

    def test_input_depth_is_decoupled_from_output_depth(self) -> None:
        # Doc "X" está na posição 12 em BM25 e na posição 12 em Dense:
        # RRF("X") = 2/72 = 1/36 ≈ 0,0278 > 1/61 ≈ 0,0164 (1º lugar exclusivo de 1 lista).
        # Mesmo pedindo depth=10, X precisa entrar em 1º lugar se input_depth=100.
        bm25_keys = [f"b{i}" for i in range(1, 21)]
        dense_keys = [f"d{i}" for i in range(1, 21)]
        bm25_keys[11] = "X"
        dense_keys[11] = "X"

        fused = fuse_rrf(
            make_ranking(bm25_keys),
            make_ranking(dense_keys),
            k=60,
            input_depth=100,
            depth=10,
        )
        self.assertEqual(len(fused), 10)
        self.assertEqual(fused[0].key, "X")
        self.assertAlmostEqual(fused[0].score, 2 / 72, places=12)

    def test_input_rankings_are_truncated_to_input_depth(self) -> None:
        bm25 = make_ranking(["A", "B", "C"])
        dense = make_ranking(["C", "B", "A"])
        # Com input_depth=2, "C" não entra pelo BM25 e "A" não entra pelo Dense.
        fused = fuse_rrf(bm25, dense, k=60, input_depth=2, depth=10)
        by_key = {item.key: item.score for item in fused}
        self.assertEqual(by_key["B"], float(Fraction(2, 62)))
        self.assertEqual(by_key["A"], float(Fraction(1, 61)))
        self.assertEqual(by_key["C"], float(Fraction(1, 61)))

    def test_empty_input_lists_are_handled_gracefully(self) -> None:
        dense = make_ranking(["D1", "D2", "D3"])
        only_dense = fuse_rrf([], dense, k=60, depth=10)
        self.assertEqual([i.key for i in only_dense], ["D1", "D2", "D3"])
        self.assertEqual(only_dense[0].score, float(Fraction(1, 61)))

        only_bm25 = fuse_rrf(dense, [], k=60, depth=10)
        self.assertEqual([i.key for i in only_bm25], ["D1", "D2", "D3"])

        self.assertEqual(fuse_rrf([], [], k=60, depth=10), [])

    def test_invalid_inputs_are_rejected(self) -> None:
        valid = make_ranking(["A", "B"])
        bad_rank = [RankedDocument(1, "A", 2.0), RankedDocument(3, "B", 1.0)]
        dup_key = [RankedDocument(1, "A", 2.0), RankedDocument(2, "A", 1.0)]

        with self.assertRaises(ValueError):
            fuse_rrf(bad_rank, valid)
        with self.assertRaises(ValueError):
            fuse_rrf(valid, dup_key)
        with self.assertRaises(ValueError):
            fuse_rrf(valid, valid, k=0)
        with self.assertRaises(ValueError):
            fuse_rrf(valid, valid, weight_bm25=0)
        with self.assertRaises(ValueError):
            fuse_rrf(valid, valid, weight_dense=-1)
        with self.assertRaises(ValueError):
            fuse_rrf(valid, valid, input_depth=0)
        with self.assertRaises(ValueError):
            fuse_rrf(valid, valid, depth=0)


class HybridRetrieverIntegrationTest(unittest.TestCase):
    def _build_corpus(self) -> list[Document]:
        return [
            Document(str(i), f"licitação concessão pública convênio documento {i}")
            for i in range(1, 25)
        ]

    def test_hybrid_retriever_parameters_determinism_and_validation(self) -> None:
        documents = self._build_corpus()
        bm25 = BM25Retriever(documents)
        dense = DenseRetriever(documents, FakeEncoder())
        hybrid = HybridRetriever(bm25, dense)

        self.assertEqual(hybrid.method, "Hybrid")
        params = hybrid.parameters
        self.assertEqual(params["k"], 60)
        self.assertEqual(params["input_depth"], 100)
        self.assertEqual(params["weights"], {"BM25": 1.0, "Dense": 1.0})
        self.assertFalse(params["reranker"])
        self.assertFalse(params["additional_filters"])

        r1 = hybrid.search("licitação concessão", depth=15)
        r2 = hybrid.search("licitação concessão", depth=15)
        self.assertEqual(r1, r2)
        self.assertEqual(len(r1), 15)

        specs = build_original_specs(
            [{"ID": "1", "TEXT": "licitação concessão", "SOURCE": "search log"}]
        )
        self.assertEqual(
            validate_rankings({"1": r1}, specs, [d.key for d in documents], depth=15),
            [],
        )
        # Consulta vazia retorna ranking vazio.
        self.assertEqual(hybrid.search("  <br> "), [])

    def test_hybrid_with_orchestrator_records_artifacts_and_metrics(self) -> None:
        documents = self._build_corpus()
        queries = (
            [
                {"ID": str(i), "TEXT": "licitação concessão", "SOURCE": "search log"}
                for i in range(1, 51)
            ]
            + [
                {
                    "ID": str(i),
                    "TEXT": "licitação concessão",
                    "SOURCE": "expression from LLM question",
                }
                for i in range(51, 101)
            ]
            + [
                {"ID": str(i), "TEXT": "licitação concessão?", "SOURCE": "LLM"}
                for i in range(101, 151)
            ]
        )
        qrels = {str(i): {"1": 3, "2": 0, "15": 2} for i in range(1, 151)}
        specs = build_original_specs(queries, {"1", "101"})
        alignment = validate_alignment(
            corpus_keys=[d.key for d in documents],
            queries=queries,
            qrels=qrels,
            specs=specs,
        )
        hybrid = HybridRetriever(
            BM25Retriever(documents), DenseRetriever(documents, FakeEncoder())
        )
        with tempfile.TemporaryDirectory() as tmp:
            result = execute_retrieval_run(
                retriever=hybrid,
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
            self.assertEqual(manifest["method"], "Hybrid")
            for name in (
                "ranking.csv",
                "ranking_top10.csv",
                "hybrid_fusion_diagnostics.csv",
                "dense_truncated_documents.csv",
            ):
                self.assertIn(name, manifest["artifacts"])

            summary = json.loads(
                (result.directory / "diagnostics_summary.json").read_text("utf-8")
            )
            self.assertEqual(summary["hybrid_rrf_k"], 60)
            self.assertEqual(summary["hybrid_input_depth"], 100)
            self.assertEqual(summary["hybrid_queries_fused"], 2)

            with (result.directory / "queries.csv").open(encoding="utf-8") as f:
                q_rows = list(csv.DictReader(f))
            expected_cols = {
                "bm25_input_length",
                "dense_input_length",
                "rrf_union_candidates",
                "rrf_intersection_candidates",
                "top10_from_both",
                "top10_bm25_only",
                "top10_dense_only",
            }
            self.assertTrue(expected_cols <= set(q_rows[0]))


if __name__ == "__main__":
    unittest.main()
