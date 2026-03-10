# API Reference

This document covers the public Python API for Domain Generator's core modules.

## domain_generator.core.config

Configuration loading, saving, and validation.

### DomainConfig

```python
@dataclass
class DomainConfig:
    name: str
    description: str = ""
    author: str = ""
    organization: str = ""
    created: str = ""
    last_updated: str = ""
    extra_fields: dict = field(default_factory=dict)
```

Dataclass representing domain configuration. The `extra_fields` dict holds any
additional YAML keys not part of the standard schema.

**Methods:**

- `to_dict() -> dict` -- Convert to a plain dictionary, merging `extra_fields`
  into the top level.

### load_config

```python
def load_config(path: Path | str) -> Optional[DomainConfig]
```

Load and parse a `domain.yaml` file. Returns `None` if the file does not exist
or contains invalid data. Raises `yaml.YAMLError` for malformed YAML.

### save_config

```python
def save_config(path: Path | str, config: DomainConfig) -> bool
```

Write a `DomainConfig` to a YAML file. Returns `True` on success.

### validate_config

```python
def validate_config(config: DomainConfig) -> tuple[bool, list[str]]
```

Validate a configuration object. Returns a tuple of `(is_valid, errors)` where
`errors` is a list of human-readable validation messages.

### create_default_config

```python
def create_default_config(name: str, **kwargs) -> DomainConfig
```

Create a `DomainConfig` with default values. Sets `created` and `last_updated`
to the current date unless overridden via `kwargs`.

---

## domain_generator.core.discovery

Project discovery and information gathering.

### Project

```python
@dataclass
class Project:
    name: str
    path: Path
    remote_url: Optional[str]
    branch: str
    is_dirty: bool
    ahead: int
    behind: int
```

Represents a Git project within a domain.

**Properties:**

- `status_symbol -> str` -- Single character status indicator:
  `!` (dirty), `^` (ahead), `v` (behind), `.` (clean).
- `status_description -> str` -- Human-readable status string such as
  `"clean"`, `"dirty"`, `"ahead +2"`, `"behind -1"`, or `"diverged (+1/-2)"`.

### discover_projects

```python
def discover_projects(domain_path: Path | str) -> list[Project]
```

Scan the `projects/` directory for Git repositories. Returns a sorted list of
`Project` objects. Skips directories that are not Git repos or that raise
`GitError`.

### get_project_info

```python
def get_project_info(project_path: Path | str) -> Project
```

Gather Git information for a single project directory. Raises `GitError` if
Git operations fail.

---

## domain_generator.core.domain

High-level domain model.

### DomainError

```python
class DomainError(Exception)
```

Raised when a domain path does not exist or is not a valid domain.

### Domain

```python
class Domain:
    def __init__(self, path: Path | str)
```

Represents a domain workspace. Raises `DomainError` if the path does not exist
or lacks a `domain.yaml` file.

**Properties:**

- `config -> Optional[DomainConfig]` -- Load and return the domain configuration.
- `projects -> list[Project]` -- Discover and return all projects.
- `is_valid -> bool` -- Check if all required directories and files are present.

**Methods:**

- `validate() -> tuple[bool, list[str]]` -- Validate domain structure and
  configuration. Returns `(is_valid, issues)`. Checks for required directories
  (`docs`, `content`, `notes`, `projects`, `.domain`), required files
  (`domain.yaml`, `CLAUDE.md`, `.gitignore`), `.gitignore` content, and
  `docs/templates` directory.

- `status() -> dict` -- Get domain status including name, description, path,
  validity, project count, document/content/note counts, and project list.

---

## domain_generator.core.git_ops

Git operation helpers. All functions accept `Path | str` for paths.

### GitError

```python
class GitError(Exception)
```

Raised when a Git subprocess command fails.

### Functions

| Function                              | Description                                      |
|---------------------------------------|--------------------------------------------------|
| `is_git_repo(path) -> bool`          | Check if path contains a `.git` directory        |
| `git_init(path) -> None`             | Initialize a new Git repository                  |
| `git_clone(url, dest) -> None`       | Clone a repository to a destination path         |
| `git_fetch(path) -> None`            | Fetch from the remote                            |
| `git_pull(path) -> None`             | Pull from the remote                             |
| `git_push(path) -> None`             | Push to the remote                               |
| `git_status(path) -> dict`           | Get status: `is_clean`, `ahead`, `behind`, `branch` |
| `get_remote_url(path) -> Optional[str]` | Get the `origin` remote URL, or `None`        |

All functions that modify or query Git state raise `GitError` on failure,
except `get_remote_url` which returns `None` if no remote is configured.
