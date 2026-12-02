"""Preparação auditável dos pares candidatos de consultas G2/G3."""

from __future__ import annotations

import csv
from collections import Counter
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


def _index_rows_by_pair(
    rows: Iterable[dict[str, str]], label: str
) -> dict[str, dict[str, str]]:
    indexed: dict[str, dict[str, str]] = {}
    duplicates: list[str] = []
    for row in rows:
        pair_number = row.get("NUMERO_PAR", "").strip()
        if not pair_number:
            raise ValueError(f"{label}: NUMERO_PAR vazio.")
        if pair_number in indexed:
            duplicates.append(pair_number)
        indexed[pair_number] = row
    if duplicates:
        raise ValueError(f"{label}: pares duplicados: {sorted(set(duplicates))}")
    return indexed


def validate_validation_artifacts(
    pairs: list[dict[str, str]],
    human_rows: Iterable[dict[str, str]],
    derived_rows: Iterable[dict[str, str]],
    eligibility_rows: Iterable[dict[str, str]],
) -> dict[str, object]:
    """Valida revisão humana, variantes curtas e manifesto de elegibilidade."""

    pairs_by_number = {pair["NUMERO_PAR"]: pair for pair in pairs}
    human_by_pair = _index_rows_by_pair(human_rows, "Revisão humana")
    derived_by_pair = _index_rows_by_pair(derived_rows, "Variantes derivadas")
    eligibility_by_pair = _index_rows_by_pair(
        eligibility_rows, "Elegibilidade experimental"
    )
    expected_pairs = set(pairs_by_number)
    if set(human_by_pair) != expected_pairs:
        raise ValueError("A revisão humana não contém exatamente os pares esperados.")
    if set(eligibility_by_pair) != expected_pairs:
        raise ValueError("A elegibilidade não contém exatamente os pares esperados.")

    human_counts: Counter[str] = Counter()
    agreement_count = 0
    dubious_pairs: set[str] = set()
    for pair_number, pair in pairs_by_number.items():
        human = human_by_pair[pair_number]
        if (
            human.get("ID_G2", "").strip() != pair["ID_G2"]
            or human.get("ID_G3", "").strip() != pair["ID_G3"]
        ):
            raise ValueError(f"Revisão humana desalinhada no par {pair_number}.")
        status = human.get("REVISAO_HUMANA", "").strip().upper()
        if status not in ALLOWED_REVIEW_STATUSES - {"PENDENTE"}:
            raise ValueError(
                f"Status humano inválido no par {pair_number}: {status!r}"
            )
        if not human.get("REVISOR", "").strip() or not human.get(
            "DATA_SUBMISSAO", ""
        ).strip():
            raise ValueError(f"Revisor ou data ausente no par {pair_number}.")
        human_counts[status] += 1
        agreement_count += status == pair["REVISAO_SEMANTICA"]
        if status != "EQUIVALENTE":
            dubious_pairs.add(pair_number)

    if set(derived_by_pair) != dubious_pairs:
        raise ValueError(
            "As variantes derivadas não correspondem exatamente aos pares humanos "
            "não aceitos como equivalentes."
        )

    derived_ids: set[str] = set()
    for pair_number, derived in derived_by_pair.items():
        pair = pairs_by_number[pair_number]
        if (
            derived.get("ID_G2", "").strip() != pair["ID_G2"]
            or derived.get("ID_G3", "").strip() != pair["ID_G3"]
            or derived.get("QRELS_REFERENCIA", "").strip() != pair["ID_G3"]
        ):
            raise ValueError(f"Variante derivada desalinhada no par {pair_number}.")
        variant_id = derived.get("ID_VARIANTE", "").strip()
        if not variant_id or variant_id in derived_ids:
            raise ValueError(f"ID derivado vazio ou duplicado no par {pair_number}.")
        derived_ids.add(variant_id)
        if (
            derived.get("REVISAO_HUMANA", "").strip().upper() != "EQUIVALENTE"
            or derived.get("ORIGEM", "").strip() != "DERIVADA_G3"
            or not derived.get("NOVA_VARIANTE", "").strip()
            or not derived.get("REVISOR", "").strip()
            or not derived.get("DATA_SUBMISSAO", "").strip()
        ):
            raise ValueError(f"Variante derivada não validada no par {pair_number}.")

    short_eligible = 0
    cross_eligible = 0
    concordant_eligible = 0
    full_pending = 0
    for pair_number, pair in pairs_by_number.items():
        human_status = human_by_pair[pair_number]["REVISAO_HUMANA"].strip().upper()
        eligibility = eligibility_by_pair[pair_number]
        expected_concordance = (
            pair["REVISAO_SEMANTICA"] == "EQUIVALENTE"
            and human_status == "EQUIVALENTE"
        )
        if (
            eligibility.get("ID_G2", "").strip() != pair["ID_G2"]
            or eligibility.get("ID_G3", "").strip() != pair["ID_G3"]
            or eligibility.get("TRIAGEM_ASSISTIDA", "").strip().upper()
            != pair["REVISAO_SEMANTICA"]
            or eligibility.get("REVISAO_HUMANA_G2", "").strip().upper()
            != human_status
            or eligibility.get("QRELS_PRINCIPAL_ID", "").strip() != pair["ID_G3"]
        ):
            raise ValueError(f"Elegibilidade desalinhada no par {pair_number}.")

        is_human_equivalent = human_status == "EQUIVALENTE"
        expected_variant_id = (
            pair["ID_G2"]
            if is_human_equivalent
            else derived_by_pair[pair_number]["ID_VARIANTE"].strip()
        )
        expected_origin = "G2_OFICIAL" if is_human_equivalent else "DERIVADA_G3"
        expected_cross = "SIM" if is_human_equivalent else "NAO"
        expected_sensitivity = pair["ID_G2"] if is_human_equivalent else ""
        if (
            eligibility.get("ID_VARIANTE_CURTA", "").strip() != expected_variant_id
            or eligibility.get("ORIGEM_VARIANTE_CURTA", "").strip()
            != expected_origin
            or eligibility.get("REVISAO_VARIANTE_CURTA", "").strip().upper()
            != "EQUIVALENTE"
            or eligibility.get("ELEGIVEL_ETAPA_CURTA", "").strip() != "SIM"
            or eligibility.get("ELEGIVEL_CRUZADA_G2_G3", "").strip()
            != expected_cross
            or eligibility.get("QRELS_SENSIBILIDADE_ID", "").strip()
            != expected_sensitivity
            or eligibility.get(
                "ELEGIVEL_SUBCONJUNTO_CONCORDANTE_37", ""
            ).strip()
            != ("SIM" if expected_concordance else "NAO")
            or eligibility.get("STATUS_PRINCIPAL_COMPLETO", "").strip()
            != "PENDENTE_VARIANTES_COLOQUIAL_E_RUIDO"
        ):
            raise ValueError(f"Regra de elegibilidade inválida no par {pair_number}.")

        short_eligible += eligibility["ELEGIVEL_ETAPA_CURTA"].strip() == "SIM"
        cross_eligible += eligibility["ELEGIVEL_CRUZADA_G2_G3"].strip() == "SIM"
        concordant_eligible += (
            eligibility["ELEGIVEL_SUBCONJUNTO_CONCORDANTE_37"].strip() == "SIM"
        )
        full_pending += (
            eligibility.get("STATUS_PRINCIPAL_COMPLETO", "").strip()
            == "PENDENTE_VARIANTES_COLOQUIAL_E_RUIDO"
        )

    return {
        "human_equivalent": human_counts["EQUIVALENTE"],
        "human_doubtful": human_counts["DUVIDOSO"],
        "human_not_equivalent": human_counts["NAO_EQUIVALENTE"],
        "agreement_count": agreement_count,
        "agreement_percentage": 100 * agreement_count / len(pairs) if pairs else 0,
        "derived_count": len(derived_by_pair),
        "short_eligible": short_eligible,
        "cross_eligible": cross_eligible,
        "concordant_eligible": concordant_eligible,
        "full_pending": full_pending,
    }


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
    validation_summary: dict[str, object] | None = None,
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
        "> **Status:** triagem semântica assistida preservada abaixo. Minha validação "
        "humana dos 50 pares e das quatro variantes curtas derivadas foi concluída "
        "em 01/12/2026; esta auditoria não é resultado experimental.",
        "",
        "Eu gerei esta tabela a partir de `query.csv` do JurisTCU, revisão "
        f"`{dataset_revision}`, usando somente a regra candidata `ID_G3 = ID_G2 + 50`. "
        "Essa regra confirma a disponibilidade e o alinhamento estrutural dos IDs, mas "
        "não demonstra que os textos preservam a mesma intenção de consulta.",
        "",
        "As anotações versionadas ficam em "
        "`data/validation/pareamento-g2-g3-revisao.csv`; a planilha derivada completa fica em "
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
        "## Resumo da triagem assistida",
        "",
        f"- Total de pares candidatos: **{len(pairs)}**.",
        f"- Pendentes: **{status_counts['PENDENTE']}**.",
        f"- Equivalentes: **{status_counts['EQUIVALENTE']}**.",
        f"- Duvidosos: **{status_counts['DUVIDOSO']}**.",
        f"- Não equivalentes: **{status_counts['NAO_EQUIVALENTE']}**.",
        "",
    ]
    if validation_summary is not None:
        lines.extend(
            [
                "## Validação humana e elegibilidade da etapa curta",
                "",
                f"- G2 oficiais equivalentes na revisão humana: "
                f"**{validation_summary['human_equivalent']}**.",
                f"- G2 oficiais mantidas como duvidosas: "
                f"**{validation_summary['human_doubtful']}**.",
                f"- Novas variantes curtas derivadas de G3 e validadas: "
                f"**{validation_summary['derived_count']}**.",
                f"- Concordância entre triagem assistida e revisão humana: "
                f"**{validation_summary['agreement_count']}/{len(pairs)} "
                f"({validation_summary['agreement_percentage']:.0f}%)**.",
                f"- Necessidades elegíveis na etapa curta: "
                f"**{validation_summary['short_eligible']}**.",
                f"- Pares oficiais elegíveis para avaliação cruzada G2/G3: "
                f"**{validation_summary['cross_eligible']}**.",
                f"- Pares no subconjunto concordante: "
                f"**{validation_summary['concordant_eligible']}**.",
                f"- Necessidades ainda pendentes no conjunto completo: "
                f"**{validation_summary['full_pending']}**.",
                "",
                "Os registros humanos permanecem separados da triagem assistida: "
                "[`pareamento-g2-g3-validacao-humana.csv`](../../data/validation/pareamento-g2-g3-validacao-humana.csv), "
                "[`pareamento-g2-g3-variantes-curtas-validacao-humana.csv`](../../data/validation/pareamento-g2-g3-variantes-curtas-validacao-humana.csv) "
                "e [`pareamento-g2-g3-elegibilidade-experimental.csv`](../../data/manifests/pareamento-g2-g3-elegibilidade-experimental.csv). "
                "O [histórico metodológico](../historico/historico-validacao-e-qrels.md) registra "
                "as decisões e limitações.",
                "",
                "As variantes coloquiais e com ruído ortográfico já foram geradas "
                "e passaram por revisão assistida. O conjunto principal completo "
                "continua pendente da confirmação humana dessas 100 variantes e "
                "do congelamento do manifesto.",
                "",
            ]
        )
    lines.extend(
        [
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
            f"- Em **{all_shared_scores_equal}** pares, todos os documentos "
            "compartilhados mantêm a nota; isso não torna os qrels completos iguais.",
            f"- Com `SCORE >= 1`, **{positive_l1_equal}** pares têm conjuntos "
            "positivos idênticos.",
            "- Com `SCORE >= 2`, os conjuntos positivos são idênticos somente nos "
            f"pares **{', '.join(positive_l2_equal_pairs)}**.",
            "",
            "Essas diferenças são compatíveis com pools e julgamentos específicos "
            "de cada formulação. Um documento ausente de um qrel é não julgado "
            "naquela consulta; a ausência não demonstra irrelevância nem "
            "discordância de nota.",
            "",
            "## Tabela dos 50 pares",
            "",
            "| Par | G2 (palavras-chave) | G3 (pergunta completa) | Revisão | "
            "Qrels comuns/união | Notas iguais/diferentes | Observações |",
            "| ---: | --- | --- | --- | ---: | ---: | --- |",
        ]
    )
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
            "A decisão sobre equivalência não valida automaticamente o compartilhamento de qrels. Os qrels originais continuam separados. A avaliação com referência fixa só se aplica às variantes semanticamente validadas.",
            "",
            "## Decisões metodológicas consolidadas — 01/12/2026",
            "",
            "1. Não exigir a tabela `consulta -> KEY` como pré-condição; registrar a impossibilidade de verificar a origem documental individual.",
            "2. A validação humana dos pares e das quatro formas curtas derivadas "
            "foi concluída antes de observar resultados. Preservar os originais e "
            "excluir do principal completo necessidades sem quatro variantes "
            "validadas.",
            "3. Usar qrels G3 fixos no principal e avaliação cruzada G2/G3 no subconjunto com par oficial validado, conforme [protocolo v0.5](../metodologia/protocolo-experimental.md). Reportar Judged@10 e Overlap@10 separadamente.",
            "4. Não gerar novos julgamentos jurídicos no escopo principal nem unir automaticamente notas dos qrels. Registrar a incompletude como ameaça à validade.",
            "5. A revisão humana dos 50 pares e das quatro variantes curtas derivadas "
            "está registrada separadamente da triagem assistida. O manifesto atual "
            "define a elegibilidade da etapa curta. As 100 novas variantes e sua "
            "revisão assistida estão em registro separado; o manifesto final ainda "
            "depende de confirmação humana.",
            "",
        ]
    )
    return "\n".join(lines)
