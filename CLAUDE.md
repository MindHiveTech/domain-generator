# CLAUDE.md - Domain Generator Project Guide

This document provides instructions for Claude Code when working on the domain-generator project.

## Project Overview

**domain-generator** is a Click-based Python CLI tool for managing "domains" — Obsidian vaults that organize projects, documentation, content, and notes. It provides commands to initialize domains, discover projects, synchronize repositories, and validate domain structure.

## Architecture

```
src/domain_generator/
├── __init__.py          # Package initialization with __version__
├── __main__.py          # Python -m support
├── cli.py               # Click CLI entry point with all subcommands
├── commands/            # Subcommand implementations
│   ├── __init__.py
│   ├── init.py          # domain init
│   ├── convert.py       # domain convert
│   ├── add_project.py   # domain add-project
│   ├── discover.py      # domain discover
│   ├── sync.py          # domain sync
│   ├── status.py        # domain status
│   └── validate.py      # domain validate
├── core/                # Core domain logic
│   ├── __init__.py
│   ├── config.py        # domain.yaml loading/validation
│   ├── discovery.py     # Project discovery engine
│   ├── domain.py        # Domain class/model
│   └── git_ops.py       # Git operation helpers
└── utils/               # Utilities
    ├── __init__.py
    ├── console.py       # Rich console output helpers
    └── paths.py         # Path utilities
```

## Key Concepts

- **Domain**: A directory with domain.yaml config and standard structure (docs/, content/, notes/, projects/)
- **Project**: A Git repository in the projects/ directory
- **Configuration**: domain.yaml stores domain metadata
- **Discovery**: Scanning projects/ for .git directories to find managed projects

## Common Tasks

### Running Tests

```bash
pytest
pytest --cov=src/domain_generator
pytest tests/test_cli.py -v
```

### Installing for Development

```bash
pip install -e ".[dev]"
```

### Running the CLI

```bash
domain --help
domain init my-domain
domain discover
```

### Testing a Specific Command

```bash
# Create test domain
mkdir test_domain && cd test_domain
domain convert
domain status
```

### Linting

```bash
ruff check src/
ruff format src/
```

## Important Guidelines

1. **Rich Output**: All terminal output uses Rich for consistent formatting. Use `utils/console.py` for common patterns.

2. **Error Handling**: All commands should handle errors gracefully and provide helpful error messages. Wrap command logic in try/except blocks.

3. **Type Hints**: All functions should have proper type hints and docstrings.

4. **Git Operations**: Use `core/git_ops.py` for all Git operations. Never use subprocess directly.

5. **Configuration**: Always validate domain.yaml with `core/config.py` before use.

6. **Path Handling**: Use `utils/paths.py` for path operations, especially `find_domain_root()` and `ensure_dir()`.

7. **Testing**: Write tests for all new commands and core functions. Use fixtures from `conftest.py`.

8. **No Emojis**: Output should not contain emojis - keep it professional and text-based.

## File Locations

- Source code: `src/domain_generator/`
- Tests: `tests/`
- Documentation: `docs/` (includes DESIGN_SPEC.md, IMPLEMENTATION_PLAN.md)
- Configuration examples: See domain.yaml structure in `core/config.py`

## Entry Point

The CLI is installed as `domain` command via setuptools entry point in `pyproject.toml`:

```
domain = domain_generator.cli:cli
```

This maps to the `cli()` function in `src/domain_generator/cli.py`.

## Configuration Files

### domain.yaml Format

```yaml
name: "Domain Name"
description: "Description"
author: "Author Name"
organization: "Organization"
created: "YYYY-MM-DD"
last_updated: "YYYY-MM-DD"
```

### .gitignore in Domain Root

Must contain `projects/*/` to exclude project repositories.

## Common Patterns

### Loading Domain Configuration

```python
from domain_generator.core.config import load_config
config = load_config('domain.yaml')
```

### Discovering Projects

```python
from domain_generator.core.discovery import discover_projects
projects = discover_projects('.')
for proj in projects:
    print(f"{proj.name}: {proj.remote_url}")
```

### Using Rich Console

```python
from domain_generator.utils.console import success, error
success("Operation completed")
error("Something went wrong")
```

### Git Operations

```python
from domain_generator.core.git_ops import git_pull, git_status
git_pull('/path/to/project')
status = git_status('/path/to/project')
```

## Development Workflow

1. Make changes to source code in `src/domain_generator/`
2. Run tests to ensure nothing breaks: `pytest`
3. Test manually with test domain
4. Commit with clear message
5. Update version in `__init__.py` if needed

## Testing with Temp Directories

Tests use pytest fixtures to create temporary domains:

```python
def test_something(tmp_domain):
    # tmp_domain is a Path to a temp domain directory
    # Use it to test domain operations
    pass
```

See `tests/conftest.py` for available fixtures.

## Notes

- The project uses Python 3.10+ type hints
- All commands are Click commands under `src/domain_generator/cli.py`
- Configuration is YAML-based (pyyaml)
- Project discovery scans for .git directories only
- Git operations use subprocess with error handling
- Console output uses Rich for styling and tables

## Documentation

- DESIGN_SPEC.md: Design and API specification
- IMPLEMENTATION_PLAN.md: Implementation roadmap
- README.md: User-facing documentation
- This file: Development guidelines
