from __future__ import annotations

from pathlib import Path
from typing import Iterable, Set

# Directories to always ignore (matched by any path component, case-insensitive).
DEFAULT_IGNORE_DIRS: Set[str] = {
    ".git",
    ".svn",
    ".hg",
    "node_modules",
    ".venv",
    "venv",
    "__pycache__",
    ".idea",
    ".vscode",
}

# File extensions to ignore (lowercase, with leading dot).
DEFAULT_IGNORE_EXTENSIONS: Set[str] = {
    ".mp3",
    ".wav",
    ".flac",
    ".ogg",
    ".mp4",
    ".mkv",
    ".mov",
    ".avi",
    ".webm",
    ".zip",
    ".tar",
    ".gz",
    ".tgz",
    ".bz2",
    ".7z",
    ".rar",
    ".iso",
    ".dmg",
    ".exe",
    ".dll",
    ".bin",
    ".jpg",
    ".jpeg",
    ".png",
    ".gif",
    ".bmp",
    ".tiff",
    ".psd",
    ".ai",
    ".apk",
}


def should_ignore(path: str, *, extra_extensions: Iterable[str] | None = None) -> bool:
    """
    Determine whether a path should be ignored based on directory components or file extension.

    Args:
        path: The filesystem path to evaluate.
        extra_extensions: Optional iterable of additional extensions (with or without leading dot).

    Returns:
        True if the path matches an ignore rule, otherwise False.
    """
    candidate = Path(path)
    lower_parts = {part.lower() for part in candidate.parts}

    if lower_parts & DEFAULT_IGNORE_DIRS:
        return True

    extension_set = _normalize_extensions(DEFAULT_IGNORE_EXTENSIONS)
    if extra_extensions:
        extension_set |= _normalize_extensions(extra_extensions)

    suffix = candidate.suffix.lower()
    if suffix and suffix in extension_set:
        return True

    return False


def _normalize_extensions(exts: Iterable[str]) -> Set[str]:
    """Normalize extensions to a lowercase set with leading dots."""
    normalized = set()
    for ext in exts:
        if not ext:
            continue
        e = ext.lower()
        if not e.startswith("."):
            e = "." + e
        normalized.add(e)
    return normalized



