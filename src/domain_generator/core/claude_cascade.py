"""CLAUDE.md cascade generation and validation."""

from pathlib import Path
from typing import Optional, Union

from jinja2 import Template

from domain_generator.templates import get_claude_template_path


def generate_vault_claude_md(name: str, description: str = "") -> str:
    """Generate vault root CLAUDE.md content.

    Args:
        name: Vault name.
        description: Vault description.

    Returns:
        Rendered CLAUDE.md content.
    """
    return _render_template("vault_root", name=name, description=description)


def generate_projects_claude_md(vault_name: str) -> str:
    """Generate projects-level CLAUDE.md content.

    Args:
        vault_name: Name of the parent vault.

    Returns:
        Rendered CLAUDE.md content.
    """
    return _render_template("projects_level", vault_name=vault_name)


def generate_group_claude_md(
    group_name: str,
    description: str = "",
    technology: str = "",
) -> str:
    """Generate group-level CLAUDE.md content.

    Args:
        group_name: Name of the project group.
        description: Group description.
        technology: Primary technology/language.

    Returns:
        Rendered CLAUDE.md content.
    """
    return _render_template(
        "group_level",
        group_name=group_name,
        description=description,
        technology=technology,
    )


def generate_project_claude_md(project_name: str) -> str:
    """Generate project-level CLAUDE.md content.

    Args:
        project_name: Name of the project.

    Returns:
        Rendered CLAUDE.md content.
    """
    return _render_template("project_level", project_name=project_name)


def validate_claude_cascade(vault_path: Union[Path, str]) -> tuple[bool, list[str]]:
    """Validate that the CLAUDE.md cascade is complete.

    Checks that every level in the projects/ hierarchy has a CLAUDE.md:
    - vault root
    - projects/
    - each group directory under projects/
    - each project directory under a group

    Args:
        vault_path: Path to the vault root.

    Returns:
        Tuple of (is_valid, list_of_issues).
    """
    root = Path(vault_path).resolve()
    issues: list[str] = []

    # Check vault root CLAUDE.md
    if not (root / "CLAUDE.md").is_file():
        issues.append("Missing vault root CLAUDE.md")

    # Check projects/CLAUDE.md
    projects_dir = root / "projects"
    if projects_dir.is_dir():
        if not (projects_dir / "CLAUDE.md").is_file():
            issues.append("Missing projects/CLAUDE.md")

        # Check each subdirectory
        for item in sorted(projects_dir.iterdir()):
            if not item.is_dir():
                continue
            if item.name.startswith("."):
                continue

            if _is_git_dir(item):
                # It's a direct project (not in a group)
                if not (item / "CLAUDE.md").is_file():
                    issues.append(f"Missing CLAUDE.md in project: projects/{item.name}/")
            else:
                # It's a group directory
                if not (item / "CLAUDE.md").is_file():
                    issues.append(f"Missing CLAUDE.md in group: projects/{item.name}/")

                # Check projects within the group
                for sub in sorted(item.iterdir()):
                    if sub.is_dir() and _is_git_dir(sub):
                        if not (sub / "CLAUDE.md").is_file():
                            issues.append(
                                f"Missing CLAUDE.md in project: "
                                f"projects/{item.name}/{sub.name}/"
                            )

    return len(issues) == 0, issues


def resolve_cascade(project_path: Union[Path, str]) -> list[Path]:
    """Resolve the CLAUDE.md cascade chain for a project.

    Given a project path, returns the ordered list of CLAUDE.md files
    that an agent would read, from vault root down to the project.

    Args:
        project_path: Path to a project directory.

    Returns:
        Ordered list of CLAUDE.md file paths (only those that exist).
    """
    project = Path(project_path).resolve()
    chain: list[Path] = []

    # Walk up from project to find vault root (has domain.yaml)
    current = project
    ancestors: list[Path] = []
    while current != current.parent:
        ancestors.insert(0, current)
        if (current / "domain.yaml").is_file():
            break
        current = current.parent

    # Check each ancestor for CLAUDE.md
    for ancestor in ancestors:
        claude_md = ancestor / "CLAUDE.md"
        if claude_md.is_file():
            chain.append(claude_md)

    return chain


def _render_template(template_name: str, **kwargs: str) -> str:
    """Render a CLAUDE.md Jinja2 template.

    Args:
        template_name: Template name (without extension).
        **kwargs: Template variables.

    Returns:
        Rendered content string.
    """
    template_path = get_claude_template_path(template_name)
    template_content = template_path.read_text()
    template = Template(template_content)
    return template.render(**kwargs)


def _is_git_dir(path: Path) -> bool:
    """Check if a directory is a git repository."""
    return (path / ".git").exists()
