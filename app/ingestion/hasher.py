from __future__ import annotations

import hashlib
from pathlib import Path

CHUNK_SIZE = 65536  # 64 KB


def compute_file_hash(path: str) -> str:
    """
    Compute a stable SHA-256 checksum for a file.

    Reads the file in fixed-size chunks to avoid loading the entire
    contents into memory. Suitable for large files.

    Args:
        path: Filesystem path to the file.

    Returns:
        Hexadecimal digest string (64 characters).

    Raises:
        FileNotFoundError: If the file does not exist.
        PermissionError: If read access is denied.
        IsADirectoryError: If the path points to a directory.
        OSError: For other I/O errors.
    """
    file_path = Path(path)
    sha256 = hashlib.sha256()

    with file_path.open("rb") as fh:
        while chunk := fh.read(CHUNK_SIZE):
            sha256.update(chunk)

    return sha256.hexdigest()
