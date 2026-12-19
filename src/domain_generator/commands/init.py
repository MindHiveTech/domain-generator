"""domain init command."""

import os
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Optional

import click

from domain_generator.core.archetype import get_archetype, list_archetypes
from domain_generator.core.scaffold import scaffold_workspace
from domain_generator.templates import get_template_path
from domain_generator.utils.console import error, info, success


def _available_archetypes() -> list[str]:
    return [a.name for a in list_archetypes()]


@click.command()
@click.argument("name")
@click.option(
    "--description",
    default="",
    help="Domain description",
)
@click.option(
    "--author",
    default="",
    help="Author name",
)
@click.option(
    "--author-email",
    default="",
    help="Author email",
)
@click.option(
    "--organization",
    default="",
    help="Organization name",
)
@click.option(
    "--archetype",
    default="kb",
    help="Vault archetype (e.g., kb, crm). Use 'domain init --help' to see available types.",
)
@click.option(
    "--template",
    default=None,
    help="Path to custom cookiecutter template (overrides --archetype)",
)
@click.option(
    "--legacy",
    is_flag=True,
    default=False,
    help="Create a v1 (legacy) domain instead of v2 vault",
)
@click.option(
    "--wiki/--no-wiki",
    default=True,
    show_default=True,
    help="With --legacy: add a Markdown wiki and source collection.",
)
@click.option(
    "--into-existing",
    is_flag=True,
    default=False,
    help="Scaffold into an existing directory, keeping every file already there",
)
@click.option(
    "--personal/--no-personal",
    default=False,
    help="Meta archetype: add self/ and programs/ for a personal operating vault",
)
@click.option(
    "--area",
    "areas",
    multiple=True,
    help="Meta archetype: subject area to create a wiki hub for (repeatable)",
)
@click.option(
    "--mount",
    "mounts",
    multiple=True,
    type=click.Path(exists=True, file_okay=False),
    help="Meta archetype: member domain to register and mount (repeatable)",
)
@click.option(
    "--members",
    "members_mode",
    type=click.Choice(["linked", "embedded"]),
    default=None,
    help="Meta archetype: 'linked' mounts separate vaults, one repository each "
    "(default); 'embedded' keeps every member as a folder in this one repository",
)
@click.option(
    "--members-dir",
    default=None,
    help="Meta archetype: folder that holds the members (default: domains)",
)
@click.option(
    "--no-git",
    is_flag=True,
    default=False,
    help="Skip git initialization",
)
def init(
    name: str,
    description: str,
    author: str,
    author_email: str,
    organization: str,
    archetype: str,
    template: Optional[str],
    legacy: bool,
    wiki: bool,
    into_existing: bool,
    personal: bool,
    areas: tuple[str, ...],
    mounts: tuple[str, ...],
    members_mode: Optional[str],
    members_dir: Optional[str],
    no_git: bool,
) -> None:
    """Initialize a new domain.

    Creates a new domain directory with the specified name and structure.
    By default creates a v2 Knowledge Base vault.

    \b
    Available archetypes:
        kb   - Knowledge Base (default): raw/, wiki/, content/, specs/, standards/
        crm  - CRM: pipeline/, contacts/, interactions/, playbooks/
        meta - Meta Domain: domains/ (mounts of other vaults), atlas/, wiki/, syntheses/

    A meta domain normally links separate vaults, each its own repository.
    For one repository that holds everything, embed the members instead:

    \b
        domain init hub --archetype meta --members embedded --members-dir clients
        cd hub && domain meta new acme     # clients/acme/ with the standard layout

    Use --legacy for the old v1 format.
    """
    # Generate slug from name
    slug = name.lower().replace(" ", "-").replace("_", "-")
    domain_path = Path.cwd() / slug

    if domain_path.exists() and not into_existing:
        error(f"Directory already exists: {domain_path}")
        raise click.Abort()

    # Validate archetype
    if not legacy and template is None:
        try:
            schema = get_archetype(archetype)
        except KeyError:
            available = ", ".join(_available_archetypes())
            error(f"Unknown archetype: {archetype}. Available: {available}")
            raise click.Abort()
    else:
        schema = None

    try:
        from cookiecutter.main import cookiecutter as run_cookiecutter
    except ImportError:
        error("cookiecutter is required but not installed. Run: pip install cookiecutter")
        raise click.Abort()

    # Determine template path
    if template is not None:
        template_path = template
    elif legacy:
        template_path = str(get_template_path("domain-legacy"))
    else:
        template_path = str(get_template_path(archetype))

    # Build context
    today = datetime.now().strftime("%Y-%m-%d")
    default_desc = f"A {schema.display_name.lower()} vault" if schema else "A domain"
    extra_context = {
        "domain_name": name,
        "domain_slug": slug,
        "description": description or default_desc,
        "author_name": author or "",
        "author_email": author_email or "",
        "organization": organization or "",
        "github_org": "",
        "github_repo": slug,
        "include_obsidian_config": "yes",
        "include_github_workflows": "no",
        "license": "none",
    }
    if schema is not None and schema.name == "meta":
        from domain_generator.core.meta import DEFAULT_MOUNT_DIR, valid_members_dir

        members_dir = members_dir or DEFAULT_MOUNT_DIR
        members_mode = members_mode or "linked"
        reserved = (set(schema.dirs) - {DEFAULT_MOUNT_DIR}) | {"self", "programs"}
        if not valid_members_dir(members_dir) or members_dir in reserved:
            error(
                f"--members-dir must be a single folder name the layout does not use: {members_dir}"
            )
            raise click.Abort()
        if mounts and members_mode == "embedded":
            error(
                "--mount links an outside vault; with --members embedded, create members "
                "with 'domain meta new' or copy one in with 'domain meta add --import'"
            )
            raise click.Abort()
        extra_context["include_personal"] = "yes" if personal else "no"
        extra_context["members_mode"] = members_mode
        extra_context["members_dir"] = members_dir
    elif personal or areas or mounts or members_mode or members_dir:
        error("--personal, --area, --mount, --members and --members-dir require --archetype meta")
        raise click.Abort()

    try:
        label = "domain" if legacy else f"{schema.display_name} vault" if schema else "vault"
        info(f"Creating {label}: {slug}")

        result = run_cookiecutter(
            template_path,
            no_input=True,
            extra_context=extra_context,
            output_dir=str(Path.cwd()),
            overwrite_if_exists=into_existing,
            skip_if_file_exists=into_existing,
        )

        result_path = Path(result)

        if legacy:
            scaffold_workspace(result_path, wiki=wiki)

        # Fix the creation date placeholder
        _fix_dates(result_path, today)

        if schema is not None and schema.name == "meta":
            _finish_meta(result_path, list(areas), [str(Path(m).resolve()) for m in mounts])

        # Initialize git
        if not no_git:
            _git_init(result_path)

        success(f"{label.title()} initialized: {result_path}")
        if author:
            info(f"Author: {author}")
        if organization:
            info(f"Organization: {organization}")
        if schema and schema.name != "kb":
            info(f"Archetype: {schema.display_name}")
        if schema and schema.name == "meta" and members_mode == "embedded":
            info(f"Members: embedded in {members_dir}/ (single repository)")
            info("Create one with: domain meta new <name>")

    except Exception as e:
        error(f"Failed to initialize: {e}")
        raise click.Abort()


def _finish_meta(path: Path, areas: list[str], mounts: list[str]) -> None:
    """Create area hubs, register and mount members, and build the atlas."""
    from domain_generator.core.meta import (
        add_member,
        build_atlas,
        create_area_hubs,
        load_registry,
        record_areas,
        save_registry,
        sync_mounts,
    )

    if areas:
        create_area_hubs(path, areas)
        record_areas(path, areas)
    registry = load_registry(path)
    for mount in mounts:
        member = add_member(path, registry, mount)
        info(f"Registered member domain: {member.slug}")
    save_registry(path, registry)
    sync_mounts(path, registry)
    build_atlas(path, registry)


def _fix_dates(path: Path, date_str: str) -> None:
    """Replace YYYY-MM-DD placeholders with actual date in domain.yaml."""
    config_path = path / "domain.yaml"
    if config_path.exists():
        content = config_path.read_text()
        content = content.replace('"YYYY-MM-DD"', f'"{date_str}"')
        content = content.replace("'YYYY-MM-DD'", f'"{date_str}"')
        content = content.replace("YYYY-MM-DD", date_str)
        config_path.write_text(content)

    # Also fix log.md if it has a date placeholder
    log_path = path / "log.md"
    if log_path.exists():
        content = log_path.read_text()
        content = content.replace("YYYY-MM-DD", date_str)
        log_path.write_text(content)


def _git_init(path: Path) -> None:
    """Initialize git repo and make initial commit."""
    try:
        subprocess.run(["git", "init"], cwd=path, check=True, capture_output=True)
        subprocess.run(["git", "add", "."], cwd=path, check=True, capture_output=True)
        subprocess.run(
            ["git", "commit", "-m", "Initial vault scaffold"],
            cwd=path,
            check=True,
            capture_output=True,
            env={
                **os.environ,
                "GIT_AUTHOR_NAME": "domain-generator",
                "GIT_AUTHOR_EMAIL": "noreply@domain-generator",
                "GIT_COMMITTER_NAME": "domain-generator",
                "GIT_COMMITTER_EMAIL": "noreply@domain-generator",
            },
        )
        info("Initialized git repository with initial commit")
    except (subprocess.CalledProcessError, FileNotFoundError):
        info("Git initialization skipped (git not available or failed)")
