"""Schema versioning for domain/vault configurations."""

from pathlib import Path
from typing import Optional, Union

import yaml

# Current schema version for newly created vaults
CURRENT_SCHEMA_VERSION = "2"

# Known schema versions
KNOWN_VERSIONS = {"1", "2"}


def detect_schema_version(path: Union[Path, str]) -> str:
    """Detect the schema version of a domain/vault.

    Reads domain.yaml and checks for the schema_version field.
    If the field is absent, the domain is considered v1 (legacy).

    Args:
        path: Path to the directory containing domain.yaml,
              or path to the domain.yaml file itself.

    Returns:
        Schema version string: "1" or "2".
        Returns "1" if domain.yaml is missing or unreadable.
    """
    config_path = _resolve_config_path(path)

    if not config_path.exists():
        return "1"

    try:
        with open(config_path) as f:
            data = yaml.safe_load(f)

        if not data or not isinstance(data, dict):
            return "1"

        version = str(data.get("schema_version", "1"))
        return version if version in KNOWN_VERSIONS else "1"
    except (yaml.YAMLError, OSError):
        return "1"


def is_legacy_domain(path: Union[Path, str]) -> bool:
    """Check if a domain uses the legacy v1 schema.

    Args:
        path: Path to the domain root or domain.yaml file.

    Returns:
        True if the domain is v1 (no schema_version or schema_version: "1").
    """
    return detect_schema_version(path) == "1"


def is_v2_vault(path: Union[Path, str]) -> bool:
    """Check if a domain uses the v2 vault schema.

    Args:
        path: Path to the vault root or domain.yaml file.

    Returns:
        True if the domain has schema_version: "2".
    """
    return detect_schema_version(path) == "2"


def detect_format(path: Union[Path, str]) -> str:
    """Detect the format of a directory.

    More detailed than detect_schema_version — also checks for
    Obsidian vaults without domain.yaml.

    Args:
        path: Path to the directory to check.

    Returns:
        One of: "v1", "v2", "obsidian_vault", "unknown".
    """
    dir_path = Path(path).resolve()

    if not dir_path.is_dir():
        return "unknown"

    config_path = dir_path / "domain.yaml"

    if config_path.exists():
        version = detect_schema_version(dir_path)
        return f"v{version}"

    # No domain.yaml — check if it's an Obsidian vault
    if (dir_path / ".obsidian").is_dir():
        return "obsidian_vault"

    return "unknown"


def _resolve_config_path(path: Union[Path, str]) -> Path:
    """Resolve path to the domain.yaml file.

    Args:
        path: Either a directory containing domain.yaml or the file itself.

    Returns:
        Path to the domain.yaml file.
    """
    p = Path(path)
    if p.is_file() or p.name == "domain.yaml":
        return p
    return p / "domain.yaml"
