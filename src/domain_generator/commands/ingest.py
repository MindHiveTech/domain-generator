"""domain ingest command."""

import shutil
from datetime import datetime
from pathlib import Path

import click

from domain_generator.core.archetype import load_archetype_for_vault
from domain_generator.core.versioning import is_v2_vault
from domain_generator.utils.console import error, info, success, warning
from domain_generator.utils.paths import ensure_dir, find_domain_root


@click.command()
@click.argument("source")
@click.option(
    "--type",
    "source_type",
    default=None,
    help="Type of source material (auto-detected from extension if not given)",
)
@click.option(
    "--create-wiki-page",
    is_flag=True,
    default=False,
    help="Create a placeholder wiki page for this source",
)
def ingest(source: str, source_type: str | None, create_wiki_page: bool) -> None:
    """Ingest a source file into the raw/ directory.

    Copies the file into the appropriate raw/<type>/ subdirectory
    and logs the action.

    The source type is auto-detected from the file extension unless
    --type is specified.
    """
    domain_path = find_domain_root(".")
    if not domain_path:
        error("Not in a domain directory (domain.yaml not found)")
        raise click.Abort()

    if not is_v2_vault(domain_path):
        error("Ingest command requires a v2 vault. Run 'domain migrate' first.")
        raise click.Abort()

    schema = load_archetype_for_vault(domain_path)

    if not schema.has_ingest:
        error(f"Ingest is not available for {schema.display_name} vaults.")
        raise click.Abort()

    source_path = Path(source).resolve()

    if not source_path.exists():
        error(f"Source file not found: {source}")
        raise click.Abort()

    if not source_path.is_file():
        error(f"Source is not a file: {source}")
        raise click.Abort()

    # Determine type
    if source_type is None:
        source_type = _detect_type(source_path, schema)
        info(f"Auto-detected type: {source_type}")
    elif source_type not in schema.ingest_valid_types:
        error(f"Invalid type '{source_type}'. Valid types: {', '.join(schema.ingest_valid_types)}")
        raise click.Abort()

    # Copy to ingest_dir/<type>/
    raw_dir = domain_path / schema.ingest_dir / source_type
    ensure_dir(raw_dir)

    dest = raw_dir / source_path.name
    if dest.exists():
        warning(f"File already exists in {schema.ingest_dir}/{source_type}/: {source_path.name}")
        warning("Overwriting existing file")

    shutil.copy2(str(source_path), str(dest))
    success(f"Ingested: {source_path.name} -> {schema.ingest_dir}/{source_type}/")

    # Log the action
    log_path = domain_path / "log.md"
    if log_path.exists():
        now = datetime.now().strftime("%Y-%m-%d %H:%M")
        entry = f"\n## [{now}] ingest | Ingested {source_path.name} to {schema.ingest_dir}/{source_type}/\n"  # noqa: E501
        with open(log_path, "a") as f:
            f.write(entry)

    # Create wiki placeholder if requested
    if create_wiki_page:
        if schema.has_wiki:
            _create_wiki_placeholder(domain_path, source_path, source_type, schema)
            # Auto-update index
            if schema.has_index:
                _auto_update_index(domain_path, schema)
        else:
            warning(f"Wiki not available for {schema.display_name} vaults. Skipping wiki page.")


def _detect_type(source_path: Path, schema) -> str:
    """Auto-detect source type from file extension."""
    ext = source_path.suffix.lower()
    return schema.ingest_extension_map.get(
        ext, schema.ingest_valid_types[0] if schema.ingest_valid_types else "articles"
    )


def _create_wiki_placeholder(
    domain_path: Path, source_path: Path, source_type: str, schema
) -> None:
    """Create a placeholder wiki page for an ingested source."""
    today = datetime.now().strftime("%Y-%m-%d")
    page_name = source_path.stem
    wiki_dir = domain_path / schema.index_scan_dir / "concepts"
    ensure_dir(wiki_dir)

    wiki_path = wiki_dir / f"{page_name}.md"
    if wiki_path.exists():
        info(f"Wiki page already exists: {wiki_path.relative_to(domain_path)}")
        return

    content = f"""---
title: "{page_name}"
tags: []
sources:
  - "[[{schema.ingest_dir}/{source_type}/{source_path.name}]]"
created: {today}
updated: {today}
tldr: ""
confidence: low
---

# {page_name}

_Summary of [[{schema.ingest_dir}/{source_type}/{source_path.name}]]._

> [!open-question]
> This page needs to be compiled from the source material.
"""
    wiki_path.write_text(content)
    info(f"Created wiki placeholder: {wiki_path.relative_to(domain_path)}")


def _auto_update_index(domain_path: Path, schema) -> None:
    """Auto-update index.md after creating a wiki page."""
    from domain_generator.commands.index_cmd import (
        _parse_existing_index,
        _scan_wiki_pages,
        _write_index,
    )

    scan_dir = domain_path / schema.index_scan_dir
    index_path = domain_path / schema.index_file

    if not scan_dir.is_dir() or not index_path.exists():
        return

    try:
        pages = _scan_wiki_pages(scan_dir, domain_path)
        existing = _parse_existing_index(index_path)
        new_pages = [p for p in pages if p["rel_path"] not in existing]
        if new_pages:
            _write_index(index_path, None, new_pages, domain_path.name)
            info(f"Index updated: {len(new_pages)} new page(s)")
    except Exception:
        pass  # Index update is best-effort
