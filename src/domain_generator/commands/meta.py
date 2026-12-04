"""domain meta command group - manage a meta domain's member domains."""

import sys
from pathlib import Path

import click
from rich.table import Table

from domain_generator.core.archetype import load_archetype_for_vault
from domain_generator.core.git_ops import git_lines, git_status, is_git_repo
from domain_generator.core.meta import (
    MOUNT_MODES,
    MetaError,
    Registry,
    add_member,
    build_atlas,
    check_isolation,
    load_registry,
    note_counts,
    refresh_member,
    retire_portal,
    save_registry,
    sync_mounts,
)
from domain_generator.core.vault_config import load_vault_config
from domain_generator.utils.console import console, error, info, success, warning
from domain_generator.utils.paths import find_domain_root


def _meta_root() -> Path:
    root = find_domain_root(".")
    if not root:
        error("Not in a domain directory (domain.yaml not found)")
        raise click.Abort()
    if load_archetype_for_vault(root).name != "meta":
        error("This command requires a meta domain (archetype: meta).")
        raise click.Abort()
    return root


def _load(root: Path) -> Registry:
    try:
        return load_registry(root)
    except MetaError as exc:
        error(str(exc))
        raise click.Abort()


def _sync(root: Path, registry: Registry) -> None:
    for action in sync_mounts(root, registry):
        info(action)
    written = build_atlas(root, registry)
    info(f"Atlas: {len(written)} page(s) written")


@click.group("meta")
def meta() -> None:
    """Manage the member domains of a meta domain.

    A meta domain mounts other, isolated domains under domains/ and links
    into them one-way. Members never link back.
    """


@meta.command("add")
@click.argument("path", type=click.Path(exists=True, file_okay=False))
@click.option("--slug", default=None, help="Mount name (default: directory name)")
@click.option("--group", default="", help="Context area or business this domain belongs to")
@click.option(
    "--mount",
    type=click.Choice(MOUNT_MODES),
    default="selective",
    show_default=True,
    help="selective: link each top-level entry except tooling and projects; "
    "root: one link to the whole domain; none: register only",
)
@click.option("--exclude", multiple=True, help="Extra top-level entry to leave unmounted")
@click.option(
    "--sealed",
    is_flag=True,
    help="Link-only member: its content must never be restated or copied here",
)
def meta_add(
    path: str, slug: str | None, group: str, mount: str, exclude: tuple[str, ...], sealed: bool
) -> None:
    """Register a directory as a member domain and mount it."""
    root = _meta_root()
    registry = _load(root)
    try:
        member = add_member(
            root, registry, path, slug=slug, group=group, mount=mount, exclude=list(exclude)
        )
        member.sealed = sealed
        save_registry(root, registry)
        _sync(root, registry)
    except MetaError as exc:
        error(str(exc))
        raise click.Abort()
    success(f"Added {member.slug} ({member.archetype}) from {member.path}")


@meta.command("remove")
@click.argument("slug")
@click.option("--note", default="", help="One line for the portal note, e.g. where it went")
def meta_remove(slug: str, note: str) -> None:
    """Unregister a member domain and remove its mount.

    The member domain itself is not touched. Its portal note is kept as a
    record, with its generated links replaced by a retirement notice.
    """
    root = _meta_root()
    registry = _load(root)
    if not registry.get(slug):
        error(f"No registered domain with slug {slug!r}")
        raise click.Abort()
    registry.domains = [m for m in registry.domains if m.slug != slug]
    save_registry(root, registry)
    try:
        _sync(root, registry)
    except MetaError as exc:
        error(str(exc))
        raise click.Abort()
    retire_portal(root, slug, note)
    success(f"Removed {slug}; atlas/{slug}.md was kept and marked as retired")


@meta.command("sync")
@click.option("--no-refresh", is_flag=True, help="Do not re-read member domain.yaml files")
def meta_sync(no_refresh: bool) -> None:
    """Rebuild mounts and regenerate the atlas from domains.yaml."""
    root = _meta_root()
    registry = _load(root)
    if not no_refresh:
        for member in registry.domains:
            refresh_member(root, member)
        save_registry(root, registry)
    try:
        _sync(root, registry)
    except MetaError as exc:
        error(str(exc))
        raise click.Abort()
    success(f"Synced {len(registry.domains)} domain(s)")


@meta.command("status")
def meta_status() -> None:
    """Show every member domain: archetype, mount, git state and note count."""
    root = _meta_root()
    registry = _load(root)
    if not registry.domains:
        info("No member domains registered. Use 'domain meta add <path>'.")
        return

    table = Table(title="Member Domains")
    for column, style in (
        ("Group", "blue"),
        ("Slug", "cyan"),
        ("Archetype", "white"),
        ("Mount", "white"),
        ("Notes", "green"),
        ("Branch", "yellow"),
        ("Git", "magenta"),
    ):
        table.add_column(column, style=style)

    for member in sorted(registry.domains, key=lambda m: (m.group, m.slug)):
        target = member.resolve(root)
        if not target.is_dir():
            table.add_row(member.group, member.slug, member.archetype, "-", "-", "-", "MISSING")
            continue
        notes = sum(note_counts(member, target).values())
        branch, state = "-", "not a git repo"
        if (target / ".git").exists() and is_git_repo(target):
            status = git_status(target)
            branch = str(status.get("branch", "-"))
            parts = []
            if status.get("ahead"):
                parts.append(f"{status['ahead']} ahead")
            if status.get("behind"):
                parts.append(f"{status['behind']} behind")
            if not status.get("is_clean", True):
                parts.append("uncommitted changes")
            state = ", ".join(parts) or "clean"
        table.add_row(
            member.group or "-",
            member.slug,
            member.archetype,
            member.mount,
            str(notes),
            branch,
            state,
        )
    console.print(table)


@meta.command("check")
@click.option("--strict", is_flag=True, help="Treat warnings as errors")
def meta_check(strict: bool) -> None:
    """Enforce the one-way contract between this vault and its members.

    Fails when a member links back here, when member content is tracked by
    this repository, or when a registered member or mount is missing. Warns
    about broken links into members and notes copied out of them.
    """
    root = _meta_root()
    registry = _load(root)
    config = load_vault_config(root / "domain.yaml")

    tracked: list[str] = []
    if (root / ".git").exists() and is_git_repo(root):
        tracked = git_lines(root, "ls-files", "--", registry.mount_dir)

    findings = check_isolation(
        root, registry, meta_name=config.name if config else "", tracked_files=tracked
    )
    if not findings:
        success(f"Isolation holds across {len(registry.domains)} domain(s)")
        return

    table = Table(title="Isolation Findings")
    for column in ("Level", "Check", "Domain", "Where", "Detail"):
        table.add_column(column)
    for finding in findings:
        colour = "red" if finding.level == "error" else "yellow"
        table.add_row(
            f"[{colour}]{finding.level}[/{colour}]",
            finding.code,
            finding.domain,
            finding.location,
            finding.message,
        )
    console.print(table)

    errors = sum(1 for f in findings if f.level == "error")
    warnings = len(findings) - errors
    warning(f"{errors} error(s), {warnings} warning(s)")
    if errors or (strict and warnings):
        sys.exit(1)
