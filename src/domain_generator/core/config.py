"""Domain configuration loading and validation."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Optional, Union

import yaml

from domain_generator.utils.console import error


@dataclass
class DomainConfig:
    """Domain configuration (v1 schema)."""

    name: str
    description: str = ""
    author: str = ""
    organization: str = ""
    created: str = ""
    last_updated: str = ""
    extra_fields: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary, excluding extra_fields."""
        data = asdict(self)
        extra = data.pop("extra_fields")
        data.update(extra)
        return data


def load_config(path: Union[Path, str]) -> Optional[DomainConfig]:
    """Load and parse domain.yaml as a v1 DomainConfig.

    For v2 vaults, use vault_config.load_vault_config() instead.
    This function always returns a DomainConfig (v1), even if the file
    has schema_version: "2" — use detect_schema_version() first to
    determine which loader to call.

    Args:
        path: Path to domain.yaml file

    Returns:
        DomainConfig object or None if file doesn't exist or is invalid

    Raises:
        yaml.YAMLError: If YAML is malformed
    """
    path = Path(path)

    if not path.exists():
        return None

    try:
        with open(path) as f:
            data = yaml.safe_load(f)

        if not data or not isinstance(data, dict):
            return None

        # Extract known fields
        name = data.get("name", "")
        description = data.get("description", "")
        author = data.get("author", "")
        # Handle author being a dict (v2 format) when loaded via v1 loader
        if isinstance(author, dict):
            author = author.get("name", "")
        organization = data.get("organization", "")
        created = data.get("created", "")
        last_updated = data.get("last_updated", "")

        # Collect extra fields
        known_fields = {
            "name",
            "description",
            "author",
            "organization",
            "created",
            "last_updated",
        }
        extra_fields = {k: v for k, v in data.items() if k not in known_fields}

        return DomainConfig(
            name=name,
            description=description,
            author=str(author) if author else "",
            organization=str(organization) if organization else "",
            created=str(created) if created else "",
            last_updated=str(last_updated) if last_updated else "",
            extra_fields=extra_fields,
        )
    except yaml.YAMLError:
        raise
    except Exception as e:
        error(f"Error loading domain.yaml: {e}")
        return None


def save_config(path: Union[Path, str], config: DomainConfig) -> bool:
    """Save domain configuration to domain.yaml.

    Args:
        path: Path to write domain.yaml to
        config: DomainConfig object

    Returns:
        True if successful
    """
    path = Path(path)
    try:
        data = config.to_dict()
        with open(path, "w") as f:
            yaml.dump(data, f, default_flow_style=False, sort_keys=False)
        return True
    except Exception as e:
        error(f"Error saving domain.yaml: {e}")
        return False


def validate_config(config: DomainConfig) -> tuple[bool, list[str]]:
    """Validate domain configuration.

    Args:
        config: DomainConfig to validate

    Returns:
        Tuple of (is_valid, list_of_errors)
    """
    errors = []

    if not config.name or not isinstance(config.name, str):
        errors.append("name is required and must be a string")

    if not isinstance(config.description, str):
        errors.append("description must be a string")

    if not isinstance(config.author, str):
        errors.append("author must be a string")

    return len(errors) == 0, errors


def create_default_config(name: str, **kwargs: str) -> DomainConfig:
    """Create a default domain configuration.

    Args:
        name: Domain name
        **kwargs: Additional fields to override

    Returns:
        DomainConfig with defaults set
    """
    now = datetime.now().strftime("%Y-%m-%d")
    config = DomainConfig(
        name=name,
        description=kwargs.get("description", ""),
        author=kwargs.get("author", ""),
        organization=kwargs.get("organization", ""),
        created=kwargs.get("created", now),
        last_updated=kwargs.get("last_updated", now),
    )
    return config
