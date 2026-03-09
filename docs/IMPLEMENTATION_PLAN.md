# Domain Generator - Implementation Plan

## Overview

This document outlines the phased implementation strategy for the Domain Generator system, a Python CLI tool for managing domain lifecycle and orchestrating project collections within a domain structure. The implementation is divided into six phases, each with clear deliverables and acceptance criteria.

## Phase 1: Cookiecutter Template Foundation

### Objective
Build the domain-generator-cookiecutter template project that serves as the blueprint for new domains. The CLI depends on this template, so it must be completed first.

### Deliverables

#### 1.1 Repository Setup
- Initialize `domain-generator-cookiecutter` as a standalone Git repository
- Create directory structure following cookiecutter conventions:
  - Root `{{cookiecutter.domain_name}}/` directory
  - cookiecutter.json at repository root
  - All template files organized within the domain template directory

#### 1.2 cookiecutter.json Configuration
Define all template variables required for domain generation:
- `domain_name` — Identifier for the domain (alphanumeric, hyphens, underscores)
- `domain_description` — Brief purpose/description
- `author_name` — Domain creator/maintainer name
- `author_email` — Contact email
- `organization` — Organization or namespace
- `github_org` — GitHub organization/user (optional)
- `python_version` — Minimum Python version requirement
- `license` — License type (MIT, Apache 2.0, etc.)

#### 1.3 Template Directory Structure
Create the following structure within `{{cookiecutter.domain_name}}/`:
```
CLAUDE.md                          # Context for Claude Code
README.md                          # Domain overview
domain.yaml                        # Domain configuration manifest
.gitignore                         # Git ignore rules
.github/workflows/
  ├── ci.yml                       # CI/CD pipeline
  └── sync.yml                     # Git sync workflow
docs/
  ├── index.md                     # Documentation index
  ├── getting-started.md           # Quick start guide
  ├── architecture.md              # System architecture
  └── project-template.md          # Guidelines for projects
projects/                          # Placeholder for projects
  └── .gitkeep
scripts/
  ├── setup-domain.sh              # Domain initialization script
  └── validate-structure.sh        # Structure validation script
```

#### 1.4 Core Template Files

**CLAUDE.md:**
- Explain domain structure and purpose
- List CLI commands available
- Provide project guidelines
- Include troubleshooting section

**README.md:**
- Domain description and goals
- Quick start instructions for onboarding
- Directory structure overview
- Links to documentation

**domain.yaml:**
Template configuration with sections:
- `metadata`: domain name, description, version
- `settings`: python_version, test_framework, docs_tool
- `projects`: empty list (populated by CLI)
- `validation`: rules for structure checking

**GitHub Actions Workflows:**
- `ci.yml`: Run tests across all projects
- `sync.yml`: Optional workflow for batch operations

**Documentation Templates:**
- `docs/getting-started.md` — Step-by-step onboarding
- `docs/architecture.md` — System design documentation
- `docs/project-template.md` — Best practices for projects

#### 1.5 Post-Generation Hooks
Create `hooks/post_gen_project.py` to:
- Validate domain name format
- Initialize git repository
- Create initial commits for template files
- Display setup instructions

### Acceptance Criteria

- [ ] Repository created and initialized with cookiecutter structure
- [ ] cookiecutter.json contains all required variables with sensible defaults
- [ ] All template files exist and use correct Jinja2 syntax ({{ cookiecutter.domain_name }})
- [ ] Template successfully generates a valid domain structure
- [ ] Post-generation hooks execute without errors
- [ ] Generated domain has proper git initialization with initial commit
- [ ] README and CLAUDE.md files are well-documented and accurate

---

## Phase 2: CLI Foundation & Project Setup

### Objective
Establish the Python CLI project structure, Click framework integration, configuration loading, and project discovery engine.

### Deliverables

#### 2.1 Python Project Structure
Create `domain-generator` repository with:
```
domain-generator/
├── pyproject.toml                 # Project metadata and dependencies
├── README.md                       # CLI project overview
├── LICENSE
├── .github/workflows/
│   ├── tests.yml                  # Unit/integration test CI
│   └── publish.yml                # PyPI publishing workflow
├── src/
│   └── domain_generator/
│       ├── __init__.py            # Package initialization
│       ├── __main__.py            # CLI entry point
│       ├── cli.py                 # Click CLI group definition
│       ├── config.py              # Configuration loading
│       ├── discovery.py           # Project discovery engine
│       ├── models.py              # Data models (Domain, Project)
│       └── utils.py               # Utility functions
└── tests/
    ├── __init__.py
    ├── conftest.py                # pytest fixtures
    ├── test_config.py             # Config loading tests
    ├── test_discovery.py          # Discovery tests
    ├── test_cli_integration.py    # CLI integration tests
    └── fixtures/                  # Test data and templates
```

#### 2.2 pyproject.toml Configuration
- Name: `domain-generator`
- Python version requirement: `>=3.10`
- Dependencies:
  - `click>=8.0`
  - `cookiecutter>=2.0`
  - `pyyaml>=6.0`
  - `rich>=12.0` (for terminal UI)
  - `gitpython>=3.1` (for git operations)
- Dev dependencies:
  - `pytest>=7.0`
  - `pytest-cov`
  - `black`, `ruff`, `mypy` (linting/formatting)
- Entry point: `domain = domain_generator.cli:main`

#### 2.3 Click CLI Structure
Create `cli.py` with:
- `@click.group()` main function `cli()`
- Subcommand placeholders for all commands:
  - `init`
  - `convert`
  - `add-project`
  - `discover`
  - `sync`
  - `status`
  - `validate`
- Global options: `--config`, `--verbose`, `--help`
- Version option using `__version__`

#### 2.4 Configuration Loading (config.py)
Implement:
- `load_domain_config(path)` — Load domain.yaml from path
- `validate_config(config)` — Check required fields exist
- `get_domain_root()` — Find domain root by traversing up for domain.yaml
- `Config` dataclass with fields: name, description, projects, settings, metadata
- Graceful error handling with helpful messages for missing configs

#### 2.5 Project Discovery Engine (discovery.py)
Implement:
- `discover_projects(domain_root)` — Scan projects/ directory
- Filter for directories containing .git
- Extract project metadata (name, remote URL, branch)
- `ProjectInfo` dataclass with fields: name, path, remote_url, current_branch
- Return sorted list of discovered projects

#### 2.6 Models (models.py)
Define dataclasses:
- `Domain` — name, description, root_path, projects[], settings{}
- `Project` — name, path, remote_url, current_branch, status
- `DomainSettings` — python_version, test_framework, docs_tool

#### 2.7 Utilities (utils.py)
Implement helper functions:
- `ensure_directory(path)` — Create directory if missing
- `read_file(path)` — Safe file reading with error handling
- `write_file(path, content)` — Safe file writing
- `run_command(cmd)` — Execute shell commands with output capture
- `print_success(msg)`, `print_error(msg)`, `print_info(msg)` — Rich-based output

### Acceptance Criteria

- [ ] Project structure created with proper src/ layout
- [ ] pyproject.toml declares all dependencies and entry point
- [ ] CLI group defined with placeholder subcommands showing help text
- [ ] domain.yaml loading works from any subdirectory in a domain
- [ ] Project discovery correctly identifies git repositories
- [ ] All models created and properly typed
- [ ] Unit tests exist for config.py and discovery.py (70%+ coverage)
- [ ] `domain --version` and `domain --help` work correctly
- [ ] Installation via `pip install -e .` succeeds without errors

---

## Phase 3: Core Commands Implementation

### Objective
Implement the foundational commands: init, status, discover, and validate.

### Deliverables

#### 3.1 `domain init <name>` Command
Create `commands/init.py`:
- Accept domain name as required argument
- Optional flags:
  - `--description TEXT` — Domain description
  - `--author NAME` — Author name
  - `--output PATH` — Output directory (default: current directory)
  - `--no-git` — Skip git initialization
- Integration with cookiecutter:
  - Prompt for all template variables or use CLI flags
  - Call cookiecutter programmatically
  - Handle template not found with helpful error
  - Validate generated domain structure
  - Initialize git repo if `--no-git` not set
  - Create initial commit with all template files
- Output: Success message with domain path and next steps

#### 3.2 `domain discover` Command
Create `commands/discover.py`:
- Scan `projects/` directory in current domain
- Display each project with:
  - Name (directory name)
  - Remote URL if available
  - Current branch
  - Last commit (short hash + message)
- Output formats:
  - Default: Rich table format
  - `--json` flag for machine-readable output
  - `--verbose` for expanded information (commit count, tags)
- Handle missing projects/ directory gracefully

#### 3.3 `domain status` Command
Create `commands/status.py`:
- Show domain information:
  - Domain name, description, root path
  - Total project count
- For each project:
  - Name and path
  - Git status (clean/dirty)
  - Branch and remote
  - Pending commits (ahead/behind)
- Summary statistics:
  - Projects with uncommitted changes
  - Projects ahead/behind remote
  - Total commits across domain
- Output: Formatted table with color indicators using Rich

#### 3.4 `domain validate` Command
Create `commands/validate.py`:
- Check domain structure:
  - domain.yaml exists and is valid YAML
  - Required directories exist (projects/, docs/, .github/)
  - .gitignore is present
  - GitHub Actions workflows are valid YAML
- Validate domain.yaml content:
  - All required fields present (metadata, settings)
  - No invalid characters in domain name
  - All referenced projects exist
  - Projects in domain.yaml match discovered projects
- Report findings:
  - Errors (must-fix issues)
  - Warnings (recommended fixes)
  - Info (suggestions)
- Exit code: 0 for pass, 1 for errors, 2 for warnings only

#### 3.5 Command Integration
- Register all commands in `cli.py`
- Implement error handling with Try/Except blocks
- Use Click's error system for user-friendly messages
- Add `--verbose` flag to all commands for debugging output

### Acceptance Criteria

- [ ] `domain init my-domain` creates valid domain with all template files
- [ ] `domain discover` lists all projects in projects/ directory
- [ ] `domain status` shows accurate git status for all projects
- [ ] `domain validate` identifies structure issues and provides fixes
- [ ] All commands work from any directory within domain
- [ ] Error messages are clear and actionable
- [ ] Commands have proper help text (`domain <cmd> --help`)
- [ ] Integration tests cover happy path and error cases
- [ ] Commands output correctly formatted results (tables, JSON)

---

## Phase 4: Advanced Commands Implementation

### Objective
Implement convert, add-project, and sync commands for more complex domain operations.

### Deliverables

#### 4.1 `domain convert [path]` Command
Create `commands/convert.py`:
- Convert existing vault/directory into domain structure
- Detect existing structure types:
  - Obsidian vault (contains .obsidian/)
  - Git repository (contains .git/)
  - Regular directory
- Conversion process:
  - Create domain.yaml with metadata
  - Create required directories (docs/, scripts/, .github/)
  - Move/copy existing content to projects/ if applicable
  - Generate README and documentation
  - Initialize git if needed
- Optional flags:
  - `--force` — Overwrite existing domain.yaml
  - `--vault` — Treat as Obsidian vault
  - `--dry-run` — Show what would be done without modifying
- Validation post-conversion

#### 4.2 `domain add-project <url-or-path>` Command
Create `commands/add_project.py`:
- Accept git repository URL or local path
- If URL: Clone into projects/ directory
- If local path: Create symlink or copy to projects/
- Optional flags:
  - `--name NAME` — Custom project name (default: repo name)
  - `--branch BRANCH` — Checkout specific branch
  - `--clone-depth N` — Shallow clone with depth N
- Update domain.yaml with new project
- Validate project after adding
- Output: Project added confirmation with path and next steps

#### 4.3 `domain sync` Command
Create `commands/sync.py`:
- Batch git operations across all projects
- Subcommands (or modes):
  - `sync status` — Status of all projects
  - `sync pull` — Pull latest from all remotes
  - `sync push` — Push all local commits
  - `sync fetch` — Fetch from all remotes
  - `sync commit -m "msg"` — Commit changes in all dirty projects
- Options:
  - `--include PATTERN` — Only sync matching projects
  - `--exclude PATTERN` — Skip matching projects
  - `--parallel` — Use parallel execution (caution with credentials)
  - `--dry-run` — Show what would happen
- Error handling:
  - Continue on individual project failures
  - Report summary at end (successes/failures)
  - Exit code indicates overall success/failure
- Output: Progress bar and summary table

#### 4.4 Utility Modules for Advanced Commands
Create `git_utils.py`:
- `clone_repo(url, dest, branch, depth)` — Clone with options
- `get_repo_url(path)` — Extract remote URL
- `get_repo_branch(path)` — Get current branch
- `has_uncommitted_changes(path)` — Check git status
- `get_commit_ahead_behind(path)` — Get divergence count
- Batch operations with error collection

### Acceptance Criteria

- [ ] `domain convert /path/to/vault` creates valid domain from existing directory
- [ ] `domain add-project https://github.com/org/repo` clones and registers project
- [ ] `domain sync pull` updates all projects with latest remote changes
- [ ] All advanced commands have proper error handling and recovery
- [ ] Dry-run mode shows accurate preview of operations
- [ ] Integration tests cover clone failures, network issues, permission errors
- [ ] Commands provide progress feedback for long operations

---

## Phase 5: Testing & CI/CD Integration

### Objective
Implement comprehensive test coverage and GitHub Actions CI/CD pipelines.

### Deliverables

#### 5.1 Unit Tests
Create comprehensive test suite:
- `tests/test_config.py` — Config loading and validation
- `tests/test_discovery.py` — Project discovery logic
- `tests/test_models.py` — Data model validation
- `tests/test_utils.py` — Utility function tests
- Target: 80%+ code coverage

#### 5.2 Integration Tests
Create `tests/test_integration.py` and `tests/test_commands/`:
- `test_init_flow.py` — Full init -> validate flow
- `test_discover_flow.py` — Discovery with various project structures
- `test_status_flow.py` — Status aggregation accuracy
- `test_convert_flow.py` — Conversion from different source types
- Use pytest fixtures for temporary domains

#### 5.3 pytest Configuration
Create `tests/conftest.py`:
- Fixtures for temporary domains
- Fixtures for mock git repositories
- Fixtures for sample domain.yaml files
- Fixtures for CLI runner (Click's CliRunner)

#### 5.4 GitHub Actions CI Workflow
Create `.github/workflows/tests.yml`:
- Trigger on push to main, pull requests
- Matrix testing: Python 3.10, 3.11, 3.12
- Steps:
  - Checkout code
  - Set up Python
  - Install dependencies
  - Run linting (ruff, black check)
  - Run type checking (mypy)
  - Run pytest with coverage
  - Upload coverage to Codecov
  - Comment PR with coverage report
- Fail on coverage drop below threshold

#### 5.5 Package Publishing Workflow
Create `.github/workflows/publish.yml`:
- Trigger on release tags (v*)
- Build distribution packages
- Run tests before publishing
- Publish to PyPI
- Create GitHub release notes from changelog

#### 5.6 Test Data & Fixtures
Create `tests/fixtures/`:
- Sample domain templates
- Mock git repositories with various states
- Sample domain.yaml configurations
- Expected output samples for validation

### Acceptance Criteria

- [ ] All unit tests pass with 80%+ code coverage
- [ ] Integration tests cover main command flows
- [ ] pytest runs with `pytest` command
- [ ] Coverage report generated with `pytest --cov`
- [ ] GitHub Actions CI workflow triggers and passes
- [ ] All tests pass on Python 3.10, 3.11, 3.12
- [ ] Publishing workflow successfully packages application
- [ ] Package installable via `pip install domain-generator`

---

## Phase 6: Documentation & Polish

### Objective
Complete documentation, refine error messages, and prepare for release.

### Deliverables

#### 6.1 CLI Documentation
Update `README.md` in domain-generator repo:
- Project overview and use cases
- Installation instructions
- Quick start with examples
- All command documentation with examples
- Troubleshooting section
- Contributing guidelines

#### 6.2 Command Help Text
Enhance all Click commands:
- Detailed help for each command
- Example usage in help text
- Proper error messages with solutions
- Validation error messages with hints

#### 6.3 Configuration Documentation
Create `docs/configuration.md`:
- domain.yaml schema documentation
- All supported fields and types
- Example configurations
- Validation rules

#### 6.4 Tutorial Documentation
Create `docs/tutorial.md`:
- Step-by-step guide to create first domain
- Adding projects
- Common workflows
- Best practices

#### 6.5 API Documentation
Create `docs/api.md`:
- Module documentation
- Class and function signatures
- Usage examples for programmatic access

#### 6.6 Changelog & Versioning
Create `CHANGELOG.md`:
- Version history
- Features, fixes, breaking changes per version
- Semantic versioning scheme
- Release process documentation

#### 6.7 Code Quality
- Run black for formatting
- Run ruff for linting
- Run mypy for type checking
- Fix all linting issues
- Add docstrings to all public functions

### Acceptance Criteria

- [ ] README complete with installation and quick start
- [ ] All commands have clear help text
- [ ] domain.yaml schema fully documented
- [ ] Tutorial walks through creating and managing domain
- [ ] All docstrings follow Python conventions
- [ ] Code formatted with black
- [ ] All linting issues resolved
- [ ] Type hints complete for public APIs
- [ ] CHANGELOG.md documents all releases

---

## Implementation Order

The phases must be completed in order due to dependencies:

1. **Phase 1** (1-2 weeks) → Cookiecutter template must exist before CLI can use it
2. **Phase 2** (2-3 weeks) → CLI foundation required before implementing commands
3. **Phase 3** (2-3 weeks) → Core commands provide value; advanced commands build on them
4. **Phase 4** (2 weeks) → Advanced commands extend basic functionality
5. **Phase 5** (1-2 weeks) → Testing should happen throughout but formalized here
6. **Phase 6** (1 week) → Documentation polish at end

**Total estimated effort:** 10-15 weeks for one developer

---

## Success Metrics

- All acceptance criteria met for each phase
- 80%+ test coverage
- All tests passing on Python 3.10+
- Zero high-priority security issues
- Documentation complete and accurate
- Package successfully published to PyPI
- Clear error messages guide users to solutions
