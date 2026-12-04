"""domain lint command — wiki quality checks."""

import os
import re
from datetime import datetime, timedelta
from pathlib import Path

import click
from rich.table import Table

from domain_generator.core.archetype import load_archetype_for_vault
from domain_generator.core.frontmatter import extract_frontmatter, update_frontmatter
from domain_generator.core.versioning import is_v2_vault
from domain_generator.utils.console import console, error, info, success, warning
from domain_generator.utils.paths import find_domain_root


@click.command("lint")
@click.option(
    "--fix", is_flag=True, default=False, help="Auto-fix missing date fields from file mtime"
)
@click.option("--stale-days", default=90, type=int, help="Days before a page is considered stale")
def lint(fix: bool, stale_days: int) -> None:
    """Check wiki pages for quality issues.

    Scans wiki/ for missing frontmatter, empty summaries, orphan pages,
    unsourced content, and stale pages.

    Use --fix to auto-populate missing created/updated dates from file
    modification time.
    """
    domain_path = find_domain_root(".")
    if not domain_path:
        error("Not in a domain directory (domain.yaml not found)")
        raise click.Abort()

    if not is_v2_vault(domain_path):
        error("Lint requires a v2 vault. Run 'domain migrate' first.")
        raise click.Abort()

    schema = load_archetype_for_vault(domain_path)

    if not schema.has_wiki:
        error(f"Lint is not available for {schema.display_name} vaults.")
        raise click.Abort()

    wiki_dir = domain_path / schema.index_scan_dir
    if not wiki_dir.is_dir():
        error(f"{schema.index_scan_dir}/ directory not found")
        raise click.Abort()

    # Load required frontmatter fields from vault config
    from domain_generator.core.vault_config import load_vault_config

    vault_config = load_vault_config(domain_path / "domain.yaml")
    required_fields = ["title", "tags", "created", "updated", "tldr"]
    if vault_config and vault_config.frontmatter_standard:
        required_fields = vault_config.frontmatter_standard.required_fields

    # Scan wiki pages
    pages = _scan_pages(wiki_dir)
    if not pages:
        info("No wiki pages found")
        return

    # Build wikilink graph for orphan detection
    link_targets: set[str] = set()
    for page in pages:
        if page["content"]:
            for match in re.finditer(r"\[\[([^\]|]+)", page["content"]):
                link_targets.add(match.group(1))

    # Run checks
    issues: list[dict] = []
    fixed = 0

    for page in pages:
        fm = page["frontmatter"]
        rel = page["rel_path"]

        # Check required frontmatter fields
        if fm is None:
            issues.append(
                {"type": "missing-frontmatter", "file": rel, "desc": "No YAML frontmatter"}
            )
        else:
            for field in required_fields:
                if field not in fm or fm[field] is None:
                    issues.append(
                        {"type": "missing-field", "file": rel, "desc": f"Missing: {field}"}
                    )

            # Empty tldr
            if "tldr" in fm and (fm["tldr"] == "" or fm["tldr"] is None):
                issues.append({"type": "empty-tldr", "file": rel, "desc": "Empty tldr"})

            # Unsourced
            sources = fm.get("sources")
            if not sources or (isinstance(sources, list) and len(sources) == 0):
                issues.append({"type": "unsourced", "file": rel, "desc": "No sources listed"})

            # Stale check
            updated = fm.get("updated")
            if updated:
                try:
                    updated_date = datetime.strptime(str(updated), "%Y-%m-%d")
                    if datetime.now() - updated_date > timedelta(days=stale_days):
                        days_old = (datetime.now() - updated_date).days
                        issues.append(
                            {
                                "type": "stale",
                                "file": rel,
                                "desc": f"Last updated {days_old} days ago",
                            }
                        )
                except ValueError:
                    pass

            # Auto-fix dates
            if fix and fm is not None:
                updates = {}
                mtime = datetime.fromtimestamp(os.path.getmtime(page["path"]))
                mtime_str = mtime.strftime("%Y-%m-%d")
                if "created" not in fm or not fm["created"]:
                    updates["created"] = mtime_str
                if "updated" not in fm or not fm["updated"]:
                    updates["updated"] = mtime_str
                if updates:
                    new_content = update_frontmatter(page["content"], updates)
                    page["path"].write_text(new_content)
                    fixed += 1

        # Orphan check — is this page linked from any other page?
        page_stem = page["path"].stem
        page_rel_no_ext = rel.rsplit(".", 1)[0] if "." in rel else rel
        is_linked = any(page_stem in target or page_rel_no_ext in target for target in link_targets)
        if not is_linked and len(pages) > 1:
            issues.append({"type": "orphan", "file": rel, "desc": "No inbound wikilinks"})

    # Display results
    if not issues:
        success(f"All {len(pages)} wiki page(s) pass lint checks")
        return

    table = Table(title="Lint Issues")
    table.add_column("Type", style="yellow")
    table.add_column("File", style="cyan")
    table.add_column("Description", style="white")

    for issue in issues:
        table.add_row(issue["type"], issue["file"], issue["desc"])

    console.print(table)

    type_counts: dict[str, int] = {}
    for issue in issues:
        type_counts[issue["type"]] = type_counts.get(issue["type"], 0) + 1

    summary_parts = [f"{count} {itype}" for itype, count in sorted(type_counts.items())]
    warning(f"Found {len(issues)} issue(s): {', '.join(summary_parts)}")

    if fixed > 0:
        info(f"Auto-fixed dates in {fixed} file(s)")


def _scan_pages(wiki_dir: Path) -> list[dict]:
    """Scan wiki directory for .md files."""
    pages = []
    vault_root = wiki_dir.parent  # wiki/ is one level under vault root

    for md_file in sorted(wiki_dir.rglob("*.md")):
        if md_file.name.startswith(".") or md_file.name == ".gitkeep":
            continue

        content = md_file.read_text()
        fm = extract_frontmatter(content)

        pages.append(
            {
                "path": md_file,
                "rel_path": str(md_file.relative_to(vault_root)),
                "content": content,
                "frontmatter": fm,
            }
        )

    return pages
