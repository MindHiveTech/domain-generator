"""domain import-all command."""

from pathlib import Path
from typing import Optional

import click

from domain_generator.core.claude_cascade import generate_project_claude_md
from domain_generator.core.domain import Domain, DomainError
from domain_generator.core.git_ops import is_git_repo
from domain_generator.core.versioning import is_v2_vault
from domain_generator.utils.console import error, info, success, warning
from domain_generator.utils.paths import find_domain_root


@click.command()
@click.argument("directory")
@click.option(
    "--group",
    default=None,
    help="Import all repos into this group",
)
@click.option(
    "--symlink/--copy",
    default=True,
    help="Symlink (default) or copy repos into the vault",
)
@click.option(
    "--dry-run",
    is_flag=True,
    default=False,
    help="Show what would be imported without doing it",
)
def import_all(directory: str, group: Optional[str], symlink: bool, dry_run: bool) -> None:
    """Bulk import all git repos found in a directory.

    Scans DIRECTORY for subdirectories containing .git and imports
    each one into the vault's projects/ directory.

    By default creates symlinks. Use --copy to copy repos instead.

    Examples:
        domain import-all ~/src/my-org
        domain import-all ~/src/my-org --group edge-ai
        domain import-all ~/src/my-org --dry-run
        domain import-all ~/src/my-org --copy
    """
    domain_path = find_domain_root(".")
    if not domain_path:
        error("Not in a domain directory (domain.yaml not found)")
        raise click.Abort()

    source_dir = Path(directory).resolve()
    if not source_dir.is_dir():
        error(f"Directory not found: {directory}")
        raise click.Abort()

    is_v2 = is_v2_vault(domain_path)

    # Determine target directory
    projects_dir = domain_path / "projects"
    # Also check for Projects/ (capital P)
    if not projects_dir.exists():
        projects_dir_alt = domain_path / "Projects"
        if projects_dir_alt.exists():
            projects_dir = projects_dir_alt

    if group:
        if not is_v2:
            warning("Project groups require a v2 vault. Ignoring --group.")
            group = None
        else:
            target_dir = projects_dir / group
            if not target_dir.exists():
                error(f"Group does not exist: {group}")
                info(f"Create it first: domain add-group {group}")
                raise click.Abort()
    else:
        target_dir = projects_dir if not group else projects_dir / group

    if group:
        target_dir = projects_dir / group
    else:
        target_dir = projects_dir

    # Scan for git repos (non-recursive — only immediate children)
    repos = _find_repos(source_dir)

    if not repos:
        info(f"No git repositories found in {source_dir}")
        return

    info(f"Found {len(repos)} git repo(s) in {source_dir}")

    if dry_run:
        info("DRY RUN - no changes will be made:")
        for repo_path in repos:
            dest = target_dir / repo_path.name
            status = "SKIP (exists)" if dest.exists() else "IMPORT"
            mode = "symlink" if symlink else "copy"
            info(f"  [{status}] {repo_path.name} ({mode})")
        return

    # Import each repo
    imported = 0
    skipped = 0

    for repo_path in repos:
        dest = target_dir / repo_path.name

        if dest.exists():
            warning(f"Skipping {repo_path.name}: already exists in projects/")
            skipped += 1
            continue

        try:
            if symlink:
                dest.symlink_to(repo_path)
                info(f"Symlinked: {repo_path.name}")
            else:
                import shutil
                shutil.copytree(str(repo_path), str(dest))
                info(f"Copied: {repo_path.name}")

            # Add CLAUDE.md for v2 vaults
            if is_v2:
                claude_md = dest / "CLAUDE.md"
                if not claude_md.exists():
                    content = generate_project_claude_md(repo_path.name)
                    claude_md.write_text(content)

            imported += 1

        except Exception as e:
            error(f"Failed to import {repo_path.name}: {e}")

    # Summary
    parts = [f"{imported} imported"]
    if skipped:
        parts.append(f"{skipped} skipped")
    success(f"Import complete: {', '.join(parts)}")
    if group:
        info(f"Group: {group}")


def _find_repos(directory: Path) -> list[Path]:
    """Find all git repos that are immediate children of directory."""
    repos = []
    for item in sorted(directory.iterdir()):
        if not item.is_dir():
            continue
        if item.name.startswith("."):
            continue
        if is_git_repo(item):
            repos.append(item)
    return repos
