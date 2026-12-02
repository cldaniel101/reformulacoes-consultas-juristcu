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

from robustez_recuperacao.corpus import Document, corpus_fingerprint  # noqa: E402
from robustez_recuperacao.dense_retriever import (  # noqa: E402
    MAX_SEQ_LENGTH,
    MODEL_NAME,
    MODEL_REVISION,
    PASSAGE_PREFIX,
    QUERY_PREFIX,
    DenseRetriever,
)
from robustez_recuperacao.evaluation import validate_rankings  # noqa: E402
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
    """Codificador determinístico: *bag-of-words* hasheado, L2-normalizado.

    Registra os textos recebidos (para verificar prefixos) e conta chamadas.
    O comprimento em tokens é o número de palavras + 2 (tokens especiais).
    """

    def __init__(self, extra_length: dict[str, int] | None = None) -> None:
        self.encoded: list[str] = []
        self.extra_length = extra_length or {}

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
            self.encoded.append(text)
            for token in tokenize(text.split(": ", 1)[-1]):
                digest = hashlib.sha256(token.encode()).digest()
                matrix[row, digest[0] % DIM] += 1.0
        norms = np.linalg.norm(matrix, axis=1, keepdims=True)
        norms[norms == 0] = 1.0
        return (matrix / norms).astype(np.float32)

    def token_lengths(self, texts: Sequence[str]) -> list[int]:
        lengths = []
        for text in texts:
            if text in self.extra_length:
                lengths.append(self.extra_length[text])
            else:
                lengths.append(len(text.split()) + 2)
        return lengths


CORPUS = [
    Document("10", "licitação para concessão de uso de bens públicos"),
    Document("9", "contratação direta por dispensa de licitação"),
    Document("20", "responsabilidade do gestor em convênios"),
    Document("30", "pregão eletrônico e licitação internacional de bens"),
    Document("40", "prestação de contas de convênios federais"),
    Document("50", "bens públicos cedidos a particulares"),
]


def brute_force(retriever_encoder: FakeEncoder, corpus: list[Document], query: str):
    """Referência independente: cosseno por documento, desempate por KEY."""
    q = retriever_encoder.encode([QUERY_PREFIX + query])[0].astype(np.float64)
    scored = []
    for document in corpus:
        d = retriever_encoder.encode([PASSAGE_PREFIX + document.text])[0].astype(np.float64)
        scored.append((float(np.dot(d, q)), document.key))
    return sorted(scored, key=lambda item: (-round(item[0], 6), item[1]))


class DenseRetrieverTest(unittest.TestCase):
    def test_exact_search_matches_independent_cosine_reference(self) -> None:
        encoder = FakeEncoder()
        retriever = DenseRetriever(CORPUS, encoder)
        query = "licitação de bens públicos"
        expected = brute_force(FakeEncoder(), CORPUS, query)
        ranking = retriever.search(query, depth=100)
        self.assertEqual(len(ranking), len(CORPUS))
        self.assertEqual([item.key for item in ranking], [key for _, key in expected])
        for item, (score, _) in zip(ranking, expected):
            self.assertAlmostEqual(item.score, score, places=5)
        self.assertEqual([item.rank for item in ranking], list(range(1, len(CORPUS) + 1)))

    def test_scores_are_cosines_in_valid_range(self) -> None:
        retriever = DenseRetriever(CORPUS, FakeEncoder())
        for item in retriever.search("convênios federais", depth=100):
            self.assertLessEqual(item.score, 1.0 + 1e-6)
            self.assertGreaterEqual(item.score, -1.0 - 1e-6)

    def test_prefixes_are_applied_before_encoding(self) -> None:
        encoder = FakeEncoder()
        retriever = DenseRetriever(CORPUS, encoder)
        retriever.search("convênios")
        documents = [t for t in encoder.encoded if t.startswith(PASSAGE_PREFIX)]
        queries = [t for t in encoder.encoded if t.startswith(QUERY_PREFIX)]
        self.assertEqual(len(documents), len(CORPUS))
        self.assertEqual(queries, [QUERY_PREFIX + "convênios"])
        self.assertEqual(len(encoder.encoded), len(CORPUS) + 1)
        self.assertEqual(PASSAGE_PREFIX, "passage: ")
        self.assertEqual(QUERY_PREFIX, "query: ")

    def test_depth_truncates_and_always_fills_depth(self) -> None:
        retriever = DenseRetriever(CORPUS, FakeEncoder())
        self.assertEqual(len(retriever.search("bens públicos", depth=2)), 2)
        # Sem corte por score: mesmo sem termos em comum o ranking é preenchido.
        self.assertEqual(len(retriever.search("zzz inexistente", depth=4)), 4)
        with self.assertRaises(ValueError):
            retriever.search("x", depth=0)

    def test_duplicate_texts_get_identical_scores_and_tie_break_by_key(self) -> None:
        corpus = [
            Document("9", "convênio federal"),
            Document("10", "convênio federal"),
            Document("100", "convênio federal"),
            Document("outro", "assunto distinto qualquer"),
            Document("mais", "tema completamente diferente"),
        ]
        encoder = FakeEncoder()
        retriever = DenseRetriever(corpus, encoder)
        self.assertEqual(retriever.n_unique_texts, 3)
        self.assertEqual(
            len([t for t in encoder.encoded if t.startswith(PASSAGE_PREFIX)]), 3
        )
        ranking = retriever.search("convênio federal", depth=100)
        self.assertEqual([item.key for item in ranking[:3]], ["10", "100", "9"])
        self.assertEqual(len({item.score for item in ranking[:3]}), 1)

    def test_ranking_passes_project_validation(self) -> None:
        retriever = DenseRetriever(CORPUS, FakeEncoder())
        queries = {"1": "licitação", "2": "convênios federais"}
        specs = build_original_specs(
            [{"ID": q, "TEXT": t, "SOURCE": "search log"} for q, t in queries.items()]
        )
        rankings = {s.query_id: retriever.search(s.text, depth=5) for s in specs}
        self.assertEqual(
            validate_rankings(rankings, specs, [d.key for d in CORPUS], depth=5), []
        )

    def test_query_receives_shared_cleaning(self) -> None:
        retriever = DenseRetriever(CORPUS, FakeEncoder())
        plain = retriever.search("licitação")
        marked = retriever.search("<b>licita</b>ção")
        self.assertEqual(
            [(i.key, i.score) for i in plain], [(i.key, i.score) for i in marked]
        )
        # Mesmo texto após a limpeza compartilhada => mesma consulta codificada.
        again = retriever.search("  licitação ")
        self.assertEqual(
            [(i.key, i.score) for i in plain], [(i.key, i.score) for i in again]
        )
        self.assertEqual(retriever.search("   "), [])
        self.assertEqual(retriever.search("<br>"), [])

    def test_accents_are_preserved(self) -> None:
        encoder = FakeEncoder()
        retriever = DenseRetriever(CORPUS, encoder)
        retriever.search("licitação não é dispensa")
        self.assertIn(QUERY_PREFIX + "licitação não é dispensa", encoder.encoded)
        self.assertIn(PASSAGE_PREFIX + CORPUS[0].text, encoder.encoded)

    def test_is_deterministic(self) -> None:
        a = DenseRetriever(CORPUS, FakeEncoder()).search("bens públicos", depth=100)
        b = DenseRetriever(CORPUS, FakeEncoder()).search("bens públicos", depth=100)
        self.assertEqual(a, b)

    def test_empty_corpus_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            DenseRetriever([], FakeEncoder())

    def test_truncation_is_recorded_without_removing_documents(self) -> None:
        long_text = "texto muito longo"
        encoder = FakeEncoder(extra_length={PASSAGE_PREFIX + long_text: 600})
        corpus = [*CORPUS, Document("L1", long_text), Document("L2", long_text)]
        retriever = DenseRetriever(corpus, encoder)
        rows = retriever.extra_artifacts()["dense_truncated_documents.csv"][1]
        self.assertEqual([r["key"] for r in rows], ["L1", "L2"])
        self.assertEqual(rows[0]["tokens_before_truncation"], 600)
        self.assertEqual(rows[0]["tokens_discarded"], 600 - MAX_SEQ_LENGTH)
        summary = retriever.run_summary()
        self.assertEqual(summary["dense_documents_truncated"], 2)
        self.assertEqual(summary["dense_tokens_discarded_total"], 2 * 88)
        # Os documentos truncados continuam recuperáveis.
        keys = {i.key for i in retriever.search("texto muito longo", depth=100)}
        self.assertTrue({"L1", "L2"} <= keys)

    def test_exact_limit_is_not_truncation(self) -> None:
        text = "no limite"
        encoder = FakeEncoder(extra_length={PASSAGE_PREFIX + text: MAX_SEQ_LENGTH})
        retriever = DenseRetriever([*CORPUS, Document("L", text)], encoder)
        self.assertEqual(retriever.run_summary()["dense_documents_truncated"], 0)

    def test_query_length_and_truncation_are_described(self) -> None:
        long_query = "consulta " * 10
        encoder = FakeEncoder(extra_length={QUERY_PREFIX + long_query.strip(): 513})
        retriever = DenseRetriever(CORPUS, encoder)
        short = retriever.describe_query("convênios")
        # "query: convênios" = 2 palavras + 2 tokens especiais do codificador falso.
        self.assertEqual(short, {"model_tokens": 4, "model_truncated": False})
        long = retriever.describe_query(long_query)
        self.assertEqual(long["model_tokens"], 513)
        self.assertTrue(long["model_truncated"])
        self.assertEqual(retriever.run_summary()["dense_queries_truncated"], 1)

    def test_embedding_cache_roundtrip_and_invalidation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            first_encoder = FakeEncoder()
            first = DenseRetriever(
                CORPUS, first_encoder, cache_dir=Path(tmp), corpus_sha256="abc"
            )
            self.assertEqual(first.embeddings_source, "encoded")
            second_encoder = FakeEncoder()
            second = DenseRetriever(
                CORPUS, second_encoder, cache_dir=Path(tmp), corpus_sha256="abc"
            )
            self.assertTrue(second.embeddings_source.startswith("cache:"))
            self.assertEqual(second.embeddings_sha256, first.embeddings_sha256)
            self.assertEqual(second_encoder.encoded, [])
            self.assertEqual(
                first.search("licitação", depth=100),
                second.search("licitação", depth=100),
            )
            # Texto diferente => outro arquivo de cache (não reutiliza o antigo).
            changed = [*CORPUS[:-1], Document("50", "texto alterado")]
            third_encoder = FakeEncoder()
            third = DenseRetriever(changed, third_encoder, cache_dir=Path(tmp))
            self.assertEqual(third.embeddings_source, "encoded")
            # Cache adulterado é rejeitado.
            for matrix_path in Path(tmp).glob("*.npy"):
                data = np.load(matrix_path)
                data[0, 0] += 0.5
                np.save(matrix_path, data)
            fourth = DenseRetriever(CORPUS, FakeEncoder(), cache_dir=Path(tmp))
            self.assertEqual(fourth.embeddings_source, "encoded")

    def test_cache_metadata_records_encoder_and_hashes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            DenseRetriever(CORPUS, FakeEncoder(), cache_dir=Path(tmp), corpus_sha256="abc")
            meta = json.loads(next(Path(tmp).glob("*.json")).read_text(encoding="utf-8"))
            self.assertEqual(meta["revision"], MODEL_REVISION)
            self.assertEqual(meta["clean_corpus_sha256"], "abc")
            self.assertEqual(meta["dtype"], "float32")
            self.assertEqual(meta["encoder"]["device"], "fake")

    def test_non_normalized_embeddings_are_rejected(self) -> None:
        class BadEncoder(FakeEncoder):
            def encode(self, texts: Sequence[str]) -> np.ndarray:
                return super().encode(texts) * 2.0

        with self.assertRaises(RuntimeError):
            DenseRetriever(CORPUS, BadEncoder())

    def test_float64_embeddings_are_rejected(self) -> None:
        class Float64Encoder(FakeEncoder):
            def encode(self, texts: Sequence[str]) -> np.ndarray:
                return super().encode(texts).astype(np.float64)

        with self.assertRaises(RuntimeError):
            DenseRetriever(CORPUS, Float64Encoder())


class DenseWithOrchestratorTest(unittest.TestCase):
    def test_run_records_dense_diagnostics_and_same_corpus_hash(self) -> None:
        documents = [
            Document(str(i), f"licitação concessão pública documento {i}")
            for i in range(1, 20)
        ]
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
        retriever = DenseRetriever(documents, FakeEncoder())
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
                extra_config={"model": dict(retriever.parameters["encoder"])},
            )
            manifest = json.loads(
                (result.directory / "run_manifest.json").read_text(encoding="utf-8")
            )
            self.assertEqual(manifest["status"], "completed")
            self.assertEqual(manifest["method"], "Dense")
            for name in (
                "ranking.csv",
                "ranking_top10.csv",
                "dense_truncated_documents.csv",
                "dense_document_token_lengths.csv",
            ):
                self.assertIn(name, manifest["artifacts"])
            config = json.loads((result.directory / "config.json").read_text("utf-8"))
            self.assertEqual(config["method"], "Dense")
            self.assertEqual(config["model"]["revision"], MODEL_REVISION)
            self.assertEqual(config["clean_corpus_sha256"], corpus_fingerprint(documents))
            summary = json.loads(
                (result.directory / "diagnostics_summary.json").read_text("utf-8")
            )
            self.assertEqual(summary["dense_documents_truncated"], 0)
            self.assertEqual(summary["dense_queries_encoded"], 2)
            with (result.directory / "queries.csv").open(encoding="utf-8") as f:
                rows = list(csv.DictReader(f))
            self.assertEqual({"model_tokens", "model_truncated"} <= set(rows[0]), True)
            with (result.directory / "ranking.csv").open(encoding="utf-8") as f:
                ranking_rows = list(csv.DictReader(f))
            self.assertEqual(len(ranking_rows), 30)  # 2 consultas * 15 documentos


MODEL_AVAILABLE = False
try:  # O teste de integração só roda com o modelo já baixado (sem rede).
    from huggingface_hub import snapshot_download

    snapshot_download(MODEL_NAME, revision=MODEL_REVISION, local_files_only=True)
    MODEL_AVAILABLE = True
except Exception:  # noqa: BLE001
    MODEL_AVAILABLE = False


@unittest.skipUnless(MODEL_AVAILABLE, "modelo multilingual-e5-base ausente do cache local")
class RealE5ModelTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        from robustez_recuperacao.dense_retriever import E5Encoder

        cls.encoder = E5Encoder(batch_size=4, local_files_only=True)

    def test_model_configuration_matches_protocol(self) -> None:
        info = self.encoder.info
        self.assertEqual(info["model"], "intfloat/multilingual-e5-base")
        self.assertEqual(info["revision"], MODEL_REVISION)
        self.assertEqual(info["snapshot_directory_name"], MODEL_REVISION)
        self.assertEqual(info["max_seq_length"], 512)
        self.assertEqual(info["embedding_dimension"], 768)
        self.assertEqual(info["dtype"], "float32")

    def test_vectors_are_float32_l2_normalized_768d(self) -> None:
        vectors = self.encoder.encode(
            ["passage: licitação e dispensa", "query: o que é dispensa de licitação?"]
        )
        self.assertEqual(vectors.dtype, np.float32)
        self.assertEqual(vectors.shape, (2, 768))
        np.testing.assert_allclose(
            np.linalg.norm(vectors.astype(np.float64), axis=1), 1.0, atol=1e-5
        )

    def test_long_text_is_truncated_at_512_tokens(self) -> None:
        long_text = PASSAGE_PREFIX + "licitação " * 700
        (length,) = self.encoder.token_lengths([long_text])
        self.assertGreater(length, 512)
        base = self.encoder.encode([long_text])[0]
        prefix_only = self.encoder._model.tokenizer.decode(  # noqa: SLF001
            self.encoder._model.tokenizer(  # noqa: SLF001
                long_text, truncation=True, max_length=512, add_special_tokens=True
            )["input_ids"],
            skip_special_tokens=True,
        )
        truncated = self.encoder.encode([prefix_only])[0]
        self.assertGreater(float(np.dot(base, truncated)), 0.999)

    def test_semantic_ranking_is_sensible_and_batch_stable(self) -> None:
        corpus = [
            Document("a", "A dispensa de licitação é cabível em contratações de pequeno valor."),
            Document("b", "O servidor público deve observar o regime de aposentadoria."),
            Document("c", "A prestação de contas de convênios exige comprovação das despesas."),
        ]
        retriever = DenseRetriever(corpus, self.encoder)
        top = retriever.search("quando é possível dispensar licitação?", depth=3)
        self.assertEqual(top[0].key, "a")
        single = DenseRetriever(
            corpus,
            type(self.encoder)(batch_size=1, local_files_only=True),
        ).search("quando é possível dispensar licitação?", depth=3)
        self.assertEqual([i.key for i in top], [i.key for i in single])
        for a, b in zip(top, single):
            self.assertAlmostEqual(a.score, b.score, places=4)


if __name__ == "__main__":
    unittest.main()
