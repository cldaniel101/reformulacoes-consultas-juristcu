"""Validação independente dos retrievers Dense e Hybrid e de sua compatibilidade
com o pipeline de avaliação.

Este módulo executa verificações objetivas e auditáveis (sem produzir novos
resultados comparativos sobre reformulações):

1. **Proveniência e paridade entre métodos:** confere integridade SHA-256 de
   todos os artefatos listados em `run_manifest.json`, igualdade de
   `clean_corpus_sha256`, revisão do dataset, contagem de documentos e
   reutilização exata dos embeddings do Dense pelo Hybrid.
2. **Invariantes dos rankings (`ranking.csv` e `ranking_top10.csv`):** esquema,
   `validate_rankings` (profundidade, posições contíguas, `KEY`s válidas,
   unicidade, ordenação não crescente e desempate por `KEY`), igualdade exata
   do prefixo top-10, limites de *score*, consistência de `qrels_score` e
   `judgment_status` e igualdade de *score* entre documentos com `ENUNCIADO`
   idêntico no Dense.
3. **Recálculo matemático independente dos rankings:**
   * **Hybrid:** recalcula a fusão RRF (`k = 60`, pesos iguais, aritmética
     racional exata) diretamente a partir dos `ranking.csv` oficiais de BM25 e
     Dense, verificando igualdade de `(rank, key, score)` em todas as consultas;
   * **Dense (opcionalmente com o modelo real):** confere a matriz de embeddings
     em *cache* (Float32, 768d, norma L2) e recalcula por produto escalar exato
     as consultas oficiais, verificando igualdade de `(rank, key)` e tolerância
     numérica de *score*.
4. **Compatibilidade com o pipeline de avaliação:** recalcula em Python puro
   (sem `ir-measures`/`pytrec_eval`) `nDCG@10`, `Recall@10`, `RR@10`,
   `Judged@10`, `Recall@10_rel2` e `RR@10_rel2`, compara contra `evaluate_run`,
   contra os CSVs em `results/runs/` e contra as tabelas versionadas em
   `results/`, além de conferir `Overlap@10` e a compatibilidade de
   `DenseRetriever` e `HybridRetriever` com `QuerySpec(query_id != qrels_id)`.
"""

from __future__ import annotations

import csv
import json
import math
import statistics
from collections.abc import Mapping, Sequence
from fractions import Fraction
from pathlib import Path

import numpy as np

from robustez_recuperacao.bm25_retriever import RankedDocument
from robustez_recuperacao.corpus import Document, corpus_fingerprint, load_corpus
from robustez_recuperacao.dense_retriever import (
    EMBEDDING_DIM,
    MODEL_NAME,
    MODEL_REVISION,
    PASSAGE_PREFIX,
    QUERY_PREFIX,
    E5Encoder,
)
from robustez_recuperacao.evaluation import (
    CUTOFF,
    GAINS,
    PER_QUERY_METRICS,
    aggregate,
    evaluate_run,
    extract_top_k,
    judgment_status,
    overlap_at_k,
    validate_rankings,
)
from robustez_recuperacao.hybrid_retriever import DEFAULT_INPUT_DEPTH, DEFAULT_RRF_K
from robustez_recuperacao.qrels import (
    Qrels,
    QuerySpec,
    build_original_specs,
    load_qrels,
    read_queries,
    validate_alignment,
)
from robustez_recuperacao.retrieval_run import AGGREGATE_FIELDS, RANKING_FIELDS
from robustez_recuperacao.run_registry import sha256_file
from robustez_recuperacao.text_processing import clean_text

METRIC_TOL = 1e-12


def _read_csv(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    with path.open("r", encoding="utf-8", newline="") as source:
        reader = csv.DictReader(source)
        return list(reader.fieldnames or ()), list(reader)


def _rows_to_rankings(rows: Sequence[Mapping[str, str]]) -> dict[str, list[RankedDocument]]:
    rankings: dict[str, list[RankedDocument]] = {}
    for row in rows:
        rankings.setdefault(row["query_id"], []).append(
            RankedDocument(
                rank=int(row["rank"]),
                key=row["key"],
                score=float(row["score"]),
            )
        )
    return rankings


def reference_metrics_for_query(
    ranking: Sequence[RankedDocument],
    judgments: Mapping[str, int],
    *,
    k: int = CUTOFF,
) -> dict[str, float]:
    """Implementação independente em Python puro das 6 métricas `@10` do protocolo."""
    top = list(ranking[:k])

    def _dcg(scores: Sequence[int]) -> float:
        return sum(
            GAINS[score] / math.log2(rank + 1)
            for rank, score in enumerate(scores, start=1)
            if score > 0
        )

    actual_scores = [judgments.get(item.key, 0) for item in top]
    ideal_scores = sorted(judgments.values(), reverse=True)[:k]
    idcg = _dcg(ideal_scores)
    ndcg = (_dcg(actual_scores) / idcg) if idcg > 0 else 0.0

    def _recall(threshold: int) -> float:
        total_rel = sum(1 for score in judgments.values() if score >= threshold)
        if total_rel == 0:
            return 0.0
        found = sum(
            1 for item in top if judgments.get(item.key, 0) >= threshold
        )
        return found / total_rel

    def _rr(threshold: int) -> float:
        for rank, item in enumerate(top, start=1):
            if judgments.get(item.key, 0) >= threshold:
                return 1.0 / rank
        return 0.0

    judged = sum(1 for item in top if item.key in judgments) / k
    return {
        "nDCG@10": ndcg,
        "Recall@10": _recall(1),
        "RR@10": _rr(1),
        "Judged@10": judged,
        "Recall@10_rel2": _recall(2),
        "RR@10_rel2": _rr(2),
    }


def verify_run_artifacts(run_dir: Path) -> dict[str, object]:
    """Confere `status == completed` e SHA-256/tamanho de cada artefato da pasta."""
    manifest = json.loads((run_dir / "run_manifest.json").read_text(encoding="utf-8"))
    errors: list[str] = []
    if manifest.get("status") != "completed":
        errors.append(f"status != completed: {manifest.get('status')!r}")
    artifacts = manifest.get("artifacts", {})
    checked = 0
    for name, info in artifacts.items():
        path = run_dir / name
        if not path.exists():
            errors.append(f"artefato ausente: {name}")
            continue
        actual_bytes = path.stat().st_size
        actual_sha = sha256_file(path)
        if actual_bytes != info.get("bytes"):
            errors.append(f"tamanho divergente em {name}: {actual_bytes} != {info.get('bytes')}")
        if actual_sha != info.get("sha256"):
            errors.append(f"SHA-256 divergente em {name}")
        checked += 1
    return {
        "run_id": manifest.get("run_id"),
        "method": manifest.get("method"),
        "status": manifest.get("status"),
        "artifacts_checked": checked,
        "passed": len(errors) == 0,
        "errors": errors,
    }


def validate_ranking_files(
    *,
    run_dir: Path,
    method: str,
    documents: Sequence[Document],
    specs: Sequence[QuerySpec],
    qrels: Qrels,
    expected_depth: int = 100,
    score_bounds: tuple[float, float],
    check_duplicate_content_equal_scores: bool = False,
) -> dict[str, object]:
    """Valida todos os invariantes de `ranking.csv` e `ranking_top10.csv`."""
    errors: list[str] = []
    corpus_keys = [doc.key for doc in documents]
    text_by_key = {doc.key: doc.text for doc in documents}
    spec_by_id = {spec.query_id: spec for spec in specs}

    full_fields, full_rows = _read_csv(run_dir / "ranking.csv")
    top10_fields, top10_rows = _read_csv(run_dir / "ranking_top10.csv")

    if tuple(full_fields) != RANKING_FIELDS:
        errors.append(f"Colunas de ranking.csv divergentes: {full_fields}")
    if tuple(top10_fields) != RANKING_FIELDS:
        errors.append(f"Colunas de ranking_top10.csv divergentes: {top10_fields}")

    full_rankings = _rows_to_rankings(full_rows)
    top10_rankings = _rows_to_rankings(top10_rows)

    errors.extend(validate_rankings(full_rankings, specs, corpus_keys, depth=expected_depth))
    errors.extend(validate_rankings(top10_rankings, specs, corpus_keys, depth=CUTOFF))

    # Todas as 150 consultas presentes com comprimento esperado (Dense e Hybrid sempre 100).
    missing_queries = sorted(set(spec_by_id) - set(full_rankings))
    if missing_queries:
        errors.append(f"Consultas ausentes em ranking.csv: {missing_queries[:5]}")
    lengths = [len(full_rankings.get(spec.query_id, ())) for spec in specs]
    top10_lengths = [len(top10_rankings.get(spec.query_id, ())) for spec in specs]

    # Prefixo exato entre ranking.csv e ranking_top10.csv (todas as colunas).
    full_by_q: dict[str, list[dict[str, str]]] = {}
    for row in full_rows:
        full_by_q.setdefault(row["query_id"], []).append(row)
    top10_by_q: dict[str, list[dict[str, str]]] = {}
    for row in top10_rows:
        top10_by_q.setdefault(row["query_id"], []).append(row)
    prefix_mismatches = [
        spec.query_id
        for spec in specs
        if full_by_q.get(spec.query_id, [])[:CUTOFF] != top10_by_q.get(spec.query_id, [])
    ]
    if prefix_mismatches:
        errors.append(f"ranking_top10.csv difere do prefixo de ranking.csv em: {prefix_mismatches[:5]}")

    # Limites de score, finitude, método e consistência de qrels_score / judgment_status.
    low, high = score_bounds
    min_score = math.inf
    max_score = -math.inf
    status_counts = {"NAO_JULGADO": 0, "JULGADO_IRRELEVANTE": 0, "JULGADO_RELEVANTE": 0}
    for row in full_rows:
        if row["method"] != method:
            errors.append(f"method inesperado em ranking.csv: {row['method']!r}")
            break
        score = float(row["score"])
        if not math.isfinite(score) or score < low or score > high:
            errors.append(
                f"score fora da faixa [{low}, {high}] em {row['query_id']}/{row['key']}: {score}"
            )
            break
        min_score = min(min_score, score)
        max_score = max(max_score, score)

        spec = spec_by_id[row["query_id"]]
        if row["group"] != spec.group or row["qrels_id"] != spec.qrels_id:
            errors.append(f"Metadados de consulta divergentes em {row['query_id']}")
            break
        expected_qrel = qrels[spec.qrels_id].get(row["key"])
        expected_qrel_str = "" if expected_qrel is None else str(expected_qrel)
        expected_status = judgment_status(expected_qrel)
        if row["qrels_score"] != expected_qrel_str or row["judgment_status"] != expected_status:
            errors.append(
                f"qrels_score/judgment_status inconsistente em {row['query_id']}/{row['key']}"
            )
            break
        status_counts[expected_status] += 1

    # Invariante de textos duplicados no Dense: mesma string limpa => mesmo score bit a bit.
    duplicate_score_mismatches = 0
    duplicate_pairs_checked = 0
    if check_duplicate_content_equal_scores:
        for query_id, ranking in full_rankings.items():
            seen_by_text: dict[str, list[RankedDocument]] = {}
            for item in ranking:
                seen_by_text.setdefault(text_by_key[item.key], []).append(item)
            for items in seen_by_text.values():
                if len(items) < 2:
                    continue
                duplicate_pairs_checked += 1
                distinct_scores = {item.score for item in items}
                keys_ordered = [item.key for item in items] == sorted(item.key for item in items)
                if len(distinct_scores) != 1 or not keys_ordered:
                    duplicate_score_mismatches += 1
                    errors.append(
                        f"Textos idênticos sem empate/ordenação por KEY em {query_id}"
                    )

    return {
        "method": method,
        "rows_top100": len(full_rows),
        "rows_top10": len(top10_rows),
        "queries_present": len(full_rankings),
        "ranking_length_min": min(lengths) if lengths else 0,
        "ranking_length_max": max(lengths) if lengths else 0,
        "top10_length_min": min(top10_lengths) if top10_lengths else 0,
        "top10_length_max": max(top10_lengths) if top10_lengths else 0,
        "score_min": min_score if math.isfinite(min_score) else None,
        "score_max": max_score if math.isfinite(max_score) else None,
        "judgment_status_counts_top100": status_counts,
        "duplicate_content_groups_checked_in_top100": duplicate_pairs_checked,
        "duplicate_content_score_mismatches": duplicate_score_mismatches,
        "passed": len(errors) == 0,
        "errors": errors,
    }


def validate_evaluation_compatibility(
    *,
    run_dir: Path,
    results_dir: Path,
    method_slug: str,
    specs: Sequence[QuerySpec],
    qrels: Qrels,
) -> dict[str, object]:
    """Confere `ir-measures`, cálculo independente em Python puro e CSVs gravados."""
    errors: list[str] = []
    _, full_rows = _read_csv(run_dir / "ranking.csv")
    _, top10_rows = _read_csv(run_dir / "ranking_top10.csv")
    full_rankings = _rows_to_rankings(full_rows)
    top10_rankings = _rows_to_rankings(top10_rows)

    eval_full = evaluate_run(full_rankings, specs, qrels)
    eval_top10 = evaluate_run(top10_rankings, specs, qrels)
    eval_extracted = evaluate_run(extract_top_k(full_rankings, CUTOFF), specs, qrels)

    max_diff_ref = 0.0
    max_diff_top10 = 0.0
    max_diff_run_csv = 0.0
    max_diff_versioned_csv = 0.0

    _, run_pq_rows = _read_csv(run_dir / "metrics_per_query.csv")
    _, ver_pq_rows = _read_csv(
        results_dir / f"{method_slug}_consultas_originais_por_consulta.csv"
    )
    run_pq = {row["query_id"]: row for row in run_pq_rows}
    ver_pq = {row["query_id"]: row for row in ver_pq_rows}

    if len(run_pq) != len(specs) or len(ver_pq) != len(specs):
        errors.append("Contagem de consultas nos CSVs por consulta diverge de specs.")

    values_checked = 0
    for spec, ef, et, ee in zip(specs, eval_full, eval_top10, eval_extracted, strict=True):
        ref = reference_metrics_for_query(full_rankings[spec.query_id], qrels[spec.qrels_id])
        r_row = run_pq.get(spec.query_id)
        v_row = ver_pq.get(spec.query_id)
        if r_row is None or v_row is None:
            errors.append(f"Consulta {spec.query_id} ausente nos CSVs de métricas.")
            continue
        for metric in PER_QUERY_METRICS:
            val = ef.metrics[metric]
            diff_ref = abs(val - ref[metric])
            diff_t10 = max(abs(val - et.metrics[metric]), abs(val - ee.metrics[metric]))
            diff_run = abs(val - float(r_row[metric]))
            diff_ver = abs(val - float(v_row[metric]))
            max_diff_ref = max(max_diff_ref, diff_ref)
            max_diff_top10 = max(max_diff_top10, diff_t10)
            max_diff_run_csv = max(max_diff_run_csv, diff_run)
            max_diff_versioned_csv = max(max_diff_versioned_csv, diff_ver)
            if max(diff_ref, diff_t10, diff_run, diff_ver) > METRIC_TOL:
                errors.append(
                    f"Divergência em {spec.query_id}/{metric}: ref={diff_ref}, "
                    f"top10={diff_t10}, run_csv={diff_run}, ver_csv={diff_ver}"
                )
            values_checked += 1

    # Confere agregados (separados por grupo e variante) contra ambos os CSVs.
    recomputed_agg = aggregate(eval_full)
    agg_fields, run_agg_rows = _read_csv(run_dir / "metrics_aggregate.csv")
    _, ver_agg_rows = _read_csv(
        results_dir / f"{method_slug}_consultas_originais_agregado.csv"
    )
    if tuple(agg_fields) != AGGREGATE_FIELDS:
        errors.append(f"Colunas de metrics_aggregate.csv divergentes: {agg_fields}")

    def _agg_index(rows: Sequence[Mapping[str, object]]) -> dict[tuple[str, str, str], Mapping[str, object]]:
        return {
            (str(r["group"]), str(r["variant"]), str(r["metric"])): r for r in rows
        }

    idx_rec = _agg_index(recomputed_agg)
    idx_run = _agg_index(run_agg_rows)
    idx_ver = _agg_index(ver_agg_rows)
    if set(idx_rec) != set(idx_run) or set(idx_rec) != set(idx_ver):
        errors.append("Chaves (group, variant, metric) dos agregados divergem.")

    max_diff_agg = 0.0
    for key, expected in idx_rec.items():
        for label, actual in (("run_agg", idx_run[key]), ("ver_agg", idx_ver[key])):
            if int(actual["n_queries"]) != int(expected["n_queries"]) or int(
                actual["n_excluded"]
            ) != int(expected["n_excluded"]):
                errors.append(f"N divergente em {label}/{key}")
            for stat_name in ("mean", "stdev", "median", "min", "max"):
                diff = abs(float(actual[stat_name]) - float(expected[stat_name]))
                max_diff_agg = max(max_diff_agg, diff)
                if diff > METRIC_TOL:
                    errors.append(f"Agregado divergente em {label}/{key}/{stat_name}: {diff}")

    return {
        "method": method_slug,
        "per_query_values_checked": values_checked,
        "aggregate_rows_checked": len(idx_rec),
        "max_abs_diff_vs_pure_python_reference": max_diff_ref,
        "max_abs_diff_top100_vs_top10": max_diff_top10,
        "max_abs_diff_vs_run_csv": max_diff_run_csv,
        "max_abs_diff_vs_versioned_csv": max_diff_versioned_csv,
        "max_abs_diff_aggregates": max_diff_agg,
        "passed": len(errors) == 0,
        "errors": errors,
    }


def independently_verify_hybrid_rrf(
    *,
    bm25_run_dir: Path,
    dense_run_dir: Path,
    hybrid_run_dir: Path,
    specs: Sequence[QuerySpec],
    k: int = DEFAULT_RRF_K,
    input_depth: int = DEFAULT_INPUT_DEPTH,
    depth: int = 100,
) -> dict[str, object]:
    """Recalcula RRF do zero a partir dos `ranking.csv` de BM25 e Dense e compara ao Hybrid."""
    errors: list[str] = []
    _, bm25_rows = _read_csv(bm25_run_dir / "ranking.csv")
    _, dense_rows = _read_csv(dense_run_dir / "ranking.csv")
    _, hybrid_rows = _read_csv(hybrid_run_dir / "ranking.csv")

    bm25_r = _rows_to_rankings(bm25_rows)
    dense_r = _rows_to_rankings(dense_rows)
    hybrid_r = _rows_to_rankings(hybrid_rows)

    exact_matches = 0
    naive_float_tie_differences = 0
    max_score_diff = 0.0

    for spec in specs:
        qid = spec.query_id
        b_ranks = {item.key: item.rank for item in bm25_r[qid][:input_depth]}
        d_ranks = {item.key: item.rank for item in dense_r[qid][:input_depth]}
        union = set(b_ranks) | set(d_ranks)

        # Cálculo exato independente com Fraction
        exact_scored: list[tuple[Fraction, str]] = []
        naive_scored: list[tuple[float, str]] = []
        for key in union:
            rb = b_ranks.get(key)
            rd = d_ranks.get(key)
            f_val = (Fraction(1, k + rb) if rb is not None else Fraction(0)) + (
                Fraction(1, k + rd) if rd is not None else Fraction(0)
            )
            fl_val = (1.0 / (k + rb) if rb is not None else 0.0) + (
                1.0 / (k + rd) if rd is not None else 0.0
            )
            exact_scored.append((f_val, key))
            naive_scored.append((fl_val, key))

        exact_scored.sort(key=lambda pair: (-pair[0], pair[1]))
        naive_scored.sort(key=lambda pair: (-pair[0], pair[1]))
        if [key for _, key in exact_scored[:depth]] != [
            key for _, key in naive_scored[:depth]
        ]:
            naive_float_tie_differences += 1

        expected = [
            (pos, key, float(score))
            for pos, (score, key) in enumerate(exact_scored[:depth], start=1)
        ]
        actual = [(item.rank, item.key, item.score) for item in hybrid_r[qid]]
        if len(expected) != len(actual):
            errors.append(f"{qid}: comprimento esperado {len(expected)} != {len(actual)}")
            continue
        query_ok = True
        for (er, ek, es), (ar, ak, ascore) in zip(expected, actual, strict=True):
            if er != ar or ek != ak:
                errors.append(f"{qid}: posição {er} esperada {ek} != {ak}")
                query_ok = False
                break
            diff = abs(es - ascore)
            max_score_diff = max(max_score_diff, diff)
            if diff > 0.0:
                errors.append(f"{qid}/{ek}: score esperado {es!r} != {ascore!r}")
                query_ok = False
                break
        if query_ok:
            exact_matches += 1

    return {
        "queries_checked": len(specs),
        "queries_exact_match": exact_matches,
        "max_abs_score_diff": max_score_diff,
        "queries_where_naive_float64_would_differ_in_top100": naive_float_tie_differences,
        "passed": len(errors) == 0,
        "errors": errors,
    }


def independently_verify_dense_exact_search(
    *,
    dense_run_dir: Path,
    embeddings_cache_dir: Path,
    documents: Sequence[Document],
    specs: Sequence[QuerySpec],
    local_files_only: bool = True,
) -> dict[str, object]:
    """Confere a matriz de embeddings em disco e recalcula a busca exata do Dense."""
    errors: list[str] = []
    config = json.loads((dense_run_dir / "config.json").read_text(encoding="utf-8"))
    expected_emb_sha = config["retriever_parameters"]["embeddings_sha256"]

    # Localiza o arquivo .npy correspondente ao hash registrado.
    unique_texts = list(dict.fromkeys(document.text for document in documents))
    doc_to_unique = np.array(
        [
            {t: i for i, t in enumerate(unique_texts)}[document.text]
            for document in documents
        ],
        dtype=np.int64,
    )
    keys = [document.key for document in documents]

    npy_files = sorted(embeddings_cache_dir.glob("*.npy"))
    matched_npy: Path | None = None
    for candidate in npy_files:
        arr = np.load(candidate)
        if np.dtype(arr.dtype) == np.float32:
            import hashlib

            digest = hashlib.sha256(arr.tobytes()).hexdigest()
            if digest == expected_emb_sha:
                matched_npy = candidate
                embeddings = arr
                break

    if matched_npy is None:
        return {
            "passed": False,
            "errors": [f"Cache de embeddings com SHA-256 {expected_emb_sha} não encontrado."],
        }

    if embeddings.shape != (len(unique_texts), EMBEDDING_DIM):
        errors.append(
            f"Formato inesperado dos embeddings: {embeddings.shape} != ({len(unique_texts)}, {EMBEDDING_DIM})"
        )
    if embeddings.dtype != np.float32:
        errors.append(f"dtype inesperado: {embeddings.dtype}")
    if not np.isfinite(embeddings).all():
        errors.append("Embeddings contêm valores não finitos.")
    norms = np.linalg.norm(embeddings.astype(np.float64), axis=1)
    max_norm_err = float(np.max(np.abs(norms - 1.0)))
    if max_norm_err > 1e-5:
        errors.append(f"Desvio máximo de norma L2 acima de 1e-5: {max_norm_err}")

    # Recalcula todas as 150 consultas com E5Encoder em modo eval, batch 1.
    encoder = E5Encoder(
        model_name=MODEL_NAME,
        revision=MODEL_REVISION,
        device="cpu",
        batch_size=1,
        local_files_only=local_files_only,
    )
    _, dense_rows = _read_csv(dense_run_dir / "ranking.csv")
    dense_r = _rows_to_rankings(dense_rows)

    exact_rank_key_matches = 0
    max_score_diff = 0.0
    for spec in specs:
        qvec = encoder.encode([QUERY_PREFIX + clean_text(spec.text)])[0]
        unique_scores = embeddings @ qvec
        doc_scores = unique_scores[doc_to_unique]
        # Ordenação independente em Python puro (score desc, KEY asc).
        order = sorted(
            range(len(documents)),
            key=lambda idx: (-float(doc_scores[idx]), keys[idx]),
        )[:100]
        expected = [(pos, keys[idx], float(doc_scores[idx])) for pos, idx in enumerate(order, start=1)]
        actual = [(item.rank, item.key, item.score) for item in dense_r[spec.query_id]]
        query_ok = True
        for (er, ek, es), (ar, ak, ascore) in zip(expected, actual, strict=True):
            if er != ar or ek != ak:
                errors.append(f"{spec.query_id}: posição {er} esperada {ek} != {ak}")
                query_ok = False
                break
            diff = abs(es - ascore)
            max_score_diff = max(max_score_diff, diff)
            if diff > 1e-6:
                errors.append(f"{spec.query_id}/{ek}: diff de score {diff}")
                query_ok = False
                break
        if query_ok:
            exact_rank_key_matches += 1

    # Verifica contagem de truncamentos independentemente com o tokenizador.
    prefixed_unique = [PASSAGE_PREFIX + text for text in unique_texts]
    unique_lengths = encoder.token_lengths(prefixed_unique)
    truncated_keys = [
        documents[i].key
        for i in range(len(documents))
        if unique_lengths[int(doc_to_unique[i])] > 512
    ]
    diag = json.loads((dense_run_dir / "diagnostics_summary.json").read_text(encoding="utf-8"))
    if truncated_keys != diag.get("dense_truncated_keys"):
        errors.append(
            f"KEYs truncadas divergem: {truncated_keys} != {diag.get('dense_truncated_keys')}"
        )

    return {
        "embeddings_file": matched_npy.name,
        "embeddings_sha256": expected_emb_sha,
        "embeddings_shape": list(embeddings.shape),
        "embeddings_dtype": str(embeddings.dtype),
        "max_l2_norm_error": max_norm_err,
        "queries_checked": len(specs),
        "queries_exact_rank_key_match": exact_rank_key_matches,
        "max_abs_score_diff": max_score_diff,
        "truncated_keys_verified": truncated_keys,
        "passed": len(errors) == 0,
        "errors": errors,
    }


def run_full_validation(
    *,
    root: Path,
    verify_dense_live: bool = True,
    local_files_only: bool = True,
) -> dict[str, object]:
    """Executa a bateria completa de validação sobre BM25, Dense e Hybrid oficiais."""
    raw_dir = root / "data" / "raw"
    results_dir = root / "results"
    runs_dir = results_dir / "runs"
    cache_dir = root / "data" / "processed" / "embeddings"

    bm25_summary = json.loads(
        (results_dir / "bm25_consultas_originais_resumo.json").read_text(encoding="utf-8")
    )
    dense_summary = json.loads(
        (results_dir / "dense_consultas_originais_resumo.json").read_text(encoding="utf-8")
    )
    hybrid_summary = json.loads(
        (results_dir / "hybrid_consultas_originais_resumo.json").read_text(encoding="utf-8")
    )

    bm25_dir = runs_dir / bm25_summary["run_id"]
    dense_dir = runs_dir / dense_summary["run_id"]
    hybrid_dir = runs_dir / hybrid_summary["run_id"]

    documents = load_corpus(raw_dir / "doc.csv")
    queries = read_queries(raw_dir / "query.csv")
    qrels = load_qrels(raw_dir / "qrel.csv")
    specs = build_original_specs(queries)
    corpus_sha = corpus_fingerprint(documents)
    alignment = validate_alignment(
        corpus_keys=[doc.key for doc in documents],
        queries=queries,
        qrels=qrels,
        specs=specs,
    )

    # 1. Paridade de proveniência e integridade de artefatos
    parity_errors: list[str] = []
    for name, summ in (("BM25", bm25_summary), ("Dense", dense_summary), ("Hybrid", hybrid_summary)):
        if summ["dataset"]["clean_corpus_sha256"] != corpus_sha:
            parity_errors.append(f"{name}: clean_corpus_sha256 difere do corpus atual")
        if summ["dataset"]["documents_indexed"] != len(documents):
            parity_errors.append(f"{name}: documents_indexed != {len(documents)}")
        if not summ["dataset"]["all_match_manifest"]:
            parity_errors.append(f"{name}: all_match_manifest != True")
    dense_emb_sha = dense_summary["retriever_parameters"]["embeddings_sha256"]
    hybrid_emb_sha = hybrid_summary["retriever_parameters"]["components"]["Dense"]["embeddings_sha256"]
    if dense_emb_sha != hybrid_emb_sha:
        parity_errors.append("embeddings_sha256 de Dense e Hybrid diferem")

    artifact_checks = {
        "BM25": verify_run_artifacts(bm25_dir),
        "Dense": verify_run_artifacts(dense_dir),
        "Hybrid": verify_run_artifacts(hybrid_dir),
    }

    # 2. Validação estrutural dos rankings (Dense e Hybrid)
    ranking_checks = {
        "Dense": validate_ranking_files(
            run_dir=dense_dir,
            method="Dense",
            documents=documents,
            specs=specs,
            qrels=qrels,
            expected_depth=100,
            score_bounds=(-1.0 - 1e-5, 1.0 + 1e-5),
            check_duplicate_content_equal_scores=True,
        ),
        "Hybrid": validate_ranking_files(
            run_dir=hybrid_dir,
            method="Hybrid",
            documents=documents,
            specs=specs,
            qrels=qrels,
            expected_depth=100,
            score_bounds=(0.0, 2.0 / (DEFAULT_RRF_K + 1) + 1e-12),
            check_duplicate_content_equal_scores=False,
        ),
    }

    # 3. Compatibilidade com o pipeline de avaliação (ir-measures vs Python puro vs CSVs)
    eval_checks = {
        "Dense": validate_evaluation_compatibility(
            run_dir=dense_dir,
            results_dir=results_dir,
            method_slug="dense",
            specs=specs,
            qrels=qrels,
        ),
        "Hybrid": validate_evaluation_compatibility(
            run_dir=hybrid_dir,
            results_dir=results_dir,
            method_slug="hybrid",
            specs=specs,
            qrels=qrels,
        ),
    }

    # 4. Recálculo independente
    hybrid_rrf_check = independently_verify_hybrid_rrf(
        bm25_run_dir=bm25_dir,
        dense_run_dir=dense_dir,
        hybrid_run_dir=hybrid_dir,
        specs=specs,
    )
    dense_exact_check: dict[str, object]
    if verify_dense_live:
        dense_exact_check = independently_verify_dense_exact_search(
            dense_run_dir=dense_dir,
            embeddings_cache_dir=cache_dir,
            documents=documents,
            specs=specs,
            local_files_only=local_files_only,
        )
    else:
        dense_exact_check = {"skipped": True, "passed": True, "errors": []}

    # 5. Overlap@10 entre os três métodos (diagnóstico de compatibilidade entre rankings)
    _, bm25_rows = _read_csv(bm25_dir / "ranking.csv")
    _, dense_rows = _read_csv(dense_dir / "ranking.csv")
    _, hybrid_rows = _read_csv(hybrid_dir / "ranking.csv")
    bm25_r = _rows_to_rankings(bm25_rows)
    dense_r = _rows_to_rankings(dense_rows)
    hybrid_r = _rows_to_rankings(hybrid_rows)

    overlap_by_group: dict[str, dict[str, float]] = {}
    for group in ("G1", "G2", "G3"):
        qids = [spec.query_id for spec in specs if spec.group == group]
        overlap_by_group[group] = {
            "BM25_vs_Dense": round(
                statistics.fmean(overlap_at_k(bm25_r[q], dense_r[q]) for q in qids), 4
            ),
            "Hybrid_vs_BM25": round(
                statistics.fmean(overlap_at_k(hybrid_r[q], bm25_r[q]) for q in qids), 4
            ),
            "Hybrid_vs_Dense": round(
                statistics.fmean(overlap_at_k(hybrid_r[q], dense_r[q]) for q in qids), 4
            ),
        }

    # Conferência qualitativa por IDs/escores (sem expor textos do corpus)
    sample_inspection: list[dict[str, object]] = []
    for qid in ("1", "51", "101"):
        judgments = qrels[qid]
        sample_inspection.append(
            {
                "query_id": qid,
                "group": next(s.group for s in specs if s.query_id == qid),
                "BM25_top3": [
                    {"rank": i.rank, "key": i.key, "qrel": judgments.get(i.key)}
                    for i in bm25_r[qid][:3]
                ],
                "Dense_top3": [
                    {"rank": i.rank, "key": i.key, "qrel": judgments.get(i.key)}
                    for i in dense_r[qid][:3]
                ],
                "Hybrid_top3": [
                    {"rank": i.rank, "key": i.key, "qrel": judgments.get(i.key)}
                    for i in hybrid_r[qid][:3]
                ],
            }
        )

    all_passed = (
        bool(alignment["validation_passed"])
        and len(parity_errors) == 0
        and all(check["passed"] for check in artifact_checks.values())
        and all(check["passed"] for check in ranking_checks.values())
        and all(check["passed"] for check in eval_checks.values())
        and bool(hybrid_rrf_check["passed"])
        and bool(dense_exact_check["passed"])
    )

    return {
        "validation_passed": all_passed,
        "runs_validated": {
            "BM25": bm25_summary["run_id"],
            "Dense": dense_summary["run_id"],
            "Hybrid": hybrid_summary["run_id"],
        },
        "alignment_valid": alignment["validation_passed"],
        "parity": {
            "clean_corpus_sha256": corpus_sha,
            "documents_indexed": len(documents),
            "embeddings_sha256_shared": dense_emb_sha,
            "passed": len(parity_errors) == 0,
            "errors": parity_errors,
        },
        "artifact_integrity": artifact_checks,
        "ranking_validation": ranking_checks,
        "evaluation_compatibility": eval_checks,
        "independent_recalculation": {
            "Dense": dense_exact_check,
            "Hybrid_RRF": hybrid_rrf_check,
        },
        "overlap_at_10_by_group": overlap_by_group,
        "sample_top3_inspection": sample_inspection,
    }
