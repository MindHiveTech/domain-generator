"""domain discover command."""

import click
from rich.table import Table

from domain_generator.core.discovery import (
    discover_all_projects,
    discover_grouped_projects,
    discover_projects,
)
from domain_generator.core.versioning import is_v2_vault
from domain_generator.utils.console import console, error, info
from domain_generator.utils.paths import find_domain_root


@click.command()
def discover() -> None:
    """Discover all projects in the current domain.

    Scans the projects/ directory and displays information about
    each discovered project including remote URL, branch, and status.

    For v2 vaults, shows projects grouped by their group directory.
    """
    try:
        # Find domain root
        domain_path = find_domain_root(".")
        if not domain_path:
            error("Not in a domain directory (domain.yaml not found)")
            raise click.Abort()

        is_v2 = is_v2_vault(domain_path)

        if is_v2:
            _discover_v2(domain_path)
        else:
            _discover_v1(domain_path)

    except click.Abort:
        raise
    except Exception as e:
        error(f"Discovery failed: {e}")
        raise click.Abort()


def _discover_v1(domain_path):
    """v1 flat project discovery."""
    projects = discover_projects(domain_path)

    if not projects:
        info("No projects found in domain")
        return

    table = Table(title=f"Projects in {domain_path.name}")
    table.add_column("Name", style="cyan")
    table.add_column("Remote", style="green")
    table.add_column("Branch", style="yellow")
    table.add_column("Status", style="magenta")

    for project in projects:
        remote = project.remote_url or "(no remote)"
        if len(remote) > 50:
            remote = remote[:47] + "..."
        table.add_row(
            project.name,
            remote,
            project.branch,
            project.status_description,
        )

    console.print(table)
    info(f"Total: {len(projects)} project(s)")


def _discover_v2(domain_path):
    """v2 group-aware project discovery."""
    vault_projects = discover_grouped_projects(domain_path)

    if vault_projects.total_count == 0:
        info("No projects found in vault")
        return

    table = Table(title=f"Projects in {domain_path.name}")
    table.add_column("Group", style="blue")
    table.add_column("Name", style="cyan")
    table.add_column("Remote", style="green")
    table.add_column("Branch", style="yellow")
    table.add_column("Status", style="magenta")

    # Ungrouped projects first
    for project in vault_projects.ungrouped:
        remote = project.remote_url or "(no remote)"
        if len(remote) > 50:
            remote = remote[:47] + "..."
        table.add_row(
            "-",
            project.name,
            remote,
            project.branch,
            project.status_description,
        )

    # Then grouped projects
    for group in vault_projects.groups:
        for i, project in enumerate(group.projects):
            remote = project.remote_url or "(no remote)"
            if len(remote) > 50:
                remote = remote[:47] + "..."
            table.add_row(
                group.name if i == 0 else "",
                project.name,
                remote,
                project.branch,
                project.status_description,
            )

    console.print(table)

    parts = []
    if vault_projects.ungrouped:
        parts.append(f"{len(vault_projects.ungrouped)} ungrouped")
    for group in vault_projects.groups:
        parts.append(f"{len(group.projects)} in {group.name}")

    info(f"Total: {vault_projects.total_count} project(s) ({', '.join(parts)})")
