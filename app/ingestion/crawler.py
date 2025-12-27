from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterator

from app.filesystem.permissions import get_allowed_paths
from app.filesystem.ignore_rules import should_ignore
from app.ingestion.hasher import compute_file_hash


@dataclass(frozen=True, slots=True)
class FileRecord:
    """
    Lightweight metadata record for a discovered file.

    Attributes:
        path: Absolute filesystem path.
        size_bytes: File size in bytes.
        last_modified: Last modification time as a UNIX timestamp.
        checksum: SHA-256 hex digest of file contents.
    """

    path: str
    size_bytes: int
    last_modified: float
    checksum: str


def crawl_files() -> Iterator[FileRecord]:
    """
    Discover files across all user-approved root folders.

    Yields a FileRecord for each regular file that passes ignore rules.
    Directories and files matching ignore patterns are skipped.
    Non-regular files (symlinks, sockets, etc.) are ignored.
    Unreadable files are silently skipped.

    Yields:
        FileRecord instances in a deterministic order (sorted roots,
        then recursive directory traversal with sorted entries).
    """
    roots = sorted(get_allowed_paths())

    for root in roots:
        root_path = Path(root)
        if not root_path.is_dir():
            continue
        yield from _walk_directory(root_path)


def _walk_directory(directory: Path) -> Iterator[FileRecord]:
    """
    Recursively walk a directory yielding FileRecord for eligible files.

    Skips ignored directories early to avoid unnecessary traversal.
    Skips ignored files, non-regular files, and unreadable files.
    """
    try:
        entries = sorted(directory.iterdir(), key=lambda p: p.name)
    except OSError:
        return

    for entry in entries:
        entry_str = str(entry)

        if should_ignore(entry_str):
            continue

        if entry.is_dir():
            yield from _walk_directory(entry)
        elif entry.is_file():
            record = _build_file_record(entry)
            if record is not None:
                yield record


def _build_file_record(file_path: Path) -> FileRecord | None:
    """
    Build a FileRecord for the given file path.

    Returns None if the file cannot be read or stat'd.
    """
    try:
        stat_info = file_path.stat()
        checksum = compute_file_hash(str(file_path))
    except OSError:
        return None

    return FileRecord(
        path=str(file_path),
        size_bytes=stat_info.st_size,
        last_modified=stat_info.st_mtime,
        checksum=checksum,
    )
