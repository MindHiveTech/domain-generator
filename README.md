# Domain Generator

A Click-based Python CLI tool for managing "domains" — Obsidian vaults that organize projects, documentation, content, and notes.

## Installation

### From Source (Development)

```bash
git clone https://github.com/yourusername/domain-generator.git
cd domain-generator
pip install -e ".[dev]"
```

### From PyPI (Production)

```bash
pip install domain-generator
```

## Usage

### Initialize a New Domain

```bash
domain init my-domain --description "My Project Domain" --author "Your Name"
```

### Convert Existing Obsidian Vault

```bash
cd /path/to/vault
domain convert
```

### Add Project to Domain

```bash
domain add-project https://github.com/user/project.git
# or local path
domain add-project /path/to/local/project
```

### Discover Projects

```bash
domain discover
```

### Sync All Projects

```bash
# Fetch updates
domain sync

# Pull all projects
domain sync --pull

# Push all projects
domain sync --push
```

### Check Domain Status

```bash
domain status
```

### Validate Domain Structure

```bash
domain validate
```

## Architecture

```
src/domain_generator/
├── cli.py           # Click CLI entry point
├── commands/        # Subcommand implementations
├── core/            # Core domain logic
└── utils/           # Utilities for console, paths, etc.
```

### Key Concepts

- **Domain**: A directory containing a domain.yaml config, organized with docs/, content/, notes/, and projects/ directories
- **Project**: A Git repository added to the projects/ directory
- **Configuration**: domain.yaml stores domain metadata
- **Template**: Optional template directory for creating new domains

## Commands

| Command | Description |
|---------|-------------|
| `domain init <name>` | Create a new domain |
| `domain convert [path]` | Convert directory to domain |
| `domain add-project <url-or-path>` | Add project to domain |
| `domain discover` | List all projects in current domain |
| `domain sync` | Synchronize all projects |
| `domain status` | Display domain status |
| `domain validate` | Validate domain structure |

## Configuration

Domains use a `domain.yaml` file to store metadata:

```yaml
name: "My Domain"
description: "Domain description"
author: "Author Name"
organization: "Organization"
created: "2024-01-01"
last_updated: "2024-01-01"
```

## Development

Run tests:

```bash
pytest
```

Run tests with coverage:

```bash
pytest --cov=src/domain_generator
```

Lint code:

```bash
ruff check src/
```

## License

MIT - See LICENSE file for details
