# Domain Generator - Implementation Checklist

This checklist provides step-by-step actionable items for implementing the Domain Generator system. Each item specifies file paths, file contents, and validation commands. Work through each phase sequentially.

---

## PHASE 1: Cookiecutter Template Foundation

### 1.1 Repository Setup

- [ ] Create `domain-generator-cookiecutter` repository directory
  - Command: `mkdir -p domain-generator-cookiecutter && cd domain-generator-cookiecutter`
  - Validation: Directory exists

- [ ] Initialize git repository for cookiecutter
  - Command: `git init`
  - Validation: `.git/` directory exists

- [ ] Create `.gitignore` file for Python projects
  - Path: `domain-generator-cookiecutter/.gitignore`
  - Content: Standard Python gitignore (*.pyc, __pycache__, .venv, .DS_Store, etc.)
  - Validation: File created and contains Python-specific patterns

- [ ] Create `README.md` for template repository
  - Path: `domain-generator-cookiecutter/README.md`
  - Content: Explain this is a cookiecutter template for domain-generator
  - Validation: File exists and is readable

- [ ] Create `LICENSE` file
  - Path: `domain-generator-cookiecutter/LICENSE`
  - Content: MIT or Apache 2.0 license text
  - Validation: License file present

### 1.2 cookiecutter.json Configuration

- [ ] Create `cookiecutter.json` with template variables
  - Path: `domain-generator-cookiecutter/cookiecutter.json`
  - Content:
    ```json
    {
      "domain_name": "my-domain",
      "domain_description": "A domain for managing related projects",
      "author_name": "Your Name",
      "author_email": "you@example.com",
      "organization": "MyOrg",
      "github_org": "",
      "python_version": "3.10",
      "license": "MIT"
    }
    ```
  - Validation: Valid JSON syntax, all required fields present

### 1.3 Template Directory Structure - Root Level

- [ ] Create template root directory
  - Path: `domain-generator-cookiecutter/{{cookiecutter.domain_name}}/`
  - Validation: Directory exists with Jinja2 template syntax

- [ ] Create `CLAUDE.md` template file
  - Path: `domain-generator-cookiecutter/{{cookiecutter.domain_name}}/CLAUDE.md`
  - Content: Sections for domain overview, CLI commands, project guidelines, troubleshooting
  - Validation: File contains template variables like {{cookiecutter.domain_name}}

- [ ] Create `README.md` template file
  - Path: `domain-generator-cookiecutter/{{cookiecutter.domain_name}}/README.md`
  - Content: Domain description, quick start, directory structure overview
  - Validation: File contains proper template syntax

- [ ] Create `domain.yaml` template file
  - Path: `domain-generator-cookiecutter/{{cookiecutter.domain_name}}/domain.yaml`
  - Content: YAML with metadata, settings, projects sections using template variables
  - Validation: Valid YAML syntax with {{cookiecutter.*}} variables

- [ ] Create `.gitignore` for generated domain
  - Path: `domain-generator-cookiecutter/{{cookiecutter.domain_name}}/.gitignore`
  - Content: Python patterns, IDE files, OS files, build artifacts
  - Validation: File created

### 1.4 Template Directory Structure - Subdirectories

- [ ] Create `docs/` directory structure
  - Path: `domain-generator-cookiecutter/{{cookiecutter.domain_name}}/docs/`
  - Subdirs: Empty directory for documentation
  - Validation: Directory exists

- [ ] Create `docs/index.md` template
  - Path: `domain-generator-cookiecutter/{{cookiecutter.domain_name}}/docs/index.md`
  - Content: Documentation index and overview
  - Validation: File created

- [ ] Create `docs/getting-started.md` template
  - Path: `domain-generator-cookiecutter/{{cookiecutter.domain_name}}/docs/getting-started.md`
  - Content: Onboarding guide, first steps for new users
  - Validation: File created

- [ ] Create `docs/architecture.md` template
  - Path: `domain-generator-cookiecutter/{{cookiecutter.domain_name}}/docs/architecture.md`
  - Content: System design documentation template
  - Validation: File created

- [ ] Create `docs/project-template.md` template
  - Path: `domain-generator-cookiecutter/{{cookiecutter.domain_name}}/docs/project-template.md`
  - Content: Guidelines and best practices for projects in this domain
  - Validation: File created

- [ ] Create `projects/` directory with .gitkeep
  - Path: `domain-generator-cookiecutter/{{cookiecutter.domain_name}}/projects/.gitkeep`
  - Validation: Directory exists and .gitkeep present

- [ ] Create `scripts/` directory
  - Path: `domain-generator-cookiecutter/{{cookiecutter.domain_name}}/scripts/`
  - Validation: Directory exists

- [ ] Create `setup-domain.sh` helper script
  - Path: `domain-generator-cookiecutter/{{cookiecutter.domain_name}}/scripts/setup-domain.sh`
  - Content: Bash script for domain initialization setup
  - Validation: File created with executable permissions (chmod +x)

- [ ] Create `validate-structure.sh` helper script
  - Path: `domain-generator-cookiecutter/{{cookiecutter.domain_name}}/scripts/validate-structure.sh`
  - Content: Bash script to validate domain structure
  - Validation: File created with executable permissions

- [ ] Create `.github/workflows/` directory
  - Path: `domain-generator-cookiecutter/{{cookiecutter.domain_name}}/.github/workflows/`
  - Validation: Directory exists

- [ ] Create `ci.yml` GitHub Actions workflow
  - Path: `domain-generator-cookiecutter/{{cookiecutter.domain_name}}/.github/workflows/ci.yml`
  - Content: YAML workflow for running tests across projects
  - Validation: Valid YAML syntax

- [ ] Create `sync.yml` GitHub Actions workflow
  - Path: `domain-generator-cookiecutter/{{cookiecutter.domain_name}}/.github/workflows/sync.yml`
  - Content: YAML workflow for batch git operations
  - Validation: Valid YAML syntax

### 1.5 Post-Generation Hooks

- [ ] Create `hooks/` directory
  - Path: `domain-generator-cookiecutter/hooks/`
  - Validation: Directory exists

- [ ] Create `post_gen_project.py` hook
  - Path: `domain-generator-cookiecutter/hooks/post_gen_project.py`
  - Content: Python script that runs after cookiecutter generates domain
  - Tasks: Validate domain name, init git repo, create initial commit, display instructions
  - Validation: Script executes without errors

### 1.6 Phase 1 Validation

- [ ] Test cookiecutter template generation
  - Command: `cookiecutter domain-generator-cookiecutter --no-input`
  - Expected: New domain directory created with all files
  - Validation: Generated domain has all required files

- [ ] Verify template variables replaced
  - Command: `cat my-domain/domain.yaml`
  - Expected: {{cookiecutter.*}} variables replaced with actual values
  - Validation: No Jinja2 template syntax remaining

- [ ] Verify git initialization
  - Command: `cd my-domain && git log`
  - Expected: At least one initial commit
  - Validation: Git history exists

- [ ] Verify directory structure
  - Command: `find my-domain -type d | sort`
  - Expected: docs/, projects/, scripts/, .github/workflows/
  - Validation: All required directories present

---

## PHASE 2: CLI Foundation & Project Setup

### 2.1 Python Project Structure

- [ ] Create `domain-generator` repository directory
  - Command: `mkdir -p domain-generator && cd domain-generator`
  - Validation: Directory exists

- [ ] Initialize git repository
  - Command: `git init`
  - Validation: `.git/` directory exists

- [ ] Create `.gitignore` for Python CLI project
  - Path: `domain-generator/.gitignore`
  - Content: Python patterns, IDE, build, dist, egg-info, .coverage
  - Validation: File created

- [ ] Create `src/` directory structure
  - Path: `domain-generator/src/domain_generator/`
  - Command: `mkdir -p src/domain_generator`
  - Validation: Directories exist

- [ ] Create `src/domain_generator/__init__.py`
  - Path: `domain-generator/src/domain_generator/__init__.py`
  - Content: `__version__ = "0.1.0"` and package docstring
  - Validation: File created and importable

- [ ] Create `src/domain_generator/__main__.py`
  - Path: `domain-generator/src/domain_generator/__main__.py`
  - Content: Entry point that calls cli.main()
  - Validation: Can run `python -m domain_generator --help`

- [ ] Create `tests/` directory
  - Command: `mkdir -p tests`
  - Validation: Directory exists

- [ ] Create `tests/__init__.py`
  - Path: `domain-generator/tests/__init__.py`
  - Validation: Empty file created

- [ ] Create `tests/conftest.py`
  - Path: `domain-generator/tests/conftest.py`
  - Content: pytest fixtures (temporary domains, CLI runner, mock repos)
  - Validation: File created

### 2.2 pyproject.toml Configuration

- [ ] Create `pyproject.toml` with project metadata
  - Path: `domain-generator/pyproject.toml`
  - Content:
    ```toml
    [build-system]
    requires = ["setuptools>=45", "wheel"]
    build-backend = "setuptools.build_meta"

    [project]
    name = "domain-generator"
    version = "0.1.0"
    description = "CLI tool for domain lifecycle management"
    readme = "README.md"
    license = {text = "MIT"}
    authors = [{name = "Your Name", email = "you@example.com"}]
    requires-python = ">=3.10"
    dependencies = [
        "click>=8.0",
        "cookiecutter>=2.0",
        "pyyaml>=6.0",
        "rich>=12.0",
        "gitpython>=3.1"
    ]

    [project.optional-dependencies]
    dev = [
        "pytest>=7.0",
        "pytest-cov",
        "black",
        "ruff",
        "mypy"
    ]

    [project.scripts]
    domain = "domain_generator.cli:main"

    [tool.setuptools.packages.find]
    where = ["src"]
    ```
  - Validation: Valid TOML syntax, all dependencies listed

- [ ] Create `MANIFEST.in` for package data
  - Path: `domain-generator/MANIFEST.in`
  - Content: Include README, LICENSE, docs
  - Validation: File created

### 2.3 Click CLI Structure

- [ ] Create `src/domain_generator/cli.py`
  - Path: `domain-generator/src/domain_generator/cli.py`
  - Content: Click group with main() function
  - Commands (placeholder stubs):
    - `init` → init_command()
    - `convert` → convert_command()
    - `add-project` → add_project_command()
    - `discover` → discover_command()
    - `sync` → sync_command()
    - `status` → status_command()
    - `validate` → validate_command()
  - Global options: `--version`, `--verbose`, `--help`
  - Validation: `domain --help` shows all commands

- [ ] Verify Click installation
  - Command: `python -c "import click; print(click.__version__)"`
  - Expected: Version number printed
  - Validation: Click importable

### 2.4 Configuration Loading

- [ ] Create `src/domain_generator/config.py`
  - Path: `domain-generator/src/domain_generator/config.py`
  - Functions:
    - `load_domain_config(path: Path) -> dict` — Load domain.yaml
    - `validate_config(config: dict) -> bool` — Validate required fields
    - `get_domain_root() -> Path` — Find domain root by traversing up
    - `Config` dataclass with: name, description, projects, settings, metadata
  - Validation: File created

- [ ] Test config loading
  - Command: `python -c "from domain_generator.config import load_domain_config; print('OK')"`
  - Expected: No import errors
  - Validation: Module importable

### 2.5 Project Discovery Engine

- [ ] Create `src/domain_generator/discovery.py`
  - Path: `domain-generator/src/domain_generator/discovery.py`
  - Functions:
    - `discover_projects(domain_root: Path) -> List[ProjectInfo]` — Scan projects/
    - `ProjectInfo` dataclass: name, path, remote_url, current_branch
  - Implementation:
    - Scan projects/ directory
    - Filter for .git directories
    - Extract git remote URL and branch
    - Return sorted list
  - Validation: File created

- [ ] Test discovery module
  - Command: `python -c "from domain_generator.discovery import discover_projects; print('OK')"`
  - Expected: No import errors
  - Validation: Module importable

### 2.6 Models and Data Classes

- [ ] Create `src/domain_generator/models.py`
  - Path: `domain-generator/src/domain_generator/models.py`
  - Classes:
    - `Domain` dataclass: name, description, root_path, projects, settings
    - `Project` dataclass: name, path, remote_url, current_branch, status
    - `DomainSettings` dataclass: python_version, test_framework, docs_tool
  - Add validation methods if needed
  - Validation: File created

- [ ] Test models
  - Command: `python -c "from domain_generator.models import Domain, Project; print('OK')"`
  - Expected: No import errors
  - Validation: Models importable

### 2.7 Utility Functions

- [ ] Create `src/domain_generator/utils.py`
  - Path: `domain-generator/src/domain_generator/utils.py`
  - Functions:
    - `ensure_directory(path: Path) -> Path`
    - `read_file(path: Path) -> str`
    - `write_file(path: Path, content: str) -> None`
    - `run_command(cmd: List[str]) -> Tuple[str, str, int]` (stdout, stderr, returncode)
    - `print_success(msg: str)`, `print_error(msg: str)`, `print_info(msg: str)` — Rich output
  - Validation: File created

- [ ] Test utils
  - Command: `python -c "from domain_generator.utils import print_success; print_success('OK')"`
  - Expected: Green "OK" message printed
  - Validation: Rich output working

### 2.8 Phase 2 Integration Testing

- [ ] Create `tests/test_config.py`
  - Path: `domain-generator/tests/test_config.py`
  - Tests:
    - test_load_domain_config_valid
    - test_load_domain_config_missing
    - test_validate_config_required_fields
    - test_get_domain_root
  - Validation: `pytest tests/test_config.py` passes

- [ ] Create `tests/test_discovery.py`
  - Path: `domain-generator/tests/test_discovery.py`
  - Tests:
    - test_discover_projects_empty
    - test_discover_projects_with_git_repos
    - test_discover_projects_filtering
  - Validation: `pytest tests/test_discovery.py` passes

- [ ] Install package in development mode
  - Command: `pip install -e .`
  - Validation: Package installed, `domain --help` works

- [ ] Verify version command
  - Command: `domain --version`
  - Expected: Version number printed
  - Validation: Version output matches __init__.py

- [ ] Run all Phase 2 tests
  - Command: `pytest tests/ -v`
  - Expected: All tests pass
  - Validation: Test output shows passing tests

---

## PHASE 3: Core Commands Implementation

### 3.1 Domain Init Command

- [ ] Create `src/domain_generator/commands/` directory
  - Command: `mkdir -p src/domain_generator/commands`
  - Validation: Directory exists

- [ ] Create `src/domain_generator/commands/__init__.py`
  - Path: `domain-generator/src/domain_generator/commands/__init__.py`
  - Content: Empty init file
  - Validation: File created

- [ ] Create `src/domain_generator/commands/init.py`
  - Path: `domain-generator/src/domain_generator/commands/init.py`
  - Content: Click command for `domain init <name>`
  - Options:
    - `--description TEXT`
    - `--author NAME`
    - `--output PATH`
    - `--no-git` flag
  - Implementation:
    - Call cookiecutter programmatically
    - Validate generated domain
    - Initialize git if not --no-git
    - Display success message
  - Validation: Function created

- [ ] Register init command in `cli.py`
  - Edit: `domain-generator/src/domain_generator/cli.py`
  - Add: `@cli.command()` decorator above init.py imports
  - Validation: `domain init --help` shows command help

- [ ] Test init command
  - Command: `domain init test-domain --author "Test" --description "Test Domain"`
  - Expected: Directory created with domain structure
  - Validation: `ls test-domain/` shows domain.yaml, docs/, projects/, etc.

- [ ] Verify git initialization
  - Command: `cd test-domain && git log`
  - Expected: Initial commit exists
  - Validation: Commit message contains "Initial domain"

### 3.2 Domain Discover Command

- [ ] Create `src/domain_generator/commands/discover.py`
  - Path: `domain-generator/src/domain_generator/commands/discover.py`
  - Content: Click command for `domain discover`
  - Options:
    - `--json` flag for machine-readable output
    - `--verbose` for expanded info
  - Implementation:
    - Call discover_projects()
    - Format output with Rich table
    - Show: name, remote URL, branch, last commit
  - Validation: Function created

- [ ] Register discover command in `cli.py`
  - Edit: `domain-generator/src/domain_generator/cli.py`
  - Add discover to command imports and registration
  - Validation: `domain discover --help` works

- [ ] Create test domain with sample projects for testing
  - Command: `domain init discover-test && cd discover-test`
  - Create sample project: `mkdir -p projects/sample && cd projects/sample && git init`
  - Validation: Sample project structure ready

- [ ] Test discover command
  - Command: `domain discover`
  - Expected: Table output with sample project listed
  - Validation: Output shows project name and git info

- [ ] Test JSON output
  - Command: `domain discover --json`
  - Expected: Valid JSON with project details
  - Validation: JSON parseable with `jq`

### 3.3 Domain Status Command

- [ ] Create `src/domain_generator/commands/status.py`
  - Path: `domain-generator/src/domain_generator/commands/status.py`
  - Content: Click command for `domain status`
  - Implementation:
    - Load domain.yaml
    - Scan all projects
    - Get git status for each
    - Format with Rich table showing:
      - Domain info (name, path, project count)
      - Per-project: name, status, branch, remote, ahead/behind
    - Summary statistics
  - Validation: Function created

- [ ] Register status command in `cli.py`
  - Edit: `domain-generator/src/domain_generator/cli.py`
  - Add status to command imports and registration
  - Validation: `domain status --help` works

- [ ] Test status command
  - Command: `cd discover-test && domain status`
  - Expected: Table showing domain and project status
  - Validation: Output shows correct git status

- [ ] Test with uncommitted changes
  - Command: `cd discover-test/projects/sample && echo "test" > file.txt && cd ../../.. && domain status`
  - Expected: Status shows project as "dirty" or "modified"
  - Validation: Uncommitted changes detected

### 3.4 Domain Validate Command

- [ ] Create `src/domain_generator/commands/validate.py`
  - Path: `domain-generator/src/domain_generator/commands/validate.py`
  - Content: Click command for `domain validate`
  - Checks:
    - domain.yaml exists and valid YAML
    - Required directories exist
    - .gitignore present
    - GitHub Actions workflows valid YAML
    - domain.yaml required fields
    - Project references match discovered projects
  - Output:
    - Errors (red), Warnings (yellow), Info (blue)
    - Exit code: 0 (pass), 1 (errors), 2 (warnings only)
  - Validation: Function created

- [ ] Register validate command in `cli.py`
  - Edit: `domain-generator/src/domain_generator/cli.py`
  - Add validate to command imports and registration
  - Validation: `domain validate --help` works

- [ ] Test validate on valid domain
  - Command: `cd discover-test && domain validate`
  - Expected: "Domain structure valid" message
  - Validation: Exit code 0

- [ ] Test validate with missing file
  - Command: `cd discover-test && rm domain.yaml && domain validate`
  - Expected: Error about missing domain.yaml
  - Validation: Exit code 1

### 3.5 Integration Tests for Phase 3

- [ ] Create `tests/test_commands/` directory
  - Command: `mkdir -p tests/test_commands`
  - Validation: Directory exists

- [ ] Create `tests/test_commands/__init__.py`
  - Path: `domain-generator/tests/test_commands/__init__.py`
  - Validation: File created

- [ ] Create `tests/test_commands/test_init.py`
  - Path: `domain-generator/tests/test_commands/test_init.py`
  - Tests:
    - test_init_creates_domain_directory
    - test_init_validates_domain_name
    - test_init_initializes_git_repo
    - test_init_generates_all_files
  - Validation: `pytest tests/test_commands/test_init.py` passes

- [ ] Create `tests/test_commands/test_discover.py`
  - Path: `domain-generator/tests/test_commands/test_discover.py`
  - Tests:
    - test_discover_lists_projects
    - test_discover_json_output
    - test_discover_empty_projects
  - Validation: `pytest tests/test_commands/test_discover.py` passes

- [ ] Create `tests/test_commands/test_status.py`
  - Path: `domain-generator/tests/test_commands/test_status.py`
  - Tests:
    - test_status_shows_domain_info
    - test_status_shows_project_status
    - test_status_detects_dirty_repos
  - Validation: `pytest tests/test_commands/test_status.py` passes

- [ ] Create `tests/test_commands/test_validate.py`
  - Path: `domain-generator/tests/test_commands/test_validate.py`
  - Tests:
    - test_validate_valid_domain
    - test_validate_missing_yaml
    - test_validate_missing_directories
  - Validation: `pytest tests/test_commands/test_validate.py` passes

- [ ] Run all Phase 3 tests
  - Command: `pytest tests/test_commands/ -v`
  - Expected: All tests pass
  - Validation: No failures

---

## PHASE 4: Advanced Commands Implementation

### 4.1 Convert Command

- [ ] Create `src/domain_generator/commands/convert.py`
  - Path: `domain-generator/src/domain_generator/commands/convert.py`
  - Content: Click command for `domain convert [path]`
  - Options:
    - `--force` flag
    - `--vault` flag for Obsidian detection
    - `--dry-run` flag
  - Implementation:
    - Detect existing structure (.obsidian/, .git/, etc.)
    - Create domain structure
    - Move/copy existing content
    - Generate domain.yaml
    - Initialize git if needed
    - Validate result
  - Validation: Function created

- [ ] Create `src/domain_generator/vault_utils.py`
  - Path: `domain-generator/src/domain_generator/vault_utils.py`
  - Functions:
    - `detect_vault(path: Path) -> bool`
    - `detect_git_repo(path: Path) -> bool`
    - `is_domain(path: Path) -> bool`
  - Validation: File created

- [ ] Register convert command in `cli.py`
  - Edit: `domain-generator/src/domain_generator/cli.py`
  - Add convert to command imports and registration
  - Validation: `domain convert --help` works

- [ ] Test convert on directory
  - Create test directory: `mkdir -p test-vault && cd test-vault && echo "content" > file.md`
  - Command: `domain convert . --dry-run`
  - Expected: Shows what would be converted without modifying
  - Validation: Original files untouched

- [ ] Test convert creates domain
  - Command: `domain convert . --force`
  - Expected: domain.yaml created, structure organized
  - Validation: `domain validate` passes

### 4.2 Add Project Command

- [ ] Create `src/domain_generator/commands/add_project.py`
  - Path: `domain-generator/src/domain_generator/commands/add_project.py`
  - Content: Click command for `domain add-project <url-or-path>`
  - Options:
    - `--name NAME` for custom name
    - `--branch BRANCH` for specific branch
    - `--clone-depth N` for shallow clone
  - Implementation:
    - Detect if URL or local path
    - Clone or copy to projects/
    - Update domain.yaml
    - Validate project
  - Validation: Function created

- [ ] Create `src/domain_generator/git_utils.py`
  - Path: `domain-generator/src/domain_generator/git_utils.py`
  - Functions:
    - `clone_repo(url, dest, branch, depth)`
    - `get_repo_url(path) -> str`
    - `get_repo_branch(path) -> str`
    - `has_uncommitted_changes(path) -> bool`
    - `get_commit_ahead_behind(path) -> Tuple[int, int]`
  - Validation: File created

- [ ] Register add-project command in `cli.py`
  - Edit: `domain-generator/src/domain_generator/cli.py`
  - Add add-project to command imports and registration
  - Validation: `domain add-project --help` works

- [ ] Test add-project with URL
  - Command: `cd discover-test && domain add-project https://github.com/user/repo --name test-repo`
  - Note: May need test repo or mock
  - Expected: Project directory created in projects/
  - Validation: `domain discover` lists new project

- [ ] Test add-project with local path
  - Command: `mkdir local-project && domain add-project ./local-project --name local`
  - Expected: Project added to domain
  - Validation: Project appears in discover output

### 4.3 Sync Command

- [ ] Create `src/domain_generator/commands/sync.py`
  - Path: `domain-generator/src/domain_generator/commands/sync.py`
  - Content: Click command for `domain sync <operation>`
  - Operations (subcommands or modes):
    - `pull` — Pull from all remotes
    - `push` — Push all commits
    - `fetch` — Fetch from all remotes
    - `commit -m "msg"` — Commit in all dirty projects
  - Options:
    - `--include PATTERN`
    - `--exclude PATTERN`
    - `--parallel` flag
    - `--dry-run` flag
  - Implementation:
    - Discover all projects
    - Execute operation on each
    - Collect errors
    - Report summary
  - Validation: Function created

- [ ] Register sync command in `cli.py`
  - Edit: `domain-generator/src/domain_generator/cli.py`
  - Add sync to command imports and registration
  - Validation: `domain sync --help` works

- [ ] Test sync fetch
  - Command: `cd discover-test && domain sync fetch --dry-run`
  - Expected: Shows what would be fetched without executing
  - Validation: No actual fetch happens

- [ ] Test sync status aggregation
  - Command: `cd discover-test && domain sync status`
  - Expected: Shows status of all projects
  - Validation: Output lists all projects with status

### 4.4 Phase 4 Tests

- [ ] Create `tests/test_commands/test_convert.py`
  - Path: `domain-generator/tests/test_commands/test_convert.py`
  - Tests:
    - test_convert_directory_to_domain
    - test_convert_dry_run
    - test_convert_creates_valid_domain
  - Validation: `pytest tests/test_commands/test_convert.py` passes

- [ ] Create `tests/test_commands/test_add_project.py`
  - Path: `domain-generator/tests/test_commands/test_add_project.py`
  - Tests:
    - test_add_project_from_path
    - test_add_project_updates_yaml
    - test_add_project_custom_name
  - Validation: `pytest tests/test_commands/test_add_project.py` passes

- [ ] Create `tests/test_commands/test_sync.py`
  - Path: `domain-generator/tests/test_commands/test_sync.py`
  - Tests:
    - test_sync_fetch_dry_run
    - test_sync_status_aggregation
    - test_sync_include_exclude_patterns
  - Validation: `pytest tests/test_commands/test_sync.py` passes

- [ ] Run all Phase 4 tests
  - Command: `pytest tests/test_commands/ -v`
  - Expected: Phase 4 tests pass
  - Validation: No failures

---

## PHASE 5: Testing & CI/CD Integration

### 5.1 Comprehensive Test Coverage

- [ ] Create `tests/test_models.py`
  - Path: `domain-generator/tests/test_models.py`
  - Tests: Dataclass instantiation, validation
  - Validation: `pytest tests/test_models.py` passes

- [ ] Create `tests/test_utils.py`
  - Path: `domain-generator/tests/test_utils.py`
  - Tests: File I/O, command execution, output formatting
  - Validation: `pytest tests/test_utils.py` passes

- [ ] Create `tests/test_git_utils.py`
  - Path: `domain-generator/tests/test_git_utils.py`
  - Tests: Git operations, repo detection
  - Validation: `pytest tests/test_git_utils.py` passes

- [ ] Create `tests/fixtures/` directory with test data
  - Command: `mkdir -p tests/fixtures`
  - Create sample domains, project templates, YAML files
  - Validation: Fixture files exist

- [ ] Run coverage report
  - Command: `pytest --cov=src/domain_generator tests/`
  - Expected: Coverage report shows 80%+ coverage
  - Validation: Coverage percentage meets threshold

- [ ] Run all tests
  - Command: `pytest tests/ -v --cov=src/domain_generator`
  - Expected: All tests pass
  - Validation: No failures or warnings

### 5.2 Code Quality Checks

- [ ] Install linting tools
  - Command: `pip install black ruff mypy`
  - Validation: Tools installed

- [ ] Format code with black
  - Command: `black src/ tests/`
  - Expected: Code reformatted
  - Validation: No changes needed on second run

- [ ] Check linting with ruff
  - Command: `ruff check src/ tests/`
  - Expected: No violations (or documented exceptions)
  - Validation: Lint report clean

- [ ] Check type hints with mypy
  - Command: `mypy src/`
  - Expected: No type errors
  - Validation: Type checking passes

### 5.3 GitHub Actions CI Workflow

- [ ] Create `.github/workflows/tests.yml`
  - Path: `domain-generator/.github/workflows/tests.yml`
  - Content:
    ```yaml
    name: Tests
    on: [push, pull_request]
    jobs:
      test:
        runs-on: ubuntu-latest
        strategy:
          matrix:
            python-version: ["3.10", "3.11", "3.12"]
        steps:
          - uses: actions/checkout@v3
          - uses: actions/setup-python@v4
            with:
              python-version: ${{ matrix.python-version }}
          - run: pip install -e ".[dev]"
          - run: black --check src/ tests/
          - run: ruff check src/ tests/
          - run: mypy src/
          - run: pytest --cov=src/domain_generator
    ```
  - Validation: File created with valid YAML

- [ ] Verify workflow syntax
  - Command: `python -m yaml tests/.github/workflows/tests.yml` (or manual review)
  - Expected: No YAML syntax errors
  - Validation: Workflow valid

- [ ] Create `.github/workflows/publish.yml`
  - Path: `domain-generator/.github/workflows/publish.yml`
  - Content: Build and publish to PyPI on release tags
  - Validation: File created

### 5.4 Package Distribution

- [ ] Build source distribution
  - Command: `python -m build --sdist`
  - Expected: dist/domain-generator-0.1.0.tar.gz created
  - Validation: Archive exists

- [ ] Build wheel distribution
  - Command: `python -m build --wheel`
  - Expected: dist/domain_generator-0.1.0-py3-none-any.whl created
  - Validation: Wheel exists

- [ ] Test package installation from dist
  - Command: `pip install dist/domain_generator-0.1.0-py3-none-any.whl`
  - Expected: Package installs
  - Validation: `domain --version` works

- [ ] Create CHANGELOG.md
  - Path: `domain-generator/CHANGELOG.md`
  - Content: Version history with features, fixes, breaking changes
  - Validation: File created

### 5.5 Phase 5 Validation

- [ ] All unit tests pass
  - Command: `pytest tests/unit/`
  - Expected: All pass
  - Validation: No failures

- [ ] All integration tests pass
  - Command: `pytest tests/integration/`
  - Expected: All pass
  - Validation: No failures

- [ ] Code coverage 80%+
  - Command: `pytest --cov=src/domain_generator`
  - Expected: Coverage report shows >= 80%
  - Validation: Threshold met

- [ ] All linting checks pass
  - Command: `black --check . && ruff check . && mypy src/`
  - Expected: All pass
  - Validation: No issues

- [ ] Package builds successfully
  - Command: `python -m build`
  - Expected: Both sdist and wheel created
  - Validation: Distributions in dist/

---

## PHASE 6: Documentation & Polish

### 6.1 README Documentation

- [ ] Create comprehensive `README.md` for CLI project
  - Path: `domain-generator/README.md`
  - Sections:
    - Overview and use cases
    - Installation (pip install)
    - Quick start with examples
    - All commands with examples
    - Configuration documentation
    - Troubleshooting
    - Contributing guidelines
  - Validation: File created and readable

### 6.2 Command Help Text

- [ ] Enhance all Click commands with detailed help
  - Files: All files in `src/domain_generator/commands/`
  - Add: `@click.command(help="...")` with full description
  - Add: Examples in help text where possible
  - Validation: `domain <cmd> --help` shows detailed help

- [ ] Add validation error messages
  - Files: All command files
  - Content: User-friendly error messages with solutions
  - Validation: Running with invalid args shows helpful errors

### 6.3 Configuration Documentation

- [ ] Create `docs/configuration.md`
  - Path: `domain-generator/docs/configuration.md`
  - Content:
    - domain.yaml schema with all fields
    - Type information for each field
    - Example configurations
    - Validation rules
    - Comments on best practices
  - Validation: File created

### 6.4 Tutorial Documentation

- [ ] Create `docs/tutorial.md`
  - Path: `domain-generator/docs/tutorial.md`
  - Content:
    - Step-by-step: create first domain
    - Step-by-step: add projects
    - Common workflows (sync, status, validate)
    - Best practices for domain organization
    - Troubleshooting common issues
  - Validation: File created

- [ ] Create `docs/api.md`
  - Path: `domain-generator/docs/api.md`
  - Content: Module documentation, class signatures, usage examples
  - Validation: File created

### 6.5 Code Quality Polish

- [ ] Add docstrings to all public functions
  - Files: All .py files in src/domain_generator/
  - Format: Google-style docstrings with Args, Returns, Raises
  - Validation: All public functions have docstrings

- [ ] Verify type hints throughout codebase
  - Command: `mypy src/ --strict`
  - Expected: All strict type checking passes
  - Validation: No type errors

- [ ] Final code formatting
  - Command: `black src/ tests/ && ruff check src/ tests/ --fix`
  - Validation: All formatting applied

### 6.6 Changelog Creation

- [ ] Create `CHANGELOG.md` with version history
  - Path: `domain-generator/CHANGELOG.md`
  - Sections for each version with:
    - Features (new functionality)
    - Fixes (bug fixes)
    - Changes (breaking changes, deprecations)
    - Dependencies (updated dependencies)
  - Validation: File created and formatted

- [ ] Update `__init__.py` version
  - File: `src/domain_generator/__init__.py`
  - Content: Ensure version matches CHANGELOG
  - Validation: Versions consistent

### 6.7 License and Contributing

- [ ] Create `LICENSE` file
  - Path: `domain-generator/LICENSE`
  - Content: MIT or Apache 2.0 text
  - Validation: File created

- [ ] Create `CONTRIBUTING.md`
  - Path: `domain-generator/CONTRIBUTING.md`
  - Content:
    - How to contribute
    - Development setup
    - Running tests
    - Code style guidelines
    - PR process
  - Validation: File created

### 6.8 Final Quality Assurance

- [ ] Run all tests one final time
  - Command: `pytest tests/ -v`
  - Expected: All pass
  - Validation: No failures

- [ ] Check code coverage one final time
  - Command: `pytest --cov=src/domain_generator --cov-report=term-missing`
  - Expected: 80%+ coverage with report
  - Validation: Coverage acceptable

- [ ] Run all linting checks
  - Command: `black --check src/ tests/ && ruff check src/ tests/ && mypy src/`
  - Expected: All pass
  - Validation: Code quality verified

- [ ] Verify package installation
  - Command: `pip uninstall domain-generator -y && pip install -e .`
  - Then: `domain --version && domain --help`
  - Expected: All works correctly
  - Validation: Package installable and functional

- [ ] Verify CLI works end-to-end
  - Commands:
    - `domain init test-final-domain`
    - `cd test-final-domain`
    - `domain discover`
    - `domain status`
    - `domain validate`
  - Expected: All commands succeed with proper output
  - Validation: End-to-end workflow functional

### 6.9 Phase 6 Completion

- [ ] All documentation complete and reviewed
  - Files: README.md, docs/*, CONTRIBUTING.md
  - Validation: Documentation readable and accurate

- [ ] All code comments and docstrings in place
  - Validation: Code well-documented

- [ ] All linting and type checking passes
  - Validation: `black`, `ruff`, `mypy` all pass

- [ ] All tests pass with 80%+ coverage
  - Validation: `pytest` output clean

- [ ] Package builds and installs correctly
  - Validation: `pip install .` succeeds

- [ ] CLI works for all major workflows
  - Validation: Manual testing confirms functionality

---

## Final Validation Checklist

- [ ] Repository: `domain-generator-cookiecutter` complete and working
  - `cookiecutter domain-generator-cookiecutter` generates valid domains

- [ ] Repository: `domain-generator` complete and working
  - `pip install domain-generator` installs successfully
  - All commands (`init`, `discover`, `status`, `validate`, `convert`, `add-project`, `sync`) work

- [ ] Tests: 80%+ coverage, all passing
  - `pytest` shows all tests passing

- [ ] CI/CD: GitHub Actions workflows configured
  - `.github/workflows/tests.yml` runs on push/PR
  - `.github/workflows/publish.yml` ready for releases

- [ ] Documentation: Complete and accurate
  - README.md, docs/*, CHANGELOG.md all present

- [ ] Code Quality: Meets standards
  - `black`, `ruff`, `mypy` all pass
  - All docstrings in place

- [ ] Package: Ready for distribution
  - Builds with `python -m build`
  - Installable via `pip install`
  - Can be published to PyPI

---

## Total Item Count
This checklist contains approximately 250+ actionable items covering the complete implementation from zero to a production-ready system.
