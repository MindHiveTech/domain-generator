"""Bundled templates for domain-generator."""

from importlib import resources
from pathlib import Path

# Backward-compat aliases for renamed templates
_TEMPLATE_ALIASES = {
    "vault": "kb",
}


def get_template_path(template_name: str) -> Path:
    """Get the absolute path to a bundled cookiecutter template directory.

    Args:
        template_name: Template name. Built-in options:
            - "kb" (v2 knowledge base vault — the default)
            - "crm" (v2 CRM vault)
            - "domain-legacy" (v1 domain template)
            - "vault" (alias for "kb", backward compat)

    Returns:
        Path to the template directory.

    Raises:
        FileNotFoundError: If template doesn't exist.
    """
    # Apply aliases
    resolved = _TEMPLATE_ALIASES.get(template_name, template_name)
    template_dir = resources.files("domain_generator") / "templates" / resolved
    path = Path(str(template_dir))
    if not path.is_dir():
        raise FileNotFoundError(f"Template not found: {template_name} (looked at {path})")
    return path


def get_scaffold_path(scaffold_name: str) -> Path:
    """Get the absolute path to a project scaffold template.

    Args:
        scaffold_name: Scaffold name, one of: "python", "node", "generic"

    Returns:
        Path to the scaffold directory.

    Raises:
        FileNotFoundError: If scaffold doesn't exist.
    """
    scaffold_dir = (
        resources.files("domain_generator") / "templates" / "project-scaffolds" / scaffold_name
    )
    path = Path(str(scaffold_dir))
    if not path.is_dir():
        raise FileNotFoundError(f"Scaffold not found: {scaffold_name} (looked at {path})")
    return path


def get_claude_template_path(template_name: str, archetype: str = "kb") -> Path:
    """Get the absolute path to a CLAUDE.md Jinja2 template.

    Tries archetype-specific path first, falls back to kb/.

    Args:
        template_name: Template name without extension (e.g., "vault_root")
        archetype: Archetype name (e.g., "kb", "crm")

    Returns:
        Path to the .md.j2 template file.

    Raises:
        FileNotFoundError: If template doesn't exist in either location.
    """
    # Try archetype-specific path first
    archetype_file = (
        resources.files("domain_generator")
        / "templates"
        / "claude"
        / archetype
        / f"{template_name}.md.j2"
    )
    archetype_path = Path(str(archetype_file))
    if archetype_path.is_file():
        return archetype_path

    # Fall back to top-level claude/ directory (legacy location)
    fallback_file = (
        resources.files("domain_generator")
        / "templates"
        / "claude"
        / f"{template_name}.md.j2"
    )
    fallback_path = Path(str(fallback_file))
    if fallback_path.is_file():
        return fallback_path

    raise FileNotFoundError(
        f"CLAUDE template not found: {template_name} (archetype: {archetype})"
    )
