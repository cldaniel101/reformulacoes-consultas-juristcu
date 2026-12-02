from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from robustez_recuperacao.corpus import (  # noqa: E402
    Document,
    corpus_fingerprint,
    duplicate_text_groups,
    load_corpus,
    write_clean_corpus,
)


def _write_doc_csv(path: Path, rows: list[tuple[str, str, str]]) -> None:
    lines = ["KEY,ENUNCIADO,EXCERTO"]
    for key, enunciado, excerto in rows:
        lines.append(f'"{key}","{enunciado}","{excerto}"')
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


class CorpusTest(unittest.TestCase):
    def test_load_uses_only_enunciado_and_cleans_it(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "doc.csv"
            _write_doc_csv(path, [("1", "<b>Texto</b> &amp; mais", "EXCERTO IGNORADO")])
            documents = load_corpus(path)
        self.assertEqual(documents, [Document("1", "Texto & mais")])

    def test_keys_are_preserved_exactly(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "doc.csv"
            _write_doc_csv(path, [("007", "a", ""), ("10", "b", "")])
            self.assertEqual([d.key for d in load_corpus(path)], ["007", "10"])

    def test_duplicate_or_blank_keys_are_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "doc.csv"
            _write_doc_csv(path, [("1", "a", ""), ("1", "b", "")])
            with self.assertRaises(ValueError):
                load_corpus(path)
            _write_doc_csv(path, [("", "a", "")])
            with self.assertRaises(ValueError):
                load_corpus(path)
            _write_doc_csv(path, [(" 1", "a", "")])
            with self.assertRaises(ValueError):
                load_corpus(path)

    def test_fingerprint_changes_with_text_or_key(self) -> None:
        base = [Document("1", "a"), Document("2", "b")]
        self.assertEqual(corpus_fingerprint(base), corpus_fingerprint(list(base)))
        self.assertNotEqual(
            corpus_fingerprint(base), corpus_fingerprint([Document("1", "a"), Document("2", "c")])
        )
        self.assertNotEqual(
            corpus_fingerprint(base), corpus_fingerprint([Document("1", "a"), Document("3", "b")])
        )

    def test_duplicate_text_groups_keep_documents_distinct(self) -> None:
        documents = [
            Document("9", "igual"),
            Document("10", "igual"),
            Document("5", "único"),
        ]
        self.assertEqual(duplicate_text_groups(documents), {"igual": ["10", "9"]})

    def test_write_clean_corpus_round_trip(self) -> None:
        documents = [Document("1", 'com "aspas", vírgula'), Document("2", "ação")]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "out" / "corpus.csv"
            write_clean_corpus(documents, path)
            text = path.read_text(encoding="utf-8")
        self.assertIn("KEY,ENUNCIADO_LIMPO", text)
        self.assertIn("ação", text)


if __name__ == "__main__":
    unittest.main()
