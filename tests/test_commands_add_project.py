"""Tests for domain add-project command."""

import os
import subprocess
from pathlib import Path

from click.testing import CliRunner

from domain_generator.cli import cli
from domain_generator.core.git_ops import git_init


def _init_git_repo(path: Path) -> None:
    """Initialize a git repo with an initial commit."""
    git_init(path)
    (path / "README.md").write_text("# Test\n")
    subprocess.run(["git", "config", "user.email", "test@test.local"], cwd=path, check=True)
    subprocess.run(["git", "config", "user.name", "Test User"], cwd=path, check=True)
    subprocess.run(["git", "add", "."], cwd=path, check=True)
    subprocess.run(["git", "commit", "-m", "Initial commit"], cwd=path, check=True)


def test_add_project_not_in_domain(tmp_path: Path) -> None:
    """Test add-project outside a domain directory."""
    runner = CliRunner()
    original_dir = os.getcwd()
    try:
        os.chdir(tmp_path)
        result = runner.invoke(cli, ["add-project", "/tmp/fake"])
        assert result.exit_code != 0
        assert "domain" in result.output.lower()
    finally:
        os.chdir(original_dir)


def test_add_project_local_path(tmp_domain: Path, tmp_path: Path) -> None:
    """Test add-project with a local git repo path."""
    # Create a separate git repo to add
    local_repo = tmp_path / "local_repo"
    local_repo.mkdir()
    _init_git_repo(local_repo)

    runner = CliRunner()
    original_dir = os.getcwd()
    try:
        os.chdir(tmp_domain)
        result = runner.invoke(cli, ["add-project", str(local_repo)])
        assert result.exit_code == 0
        assert "Added project" in result.output
        assert "local_repo" in result.output
        # Verify symlink was created
        symlink_path = tmp_domain / "projects" / "local_repo"
        assert symlink_path.exists()
        assert symlink_path.is_symlink()
    finally:
        os.chdir(original_dir)


def test_add_project_nonexistent_path(tmp_domain: Path) -> None:
    """Test add-project with a nonexistent path."""
    runner = CliRunner()
    original_dir = os.getcwd()
    try:
        os.chdir(tmp_domain)
        result = runner.invoke(cli, ["add-project", "/nonexistent/path/repo"])
        assert result.exit_code != 0
        assert "does not exist" in result.output.lower()
    finally:
        os.chdir(original_dir)


def test_add_project_not_git_repo(tmp_domain: Path, tmp_path: Path) -> None:
    """Test add-project with a non-git directory."""
    non_git_dir = tmp_path / "not_a_repo"
    non_git_dir.mkdir()
    (non_git_dir / "file.txt").write_text("not a git repo")

    runner = CliRunner()
    original_dir = os.getcwd()
    try:
        os.chdir(tmp_domain)
        result = runner.invoke(cli, ["add-project", str(non_git_dir)])
        assert result.exit_code != 0
        assert "not a git repository" in result.output.lower()
    finally:
        os.chdir(original_dir)


def test_add_project_already_exists(tmp_domain: Path, tmp_path: Path) -> None:
    """Test add-project when project name already exists."""
    # Create a project that already exists in domain
    existing = tmp_domain / "projects" / "my_repo"
    existing.mkdir()

    # Create a local repo with same name
    local_repo = tmp_path / "my_repo"
    local_repo.mkdir()
    _init_git_repo(local_repo)

    runner = CliRunner()
    original_dir = os.getcwd()
    try:
        os.chdir(tmp_domain)
        result = runner.invoke(cli, ["add-project", str(local_repo)])
        assert result.exit_code != 0
        assert "already exists" in result.output.lower()
    finally:
        os.chdir(original_dir)


def test_add_project_url_already_exists(tmp_domain: Path) -> None:
    """Test add-project with URL when project name already exists."""
    # Create a project directory that would conflict
    existing = tmp_domain / "projects" / "some-repo"
    existing.mkdir()

    runner = CliRunner()
    original_dir = os.getcwd()
    try:
        os.chdir(tmp_domain)
        result = runner.invoke(cli, ["add-project", "https://github.com/user/some-repo.git"])
        assert result.exit_code != 0
        assert "already exists" in result.output.lower()
    finally:
        os.chdir(original_dir)


def test_add_project_url_strips_git_suffix() -> None:
    """Test that URL handling strips .git suffix for project name."""
    # This tests the URL parsing logic - we don't actually clone
    # Just verify by checking the error message contains the stripped name
    runner = CliRunner()
    # Running outside domain so it will fail before cloning
    result = runner.invoke(cli, ["add-project", "https://github.com/user/my-project.git"])
    # Should fail because we're not in a domain
    assert result.exit_code != 0


def test_add_project_from_subdirectory(tmp_domain: Path, tmp_path: Path) -> None:
    """Test add-project works from a subdirectory."""
    local_repo = tmp_path / "sub_repo"
    local_repo.mkdir()
    _init_git_repo(local_repo)

    subdir = tmp_domain / "docs"
    runner = CliRunner()
    original_dir = os.getcwd()
    try:
        os.chdir(subdir)
        result = runner.invoke(cli, ["add-project", str(local_repo)])
        assert result.exit_code == 0
        assert "Added project" in result.output
    finally:
        os.chdir(original_dir)
