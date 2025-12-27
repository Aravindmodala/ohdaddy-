"""
Plain-text document extractor.

This extractor reads supported text documents as UTF-8 and returns:

    {
        "text": str,
        "metadata": dict
    }

It does not parse, chunk, summarize, or otherwise modify the content.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict


SUPPORTED_TEXT_EXTENSIONS: set[str] = {".txt", ".md", ".rst"}


@dataclass(frozen=True, slots=True)
class ExtractedDocument:
    """Structured result for extracted text and metadata."""

    text: str
    metadata: Dict[str, Any]


def extract_text(path: str | Path) -> dict:
    """
    Extract raw UTF-8 text from a plain-text document.

    Args:
        path: File path.

    Returns:
        A dict with keys: "text" (str) and "metadata" (dict).

    Raises:
        ValueError: If the extension is unsupported or the file cannot be decoded as UTF-8.
        OSError: For filesystem read errors (e.g., permission denied).
    """
    p = Path(path)
    ext = p.suffix.lower()
    if ext not in SUPPORTED_TEXT_EXTENSIONS:
        raise ValueError(f"Unsupported text extension: {ext!r} (path={str(p)!r})")

    try:
        text = p.read_text(encoding="utf-8", errors="strict")
    except UnicodeDecodeError as exc:
        raise ValueError(f"Failed to decode file as UTF-8: {str(p)!r}") from exc

    doc = ExtractedDocument(
        text=text,
        metadata={"path": str(p), "extension": ext, "file_type": "text"},
    )
    return {"text": doc.text, "metadata": doc.metadata}


