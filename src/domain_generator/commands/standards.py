"""domain standards command group."""

import sys
from pathlib import Path

import click
from rich.table import Table

from domain_generator.core.standards import (
    list_standards_files,
    resolve_standards_cascade,
    validate_standards,
)
from domain_generator.core.versioning import is_v2_vault
from domain_generator.utils.console import console, error, info, success, warning
from domain_generator.utils.paths import find_domain_root


@click.group()
def standards() -> None:
    """Manage vault standards.

    View, validate, and inspect the standards cascade for v2 vaults.
    """
    pass


@standards.command("show")
def standards_show() -> None:
    """List all standards files in the vault."""
    domain_path = _require_v2_vault()

    files = list_standards_files(domain_path)

    if not files:
        info("No standards files found")
        return

    table = Table(title="Standards Files")
    table.add_column("Path", style="cyan")
    table.add_column("Level", style="yellow")

    for f in files:
        rel = f.relative_to(domain_path)
        level = _classify_level(rel)
        table.add_row(str(rel), level)

    console.print(table)
    info(f"Total: {len(files)} file(s)")


@standards.command("validate")
def standards_validate() -> None:
    """Validate the standards structure."""
    domain_path = _require_v2_vault()

    valid, issues = validate_standards(domain_path)

    if valid:
        success("Standards structure is valid")
    else:
        warning("Standards issues found:")
        for issue in issues:
            error(f"  - {issue}")
        sys.exit(1)


@standards.command("cascade")
@click.argument("project_path")
def standards_cascade(project_path: str) -> None:
    """Show the effective standards cascade for a project.

    PROJECT_PATH is relative to the vault root (e.g., projects/edge-ai/my-app).
    """
    domain_path = _require_v2_vault()

    full_path = (domain_path / project_path).resolve()
    if not full_path.is_dir():
        error(f"Project path does not exist: {project_path}")
        raise click.Abort()

    cascade = resolve_standards_cascade(domain_path, full_path)

    if not cascade:
        info("No standards files in cascade")
        return

    table = Table(title=f"Standards Cascade for {project_path}")
    table.add_column("#", style="dim")
    table.add_column("Level", style="yellow")
    table.add_column("Path", style="cyan")
    table.add_column("Description", style="green")

    for i, entry in enumerate(cascade, 1):
        table.add_row(str(i), entry["level"], entry["path"], entry["description"])

    console.print(table)
    info(f"Agent reads {len(cascade)} file(s) top-down for this project")


@standards.command("init")
def standards_init() -> None:
    """Generate skeleton standards files if missing."""
    domain_path = _require_v2_vault()

    from domain_generator.core.archetype import load_archetype_for_vault

    schema = load_archetype_for_vault(domain_path)

    global_dir = domain_path / schema.standards_global_dir
    global_dir.mkdir(parents=True, exist_ok=True)

    created = 0
    for filename, content in schema.standards_skeleton.items():
        filepath = global_dir / filename
        if not filepath.exists():
            filepath.write_text(content)
            info(f"Created {filepath.relative_to(domain_path)}")
            created += 1

    # Create root standards file if missing
    standards_md = domain_path / schema.standards_root_file
    if not standards_md.exists():
        standards_md.write_text(
            "# Standards\n\n"
            f"Vault-level standards. See {schema.standards_global_dir}/ for details.\n"
        )
        info(f"Created {schema.standards_root_file}")
        created += 1

    if created > 0:
        success(f"Created {created} standards file(s)")
    else:
        info("All standards files already exist")


def _require_v2_vault() -> Path:
    """Find and validate we're in a v2 vault with standards. Returns vault path or aborts."""
    domain_path = find_domain_root(".")
    if not domain_path:
        error("Not in a domain directory (domain.yaml not found)")
        raise click.Abort()

    if not is_v2_vault(domain_path):
        error("Standards commands require a v2 vault. Run 'domain migrate' first.")
        raise click.Abort()

    from domain_generator.core.archetype import load_archetype_for_vault

    schema = load_archetype_for_vault(domain_path)
    if not schema.has_standards:
        error(f"Standards are not available for {schema.display_name} vaults.")
        raise click.Abort()

    return domain_path


def _classify_level(rel_path: Path) -> str:
    """Classify a standards file by its cascade level."""
    parts = rel_path.parts
    if parts[0] == "STANDARDS.md":
        return "vault"
    if len(parts) >= 2 and parts[1] == "global":
        return "global"
    if len(parts) >= 2 and parts[1] == "overrides":
        return "override"
    return "other"
