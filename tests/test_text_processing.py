from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from robustez_recuperacao.text_processing import (  # noqa: E402
    clean_text,
    strip_html,
    tokenize,
)


class CleanTextTest(unittest.TestCase):
    def test_removes_inline_tags_without_splitting_words(self) -> None:
        self.assertEqual(clean_text("<b>N</b>ão compete"), "Não compete")
        self.assertEqual(clean_text("<i>capu</i>t"), "caput")

    def test_block_tags_separate_text(self) -> None:
        self.assertEqual(clean_text("um<p>dois</p>três"), "um dois três")
        self.assertEqual(clean_text("a<br>b"), "a b")
        self.assertEqual(
            clean_text("<table><tr><td>x</td><td>y</td></tr></table>"), "x y"
        )

    def test_removes_custom_tags_with_attributes(self) -> None:
        raw = 'conforme <acordao_decisao_tcu colegiado="Plenário" numero="1">Acórdão 1/2001</acordao_decisao_tcu>, de'
        self.assertEqual(clean_text(raw), "conforme Acórdão 1/2001, de")

    def test_interprets_entities_after_tag_removal(self) -> None:
        self.assertEqual(clean_text("a &amp; b &lt;b&gt; &eacute;"), "a & b <b> é")
        self.assertEqual(clean_text("1&nbsp;000"), "1 000")

    def test_normalizes_unicode_to_nfc(self) -> None:
        decomposed = "licitac\u0327a\u0303o"  # c + cedilha, a + til combinantes
        self.assertEqual(clean_text(decomposed), "licitação")

    def test_normalizes_whitespace(self) -> None:
        self.assertEqual(clean_text("  a \n\t b\u00a0 c  "), "a b c")

    def test_preserves_accents_numbers_acronyms_and_negations(self) -> None:
        text = "Não é vedada a contratação (Lei 14.133/2021, art. 75) pelo TCU."
        self.assertEqual(clean_text(text), text)

    def test_does_not_correct_spelling(self) -> None:
        self.assertEqual(clean_text("licitaçao"), "licitaçao")

    def test_text_without_markup_is_untouched_by_strip_html(self) -> None:
        self.assertEqual(strip_html("a  b"), "a  b")

    def test_is_idempotent(self) -> None:
        once = clean_text("<b>N</b>ão &amp; sim<p>x</p>")
        self.assertEqual(clean_text(once), once)


class TokenizeTest(unittest.TestCase):
    def test_lowercases_and_splits_on_non_word_characters(self) -> None:
        self.assertEqual(
            tokenize("Licitação, Pregão-Eletrônico!"),
            ["licitação", "pregão", "eletrônico"],
        )

    def test_keeps_accents_numbers_and_negations(self) -> None:
        self.assertEqual(
            tokenize("Não 14.133/2021"), ["não", "14", "133", "2021"]
        )

    def test_keeps_stopwords(self) -> None:
        self.assertEqual(tokenize("de a o"), ["de", "a", "o"])

    def test_empty_when_no_word_characters(self) -> None:
        self.assertEqual(tokenize("?! -- "), [])


if __name__ == "__main__":
    unittest.main()
