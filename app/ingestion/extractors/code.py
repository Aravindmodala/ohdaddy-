"""
Source-code-like text extractor.

This extractor reads supported code/config/script files as UTF-8 without parsing or
modifying content. It returns:

    {
        "text": str,
        "metadata": dict
    }

The caller is responsible for routing based on file extension.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict


SUPPORTED_CODE_EXTENSIONS: set[str] = {
    ".py",
    ".sql",
    ".js",
    ".ts",
    ".json",
    ".yaml",
    ".yml",
    ".sh",
}

_LANGUAGE_BY_EXTENSION: dict[str, str] = {
    ".py": "python",
    ".sql": "sql",
    ".js": "javascript",
    ".ts": "typescript",
    ".json": "json",
    ".yaml": "yaml",
    ".yml": "yaml",
    ".sh": "shell",
}


@dataclass(frozen=True, slots=True)
class ExtractedDocument:
    """Structured result for extracted text and metadata."""

    text: str
    metadata: Dict[str, Any]


def extract_code(path: str | Path) -> dict:
    """
    Extract raw UTF-8 text from a source-code-like file.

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
    if ext not in SUPPORTED_CODE_EXTENSIONS:
        raise ValueError(f"Unsupported code extension: {ext!r} (path={str(p)!r})")

    try:
        text = p.read_text(encoding="utf-8", errors="strict")
    except UnicodeDecodeError as exc:
        raise ValueError(f"Failed to decode file as UTF-8: {str(p)!r}") from exc

    doc = ExtractedDocument(
        text=text,
        metadata={
            "path": str(p),
            "extension": ext,
            "file_type": "code",
            "language": _LANGUAGE_BY_EXTENSION.get(ext, "unknown"),
        },
    )
    return {"text": doc.text, "metadata": doc.metadata}



