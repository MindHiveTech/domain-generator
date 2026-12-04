"""Path utilities for domain-generator."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Optional

from domain_generator.core.archetype import KB_SCHEMA

if TYPE_CHECKING:
    from domain_generator.core.archetype import ArchetypeSchema

# ── v1 Domain Constants ──────────────────────────────────────────

# List of expected directories in a v1 domain
DOMAIN_DIRS = [
    "docs",
    "content",
    "notes",
    "projects",
    ".domain",
]

# Required files in a v1 domain
DOMAIN_REQUIRED_FILES = [
    "domain.yaml",
    "CLAUDE.md",
    ".gitignore",
]

# ── v2 Vault Constants (derived from KB archetype) ──────────────
#
# These are re-exported as lists for backward compatibility.
# The single source of truth is KB_SCHEMA in core/archetype.py.

VAULT_DIRS: list[str] = list(KB_SCHEMA.dirs)
VAULT_SUBDIRS: dict[str, list[str]] = {k: list(v) for k, v in KB_SCHEMA.subdirs.items()}
VAULT_REQUIRED_FILES: list[str] = list(KB_SCHEMA.required_files)
VAULT_GITIGNORE_PATTERNS: list[str] = list(KB_SCHEMA.gitignore_patterns)


# ── Generic Utilities ────────────────────────────────────────────


def find_domain_root(start_path: Path | str) -> Optional[Path]:
    """Find domain root by walking up directory tree.

    Looks for domain.yaml file to identify domain root.

    Args:
        start_path: Starting directory to search from

    Returns:
        Path to domain root, or None if not found
    """
    current = Path(start_path).resolve()

    while current != current.parent:
        if (current / "domain.yaml").exists():
            return current
        current = current.parent

    return None


def ensure_dir(path: Path | str) -> Path:
    """Create directory if it doesn't exist.

    Args:
        path: Directory path

    Returns:
        Path object (created or existing)
    """
    path_obj = Path(path)
    path_obj.mkdir(parents=True, exist_ok=True)
    return path_obj


def is_domain(path: Path | str) -> bool:
    """Check if a directory is a valid domain.

    Args:
        path: Directory path to check

    Returns:
        True if directory contains domain.yaml
    """
    return (Path(path) / "domain.yaml").exists()


def is_obsidian_vault(path: Path | str) -> bool:
    """Check if a directory is an Obsidian vault.

    Args:
        path: Directory path to check

    Returns:
        True if directory contains .obsidian folder
    """
    return (Path(path) / ".obsidian").is_dir()


def get_domain_structure(path: Path | str) -> dict[str, bool]:
    """Get status of v1 domain structure components.

    Args:
        path: Domain path

    Returns:
        Dict mapping component names to existence status
    """
    base_path = Path(path)
    status = {}

    for directory in DOMAIN_DIRS:
        status[directory] = (base_path / directory).is_dir()

    for filename in DOMAIN_REQUIRED_FILES:
        status[filename] = (base_path / filename).is_file()

    return status


def get_vault_structure(
    path: Path | str,
    schema: Optional[ArchetypeSchema] = None,
) -> dict[str, bool]:
    """Get status of v2 vault structure components.

    Checks top-level directories, subdirectories, and required files
    based on the given archetype schema.

    Args:
        path: Vault path
        schema: Archetype schema to check against. Defaults to KB_SCHEMA.

    Returns:
        Dict mapping component names to existence status.
        Keys include "dir:<name>", "subdir:<parent>/<child>", "file:<name>".
    """
    if schema is None:
        schema = KB_SCHEMA

    base_path = Path(path)
    status = {}

    # Check top-level directories
    for directory in schema.dirs:
        status[f"dir:{directory}"] = (base_path / directory).is_dir()

    # Check subdirectories
    for parent, children in schema.subdirs.items():
        for child in children:
            key = f"subdir:{parent}/{child}"
            status[key] = (base_path / parent / child).is_dir()

    # Check required files
    for filename in schema.required_files:
        status[f"file:{filename}"] = (base_path / filename).is_file()

    # Check projects/CLAUDE.md (part of the cascade) if projects/ is a dir
    if "projects" in schema.dirs:
        status["file:projects/CLAUDE.md"] = (base_path / "projects" / "CLAUDE.md").is_file()

    return status
