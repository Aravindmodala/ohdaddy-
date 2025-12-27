"""
Embedding client abstraction for local-first semantic memory.

This module provides a model-agnostic interface to convert text into embedding vectors.
The default backend is `sentence-transformers` using the model: `all-MiniLM-L6-v2`.

Notes:
- The model is loaded lazily on first use and cached for the lifetime of the process.
- This module does not persist anything and contains no vector database logic.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional


@dataclass(slots=True)
class EmbeddingClient:
    """
    Minimal embedding client interface.

    Methods:
        embed: Embed a single string.
        embed_batch: Embed a list of strings.
    """

    model_name: str = "all-MiniLM-L6-v2"

    # Cached backend model instance (lazy initialized).
    _model: Optional[object] = None

    def embed(self, text: str) -> List[float]:
        """
        Embed a single input string into a vector.

        Raises:
            ValueError: If `text` is empty/whitespace.
        """
        if text.strip() == "":
            raise ValueError("embed() requires non-empty text")
        vectors = self.embed_batch([text])
        return vectors[0]

    def embed_batch(self, texts: List[str]) -> List[List[float]]:
        """
        Embed multiple strings into vectors.

        Raises:
            ValueError: If `texts` is empty or contains empty/whitespace items.
        """
        if not texts:
            raise ValueError("embed_batch() requires a non-empty list of texts")
        if any(t.strip() == "" for t in texts):
            raise ValueError("embed_batch() requires all texts to be non-empty")

        model = self._get_or_load_model()

        # sentence-transformers typically returns a numpy array; convert to lists.
        encoded = model.encode(texts)  # type: ignore[attr-defined]
        if hasattr(encoded, "tolist"):
            return encoded.tolist()  # type: ignore[no-any-return]
        return [list(v) for v in encoded]

    def _get_or_load_model(self) -> object:
        """
        Lazily import and load the sentence-transformers model (cached).
        """
        if self._model is not None:
            return self._model

        try:
            from sentence_transformers import SentenceTransformer  # type: ignore
        except Exception as exc:  # pragma: no cover
            raise RuntimeError(
                "sentence-transformers is required for EmbeddingClient default backend. "
                "Install it with: pip install sentence-transformers"
            ) from exc

        self._model = SentenceTransformer(self.model_name)
        return self._model



