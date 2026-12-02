"""Execução e agregação preliminar sobre o snapshot congelado `juristcu-reformulacoes-v2`.

Carrega o manifesto de 200 formulações (50 necessidades × 4 variantes:
`ORIGINAL_G3`, `CURTA`, `COLOQUIAL` e `RUIDO_ORTOGRAFICO`), valida integralmente
o snapshot via :func:`validate_experimental_freeze`, exige liberação humana
concluída (`comparison_ready == True`), constrói os :class:`QuerySpec` apontando
para os qrels fixos de G3 (`QRELS_PRINCIPAL_ID`) e calcula os resumos pareados
preliminares (diferença absoluta contra `ORIGINAL_G3`, variação relativa
secundária somente para referência positiva, `Judged@10` e `Overlap@10`).

Escopo deliberado (Caminho B — relatório parcial do TCC I): **não** inclui
bootstrap/intervalos de confiança, avaliação cruzada G2/G3 (Braço C) nem análise
condensada aos julgados, que permanecem reservados ao TCC II.
"""

from __future__ import annotations

import csv
import statistics
from collections.abc import Mapping, Sequence
from pathlib import Path

from robustez_recuperacao.bm25_retriever import RankedDocument
from robustez_recuperacao.evaluation import (
    CUTOFF,
    PER_QUERY_METRICS,
    QueryEvaluation,
    overlap_at_k,
)
from robustez_recuperacao.experimental_freeze import validate_experimental_freeze
from robustez_recuperacao.qrels import QuerySpec

VARIANT_ORDER = ("ORIGINAL_G3", "CURTA", "COLOQUIAL", "RUIDO_ORTOGRAFICO")
CENTRAL_PAIR_METRICS = ("nDCG@10", "Recall@10", "RR@10", "Judged@10")

PAIRED_NEED_FIELDS = (
    "run_id",
    "method",
    "need_id",
    "variant",
    "query_id",
    "origin",
    "qrels_id",
    "eligible_sensitivity_g2",
    "ranking_length",
    "nDCG@10",
    "Recall@10",
    "RR@10",
    "Judged@10",
    "Recall@10_rel2",
    "RR@10_rel2",
    "ref_nDCG@10",
    "ref_Recall@10",
    "ref_RR@10",
    "ref_Judged@10",
    "delta_nDCG@10",
    "delta_Recall@10",
    "delta_RR@10",
    "delta_Judged@10",
    "rel_delta_nDCG@10",
    "rel_delta_Recall@10",
    "rel_delta_RR@10",
    "overlap@10_vs_G3",
)

PRELIMINARY_AGGREGATE_FIELDS = (
    "run_id",
    "method",
    "variant",
    "n_needs",
    "n_excluded",
    "nDCG@10_mean",
    "nDCG@10_stdev",
    "Recall@10_mean",
    "Recall@10_stdev",
    "MRR@10_mean",
    "MRR@10_stdev",
    "Judged@10_mean",
    "Judged@10_stdev",
    "Recall@10_rel2_mean",
    "MRR@10_rel2_mean",
    "delta_nDCG@10_mean",
    "delta_nDCG@10_stdev",
    "delta_Recall@10_mean",
    "delta_Recall@10_stdev",
    "delta_MRR@10_mean",
    "delta_MRR@10_stdev",
    "delta_Judged@10_mean",
    "rel_delta_nDCG@10_mean_pos_ref",
    "rel_delta_nDCG@10_n_pos_ref",
    "rel_delta_nDCG@10_ratio_of_means",
    "rel_delta_Recall@10_ratio_of_means",
    "rel_delta_MRR@10_ratio_of_means",
    "overlap@10_vs_G3_mean",
    "overlap@10_vs_G3_stdev",
    "n_needs_ndcg_improved",
    "n_needs_ndcg_degraded",
    "n_needs_ndcg_tied",
)


def load_v2_manifest_specs(
    *,
    root: Path,
    spec_json_path: Path,
) -> tuple[list[QuerySpec], dict[str, dict[str, str]], dict[str, object]]:
    """Valida o snapshot congelado liberado e retorna os `QuerySpec` das 200 formulações."""
    freeze_report = validate_experimental_freeze(root, spec_json_path)
    if not freeze_report.get("comparison_ready"):
        raise ValueError(
            f"Snapshot {freeze_report.get('freeze_id')} não está liberado para comparação "
            f"(comparison_release={freeze_report.get('comparison_release')!r})."
        )

    import json

    spec_data = json.loads(spec_json_path.read_text(encoding="utf-8"))
    manifest_path = root / spec_data["queries"]["manifest"]["path"]
    with manifest_path.open("r", encoding="utf-8-sig", newline="") as source:
        rows = list(csv.DictReader(source))

    order_index = {name: i for i, name in enumerate(VARIANT_ORDER)}
    rows.sort(
        key=lambda r: (
            int(r["ID_NECESSIDADE_G3"]),
            order_index[r["TIPO_VARIANTE"]],
        )
    )

    specs: list[QuerySpec] = []
    manifest_by_query_id: dict[str, dict[str, str]] = {}
    for row in rows:
        if row["STATUS_CONJUNTO_COMPLETO"] != "ELEGIVEL":
            raise ValueError(
                f"Linha não elegível no manifesto liberado: {row['ID_VARIANTE']}"
            )
        query_id = row["ID_VARIANTE"]
        if query_id in manifest_by_query_id:
            raise ValueError(f"ID_VARIANTE duplicado: {query_id}")
        manifest_by_query_id[query_id] = dict(row)
        specs.append(
            QuerySpec(
                query_id=query_id,
                text=row["TEXTO"],
                qrels_id=row["QRELS_PRINCIPAL_ID"],
                group="G3",
                variant=row["TIPO_VARIANTE"],
            )
        )
    return specs, manifest_by_query_id, freeze_report


def compute_paired_preliminary_summary(
    *,
    run_id: str,
    method: str,
    evaluations: Sequence[QueryEvaluation],
    rankings: Mapping[str, Sequence[RankedDocument]],
    manifest_by_query_id: Mapping[str, Mapping[str, str]],
) -> tuple[list[dict[str, object]], list[dict[str, object]]]:
    """Calcula deltas pareados por necessidade e tabela preliminar agregada por variante."""
    eval_by_qid = {ev.query_id: ev for ev in evaluations}
    # Indexa a âncora ORIGINAL_G3 por ID_NECESSIDADE_G3.
    anchor_qid_by_need: dict[str, str] = {}
    for qid, meta in manifest_by_query_id.items():
        if meta["TIPO_VARIANTE"] == "ORIGINAL_G3":
            anchor_qid_by_need[meta["ID_NECESSIDADE_G3"]] = qid

    paired_rows: list[dict[str, object]] = []
    rows_by_variant: dict[str, list[dict[str, object]]] = {v: [] for v in VARIANT_ORDER}

    for ev in evaluations:
        meta = manifest_by_query_id[ev.query_id]
        need_id = meta["ID_NECESSIDADE_G3"]
        variant = meta["TIPO_VARIANTE"]
        anchor_qid = anchor_qid_by_need[need_id]
        anchor_ev = eval_by_qid[anchor_qid]

        def _rel_delta(val: float, ref: float) -> float | None:
            return ((val - ref) / ref) if ref > 0.0 else None

        ov = overlap_at_k(rankings[ev.query_id], rankings[anchor_qid], k=CUTOFF)
        row: dict[str, object] = {
            "run_id": run_id,
            "method": method,
            "need_id": need_id,
            "variant": variant,
            "query_id": ev.query_id,
            "origin": meta["ORIGEM"],
            "qrels_id": ev.qrels_id,
            "eligible_sensitivity_g2": meta["ELEGIVEL_SENSIBILIDADE_G2"],
            "ranking_length": ev.ranking_length,
            "nDCG@10": ev.metrics["nDCG@10"],
            "Recall@10": ev.metrics["Recall@10"],
            "RR@10": ev.metrics["RR@10"],
            "Judged@10": ev.metrics["Judged@10"],
            "Recall@10_rel2": ev.metrics["Recall@10_rel2"],
            "RR@10_rel2": ev.metrics["RR@10_rel2"],
            "ref_nDCG@10": anchor_ev.metrics["nDCG@10"],
            "ref_Recall@10": anchor_ev.metrics["Recall@10"],
            "ref_RR@10": anchor_ev.metrics["RR@10"],
            "ref_Judged@10": anchor_ev.metrics["Judged@10"],
            "delta_nDCG@10": ev.metrics["nDCG@10"] - anchor_ev.metrics["nDCG@10"],
            "delta_Recall@10": ev.metrics["Recall@10"] - anchor_ev.metrics["Recall@10"],
            "delta_RR@10": ev.metrics["RR@10"] - anchor_ev.metrics["RR@10"],
            "delta_Judged@10": ev.metrics["Judged@10"] - anchor_ev.metrics["Judged@10"],
            "rel_delta_nDCG@10": _rel_delta(
                ev.metrics["nDCG@10"], anchor_ev.metrics["nDCG@10"]
            ),
            "rel_delta_Recall@10": _rel_delta(
                ev.metrics["Recall@10"], anchor_ev.metrics["Recall@10"]
            ),
            "rel_delta_RR@10": _rel_delta(ev.metrics["RR@10"], anchor_ev.metrics["RR@10"]),
            "overlap@10_vs_G3": ov,
        }
        if not ev.included:
            raise ValueError(
                f"Necessidade {need_id}/{variant} sem relevantes SCORE >= 1; "
                "exige exclusão explícita sincronizada entre métodos."
            )
        paired_rows.append(row)
        rows_by_variant[variant].append(row)

    def _mean(vals: Sequence[float]) -> float | None:
        return statistics.fmean(vals) if vals else None

    def _stdev(vals: Sequence[float]) -> float | None:
        return statistics.stdev(vals) if len(vals) > 1 else None

    anchor_rows = rows_by_variant["ORIGINAL_G3"]
    anchor_ndcg_mean = statistics.fmean(float(r["nDCG@10"]) for r in anchor_rows)
    anchor_recall_mean = statistics.fmean(float(r["Recall@10"]) for r in anchor_rows)
    anchor_mrr_mean = statistics.fmean(float(r["RR@10"]) for r in anchor_rows)

    agg_rows: list[dict[str, object]] = []
    for variant in VARIANT_ORDER:
        items = rows_by_variant[variant]
        if not items:
            continue
        ndcgs = [float(r["nDCG@10"]) for r in items]
        recalls = [float(r["Recall@10"]) for r in items]
        rrs = [float(r["RR@10"]) for r in items]
        judgeds = [float(r["Judged@10"]) for r in items]
        recalls2 = [float(r["Recall@10_rel2"]) for r in items]
        rrs2 = [float(r["RR@10_rel2"]) for r in items]
        d_ndcg = [float(r["delta_nDCG@10"]) for r in items]
        d_recall = [float(r["delta_Recall@10"]) for r in items]
        d_rr = [float(r["delta_RR@10"]) for r in items]
        d_judged = [float(r["delta_Judged@10"]) for r in items]
        rel_ndcg = [
            float(r["rel_delta_nDCG@10"])
            for r in items
            if r["rel_delta_nDCG@10"] is not None
        ]
        ovs = [float(r["overlap@10_vs_G3"]) for r in items]

        improved = sum(1 for x in d_ndcg if x > 1e-12)
        degraded = sum(1 for x in d_ndcg if x < -1e-12)
        tied = len(d_ndcg) - improved - degraded

        agg_rows.append(
            {
                "run_id": run_id,
                "method": method,
                "variant": variant,
                "n_needs": len(items),
                "n_excluded": 0,
                "nDCG@10_mean": _mean(ndcgs),
                "nDCG@10_stdev": _stdev(ndcgs),
                "Recall@10_mean": _mean(recalls),
                "Recall@10_stdev": _stdev(recalls),
                "MRR@10_mean": _mean(rrs),
                "MRR@10_stdev": _stdev(rrs),
                "Judged@10_mean": _mean(judgeds),
                "Judged@10_stdev": _stdev(judgeds),
                "Recall@10_rel2_mean": _mean(recalls2),
                "MRR@10_rel2_mean": _mean(rrs2),
                "delta_nDCG@10_mean": _mean(d_ndcg),
                "delta_nDCG@10_stdev": _stdev(d_ndcg),
                "delta_Recall@10_mean": _mean(d_recall),
                "delta_Recall@10_stdev": _stdev(d_recall),
                "delta_MRR@10_mean": _mean(d_rr),
                "delta_MRR@10_stdev": _stdev(d_rr),
                "delta_Judged@10_mean": _mean(d_judged),
                "rel_delta_nDCG@10_mean_pos_ref": _mean(rel_ndcg),
                "rel_delta_nDCG@10_n_pos_ref": len(rel_ndcg),
                "rel_delta_nDCG@10_ratio_of_means": (
                    (_mean(d_ndcg) / anchor_ndcg_mean) if anchor_ndcg_mean > 0 else None
                ),
                "rel_delta_Recall@10_ratio_of_means": (
                    (_mean(d_recall) / anchor_recall_mean)
                    if anchor_recall_mean > 0
                    else None
                ),
                "rel_delta_MRR@10_ratio_of_means": (
                    (_mean(d_rr) / anchor_mrr_mean) if anchor_mrr_mean > 0 else None
                ),
                "overlap@10_vs_G3_mean": _mean(ovs),
                "overlap@10_vs_G3_stdev": _stdev(ovs),
                "n_needs_ndcg_improved": improved,
                "n_needs_ndcg_degraded": degraded,
                "n_needs_ndcg_tied": tied,
            }
        )

    return agg_rows, paired_rows
