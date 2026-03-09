"""domain discover command."""

import click
from rich.table import Table

from domain_generator.core.domain import Domain, DomainError
from domain_generator.utils.console import console, error, info
from domain_generator.utils.paths import find_domain_root


@click.command()
def discover() -> None:
    """Discover all projects in the current domain.

    Scans the projects/ directory and displays information about
    each discovered project including remote URL, branch, and status.
    """
    try:
        # Find domain root
        domain_path = find_domain_root(".")
        if not domain_path:
            error("Not in a domain directory (domain.yaml not found)")
            raise click.Abort()

        domain = Domain(domain_path)
        projects = domain.projects

        if not projects:
            info("No projects found in domain")
            return

        # Create table
        table = Table(title=f"Projects in {domain_path.name}")
        table.add_column("Name", style="cyan")
        table.add_column("Remote", style="green")
        table.add_column("Branch", style="yellow")
        table.add_column("Status", style="magenta")

        for project in projects:
            remote = project.remote_url or "(no remote)"
            # Shorten remote URL if too long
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

    except DomainError as e:
        error(f"Domain error: {e}")
        raise click.Abort()
    except Exception as e:
        error(f"Discovery failed: {e}")
        raise click.Abort()
