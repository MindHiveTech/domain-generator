# {{ project_name }}

## Purpose

[What this project does]

## Architecture

Python project using pyproject.toml-based packaging.

```
{{ project_name }}/
├── src/{{ project_name_underscored }}/
│   └── __init__.py
├── tests/
│   └── test_placeholder.py
├── pyproject.toml
├── CLAUDE.md
└── README.md
```

## Development

```bash
pip install -e ".[dev]"
pytest
ruff check src/
```

## Current State

Status: Scaffolded

## Feedback Protocol

File feedback to the vault wiki for architectural decisions,
spec deviations, reusable patterns, and dependency changes.
