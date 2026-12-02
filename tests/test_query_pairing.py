from __future__ import annotations

import sys
import unittest
from pathlib import Path


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from robustez_recuperacao.query_pairing import (  # noqa: E402
    attach_qrel_audit,
    build_candidate_pairs,
    merge_existing_reviews,
    validate_validation_artifacts,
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

    def test_validates_human_reviews_and_short_stage_eligibility(self) -> None:
        pairs = build_candidate_pairs(
            queries=[
                {"ID": "51", "TEXT": "termos um", "SOURCE": "G2"},
                {"ID": "52", "TEXT": "termos dois", "SOURCE": "G2"},
                {"ID": "101", "TEXT": "Pergunta um?", "SOURCE": "G3"},
                {"ID": "102", "TEXT": "Pergunta dois?", "SOURCE": "G3"},
            ],
            g2_ids=[51, 52],
        )
        pairs[0]["REVISAO_SEMANTICA"] = "EQUIVALENTE"
        pairs[1]["REVISAO_SEMANTICA"] = "DUVIDOSO"
        human_rows = [
            {
                "NUMERO_PAR": "1",
                "ID_G2": "51",
                "ID_G3": "101",
                "REVISAO_HUMANA": "EQUIVALENTE",
                "REVISOR": "Cláudio Daniel",
                "DATA_SUBMISSAO": "2026-12-01",
            },
            {
                "NUMERO_PAR": "2",
                "ID_G2": "52",
                "ID_G3": "102",
                "REVISAO_HUMANA": "DUVIDOSO",
                "REVISOR": "Cláudio Daniel",
                "DATA_SUBMISSAO": "2026-12-01",
            },
        ]
        derived_rows = [
            {
                "NUMERO_PAR": "2",
                "ID_G2": "52",
                "ID_G3": "102",
                "ID_VARIANTE": "G3_102_CURTA_DERIVADA",
                "NOVA_VARIANTE": "termos derivados dois",
                "REVISAO_HUMANA": "EQUIVALENTE",
                "REVISOR": "Cláudio Daniel",
                "DATA_SUBMISSAO": "2026-12-01",
                "ORIGEM": "DERIVADA_G3",
                "QRELS_REFERENCIA": "102",
            }
        ]
        eligibility_rows = [
            {
                "NUMERO_PAR": "1",
                "ID_G2": "51",
                "ID_G3": "101",
                "TRIAGEM_ASSISTIDA": "EQUIVALENTE",
                "REVISAO_HUMANA_G2": "EQUIVALENTE",
                "ID_VARIANTE_CURTA": "51",
                "ORIGEM_VARIANTE_CURTA": "G2_OFICIAL",
                "REVISAO_VARIANTE_CURTA": "EQUIVALENTE",
                "QRELS_PRINCIPAL_ID": "101",
                "ELEGIVEL_ETAPA_CURTA": "SIM",
                "ELEGIVEL_CRUZADA_G2_G3": "SIM",
                "QRELS_SENSIBILIDADE_ID": "51",
                "ELEGIVEL_SUBCONJUNTO_CONCORDANTE_37": "SIM",
                "STATUS_PRINCIPAL_COMPLETO": "PENDENTE_VARIANTES_COLOQUIAL_E_RUIDO",
            },
            {
                "NUMERO_PAR": "2",
                "ID_G2": "52",
                "ID_G3": "102",
                "TRIAGEM_ASSISTIDA": "DUVIDOSO",
                "REVISAO_HUMANA_G2": "DUVIDOSO",
                "ID_VARIANTE_CURTA": "G3_102_CURTA_DERIVADA",
                "ORIGEM_VARIANTE_CURTA": "DERIVADA_G3",
                "REVISAO_VARIANTE_CURTA": "EQUIVALENTE",
                "QRELS_PRINCIPAL_ID": "102",
                "ELEGIVEL_ETAPA_CURTA": "SIM",
                "ELEGIVEL_CRUZADA_G2_G3": "NAO",
                "QRELS_SENSIBILIDADE_ID": "",
                "ELEGIVEL_SUBCONJUNTO_CONCORDANTE_37": "NAO",
                "STATUS_PRINCIPAL_COMPLETO": "PENDENTE_VARIANTES_COLOQUIAL_E_RUIDO",
            },
        ]

        summary = validate_validation_artifacts(
            pairs, human_rows, derived_rows, eligibility_rows
        )

        self.assertEqual(summary["human_equivalent"], 1)
        self.assertEqual(summary["human_doubtful"], 1)
        self.assertEqual(summary["derived_count"], 1)
        self.assertEqual(summary["short_eligible"], 2)
        self.assertEqual(summary["cross_eligible"], 1)
        self.assertEqual(summary["concordant_eligible"], 1)
        self.assertEqual(summary["full_pending"], 2)


if __name__ == "__main__":
    unittest.main()
