"""Preparação auditável dos pares candidatos de consultas G2/G3."""

from __future__ import annotations

import csv
from collections.abc import Iterable
from pathlib import Path


REVIEW_FIELDS = (
    "REVISAO_SEMANTICA",
    "OBSERVACOES",
    "REVISOR",
    "DATA_REVISAO",
)
OUTPUT_FIELDS = (
    "NUMERO_PAR",
    "ID_G2",
    "TEXTO_G2",
    "FONTE_G2",
    "ID_G3",
    "TEXTO_G3",
    "FONTE_G3",
    "REGRA_ID_OK",
    *REVIEW_FIELDS,
)
ALLOWED_REVIEW_STATUSES = {
    "PENDENTE",
    "EQUIVALENTE",
    "DUVIDOSO",
    "NAO_EQUIVALENTE",
}


def read_queries(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        required = {"ID", "TEXT", "SOURCE"}
        if not required.issubset(reader.fieldnames or ()):
            raise ValueError(f"Esquema inesperado em {path}: {reader.fieldnames}")
        return list(reader)


def build_candidate_pairs(
    queries: Iterable[dict[str, str]],
    g2_ids: Iterable[int] = range(51, 101),
    offset: int = 50,
) -> list[dict[str, str]]:
    """Pareia consultas apenas pela regra estrutural ID_G3 = ID_G2 + offset."""

    by_id: dict[str, dict[str, str]] = {}
    duplicate_ids: list[str] = []
    for query in queries:
        query_id = query["ID"].strip()
        if query_id in by_id:
            duplicate_ids.append(query_id)
        by_id[query_id] = query
    if duplicate_ids:
        raise ValueError(f"IDs de consulta duplicados: {sorted(set(duplicate_ids))}")

    pairs: list[dict[str, str]] = []
    missing: list[str] = []
    for pair_number, g2_id_number in enumerate(g2_ids, start=1):
        g2_id = str(g2_id_number)
        g3_id = str(g2_id_number + offset)
        g2 = by_id.get(g2_id)
        g3 = by_id.get(g3_id)
        if g2 is None or g3 is None:
            missing.append(f"{g2_id}/{g3_id}")
            continue
        pairs.append(
            {
                "NUMERO_PAR": str(pair_number),
                "ID_G2": g2_id,
                "TEXTO_G2": g2["TEXT"].strip(),
                "FONTE_G2": g2["SOURCE"].strip(),
                "ID_G3": g3_id,
                "TEXTO_G3": g3["TEXT"].strip(),
                "FONTE_G3": g3["SOURCE"].strip(),
                "REGRA_ID_OK": "SIM",
                "REVISAO_SEMANTICA": "PENDENTE",
                "OBSERVACOES": "",
                "REVISOR": "",
                "DATA_REVISAO": "",
            }
        )
    if missing:
        raise ValueError(f"Pares candidatos ausentes: {missing}")
    return pairs


def merge_existing_reviews(
    pairs: list[dict[str, str]], existing_rows: Iterable[dict[str, str]]
) -> list[dict[str, str]]:
    """Preserva somente os campos de revisão humana de uma planilha anterior."""

    existing_by_key = {
        (row.get("ID_G2", "").strip(), row.get("ID_G3", "").strip()): row
        for row in existing_rows
    }
    current_keys = {(row["ID_G2"], row["ID_G3"]) for row in pairs}
    unexpected = sorted(set(existing_by_key) - current_keys)
    if unexpected:
        raise ValueError(f"A planilha anterior contém pares inesperados: {unexpected}")

    for pair in pairs:
        previous = existing_by_key.get((pair["ID_G2"], pair["ID_G3"]))
        if previous is None:
            continue
        status = previous.get("REVISAO_SEMANTICA", "PENDENTE").strip().upper()
        if status not in ALLOWED_REVIEW_STATUSES:
            raise ValueError(
                f"Status de revisão inválido no par {pair['ID_G2']}/{pair['ID_G3']}: "
                f"{status!r}"
            )
        pair["REVISAO_SEMANTICA"] = status
        for field in REVIEW_FIELDS[1:]:
            pair[field] = previous.get(field, "").strip()
    return pairs


def read_existing_review(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8-sig", newline="") as source:
        return list(csv.DictReader(source))


def write_review_csv(path: Path, pairs: Iterable[dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as target:
        writer = csv.DictWriter(target, fieldnames=OUTPUT_FIELDS)
        writer.writeheader()
        writer.writerows(pairs)


def _markdown_cell(value: str) -> str:
    return value.replace("|", "\\|").replace("\r", " ").replace("\n", " ")


def render_review_markdown(
    pairs: list[dict[str, str]],
    dataset_revision: str,
) -> str:
    status_counts = {
        status: sum(pair["REVISAO_SEMANTICA"] == status for pair in pairs)
        for status in sorted(ALLOWED_REVIEW_STATUSES)
    }
    lines = [
        "# Revisão do pareamento candidato G2/G3",
        "",
        "> **Status:** tabela gerada automaticamente; a equivalência semântica ainda "
        "depende da minha revisão humana.",
        "",
        "Eu gerei esta tabela a partir de `query.csv` do JurisTCU, revisão "
        f"`{dataset_revision}`, usando somente a regra candidata `ID_G3 = ID_G2 + 50`. "
        "Essa regra confirma a disponibilidade e o alinhamento estrutural dos IDs, mas "
        "não demonstra que os textos preservam a mesma intenção de consulta.",
        "",
        "A planilha editável fica em "
        "`data/processed/g2_g3_pairs_review.csv`. Para cada par, eu devo preencher "
        "`REVISAO_SEMANTICA` com `EQUIVALENTE`, `DUVIDOSO` ou `NAO_EQUIVALENTE`, "
        "registrar a justificativa em `OBSERVACOES` e informar `REVISOR` e "
        "`DATA_REVISAO`. Ao executar novamente o script, esses campos são preservados.",
        "",
        "## Resumo da revisão",
        "",
        f"- Total de pares candidatos: **{len(pairs)}**.",
        f"- Pendentes: **{status_counts['PENDENTE']}**.",
        f"- Equivalentes: **{status_counts['EQUIVALENTE']}**.",
        f"- Duvidosos: **{status_counts['DUVIDOSO']}**.",
        f"- Não equivalentes: **{status_counts['NAO_EQUIVALENTE']}**.",
        "",
        "## Tabela dos 50 pares",
        "",
        "| Par | G2 (palavras-chave) | G3 (pergunta completa) | Revisão semântica | Observações |",
        "| ---: | --- | --- | --- | --- |",
    ]
    for pair in pairs:
        g2 = f"`{pair['ID_G2']}` — {_markdown_cell(pair['TEXTO_G2'])}"
        g3 = f"`{pair['ID_G3']}` — {_markdown_cell(pair['TEXTO_G3'])}"
        lines.append(
            "| "
            + " | ".join(
                (
                    pair["NUMERO_PAR"],
                    g2,
                    g3,
                    pair["REVISAO_SEMANTICA"],
                    _markdown_cell(pair["OBSERVACOES"]),
                )
            )
            + " |"
        )
    lines.extend(
        [
            "",
            "## Critério de decisão",
            "",
            "- `EQUIVALENTE`: G2 e G3 expressam essencialmente a mesma necessidade "
            "informacional, sem diferença material de escopo, condição ou objeto.",
            "- `DUVIDOSO`: existe ambiguidade ou diferença potencial de especificidade que "
            "exige discussão antes de incluir o par no experimento.",
            "- `NAO_EQUIVALENTE`: há mudança material de intenção, escopo, condição ou "
            "objeto; o par não deve entrar como reformulação equivalente.",
            "",
            "A decisão sobre equivalência não valida automaticamente o compartilhamento "
            "de qrels. Os qrels de G2 e G3 continuam separados até que o protocolo de "
            "relevância seja fundamentado e validado.",
            "",
        ]
    )
    return "\n".join(lines)
