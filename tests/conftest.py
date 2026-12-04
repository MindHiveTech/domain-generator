"""Shared pytest fixtures."""

import subprocess
from pathlib import Path

import pytest

from domain_generator.core.config import create_default_config, save_config
from domain_generator.core.git_ops import git_init
from domain_generator.core.vault_config import (
    VaultConfig,
    create_default_vault_config,
    save_vault_config,
)
from domain_generator.utils.paths import (
    VAULT_DIRS,
    VAULT_SUBDIRS,
    ensure_dir,
)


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


# ── v1 Domain Fixtures ──────────────────────────────────────────


@pytest.fixture
def tmp_domain(tmp_path: Path) -> Path:
    """Create a temporary v1 domain directory.

    Returns a Path to a valid, empty v1 domain.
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
    """Create a temporary v1 domain with one project.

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


# ── v2 Vault Fixtures ───────────────────────────────────────────


@pytest.fixture
def tmp_vault(tmp_path: Path) -> Path:
    """Create a temporary v2 vault directory.

    Returns a Path to a valid, empty v2 vault with full structure.
    """
    vault_path = tmp_path / "test_vault"
    vault_path.mkdir()

    # Create top-level directories
    for directory in VAULT_DIRS:
        ensure_dir(vault_path / directory)

    # Create subdirectories
    for parent, children in VAULT_SUBDIRS.items():
        for child in children:
            ensure_dir(vault_path / parent / child)

    # Create domain.yaml with schema_version: "2"
    config = create_default_vault_config(
        "Test Vault",
        description="A test vault",
        author="Test Author",
    )
    save_vault_config(vault_path / "domain.yaml", config)

    # Create required files
    (vault_path / "CLAUDE.md").write_text("# Test Vault\n\nVault-level context.\n")
    (vault_path / "STANDARDS.md").write_text("# Standards\n\nVault-level standards.\n")
    (vault_path / "index.md").write_text("# Index\n\nContent catalog.\n")
    (vault_path / "log.md").write_text("# Log\n\nOperation log.\n")

    # Create .gitignore
    (vault_path / ".gitignore").write_text("projects/*/\noutput/\n")

    # Create standards skeleton files
    standards_files = {
        "cicd.md": "# CI/CD Standards\n",
        "testing.md": "# Testing Standards\n",
        "linting.md": "# Linting Standards\n",
        "platforms.md": "# Platform Standards\n",
        "security.md": "# Security Standards\n",
        "documentation.md": "# Documentation Standards\n",
    }
    for fname, content in standards_files.items():
        (vault_path / "standards" / "global" / fname).write_text(content)

    # Create projects/CLAUDE.md (part of cascade)
    (vault_path / "projects" / "CLAUDE.md").write_text(
        "# Projects\n\nProjects-level agent context.\n"
    )

    return vault_path


@pytest.fixture
def tmp_vault_with_project_group(tmp_vault: Path) -> tuple[Path, Path, Path]:
    """Create a temporary v2 vault with one project group containing one project.

    Returns a tuple of (vault_path, group_path, project_path).
    """
    # Create group
    group_path = tmp_vault / "projects" / "test_group"
    group_path.mkdir(parents=True)
    (group_path / "CLAUDE.md").write_text("# Test Group\n\nGroup-level context.\n")

    # Create project inside group
    project_path = group_path / "test_project"
    project_path.mkdir()
    _init_git_repo(project_path)

    # Add project-level CLAUDE.md
    (project_path / "CLAUDE.md").write_text("# Test Project\n\nProject-level context.\n")
    subprocess.run(["git", "add", "."], cwd=project_path, check=True)
    subprocess.run(
        ["git", "commit", "-m", "Add CLAUDE.md"],
        cwd=project_path,
        check=True,
    )

    return tmp_vault, group_path, project_path


# ── CRM Vault Fixtures ──────────────────────────────────────────


@pytest.fixture
def tmp_crm_vault(tmp_path: Path) -> Path:
    """Create a temporary CRM vault directory.

    Returns a Path to a valid CRM vault with full structure.
    """
    from domain_generator.core.archetype import CRM_SCHEMA

    vault_path = tmp_path / "test_crm"
    vault_path.mkdir()

    # Create top-level directories
    for directory in CRM_SCHEMA.dirs:
        ensure_dir(vault_path / directory)

    # Create subdirectories
    for parent, children in CRM_SCHEMA.subdirs.items():
        for child in children:
            ensure_dir(vault_path / parent / child)

    # Create domain.yaml with archetype: crm
    from domain_generator.core.vault_config import (
        VaultConfig,
        save_vault_config,
        AuthorConfig,
    )
    config = VaultConfig(
        name="Test CRM",
        schema_version="2",
        archetype="crm",
        slug="test-crm",
        description="A test CRM vault",
        author=AuthorConfig(name="Test Author"),
    )
    save_vault_config(vault_path / "domain.yaml", config)

    # Create required files
    (vault_path / "CLAUDE.md").write_text("# Test CRM\n\nCRM context.\n")
    (vault_path / "log.md").write_text("# Log\n\nCRM activity log.\n")
    (vault_path / ".gitignore").write_text("projects/*/\n")

    # Create projects/CLAUDE.md
    (vault_path / "projects" / "CLAUDE.md").write_text("# Projects\n\nCRM projects.\n")

    return vault_path
