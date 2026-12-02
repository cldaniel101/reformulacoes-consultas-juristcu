from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from robustez_recuperacao.bm25_retriever import RankedDocument  # noqa: E402
from robustez_recuperacao.evaluation import QueryEvaluation  # noqa: E402
from robustez_recuperacao.variant_experiment import (  # noqa: E402
    VARIANT_ORDER,
    compute_paired_preliminary_summary,
    load_v2_manifest_specs,
)

ROOT = Path(__file__).resolve().parents[1]
SPEC_V1 = ROOT / "data" / "manifests" / "conjunto-experimental-v1.json"
SPEC_V2 = ROOT / "data" / "manifests" / "conjunto-experimental-v2.json"
RAW = ROOT / "data" / "raw"


class VariantExperimentTest(unittest.TestCase):
    def test_paired_preliminary_summary_handles_deltas_relative_and_zero_ref(self) -> None:
        manifest = {
            "101": {
                "ID_NECESSIDADE_G3": "101",
                "TIPO_VARIANTE": "ORIGINAL_G3",
                "ORIGEM": "G3_OFICIAL",
                "ELEGIVEL_SENSIBILIDADE_G2": "SIM",
            },
            "51": {
                "ID_NECESSIDADE_G3": "101",
                "TIPO_VARIANTE": "CURTA",
                "ORIGEM": "G2_OFICIAL",
                "ELEGIVEL_SENSIBILIDADE_G2": "SIM",
            },
            "102": {
                "ID_NECESSIDADE_G3": "102",
                "TIPO_VARIANTE": "ORIGINAL_G3",
                "ORIGEM": "G3_OFICIAL",
                "ELEGIVEL_SENSIBILIDADE_G2": "NAO",
            },
            "G3_102_CURTA_DERIVADA": {
                "ID_NECESSIDADE_G3": "102",
                "TIPO_VARIANTE": "CURTA",
                "ORIGEM": "DERIVADA_G3",
                "ELEGIVEL_SENSIBILIDADE_G2": "NAO",
            },
        }
        evals = [
            QueryEvaluation(
                "101", "101", "G3", "ORIGINAL_G3", 10, 15, 5, 3,
                {"nDCG@10": 0.8, "Recall@10": 0.4, "RR@10": 1.0, "Judged@10": 0.5, "Recall@10_rel2": 0.5, "RR@10_rel2": 1.0},
                True, "",
            ),
            QueryEvaluation(
                "51", "101", "G3", "CURTA", 10, 15, 5, 3,
                {"nDCG@10": 0.6, "Recall@10": 0.3, "RR@10": 0.5, "Judged@10": 0.4, "Recall@10_rel2": 0.4, "RR@10_rel2": 0.5},
                True, "",
            ),
            # Referência zero em 102 -> variação relativa por necessidade deve ser None!
            QueryEvaluation(
                "102", "102", "G3", "ORIGINAL_G3", 10, 15, 5, 3,
                {"nDCG@10": 0.0, "Recall@10": 0.0, "RR@10": 0.0, "Judged@10": 0.2, "Recall@10_rel2": 0.0, "RR@10_rel2": 0.0},
                True, "",
            ),
            QueryEvaluation(
                "G3_102_CURTA_DERIVADA", "102", "G3", "CURTA", 10, 15, 5, 3,
                {"nDCG@10": 0.2, "Recall@10": 0.1, "RR@10": 0.5, "Judged@10": 0.3, "Recall@10_rel2": 0.1, "RR@10_rel2": 0.5},
                True, "",
            ),
        ]
        rankings = {
            "101": [RankedDocument(i, f"d{i}", 10.0 - i) for i in range(1, 11)],
            "51": [RankedDocument(i, f"d{i}" if i <= 6 else f"x{i}", 10.0 - i) for i in range(1, 11)],
            "102": [RankedDocument(i, f"a{i}", 10.0 - i) for i in range(1, 11)],
            "G3_102_CURTA_DERIVADA": [RankedDocument(i, f"b{i}", 10.0 - i) for i in range(1, 11)],
        }
        agg, paired = compute_paired_preliminary_summary(
            run_id="r1",
            method="BM25",
            evaluations=evals,
            rankings=rankings,
            manifest_by_query_id=manifest,
        )
        by_var = {r["variant"]: r for r in agg}
        curta = by_var["CURTA"]
        self.assertEqual(curta["n_needs"], 2)
        self.assertAlmostEqual(curta["delta_nDCG@10_mean"], 0.0, places=12)
        # Apenas 101 tem referência positiva: (-0.2 / 0.8) = -0.25
        self.assertEqual(curta["rel_delta_nDCG@10_n_pos_ref"], 1)
        self.assertAlmostEqual(curta["rel_delta_nDCG@10_mean_pos_ref"], -0.25, places=12)
        self.assertAlmostEqual(curta["overlap@10_vs_G3_mean"], 0.3, places=12)
        self.assertEqual(curta["n_needs_ndcg_improved"], 1)
        self.assertEqual(curta["n_needs_ndcg_degraded"], 1)
        self.assertEqual(curta["n_needs_ndcg_tied"], 0)

        row_102_curta = next(r for r in paired if r["query_id"] == "G3_102_CURTA_DERIVADA")
        self.assertIsNone(row_102_curta["rel_delta_nDCG@10"])

    @unittest.skipUnless(
        (RAW / "doc.csv").exists() and SPEC_V1.exists() and SPEC_V2.exists(),
        "dados brutos ou snapshots ausentes",
    )
    def test_v1_is_rejected_and_v2_loads_200_specs(self) -> None:
        with self.assertRaises(ValueError):
            load_v2_manifest_specs(root=ROOT, spec_json_path=SPEC_V1)

        specs, manifest_by_qid, freeze = load_v2_manifest_specs(
            root=ROOT, spec_json_path=SPEC_V2
        )
        self.assertEqual(freeze["freeze_id"], "juristcu-reformulacoes-v2")
        self.assertEqual(len(specs), 200)
        self.assertEqual(len(manifest_by_qid), 200)
        for variant in VARIANT_ORDER:
            subset = [s for s in specs if s.variant == variant]
            self.assertEqual(len(subset), 50)
            self.assertTrue(all(s.group == "G3" for s in subset))
            self.assertTrue(all(101 <= int(s.qrels_id) <= 150 for s in subset))


if __name__ == "__main__":
    unittest.main()
