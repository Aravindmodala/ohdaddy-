"""
Extractor routing for FileRecord → raw text.

This package provides a deterministic, extension-based router for selecting an extractor
to convert a discovered file into raw UTF-8 text plus metadata.
"""

from __future__ import annotations

from pathlib import Path
from typing import Dict

from app.ingestion.crawler import FileRecord

from .code import SUPPORTED_CODE_EXTENSIONS, extract_code
from .text import SUPPORTED_TEXT_EXTENSIONS, extract_text


def extract(file_record: FileRecord) -> Dict[str, object]:
    """
    Route a FileRecord to the correct extractor based on file extension.

    Args:
        file_record: Discovered file record (path, size, timestamps, checksum).

    Returns:
        A dict with:
            - "text": str
            - "metadata": dict

    Raises:
        ValueError: If the file type is unsupported.
        OSError: For filesystem read errors (e.g., permission denied).
    """
    p = Path(file_record.path)
    ext = p.suffix.lower()

    if ext in SUPPORTED_CODE_EXTENSIONS:
        return extract_code(p)
    if ext in SUPPORTED_TEXT_EXTENSIONS:
        return extract_text(p)

    raise ValueError(f"Unsupported file type for extraction: {ext!r} (path={str(p)!r})")


