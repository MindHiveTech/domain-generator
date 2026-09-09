# Contributing to Domain Generator

Thank you for your interest in contributing to Domain Generator. This document
provides guidelines and instructions for contributing.

## Development Setup

1. Clone the repository:

```bash
git clone https://github.com/MindHiveTech/domain-generator.git
cd domain-generator
```

2. Install in development mode with dev dependencies:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
```

This installs the package in editable mode along with pytest, pytest-cov, and ruff.

## Running Tests

Run the full test suite:

```bash
pytest
```

Run tests with coverage report:

```bash
pytest --cov=src/domain_generator
```

Run a specific test file:

```bash
pytest tests/test_cli.py -v
```

## Code Style

This project uses [Ruff](https://docs.astral.sh/ruff/) for linting and formatting.

Check for lint errors:

```bash
ruff check src/
```

Auto-format code:

```bash
ruff format src/
```

Configuration is defined in `pyproject.toml`:
- Line length: 100 characters
- Target Python version: 3.10
- Enabled rule sets: E, F, W, I, N

## Project Structure

- `src/domain_generator/` -- Source code
- `src/domain_generator/commands/` -- CLI subcommand implementations
- `src/domain_generator/core/` -- Core domain logic (config, discovery, git)
- `src/domain_generator/utils/` -- Utilities (console output, path helpers)
- `tests/` -- Test suite
- `docs/` -- Documentation

## Guidelines

- All functions must have type hints and docstrings.
- Use `utils/console.py` for terminal output (Rich-based).
- Use `core/git_ops.py` for Git operations; do not call subprocess directly.
- Wrap command logic in try/except blocks with helpful error messages.
- Write tests for all new commands and core functions.
- Keep output professional -- no emojis.

## Pull Request Process

1. Create a feature branch from `main`.
2. Make your changes and ensure all tests pass.
3. Run `ruff check src/` and `ruff format src/` to ensure code style compliance.
4. Write or update tests as needed.
5. Update documentation if your changes affect the public API or CLI.
6. Submit a pull request with a clear description of the changes.

## Reporting Issues

When reporting bugs, please include:

- Python version (`python --version`)
- Operating system
- Steps to reproduce the issue
- Expected behavior vs actual behavior
- Any relevant error messages or output

## License

By contributing, you agree that your contributions will be licensed under the
MIT License that covers this project.
