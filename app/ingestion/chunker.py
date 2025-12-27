"""
Text chunking for downstream embedding and retrieval.

This module takes extracted text (already in-memory) and splits it into sequential,
overlapping character windows. It does not read files, detect file types, call LLMs,
generate embeddings, or interact with any vector database.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List


@dataclass(frozen=True, slots=True)
class TextChunk:
    """
    A single chunk of text with chunk-level metadata.

    Attributes:
        text: Chunk content (whitespace-trimmed).
        chunk_id: Sequential id starting from 0.
        metadata: Original document metadata plus chunk fields.
    """

    text: str
    chunk_id: int
    metadata: Dict[str, Any]


def chunk_document(
    text: str,
    metadata: Dict[str, Any],
    *,
    chunk_size: int = 1000,
    overlap: int = 200,
) -> List[TextChunk]:
    """
    Split text into overlapping, sequential character chunks.

    Behavior:
    - Splits sequentially with a fixed overlap between adjacent chunks.
    - Trims leading/trailing whitespace per chunk.
    - Skips empty chunks.
    - Preserves the original metadata and adds:
        - chunk_id
        - start_char
        - end_char

    Args:
        text: Source text to chunk (in-memory).
        metadata: Document-level metadata to propagate (not mutated).
        chunk_size: Maximum number of characters per chunk.
        overlap: Number of characters to overlap between adjacent chunks.

    Returns:
        A list of TextChunk objects.

    Raises:
        ValueError: If chunk_size is not positive, overlap is negative,
                    or overlap >= chunk_size.
    """
    if chunk_size <= 0:
        raise ValueError("chunk_size must be a positive integer")
    if overlap < 0:
        raise ValueError("overlap must be >= 0")
    if overlap >= chunk_size:
        raise ValueError("overlap must be smaller than chunk_size")

    if text.strip() == "":
        return []

    step = chunk_size - overlap
    chunks: List[TextChunk] = []
    chunk_id = 0
    n = len(text)

    start = 0
    while start < n:
        end = min(start + chunk_size, n)
        raw = text[start:end]
        chunk_text = raw.strip()

        if chunk_text:
            chunk_meta: Dict[str, Any] = dict(metadata)
            chunk_meta.update(
                {
                    "chunk_id": chunk_id,
                    "start_char": start,
                    "end_char": end,
                }
            )
            chunks.append(TextChunk(text=chunk_text, chunk_id=chunk_id, metadata=chunk_meta))
            chunk_id += 1

        if end >= n:
            break
        start += step

    return chunks



