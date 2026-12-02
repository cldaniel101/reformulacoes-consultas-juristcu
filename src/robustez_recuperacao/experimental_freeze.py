"""Verificação do snapshot versionado do conjunto experimental.

O verificador não altera artefatos e não transforma revisão assistida em
validação humana. Ele confere a identidade dos dados, a estrutura do manifesto
e o alinhamento entre corpus, consultas, variantes e qrels.
"""

from __future__ import annotations

from collections import Counter, defaultdict
import csv
import hashlib
import json
from pathlib import Path
from typing import Any

from .query_variants import validate_variant_rows


EXPECTED_VARIANT_TYPES = {
    "ORIGINAL_G3",
    "CURTA",
    "COLOQUIAL",
    "RUIDO_ORTOGRAFICO",
}


class FreezeValidationError(ValueError):
    """Indica que o snapshot congelado divergiu da especificação versionada."""

    def __init__(self, errors: list[str]):
        self.errors = errors
        super().__init__("; ".join(errors))


def sha256_file(path: Path) -> str:
    """Calcula SHA-256 sem carregar arquivos grandes integralmente na memória."""

    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as source:
        return list(csv.DictReader(source))


def _resolve_registered_path(root: Path, registered: str) -> Path:
    relative = Path(registered)
    if relative.is_absolute():
        raise ValueError(f"Caminho absoluto não permitido: {registered}")
    resolved_root = root.resolve()
    resolved = (resolved_root / relative).resolve()
    if not resolved.is_relative_to(resolved_root):
        raise ValueError(f"Caminho fora do repositório: {registered}")
    return resolved


def _check_artifact(
    *,
    root: Path,
    label: str,
    metadata: dict[str, Any],
    errors: list[str],
) -> Path | None:
    try:
        path = _resolve_registered_path(root, str(metadata["path"]))
    except (KeyError, ValueError) as exc:
        errors.append(f"{label}: registro de caminho inválido ({exc}).")
        return None
    if not path.is_file():
        errors.append(f"{label}: arquivo ausente em {metadata['path']}.")
        return None

    expected_bytes = metadata.get("bytes")
    if expected_bytes is not None and path.stat().st_size != expected_bytes:
        errors.append(
            f"{label}: tamanho {path.stat().st_size} difere de {expected_bytes}."
        )
    expected_sha256 = metadata.get("sha256")
    actual_sha256 = sha256_file(path)
    if actual_sha256 != expected_sha256:
        errors.append(
            f"{label}: SHA-256 {actual_sha256} difere de {expected_sha256}."
        )
    return path


def _load_documents(path: Path, errors: list[str]) -> tuple[int, set[str]]:
    keys: set[str] = set()
    rows = 0
    with path.open("r", encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        if "KEY" not in (reader.fieldnames or []):
            errors.append("doc.csv: coluna KEY ausente.")
            return 0, keys
        for row in reader:
            rows += 1
            key = row.get("KEY", "").strip()
            if not key:
                errors.append(f"doc.csv: KEY vazio na linha de dados {rows}.")
            elif key in keys:
                errors.append(f"doc.csv: KEY duplicado {key}.")
            keys.add(key)
    return rows, keys


def _index_unique(
    rows: list[dict[str, str]], key_field: str, label: str, errors: list[str]
) -> dict[str, dict[str, str]]:
    indexed: dict[str, dict[str, str]] = {}
    for row in rows:
        key = row.get(key_field, "").strip()
        if not key:
            errors.append(f"{label}: {key_field} vazio.")
        elif key in indexed:
            errors.append(f"{label}: {key_field} duplicado {key}.")
        indexed[key] = row
    return indexed


def _check_registered_rows(
    *,
    label: str,
    path: Path | None,
    metadata: dict[str, Any],
    errors: list[str],
) -> list[dict[str, str]]:
    if path is None:
        return []
    rows = _read_csv(path)
    if len(rows) != metadata.get("rows"):
        errors.append(
            f"{label}: {len(rows)} linhas, esperado {metadata.get('rows')}."
        )
    return rows


def _check_manifest_rows(
    *,
    rows: list[dict[str, str]],
    freeze_id: str,
    queries: dict[str, dict[str, str]],
    qrels_query_ids: set[str],
    eligibility_rows: list[dict[str, str]],
    short_review_rows: list[dict[str, str]],
    assisted_rows: list[dict[str, str]],
    human_review_rows: list[dict[str, str]],
    comparison_release: str,
    errors: list[str],
) -> dict[str, Any]:
    eligibility = _index_unique(
        eligibility_rows, "ID_G3", "elegibilidade", errors
    )
    short_reviews = _index_unique(
        short_review_rows, "ID_VARIANTE", "variantes curtas", errors
    )
    assisted = _index_unique(
        assisted_rows, "ID_VARIANTE", "variantes assistidas", errors
    )
    human_reviews = _index_unique(
        human_review_rows, "ID_VARIANTE", "revisão humana das variantes", errors
    )
    released = comparison_release == "LIBERADO"
    if released and (len(assisted) != 100 or human_reviews.keys() != assisted.keys()):
        errors.append("Liberação exige revisão humana para as 100 variantes assistidas.")

    counts: Counter[str] = Counter()
    needs: defaultdict[str, set[str]] = defaultdict(set)
    variant_ids: set[str] = set()
    pending_human = 0

    for row in rows:
        need_id = row.get("ID_NECESSIDADE_G3", "").strip()
        variant_type = row.get("TIPO_VARIANTE", "").strip()
        variant_id = row.get("ID_VARIANTE", "").strip()
        prefix = f"manifesto {need_id}/{variant_type or '?'}"

        if row.get("FREEZE_ID", "").strip() != freeze_id:
            errors.append(f"{prefix}: FREEZE_ID divergente.")
        if variant_type not in EXPECTED_VARIANT_TYPES:
            errors.append(f"{prefix}: tipo de variante inválido.")
            continue
        if variant_type in needs[need_id]:
            errors.append(f"{prefix}: variante duplicada para a necessidade.")
        needs[need_id].add(variant_type)
        counts[variant_type] += 1

        if not variant_id or variant_id in variant_ids:
            errors.append(f"{prefix}: ID_VARIANTE vazio ou duplicado {variant_id!r}.")
        variant_ids.add(variant_id)

        if need_id not in {str(value) for value in range(101, 151)}:
            errors.append(f"{prefix}: ID de necessidade fora de G3.")
            continue
        if row.get("NUMERO_PAR", "").strip() != str(int(need_id) - 100):
            errors.append(f"{prefix}: NUMERO_PAR desalinhado.")
        if row.get("QRELS_PRINCIPAL_ID", "").strip() != need_id:
            errors.append(f"{prefix}: qrels principais não apontam para G3.")
        if need_id not in qrels_query_ids:
            errors.append(f"{prefix}: qrels principais inexistentes.")

        eligible = eligibility.get(need_id)
        if eligible is None:
            errors.append(f"{prefix}: necessidade ausente da elegibilidade.")
            continue
        sensitivity = eligible.get("ELEGIVEL_CRUZADA_G2_G3", "").strip()
        sensitivity_id = eligible.get("QRELS_SENSIBILIDADE_ID", "").strip()
        if row.get("ELEGIVEL_SENSIBILIDADE_G2", "").strip() != sensitivity:
            errors.append(f"{prefix}: elegibilidade de sensibilidade divergente.")
        if row.get("QRELS_SENSIBILIDADE_ID", "").strip() != sensitivity_id:
            errors.append(f"{prefix}: qrels de sensibilidade divergentes.")
        if sensitivity == "SIM" and sensitivity_id not in qrels_query_ids:
            errors.append(f"{prefix}: qrels de sensibilidade inexistentes.")
        if sensitivity == "NAO" and sensitivity_id:
            errors.append(f"{prefix}: qrels de sensibilidade indevidos.")

        text = row.get("TEXTO", "").strip()
        if variant_type == "ORIGINAL_G3":
            query = queries.get(need_id)
            expected = {
                "ID_VARIANTE": need_id,
                "TEXTO": query.get("TEXT", "").strip() if query else "",
                "ORIGEM": "G3_OFICIAL",
                "ID_CONSULTA_OFICIAL": need_id,
                "STATUS_REVISAO": "OFICIAL_REFERENCIA",
                "TIPO_REVISAO": "OFICIAL",
                "VALIDACAO_HUMANA": "NAO_APLICAVEL",
            }
        elif variant_type == "CURTA":
            expected_id = eligible.get("ID_VARIANTE_CURTA", "").strip()
            origin = eligible.get("ORIGEM_VARIANTE_CURTA", "").strip()
            if origin == "G2_OFICIAL":
                official_id = eligible.get("ID_G2", "").strip()
                query = queries.get(official_id)
                expected_text = query.get("TEXT", "").strip() if query else ""
            else:
                official_id = ""
                review = short_reviews.get(expected_id)
                expected_text = review.get("NOVA_VARIANTE", "").strip() if review else ""
            expected = {
                "ID_VARIANTE": expected_id,
                "TEXTO": expected_text,
                "ORIGEM": origin,
                "ID_CONSULTA_OFICIAL": official_id,
                "STATUS_REVISAO": "EQUIVALENTE",
                "TIPO_REVISAO": "HUMANA",
                "VALIDACAO_HUMANA": "CONCLUIDA",
            }
        else:
            source = assisted.get(variant_id)
            expected = {
                "ID_VARIANTE": source.get("ID_VARIANTE", "").strip() if source else "",
                "TEXTO": source.get("TEXTO_VARIANTE", "").strip() if source else "",
                "ORIGEM": "DERIVADA_G3",
                "ID_CONSULTA_OFICIAL": "",
                "STATUS_REVISAO": source.get("REVISAO_SEMANTICA", "").strip() if source else "",
                "TIPO_REVISAO": source.get("TIPO_REVISAO", "").strip() if source else "",
                "VALIDACAO_HUMANA": source.get("VALIDACAO_HUMANA", "").strip() if source else "",
            }
            if source and (
                source.get("ID_G3", "").strip() != need_id
                or source.get("TIPO_VARIANTE", "").strip() != variant_type
                or source.get("QRELS_REFERENCIA", "").strip() != need_id
            ):
                errors.append(f"{prefix}: fonte assistida desalinhada.")
            if released:
                review = human_reviews.get(variant_id, {})
                if (
                    review.get("ID_G3") != need_id
                    or review.get("TIPO_VARIANTE") != variant_type
                    or review.get("REVISAO_HUMANA") != "EQUIVALENTE"
                    or not review.get("REVISOR", "").strip()
                    or not review.get("DATA_SUBMISSAO", "").strip()
                ):
                    errors.append(f"{prefix}: confirmação humana ausente ou inválida.")
                expected.update(
                    STATUS_REVISAO="EQUIVALENTE",
                    TIPO_REVISAO="HUMANA",
                    VALIDACAO_HUMANA="CONCLUIDA",
                )

        for field, expected_value in expected.items():
            actual = text if field == "TEXTO" else row.get(field, "").strip()
            if actual != expected_value:
                errors.append(f"{prefix}: {field} diverge da fonte registrada.")

        if row.get("VALIDACAO_HUMANA", "").strip() == "PENDENTE":
            pending_human += 1

    expected_needs = {str(value) for value in range(101, 151)}
    if set(needs) != expected_needs:
        errors.append("manifesto: conjunto de necessidades G3 incompleto ou inesperado.")
    for need_id in expected_needs:
        if needs[need_id] != EXPECTED_VARIANT_TYPES:
            errors.append(f"manifesto {need_id}: conjunto de quatro variantes incompleto.")
    if any(counts[kind] != 50 for kind in EXPECTED_VARIANT_TYPES):
        errors.append(f"manifesto: contagens por tipo inesperadas ({dict(counts)}).")

    full_statuses = {
        row.get("STATUS_CONJUNTO_COMPLETO", "").strip() for row in rows
    }
    if comparison_release == "PENDENTE_VALIDACAO_HUMANA":
        if pending_human != 100:
            errors.append(
                "manifesto: liberação pendente exige 100 variantes com validação humana pendente."
            )
        if full_statuses != {"PENDENTE_VALIDACAO_HUMANA_COLOQUIAL_E_RUIDO"}:
            errors.append("manifesto: status do conjunto completo incompatível.")
    elif released:
        if pending_human or full_statuses != {"ELEGIVEL"}:
            errors.append("manifesto: liberação exige todas as necessidades elegíveis.")
    else:
        errors.append("Especificação: status de liberação inválido.")

    return {
        "rows": len(rows),
        "needs": len(needs),
        "variants_by_type": dict(sorted(counts.items())),
        "human_validation_pending": pending_human,
    }


def validate_experimental_freeze(root: Path, spec_path: Path) -> dict[str, Any]:
    """Valida o snapshot indicado e devolve um relatório estruturado.

    A função levanta :class:`FreezeValidationError` com todas as divergências
    encontradas. Os CSVs brutos precisam ter sido baixados em ``data/raw``.
    """

    root = root.resolve()
    spec_path = spec_path.resolve()
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    errors: list[str] = []

    freeze_id = str(spec.get("freeze_id", "")).strip()
    if spec.get("schema_version") != 1:
        errors.append("Especificação: schema_version deve ser 1.")
    if not freeze_id:
        errors.append("Especificação: freeze_id ausente.")
    status = spec.get("status", {})
    if status.get("snapshot") != "CONGELADO" or status.get("immutable") is not True:
        errors.append("Especificação: snapshot deve estar CONGELADO e imutável.")

    corpus = spec.get("corpus", {})
    expected_corpus = {
        "unit": "um registro de doc.csv por documento",
        "identifier": "KEY",
        "indexed_field": "ENUNCIADO",
        "excluded_field": "EXCERTO",
        "chunking": False,
    }
    for field, expected in expected_corpus.items():
        if corpus.get(field) != expected:
            errors.append(f"Especificação do corpus: {field} divergente.")

    dataset = spec.get("dataset", {})
    dataset_paths: dict[str, Path | None] = {}
    for name in ("doc.csv", "query.csv", "qrel.csv"):
        metadata = dataset.get("files", {}).get(name)
        if not isinstance(metadata, dict):
            errors.append(f"Dataset: metadados ausentes para {name}.")
            dataset_paths[name] = None
            continue
        dataset_paths[name] = _check_artifact(
            root=root,
            label=name,
            metadata=metadata,
            errors=errors,
        )

    query_rows = _read_csv(dataset_paths["query.csv"]) if dataset_paths["query.csv"] else []
    queries = _index_unique(query_rows, "ID", "query.csv", errors)

    qrel_rows = _read_csv(dataset_paths["qrel.csv"]) if dataset_paths["qrel.csv"] else []
    qrels_per_query: Counter[str] = Counter()
    for row in qrel_rows:
        query_id = row.get("QUERY_ID", "").strip()
        qrels_per_query[query_id] += 1
    qrels_query_ids = set(qrels_per_query)

    if dataset_paths["doc.csv"]:
        document_count, document_keys = _load_documents(dataset_paths["doc.csv"], errors)
    else:
        document_count, document_keys = 0, set()
    missing_qrel_docs = {
        row.get("DOC_ID", "").strip() for row in qrel_rows
    } - document_keys
    if missing_qrel_docs:
        errors.append(
            f"qrel.csv: {len(missing_qrel_docs)} DOC_IDs ausentes do corpus."
        )
    missing_qrel_queries = qrels_query_ids - set(queries)
    if missing_qrel_queries:
        errors.append(
            f"qrel.csv: {len(missing_qrel_queries)} QUERY_IDs ausentes de query.csv."
        )

    counts = dataset.get("counts", {})
    observed_counts = {
        "documents": document_count,
        "queries": len(query_rows),
        "qrels": len(qrel_rows),
    }
    for field, observed in observed_counts.items():
        if counts.get(field) != observed:
            errors.append(
                f"Dataset: {field} observado={observed}, registrado={counts.get(field)}."
            )
    expected_per_query = counts.get("qrels_per_query")
    if qrels_per_query and set(qrels_per_query.values()) != {expected_per_query}:
        errors.append("qrel.csv: quantidade de julgamentos por consulta divergente.")
    if counts.get("document_key_unique") is not True:
        errors.append("Dataset: unicidade de KEY não está fixada como verdadeira.")

    source_rows: dict[str, list[dict[str, str]]] = {}
    for name, metadata in spec.get("queries", {}).get("source_artifacts", {}).items():
        path = _check_artifact(
            root=root,
            label=name,
            metadata=metadata,
            errors=errors,
        )
        source_rows[name] = _check_registered_rows(
            label=name,
            path=path,
            metadata=metadata,
            errors=errors,
        )

    assisted_rows = source_rows.get(
        "variantes-coloquiais-ruido-validacao-assistida.csv", []
    )
    if assisted_rows and query_rows:
        try:
            validate_variant_rows(assisted_rows, query_rows)
        except ValueError as exc:
            errors.append(f"Variantes assistidas: validação estrutural falhou ({exc}).")

    manifest_metadata = spec.get("queries", {}).get("manifest", {})
    manifest_path = _check_artifact(
        root=root,
        label="manifesto de consultas",
        metadata=manifest_metadata,
        errors=errors,
    )
    manifest_rows = _read_csv(manifest_path) if manifest_path else []
    if len(manifest_rows) != spec.get("queries", {}).get("manifest_rows"):
        errors.append("Manifesto: quantidade de linhas diverge da especificação.")

    manifest_report = _check_manifest_rows(
        rows=manifest_rows,
        freeze_id=freeze_id,
        queries=queries,
        qrels_query_ids=qrels_query_ids,
        eligibility_rows=source_rows.get(
            "pareamento-g2-g3-elegibilidade-experimental.csv", []
        ),
        short_review_rows=source_rows.get(
            "pareamento-g2-g3-variantes-curtas-validacao-humana.csv", []
        ),
        assisted_rows=assisted_rows,
        human_review_rows=source_rows.get(
            "variantes-coloquiais-ruido-validacao-humana.csv", []
        ),
        comparison_release=str(status.get("comparison_release", "")),
        errors=errors,
    )

    if errors:
        raise FreezeValidationError(errors)

    return {
        "status": "ok",
        "freeze_id": freeze_id,
        "frozen_on": spec.get("frozen_on"),
        "dataset": {
            "name": dataset.get("name"),
            "resolved_revision": dataset.get("resolved_revision"),
            "documents": document_count,
            "queries": len(query_rows),
            "qrels": len(qrel_rows),
            "qrels_per_query": expected_per_query,
        },
        "corpus": expected_corpus,
        "queries": manifest_report,
        "comparison_release": status.get("comparison_release"),
        "comparison_ready": status.get("comparison_release") == "LIBERADO",
        "verified_spec": spec_path.relative_to(root).as_posix(),
    }
