"""
Local persistent vector store using embedded Qdrant.

This module provides long-term semantic memory by storing embedding vectors for text
chunks and enabling similarity search. It intentionally does not:
- call embedding models
- perform chunking
- reference LLMs/agents
- load configuration
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional
from uuid import UUID, uuid5

from app.ingestion.chunker import TextChunk


COLLECTION_NAME = "desktop_memory"
DEFAULT_DB_PATH = Path("./data/vector_db")

# Stable namespace UUID for deterministic point IDs.
_ID_NAMESPACE = UUID("2a1a3d7f-39b0-4b1a-9f5a-8b48c9c9b0a1")


@dataclass(frozen=True, slots=True)
class SearchResult:
    """Lightweight search result container."""

    id: str
    score: float
    payload: Dict[str, Any]


class VectorStore:
    """
    Embedded Qdrant-backed vector store for semantic memory.

    Args:
        vector_size: Dimensionality of stored vectors (must match embedding output).
        db_path: Filesystem directory for persistent Qdrant storage.
    """

    def __init__(self, *, vector_size: int, db_path: Path | str = DEFAULT_DB_PATH) -> None:
        if vector_size <= 0:
            raise ValueError("vector_size must be a positive integer")

        self._vector_size = vector_size
        self._db_path = Path(db_path)
        self._db_path.mkdir(parents=True, exist_ok=True)

        try:
            from qdrant_client import QdrantClient  # type: ignore
            from qdrant_client.http import models  # type: ignore
        except Exception as exc:  # pragma: no cover
            raise RuntimeError(
                "qdrant-client is required for VectorStore. Install it with: pip install qdrant-client"
            ) from exc

        self._models = models
        self._client = QdrantClient(path=str(self._db_path))

        if not self._client.collection_exists(COLLECTION_NAME):
            self._client.create_collection(
                collection_name=COLLECTION_NAME,
                vectors_config=models.VectorParams(size=self._vector_size, distance=models.Distance.COSINE),
            )

    def upsert_chunks(self, chunks: List[TextChunk], embeddings: List[List[float]]) -> None:
        """
        Idempotently upsert chunk vectors and payloads.

        Each chunk is stored with a deterministic UUID derived from file path and chunk metadata.

        Raises:
            ValueError: On length mismatch or vector dimension mismatch.
            OSError/RuntimeError: For underlying Qdrant client errors.
        """
        if len(chunks) != len(embeddings):
            raise ValueError("chunks and embeddings must have the same length")

        points: List[Any] = []
        for chunk, vector in zip(chunks, embeddings, strict=True):
            self._validate_vector(vector)
            payload = self._build_payload(chunk)
            point_id = self._build_point_id(payload)
            points.append(self._models.PointStruct(id=point_id, vector=vector, payload=payload))

        if points:
            self._client.upsert(collection_name=COLLECTION_NAME, points=points)

    def search(self, query_vector: List[float], top_k: int = 5) -> List[Dict[str, Any]]:
        """
        Search for similar chunks by cosine similarity.

        Returns:
            A list of dicts containing: id, score, payload

        Raises:
            ValueError: On dimension mismatch or invalid top_k.
        """
        if top_k <= 0:
            raise ValueError("top_k must be a positive integer")
        self._validate_vector(query_vector)

        hits = self._client.search(
            collection_name=COLLECTION_NAME,
            query_vector=query_vector,
            limit=top_k,
            with_payload=True,
        )

        results: List[Dict[str, Any]] = []
        for hit in hits:
            results.append(
                {
                    "id": str(hit.id),
                    "score": float(hit.score),
                    "payload": dict(hit.payload or {}),
                }
            )
        return results

    def delete_by_file(self, file_path: str) -> None:
        """
        Delete all stored chunks that belong to the given file path.
        """
        p = str(Path(file_path))
        flt = self._models.Filter(
            must=[
                self._models.FieldCondition(
                    key="file_path",
                    match=self._models.MatchValue(value=p),
                )
            ]
        )
        self._client.delete(collection_name=COLLECTION_NAME, points_selector=flt)

    def count(self) -> int:
        """
        Return total number of stored points in the collection.
        """
        res = self._client.count(collection_name=COLLECTION_NAME, exact=True)
        return int(res.count)

    def _validate_vector(self, vector: List[float]) -> None:
        if len(vector) != self._vector_size:
            raise ValueError(
                f"Vector dimension mismatch: expected {self._vector_size}, got {len(vector)}"
            )

    def _build_payload(self, chunk: TextChunk) -> Dict[str, Any]:
        meta = dict(chunk.metadata)
        file_path = meta.get("path") or meta.get("file_path") or ""

        payload: Dict[str, Any] = {
            "text": chunk.text,
            "file_path": str(Path(file_path)) if file_path else "",
            "chunk_id": int(meta.get("chunk_id", chunk.chunk_id)),
            "start_char": int(meta.get("start_char", 0)),
            "end_char": int(meta.get("end_char", 0)),
        }

        checksum = meta.get("checksum")
        if checksum:
            payload["checksum"] = str(checksum)

        return payload

    def _build_point_id(self, payload: Dict[str, Any]) -> str:
        """
        Deterministic UUID for idempotent upserts.
        """
        identity = "|".join(
            [
                str(payload.get("file_path", "")),
                str(payload.get("chunk_id", "")),
                str(payload.get("start_char", "")),
                str(payload.get("end_char", "")),
                str(payload.get("checksum", "")),
            ]
        )
        return str(uuid5(_ID_NAMESPACE, identity))



