"""Consultas, qrels e verificação de alinhamento de IDs.

Os CSVs originais nunca são alterados. Os IDs são comparados **exatamente**
(*strings* sem `strip` ou conversão numérica); diferenças de formatação são
tratadas como erro, não corrigidas silenciosamente.

Cada consulta avaliada é descrita por um :class:`QuerySpec`, que separa o ID da
consulta executada (`query_id`) do ID cujos qrels servem de referência
(`qrels_id`). No piloto original os dois coincidem; nas variantes futuras, o
`query_id` da variante apontará para os qrels de G3 (ou G2 na avaliação
cruzada), sem criar novos julgamentos nem copiar linhas de `qrel.csv`.
"""

from __future__ import annotations

import csv
from collections import Counter, defaultdict
from collections.abc import Collection, Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

# Escala de relevância graduada observada no JurisTCU (0 a 3). O mapa de ganhos
# do nDCG@10 (2^SCORE - 1) só é definido para estes valores.
VALID_SCORES = frozenset({0, 1, 2, 3})

# G1 = IDs 1-50 (consultas reais), G2 = 51-100 (palavras-chave sintéticas),
# G3 = 101-150 (perguntas completas sintéticas).
GROUP_ID_RANGES = {"G1": (1, 50), "G2": (51, 100), "G3": (101, 150)}
EXPECTED_SOURCES = {
    "G1": "search log",
    "G2": "expression from LLM question",
    "G3": "LLM",
}

Qrels = dict[str, dict[str, int]]


@dataclass(frozen=True)
class QuerySpec:
    """Consulta a executar e a referência de qrels usada para avaliá-la."""

    query_id: str
    text: str
    qrels_id: str
    group: str
    variant: str = "ORIGINAL"


def group_of(query_id: str) -> str:
    """Grupo (G1, G2 ou G3) de um ID de `query.csv`, pelo intervalo de IDs."""
    if not query_id.isdigit():
        raise ValueError(f"ID de consulta não numérico: {query_id!r}")
    value = int(query_id)
    for group, (low, high) in GROUP_ID_RANGES.items():
        if low <= value <= high:
            return group
    raise ValueError(f"ID de consulta fora dos grupos G1-G3: {query_id!r}")


def read_queries(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as source:
        return list(csv.DictReader(source))


def load_qrels(path: Path) -> Qrels:
    """Lê `qrel.csv` como `{QUERY_ID: {DOC_ID: SCORE}}`.

    Interrompe a carga diante de `SCORE` não inteiro ou de par
    `QUERY_ID`/`DOC_ID` repetido, pois ambos tornariam a avaliação ambígua.
    """
    qrels: Qrels = defaultdict(dict)
    with path.open("r", encoding="utf-8-sig", newline="") as source:
        for line_number, row in enumerate(csv.DictReader(source), start=2):
            query_id, doc_id = row["QUERY_ID"], row["DOC_ID"]
            try:
                score = int(row["SCORE"])
            except ValueError as error:
                raise ValueError(
                    f"SCORE inválido na linha {line_number}: {row['SCORE']!r}"
                ) from error
            if doc_id in qrels[query_id]:
                raise ValueError(
                    f"Par repetido na linha {line_number}: {query_id}/{doc_id}"
                )
            qrels[query_id][doc_id] = score
    return dict(qrels)


def build_original_specs(
    queries: Iterable[Mapping[str, str]],
    query_ids: Collection[str] | None = None,
) -> list[QuerySpec]:
    """Cria as especificações das consultas oficiais (qrels = próprio ID).

    O texto não é modificado aqui; a limpeza compartilhada ocorre no retriever,
    para que o texto original permaneça registrado nas saídas.
    """
    specs: list[QuerySpec] = []
    for row in queries:
        query_id = row["ID"]
        if query_ids is not None and query_id not in query_ids:
            continue
        specs.append(
            QuerySpec(
                query_id=query_id,
                text=row["TEXT"],
                qrels_id=query_id,
                group=group_of(query_id),
            )
        )
    return specs


def select_group_ids(
    queries: Sequence[Mapping[str, str]],
    groups: Sequence[str] = ("G1", "G2", "G3"),
) -> list[str]:
    """Seleciona todos os IDs dos grupos indicados, em ordem numérica por grupo."""
    if not groups:
        raise ValueError("Informe ao menos um grupo.")
    unknown = [group for group in groups if group not in GROUP_ID_RANGES]
    if unknown:
        raise ValueError(f"Grupos desconhecidos: {unknown}")
    ordered_groups = list(dict.fromkeys(groups))
    by_group: dict[str, list[str]] = defaultdict(list)
    for row in queries:
        by_group[group_of(row["ID"])].append(row["ID"])
    selected: list[str] = []
    for group in ordered_groups:
        selected.extend(sorted(by_group[group], key=int))
    return selected


def verify_g3_against_manifest(
    queries: Sequence[Mapping[str, str]], manifest_path: Path
) -> dict[str, object]:
    """Confere se as 50 consultas `ORIGINAL_G3` do manifesto batem com `query.csv`."""
    errors: list[str] = []
    g3_by_id = {
        row["ID"]: row["TEXT"]
        for row in queries
        if group_of(row["ID"]) == "G3"
    }
    with manifest_path.open("r", encoding="utf-8-sig", newline="") as source:
        rows = [
            row
            for row in csv.DictReader(source)
            if row.get("TIPO_VARIANTE") == "ORIGINAL_G3"
        ]

    if len(rows) != 50:
        errors.append(f"Esperadas 50 linhas ORIGINAL_G3; encontradas {len(rows)}.")

    seen_ids: set[str] = set()
    freeze_ids: set[str] = set()
    for row in rows:
        query_id = row.get("ID_VARIANTE", "")
        need_id = row.get("ID_NECESSIDADE_G3", "")
        official_id = row.get("ID_CONSULTA_OFICIAL", "")
        qrels_id = row.get("QRELS_PRINCIPAL_ID", "")
        freeze_ids.add(row.get("FREEZE_ID", ""))
        if query_id in seen_ids:
            errors.append(f"ID_VARIANTE ORIGINAL_G3 duplicado: {query_id}")
        seen_ids.add(query_id)
        if len({query_id, need_id, official_id, qrels_id}) != 1:
            errors.append(
                f"IDs divergentes na linha ORIGINAL_G3 de {query_id}: "
                f"{(query_id, need_id, official_id, qrels_id)}"
            )
        if query_id not in g3_by_id:
            errors.append(f"ORIGINAL_G3 {query_id} ausente de query.csv.")
        elif row.get("TEXTO", "") != g3_by_id[query_id]:
            errors.append(f"Texto de ORIGINAL_G3 {query_id} difere de query.csv.")

    missing = sorted(set(g3_by_id) - seen_ids, key=int)
    if missing:
        errors.append(f"Consultas G3 ausentes do manifesto: {missing}")

    return {
        "manifest_name": manifest_path.name,
        "freeze_ids": sorted(freeze_ids),
        "original_g3_rows": len(rows),
        "matches_query_csv": not errors,
        "errors": errors,
    }


def select_pilot_ids(
    queries: Sequence[Mapping[str, str]], per_group: int
) -> list[str]:
    """Seleciona os `per_group` menores IDs de cada grupo (regra determinística).

    A regra é fixada antes de observar qualquer ranking e não depende de
    qrels, textos ou métricas.
    """
    if per_group < 1:
        raise ValueError("per_group deve ser positivo.")
    by_group: dict[str, list[str]] = defaultdict(list)
    for row in queries:
        by_group[group_of(row["ID"])].append(row["ID"])
    selected: list[str] = []
    for group in GROUP_ID_RANGES:
        ids = sorted(by_group[group], key=int)
        selected.extend(ids[:per_group])
    return selected


def validate_alignment(
    *,
    corpus_keys: Collection[str],
    queries: Sequence[Mapping[str, str]],
    qrels: Qrels,
    specs: Sequence[QuerySpec],
) -> dict[str, object]:
    """Verifica a correspondência entre corpus, consultas, qrels e especificações.

    Retorna um relatório estruturado. A chave `errors` lista violações que
    impedem a avaliação; `warnings` reúne achados que exigem registro, mas não
    invalidam a execução. Nada é corrigido automaticamente.
    """
    errors: list[str] = []
    warnings: list[str] = []
    corpus_set = set(corpus_keys)

    query_ids = [row["ID"] for row in queries]
    query_id_counts = Counter(query_ids)
    duplicate_query_ids = sorted(i for i, c in query_id_counts.items() if c > 1)
    if duplicate_query_ids:
        errors.append(f"IDs de consulta duplicados: {duplicate_query_ids}")
    if any(not query_id or query_id != query_id.strip() for query_id in query_ids):
        errors.append("Há IDs de consulta vazios ou com espaços nas extremidades.")
    query_id_set = set(query_ids)

    # Grupos: intervalos de ID e coluna SOURCE devem concordar.
    source_mismatches: list[str] = []
    for row in queries:
        group = group_of(row["ID"])
        if row.get("SOURCE") != EXPECTED_SOURCES[group]:
            source_mismatches.append(row["ID"])
    if source_mismatches:
        errors.append(
            "SOURCE inconsistente com o grupo inferido pelo ID em: "
            f"{sorted(source_mismatches, key=int)}"
        )

    # qrels -> consultas e documentos (comparação exata).
    qrel_query_ids = set(qrels)
    qrel_doc_ids = {doc_id for judgments in qrels.values() for doc_id in judgments}
    qrels_missing_queries = sorted(qrel_query_ids - query_id_set)
    qrels_missing_docs = sorted(qrel_doc_ids - corpus_set)
    queries_without_qrels = sorted(query_id_set - qrel_query_ids)
    if qrels_missing_queries:
        errors.append(f"QUERY_IDs dos qrels ausentes de query.csv: {qrels_missing_queries}")
    if qrels_missing_docs:
        errors.append(
            f"DOC_IDs dos qrels ausentes do corpus (KEY): {qrels_missing_docs[:20]}"
        )
    if queries_without_qrels:
        errors.append(f"Consultas sem qrels: {queries_without_qrels}")

    invalid_scores = sorted(
        {
            score
            for judgments in qrels.values()
            for score in judgments.values()
            if score not in VALID_SCORES
        }
    )
    if invalid_scores:
        errors.append(f"SCOREs fora de {sorted(VALID_SCORES)}: {invalid_scores}")

    # Detecta quase-coincidências que uma comparação flexível esconderia.
    stripped_corpus = {key.strip() for key in corpus_set}
    near_miss = sorted(
        doc_id
        for doc_id in qrel_doc_ids
        if doc_id not in corpus_set and doc_id.strip() in stripped_corpus
    )
    if near_miss:
        errors.append(f"DOC_IDs que só coincidem após strip(): {near_miss[:20]}")

    # Especificações de consulta.
    spec_ids = [spec.query_id for spec in specs]
    duplicate_spec_ids = sorted(i for i, c in Counter(spec_ids).items() if c > 1)
    if duplicate_spec_ids:
        errors.append(f"query_id duplicado nas especificações: {duplicate_spec_ids}")
    spec_missing_qrels = sorted({spec.qrels_id for spec in specs} - qrel_query_ids)
    if spec_missing_qrels:
        errors.append(f"qrels_id sem qrels: {spec_missing_qrels}")
    original_specs_not_in_queries = sorted(
        spec.query_id
        for spec in specs
        if spec.variant == "ORIGINAL" and spec.query_id not in query_id_set
    )
    if original_specs_not_in_queries:
        errors.append(
            f"Consultas ORIGINAL ausentes de query.csv: {original_specs_not_in_queries}"
        )
    own_qrels_mismatch = sorted(
        spec.query_id
        for spec in specs
        if spec.variant == "ORIGINAL" and spec.qrels_id != spec.query_id
    )
    if own_qrels_mismatch:
        errors.append(
            f"Consultas ORIGINAL com qrels de outro ID: {own_qrels_mismatch}"
        )

    # Positivos por limiar de relevância binária.
    def _without_positive(threshold: int) -> list[str]:
        return sorted(
            {
                spec.query_id
                for spec in specs
                if not any(
                    score >= threshold for score in qrels.get(spec.qrels_id, {}).values()
                )
            },
            key=lambda value: (len(value), value),
        )

    without_rel1 = _without_positive(1)
    without_rel2 = _without_positive(2)
    if without_rel1:
        warnings.append(
            "Consultas sem documento com SCORE >= 1 (excluídas dos agregados): "
            f"{without_rel1}"
        )
    if without_rel2:
        warnings.append(
            "Consultas sem documento com SCORE >= 2 (excluídas apenas das "
            f"métricas secundárias): {without_rel2}"
        )

    judgments_per_query = Counter({q: len(j) for q, j in qrels.items()})
    counts = list(judgments_per_query.values())
    return {
        "validation_passed": not errors,
        "errors": errors,
        "warnings": warnings,
        "corpus_documents": len(corpus_set),
        "queries": len(query_ids),
        "qrels_queries": len(qrel_query_ids),
        "qrels_rows": sum(len(j) for j in qrels.values()),
        "qrels_distinct_docs": len(qrel_doc_ids),
        "qrels_docs_missing_from_corpus": qrels_missing_docs,
        "qrels_queries_missing_from_query_csv": qrels_missing_queries,
        "queries_without_qrels": queries_without_qrels,
        "judgments_per_query": {
            "minimum": min(counts, default=0),
            "maximum": max(counts, default=0),
        },
        "score_distribution": dict(
            sorted(Counter(s for j in qrels.values() for s in j.values()).items())
        ),
        "specs": len(specs),
        "specs_without_positive_score_ge_1": without_rel1,
        "specs_without_positive_score_ge_2": without_rel2,
        "id_comparison": "exata (strings, sem strip nem conversão numérica)",
    }


def ensure_valid(report: Mapping[str, object]) -> None:
    """Interrompe a execução se o relatório de alinhamento contiver erros."""
    errors = report.get("errors") or []
    if errors:
        raise ValueError("Alinhamento de IDs inválido: " + " | ".join(map(str, errors)))
