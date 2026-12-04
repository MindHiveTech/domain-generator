"""domain move-project command."""

import shutil
from pathlib import Path
from typing import Optional

import click

from domain_generator.core.git_ops import is_git_repo
from domain_generator.core.versioning import is_v2_vault
from domain_generator.utils.console import error, info, success, warning
from domain_generator.utils.paths import find_domain_root


@click.command()
@click.argument("project_name")
@click.option(
    "--group",
    default=None,
    help="Target group to move the project into",
)
@click.option(
    "--ungrouped",
    is_flag=True,
    default=False,
    help="Move the project out of its current group to the top level",
)
def move_project(project_name: str, group: Optional[str], ungrouped: bool) -> None:
    """Move a project between groups.

    Moves a project into a group, between groups, or out of a group
    to the top-level projects/ directory.

    Requires a v2 vault.

    Examples:
        domain move-project my-app --group edge-ai
        domain move-project my-app --ungrouped
    """
    domain_path = find_domain_root(".")
    if not domain_path:
        error("Not in a domain directory (domain.yaml not found)")
        raise click.Abort()

    if not is_v2_vault(domain_path):
        error("move-project requires a v2 vault. Run 'domain migrate' first.")
        raise click.Abort()

    if not group and not ungrouped:
        error("Specify --group <name> or --ungrouped")
        raise click.Abort()

    if group and ungrouped:
        error("Cannot specify both --group and --ungrouped")
        raise click.Abort()

    projects_dir = domain_path / "projects"

    # Find the project — search recursively
    source_path = _find_project(projects_dir, project_name)
    if not source_path:
        # Also check Projects/ (capital P) on case-sensitive systems
        projects_dir_alt = domain_path / "Projects"
        if projects_dir_alt.exists() and projects_dir_alt != projects_dir:
            source_path = _find_project(projects_dir_alt, project_name)
            if source_path:
                projects_dir = projects_dir_alt

    if not source_path:
        error(f"Project not found: {project_name}")
        info("Available projects:")
        _list_projects(projects_dir)
        raise click.Abort()

    current_group = _get_current_group(projects_dir, source_path)

    # Determine destination
    if ungrouped:
        dest_dir = projects_dir
        if current_group is None:
            info(f"Project '{project_name}' is already ungrouped")
            return
    else:
        # Moving to a group
        dest_dir = projects_dir / group
        if not dest_dir.exists():
            error(f"Group does not exist: {group}")
            info(f"Create it first: domain add-group {group}")
            raise click.Abort()

        if current_group == group:
            info(f"Project '{project_name}' is already in group '{group}'")
            return

    dest_path = dest_dir / project_name

    if dest_path.exists():
        error(f"Destination already exists: {dest_path}")
        raise click.Abort()

    # Handle symlinks vs real directories
    try:
        if source_path.is_symlink():
            # Re-create symlink at new location
            link_target = source_path.resolve()
            source_path.unlink()
            dest_path.symlink_to(link_target)
            info(f"Moved symlink: {link_target.name}")
        else:
            # Move the directory
            shutil.move(str(source_path), str(dest_path))

        from_label = f"group '{current_group}'" if current_group else "ungrouped"
        to_label = f"group '{group}'" if group else "ungrouped"
        success(f"Moved project '{project_name}': {from_label} -> {to_label}")
        info(f"Path: {dest_path}")

    except Exception as e:
        error(f"Move failed: {e}")
        raise click.Abort()


def _find_project(projects_dir: Path, name: str) -> Optional[Path]:
    """Find a project by name anywhere under projects/."""
    if not projects_dir.exists():
        return None

    # Check top-level
    direct = projects_dir / name
    if direct.exists() and (is_git_repo(direct) or direct.is_symlink()):
        return direct

    # Check inside groups
    for item in projects_dir.iterdir():
        if not item.is_dir():
            continue
        if item.name.startswith("."):
            continue
        candidate = item / name
        if candidate.exists() and (is_git_repo(candidate) or candidate.is_symlink()):
            return candidate

    return None


def _get_current_group(projects_dir: Path, project_path: Path) -> Optional[str]:
    """Determine the current group of a project (None if ungrouped)."""
    try:
        rel = project_path.relative_to(projects_dir)
        parts = rel.parts
        if len(parts) >= 2:
            return parts[0]
    except ValueError:
        pass
    return None


def _list_projects(projects_dir: Path) -> None:
    """List available projects for error messages."""
    if not projects_dir.exists():
        return
    for item in sorted(projects_dir.iterdir()):
        if not item.is_dir() or item.name.startswith("."):
            continue
        if is_git_repo(item) or item.is_symlink():
            info(f"  {item.name}")
        else:
            # It's a group, check inside
            for sub in sorted(item.iterdir()):
                if sub.is_dir() and (is_git_repo(sub) or sub.is_symlink()):
                    info(f"  {item.name}/{sub.name}")
