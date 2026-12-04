"""domain migrate command."""

from pathlib import Path

import click

from domain_generator.core.migration import execute_migration, plan_migration
from domain_generator.core.versioning import detect_format
from domain_generator.utils.console import error, info, success, warning
from domain_generator.utils.paths import find_domain_root


@click.command()
@click.argument("path", default=".", required=False)
@click.option(
    "--dry-run",
    is_flag=True,
    default=False,
    help="Show what would be done without making changes",
)
@click.option(
    "--no-backup",
    is_flag=True,
    default=False,
    help="Skip creating backup manifest",
)
def migrate(path: str, dry_run: bool, no_backup: bool) -> None:
    """Migrate a v1 domain to v2 vault format.

    Detects the current format and upgrades the directory structure,
    configuration, and files to the v2 vault architecture.

    By default operates on the current directory. Pass a PATH to
    migrate a specific directory.
    """
    target = Path(path).resolve()

    # Try to find domain root if we're in a subdirectory
    if not (target / "domain.yaml").exists():
        found = find_domain_root(target)
        if found:
            target = found
            info(f"Found domain root: {target}")

    # Detect format
    fmt = detect_format(target)

    if fmt == "v2":
        success("Already a v2 vault. Nothing to migrate.")
        return

    if fmt == "unknown":
        error(
            "Not a recognized domain or vault. "
            "Use 'domain init' to create a new vault, or "
            "'domain convert' to convert an existing directory."
        )
        raise click.Abort()

    format_label = "v1 domain" if fmt == "v1" else "Obsidian vault"
    info(f"Detected: {format_label} at {target}")

    # Plan
    plan = plan_migration(target)

    if plan.warnings:
        for w in plan.warnings:
            warning(w)

    if plan.is_empty:
        success("Nothing to migrate.")
        return

    # Show plan summary
    summary = plan.summary()
    info(f"Migration plan: {len(plan.actions)} actions")
    for action_type, count in summary.items():
        info(f"  {action_type}: {count}")

    # Execute
    ok, messages = execute_migration(
        target,
        plan,
        dry_run=dry_run,
        backup=not no_backup,
    )

    for msg in messages:
        if msg.startswith("  [OK]"):
            info(msg)
        elif msg.startswith("  [FAIL]"):
            error(msg)
        else:
            info(msg)

    if ok:
        if dry_run:
            info("Re-run without --dry-run to apply changes.")
        else:
            success(f"Migration complete: {target}")
    else:
        error("Migration completed with errors.")
        raise click.Abort()
