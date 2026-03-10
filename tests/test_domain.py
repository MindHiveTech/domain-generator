"""Tests for core/domain.py Domain class."""

import subprocess
from pathlib import Path

import pytest

from domain_generator.core.domain import Domain, DomainError
from domain_generator.core.git_ops import git_init


def _init_git_repo(path: Path) -> None:
    """Initialize a git repo with an initial commit."""
    git_init(path)
    (path / "README.md").write_text("# Test\n")
    subprocess.run(["git", "config", "user.email", "test@test.local"], cwd=path, check=True)
    subprocess.run(["git", "config", "user.name", "Test User"], cwd=path, check=True)
    subprocess.run(["git", "add", "."], cwd=path, check=True)
    subprocess.run(["git", "commit", "-m", "Initial commit"], cwd=path, check=True)


def test_domain_init(tmp_domain: Path) -> None:
    """Test Domain initialization with valid path."""
    domain = Domain(tmp_domain)
    assert domain.path == tmp_domain.resolve()


def test_domain_init_string_path(tmp_domain: Path) -> None:
    """Test Domain initialization with string path."""
    domain = Domain(str(tmp_domain))
    assert domain.path == tmp_domain.resolve()


def test_domain_init_nonexistent_path(tmp_path: Path) -> None:
    """Test Domain raises error for nonexistent path."""
    with pytest.raises(DomainError, match="does not exist"):
        Domain(tmp_path / "nonexistent")


def test_domain_init_not_domain(tmp_path: Path) -> None:
    """Test Domain raises error for non-domain directory."""
    not_domain = tmp_path / "not_domain"
    not_domain.mkdir()
    with pytest.raises(DomainError, match="Not a valid domain"):
        Domain(not_domain)


def test_domain_config(tmp_domain: Path) -> None:
    """Test Domain config property."""
    domain = Domain(tmp_domain)
    config = domain.config
    assert config is not None
    assert config.name == "Test Domain"


def test_domain_projects_empty(tmp_domain: Path) -> None:
    """Test Domain projects property with no projects."""
    domain = Domain(tmp_domain)
    assert domain.projects == []


def test_domain_projects_with_project(tmp_domain_with_project: tuple[Path, Path]) -> None:
    """Test Domain projects property with a project."""
    domain_path, project_path = tmp_domain_with_project
    domain = Domain(domain_path)
    projects = domain.projects
    assert len(projects) == 1
    assert projects[0].name == "test_project"


def test_domain_projects_multiple(tmp_domain: Path) -> None:
    """Test Domain projects property with multiple projects."""
    projects_dir = tmp_domain / "projects"
    for name in ["alpha", "beta"]:
        p = projects_dir / name
        p.mkdir()
        _init_git_repo(p)

    domain = Domain(tmp_domain)
    projects = domain.projects
    assert len(projects) == 2
    names = [p.name for p in projects]
    assert "alpha" in names
    assert "beta" in names


def test_domain_is_valid_true(tmp_domain: Path) -> None:
    """Test Domain is_valid property for a valid domain."""
    domain = Domain(tmp_domain)
    assert domain.is_valid is True


def test_domain_is_valid_missing_dir(tmp_domain: Path) -> None:
    """Test Domain is_valid property when a directory is missing."""
    import shutil

    shutil.rmtree(tmp_domain / "notes")
    domain = Domain(tmp_domain)
    assert domain.is_valid is False


def test_domain_is_valid_missing_file(tmp_domain: Path) -> None:
    """Test Domain is_valid property when a file is missing."""
    (tmp_domain / "CLAUDE.md").unlink()
    domain = Domain(tmp_domain)
    assert domain.is_valid is False


def test_domain_validate_valid(tmp_domain: Path) -> None:
    """Test Domain validate method on a valid domain."""
    domain = Domain(tmp_domain)
    is_valid, issues = domain.validate()
    assert is_valid is True
    assert issues == []


def test_domain_validate_missing_directory(tmp_domain: Path) -> None:
    """Test Domain validate detects missing directory."""
    import shutil

    shutil.rmtree(tmp_domain / "content")
    domain = Domain(tmp_domain)
    is_valid, issues = domain.validate()
    assert is_valid is False
    assert any("content" in issue for issue in issues)


def test_domain_validate_missing_file(tmp_domain: Path) -> None:
    """Test Domain validate detects missing file."""
    (tmp_domain / ".gitignore").unlink()
    domain = Domain(tmp_domain)
    is_valid, issues = domain.validate()
    assert is_valid is False
    assert any(".gitignore" in issue for issue in issues)


def test_domain_validate_gitignore_missing_pattern(tmp_domain: Path) -> None:
    """Test Domain validate detects missing projects/*/ pattern."""
    (tmp_domain / ".gitignore").write_text("*.pyc\n__pycache__/\n")
    domain = Domain(tmp_domain)
    is_valid, issues = domain.validate()
    assert is_valid is False
    assert any("projects" in issue for issue in issues)


def test_domain_validate_missing_templates(tmp_domain: Path) -> None:
    """Test Domain validate detects missing templates directory."""
    import shutil

    shutil.rmtree(tmp_domain / "docs" / "templates")
    domain = Domain(tmp_domain)
    is_valid, issues = domain.validate()
    assert is_valid is False
    assert any("templates" in issue for issue in issues)


def test_domain_validate_multiple_issues(tmp_domain: Path) -> None:
    """Test Domain validate reports multiple issues."""
    import shutil

    (tmp_domain / "CLAUDE.md").unlink()
    shutil.rmtree(tmp_domain / "notes")
    shutil.rmtree(tmp_domain / "docs" / "templates")

    domain = Domain(tmp_domain)
    is_valid, issues = domain.validate()
    assert is_valid is False
    assert len(issues) >= 3


def test_domain_status(tmp_domain: Path) -> None:
    """Test Domain status method."""
    domain = Domain(tmp_domain)
    status = domain.status()

    assert status["name"] == "Test Domain"
    assert status["path"] == str(tmp_domain.resolve())
    assert status["is_valid"] is True
    assert status["projects_count"] == 0
    assert isinstance(status["docs_count"], int)
    assert isinstance(status["content_count"], int)
    assert isinstance(status["notes_count"], int)
    assert status["projects"] == []


def test_domain_status_with_content(tmp_domain: Path) -> None:
    """Test Domain status counts files correctly."""
    # Add files to various directories
    (tmp_domain / "docs" / "doc1.md").write_text("# Doc 1\n")
    (tmp_domain / "docs" / "doc2.md").write_text("# Doc 2\n")
    (tmp_domain / "notes" / "note1.txt").write_text("Note\n")
    (tmp_domain / "content" / "item1.txt").write_text("Item\n")
    (tmp_domain / "content" / "item2.txt").write_text("Item 2\n")

    domain = Domain(tmp_domain)
    status = domain.status()

    assert status["docs_count"] == 2
    assert status["notes_count"] == 1
    assert status["content_count"] == 2


def test_domain_status_with_projects(tmp_domain_with_project: tuple[Path, Path]) -> None:
    """Test Domain status includes project info."""
    domain_path, _ = tmp_domain_with_project
    domain = Domain(domain_path)
    status = domain.status()

    assert status["projects_count"] == 1
    assert len(status["projects"]) == 1
    assert status["projects"][0].name == "test_project"


def test_domain_status_no_config(tmp_domain: Path) -> None:
    """Test Domain status when config is missing data."""
    # Write an empty-ish config
    (tmp_domain / "domain.yaml").write_text("name: ''\n")
    domain = Domain(tmp_domain)
    status = domain.status()
    # Should still return status without crashing
    assert "name" in status
    assert "path" in status


def test_domain_validate_invalid_config(tmp_domain: Path) -> None:
    """Test Domain validate detects invalid/empty config."""
    (tmp_domain / "domain.yaml").write_text("")
    domain = Domain(tmp_domain)
    is_valid, issues = domain.validate()
    assert is_valid is False
    assert any("domain.yaml" in issue.lower() for issue in issues)
