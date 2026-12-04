"""domain convert command."""

from pathlib import Path

import click

from domain_generator.core.config import create_default_config, save_config
from domain_generator.core.archetype import load_archetype_for_vault
from domain_generator.core.scaffold import scaffold_workspace
from domain_generator.core.vault_config import create_default_vault_config, save_vault_config
from domain_generator.core.versioning import detect_format
from domain_generator.utils.console import error, info, success
from domain_generator.utils.paths import (
    VAULT_DIRS,
    VAULT_SUBDIRS,
    ensure_dir,
    is_obsidian_vault,
)


@click.command()
@click.argument("path", default=".", required=False)
@click.option(
    "--legacy",
    is_flag=True,
    default=False,
    help="Convert to v1 domain format instead of v2 vault",
)
@click.option(
    "--wiki/--no-wiki",
    default=True,
    show_default=True,
    help="For v1 domains: add a Markdown wiki and source collection.",
)
def convert(path: str, legacy: bool, wiki: bool) -> None:
    """Convert existing directory to a domain.

    Converts an empty directory, Obsidian vault, or other directory
    into a valid domain. By default creates v2 vault structure.
    Use --legacy for v1 format.

    Conversion is additive and repeatable: an existing v1 domain or v2
    vault has its missing structure repaired without replacing files.
    For a v1 domain, 'domain migrate' upgrades it to v2.
    """
    domain_path = Path(path).resolve()

    if not domain_path.exists():
        error(f"Path does not exist: {domain_path}")
        raise click.Abort()

    if not domain_path.is_dir():
        error(f"Path is not a directory: {domain_path}")
        raise click.Abort()

    fmt = detect_format(domain_path)

    if fmt == "v2":
        _repair_v2(domain_path)
        return

    if fmt == "v1" or legacy:
        if fmt == "v1":
            info("This is already a v1 domain; repairing missing structure.")
        _convert_to_v1(domain_path, wiki=wiki)
        if fmt == "v1" and not legacy:
            info("To upgrade to v2 vault format, run: domain migrate")
        return

    _convert_to_v2(domain_path)


def _repair_v2(domain_path: Path) -> None:
    """Create directories the vault's archetype expects, replacing nothing."""
    schema = load_archetype_for_vault(domain_path)
    created = 0
    wanted = list(schema.dirs) + [
        f"{parent}/{child}" for parent, children in schema.subdirs.items() for child in children
    ]
    for relative in wanted:
        target = domain_path / relative
        if not target.is_dir():
            ensure_dir(target)
            created += 1
    success("This is already a v2 vault.")
    if created:
        info(f"Repaired {created} missing director{'y' if created == 1 else 'ies'}")


def _convert_to_v2(domain_path: Path) -> None:
    """Convert a directory to v2 vault structure."""
    is_vault = is_obsidian_vault(domain_path)

    info(f"Converting {domain_path} to v2 vault...")
    if is_vault:
        info("Detected Obsidian vault")

    try:
        # Create v2 directories
        info("Creating vault directory structure")
        for directory in VAULT_DIRS:
            ensure_dir(domain_path / directory)

        for parent, children in VAULT_SUBDIRS.items():
            for child in children:
                ensure_dir(domain_path / parent / child)

        # Create domain.yaml with v2 schema
        domain_yaml = domain_path / "domain.yaml"
        if not domain_yaml.exists():
            info("Creating domain.yaml (v2)")
            config = create_default_vault_config(domain_path.name)
            save_vault_config(domain_yaml, config)

        # Create CLAUDE.md
        claude_md = domain_path / "CLAUDE.md"
        if not claude_md.exists():
            info("Creating CLAUDE.md")
            claude_md.write_text(
                f"# CLAUDE.md - {domain_path.name} Knowledge Base\n\n"
                "## Identity\n\n"
                f"This vault covers **{domain_path.name}**.\n\n"
                "## Structure\n\n"
                "- raw/ -- Immutable sources\n"
                "- wiki/ -- LLM-compiled knowledge\n"
                "- content/ -- Generated content\n"
                "- specs/ -- Development specifications\n"
                "- standards/ -- Project standards\n"
                "- projects/ -- Implementation repositories\n"
                "- output/ -- Ephemeral results\n"
            )

        # Create STANDARDS.md
        standards_md = domain_path / "STANDARDS.md"
        if not standards_md.exists():
            standards_md.write_text(
                "# Standards\n\nVault-level standards. See standards/global/ for details.\n"
            )

        # Create index.md
        index_md = domain_path / "index.md"
        if not index_md.exists():
            index_md.write_text(
                f"# Index - {domain_path.name}\n\nContent catalog.\n"
            )

        # Create log.md
        log_md = domain_path / "log.md"
        if not log_md.exists():
            log_md.write_text(
                f"# Log - {domain_path.name}\n\nOperation log.\n"
            )

        # Create projects/CLAUDE.md
        projects_claude = domain_path / "projects" / "CLAUDE.md"
        if not projects_claude.exists():
            projects_claude.write_text(
                f"# Projects - {domain_path.name}\n\n"
                "Projects-level agent context.\n"
            )

        # Update .gitignore
        gitignore = domain_path / ".gitignore"
        if gitignore.exists():
            content = gitignore.read_text()
            additions = []
            if "projects/*/" not in content:
                additions.append("\n# Domain-managed projects\nprojects/*/\n")
            if "output/" not in content:
                additions.append("\n# Ephemeral output\noutput/\n")
            if additions:
                with open(gitignore, "a") as f:
                    f.writelines(additions)
                info("Updated .gitignore")
        else:
            info("Creating .gitignore")
            gitignore.write_text(
                "# Project directories\nprojects/*/\n"
                "!projects/.gitkeep\n!projects/CLAUDE.md\n\n"
                "# Ephemeral output\noutput/\n\n"
                "# OS files\n.DS_Store\nThumbs.db\n"
            )

        success(f"Successfully converted to v2 vault: {domain_path}")
        if is_vault:
            info("Obsidian vault preserved")

    except Exception as e:
        error(f"Conversion failed: {e}")
        raise click.Abort()


def _convert_to_v1(domain_path: Path, *, wiki: bool = True) -> None:
    """Convert or repair a v1 domain structure, preserving existing files."""
    is_vault = is_obsidian_vault(domain_path)

    info(f"Converting {domain_path} to v1 domain...")
    if is_vault:
        info("Detected Obsidian vault")

    try:
        info("Creating directory structure")
        for subdir in ["docs", "content", "notes", "projects", ".domain"]:
            ensure_dir(domain_path / subdir)

        templates_dir = domain_path / "docs" / "templates"
        if not templates_dir.exists():
            ensure_dir(templates_dir)

        domain_yaml = domain_path / "domain.yaml"
        if not domain_yaml.exists():
            info("Creating domain.yaml")
            config = create_default_config(domain_path.name)
            save_config(domain_yaml, config)

        claude_md = domain_path / "CLAUDE.md"
        if not claude_md.exists():
            info("Creating CLAUDE.md")
            claude_md.write_text(
                f"# CLAUDE.md - {domain_path.name} Domain\n\n"
                "## Domain Overview\n\n"
                "This is a domain workspace.\n"
            )

        gitignore = domain_path / ".gitignore"
        if gitignore.exists():
            content = gitignore.read_text()
            if "projects/*/" not in content:
                with open(gitignore, "a") as f:
                    f.write("\n# Domain-managed projects\nprojects/*/\n")
                info("Updated .gitignore")
        else:
            info("Creating .gitignore")
            gitignore.write_text(
                ".domain/\nprojects/*/\n__pycache__/\n*.py[cod]\n"
                ".vscode/\n.idea/\n.DS_Store\n"
            )

        scaffold_workspace(domain_path, wiki=wiki)
        if wiki and (domain_path / "AGENTS.md").exists():
            info("Wiki workflow: docs/wiki-workflow.md; existing agent instructions preserved")

        success(f"Successfully converted to domain: {domain_path}")
        if is_vault:
            info("Obsidian vault preserved")

    except Exception as e:
        error(f"Conversion failed: {e}")
        raise click.Abort()
