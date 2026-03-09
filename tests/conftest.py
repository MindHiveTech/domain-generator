"""Shared pytest fixtures."""

import subprocess
from pathlib import Path

import pytest

from domain_generator.core.config import create_default_config, save_config
from domain_generator.core.git_ops import git_init
from domain_generator.utils.paths import ensure_dir


def _init_git_repo(path: Path) -> None:
    """Initialize a git repo with an initial commit."""
    git_init(path)
    # Create an initial commit so branch operations work
    (path / "README.md").write_text("# Test\n")
    subprocess.run(
        ["git", "config", "user.email", "test@test.local"],
        cwd=path,
        check=True,
    )
    subprocess.run(
        ["git", "config", "user.name", "Test User"],
        cwd=path,
        check=True,
    )
    subprocess.run(
        ["git", "add", "."],
        cwd=path,
        check=True,
    )
    subprocess.run(
        ["git", "commit", "-m", "Initial commit"],
        cwd=path,
        check=True,
    )


@pytest.fixture
def tmp_domain(tmp_path: Path) -> Path:
    """Create a temporary domain directory.

    Returns a Path to a valid, empty domain.
    """
    domain_path = tmp_path / "test_domain"
    domain_path.mkdir()

    # Create directory structure
    for subdir in ["docs", "content", "notes", "projects", ".domain"]:
        ensure_dir(domain_path / subdir)

    # Create docs/templates
    ensure_dir(domain_path / "docs" / "templates")

    # Create domain.yaml
    config = create_default_config("Test Domain")
    save_config(domain_path / "domain.yaml", config)

    # Create CLAUDE.md
    (domain_path / "CLAUDE.md").write_text("# Test Domain\n")

    # Create .gitignore
    (domain_path / ".gitignore").write_text("projects/*/\n")

    return domain_path


@pytest.fixture
def tmp_domain_with_project(tmp_domain: Path) -> tuple[Path, Path]:
    """Create a temporary domain with one project.

    Returns a tuple of (domain_path, project_path).
    """
    project_path = tmp_domain / "projects" / "test_project"
    project_path.mkdir(parents=True)

    # Initialize git repo with initial commit
    _init_git_repo(project_path)

    return tmp_domain, project_path


@pytest.fixture
def tmp_git_repo(tmp_path: Path) -> Path:
    """Create a temporary git repository.

    Returns path to the repo.
    """
    repo_path = tmp_path / "test_repo"
    repo_path.mkdir()
    _init_git_repo(repo_path)
    return repo_path
