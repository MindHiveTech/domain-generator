"""domain init command."""

from pathlib import Path
from typing import Optional

import click

from domain_generator.core.config import create_default_config, save_config
from domain_generator.core.scaffold import scaffold_workspace
from domain_generator.utils.console import error, info, success
from domain_generator.utils.paths import ensure_dir


@click.command()
@click.argument("name")
@click.option(
    "--wiki/--no-wiki",
    default=True,
    show_default=True,
    help="Add a Markdown wiki and source collection.",
)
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
    "--organization",
    default="",
    help="Organization name",
)
@click.option(
    "--template",
    default=None,
    help="Path to custom cookiecutter template",
)
def init(
    name: str,
    description: str,
    author: str,
    organization: str,
    template: Optional[str],
    wiki: bool,
) -> None:
    """Initialize a new domain.

    Creates a new domain directory with the specified name and structure.
    """
    domain_path = Path.cwd() / name

    if domain_path.exists():
        error(f"Directory already exists: {domain_path}")
        raise click.Abort()

    try:
        # Create domain directory
        domain_path.mkdir(parents=True, exist_ok=True)

        # Create standard directory structure
        info(f"Creating domain structure in {domain_path}")
        for subdir in ["docs", "content", "notes", "projects", ".domain"]:
            ensure_dir(domain_path / subdir)

        # Create docs/templates
        ensure_dir(domain_path / "docs" / "templates")

        # Create domain.yaml
        config = create_default_config(
            name,
            description=description,
            author=author,
            organization=organization,
        )
        save_config(domain_path / "domain.yaml", config)
        info("Created domain.yaml")

        # Create CLAUDE.md
        claude_md_content = f"""# CLAUDE.md - {name} Domain

## Domain Overview

**{name}** is a domain workspace for organizing projects, documentation, and notes.

## Quick Start

- Discover projects: `domain discover`
- Sync projects: `domain sync`
- Check status: `domain status`
- Validate structure: `domain validate`

## Structure

- `docs/` - Documentation and specifications
- `content/` - Content and articles
- `notes/` - Notes and research
- `projects/` - Managed Git repositories
- `.domain/` - Domain configuration and metadata

## Usage

Navigate to this domain and use:
- `domain discover` - List all projects
- `domain status` - Show domain status
- `domain validate` - Validate domain structure

See README.md for full documentation.
"""
        with open(domain_path / "CLAUDE.md", "w") as f:
            f.write(claude_md_content)
        info("Created CLAUDE.md")

        # Create .gitignore
        gitignore_content = """# Domain-generated files
.domain/

# Project directories (git repos managed by domain)
projects/*/

# Python
__pycache__/
*.py[cod]
*$py.class
*.egg-info/
dist/
build/

# IDE
.vscode/
.idea/
*.swp
*.swo
*~

# OS
.DS_Store
Thumbs.db
"""
        with open(domain_path / ".gitignore", "w") as f:
            f.write(gitignore_content)
        info("Created .gitignore")

        # Create README.md template
        readme_content = f"""# {name}

{description if description else "A domain workspace"}

## Structure

- **docs/** - Documentation
- **content/** - Content files
- **notes/** - Research and notes
- **projects/** - Managed Git repositories

## Getting Started

```bash
# See all projects
domain discover

# Sync projects
domain sync

# Check status
domain status
```

## Projects

"""
        with open(domain_path / "README.md", "w") as f:
            f.write(readme_content)
        info("Created README.md")

        scaffold_workspace(domain_path, wiki=wiki)
        success(f"Domain initialized: {domain_path}")
        info(f"Author: {author if author else '(not set)'}")
        info(f"Organization: {organization if organization else '(not set)'}")

    except Exception as e:
        error(f"Failed to initialize domain: {e}")
        raise click.Abort()
