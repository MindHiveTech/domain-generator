"""domain convert command."""

from pathlib import Path

import click

from domain_generator.core.config import create_default_config, save_config
from domain_generator.core.scaffold import scaffold_workspace
from domain_generator.utils.console import error, info, success
from domain_generator.utils.paths import (
    ensure_dir,
    is_obsidian_vault,
)


@click.command()
@click.argument("path", default=".", required=False)
@click.option(
    "--wiki/--no-wiki",
    default=True,
    show_default=True,
    help="Add a Markdown wiki and source collection.",
)
def convert(path: str, wiki: bool) -> None:
    """Convert existing directory to a domain.

    Converts an empty directory, Obsidian vault, or other directory
    into a valid domain by creating necessary structure and files.
    """
    domain_path = Path(path).resolve()

    if not domain_path.exists():
        error(f"Path does not exist: {domain_path}")
        raise click.Abort()

    if not domain_path.is_dir():
        error(f"Path is not a directory: {domain_path}")
        raise click.Abort()

    info(f"Converting {domain_path} to a domain...")

    is_vault = is_obsidian_vault(domain_path)
    if is_vault:
        info("Detected Obsidian vault")

    try:
        # Ensure standard directories exist
        info("Creating directory structure")
        for subdir in ["docs", "content", "notes", "projects", ".domain"]:
            ensure_dir(domain_path / subdir)

        # Create docs/templates if needed
        templates_dir = domain_path / "docs" / "templates"
        if not templates_dir.exists():
            ensure_dir(templates_dir)
            info("Created docs/templates")

        # Create domain.yaml if missing
        domain_yaml = domain_path / "domain.yaml"
        if not domain_yaml.exists():
            info("Creating domain.yaml")
            # Use directory name as domain name
            domain_name = domain_path.name
            config = create_default_config(domain_name)
            save_config(domain_yaml, config)
            info(f"Domain name set to: {domain_name}")

        # Create CLAUDE.md if missing
        claude_md = domain_path / "CLAUDE.md"
        if not claude_md.exists():
            info("Creating CLAUDE.md")
            claude_content = f"""# CLAUDE.md - {domain_path.name} Domain

## Domain Overview

This is a domain workspace for organizing projects, documentation, and notes.

## Structure

- `docs/` - Documentation and specifications
- `content/` - Content and articles
- `notes/` - Notes and research
- `projects/` - Managed Git repositories

## Commands

- `domain discover` - List all projects
- `domain status` - Show domain status
- `domain add-project <url>` - Add a project
- `domain validate` - Validate domain structure
"""
            with open(claude_md, "w") as f:
                f.write(claude_content)

        # Update .gitignore
        gitignore = domain_path / ".gitignore"
        if gitignore.exists():
            with open(gitignore) as f:
                content = f.read()
            if "projects/*/" not in content:
                with open(gitignore, "a") as f:
                    f.write("\n# Domain-managed projects\nprojects/*/\n")
                info("Updated .gitignore")
        else:
            info("Creating .gitignore")
            gitignore_content = """# Domain-generated files
.domain/

# Project directories (git repos managed by domain)
projects/*/

# Python
__pycache__/
*.py[cod]
*$py.class

# IDE
.vscode/
.idea/
*.swp

# OS
.DS_Store
Thumbs.db
"""
            with open(gitignore, "w") as f:
                f.write(gitignore_content)

        scaffold_workspace(domain_path, wiki=wiki)
        if wiki and (domain_path / "AGENTS.md").exists():
            info("Wiki workflow: docs/wiki-workflow.md; existing agent instructions preserved")

        # Summary
        success(f"Successfully converted to domain: {domain_path}")
        info("Directory structure is now ready for use")
        if is_vault:
            info("Obsidian vault preserved")

    except Exception as e:
        error(f"Conversion failed: {e}")
        raise click.Abort()
