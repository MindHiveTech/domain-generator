"""domain meta command group - manage a meta domain's member domains."""

import sys
from datetime import date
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
    embedded_candidates,
    import_member,
    load_registry,
    note_counts,
    prepare_embedded_member,
    refresh_member,
    retire_portal,
    save_registry,
    slugify,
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

    A meta domain links into its members one-way; members never link back.
    With linked members (the default) each member is a separate vault and
    repository, mounted under domains/. With embedded members
    (domain init --members embedded) each member is a folder in this one
    repository, created with 'domain meta new'.
    """


@meta.command("new")
@click.argument("name")
@click.option(
    "--archetype",
    type=click.Choice(["kb", "crm"]),
    default="kb",
    show_default=True,
    help="Layout of the new member",
)
@click.option("--group", default="", help="Context area or business this domain belongs to")
@click.option("--description", default="", help="Member description")
@click.option(
    "--sealed",
    is_flag=True,
    help="Link-only member: its content must never be restated or copied elsewhere",
)
def meta_new(name: str, archetype: str, group: str, description: str, sealed: bool) -> None:
    """Create a member inside this meta domain (embedded members only).

    The member gets the standard vault layout and its own domain.yaml in
    <members-dir>/<name>/. It is tracked by this repository: no repository
    of its own is created.
    """
    from cookiecutter.main import cookiecutter as run_cookiecutter

    from domain_generator.commands.init import _fix_dates
    from domain_generator.core.archetype import get_archetype
    from domain_generator.templates import get_template_path

    root = _meta_root()
    registry = _load(root)
    if not registry.embedded:
        error(
            "This meta domain links separate vaults. Create the vault with 'domain init', "
            "then register it with 'domain meta add <path>'."
        )
        raise click.Abort()
    slug = slugify(name)
    members_root = root / registry.mount_dir
    if (members_root / slug).exists() or registry.get(slug):
        error(f"{registry.mount_dir}/{slug} already exists")
        raise click.Abort()

    config = load_vault_config(root / "domain.yaml")
    schema = get_archetype(archetype)
    members_root.mkdir(parents=True, exist_ok=True)
    try:
        result = Path(
            run_cookiecutter(
                str(get_template_path(archetype)),
                no_input=True,
                extra_context={
                    "domain_name": name,
                    "domain_slug": slug,
                    "description": description or f"A {schema.display_name.lower()} vault",
                    "author_name": config.author.name if config else "",
                    "author_email": config.author.email if config else "",
                    "organization": config.organization if config else "",
                    "github_org": "",
                    "github_repo": slug,
                    "include_obsidian_config": "yes",
                    "include_github_workflows": "no",
                    "license": "none",
                },
                output_dir=str(members_root),
            )
        )
        _fix_dates(result, date.today().isoformat())
        prepare_embedded_member(result)
        member = add_member(root, registry, result, group=group)
        member.sealed = sealed
        save_registry(root, registry)
        _sync(root, registry)
    except MetaError as exc:
        error(str(exc))
        raise click.Abort()
    success(f"Created {member.path} ({member.archetype})")
    info(f"Work on it from inside: cd {member.path}")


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
@click.option(
    "--import",
    "do_import",
    is_flag=True,
    help="Embedded members: copy an outside vault into the members folder "
    "(without its .git or nested repositories) and register the copy",
)
def meta_add(
    path: str,
    slug: str | None,
    group: str,
    mount: str,
    exclude: tuple[str, ...],
    sealed: bool,
    do_import: bool,
) -> None:
    """Register a directory as a member domain and mount it.

    With embedded members, PATH is a folder already in the members folder,
    or an outside vault to copy in with --import. The original is not touched.
    """
    root = _meta_root()
    registry = _load(root)
    try:
        if do_import:
            copied, skipped = import_member(root, registry, path, slug=slug)
            prepare_embedded_member(copied)
            for repo in skipped:
                warning(f"Not copied (a repository of its own): {repo}")
            path, slug = str(copied), None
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
    if registry.embedded and (root / registry.mount_dir / slug).is_dir():
        info(f"{registry.mount_dir}/{slug}/ was left in place; delete or move it yourself")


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
        branch, state = "-", "in this repository" if registry.embedded else "not a git repo"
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
    ignored: set[str] | None = None
    if (root / ".git").exists() and is_git_repo(root):
        tracked = git_lines(root, "ls-files", "--", registry.mount_dir)
        if registry.embedded:
            candidates = embedded_candidates(root, registry)
            ignored = set()
            if candidates:
                ignored = set(git_lines(root, "check-ignore", "--", *candidates))

    findings = check_isolation(
        root,
        registry,
        meta_name=config.name if config else "",
        tracked_files=tracked,
        ignored_paths=ignored,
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
