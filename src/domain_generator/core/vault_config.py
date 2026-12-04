"""Vault configuration (v2 schema) loading and validation."""

from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Optional, Union

import yaml

from domain_generator.utils.console import error


@dataclass
class AuthorConfig:
    """Author information."""

    name: str = ""
    email: str = ""


@dataclass
class GitHubConfig:
    """GitHub repository configuration."""

    org: str = ""
    repo: str = ""


@dataclass
class FrontmatterConfig:
    """Wiki page frontmatter standards."""

    required_fields: list[str] = field(
        default_factory=lambda: ["title", "tags", "created", "updated", "tldr"]
    )
    optional_fields: list[str] = field(
        default_factory=lambda: ["sources", "repos", "confidence"]
    )


@dataclass
class ProjectGroupConfig:
    """Configuration for a project group within the vault."""

    name: str
    path: str = ""
    description: str = ""
    technology: str = ""


@dataclass
class VaultConfig:
    """Vault configuration (v2 schema).

    Represents the full configuration of a v2 vault loaded from domain.yaml
    with schema_version: "2".
    """

    name: str
    schema_version: str = "2"
    archetype: str = "kb"
    slug: str = ""
    description: str = ""
    author: AuthorConfig = field(default_factory=AuthorConfig)
    organization: str = ""
    github: Optional[GitHubConfig] = None
    created: str = ""
    last_updated: str = ""
    tags: list[str] = field(default_factory=list)
    status: str = "active"
    frontmatter_standard: FrontmatterConfig = field(default_factory=FrontmatterConfig)
    project_groups: list[ProjectGroupConfig] = field(default_factory=list)
    extra_fields: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary for YAML serialization."""
        data: dict[str, Any] = {
            "schema_version": self.schema_version,
            "archetype": self.archetype,
            "name": self.name,
            "slug": self.slug,
            "description": self.description,
            "author": {"name": self.author.name, "email": self.author.email},
            "organization": self.organization,
            "created": self.created,
            "last_updated": self.last_updated,
            "tags": self.tags,
            "status": self.status,
        }

        if self.github:
            data["github"] = {"org": self.github.org, "repo": self.github.repo}

        if self.frontmatter_standard:
            data["frontmatter_standard"] = asdict(self.frontmatter_standard)

        if self.project_groups:
            data["project_groups"] = [asdict(g) for g in self.project_groups]

        # Merge extra fields
        data.update(self.extra_fields)

        return data


def load_vault_config(path: Union[Path, str]) -> Optional[VaultConfig]:
    """Load and parse a v2 vault domain.yaml.

    Args:
        path: Path to domain.yaml file.

    Returns:
        VaultConfig object or None if file doesn't exist or is invalid.
    """
    path = Path(path)

    if not path.exists():
        return None

    try:
        with open(path) as f:
            data = yaml.safe_load(f)

        if not data or not isinstance(data, dict):
            return None

        if str(data.get("schema_version", "1")) != "2":
            return None

        return _parse_vault_config(data)
    except yaml.YAMLError:
        raise
    except Exception as e:
        error(f"Error loading vault config: {e}")
        return None


def save_vault_config(path: Union[Path, str], config: VaultConfig) -> bool:
    """Save vault configuration to domain.yaml.

    Args:
        path: Path to write domain.yaml to.
        config: VaultConfig object.

    Returns:
        True if successful.
    """
    path = Path(path)
    try:
        data = config.to_dict()
        with open(path, "w") as f:
            yaml.dump(data, f, default_flow_style=False, sort_keys=False)
        return True
    except Exception as e:
        error(f"Error saving vault config: {e}")
        return False


def validate_vault_config(config: VaultConfig) -> tuple[bool, list[str]]:
    """Validate vault configuration.

    Args:
        config: VaultConfig to validate.

    Returns:
        Tuple of (is_valid, list_of_errors).
    """
    errors_list: list[str] = []

    if not config.name or not isinstance(config.name, str):
        errors_list.append("name is required and must be a string")

    if config.schema_version != "2":
        errors_list.append("schema_version must be '2' for vault configs")

    if not config.slug:
        errors_list.append("slug is required")
    elif not _is_valid_slug(config.slug):
        errors_list.append("slug must be lowercase alphanumeric with hyphens only")

    if not isinstance(config.description, str):
        errors_list.append("description must be a string")

    if not isinstance(config.tags, list):
        errors_list.append("tags must be a list")

    if config.status not in ("active", "archived"):
        errors_list.append("status must be 'active' or 'archived'")

    return len(errors_list) == 0, errors_list


def create_default_vault_config(name: str, **kwargs: Any) -> VaultConfig:
    """Create a default vault configuration.

    Args:
        name: Vault name.
        **kwargs: Additional fields to override.

    Returns:
        VaultConfig with defaults set.
    """
    now = datetime.now().strftime("%Y-%m-%d")
    slug = kwargs.get("slug", "")
    if not slug:
        slug = name.lower().replace(" ", "-").replace("_", "-")

    author_name = kwargs.get("author", kwargs.get("author_name", ""))
    author_email = kwargs.get("author_email", "")

    config = VaultConfig(
        name=name,
        slug=slug,
        description=kwargs.get("description", ""),
        author=AuthorConfig(name=author_name, email=author_email),
        organization=kwargs.get("organization", ""),
        created=kwargs.get("created", now),
        last_updated=kwargs.get("last_updated", now),
        tags=kwargs.get("tags", []),
        status=kwargs.get("status", "active"),
    )

    if kwargs.get("github_org") or kwargs.get("github_repo"):
        config.github = GitHubConfig(
            org=kwargs.get("github_org", ""),
            repo=kwargs.get("github_repo", slug),
        )

    return config


def _parse_vault_config(data: dict[str, Any]) -> VaultConfig:
    """Parse a dictionary into a VaultConfig.

    Args:
        data: Dictionary loaded from domain.yaml.

    Returns:
        VaultConfig object.
    """
    # Parse author
    author_data = data.get("author", {})
    if isinstance(author_data, str):
        author = AuthorConfig(name=author_data)
    elif isinstance(author_data, dict):
        author = AuthorConfig(
            name=author_data.get("name", ""),
            email=author_data.get("email", ""),
        )
    else:
        author = AuthorConfig()

    # Parse github
    github_data = data.get("github")
    github = None
    if isinstance(github_data, dict):
        github = GitHubConfig(
            org=github_data.get("org", ""),
            repo=github_data.get("repo", ""),
        )

    # Parse frontmatter standard
    fm_data = data.get("frontmatter_standard")
    frontmatter = FrontmatterConfig()
    if isinstance(fm_data, dict):
        frontmatter = FrontmatterConfig(
            required_fields=fm_data.get("required_fields", frontmatter.required_fields),
            optional_fields=fm_data.get("optional_fields", frontmatter.optional_fields),
        )

    # Parse project groups
    groups_data = data.get("project_groups", [])
    project_groups = []
    if isinstance(groups_data, list):
        for g in groups_data:
            if isinstance(g, dict):
                project_groups.append(
                    ProjectGroupConfig(
                        name=g.get("name", ""),
                        path=g.get("path", ""),
                        description=g.get("description", ""),
                        technology=g.get("technology", ""),
                    )
                )

    # Collect extra fields
    known_fields = {
        "schema_version",
        "archetype",
        "name",
        "slug",
        "description",
        "author",
        "organization",
        "github",
        "created",
        "last_updated",
        "tags",
        "status",
        "frontmatter_standard",
        "project_groups",
    }
    extra_fields = {k: v for k, v in data.items() if k not in known_fields}

    return VaultConfig(
        schema_version=str(data.get("schema_version", "2")),
        archetype=data.get("archetype", "kb"),
        name=data.get("name", ""),
        slug=data.get("slug", ""),
        description=data.get("description", ""),
        author=author,
        organization=data.get("organization", ""),
        github=github,
        created=str(data.get("created", "")),
        last_updated=str(data.get("last_updated", "")),
        tags=data.get("tags", []) or [],
        status=data.get("status", "active"),
        frontmatter_standard=frontmatter,
        project_groups=project_groups,
        extra_fields=extra_fields,
    )


def _is_valid_slug(slug: str) -> bool:
    """Check if a slug is valid (lowercase alphanumeric + hyphens)."""
    if not slug:
        return False
    import re

    return bool(re.match(r"^[a-z0-9][a-z0-9-]*[a-z0-9]$", slug)) or (
        len(slug) == 1 and slug.isalnum()
    )
