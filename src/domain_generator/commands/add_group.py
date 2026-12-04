"""domain add-group command."""

from pathlib import Path

import click

from domain_generator.core.claude_cascade import generate_group_claude_md
from domain_generator.core.versioning import is_v2_vault
from domain_generator.utils.console import error, info, success, warning
from domain_generator.utils.paths import ensure_dir, find_domain_root


@click.command()
@click.argument("name")
@click.option(
    "--description",
    default="",
    help="Group description",
)
@click.option(
    "--technology",
    default="",
    help="Primary technology/language for this group",
)
def add_group(name: str, description: str, technology: str) -> None:
    """Create a project group in the domain.

    Creates a new group directory under projects/ with a CLAUDE.md
    scaffold. Groups organize related projects together and can
    define shared standards.

    Requires a v2 vault (run 'domain migrate' first if needed).
    """
    domain_path = find_domain_root(".")
    if not domain_path:
        error("Not in a domain directory (domain.yaml not found)")
        raise click.Abort()

    if not is_v2_vault(domain_path):
        warning("Project groups require a v2 vault.")
        info("Run 'domain migrate' to upgrade, or use 'domain add-project' directly.")
        raise click.Abort()

    projects_dir = domain_path / "projects"
    group_path = projects_dir / name

    if group_path.exists():
        error(f"Group already exists: {group_path}")
        raise click.Abort()

    try:
        # Create group directory
        ensure_dir(group_path)

        # Generate group-level CLAUDE.md
        claude_content = generate_group_claude_md(
            group_name=name,
            description=description,
            technology=technology,
        )
        (group_path / "CLAUDE.md").write_text(claude_content)

        success(f"Created project group: {name}")
        info(f"Path: {group_path}")
        if description:
            info(f"Description: {description}")
        if technology:
            info(f"Technology: {technology}")
        info(f"Add projects to this group: domain add-project <url> --group {name}")

    except Exception as e:
        error(f"Failed to create group: {e}")
        raise click.Abort()
