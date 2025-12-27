from __future__ import annotations

from pathlib import Path
from typing import Iterable, List, Optional


# Path to the YAML configuration file that stores allowed roots.
CONFIG_PATH = Path(__file__).resolve().parents[1] / "config" / "paths.yaml"


def get_allowed_paths() -> List[str]:
    """
    Return the list of currently allowed folder paths (absolute, normalized).
    """
    return _load_allowed_paths()


def add_allowed_path(path: str) -> None:
    """
    Add a user-approved folder path to the allowlist.

    Raises:
        ValueError: If the path is invalid, does not exist, is not a directory,
                    duplicates an existing entry, or is nested with an existing entry.
    """
    normalized = _normalize_dir(path)
    existing = _load_allowed_paths()
    _validate_no_duplicates_or_nesting(normalized, existing)
    updated = existing + [str(normalized)]
    _save_allowed_paths(updated)


def remove_allowed_path(path: str) -> None:
    """
    Remove a folder path from the allowlist. No-op if it is not present.
    """
    normalized = _normalize_dir(path)
    existing = _load_allowed_paths()
    remaining = [p for p in existing if Path(p) != normalized]
    _save_allowed_paths(remaining)


def clear_allowed_paths() -> None:
    """
    Remove all allowed folder paths.
    """
    _save_allowed_paths([])


def prompt_for_directory() -> Optional[str]:
    """
    Prompt the user to select a directory using a minimal folder picker.

    - Attempts a GUI picker (`tkinter.filedialog.askdirectory`) when available.
    - Falls back to CLI input when GUI is unavailable (headless environments).

    Returns:
        The selected directory path as a string, or ``None`` if the user cancels.
    """
    gui_path = _choose_directory_gui()
    if gui_path:
        return gui_path
    return _choose_directory_cli()


# Internal helpers -----------------------------------------------------------------


def _normalize_dir(path: str) -> Path:
    """Normalize, expand, resolve, and validate that the path is an existing directory."""
    candidate = Path(path).expanduser()
    try:
        resolved = candidate.resolve(strict=True)
    except FileNotFoundError as exc:
        raise ValueError(f"Path does not exist: {candidate}") from exc

    if not resolved.is_dir():
        raise ValueError(f"Path is not a directory: {resolved}")

    return resolved


def _validate_no_duplicates_or_nesting(target: Path, existing_paths: Iterable[str]) -> None:
    """
    Ensure the target path is not a duplicate and is not nested within existing paths
    (nor contains an existing path).
    """
    for raw in existing_paths:
        current = Path(raw)
        if target == current:
            raise ValueError(f"Path already allowed: {target}")
        if target.is_relative_to(current):
            raise ValueError(f"Path is nested within an allowed path: {target} <- {current}")
        if current.is_relative_to(target):
            raise ValueError(f"Existing allowed path is nested within the new path: {current} <- {target}")


def _load_allowed_paths() -> List[str]:
    """
    Load allowed paths from the YAML file. Returns an empty list if not present or malformed.

    The parser is intentionally minimal (no external dependencies) and only handles the
    expected structure:

        paths:
          allowed_roots:
            - "/abs/path/one"
            - "/abs/path/two"
    """
    if not CONFIG_PATH.exists():
        return []

    allowed: List[str] = []
    in_paths = False
    in_allowed = False

    try:
        with CONFIG_PATH.open("r", encoding="utf-8") as fh:
            for line in fh:
                stripped = line.strip()
                if not stripped or stripped.startswith("#"):
                    continue

                if stripped == "paths:":
                    in_paths = True
                    in_allowed = False
                    continue

                if not in_paths:
                    continue

                if stripped.startswith("allowed_roots:"):
                    if stripped.endswith("[]"):
                        return []
                    in_allowed = True
                    continue

                if in_allowed:
                    if stripped.startswith("- "):
                        value = stripped[2:].strip().strip('"').strip("'")
                        if value:
                            allowed.append(value)
                        continue
                    # End of allowed list section
                    break
    except OSError:
        return []

    return allowed


def _save_allowed_paths(paths: List[str]) -> None:
    """
    Persist allowed paths to the YAML file using a minimal, predictable structure.
    """
    content_lines = ["paths:"]
    if not paths:
        content_lines.append("  allowed_roots: []")
    else:
        content_lines.append("  allowed_roots:")
        for p in paths:
            content_lines.append(f'    - "{p}"')

    CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
    with CONFIG_PATH.open("w", encoding="utf-8") as fh:
        fh.write("\n".join(content_lines) + "\n")


def _choose_directory_gui() -> Optional[str]:
    """
    Attempt to open a GUI directory chooser. Returns the selected path or None on failure/cancel.
    """
    try:
        import tkinter  # type: ignore
        from tkinter import filedialog  # type: ignore
    except Exception:
        return None

    # On some headless systems, initializing Tk will raise.
    try:
        root = tkinter.Tk()
        root.withdraw()
        selected = filedialog.askdirectory(mustexist=True, title="Select a folder to allow")
        root.destroy()
    except Exception:
        return None

    if not selected:
        return None
    return str(Path(selected).expanduser().resolve())


def _choose_directory_cli() -> Optional[str]:
    """
    Fallback CLI prompt to capture a directory path.
    """
    try:
        user_input = input("Enter a folder path to allow (leave blank to cancel): ").strip()
    except EOFError:
        return None

    if not user_input:
        return None

    return str(Path(user_input).expanduser().resolve())



