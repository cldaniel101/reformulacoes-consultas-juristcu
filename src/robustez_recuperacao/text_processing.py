"""Pré-processamento compartilhado de documentos e consultas.

Implementa a limpeza conservadora definida no protocolo experimental: remover
marcações HTML, interpretar entidades, normalizar Unicode em NFC e espaços,
preservando acentos, números, siglas e negações. Não há correção ortográfica,
expansão, remoção de *stopwords* ou *stemming*.

A tokenização lexical (`\\w+` em minúsculas) é do BM25 e fica separada da
limpeza, pois o texto limpo é a mesma *string* usada por BM25, Dense e Hybrid.
"""

from __future__ import annotations

import re
import unicodedata
from html.parser import HTMLParser

# Marcações que separam blocos de texto: viram um espaço para que palavras de
# blocos distintos não sejam coladas. Marcações em linha (<b>, <i>, <u>, <s> e
# as marcações específicas do corpus, como <acordao_decisao_tcu>) são removidas
# sem inserir espaço, pois podem ocorrer no meio de uma palavra (ex.:
# "<b>N</b>ão"). Decisão registrada em docs/metodologia/decisoes.md (01/12/2026).
BLOCK_TAGS = frozenset(
    {
        "address",
        "article",
        "blockquote",
        "br",
        "caption",
        "div",
        "dd",
        "dl",
        "dt",
        "h1",
        "h2",
        "h3",
        "h4",
        "h5",
        "h6",
        "hr",
        "li",
        "ol",
        "p",
        "pre",
        "section",
        "table",
        "tbody",
        "td",
        "tfoot",
        "th",
        "thead",
        "tr",
        "ul",
    }
)

_TOKEN_PATTERN = re.compile(r"\w+")


class _TextExtractor(HTMLParser):
    """Extrai o texto de um fragmento HTML, interpretando entidades."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list) -> None:  # noqa: ARG002
        if tag in BLOCK_TAGS:
            self.parts.append(" ")

    def handle_endtag(self, tag: str) -> None:
        if tag in BLOCK_TAGS:
            self.parts.append(" ")

    def handle_data(self, data: str) -> None:
        self.parts.append(data)


def strip_html(text: str) -> str:
    """Remove marcações HTML e interpreta entidades, sem normalizar espaços."""
    if "<" not in text and "&" not in text:
        return text
    extractor = _TextExtractor()
    extractor.feed(text)
    extractor.close()
    return "".join(extractor.parts)


def clean_text(text: str) -> str:
    """Aplica a limpeza compartilhada: HTML, entidades, NFC e espaços."""
    text = strip_html(text)
    text = unicodedata.normalize("NFC", text)
    return " ".join(text.split())


def tokenize(text: str) -> list[str]:
    """Tokeniza com `\\w+` Unicode e converte para minúsculas.

    Não remove *stopwords*, não faz *stemming* e preserva acentos e números.
    Espera receber texto já limpo por :func:`clean_text`.
    """
    return _TOKEN_PATTERN.findall(text.lower())
