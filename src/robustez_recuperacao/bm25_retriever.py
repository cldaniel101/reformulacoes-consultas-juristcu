"""Baseline lexical BM25 (`rank-bm25/BM25Okapi`) sobre `ENUNCIADO` limpo.

Configuração fixada no protocolo: `k1=1.2`, `b=0.75`, `epsilon=0.25`, tokens
`\\w+` em minúsculas, sem *stopwords* ou *stemming*. O retorno contém até
`depth` documentos com *score* positivo; empates de *score* são resolvidos por
`KEY` em ordem lexicográfica.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass

import numpy as np
from rank_bm25 import BM25Okapi

from robustez_recuperacao.corpus import Document
from robustez_recuperacao.text_processing import clean_text, tokenize

DEFAULT_K1 = 1.2
DEFAULT_B = 0.75
DEFAULT_EPSILON = 0.25
DEFAULT_DEPTH = 100


@dataclass(frozen=True)
class RankedDocument:
    """Posição de um documento em um ranking (posição iniciada em 1)."""

    rank: int
    key: str
    score: float


class BM25Retriever:
    """Índice BM25Okapi em memória, reutilizado entre consultas."""

    method = "BM25"

    def __init__(
        self,
        documents: Sequence[Document],
        *,
        k1: float = DEFAULT_K1,
        b: float = DEFAULT_B,
        epsilon: float = DEFAULT_EPSILON,
        tokenizer: Callable[[str], list[str]] = tokenize,
    ) -> None:
        if not documents:
            raise ValueError("O corpus não pode ser vazio.")
        self.k1 = k1
        self.b = b
        self.epsilon = epsilon
        self._tokenizer = tokenizer
        self._keys = np.array([document.key for document in documents], dtype=object)
        # Posição de cada KEY na ordem lexicográfica: critério de desempate.
        order = np.argsort(self._keys.astype(str), kind="stable")
        self._key_rank = np.empty(len(documents), dtype=np.int64)
        self._key_rank[order] = np.arange(len(documents))
        tokenized = [tokenizer(document.text) for document in documents]
        self._bm25 = BM25Okapi(tokenized, k1=k1, b=b, epsilon=epsilon)

    @property
    def parameters(self) -> dict[str, object]:
        return {
            "algorithm": "rank_bm25.BM25Okapi",
            "k1": self.k1,
            "b": self.b,
            "epsilon": self.epsilon,
            "tokenization": r"\w+ Unicode, minúsculas",
            "stopwords": False,
            "stemming": False,
            "tie_break": "KEY em ordem lexicográfica crescente",
            "returns": "até `depth` documentos com score > 0",
        }

    def search(self, query: str, depth: int = DEFAULT_DEPTH) -> list[RankedDocument]:
        """Retorna até `depth` documentos com score positivo para `query`.

        A consulta recebe a mesma limpeza dos documentos (`clean_text`) antes
        da tokenização. Consultas sem tokens retornam ranking vazio. A lista de
        tokens da consulta preserva repetições, como na implementação da
        biblioteca (cada ocorrência soma sua contribuição ao *score*).
        """
        if depth < 1:
            raise ValueError("depth deve ser positivo.")
        tokens = self._tokenizer(clean_text(query))
        if not tokens:
            return []
        scores = np.asarray(self._bm25.get_scores(tokens), dtype=np.float64)
        candidates = np.flatnonzero(scores > 0)
        if candidates.size == 0:
            return []
        # lexsort: a última chave é a primária. Score decrescente; empate por KEY.
        order = np.lexsort((self._key_rank[candidates], -scores[candidates]))
        selected = candidates[order[:depth]]
        return [
            RankedDocument(rank=position, key=str(self._keys[index]), score=float(scores[index]))
            for position, index in enumerate(selected, start=1)
        ]
