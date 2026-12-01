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
QREL_AUDIT_FIELDS = (
    "QRELS_G2",
    "QRELS_G3",
    "QRELS_INTERSECAO",
    "QRELS_UNIAO",
    "NOTAS_IGUAIS_INTERSECAO",
    "NOTAS_DIFERENTES_INTERSECAO",
    "POSITIVOS_L1_INTERSECAO",
    "POSITIVOS_L1_UNIAO",
    "POSITIVOS_L2_INTERSECAO",
    "POSITIVOS_L2_UNIAO",
    "CONJUNTO_JULGADO_IGUAL",
    "QRELS_COMPLETOS_IGUAIS",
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
    *QREL_AUDIT_FIELDS,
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


def read_qrels(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        required = {"QUERY_ID", "DOC_ID", "SCORE"}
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


def attach_qrel_audit(
    pairs: list[dict[str, str]], qrels: Iterable[dict[str, str]]
) -> list[dict[str, str]]:
    """Anexa diagnósticos sem tratar qrels distintos como relevância discordante."""

    by_query: dict[str, dict[str, int]] = {}
    duplicates: list[str] = []
    for row in qrels:
        query_id = row["QUERY_ID"].strip()
        doc_id = row["DOC_ID"].strip()
        query_qrels = by_query.setdefault(query_id, {})
        if doc_id in query_qrels:
            duplicates.append(f"{query_id}/{doc_id}")
        try:
            query_qrels[doc_id] = int(row["SCORE"].strip())
        except ValueError as error:
            raise ValueError(
                f"SCORE inválido em {query_id}/{doc_id}: {row['SCORE']!r}"
            ) from error
    if duplicates:
        raise ValueError(f"Qrels duplicados: {sorted(set(duplicates))}")

    for pair in pairs:
        g2 = by_query.get(pair["ID_G2"])
        g3 = by_query.get(pair["ID_G3"])
        if g2 is None or g3 is None:
            raise ValueError(
                "Qrels ausentes para o par "
                f"{pair['ID_G2']}/{pair['ID_G3']}"
            )
        docs_g2 = set(g2)
        docs_g3 = set(g3)
        shared = docs_g2 & docs_g3
        equal_scores = sum(g2[doc_id] == g3[doc_id] for doc_id in shared)

        positive_sets: dict[int, tuple[set[str], set[str]]] = {}
        for threshold in (1, 2):
            positive_sets[threshold] = (
                {doc_id for doc_id, score in g2.items() if score >= threshold},
                {doc_id for doc_id, score in g3.items() if score >= threshold},
            )

        pair.update(
            {
                "QRELS_G2": str(len(docs_g2)),
                "QRELS_G3": str(len(docs_g3)),
                "QRELS_INTERSECAO": str(len(shared)),
                "QRELS_UNIAO": str(len(docs_g2 | docs_g3)),
                "NOTAS_IGUAIS_INTERSECAO": str(equal_scores),
                "NOTAS_DIFERENTES_INTERSECAO": str(len(shared) - equal_scores),
                "POSITIVOS_L1_INTERSECAO": str(
                    len(positive_sets[1][0] & positive_sets[1][1])
                ),
                "POSITIVOS_L1_UNIAO": str(
                    len(positive_sets[1][0] | positive_sets[1][1])
                ),
                "POSITIVOS_L2_INTERSECAO": str(
                    len(positive_sets[2][0] & positive_sets[2][1])
                ),
                "POSITIVOS_L2_UNIAO": str(
                    len(positive_sets[2][0] | positive_sets[2][1])
                ),
                "CONJUNTO_JULGADO_IGUAL": "SIM" if docs_g2 == docs_g3 else "NAO",
                "QRELS_COMPLETOS_IGUAIS": "SIM" if g2 == g3 else "NAO",
            }
        )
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
    intersections = [int(pair["QRELS_INTERSECAO"]) for pair in pairs]
    unions = [int(pair["QRELS_UNIAO"]) for pair in pairs]
    equal_scores = sum(int(pair["NOTAS_IGUAIS_INTERSECAO"]) for pair in pairs)
    different_scores = sum(
        int(pair["NOTAS_DIFERENTES_INTERSECAO"]) for pair in pairs
    )
    shared_judgments = equal_scores + different_scores
    equal_score_percentage = (
        100 * equal_scores / shared_judgments if shared_judgments else 0
    )
    all_shared_scores_equal = sum(
        pair["NOTAS_DIFERENTES_INTERSECAO"] == "0" for pair in pairs
    )
    positive_l1_equal = sum(
        pair["POSITIVOS_L1_INTERSECAO"] == pair["POSITIVOS_L1_UNIAO"]
        for pair in pairs
    )
    positive_l2_equal_pairs = [
        pair["NUMERO_PAR"]
        for pair in pairs
        if pair["POSITIVOS_L2_INTERSECAO"] == pair["POSITIVOS_L2_UNIAO"]
    ]
    lines = [
        "# Revisão do pareamento candidato G2/G3",
        "",
        "> **Status:** triagem semântica assistida concluída em 01/12/2026. Os pares "
        "duvidosos e a aceitação metodológica dos demais ainda dependem da minha "
        "validação humana; esta auditoria não é resultado experimental.",
        "",
        "Eu gerei esta tabela a partir de `query.csv` do JurisTCU, revisão "
        f"`{dataset_revision}`, usando somente a regra candidata `ID_G3 = ID_G2 + 50`. "
        "Essa regra confirma a disponibilidade e o alinhamento estrutural dos IDs, mas "
        "não demonstra que os textos preservam a mesma intenção de consulta.",
        "",
        "As anotações versionadas ficam em "
        "`docs/pareamento-g2-g3-revisao.csv`; a planilha derivada completa fica em "
        "`data/processed/g2_g3_pairs_review.csv`. O script combina as anotações com "
        "`query.csv` e `qrel.csv`, sem modificar os dados originais.",
        "",
        "## Documento de origem",
        "",
        "[Fernandes et al. (2026)](https://doi.org/10.1007/s10579-025-09881-w) "
        "descrevem que G2 e G3 foram construídos a partir "
        "dos mesmos 50 documentos mais acessados. Para cada `ENUNCIADO`, uma pergunta "
        "gerada foi refinada e então representada em palavras-chave (G2) e como "
        "pergunta completa (G3). Isso sustenta a origem comum pretendida dos pares "
        "na ordem publicada.",
        "",
        "Entretanto, `query.csv`, `qrel.csv` e `doc.csv` não registram a ligação entre "
        "cada consulta sintética e o `KEY` do documento usado para gerá-la. Assim, eu "
        "não consigo conferir a igualdade do identificador do documento de origem "
        "par a par apenas com os arquivos distribuídos. O campo `RANK` de `qrel.csv` "
        "pertence à seleção de candidatos para julgamento e não será tratado como "
        "identificador de origem.",
        "",
        "## Resumo da revisão",
        "",
        f"- Total de pares candidatos: **{len(pairs)}**.",
        f"- Pendentes: **{status_counts['PENDENTE']}**.",
        f"- Equivalentes: **{status_counts['EQUIVALENTE']}**.",
        f"- Duvidosos: **{status_counts['DUVIDOSO']}**.",
        f"- Não equivalentes: **{status_counts['NAO_EQUIVALENTE']}**.",
        "",
        "## Correspondência dos julgamentos",
        "",
        "Cada consulta tem 15 documentos julgados, mas nenhum par possui o mesmo "
        "conjunto de documentos nem os mesmos qrels completos.",
        "",
        f"- Interseção por par: **{min(intersections)} a {max(intersections)}**, com "
        f"média **{sum(intersections) / len(intersections):.2f}**.",
        f"- União por par: **{min(unions)} a {max(unions)}**, com média "
        f"**{sum(unions) / len(unions):.2f}**.",
        f"- Entre os **{shared_judgments}** julgamentos compartilhados, "
        f"**{equal_scores}** ({equal_score_percentage:.2f}%) mantêm a mesma nota e "
        f"**{different_scores}** mudam de nota.",
        f"- Em **{all_shared_scores_equal}** pares, todos os documentos compartilhados "
        "mantêm a nota; isso não torna os qrels completos iguais.",
        f"- Com `SCORE >= 1`, **{positive_l1_equal}** pares têm conjuntos positivos "
        "idênticos.",
        "- Com `SCORE >= 2`, os conjuntos positivos são idênticos somente nos pares "
        f"**{', '.join(positive_l2_equal_pairs)}**.",
        "",
        "Essas diferenças são compatíveis com pools e julgamentos específicos de cada "
        "formulação. Um documento ausente de um qrel é não julgado naquela consulta; "
        "a ausência não demonstra irrelevância nem discordância de nota.",
        "",
        "## Tabela dos 50 pares",
        "",
        "| Par | G2 (palavras-chave) | G3 (pergunta completa) | Revisão | Qrels comuns/união | Notas iguais/diferentes | Observações |",
        "| ---: | --- | --- | --- | ---: | ---: | --- |",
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
                    f"{pair['QRELS_INTERSECAO']}/{pair['QRELS_UNIAO']}",
                    f"{pair['NOTAS_IGUAIS_INTERSECAO']}/{pair['NOTAS_DIFERENTES_INTERSECAO']}",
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
            "## Pontos que exigem decisão metodológica",
            "",
            "1. Decidir se a descrição do processo de geração e o alinhamento textual "
            "são evidência suficiente da origem comum ou se devo obter dos autores a "
            "tabela `consulta -> KEY` antes da análise principal.",
            "2. Validar humanamente os pares marcados como `DUVIDOSO` e decidir entre "
            "excluí-los, mantê-los em estrato separado ou criar uma nova variante "
            "corrigida. Alterar silenciosamente o texto G2 não é aceitável.",
            "3. Manter os qrels G3 fixos na análise principal e os qrels G2 fixos na "
            "sensibilidade, como já planejado, somente após aceitar o par semântico; "
            "não misturar os agregados.",
            "4. Decidir se a incompletude e a diferença dos pools justificam uma nova "
            "rodada de julgamento sobre a união dos documentos. A união automática de "
            "qrels não é válida, pois documentos ausentes são não julgados.",
            "5. Registrar quem fez a validação humana final, a data, o critério aplicado "
            "e qualquer divergência em relação a esta triagem assistida.",
            "",
        ]
    )
    return "\n".join(lines)
