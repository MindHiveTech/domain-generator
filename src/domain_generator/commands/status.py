"""domain status command."""

import click
from rich.panel import Panel
from rich.table import Table

from domain_generator.core.discovery import (
    discover_all_projects,
    discover_grouped_projects,
)
from domain_generator.core.versioning import detect_schema_version, is_v2_vault
from domain_generator.utils.console import console, error, info
from domain_generator.utils.paths import find_domain_root, is_domain


@click.command()
def status() -> None:
    """Display status of the current domain.

    Shows domain information, file counts, and project status.
    Adapts display for v1 domains and v2 vaults.
    """
    try:
        # Find domain root
        domain_path = find_domain_root(".")
        if not domain_path:
            error("Not in a domain directory (domain.yaml not found)")
            raise click.Abort()

        version = detect_schema_version(domain_path)
        is_v2 = version == "2"

        if is_v2:
            _status_v2(domain_path)
        else:
            _status_v1(domain_path)

    except click.Abort:
        raise
    except Exception as e:
        error(f"Status failed: {e}")
        raise click.Abort()


def _status_v1(domain_path):
    """Display v1 domain status."""
    from domain_generator.core.domain import Domain, DomainError

    try:
        domain = Domain(domain_path)
        status_info = domain.status()
    except DomainError as e:
        error(f"Domain error: {e}")
        raise click.Abort()

    # Domain info panel
    domain_info = (
        f"Name:        {status_info['name']}\n"
        f"Path:        {status_info['path']}\n"
        f"Description: {status_info['description']}\n"
        f"Schema:      v1\n"
        f"Valid:       {'Yes' if status_info['is_valid'] else 'No'}"
    )
    console.print(Panel(domain_info, title="Domain Info", border_style="blue"))

    # Content stats
    stats = (
        f"Documents: {status_info['docs_count']} files\n"
        f"Content:   {status_info['content_count']} items\n"
        f"Notes:     {status_info['notes_count']} items\n"
        f"Projects:  {status_info['projects_count']} repositories"
    )
    console.print(Panel(stats, title="Content Stats", border_style="green"))

    # Projects table
    projects = status_info["projects"]
    if projects:
        table = Table(title="Projects")
        table.add_column("Name", style="cyan")
        table.add_column("Branch", style="yellow")
        table.add_column("Status", style="magenta")

        for project in projects:
            table.add_row(
                project.name,
                project.branch,
                project.status_description,
            )

        console.print(table)
    else:
        info("No projects in domain")


def _status_v2(domain_path):
    """Display v2 vault status."""
    from domain_generator.core.vault import Vault
    from domain_generator.core.domain import DomainError

    try:
        vault = Vault(domain_path)
    except DomainError as e:
        error(f"Vault error: {e}")
        raise click.Abort()

    status_info = vault.status()

    # Vault info panel
    vault_info = (
        f"Name:        {status_info['name']}\n"
        f"Path:        {status_info['path']}\n"
        f"Description: {status_info['description']}\n"
        f"Schema:      v2 ({status_info['archetype_display']})\n"
        f"Status:      {status_info['status']}"
    )
    console.print(Panel(vault_info, title="Vault Info", border_style="blue"))

    # Content stats — built from archetype metrics
    stats_lines = []
    for label, count in status_info["metrics"].items():
        stats_lines.append(f"{label + ':':20s} {count}")
    stats_lines.append(f"{'Project groups:':20s} {status_info['group_count']}")
    stats_lines.append(f"{'Projects:':20s} {status_info['projects_count']} repositories")

    console.print(Panel("\n".join(stats_lines), title="Vault Stats", border_style="green"))

    # Projects table
    vault_projects = status_info["projects"]
    if vault_projects.total_count > 0:
        table = Table(title="Projects")
        table.add_column("Group", style="blue")
        table.add_column("Name", style="cyan")
        table.add_column("Branch", style="yellow")
        table.add_column("Status", style="magenta")

        for project in vault_projects.ungrouped:
            table.add_row("-", project.name, project.branch, project.status_description)

        for group in vault_projects.groups:
            for i, project in enumerate(group.projects):
                table.add_row(
                    group.name if i == 0 else "",
                    project.name,
                    project.branch,
                    project.status_description,
                )

        console.print(table)
    else:
        info("No projects in vault")


def _count_files(directory, pattern):
    """Count files matching pattern in directory (recursive)."""
    from pathlib import Path

    d = Path(directory)
    if not d.exists():
        return 0
    count = 0
    for f in d.rglob(pattern):
        if f.is_file() and f.name != ".gitkeep":
            count += 1
    return count
