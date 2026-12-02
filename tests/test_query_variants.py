from __future__ import annotations

import sys
import unittest
from pathlib import Path


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from robustez_recuperacao.query_variants import validate_variant_rows  # noqa: E402


def _query_rows() -> list[dict[str, str]]:
    return [
        {"ID": str(query_id), "TEXT": f"Consulta original número {query_id}?"}
        for query_id in range(101, 151)
    ]


def _variant_rows() -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    for query_id in range(101, 151):
        original = f"Consulta original número {query_id}?"
        common = {
            "ID_G3": str(query_id),
            "TEXTO_G3": original,
            "ORIGEM": "DERIVADA_G3",
            "QRELS_REFERENCIA": str(query_id),
            "PRESERVA_INTENCAO": "SIM",
            "PRESERVA_ENTIDADES": "SIM",
            "PRESERVA_CONDICOES": "SIM",
            "PRESERVA_EXCECOES": "SIM",
            "PRESERVA_ESCOPO": "SIM",
            "PRESERVA_POLARIDADE": "SIM",
            "REVISAO_SEMANTICA": "EQUIVALENTE",
            "TIPO_REVISAO": "ASSISTIDA_NAO_HUMANA",
            "REVISOR": "Codex",
            "DATA_REVISAO": "2026-12-01",
            "JUSTIFICATIVA": "Preserva os elementos materiais.",
            "ELEGIVEL_APOS_REVISAO_ASSISTIDA": "SIM",
            "VALIDACAO_HUMANA": "PENDENTE",
        }
        rows.append(
            {
                **common,
                "ID_VARIANTE": f"G3_{query_id}_COLOQUIAL_DERIVADA",
                "TIPO_VARIANTE": "COLOQUIAL",
                "TEXTO_VARIANTE": f"Como fica a consulta original número {query_id}?",
                "OPERACAO_RUIDO": "",
                "TERMO_ORIGINAL": "",
                "TERMO_PERTURBADO": "",
            }
        )
        rows.append(
            {
                **common,
                "ID_VARIANTE": f"G3_{query_id}_RUIDO_DERIVADA",
                "TIPO_VARIANTE": "RUIDO_ORTOGRAFICO",
                "TEXTO_VARIANTE": f"Consuta original número {query_id}?",
                "OPERACAO_RUIDO": "DELECAO_CARACTERE",
                "TERMO_ORIGINAL": "Consulta",
                "TERMO_PERTURBADO": "Consuta",
            }
        )
    return rows


class QueryVariantsTest(unittest.TestCase):
    def test_validates_complete_assisted_review(self) -> None:
        summary = validate_variant_rows(_variant_rows(), _query_rows())

        self.assertEqual(summary["total"], 100)
        self.assertEqual(summary["coloquiais"], 50)
        self.assertEqual(summary["ruidos_ortograficos"], 50)
        self.assertEqual(summary["validacao_humana_pendente"], 100)

    def test_rejects_noise_in_more_than_one_token(self) -> None:
        rows = _variant_rows()
        rows[1]["TEXTO_VARIANTE"] = "Consuta orignal número 101?"

        with self.assertRaisesRegex(ValueError, "exatamente um token"):
            validate_variant_rows(rows, _query_rows())

    def test_rejects_false_human_validation(self) -> None:
        rows = _variant_rows()
        rows[0]["VALIDACAO_HUMANA"] = "CONCLUIDA"

        with self.assertRaisesRegex(ValueError, "Registro de revisão inválido"):
            validate_variant_rows(rows, _query_rows())

    def test_rejects_mislabeled_noise_operation(self) -> None:
        rows = _variant_rows()
        rows[1]["OPERACAO_RUIDO"] = "TRANSPOSICAO_ADJACENTE"

        with self.assertRaisesRegex(ValueError, "não corresponde aos termos"):
            validate_variant_rows(rows, _query_rows())


if __name__ == "__main__":
    unittest.main()
