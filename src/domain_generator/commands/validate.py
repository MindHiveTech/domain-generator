"""domain validate command."""

import sys

import click
from rich.table import Table

from domain_generator.core.domain import Domain, DomainError
from domain_generator.utils.console import console, error, success, warning
from domain_generator.utils.paths import find_domain_root, get_domain_structure


@click.command()
def validate() -> None:
    """Validate domain structure and configuration.

    Checks for required files, directories, and configuration validity.
    """
    try:
        # Find domain root
        domain_path = find_domain_root(".")
        if not domain_path:
            error("Not in a domain directory (domain.yaml not found)")
            raise click.Abort()

        domain = Domain(domain_path)
        is_valid, issues = domain.validate()

        # Validation results table
        table = Table(title="Validation Results")
        table.add_column("Check", style="cyan")
        table.add_column("Status", style="green")

        structure = get_domain_structure(domain_path)

        # Required directories
        required_dirs = ["docs", "content", "notes", "projects", ".domain"]
        for d in required_dirs:
            exists = structure.get(d, False)
            status = "OK" if exists else "MISSING"
            style = "green" if exists else "red"
            table.add_row(f"Directory: {d}", f"[{style}]{status}[/{style}]")

        # Required files
        required_files = ["domain.yaml", "CLAUDE.md", ".gitignore"]
        for f in required_files:
            exists = structure.get(f, False)
            status = "OK" if exists else "MISSING"
            style = "green" if exists else "red"
            table.add_row(f"File: {f}", f"[{style}]{status}[/{style}]")

        # Check .gitignore content
        gitignore_path = domain_path / ".gitignore"
        if gitignore_path.exists():
            with open(gitignore_path) as fh:
                content = fh.read()
            has_projects_ignore = "projects/*/" in content
            status = "OK" if has_projects_ignore else "MISSING PATTERN"
            style = "green" if has_projects_ignore else "red"
            table.add_row("File: .gitignore contains 'projects/*/'", f"[{style}]{status}[/{style}]")

        # Check domain.yaml validity
        config = domain.config
        config_valid = config is not None
        status = "OK" if config_valid else "INVALID"
        style = "green" if config_valid else "red"
        table.add_row("Config: domain.yaml valid", f"[{style}]{status}[/{style}]")

        # Check doc templates
        templates_dir = domain_path / "docs" / "templates"
        templates_exist = templates_dir.exists()
        status = "OK" if templates_exist else "MISSING"
        style = "green" if templates_exist else "red"
        table.add_row("Directory: docs/templates", f"[{style}]{status}[/{style}]")

        console.print(table)

        # Summary
        if is_valid:
            success("Domain is valid!")
            return
        else:
            warning("Domain validation issues found:")
            for issue in issues:
                error(f"  - {issue}")
            sys.exit(1)

    except DomainError as e:
        error(f"Domain error: {e}")
        raise click.Abort()
    except Exception as e:
        error(f"Validation failed: {e}")
        raise click.Abort()
