from __future__ import annotations

import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from robustez_recuperacao.bm25_retriever import BM25Retriever  # noqa: E402
from robustez_recuperacao.corpus import Document  # noqa: E402
from robustez_recuperacao.text_processing import tokenize  # noqa: E402


def reference_bm25_scores(
    texts: list[str], query: str, k1: float, b: float, epsilon: float
) -> list[float]:
    """Implementação independente de BM25Okapi (fórmula e piso de IDF)."""
    docs = [tokenize(text) for text in texts]
    n_docs = len(docs)
    avgdl = sum(len(doc) for doc in docs) / n_docs
    document_frequency: dict[str, int] = {}
    for doc in docs:
        for term in set(doc):
            document_frequency[term] = document_frequency.get(term, 0) + 1
    idf = {
        term: math.log(n_docs - n + 0.5) - math.log(n + 0.5)
        for term, n in document_frequency.items()
    }
    average_idf = sum(idf.values()) / len(idf)
    floor = epsilon * average_idf
    for term, value in idf.items():
        if value < 0:
            idf[term] = floor
    scores = []
    query_terms = [term for term in tokenize(query) if term in idf]
    for doc in docs:
        score = 0.0
        for term in query_terms:
            tf = doc.count(term)
            if tf == 0:
                continue
            score += idf[term] * tf * (k1 + 1) / (tf + k1 * (1 - b + b * len(doc) / avgdl))
        scores.append(score)
    return scores


CORPUS = [
    Document("10", "licitação para concessão de uso de bens públicos"),
    Document("9", "contratação direta por dispensa de licitação"),
    Document("20", "responsabilidade do gestor em convênios"),
    Document("30", "pregão eletrônico e licitação internacional de bens"),
    Document("40", "prestação de contas de convênios federais"),
    Document("50", "bens públicos cedidos a particulares"),
]


class BM25RetrieverTest(unittest.TestCase):
    def test_scores_match_independent_reference_with_fixed_parameters(self) -> None:
        retriever = BM25Retriever(CORPUS)
        self.assertEqual((retriever.k1, retriever.b, retriever.epsilon), (1.2, 0.75, 0.25))
        query = "licitação de bens públicos"
        expected = reference_bm25_scores(
            [d.text for d in CORPUS], query, k1=1.2, b=0.75, epsilon=0.25
        )
        by_key = {item.key: item.score for item in retriever.search(query, depth=100)}
        for document, score in zip(CORPUS, expected):
            if score > 0:
                self.assertAlmostEqual(by_key[document.key], score, places=9)
            else:
                self.assertNotIn(document.key, by_key)

    def test_returns_only_positive_scores_sorted_descending(self) -> None:
        ranking = BM25Retriever(CORPUS).search("convênios", depth=100)
        self.assertEqual({item.key for item in ranking}, {"20", "40"})
        self.assertTrue(all(item.score > 0 for item in ranking))
        self.assertEqual([item.rank for item in ranking], [1, 2])

    def test_depth_truncates_ranking(self) -> None:
        ranking = BM25Retriever(CORPUS).search("bens públicos licitação", depth=2)
        self.assertEqual(len(ranking), 2)

    def test_ties_are_resolved_by_key_in_lexicographic_order(self) -> None:
        corpus = [
            Document("9", "convênio federal"),
            Document("10", "convênio federal"),
            Document("100", "convênio federal"),
            Document("outro", "assunto distinto qualquer"),
            Document("mais", "tema completamente diferente"),
        ]
        ranking = BM25Retriever(corpus).search("convênio", depth=100)
        self.assertEqual([item.key for item in ranking], ["10", "100", "9"])
        self.assertEqual(len({item.score for item in ranking}), 1)

    def test_query_without_tokens_or_matches_returns_empty(self) -> None:
        retriever = BM25Retriever(CORPUS)
        self.assertEqual(retriever.search("?!"), [])
        self.assertEqual(retriever.search("inexistente"), [])

    def test_query_receives_shared_cleaning(self) -> None:
        retriever = BM25Retriever(CORPUS)
        plain = retriever.search("licitação")
        marked = retriever.search("<b>licita</b>ção &amp;")
        self.assertEqual(
            [(i.key, i.score) for i in plain], [(i.key, i.score) for i in marked]
        )

    def test_accents_are_preserved_in_matching(self) -> None:
        retriever = BM25Retriever(CORPUS)
        self.assertEqual(retriever.search("licitaçao"), [])  # sem cedilha/til correto

    def test_is_deterministic(self) -> None:
        a = BM25Retriever(CORPUS).search("bens públicos", depth=100)
        b = BM25Retriever(CORPUS).search("bens públicos", depth=100)
        self.assertEqual(a, b)

    def test_empty_corpus_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            BM25Retriever([])


RAW = Path(__file__).resolve().parents[1] / "data" / "raw"


@unittest.skipUnless((RAW / "doc.csv").exists(), "doc.csv ausente em data/raw/")
class RealCorpusAgainstReferenceTest(unittest.TestCase):
    """Confere o ranking sobre o corpus real contra a implementação independente."""

    def test_top100_matches_reference_for_sample_queries(self) -> None:
        from robustez_recuperacao.corpus import load_corpus
        from robustez_recuperacao.qrels import read_queries
        from robustez_recuperacao.text_processing import clean_text

        documents = load_corpus(RAW / "doc.csv")
        retriever = BM25Retriever(documents)
        texts = {q["ID"]: q["TEXT"] for q in read_queries(RAW / "query.csv")}
        for query_id in ("1", "51", "101"):
            query = clean_text(texts[query_id])
            expected = reference_bm25_scores(
                [d.text for d in documents], query, k1=1.2, b=0.75, epsilon=0.25
            )
            order = sorted(
                (i for i, s in enumerate(expected) if s > 0),
                key=lambda i: (-round(expected[i], 9), documents[i].key),
            )[:10]
            ranking = retriever.search(query, depth=100)
            by_key = {item.key: item.score for item in ranking}
            for index in order:
                self.assertIn(documents[index].key, by_key)
                self.assertAlmostEqual(by_key[documents[index].key], expected[index], places=7)
            self.assertEqual(
                {d.key for i, d in enumerate(documents) if expected[i] > 0} >= set(by_key), True
            )
            self.assertEqual(len(ranking), min(100, sum(1 for s in expected if s > 0)))

if __name__ == "__main__":
    unittest.main()
