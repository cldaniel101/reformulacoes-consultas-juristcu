"""Auditoria estrutural do JurisTCU sem dependências externas."""

from __future__ import annotations

import csv
import hashlib
import json
from collections import Counter
from pathlib import Path
from typing import Iterable


EXPECTED_COLUMNS = {
    "doc.csv": (
        "KEY",
        "NUMACORDAO",
        "ANOACORDAO",
        "COLEGIADO",
        "AREA",
        "TEMA",
        "SUBTEMA",
        "ENUNCIADO",
        "EXCERTO",
        "NUMSUMULA",
        "DATASESSAOFORMATADA",
        "AUTORTESE",
        "FUNCAOAUTORTESE",
        "TIPOPROCESSO",
        "TIPORECURSO",
        "INDEXACAO",
        "INDEXADORESCONSOLIDADOS",
        "PARAGRAFOLC",
        "REFERENCIALEGAL",
        "PUBLICACAOAPRESENTACAO",
        "PARADIGMATICO",
    ),
    "query.csv": ("ID", "TEXT", "SOURCE"),
    "qrel.csv": ("QUERY_ID", "DOC_ID", "SCORE", "ENGINE", "RANK"),
}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        while chunk := source.read(1024 * 1024):
            digest.update(chunk)
    return digest.hexdigest()


def read_csv(path: Path) -> tuple[tuple[str, ...], list[dict[str, str]]]:
    with path.open("r", encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        columns = tuple(reader.fieldnames or ())
        return columns, list(reader)


def duplicate_values(values: Iterable[str]) -> list[str]:
    counts = Counter(values)
    return sorted(value for value, count in counts.items() if count > 1)


def audit_rows(
    documents: list[dict[str, str]],
    queries: list[dict[str, str]],
    qrels: list[dict[str, str]],
) -> dict[str, object]:
    errors: list[str] = []

    doc_ids = [row["KEY"].strip() for row in documents]
    query_ids = [row["ID"].strip() for row in queries]
    qrel_query_ids = [row["QUERY_ID"].strip() for row in qrels]
    qrel_doc_ids = [row["DOC_ID"].strip() for row in qrels]
    query_doc_pairs = [
        (row["QUERY_ID"].strip(), row["DOC_ID"].strip()) for row in qrels
    ]

    duplicate_doc_ids = duplicate_values(doc_ids)
    duplicate_query_ids = duplicate_values(query_ids)
    duplicate_qrel_pairs = duplicate_values(
        f"{query_id}\u0000{doc_id}" for query_id, doc_id in query_doc_pairs
    )
    missing_query_ids = sorted(set(qrel_query_ids) - set(query_ids))
    missing_doc_ids = sorted(set(qrel_doc_ids) - set(doc_ids))

    if "" in doc_ids:
        errors.append("Há documentos com KEY vazio.")
    if "" in query_ids:
        errors.append("Há consultas com ID vazio.")
    if duplicate_doc_ids:
        errors.append("Há KEYs de documentos duplicadas.")
    if duplicate_query_ids:
        errors.append("Há IDs de consultas duplicados.")
    if duplicate_qrel_pairs:
        errors.append("Há pares QUERY_ID/DOC_ID duplicados nos qrels.")
    if missing_query_ids:
        errors.append("Há QUERY_IDs dos qrels ausentes de query.csv.")
    if missing_doc_ids:
        errors.append("Há DOC_IDs dos qrels ausentes de doc.csv.")

    score_counts: Counter[str] = Counter()
    invalid_scores: list[str] = []
    for score in (row["SCORE"].strip() for row in qrels):
        try:
            int(score)
        except ValueError:
            invalid_scores.append(score)
        score_counts[score] += 1
    if invalid_scores:
        errors.append("Há valores de SCORE que não são inteiros.")

    judgments_per_query = Counter(qrel_query_ids)
    judgment_counts = list(judgments_per_query.values())

    return {
        "validation_passed": not errors,
        "errors": errors,
        "documents": {
            "rows": len(documents),
            "unique_keys": len(set(doc_ids)),
            "blank_keys": doc_ids.count(""),
            "duplicate_keys": duplicate_doc_ids,
        },
        "queries": {
            "rows": len(queries),
            "unique_ids": len(set(query_ids)),
            "blank_ids": query_ids.count(""),
            "duplicate_ids": duplicate_query_ids,
            "sources": dict(sorted(Counter(row["SOURCE"] for row in queries).items())),
        },
        "qrels": {
            "rows": len(qrels),
            "unique_query_ids": len(set(qrel_query_ids)),
            "unique_doc_ids": len(set(qrel_doc_ids)),
            "duplicate_query_doc_pairs": [
                value.replace("\u0000", "/") for value in duplicate_qrel_pairs
            ],
            "missing_query_ids": missing_query_ids,
            "missing_doc_ids": missing_doc_ids,
            "judgments_per_query": {
                "minimum": min(judgment_counts, default=0),
                "maximum": max(judgment_counts, default=0),
            },
            "scores": dict(
                sorted(
                    score_counts.items(),
                    key=lambda item: (
                        (0, int(item[0]))
                        if item[0].lstrip("-").isdigit()
                        else (1, item[0])
                    ),
                )
            ),
            "invalid_scores": sorted(set(invalid_scores)),
        },
    }


def audit_candidate_query_pairs(
    qrels: list[dict[str, str]],
    first_ids: Iterable[int] = range(51, 101),
    offset: int = 50,
) -> dict[str, object]:
    """Compara pares candidatos por ID sem afirmar equivalência semântica."""

    by_query: dict[str, dict[str, str]] = {}
    for row in qrels:
        by_query.setdefault(row["QUERY_ID"].strip(), {})[
            row["DOC_ID"].strip()
        ] = row["SCORE"].strip()

    comparisons: list[dict[str, object]] = []
    missing_pair_ids: list[str] = []
    for first_id in first_ids:
        second_id = first_id + offset
        first = by_query.get(str(first_id))
        second = by_query.get(str(second_id))
        if first is None or second is None:
            missing_pair_ids.append(f"{first_id}/{second_id}")
            continue
        first_docs = set(first)
        second_docs = set(second)
        comparisons.append(
            {
                "first_query_id": str(first_id),
                "second_query_id": str(second_id),
                "same_judged_document_set": first_docs == second_docs,
                "same_qrels_including_scores": first == second,
                "judged_document_intersection": len(first_docs & second_docs),
            }
        )

    intersections = [
        int(comparison["judged_document_intersection"])
        for comparison in comparisons
    ]
    return {
        "basis": "Pares candidatos definidos apenas pelo deslocamento de ID +50.",
        "pair_count": len(comparisons),
        "missing_pair_ids": missing_pair_ids,
        "same_judged_document_set_count": sum(
            bool(comparison["same_judged_document_set"])
            for comparison in comparisons
        ),
        "same_qrels_including_scores_count": sum(
            bool(comparison["same_qrels_including_scores"])
            for comparison in comparisons
        ),
        "judged_document_intersection": {
            "minimum": min(intersections, default=0),
            "maximum": max(intersections, default=0),
            "mean": (
                round(sum(intersections) / len(intersections), 2)
                if intersections
                else 0
            ),
        },
    }


def audit_dataset(raw_dir: Path) -> dict[str, object]:
    manifest_path = raw_dir / "juristcu-manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    integrity: dict[str, object] = {}
    columns: dict[str, list[str]] = {}
    loaded_rows: dict[str, list[dict[str, str]]] = {}
    schema_errors: list[str] = []

    for filename, expected_columns in EXPECTED_COLUMNS.items():
        path = raw_dir / filename
        observed_columns, rows = read_csv(path)
        columns[filename] = list(observed_columns)
        loaded_rows[filename] = rows
        if observed_columns != expected_columns:
            schema_errors.append(f"Esquema inesperado em {filename}.")

        expected_file = manifest.get("files", {}).get(filename, {})
        observed_size = path.stat().st_size
        observed_sha256 = sha256_file(path)
        integrity[filename] = {
            "bytes": observed_size,
            "sha256": observed_sha256,
            "matches_manifest": (
                observed_size == expected_file.get("bytes")
                and observed_sha256 == expected_file.get("sha256")
            ),
        }

    row_report = audit_rows(
        loaded_rows["doc.csv"],
        loaded_rows["query.csv"],
        loaded_rows["qrel.csv"],
    )
    candidate_pair_report = audit_candidate_query_pairs(loaded_rows["qrel.csv"])
    integrity_errors = [
        f"{filename} não corresponde ao manifesto."
        for filename, result in integrity.items()
        if not result["matches_manifest"]
    ]
    all_errors = schema_errors + integrity_errors + list(row_report["errors"])

    return {
        "dataset": manifest.get("dataset"),
        "resolved_revision": manifest.get("resolved_revision"),
        "validation_passed": not all_errors,
        "errors": all_errors,
        "integrity": integrity,
        "columns": columns,
        "documents": row_report["documents"],
        "queries": row_report["queries"],
        "qrels": row_report["qrels"],
        "candidate_query_pairs_51_to_100_with_101_to_150": candidate_pair_report,
    }
