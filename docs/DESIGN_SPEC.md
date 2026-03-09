# Domain Generator - Design Specification

**Version:** 1.0
**Date:** 2026-03-09
**Status:** Active
**Authors:** MindHive Technical Team

## Table of Contents

1. [Executive Summary](#executive-summary)
2. [System Architecture](#system-architecture)
3. [Core Components](#core-components)
4. [Data Models](#data-models)
5. [API Specifications](#api-specifications)
6. [CLI Command Reference](#cli-command-reference)
7. [Template System](#template-system)
8. [Error Handling](#error-handling)
9. [Testing Strategy](#testing-strategy)
10. [Configuration Management](#configuration-management)
11. [Implementation Roadmap](#implementation-roadmap)

---

## Executive Summary

The Domain Generator is a unified system for creating and managing "domains" - Obsidian vault and git repository combinations that organize projects, documentation, content, and notes under a cohesive context. The system consists of two primary components:

1. **domain-generator CLI** - A Python command-line tool for orchestrating domain lifecycle operations
2. **domain-generator-cookiecutter** - A cookiecutter template that defines the domain directory structure and initialization

Domains serve as a central hub for multi-project work, enabling developers to manage cross-cutting concerns like documentation standards, content organization, and project discovery through a convention-based approach.

---

## System Architecture

### High-Level Architecture

```
┌─────────────────────────────────────────────────────────┐
│        Domain Generator CLI (Python package)            │
├─────────────────────────────────────────────────────────┤
│  Click Commands │ Config Parser │ Git Integration      │
├─────────────────────────────────────────────────────────┤
│     Cookiecutter Integration     │ Project Discovery    │
├─────────────────────────────────────────────────────────┤
│  File I/O │ Validation │ Terminal Output (Rich)         │
└─────────────────────────────────────────────────────────┘
                            │
                ┌───────────┴───────────┐
                │                       │
        ┌──────────────┐        ┌──────────────────┐
        │ Cookiecutter │        │  Existing Domain │
        │   Template   │        │   (optional)     │
        └──────────────┘        └──────────────────┘
                │                       │
                └───────────┬───────────┘
                            │
                      ┌─────────────┐
                      │   Domain    │
                      │  Directory  │
                      └─────────────┘
```

### Component Interaction Flow

1. **Initialization Path**: User runs `domain init` → Click CLI routes to init handler → Cookiecutter renders template → Git initialization → Domain created
2. **Conversion Path**: User runs `domain convert` → Existing structure analyzed → Missing scaffold added → Content migrated → Git validated
3. **Project Discovery Path**: User runs `domain discover` → Scanner finds .git directories → Project metadata gathered → Status report generated
4. **Batch Operations Path**: User runs `domain sync` → All projects identified → Git operations executed → Results aggregated

---

## Core Components

### 1. domain-generator CLI Package

**Package Structure:**
```
domain_generator/
├── __init__.py
├── cli.py                 # Click command group and routing
├── commands/
│   ├── __init__.py
│   ├── init.py           # Initialize new domain
│   ├── convert.py        # Convert existing directory
│   ├── add_project.py    # Add project to domain
│   ├── discover.py       # Discover projects
│   ├── sync.py           # Batch git operations
│   ├── status.py         # Show domain status
│   └── validate.py       # Validate domain structure
├── core/
│   ├── __init__.py
│   ├── domain.py         # Domain class (in-memory representation)
│   ├── config.py         # domain.yaml parsing and writing
│   ├── git.py            # Git operations wrapper
│   ├── discovery.py      # Project discovery engine
│   └── validation.py     # Structure validation
├── templates/
│   └── defaults.py       # Default template values
└── utils/
    ├── __init__.py
    ├── io.py             # File I/O operations
    ├── console.py        # Rich terminal output
    └── errors.py         # Custom exceptions
```

**Entry Point Configuration:**
```python
# setup.py
entry_points={
    'console_scripts': [
        'domain=domain_generator.cli:main',
    ],
}
```

### 2. domain-generator-cookiecutter Template

**Template Structure:**
```
domain-generator-cookiecutter/
├── cookiecutter.json     # Template configuration
├── {{cookiecutter.domain_slug}}/
│   ├── .obsidian/
│   ├── .github/workflows/
│   ├── CLAUDE.md
│   ├── README.md
│   ├── .gitignore
│   ├── domain.yaml
│   ├── docs/
│   ├── content/
│   ├── notes/
│   ├── projects/
│   └── .domain/
└── hooks/
    ├── pre_prompt.py
    └── post_gen_project.py
```

**Post-generation Hooks:**
- `pre_prompt.py`: Validates user inputs, suggests slug format
- `post_gen_project.py`: Runs git init, creates initial commit, optionally sets GitHub remote

---

## Data Models

### DomainConfig

**Primary configuration object loaded from domain.yaml**

```python
from dataclasses import dataclass
from typing import Optional, List
from datetime import datetime

@dataclass
class GitHubConfig:
    org: str
    repo: str

@dataclass
class DomainConfig:
    name: str
    slug: str
    description: str
    author: str
    github: GitHubConfig
    created: datetime
    tags: List[str] = None

    @classmethod
    def from_yaml(cls, path: str) -> 'DomainConfig':
        """Load from domain.yaml file"""
        pass

    def to_yaml(self, path: str) -> None:
        """Write to domain.yaml file"""
        pass

    def validate(self) -> List[str]:
        """Return list of validation errors (empty if valid)"""
        pass
```

### Project

**In-memory representation of a discovered project**

```python
from dataclasses import dataclass
from enum import Enum
from typing import Optional

class ProjectStatus(Enum):
    CLEAN = "clean"
    DIRTY = "dirty"
    AHEAD = "ahead"
    BEHIND = "behind"
    DIVERGED = "diverged"

@dataclass
class Project:
    name: str
    path: str  # Relative to domain root
    git_remote: Optional[str] = None
    current_branch: str = "main"
    status: ProjectStatus = ProjectStatus.CLEAN
    commit_count: int = 0

    @classmethod
    def from_path(cls, path: str) -> 'Project':
        """Discover project metadata from .git directory"""
        pass

    def get_git_status(self) -> str:
        """Return output of 'git status --porcelain'"""
        pass

    def get_remote(self) -> Optional[str]:
        """Return git remote URL"""
        pass
```

### Domain

**High-level domain representation**

```python
from pathlib import Path
from typing import List

class Domain:
    def __init__(self, root_path: str):
        self.root = Path(root_path)
        self.config = DomainConfig.from_yaml(self.root / "domain.yaml")
        self._projects: Optional[List[Project]] = None

    @property
    def projects(self) -> List[Project]:
        """Lazily discover and cache projects"""
        if self._projects is None:
            self._projects = self._discover_projects()
        return self._projects

    @property
    def docs_path(self) -> Path:
        """Return docs/ directory"""
        return self.root / "docs"

    @property
    def projects_path(self) -> Path:
        """Return projects/ directory"""
        return self.root / "projects"

    def _discover_projects(self) -> List[Project]:
        """Scan projects/ for .git directories"""
        pass

    def validate_structure(self) -> List[str]:
        """Return validation errors"""
        pass

    def status(self) -> dict:
        """Return comprehensive status report"""
        pass
```

---

## API Specifications

### CLI Interface (Click Commands)

All commands return exit code 0 on success, non-zero on error.

#### Command Group Structure

```python
@click.group()
@click.version_option()
def domain():
    """Domain Generator - Manage Obsidian vault + git repository combinations"""
    pass
```

#### Command: `init`

**Signature:**
```
domain init <name> [--slug=SLUG] [--description=DESC] [--author=AUTHOR] [--github-org=ORG]
```

**Behavior:**
- Accepts domain name (required) and optional flags
- Prompts for missing required fields (description, author)
- Generates slug from name if not provided
- Validates slug format (alphanumeric + hyphens only)
- Creates cookiecutter context dictionary
- Runs cookiecutter with template
- Initializes git repository and makes initial commit
- Outputs success message with domain path

**Exit Codes:**
- 0: Success
- 1: Invalid slug format
- 2: Destination directory already exists
- 3: Cookiecutter template not found
- 4: Git initialization failed

#### Command: `convert`

**Signature:**
```
domain convert [PATH] [--force] [--auto-detect]
```

**Behavior:**
- Accepts optional path (defaults to current directory)
- Checks if Obsidian vault structure exists (looks for .obsidian/)
- Detects existing content in target directory
- If content exists, prompts for confirmation (unless --force)
- Generates domain.yaml with provided metadata
- Creates missing scaffold directories
- Migrates existing content to correct locations (interactive with --auto-detect)
- Initializes or validates git repository
- Validates final structure

**Exit Codes:**
- 0: Success
- 1: Path does not exist
- 2: Not an Obsidian vault and not empty directory
- 3: Cancelled by user
- 4: Git initialization failed

#### Command: `add-project`

**Signature:**
```
domain add-project <SOURCE> [--name=NAME]
```

**Behavior:**
- SOURCE can be: git URL, local path, or GitHub shorthand (owner/repo)
- If git URL: clones into projects/ directory with inferred name
- If local path: validates .git directory exists, adds as git worktree or moves
- If GitHub shorthand: constructs URL and clones
- Validates cloned/moved project has valid .git directory
- Does not modify project contents or configuration
- Lists project in domain status output

**Exit Codes:**
- 0: Success
- 1: Source not found or invalid
- 2: Invalid git repository
- 3: Clone/move failed
- 4: Project already exists in domain

#### Command: `discover`

**Signature:**
```
domain discover [--format=FORMAT]
```

**Behavior:**
- Scans projects/ directory for .git subdirectories
- For each project: reads git config, determines remote, current branch
- Gathers basic metadata (commit count, last commit message, upstream status)
- FORMAT options: `text` (default), `json`, `csv`
- Outputs formatted project listing

**Exit Codes:**
- 0: Success
- 1: Projects directory not found
- 2: Invalid domain structure

#### Command: `sync`

**Signature:**
```
domain sync [--pull] [--push] [--fetch] [--all] [--dry-run]
```

**Behavior:**
- Default (no flags): runs `git fetch` on all projects
- --pull: runs `git pull --rebase` on all projects
- --push: runs `git push` on all projects with tracked remote
- --fetch: explicit fetch (same as default)
- --all: runs all three operations in sequence
- --dry-run: shows what would be done without executing
- Aggregates results and shows summary (success count, failures, unchanged)
- On failure: shows error per project but continues with others

**Exit Codes:**
- 0: All operations succeeded
- 1: One or more projects failed
- 2: Invalid domain structure

#### Command: `status`

**Signature:**
```
domain status [--verbose]
```

**Behavior:**
- Displays domain metadata from domain.yaml
- Lists all discovered projects with:
  - Current branch
  - Number of unpushed commits
  - Number of uncommitted changes
  - Last commit message (first 60 chars)
- Shows document counts per docs/ section
- Flags issues:
  - Missing CLAUDE.md
  - Uncommitted changes in domain root
  - Invalid .gitignore configuration
- With --verbose: shows full git status for each project

**Exit Codes:**
- 0: Success (no issues or only informational)
- 1: Issues detected (validation errors)

#### Command: `validate`

**Signature:**
```
domain validate [--strict]
```

**Behavior:**
- Validates directory structure against conventions
- Checks for required files: CLAUDE.md, domain.yaml, .gitignore
- Validates .gitignore properly excludes projects/
- Validates domain.yaml schema and required fields
- Checks docs/ subdirectories exist
- Verifies all discovered projects are valid git repos
- Reports structural issues as errors
- With --strict: treats warnings as errors (e.g., empty sections)

**Exit Codes:**
- 0: Valid structure
- 1: Structural errors found
- 2: Warnings found (only with --strict)

---

## Template System

### cookiecutter.json

**Template Variables:**

```json
{
  "domain_name": "My Domain",
  "domain_slug": "{{ cookiecutter.domain_name.lower().replace(' ', '-') }}",
  "description": "A domain for organizing projects and knowledge",
  "author": "Your Name",
  "github_org": "MindHiveTech",
  "github_repo": "{{ cookiecutter.domain_slug }}",
  "created": "{% now 'utc', '%Y-%m-%d' %}"
}
```

### Post-Generation Hook: post_gen_project.py

**Responsibilities:**
1. Validate generated structure
2. Initialize git repository
3. Make initial commit with all scaffold files
4. Optionally create GitHub remote (requires `gh` CLI and user confirmation)
5. Output initialization summary

**Logic:**
```python
import os
import subprocess
from pathlib import Path

def main():
    root = Path.cwd()

    # Initialize git
    subprocess.run(["git", "init"], check=True)
    subprocess.run(["git", "add", "."], check=True)
    subprocess.run(
        ["git", "commit", "-m", "Initial domain scaffold"],
        check=True
    )

    # Optional: create GitHub remote
    try:
        subprocess.run(["gh", "repo", "create", ...], ...)
    except (FileNotFoundError, subprocess.CalledProcessError):
        # gh CLI not available or user declined
        pass

    print(f"Domain created at {root}")
```

---

## Error Handling

### Custom Exception Hierarchy

```python
class DomainGeneratorError(Exception):
    """Base exception for all domain-generator errors"""
    pass

class ConfigError(DomainGeneratorError):
    """Raised when domain.yaml is invalid"""
    pass

class ValidationError(DomainGeneratorError):
    """Raised when domain structure is invalid"""
    pass

class GitError(DomainGeneratorError):
    """Raised when git operation fails"""
    pass

class ProjectDiscoveryError(DomainGeneratorError):
    """Raised when project discovery fails"""
    pass

class TemplateError(DomainGeneratorError):
    """Raised when cookiecutter template fails"""
    pass
```

### Error Handling Strategy

1. **User Input Validation**: Validate all CLI arguments before operations
2. **File System Errors**: Catch and wrap with contextual messages
3. **Git Errors**: Capture stderr, provide actionable recovery steps
4. **Partial Failures**: Continue batch operations, aggregate errors, report summary
5. **Configuration Errors**: Validate domain.yaml on load, report missing fields
6. **Template Errors**: Catch cookiecutter exceptions, provide template debugging info

### Error Message Format

```
ERROR: <Brief description>
Details: <Technical details>
Action: <Suggested recovery step>
```

Example:
```
ERROR: Domain validation failed
Details: Missing required file: domain.yaml
Action: Run 'domain convert' to add domain.yaml to this directory
```

---

## Testing Strategy

### Unit Testing

**Test Coverage Areas:**

1. **Config Module** (`tests/test_config.py`)
   - Parse valid domain.yaml
   - Parse invalid domain.yaml (missing fields, wrong types)
   - Serialize DomainConfig to YAML
   - Round-trip serialization

2. **Discovery Module** (`tests/test_discovery.py`)
   - Discover projects in empty projects/ directory
   - Discover multiple projects with various git states
   - Handle missing .git directories
   - Handle corrupted git repositories
   - Performance with large project counts (100+)

3. **Validation Module** (`tests/test_validation.py`)
   - Validate complete domain structure
   - Detect missing required files
   - Verify .gitignore configuration
   - Check docs/ subdirectories

4. **Git Wrapper** (`tests/test_git.py`)
   - Get current branch
   - Get remote URL
   - Get status output
   - Handle git command failures

### Integration Testing

**Test Scenarios:**

1. **Full Init Workflow**
   - Run `domain init test-domain`
   - Verify directory structure created
   - Verify domain.yaml valid
   - Verify git repo initialized with commit

2. **Full Convert Workflow**
   - Create test Obsidian vault
   - Run `domain convert`
   - Verify scaffold added
   - Verify existing content preserved
   - Verify git repo valid

3. **Add-Project Workflow**
   - Create test domain
   - Add project via GitHub shorthand
   - Verify project cloned into projects/
   - Run discover, verify project listed

4. **Sync Operations**
   - Create domain with multiple projects
   - Modify projects (commits, branches)
   - Run sync with various flags
   - Verify correct operations executed

### Test Infrastructure

**Framework:** pytest
**Fixtures:** Temporary test domains using pytest tmpdir
**Mocking:** Mock git commands where needed using unittest.mock

**Test File Structure:**
```
tests/
├── conftest.py           # Shared fixtures
├── fixtures/
│   ├── templates/        # Template test data
│   └── domains/          # Sample domain structures
├── unit/
│   ├── test_config.py
│   ├── test_discovery.py
│   ├── test_validation.py
│   ├── test_git.py
│   └── test_domain.py
├── integration/
│   ├── test_init_workflow.py
│   ├── test_convert_workflow.py
│   ├── test_add_project_workflow.py
│   └── test_sync_workflow.py
└── e2e/
    └── test_full_scenarios.py
```

### CI/CD Testing

**GitHub Actions Workflow (`.github/workflows/test.yml`):**
- Run on push to main and pull requests
- Test against Python 3.10, 3.11, 3.12
- Run unit tests with coverage report
- Run integration tests with tmpdir fixtures
- Lint with flake8, type-check with mypy
- Build cookiecutter template validation

---

## Configuration Management

### domain.yaml Schema

**YAML Structure:**
```yaml
name: "My Domain"
slug: "my-domain"
description: "A comprehensive description of the domain's purpose"
author: "Author Name"
github:
  org: "MindHiveTech"
  repo: "my-domain"
created: "2026-03-09"
tags:
  - "knowledge-management"
  - "project-organization"
```

**Validation Rules:**
- `name`: Required, non-empty string
- `slug`: Required, alphanumeric + hyphens only, lowercase
- `description`: Required, non-empty string
- `author`: Required, non-empty string
- `github.org`: Required for remote creation, optional otherwise
- `github.repo`: Required for remote creation, optional otherwise
- `created`: Required, ISO 8601 date format
- `tags`: Optional, list of strings

### .gitignore Configuration

**Key Patterns:**
```
# Ignore all project directories (they manage their own git)
projects/*/
!projects/.gitkeep

# Obsidian application state
.obsidian/workspace.json
.obsidian/workspace-mobile.json
.obsidian/plugins/
.obsidian/community-plugins.json

# OS artifacts
.DS_Store
Thumbs.db

# Editor artifacts
*.swp
*.swo
*~
.vscode/settings.json

# Python
__pycache__/
*.pyc
.venv/

# Domain internals
.domain/cache/
.domain/logs/
```

### Environment Variables

**Optional Configuration via Environment:**
```
DOMAIN_TEMPLATE_PATH    # Custom cookiecutter template location
DOMAIN_GITHUB_TOKEN     # GitHub CLI authentication (if gh unavailable)
DOMAIN_DEBUG            # Enable verbose logging
DOMAIN_NO_GIT_INIT      # Skip git initialization in init/convert
```

---

## Implementation Roadmap

### Phase 1: Core CLI and Discovery (Weeks 1-2)

- [x] Set up Python package structure
- [x] Implement DomainConfig and Domain data models
- [ ] Implement git wrapper (basic operations)
- [ ] Implement project discovery engine
- [ ] Implement `domain discover` command
- [ ] Write unit tests for discovery

### Phase 2: Domain Creation (Weeks 3-4)

- [ ] Create cookiecutter template repository
- [ ] Implement `domain init` command
- [ ] Implement template post-generation hooks
- [ ] Write integration tests for init workflow
- [ ] Document template variables

### Phase 3: Domain Conversion (Weeks 5-6)

- [ ] Implement `domain convert` command
- [ ] Implement content migration logic
- [ ] Implement structure validation
- [ ] Write integration tests for convert workflow

### Phase 4: Project Management (Weeks 7-8)

- [ ] Implement `domain add-project` command
- [ ] Implement `domain sync` command
- [ ] Implement batch git operations
- [ ] Write integration tests for project workflows

### Phase 5: Status and Validation (Weeks 9-10)

- [ ] Implement `domain status` command
- [ ] Implement `domain validate` command
- [ ] Add comprehensive validation rules
- [ ] Write validation tests

### Phase 6: Polish and Release (Weeks 11-12)

- [ ] Complete error message refinement
- [ ] Add --verbose and --debug flags
- [ ] Write comprehensive documentation
- [ ] Set up CI/CD pipeline
- [ ] Prepare for initial PyPI release

---

## Technology Stack

**Language:** Python 3.10+
**CLI Framework:** Click 8.0+
**Template Engine:** Cookiecutter 2.1+
**Configuration:** PyYAML 6.0+
**Terminal Output:** Rich 13.0+
**Git Integration:** GitPython 3.1+ (for read operations) or subprocess (for git CLI)
**Type Hints:** mypy compatible
**Testing:** pytest 7.0+, pytest-cov
**Linting:** flake8, black

---

## Security Considerations

1. **Git Remote URLs**: Validate and sanitize git URLs before cloning
2. **File Paths**: Use pathlib.Path for all path operations to prevent traversal attacks
3. **Template Injection**: Sanitize user inputs before passing to cookiecutter
4. **Subprocess Calls**: Use check=True and validate git command results
5. **File Permissions**: Preserve permissions when copying template files
6. **Configuration**: Validate domain.yaml schema to prevent arbitrary code execution

---

## Appendix: CLI Usage Examples

```bash
# Initialize a new domain
domain init "AI Research" --description "Research on AI models" --author "Jane Doe"

# Convert existing Obsidian vault to domain
domain convert /path/to/vault --auto-detect

# Add a project from GitHub
domain add-project MindHiveTech/awesome-project

# Discover all projects in domain
domain discover --format=json

# Sync all projects (fetch + status)
domain sync --all

# Show comprehensive domain status
domain status --verbose

# Validate domain structure
domain validate --strict
```

---

**Document Version:** 1.0
**Last Updated:** 2026-03-09
**Status:** Active
**Review Cycle:** Quarterly
