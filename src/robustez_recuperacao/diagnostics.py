"""Diagnósticos de validade: empates por conteúdo e por *score* nos rankings.

Documentos com o mesmo `ENUNCIADO` limpo recebem o mesmo *score* de qualquer
método que use apenas esse campo; a ordem entre eles é decidida somente por
`KEY` (convenção do protocolo), sem evidência textual. Estes diagnósticos
registram quando isso ocorre nos rankings gerados.
"""

from __future__ import annotations

import hashlib
from collections.abc import Mapping, Sequence

from robustez_recuperacao.bm25_retriever import RankedDocument
from robustez_recuperacao.corpus import Document, duplicate_text_groups

CUTOFF = 10


def text_digest(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def duplicate_group_rows(documents: Sequence[Document]) -> list[dict[str, object]]:
    """Uma linha por grupo de `ENUNCIADO` limpo duplicado."""
    rows = []
    for text, keys in duplicate_text_groups(documents).items():
        rows.append(
            {
                "group_id": text_digest(text),
                "n_documents": len(keys),
                "keys": " ".join(keys),
                "text_length": len(text),
            }
        )
    return sorted(rows, key=lambda row: str(row["group_id"]))


def content_tie_rows(
    rankings: Mapping[str, Sequence[RankedDocument]],
    documents: Sequence[Document],
) -> list[dict[str, object]]:
    """Grupos de texto idêntico com 2+ documentos no mesmo ranking.

    Informa as posições e se algum deles alcança o top-10 avaliado.
    """
    key_to_group = {
        key: text_digest(text)
        for text, keys in duplicate_text_groups(documents).items()
        for key in keys
    }
    rows: list[dict[str, object]] = []
    for query_id, ranking in rankings.items():
        members: dict[str, list[RankedDocument]] = {}
        for item in ranking:
            group = key_to_group.get(item.key)
            if group is not None:
                members.setdefault(group, []).append(item)
        for group, items in sorted(members.items()):
            if len(items) < 2:
                continue
            rows.append(
                {
                    "query_id": query_id,
                    "group_id": group,
                    "keys": " ".join(item.key for item in items),
                    "ranks": " ".join(str(item.rank) for item in items),
                    "reaches_top10": any(item.rank <= CUTOFF for item in items),
                }
            )
    return rows


def score_tie_counts(
    rankings: Mapping[str, Sequence[RankedDocument]],
) -> list[dict[str, object]]:
    """Por consulta, pares adjacentes com *score* idêntico (resolvidos por KEY)."""
    rows = []
    for query_id, ranking in rankings.items():
        adjacent_top100 = sum(
            1 for a, b in zip(ranking, ranking[1:]) if a.score == b.score
        )
        top10 = ranking[:CUTOFF]
        adjacent_top10 = sum(
            1 for a, b in zip(top10, top10[1:]) if a.score == b.score
        )
        # Também conta empate na fronteira (posição 10 vs 11), que define o top-10.
        boundary = (
            len(ranking) > CUTOFF
            and ranking[CUTOFF - 1].score == ranking[CUTOFF].score
        )
        rows.append(
            {
                "query_id": query_id,
                "ranking_length": len(ranking),
                "adjacent_score_ties_top100": adjacent_top100,
                "adjacent_score_ties_top10": adjacent_top10,
                "tie_at_top10_boundary": boundary,
            }
        )
    return rows
