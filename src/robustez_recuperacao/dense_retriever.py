"""Retriever Dense (`intfloat/multilingual-e5-base`) sobre `ENUNCIADO` limpo.

Configuração fixada no protocolo experimental: modelo
`intfloat/multilingual-e5-base` na revisão
`d128750597153bb5987e10b1c3493a34e5a4502a`, prefixos `passage: ` (documentos) e
`query: ` (consultas) aplicados antes da tokenização, limite total de 512
tokens (incluindo tokens especiais), vetores L2-normalizados em Float32,
similaridade por cosseno (produto escalar) e busca exata, sem ANN e sem
*fine-tuning*. O retorno contém os `depth` documentos de maior similaridade;
empates exatos são resolvidos por `KEY` em ordem lexicográfica.

Decisões de engenharia (D1–D8) estão em
`docs/experimentos/dense-e5-e-avaliacao.md`. Em particular:

* a unidade, o texto e os identificadores são exatamente os do BM25 (um registro
  de `doc.csv`, `KEY`, `ENUNCIADO` limpo, sem *chunking*);
* textos limpos idênticos são codificados **uma única vez**: documentos com a
  mesma *string* recebem vetores e *scores* bit a bit idênticos, de modo que o
  desempate por `KEY` do protocolo é efetivamente aplicado (e não decidido por
  ruído numérico de preenchimento/ordem de *batch*);
* o comprimento sem truncamento de cada documento e de cada consulta é
  registrado, assim como o truncamento em 512 tokens.
"""

from __future__ import annotations

import hashlib
import json
import logging
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

import numpy as np

from robustez_recuperacao.bm25_retriever import DEFAULT_DEPTH, RankedDocument
from robustez_recuperacao.corpus import Document
from robustez_recuperacao.text_processing import clean_text

MODEL_NAME = "intfloat/multilingual-e5-base"
MODEL_REVISION = "d128750597153bb5987e10b1c3493a34e5a4502a"
QUERY_PREFIX = "query: "
PASSAGE_PREFIX = "passage: "
MAX_SEQ_LENGTH = 512
EMBEDDING_DIM = 768
# D4: batch = 1 elimina qualquer dependência do vetor em relação ao preenchimento
# (*padding*) e à composição do batch. Medido em amostra de 457 documentos: mesmo
# tempo que batch 32 (≈26 s) e diferença máxima de 4,5e-7 por componente.
DEFAULT_BATCH_SIZE = 1

TRUNCATION_FIELDS = (
    "key",
    "tokens_before_truncation",
    "max_seq_length",
    "tokens_discarded",
)

Artifact = tuple[Sequence[str], list[dict[str, object]]]


class TextEncoder(Protocol):
    """Contrato mínimo do codificador (permite *encoders* falsos nos testes)."""

    @property
    def info(self) -> Mapping[str, object]: ...

    def encode(self, texts: Sequence[str]) -> np.ndarray:
        """Vetores Float32 L2-normalizados, uma linha por texto (já prefixado)."""
        ...

    def token_lengths(self, texts: Sequence[str]) -> list[int]:
        """Tokens por texto (já prefixado), com tokens especiais, sem truncar."""
        ...


class E5Encoder:
    """Envoltório de `sentence-transformers` para o `multilingual-e5-base`.

    O modelo é resolvido pela revisão fixada e verificado (o diretório do
    *snapshot* do Hugging Face é nomeado pelo *commit*). O limite de 512 tokens é
    configurado explicitamente, e o *batch* e o dispositivo são registrados.
    """

    def __init__(
        self,
        *,
        model_name: str = MODEL_NAME,
        revision: str = MODEL_REVISION,
        device: str = "cpu",
        batch_size: int = DEFAULT_BATCH_SIZE,
        local_files_only: bool = False,
        show_progress_bar: bool = False,
    ) -> None:
        # Importações tardias: BM25 e testes com *encoder* falso não exigem torch.
        import sentence_transformers
        import torch
        import transformers
        from huggingface_hub import snapshot_download
        from sentence_transformers import SentenceTransformer

        if batch_size < 1:
            raise ValueError("batch_size deve ser positivo.")
        snapshot = Path(
            snapshot_download(
                model_name, revision=revision, local_files_only=local_files_only
            )
        )
        if snapshot.name != revision:
            raise RuntimeError(
                f"Snapshot resolvido ({snapshot.name}) difere da revisão fixada ({revision})."
            )
        self._model = SentenceTransformer(str(snapshot), device=device)
        self._model.max_seq_length = MAX_SEQ_LENGTH
        self._model.eval()
        self._batch_size = batch_size
        self._show_progress_bar = show_progress_bar
        weights = snapshot / "model.safetensors"
        self._info: dict[str, object] = {
            "model": model_name,
            "revision": revision,
            "snapshot_directory_name": snapshot.name,
            "weights_file": weights.name if weights.exists() else None,
            "weights_sha256": _sha256_file(weights) if weights.exists() else None,
            "max_seq_length": int(self._model.max_seq_length),
            "embedding_dimension": int(self._model.get_embedding_dimension())
            if hasattr(self._model, "get_embedding_dimension")
            else int(self._model.get_sentence_embedding_dimension()),
            "device": device,
            "batch_size": batch_size,
            "dtype": "float32",
            "normalization": "L2 (normalize_embeddings=True)",
            "libraries": {
                "sentence-transformers": sentence_transformers.__version__,
                "torch": torch.__version__,
                "transformers": transformers.__version__,
            },
        }
        logging.getLogger("transformers.tokenization_utils_base").setLevel(logging.ERROR)

    @property
    def info(self) -> Mapping[str, object]:
        return self._info

    def encode(self, texts: Sequence[str]) -> np.ndarray:
        vectors = self._model.encode(
            list(texts),
            batch_size=self._batch_size,
            normalize_embeddings=True,
            convert_to_numpy=True,
            show_progress_bar=self._show_progress_bar,
        )
        return np.ascontiguousarray(vectors, dtype=np.float32)

    def token_lengths(self, texts: Sequence[str]) -> list[int]:
        encoded = self._model.tokenizer(
            list(texts), add_special_tokens=True, truncation=False, padding=False
        )
        return [len(ids) for ids in encoded["input_ids"]]


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        while chunk := source.read(1024 * 1024):
            digest.update(chunk)
    return digest.hexdigest()


def _sha256_texts(texts: Sequence[str]) -> str:
    digest = hashlib.sha256()
    for text in texts:
        digest.update(text.encode("utf-8"))
        digest.update(b"\n")
    return digest.hexdigest()


@dataclass(frozen=True)
class _CacheMeta:
    """Chaves que invalidam o *cache* de embeddings quando mudam."""

    model: str
    revision: str
    max_seq_length: int
    passage_prefix: str
    n_unique_texts: int
    unique_texts_sha256: str


class DenseRetriever:
    """Índice vetorial exato em memória, reutilizado entre consultas."""

    method = "Dense"

    def __init__(
        self,
        documents: Sequence[Document],
        encoder: TextEncoder,
        *,
        cache_dir: Path | None = None,
        corpus_sha256: str | None = None,
    ) -> None:
        if not documents:
            raise ValueError("O corpus não pode ser vazio.")
        self._encoder = encoder
        self._keys = np.array([document.key for document in documents], dtype=object)
        # Posição de cada KEY na ordem lexicográfica: critério de desempate.
        order = np.argsort(self._keys.astype(str), kind="stable")
        self._key_rank = np.empty(len(documents), dtype=np.int64)
        self._key_rank[order] = np.arange(len(documents))

        # D3: codifica cada string limpa distinta uma única vez.
        unique_index: dict[str, int] = {}
        doc_to_unique = np.empty(len(documents), dtype=np.int64)
        for position, document in enumerate(documents):
            doc_to_unique[position] = unique_index.setdefault(
                document.text, len(unique_index)
            )
        self._doc_to_unique = doc_to_unique
        unique_texts = [PASSAGE_PREFIX + text for text in unique_index]
        self.n_unique_texts = len(unique_texts)

        self._lengths_unique = np.asarray(
            encoder.token_lengths(unique_texts), dtype=np.int64
        )
        self._documents_truncation_rows = [
            {
                "key": document.key,
                "tokens_before_truncation": int(self._lengths_unique[doc_to_unique[i]]),
                "max_seq_length": MAX_SEQ_LENGTH,
                "tokens_discarded": int(self._lengths_unique[doc_to_unique[i]])
                - MAX_SEQ_LENGTH,
            }
            for i, document in enumerate(documents)
            if self._lengths_unique[doc_to_unique[i]] > MAX_SEQ_LENGTH
        ]

        self.embeddings_source, self.embeddings_sha256 = "", ""
        self._unique_embeddings = self._load_or_encode(
            unique_texts, cache_dir, corpus_sha256
        )
        if self._unique_embeddings.shape != (
            self.n_unique_texts,
            self._unique_embeddings.shape[1],
        ):
            raise RuntimeError("Matriz de embeddings com formato inconsistente.")
        self._documents = list(documents)
        self._query_vectors: dict[str, np.ndarray] = {}
        self._query_lengths: dict[str, int] = {}

    # ----- embeddings -----
    def _load_or_encode(
        self, unique_texts: list[str], cache_dir: Path | None, corpus_sha256: str | None
    ) -> np.ndarray:
        info = self._encoder.info
        meta = _CacheMeta(
            model=str(info.get("model")),
            revision=str(info.get("revision")),
            max_seq_length=int(info.get("max_seq_length", MAX_SEQ_LENGTH)),
            passage_prefix=PASSAGE_PREFIX,
            n_unique_texts=len(unique_texts),
            unique_texts_sha256=_sha256_texts(unique_texts),
        )
        paths: tuple[Path, Path] | None = None
        if cache_dir is not None:
            stem = (
                f"embeddings_{meta.model.replace('/', '_')}_{meta.revision[:8]}_"
                f"{meta.unique_texts_sha256[:12]}"
            )
            paths = (cache_dir / f"{stem}.npy", cache_dir / f"{stem}.json")
            cached = self._try_load_cache(paths, meta)
            if cached is not None:
                return cached

        embeddings = self._encoder.encode(unique_texts)
        self._validate_embeddings(embeddings, len(unique_texts))
        self.embeddings_source = "encoded"
        self.embeddings_sha256 = hashlib.sha256(embeddings.tobytes()).hexdigest()
        if paths is not None:
            cache_dir.mkdir(parents=True, exist_ok=True)  # type: ignore[union-attr]
            np.save(paths[0], embeddings)
            payload = {
                **meta.__dict__,
                "clean_corpus_sha256": corpus_sha256,
                "embeddings_sha256": self.embeddings_sha256,
                "shape": list(embeddings.shape),
                "dtype": str(embeddings.dtype),
                "encoder": dict(info),
            }
            paths[1].write_text(
                json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
            )
        return embeddings

    def _try_load_cache(
        self, paths: tuple[Path, Path], meta: _CacheMeta
    ) -> np.ndarray | None:
        matrix_path, meta_path = paths
        if not (matrix_path.exists() and meta_path.exists()):
            return None
        stored = json.loads(meta_path.read_text(encoding="utf-8"))
        if any(stored.get(name) != value for name, value in meta.__dict__.items()):
            return None
        embeddings = np.load(matrix_path)
        digest = hashlib.sha256(embeddings.tobytes()).hexdigest()
        if digest != stored.get("embeddings_sha256"):
            return None
        self._validate_embeddings(embeddings, meta.n_unique_texts)
        self.embeddings_source = f"cache:{matrix_path.name}"
        self.embeddings_sha256 = digest
        return embeddings

    @staticmethod
    def _validate_embeddings(embeddings: np.ndarray, expected_rows: int) -> None:
        if embeddings.dtype != np.float32 or embeddings.ndim != 2:
            raise RuntimeError("Embeddings devem ser uma matriz Float32 bidimensional.")
        if embeddings.shape[0] != expected_rows:
            raise RuntimeError("Número de embeddings difere do número de textos.")
        if not np.isfinite(embeddings).all():
            raise RuntimeError("Embeddings contêm valores não finitos.")
        norms = np.linalg.norm(embeddings.astype(np.float64), axis=1)
        if float(np.max(np.abs(norms - 1.0))) > 1e-4:
            raise RuntimeError("Embeddings não estão normalizados em L2.")

    # ----- interface comum aos retrievers -----
    @property
    def parameters(self) -> dict[str, object]:
        return {
            "algorithm": "bi-encoder denso, busca exata por cosseno (produto escalar L2)",
            "model": MODEL_NAME,
            "revision": MODEL_REVISION,
            "query_prefix": QUERY_PREFIX,
            "passage_prefix": PASSAGE_PREFIX,
            "max_seq_length": MAX_SEQ_LENGTH,
            "fine_tuning": False,
            "ann": False,
            "dtype": "float32",
            "encoder": dict(self._encoder.info),
            "n_documents": len(self._documents),
            "n_unique_clean_texts_encoded": self.n_unique_texts,
            "embeddings_source": self.embeddings_source,
            "embeddings_sha256": self.embeddings_sha256,
            "tie_break": "KEY em ordem lexicográfica crescente",
            "returns": "os `depth` documentos de maior cosseno (sem corte por score)",
        }

    def _query_vector(self, cleaned: str) -> np.ndarray:
        vector = self._query_vectors.get(cleaned)
        if vector is None:
            prefixed = QUERY_PREFIX + cleaned
            vector = self._encoder.encode([prefixed])[0]
            self._query_vectors[cleaned] = vector
            self._query_lengths[cleaned] = self._encoder.token_lengths([prefixed])[0]
        return vector

    def describe_query(self, query: str) -> dict[str, object]:
        """Comprimento da consulta (com prefixo e tokens especiais) e truncamento."""
        cleaned = clean_text(query)
        self._query_vector(cleaned)
        length = self._query_lengths[cleaned]
        return {
            "model_tokens": length,
            "model_truncated": length > MAX_SEQ_LENGTH,
        }

    def search(self, query: str, depth: int = DEFAULT_DEPTH) -> list[RankedDocument]:
        """Retorna os `depth` documentos de maior cosseno para `query`.

        A consulta recebe a mesma limpeza dos documentos (`clean_text`) e o
        prefixo `query: `. Todos os documentos têm *score* (o cosseno pode ser
        negativo); não há corte por valor. Documentos com texto idêntico têm
        *score* idêntico e são ordenados por `KEY`.
        """
        if depth < 1:
            raise ValueError("depth deve ser positivo.")
        cleaned = clean_text(query)
        if not cleaned:
            return []
        vector = self._query_vector(cleaned)
        unique_scores = self._unique_embeddings @ vector  # float32, exato
        scores = unique_scores[self._doc_to_unique]
        # lexsort: a última chave é a primária. Score decrescente; empate por KEY.
        order = np.lexsort((self._key_rank, -scores))[:depth]
        return [
            RankedDocument(
                rank=position, key=str(self._keys[index]), score=float(scores[index])
            )
            for position, index in enumerate(order, start=1)
        ]

    # ----- diagnósticos de truncamento (consumidos pelo orquestrador) -----
    def extra_artifacts(self) -> dict[str, Artifact]:
        return {
            "dense_truncated_documents.csv": (
                TRUNCATION_FIELDS,
                list(self._documents_truncation_rows),
            ),
            "dense_document_token_lengths.csv": (
                ("key", "tokens_with_prefix_and_special"),
                [
                    {
                        "key": document.key,
                        "tokens_with_prefix_and_special": int(
                            self._lengths_unique[self._doc_to_unique[i]]
                        ),
                    }
                    for i, document in enumerate(self._documents)
                ],
            ),
        }

    def run_summary(self) -> dict[str, object]:
        lengths = np.array(
            [self._lengths_unique[i] for i in self._doc_to_unique], dtype=np.int64
        )
        return {
            "dense_documents_encoded_unique_texts": self.n_unique_texts,
            "dense_documents_total": len(self._documents),
            "dense_documents_truncated": len(self._documents_truncation_rows),
            "dense_truncated_keys": [
                row["key"] for row in self._documents_truncation_rows
            ],
            "dense_tokens_discarded_total": int(
                sum(int(r["tokens_discarded"]) for r in self._documents_truncation_rows)
            ),
            "dense_document_tokens_median": float(np.median(lengths)),
            "dense_document_tokens_p95": float(np.percentile(lengths, 95)),
            "dense_document_tokens_max": int(lengths.max()),
            "dense_queries_encoded": len(self._query_lengths),
            "dense_queries_truncated": sum(
                1 for n in self._query_lengths.values() if n > MAX_SEQ_LENGTH
            ),
            "dense_query_tokens_max": max(self._query_lengths.values(), default=0),
            "dense_embeddings_source": self.embeddings_source,
            "dense_embeddings_sha256": self.embeddings_sha256,
        }
