"""Path utilities for domain-generator."""

from pathlib import Path
from typing import Optional

# List of expected directories in a domain
DOMAIN_DIRS = [
    "docs",
    "content",
    "notes",
    "projects",
    ".domain",
]

# Required files in a domain
DOMAIN_REQUIRED_FILES = [
    "domain.yaml",
    "CLAUDE.md",
    ".gitignore",
]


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
    """Get status of domain structure components.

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
