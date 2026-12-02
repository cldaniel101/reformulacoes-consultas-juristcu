"""Validação estrutural das variantes coloquiais e com ruído ortográfico."""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable, Mapping
import unicodedata


VARIANT_TYPES = {"COLOQUIAL", "RUIDO_ORTOGRAFICO"}
SEMANTIC_CHECK_FIELDS = (
    "PRESERVA_INTENCAO",
    "PRESERVA_ENTIDADES",
    "PRESERVA_CONDICOES",
    "PRESERVA_EXCECOES",
    "PRESERVA_ESCOPO",
    "PRESERVA_POLARIDADE",
)


def _is_single_deletion(original: str, perturbed: str) -> bool:
    return len(original) == len(perturbed) + 1 and any(
        original[:index] + original[index + 1 :] == perturbed
        for index in range(len(original))
    )


def _is_single_duplication(original: str, perturbed: str) -> bool:
    if len(perturbed) != len(original) + 1:
        return False
    for index, character in enumerate(perturbed):
        is_repeated_neighbor = (
            index > 0 and character == perturbed[index - 1]
        ) or (index + 1 < len(perturbed) and character == perturbed[index + 1])
        if (
            is_repeated_neighbor
            and perturbed[:index] + perturbed[index + 1 :] == original
        ):
            return True
    return False


def _is_adjacent_transposition(original: str, perturbed: str) -> bool:
    return len(original) == len(perturbed) and any(
        original[:index]
        + original[index + 1]
        + original[index]
        + original[index + 2 :]
        == perturbed
        for index in range(len(original) - 1)
    )


def _without_diacritics(value: str) -> str:
    return "".join(
        character
        for character in unicodedata.normalize("NFD", value)
        if not unicodedata.combining(character)
    )


def _is_diacritic_removal(original: str, perturbed: str) -> bool:
    return (
        len(original) == len(perturbed)
        and sum(
            original_character != perturbed_character
            for original_character, perturbed_character in zip(
                original, perturbed, strict=True
            )
        )
        == 1
        and _without_diacritics(original) == _without_diacritics(perturbed)
    )


NOISE_OPERATION_CHECKS = {
    "DELECAO_CARACTERE": _is_single_deletion,
    "DUPLICACAO_CARACTERE": _is_single_duplication,
    "TRANSPOSICAO_ADJACENTE": _is_adjacent_transposition,
    "REMOCAO_DIACRITICO": _is_diacritic_removal,
}


def _index_g3_queries(
    queries: Iterable[Mapping[str, str]],
) -> dict[str, str]:
    indexed: dict[str, str] = {}
    for query in queries:
        query_id = query.get("ID", "").strip()
        if query_id in indexed:
            raise ValueError(f"ID de consulta duplicado: {query_id}")
        if query_id.isdigit() and 101 <= int(query_id) <= 150:
            indexed[query_id] = query.get("TEXT", "").strip()
    expected = {str(query_id) for query_id in range(101, 151)}
    if set(indexed) != expected:
        missing = sorted(expected - set(indexed), key=int)
        unexpected = sorted(set(indexed) - expected, key=int)
        raise ValueError(
            f"Conjunto G3 inesperado; ausentes={missing}, inesperados={unexpected}."
        )
    return indexed


def _validate_single_token_noise(row: Mapping[str, str], g3_text: str) -> None:
    original_tokens = g3_text.split()
    variant_tokens = row["TEXTO_VARIANTE"].strip().split()
    if len(original_tokens) != len(variant_tokens):
        raise ValueError(
            f"Ruído em {row['ID_VARIANTE']} alterou a quantidade de tokens."
        )
    differences = [
        index
        for index, (original, variant) in enumerate(
            zip(original_tokens, variant_tokens, strict=True)
        )
        if original != variant
    ]
    if len(differences) != 1:
        raise ValueError(
            f"Ruído em {row['ID_VARIANTE']} deve alterar exatamente um token; "
            f"encontrados={len(differences)}."
        )
    position = differences[0]
    if row.get("TERMO_ORIGINAL", "").strip() != original_tokens[position]:
        raise ValueError(f"TERMO_ORIGINAL incorreto em {row['ID_VARIANTE']}.")
    if row.get("TERMO_PERTURBADO", "").strip() != variant_tokens[position]:
        raise ValueError(f"TERMO_PERTURBADO incorreto em {row['ID_VARIANTE']}.")
    if not row.get("OPERACAO_RUIDO", "").strip():
        raise ValueError(f"OPERACAO_RUIDO ausente em {row['ID_VARIANTE']}.")
    operation = row["OPERACAO_RUIDO"].strip()
    operation_check = NOISE_OPERATION_CHECKS.get(operation)
    if operation_check is None or not operation_check(
        original_tokens[position], variant_tokens[position]
    ):
        raise ValueError(
            f"Operação {operation!r} não corresponde aos termos em "
            f"{row['ID_VARIANTE']}."
        )


def validate_variant_rows(
    rows: Iterable[Mapping[str, str]],
    queries: Iterable[Mapping[str, str]],
) -> dict[str, int]:
    """Confere completude, alinhamento G3 e evidências da revisão assistida.

    A função não converte a revisão assistida em validação humana. O campo
    ``VALIDACAO_HUMANA`` deve continuar como ``PENDENTE`` até uma pessoa revisar
    os textos.
    """

    g3_by_id = _index_g3_queries(queries)
    materialized_rows = list(rows)
    expected_pairs = {
        (str(query_id), variant_type)
        for query_id in range(101, 151)
        for variant_type in VARIANT_TYPES
    }
    seen_pairs: set[tuple[str, str]] = set()
    seen_variant_ids: set[str] = set()
    counts: Counter[str] = Counter()

    for row in materialized_rows:
        g3_id = row.get("ID_G3", "").strip()
        variant_type = row.get("TIPO_VARIANTE", "").strip()
        key = (g3_id, variant_type)
        if key in seen_pairs:
            raise ValueError(f"Variante duplicada para {g3_id}/{variant_type}.")
        seen_pairs.add(key)
        if key not in expected_pairs:
            raise ValueError(f"Variante inesperada para {g3_id}/{variant_type}.")

        variant_id = row.get("ID_VARIANTE", "").strip()
        if not variant_id or variant_id in seen_variant_ids:
            raise ValueError(f"ID de variante vazio ou duplicado: {variant_id!r}.")
        seen_variant_ids.add(variant_id)

        g3_text = g3_by_id[g3_id]
        if row.get("TEXTO_G3", "").strip() != g3_text:
            raise ValueError(f"Texto G3 desalinhado em {variant_id}.")
        if not row.get("TEXTO_VARIANTE", "").strip() or (
            row["TEXTO_VARIANTE"].strip() == g3_text
        ):
            raise ValueError(f"Variante vazia ou idêntica a G3 em {variant_id}.")
        if (
            row.get("ORIGEM", "").strip() != "DERIVADA_G3"
            or row.get("QRELS_REFERENCIA", "").strip() != g3_id
        ):
            raise ValueError(f"Origem ou qrels desalinhados em {variant_id}.")
        if any(row.get(field, "").strip() != "SIM" for field in SEMANTIC_CHECK_FIELDS):
            raise ValueError(f"Checklist semântico incompleto em {variant_id}.")
        if (
            row.get("REVISAO_SEMANTICA", "").strip() != "EQUIVALENTE"
            or row.get("TIPO_REVISAO", "").strip() != "ASSISTIDA_NAO_HUMANA"
            or not row.get("REVISOR", "").strip()
            or not row.get("DATA_REVISAO", "").strip()
            or not row.get("JUSTIFICATIVA", "").strip()
            or row.get("ELEGIVEL_APOS_REVISAO_ASSISTIDA", "").strip() != "SIM"
            or row.get("VALIDACAO_HUMANA", "").strip() != "PENDENTE"
        ):
            raise ValueError(f"Registro de revisão inválido em {variant_id}.")

        if variant_type == "RUIDO_ORTOGRAFICO":
            _validate_single_token_noise(row, g3_text)
        elif any(
            row.get(field, "").strip()
            for field in ("OPERACAO_RUIDO", "TERMO_ORIGINAL", "TERMO_PERTURBADO")
        ):
            raise ValueError(f"Metadados de ruído indevidos em {variant_id}.")
        counts[variant_type] += 1

    if seen_pairs != expected_pairs:
        missing = sorted(expected_pairs - seen_pairs)
        raise ValueError(f"Variantes ausentes: {missing}.")

    return {
        "total": len(materialized_rows),
        "coloquiais": counts["COLOQUIAL"],
        "ruidos_ortograficos": counts["RUIDO_ORTOGRAFICO"],
        "equivalentes_revisao_assistida": sum(counts.values()),
        "validacao_humana_pendente": sum(counts.values()),
    }
