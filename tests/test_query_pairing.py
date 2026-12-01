from __future__ import annotations

import sys
import unittest
from pathlib import Path


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from robustez_recuperacao.query_pairing import (  # noqa: E402
    attach_qrel_audit,
    build_candidate_pairs,
    merge_existing_reviews,
)


class QueryPairingTest(unittest.TestCase):
    def test_builds_pair_using_configured_id_offset(self) -> None:
        pairs = build_candidate_pairs(
            queries=[
                {"ID": "51", "TEXT": "termos", "SOURCE": "G2"},
                {"ID": "101", "TEXT": "Uma pergunta?", "SOURCE": "G3"},
            ],
            g2_ids=[51],
            offset=50,
        )

        self.assertEqual(len(pairs), 1)
        self.assertEqual(pairs[0]["ID_G2"], "51")
        self.assertEqual(pairs[0]["ID_G3"], "101")
        self.assertEqual(pairs[0]["REVISAO_SEMANTICA"], "PENDENTE")

    def test_rejects_missing_candidate_pair(self) -> None:
        with self.assertRaisesRegex(ValueError, "Pares candidatos ausentes"):
            build_candidate_pairs(
                queries=[{"ID": "51", "TEXT": "termos", "SOURCE": "G2"}],
                g2_ids=[51],
                offset=50,
            )

    def test_preserves_only_human_review_fields(self) -> None:
        pairs = build_candidate_pairs(
            queries=[
                {"ID": "51", "TEXT": "texto novo G2", "SOURCE": "G2"},
                {"ID": "101", "TEXT": "texto novo G3", "SOURCE": "G3"},
            ],
            g2_ids=[51],
        )
        merged = merge_existing_reviews(
            pairs,
            [
                {
                    "ID_G2": "51",
                    "TEXTO_G2": "texto antigo",
                    "ID_G3": "101",
                    "REVISAO_SEMANTICA": "duvidoso",
                    "OBSERVACOES": "Diferença de escopo.",
                    "REVISOR": "Cláudio Daniel",
                    "DATA_REVISAO": "2026-11-03",
                }
            ],
        )

        self.assertEqual(merged[0]["TEXTO_G2"], "texto novo G2")
        self.assertEqual(merged[0]["REVISAO_SEMANTICA"], "DUVIDOSO")
        self.assertEqual(merged[0]["OBSERVACOES"], "Diferença de escopo.")

    def test_attaches_qrel_correspondence_without_equating_absence_to_zero(self) -> None:
        pairs = build_candidate_pairs(
            queries=[
                {"ID": "51", "TEXT": "termos", "SOURCE": "G2"},
                {"ID": "101", "TEXT": "Uma pergunta?", "SOURCE": "G3"},
            ],
            g2_ids=[51],
        )

        audited = attach_qrel_audit(
            pairs,
            [
                {"QUERY_ID": "51", "DOC_ID": "d1", "SCORE": "3"},
                {"QUERY_ID": "51", "DOC_ID": "d2", "SCORE": "1"},
                {"QUERY_ID": "101", "DOC_ID": "d1", "SCORE": "2"},
                {"QUERY_ID": "101", "DOC_ID": "d3", "SCORE": "1"},
            ],
        )

        self.assertEqual(audited[0]["QRELS_INTERSECAO"], "1")
        self.assertEqual(audited[0]["QRELS_UNIAO"], "3")
        self.assertEqual(audited[0]["NOTAS_DIFERENTES_INTERSECAO"], "1")
        self.assertEqual(audited[0]["POSITIVOS_L1_INTERSECAO"], "1")
        self.assertEqual(audited[0]["POSITIVOS_L1_UNIAO"], "3")
        self.assertEqual(audited[0]["CONJUNTO_JULGADO_IGUAL"], "NAO")


if __name__ == "__main__":
    unittest.main()
