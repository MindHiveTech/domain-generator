"""domain validate command."""

import sys

import click
from rich.table import Table

from domain_generator.core.versioning import detect_schema_version
from domain_generator.utils.console import console, error, info, success, warning
from domain_generator.utils.paths import (
    find_domain_root,
    get_domain_structure,
    get_vault_structure,
)


@click.command()
def validate() -> None:
    """Validate domain structure and configuration.

    Checks for required files, directories, and configuration validity.
    Auto-detects v1 or v2 format and applies the appropriate checks.
    """
    try:
        domain_path = find_domain_root(".")
        if not domain_path:
            error("Not in a domain directory (domain.yaml not found)")
            raise click.Abort()

        version = detect_schema_version(domain_path)

        if version == "2":
            _validate_v2(domain_path)
        else:
            _validate_v1(domain_path)

    except click.Abort:
        raise
    except Exception as e:
        error(f"Validation failed: {e}")
        raise click.Abort()


def _validate_v1(domain_path):
    """Validate a v1 domain."""
    from domain_generator.core.domain import Domain, DomainError

    try:
        domain = Domain(domain_path)
    except DomainError as e:
        error(f"Domain error: {e}")
        raise click.Abort()

    is_valid, issues = domain.validate()

    table = Table(title="Validation Results (v1 Domain)")
    table.add_column("Check", style="cyan")
    table.add_column("Status", style="green")

    structure = get_domain_structure(domain_path)

    # Required directories
    for d in ["docs", "content", "notes", "projects", ".domain"]:
        exists = structure.get(d, False)
        status = "OK" if exists else "MISSING"
        style = "green" if exists else "red"
        table.add_row(f"Directory: {d}", f"[{style}]{status}[/{style}]")

    # Required files
    for f in ["domain.yaml", "CLAUDE.md", ".gitignore"]:
        exists = structure.get(f, False)
        status = "OK" if exists else "MISSING"
        style = "green" if exists else "red"
        table.add_row(f"File: {f}", f"[{style}]{status}[/{style}]")

    # .gitignore content
    gitignore_path = domain_path / ".gitignore"
    if gitignore_path.exists():
        content = gitignore_path.read_text()
        has_pattern = "projects/*/" in content
        status = "OK" if has_pattern else "MISSING PATTERN"
        style = "green" if has_pattern else "red"
        table.add_row("Pattern: projects/*/", f"[{style}]{status}[/{style}]")

    # Config validity
    config = domain.config
    config_valid = config is not None
    status = "OK" if config_valid else "INVALID"
    style = "green" if config_valid else "red"
    table.add_row("Config: domain.yaml valid", f"[{style}]{status}[/{style}]")

    # Templates directory
    templates_exist = (domain_path / "docs" / "templates").exists()
    status = "OK" if templates_exist else "MISSING"
    style = "green" if templates_exist else "red"
    table.add_row("Directory: docs/templates", f"[{style}]{status}[/{style}]")

    console.print(table)

    if is_valid:
        success("Domain is valid!")
    else:
        warning("Domain validation issues found:")
        for issue in issues:
            error(f"  - {issue}")
        sys.exit(1)


def _validate_v2(domain_path):
    """Validate a v2 vault."""
    from domain_generator.core.domain import DomainError
    from domain_generator.core.vault import Vault

    try:
        vault = Vault(domain_path)
    except DomainError as e:
        error(f"Vault error: {e}")
        raise click.Abort()

    schema = vault.archetype
    is_valid, issues = vault.validate()

    table = Table(title=f"Validation Results (v2 {schema.display_name})")
    table.add_column("Check", style="cyan")
    table.add_column("Status", style="green")

    structure = get_vault_structure(domain_path, schema=schema)

    # Required directories (from archetype schema)
    for d in schema.dirs:
        key = f"dir:{d}"
        exists = structure.get(key, False)
        status = "OK" if exists else "MISSING"
        style = "green" if exists else "red"
        table.add_row(f"Directory: {d}/", f"[{style}]{status}[/{style}]")

    # Required files (from archetype schema)
    for f in schema.required_files:
        key = f"file:{f}"
        exists = structure.get(key, False)
        status = "OK" if exists else "MISSING"
        style = "green" if exists else "red"
        table.add_row(f"File: {f}", f"[{style}]{status}[/{style}]")

    # Projects CLAUDE.md (if archetype has projects/)
    if "projects" in schema.dirs:
        projects_claude = structure.get("file:projects/CLAUDE.md", False)
        status = "OK" if projects_claude else "MISSING"
        style = "green" if projects_claude else "red"
        table.add_row("File: projects/CLAUDE.md", f"[{style}]{status}[/{style}]")

    # .gitignore patterns (from archetype schema)
    gitignore_path = domain_path / ".gitignore"
    if gitignore_path.exists():
        content = gitignore_path.read_text()
        for pattern in schema.gitignore_patterns:
            has_it = pattern in content
            status = "OK" if has_it else "MISSING"
            style = "green" if has_it else "red"
            table.add_row(f"Pattern: {pattern}", f"[{style}]{status}[/{style}]")

    # Config validity
    config = vault.config
    config_ok = config is not None and config.schema_version == "2"
    status = "OK" if config_ok else "INVALID"
    style = "green" if config_ok else "red"
    table.add_row("Config: domain.yaml (v2)", f"[{style}]{status}[/{style}]")

    # Standards (only for archetypes with standards)
    if schema.has_standards:
        standards_global = domain_path / schema.standards_global_dir
        has_standards = standards_global.is_dir() and bool(list(standards_global.glob("*.md")))
        status = "OK" if has_standards else "MISSING"
        style = "green" if has_standards else "red"
        table.add_row(
            f"Standards: {schema.standards_global_dir}/*.md", f"[{style}]{status}[/{style}]"
        )

    # CLAUDE.md cascade (if archetype has projects/)
    if "projects" in schema.dirs:
        from domain_generator.core.claude_cascade import validate_claude_cascade

        cascade_ok, _ = validate_claude_cascade(domain_path)
        status = "OK" if cascade_ok else "INCOMPLETE"
        style = "green" if cascade_ok else "yellow"
        table.add_row("CLAUDE.md cascade", f"[{style}]{status}[/{style}]")

    console.print(table)

    advisory = vault.cascade_warnings()
    if advisory:
        warning(f"{len(advisory)} project(s) or group(s) without a CLAUDE.md (advisory):")
        for item in advisory[:10]:
            info(f"  - {item}")
        if len(advisory) > 10:
            info(f"  ... and {len(advisory) - 10} more")

    if is_valid:
        success("Vault is valid!")
    else:
        warning("Vault validation issues found:")
        for issue in issues:
            error(f"  - {issue}")
        sys.exit(1)
