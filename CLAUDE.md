# CLAUDE.md - Domain Generator Project Guide

This document provides instructions for Claude Code when working on the domain-generator project.

## Project Overview

**domain-generator** is a Click-based Python CLI tool for managing "domains" — Obsidian vaults that organize projects, documentation, content, and notes. It supports two schema versions:

- **v1 (legacy)**: Flat structure with `docs/`, `content/`, `notes/`, `projects/`, `.domain/`
- **v2 (current)**: LLM Knowledge Base vault with `raw/`, `wiki/`, `content/`, `specs/`, `standards/`, `projects/` (grouped), `output/`

The tool auto-detects which version a domain uses and adapts its behavior.

## Architecture

```
src/domain_generator/
├── __init__.py          # Package initialization with __version__
├── __main__.py          # Python -m support
├── cli.py               # Click CLI entry point with all subcommands
├── commands/            # Subcommand implementations
│   ├── init.py          # domain init (uses cookiecutter)
│   ├── convert.py       # domain convert (v1 or v2)
│   ├── migrate.py       # domain migrate (v1 -> v2)
│   ├── add_project.py   # domain add-project (--group, --template)
│   ├── add_group.py     # domain add-group (v2 only)
│   ├── discover.py      # domain discover (group-aware for v2)
│   ├── sync.py          # domain sync (recursive for v2)
│   ├── status.py        # domain status (v2 vault stats)
│   ├── validate.py      # domain validate (v1/v2 dispatch)
│   ├── standards.py     # domain standards (show/validate/cascade/init)
│   ├── index_cmd.py     # domain index (rebuild wiki index)
│   ├── log_cmd.py       # domain log (append to log.md)
│   ├── ingest.py        # domain ingest (copy to raw/)
│   ├── meta.py          # domain meta (members of a meta domain)
│   └── audit.py         # domain audit / domain tidy (hygiene)
├── core/                # Core logic
│   ├── config.py        # v1 DomainConfig loading/validation
│   ├── vault_config.py  # v2 VaultConfig loading/validation
│   ├── versioning.py    # Schema version detection
│   ├── domain.py        # v1 Domain class
│   ├── vault.py         # v2 Vault class + load_workspace() factory
│   ├── discovery.py     # Project discovery (flat + group-aware)
│   ├── migration.py     # v1 -> v2 migration engine
│   ├── claude_cascade.py # CLAUDE.md cascade generation/validation
│   ├── standards.py     # Standards cascade resolution
│   ├── archetype.py     # Archetype schemas and registry (kb, crm, meta)
│   ├── meta.py          # Meta domain: registry, members mode (linked/embedded), mounts, atlas, isolation
│   ├── hygiene.py       # Audit engine and safe tidy actions
│   └── git_ops.py       # Git operation helpers
├── templates/           # Bundled templates (included as package data)
│   ├── kb/ crm/ meta/   # v2 cookiecutter templates, one per archetype
│   ├── domain-legacy/   # v1 cookiecutter template
│   ├── claude/          # CLAUDE.md Jinja2 cascade templates
│   └── project-scaffolds/ # python, node, generic scaffolds
└── utils/
    ├── console.py       # Rich console output helpers
    └── paths.py         # Path utilities (v1 + v2 constants)
```

## Key Concepts

- **Domain (v1)**: A directory with domain.yaml and flat structure
- **Vault (v2)**: A directory with domain.yaml (schema_version: "2") and the knowledge base structure
- **Project**: A Git repository in the projects/ directory
- **Project Group**: A subdirectory of projects/ that groups related projects (v2)
- **CLAUDE.md Cascade**: Vault root -> projects/ -> group/ -> project/ chain of CLAUDE.md files
- **Standards Cascade**: STANDARDS.md -> standards/global/ -> overrides/ -> group -> project

## Common Tasks

### Running Tests

```bash
pytest
pytest --cov=src/domain_generator
pytest tests/test_vault.py -v
```

### Installing for Development

```bash
pip install -e ".[dev]"
```

### Running the CLI

```bash
domain --help
domain init my-vault                    # Create v2 vault
domain init my-domain --legacy          # Create v1 domain
domain migrate                          # Upgrade v1 -> v2
domain add-group edge-ai                # Create project group
domain add-project my-app --template python --group edge-ai
domain discover                         # List projects
domain ingest article.md                # Ingest source
domain index --rebuild                  # Rebuild wiki index
domain log "did a thing" -c ingest      # Log entry
domain standards show                   # Show standards
domain standards cascade projects/edge-ai/my-app
domain validate                         # Validate structure
domain status                           # Show status
```

### Linting

```bash
ruff check src/
ruff format src/
```

## Important Guidelines

1. **Rich Output**: All terminal output uses Rich. Use `utils/console.py`.
2. **Error Handling**: Wrap command logic in try/except, provide helpful messages.
3. **Type Hints**: All functions should have proper type hints.
4. **Git Operations**: Use `core/git_ops.py`. Never use subprocess directly.
5. **Version Awareness**: Use `core/versioning.py` to detect v1/v2 before operating.
6. **Path Handling**: Use `utils/paths.py`. Use `VAULT_DIRS`/`VAULT_REQUIRED_FILES` for v2.
7. **Testing**: Write tests for all new functionality. Use `tmp_vault` fixture for v2, `tmp_domain` for v1.
8. **No Emojis**: Output should not contain emojis.
9. **Templates**: Cookiecutter templates live in `src/domain_generator/templates/`. Use `templates/__init__.py` helpers to access them.
10. **Tidy never moves notes**: `domain tidy` may create directories, edit .gitignore and untrack runtime state. Anything that moves, renames or deletes a note stays a reviewed, manual change.
11. **Meta domains never write into members**: code under `core/meta.py` may only create or remove symlinks.
12. **Naming**: Use "project" terminology everywhere (not "repo"). On-disk directory is `projects/`.

## Test Fixtures

```python
tmp_domain              # v1 domain with flat structure
tmp_domain_with_project # v1 domain + one git project
tmp_vault               # v2 vault with full structure + standards files
tmp_vault_with_project_group  # v2 vault + group + project
tmp_git_repo            # standalone git repo
```

## Configuration Files

### v1 domain.yaml

```yaml
name: "Domain Name"
description: "Description"
author: "Author Name"
```

### v2 domain.yaml

```yaml
schema_version: "2"
name: "Vault Name"
slug: "vault-name"
description: "Description"
author:
  name: "Author Name"
  email: "author@example.com"
tags: []
status: "active"
```

## Development Workflow

1. Make changes to source code in `src/domain_generator/`
2. Run tests: `pytest`
3. Test manually with `domain init test-vault --no-git`
4. Commit with clear message
