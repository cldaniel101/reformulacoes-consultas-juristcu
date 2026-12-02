from __future__ import annotations

import csv
import hashlib
import json
import sys
import tempfile
import unittest
from collections.abc import Mapping, Sequence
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
from robustez_recuperacao.evaluation import evaluate_run, overlap_at_k  # noqa: E402
from robustez_recuperacao.hybrid_retriever import HybridRetriever  # noqa: E402
from robustez_recuperacao.qrels import QuerySpec, validate_alignment  # noqa: E402
from robustez_recuperacao.retrieval_run import execute_retrieval_run  # noqa: E402
from robustez_recuperacao.text_processing import tokenize  # noqa: E402
from robustez_recuperacao.validation_dense_hybrid import (  # noqa: E402
    independently_verify_hybrid_rrf,
    reference_metrics_for_query,
    validate_ranking_files,
    verify_run_artifacts,
)

DIM = 64


class _FakeEncoder:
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


class ReferenceMetricsAndCompatibilityTest(unittest.TestCase):
    def test_pure_python_reference_matches_ir_measures_including_edge_cases(self) -> None:
        qrels = {
            "101": {"d1": 3, "d2": 2, "d3": 1, "d4": 0, "d9": 3},
            "102": {"d1": 1, "d2": 0},  # sem SCORE >= 2
        }
        specs = [
            QuerySpec("101", "consulta", "101", "G3", "ORIGINAL_G3"),
            QuerySpec("101_COL", "consulta coloquial", "101", "G3", "COLOQUIAL"),
            QuerySpec("102", "sem rel2", "102", "G3", "ORIGINAL_G3"),
        ]
        rankings = {
            "101": [
                RankedDocument(1, "unjudged_1", 10.0),
                RankedDocument(2, "d4", 9.0),
                RankedDocument(3, "d2", 8.0),
                RankedDocument(4, "d1", 7.0),
            ],
            "101_COL": [],  # ranking vazio
            "102": [RankedDocument(1, "d1", 5.0), RankedDocument(2, "d2", 4.0)],
        }
        evals = evaluate_run(rankings, specs, qrels)
        for spec, ev in zip(specs, evals, strict=True):
            ref = reference_metrics_for_query(rankings[spec.query_id], qrels[spec.qrels_id])
            for metric, ref_value in ref.items():
                self.assertAlmostEqual(ev.metrics[metric], ref_value, places=12)

    def test_dense_and_hybrid_compatible_with_variant_query_specs_and_overlap(self) -> None:
        documents = [
            Document("10", "dispensa de licitação por pequeno valor"),
            Document("9", "dispensa de licitação por pequeno valor"),  # texto idêntico!
            Document("20", "prestação de contas em convênio federal"),
            Document("30", "pregão eletrônico para aquisição de bens"),
            *[Document(str(i), f"enunciado jurídico complementar número {i}") for i in range(40, 60)],
        ]
        queries = (
            [{"ID": str(i), "TEXT": "dispensa", "SOURCE": "search log"} for i in range(1, 51)]
            + [
                {
                    "ID": str(i),
                    "TEXT": "dispensa licitação",
                    "SOURCE": "expression from LLM question",
                }
                for i in range(51, 101)
            ]
            + [
                {"ID": str(i), "TEXT": "quando cabe dispensa de licitação?", "SOURCE": "LLM"}
                for i in range(101, 151)
            ]
        )
        qrels = {str(i): {"10": 3, "9": 2, "20": 0} for i in range(1, 151)}
        # Simula o contrato das variantes: query_id != qrels_id apontando para G3 (101)
        specs = [
            QuerySpec("101", "quando cabe dispensa de licitação?", "101", "G3", "ORIGINAL_G3"),
            QuerySpec(
                "101_COLOQUIAL",
                "em que caso dá pra dispensar licitação?",
                "101",
                "G3",
                "COLOQUIAL",
            ),
        ]
        alignment = validate_alignment(
            corpus_keys=[d.key for d in documents],
            queries=queries,
            qrels=qrels,
            specs=specs,
        )
        self.assertTrue(alignment["validation_passed"])

        bm25 = BM25Retriever(documents)
        dense = DenseRetriever(documents, _FakeEncoder())
        hybrid = HybridRetriever(bm25, dense, input_depth=20)

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            bm25_res = execute_retrieval_run(
                retriever=bm25,
                documents=documents,
                specs=specs,
                qrels=qrels,
                alignment=alignment,
                runs_dir=tmp_path,
                label="vtest",
                kind="teste",
                evaluation_arm="B_PRINCIPAL_TESTE",
                query_selection={"n": 2},
                clean_corpus_sha256=corpus_fingerprint(documents),
                provenance={},
                depth=20,
            )
            dense_res = execute_retrieval_run(
                retriever=dense,
                documents=documents,
                specs=specs,
                qrels=qrels,
                alignment=alignment,
                runs_dir=tmp_path,
                label="vtest",
                kind="teste",
                evaluation_arm="B_PRINCIPAL_TESTE",
                query_selection={"n": 2},
                clean_corpus_sha256=corpus_fingerprint(documents),
                provenance={},
                depth=20,
            )
            hybrid_res = execute_retrieval_run(
                retriever=hybrid,
                documents=documents,
                specs=specs,
                qrels=qrels,
                alignment=alignment,
                runs_dir=tmp_path,
                label="vtest",
                kind="teste",
                evaluation_arm="B_PRINCIPAL_TESTE",
                query_selection={"n": 2},
                clean_corpus_sha256=corpus_fingerprint(documents),
                provenance={},
                depth=20,
            )

            # Verifica integridade de artefatos, rankings e recálculo RRF independente
            for res in (bm25_res, dense_res, hybrid_res):
                art = verify_run_artifacts(res.directory)
                self.assertTrue(art["passed"], art["errors"])

            dense_chk = validate_ranking_files(
                run_dir=dense_res.directory,
                method="Dense",
                documents=documents,
                specs=specs,
                qrels=qrels,
                expected_depth=20,
                score_bounds=(-1.0001, 1.0001),
                check_duplicate_content_equal_scores=True,
            )
            self.assertTrue(dense_chk["passed"], dense_chk["errors"])
            self.assertEqual(dense_chk["duplicate_content_score_mismatches"], 0)

            hybrid_chk = validate_ranking_files(
                run_dir=hybrid_res.directory,
                method="Hybrid",
                documents=documents,
                specs=specs,
                qrels=qrels,
                expected_depth=20,
                score_bounds=(0.0, 2.0 / 61 + 1e-12),
            )
            self.assertTrue(hybrid_chk["passed"], hybrid_chk["errors"])

            rrf_chk = independently_verify_hybrid_rrf(
                bm25_run_dir=bm25_res.directory,
                dense_run_dir=dense_res.directory,
                hybrid_run_dir=hybrid_res.directory,
                specs=specs,
                input_depth=20,
                depth=20,
            )
            self.assertTrue(rrf_chk["passed"], rrf_chk["errors"])

            # Overlap@10 entre ORIGINAL_G3 e COLOQUIAL funciona nos dois métodos
            ov_dense = overlap_at_k(
                dense_res.rankings["101"], dense_res.rankings["101_COLOQUIAL"]
            )
            ov_hybrid = overlap_at_k(
                hybrid_res.rankings["101"], hybrid_res.rankings["101_COLOQUIAL"]
            )
            self.assertTrue(0.0 <= ov_dense <= 1.0)
            self.assertTrue(0.0 <= ov_hybrid <= 1.0)

            # Agregados separam ORIGINAL_G3 e COLOQUIAL sem misturar
            variants = {str(r["variant"]) for r in hybrid_res.aggregates}
            self.assertEqual(variants, {"ORIGINAL_G3", "COLOQUIAL"})

            # Detecta adulteração de ranking_top10.csv
            top10_path = dense_res.directory / "ranking_top10.csv"
            with top10_path.open("r", encoding="utf-8", newline="") as f:
                rows = list(csv.DictReader(f))
                fields = list(rows[0].keys())
            rows[0]["judgment_status"] = "NAO_JULGADO" if rows[0]["judgment_status"] != "NAO_JULGADO" else "JULGADO_RELEVANTE"
            with top10_path.open("w", encoding="utf-8", newline="") as f:
                w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
                w.writeheader()
                w.writerows(rows)
            tampered_art = verify_run_artifacts(dense_res.directory)
            self.assertFalse(tampered_art["passed"])
            tampered_rank = validate_ranking_files(
                run_dir=dense_res.directory,
                method="Dense",
                documents=documents,
                specs=specs,
                qrels=qrels,
                expected_depth=20,
                score_bounds=(-1.0001, 1.0001),
            )
            self.assertFalse(tampered_rank["passed"])


if __name__ == "__main__":
    unittest.main()
