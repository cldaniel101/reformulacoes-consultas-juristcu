"""Carga e materialização do corpus do JurisTCU para a recuperação.

Um registro de `doc.csv` é um documento identificado por `KEY`, sem *chunking*.
O experimento principal usa somente `ENUNCIADO`; `EXCERTO` é excluído.
"""

from __future__ import annotations

import csv
import hashlib
from collections import defaultdict
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path

from robustez_recuperacao.text_processing import clean_text

TEXT_FIELD = "ENUNCIADO"
ID_FIELD = "KEY"


@dataclass(frozen=True)
class Document:
    """Documento recuperável: `KEY` original e texto limpo de `ENUNCIADO`."""

    key: str
    text: str


def load_corpus(path: Path) -> list[Document]:
    """Lê `doc.csv` e retorna os documentos na ordem do arquivo.

    A `KEY` é preservada integralmente (sem `strip`); chaves vazias, com espaços
    nas extremidades ou duplicadas interrompem a carga, pois quebrariam o
    alinhamento com os qrels.
    """
    documents: list[Document] = []
    seen: set[str] = set()
    with path.open("r", encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        missing = {ID_FIELD, TEXT_FIELD} - set(reader.fieldnames or ())
        if missing:
            raise ValueError(f"Colunas ausentes em {path.name}: {sorted(missing)}")
        for line_number, row in enumerate(reader, start=2):
            key = row[ID_FIELD]
            if not key or key != key.strip():
                raise ValueError(f"KEY inválida na linha {line_number}: {key!r}")
            if key in seen:
                raise ValueError(f"KEY duplicada na linha {line_number}: {key!r}")
            seen.add(key)
            documents.append(Document(key=key, text=clean_text(row[TEXT_FIELD])))
    return documents


def corpus_fingerprint(documents: Iterable[Document]) -> str:
    """SHA-256 da serialização canônica `KEY\\0texto\\n` do corpus limpo.

    Permite verificar que BM25, Dense e Hybrid receberam exatamente a mesma
    *string* limpa por documento (decisão de comparabilidade do protocolo).
    """
    digest = hashlib.sha256()
    for document in documents:
        digest.update(document.key.encode("utf-8"))
        digest.update(b"\x00")
        digest.update(document.text.encode("utf-8"))
        digest.update(b"\n")
    return digest.hexdigest()


def duplicate_text_groups(documents: Iterable[Document]) -> dict[str, list[str]]:
    """Agrupa `KEY`s com o mesmo texto limpo (grupos com mais de um documento).

    Retorna `{texto: [keys ordenadas lexicograficamente]}`. Os documentos
    permanecem distintos porque os qrels distinguem seus `KEY`s; o grupo serve
    para registrar a ameaça à validade descrita no protocolo.
    """
    groups: dict[str, list[str]] = defaultdict(list)
    for document in documents:
        groups[document.text].append(document.key)
    return {
        text: sorted(keys) for text, keys in groups.items() if len(keys) > 1
    }


def write_clean_corpus(documents: Sequence[Document], path: Path) -> None:
    """Materializa o corpus limpo (`KEY`, `ENUNCIADO_LIMPO`) em CSV UTF-8."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as target:
        writer = csv.writer(target, lineterminator="\n")
        writer.writerow([ID_FIELD, "ENUNCIADO_LIMPO"])
        for document in documents:
            writer.writerow([document.key, document.text])
