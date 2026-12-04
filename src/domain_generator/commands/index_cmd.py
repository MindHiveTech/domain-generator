"""domain index command."""

from datetime import datetime
from pathlib import Path

import click
import yaml

from domain_generator.core.archetype import load_archetype_for_vault
from domain_generator.core.versioning import is_v2_vault
from domain_generator.utils.console import error, info, success, warning
from domain_generator.utils.paths import find_domain_root


@click.command("index")
@click.option(
    "--rebuild",
    is_flag=True,
    default=False,
    help="Regenerate index.md from scratch (default: only add new pages)",
)
def index_cmd(rebuild: bool) -> None:
    """Rebuild the content index from page frontmatter.

    Scans the index directory for all .md files, reads their YAML
    frontmatter, and writes a catalog to the index file at the vault root.

    By default only adds pages not already in the index.
    Use --rebuild to regenerate from scratch.
    """
    domain_path = find_domain_root(".")
    if not domain_path:
        error("Not in a domain directory (domain.yaml not found)")
        raise click.Abort()

    if not is_v2_vault(domain_path):
        error("Index command requires a v2 vault. Run 'domain migrate' first.")
        raise click.Abort()

    schema = load_archetype_for_vault(domain_path)

    if not schema.has_index:
        error(f"Index is not available for {schema.display_name} vaults.")
        raise click.Abort()

    scan_dir = domain_path / schema.index_scan_dir
    index_path = domain_path / schema.index_file

    if not scan_dir.is_dir():
        error(f"{schema.index_scan_dir}/ directory not found")
        raise click.Abort()

    # Scan wiki pages
    pages = _scan_wiki_pages(scan_dir, domain_path)

    if not pages and not rebuild:
        info("No wiki pages found")
        return

    # Read existing index if not rebuilding
    existing_entries: set[str] = set()
    if not rebuild and index_path.exists():
        existing_entries = _parse_existing_index(index_path)

    # Determine new pages
    if rebuild:
        new_pages = pages
    else:
        new_pages = [p for p in pages if p["rel_path"] not in existing_entries]

    if not new_pages and not rebuild:
        info("Index is up to date (no new pages)")
        return

    # Write index
    _write_index(index_path, pages if rebuild else None, new_pages if not rebuild else None, domain_path.name)

    if rebuild:
        success(f"Index rebuilt: {len(pages)} page(s)")
    else:
        success(f"Index updated: {len(new_pages)} new page(s) added")


def _scan_wiki_pages(wiki_dir: Path, vault_root: Path) -> list[dict]:
    """Scan wiki/ for .md files and extract frontmatter."""
    pages = []

    for md_file in sorted(wiki_dir.rglob("*.md")):
        if md_file.name == ".gitkeep":
            continue

        page = {
            "rel_path": str(md_file.relative_to(vault_root)),
            "section": md_file.parent.name,
            "filename": md_file.stem,
            "title": md_file.stem,
            "tldr": "",
            "tags": [],
        }

        # Try to read frontmatter
        try:
            content = md_file.read_text()
            frontmatter = _extract_frontmatter(content)
            if frontmatter:
                page["title"] = frontmatter.get("title", page["title"])
                page["tldr"] = frontmatter.get("tldr", "")
                page["tags"] = frontmatter.get("tags", [])
        except Exception as exc:
            import logging
            logging.getLogger(__name__).warning(
                "Failed to read frontmatter from %s: %s", md_file, exc
            )

        pages.append(page)

    return pages


def _extract_frontmatter(content: str) -> dict | None:
    """Extract YAML frontmatter from markdown content."""
    from domain_generator.core.frontmatter import extract_frontmatter
    return extract_frontmatter(content)


def _parse_existing_index(index_path: Path) -> set[str]:
    """Parse existing index.md to find already-indexed pages."""
    import re

    content = index_path.read_text()
    entries: set[str] = set()

    # Match [[path/to/file.md|...]] wikilinks
    for match in re.finditer(r"\[\[([^\]|]+\.md)", content):
        entries.add(match.group(1))

    # Match bare paths in list items (e.g., "- wiki/concepts/foo.md")
    for match in re.finditer(r"[\s(](\w+/\S+\.md)", content):
        entries.add(match.group(1))

    return entries


def _write_index(
    index_path: Path,
    all_pages: list[dict] | None,
    new_pages: list[dict] | None,
    vault_name: str,
) -> None:
    """Write or update index.md."""
    if all_pages is not None:
        # Full rebuild
        lines = [
            f"# Index - {vault_name}\n",
            "",
            f"Content catalog. Last rebuilt: {datetime.now().strftime('%Y-%m-%d')}.",
            "",
        ]

        # Group by section
        sections: dict[str, list[dict]] = {}
        for page in all_pages:
            section = page["section"]
            sections.setdefault(section, []).append(page)

        for section in sorted(sections.keys()):
            lines.append(f"## {section.title()}")
            lines.append("")
            for page in sections[section]:
                entry = f"- [[{page['rel_path']}|{page['title']}]]"
                if page["tldr"]:
                    entry += f" -- {page['tldr']}"
                lines.append(entry)
            lines.append("")

        index_path.write_text("\n".join(lines))

    elif new_pages is not None:
        # Append new pages
        with open(index_path, "a") as f:
            f.write(f"\n## Added {datetime.now().strftime('%Y-%m-%d')}\n\n")
            for page in new_pages:
                entry = f"- [[{page['rel_path']}|{page['title']}]]"
                if page["tldr"]:
                    entry += f" -- {page['tldr']}"
                f.write(entry + "\n")
