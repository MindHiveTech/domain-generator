"""domain log command."""

from datetime import datetime
from pathlib import Path
from typing import Optional

import click

from domain_generator.core.archetype import load_archetype_for_vault
from domain_generator.core.versioning import is_v2_vault
from domain_generator.utils.console import error, info, success
from domain_generator.utils.paths import find_domain_root


@click.command("log")
@click.argument("message")
@click.option(
    "--category",
    "-c",
    default=None,
    help="Log entry category (archetype-specific; defaults to 'maintenance')",
)
def log_cmd(message: str, category: Optional[str]) -> None:
    """Append an entry to the vault log.

    Adds a timestamped entry to log.md with the given message
    and category. Available categories depend on the vault archetype.
    """
    domain_path = find_domain_root(".")
    if not domain_path:
        error("Not in a domain directory (domain.yaml not found)")
        raise click.Abort()

    if not is_v2_vault(domain_path):
        error("Log command requires a v2 vault. Run 'domain migrate' first.")
        raise click.Abort()

    schema = load_archetype_for_vault(domain_path)

    if not schema.has_log:
        error(f"Log is not available for {schema.display_name} vaults.")
        raise click.Abort()

    # Default category
    if category is None:
        category = "maintenance"

    # Validate category against archetype
    if schema.log_categories and category not in schema.log_categories:
        error(
            f"Invalid category '{category}' for {schema.display_name} vaults. "
            f"Valid: {', '.join(schema.log_categories)}"
        )
        raise click.Abort()

    log_path = domain_path / "log.md"

    # Create log.md if it doesn't exist
    if not log_path.exists():
        log_path.write_text(f"# Log - {domain_path.name}\n\nOperation log.\n")

    # Format entry
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    entry = f"\n## [{now}] {category} | {message}\n"

    # Append
    with open(log_path, "a") as f:
        f.write(entry)

    success(f"Logged: [{category}] {message}")
