"""domain status command."""

import click
from rich.panel import Panel
from rich.table import Table

from domain_generator.core.domain import Domain, DomainError
from domain_generator.utils.console import console, error, info
from domain_generator.utils.paths import find_domain_root


@click.command()
def status() -> None:
    """Display status of the current domain.

    Shows domain information, file counts, and project status.
    """
    try:
        # Find domain root
        domain_path = find_domain_root(".")
        if not domain_path:
            error("Not in a domain directory (domain.yaml not found)")
            raise click.Abort()

        domain = Domain(domain_path)
        status_info = domain.status()

        # Domain info panel
        domain_info = f"""
Name:        {status_info['name']}
Path:        {status_info['path']}
Description: {status_info['description']}
Valid:       {'Yes' if status_info['is_valid'] else 'No'}
"""
        console.print(Panel(domain_info.strip(), title="Domain Info", border_style="blue"))

        # Content stats
        stats = f"""
Documents: {status_info['docs_count']} files
Content:   {status_info['content_count']} items
Notes:     {status_info['notes_count']} items
Projects:  {status_info['projects_count']} repositories
"""
        console.print(Panel(stats.strip(), title="Content Stats", border_style="green"))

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

    except DomainError as e:
        error(f"Domain error: {e}")
        raise click.Abort()
    except Exception as e:
        error(f"Status failed: {e}")
        raise click.Abort()
