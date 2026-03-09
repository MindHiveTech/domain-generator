"""Tests for project discovery module."""

import subprocess
from pathlib import Path

from domain_generator.core.discovery import discover_projects, get_project_info
from domain_generator.core.git_ops import git_init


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


def test_discover_no_projects(tmp_domain: Path) -> None:
    """Test discover with no projects."""
    projects = discover_projects(tmp_domain)
    assert projects == []


def test_discover_single_project(tmp_domain_with_project: tuple[Path, Path]) -> None:
    """Test discover with single project."""
    domain_path, project_path = tmp_domain_with_project
    projects = discover_projects(domain_path)

    assert len(projects) == 1
    assert projects[0].name == "test_project"
    assert projects[0].path == project_path


def test_discover_multiple_projects(tmp_domain: Path) -> None:
    """Test discover with multiple projects."""
    projects_dir = tmp_domain / "projects"

    # Create multiple projects
    for i in range(3):
        project_path = projects_dir / f"project_{i}"
        project_path.mkdir()
        _init_git_repo(project_path)

    projects = discover_projects(tmp_domain)
    assert len(projects) == 3
    assert projects[0].name == "project_0"
    assert projects[1].name == "project_1"
    assert projects[2].name == "project_2"


def test_discover_ignores_non_git(tmp_domain: Path) -> None:
    """Test that discover ignores non-git directories."""
    projects_dir = tmp_domain / "projects"

    # Create git project
    git_project = projects_dir / "git_project"
    git_project.mkdir()
    _init_git_repo(git_project)

    # Create non-git directory
    non_git = projects_dir / "non_git"
    non_git.mkdir()
    (non_git / "file.txt").write_text("test")

    projects = discover_projects(tmp_domain)
    assert len(projects) == 1
    assert projects[0].name == "git_project"


def test_discover_ignores_files(tmp_domain: Path) -> None:
    """Test that discover ignores files in projects/."""
    projects_dir = tmp_domain / "projects"

    # Create git project
    git_project = projects_dir / "git_project"
    git_project.mkdir()
    _init_git_repo(git_project)

    # Create file
    (projects_dir / "file.txt").write_text("test")

    projects = discover_projects(tmp_domain)
    assert len(projects) == 1
    assert projects[0].name == "git_project"


def test_get_project_info(tmp_git_repo: Path) -> None:
    """Test get_project_info."""
    project = get_project_info(tmp_git_repo)

    assert project.name == "test_repo"
    assert project.path == tmp_git_repo
    assert project.branch == "master" or project.branch == "main"
    assert project.is_dirty is False
    assert project.ahead == 0
    assert project.behind == 0


def test_project_status_symbol() -> None:
    """Test project status symbol."""
    from domain_generator.core.discovery import Project

    # Clean project
    proj = Project(
        name="test",
        path=Path("."),
        remote_url="",
        branch="main",
        is_dirty=False,
        ahead=0,
        behind=0,
    )
    assert proj.status_symbol == "."
    assert proj.status_description == "clean"

    # Dirty project
    proj = Project(
        name="test",
        path=Path("."),
        remote_url="",
        branch="main",
        is_dirty=True,
        ahead=0,
        behind=0,
    )
    assert proj.status_symbol == "!"
    assert proj.status_description == "dirty"

    # Ahead
    proj = Project(
        name="test",
        path=Path("."),
        remote_url="",
        branch="main",
        is_dirty=False,
        ahead=2,
        behind=0,
    )
    assert proj.status_symbol == "^"
    assert "ahead +2" in proj.status_description

    # Behind
    proj = Project(
        name="test",
        path=Path("."),
        remote_url="",
        branch="main",
        is_dirty=False,
        ahead=0,
        behind=3,
    )
    assert proj.status_symbol == "v"
    assert "behind -3" in proj.status_description
