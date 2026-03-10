"""Tests for domain sync command."""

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


def test_sync_not_in_domain(tmp_path: Path) -> None:
    """Test sync outside a domain directory."""
    runner = CliRunner()
    original_dir = os.getcwd()
    try:
        os.chdir(tmp_path)
        result = runner.invoke(cli, ["sync"])
        assert result.exit_code != 0
        assert "domain" in result.output.lower()
    finally:
        os.chdir(original_dir)


def test_sync_no_projects(tmp_domain: Path) -> None:
    """Test sync with no projects."""
    runner = CliRunner()
    original_dir = os.getcwd()
    try:
        os.chdir(tmp_domain)
        result = runner.invoke(cli, ["sync"])
        assert result.exit_code == 0
        assert "no projects" in result.output.lower()
    finally:
        os.chdir(original_dir)


def test_sync_default_fetch(tmp_domain_with_project: tuple[Path, Path]) -> None:
    """Test sync default behavior (fetch)."""
    domain_path, project_path = tmp_domain_with_project
    runner = CliRunner()
    original_dir = os.getcwd()
    try:
        os.chdir(domain_path)
        # Fetch will fail since no remote, but the command should handle it
        result = runner.invoke(cli, ["sync"])
        assert result.exit_code == 0
        assert "fetch" in result.output.lower()
    finally:
        os.chdir(original_dir)


def test_sync_pull_flag(tmp_domain_with_project: tuple[Path, Path]) -> None:
    """Test sync with --pull flag."""
    domain_path, project_path = tmp_domain_with_project
    runner = CliRunner()
    original_dir = os.getcwd()
    try:
        os.chdir(domain_path)
        result = runner.invoke(cli, ["sync", "--pull"])
        assert result.exit_code == 0
        assert "pull" in result.output.lower()
    finally:
        os.chdir(original_dir)


def test_sync_push_flag(tmp_domain_with_project: tuple[Path, Path]) -> None:
    """Test sync with --push flag."""
    domain_path, project_path = tmp_domain_with_project
    runner = CliRunner()
    original_dir = os.getcwd()
    try:
        os.chdir(domain_path)
        result = runner.invoke(cli, ["sync", "--push"])
        assert result.exit_code == 0
        assert "push" in result.output.lower()
    finally:
        os.chdir(original_dir)


def test_sync_push_nothing_to_push(tmp_domain_with_project: tuple[Path, Path]) -> None:
    """Test sync --push when there is nothing to push."""
    domain_path, project_path = tmp_domain_with_project
    runner = CliRunner()
    original_dir = os.getcwd()
    try:
        os.chdir(domain_path)
        result = runner.invoke(cli, ["sync", "--push"])
        assert result.exit_code == 0
        assert "nothing to push" in result.output.lower()
    finally:
        os.chdir(original_dir)


def test_sync_multiple_projects(tmp_domain: Path) -> None:
    """Test sync with multiple projects."""
    projects_dir = tmp_domain / "projects"
    for name in ["proj_a", "proj_b"]:
        p = projects_dir / name
        p.mkdir()
        _init_git_repo(p)

    runner = CliRunner()
    original_dir = os.getcwd()
    try:
        os.chdir(tmp_domain)
        result = runner.invoke(cli, ["sync", "--push"])
        assert result.exit_code == 0
        assert "2 project(s)" in result.output
    finally:
        os.chdir(original_dir)


def test_sync_reports_success_count(tmp_domain_with_project: tuple[Path, Path]) -> None:
    """Test sync reports successful operations."""
    domain_path, _ = tmp_domain_with_project
    runner = CliRunner()
    original_dir = os.getcwd()
    try:
        os.chdir(domain_path)
        result = runner.invoke(cli, ["sync", "--push"])
        assert result.exit_code == 0
        assert "Successful" in result.output
    finally:
        os.chdir(original_dir)


def test_sync_from_subdirectory(tmp_domain_with_project: tuple[Path, Path]) -> None:
    """Test sync works from a subdirectory."""
    domain_path, _ = tmp_domain_with_project
    subdir = domain_path / "docs"

    runner = CliRunner()
    original_dir = os.getcwd()
    try:
        os.chdir(subdir)
        result = runner.invoke(cli, ["sync", "--push"])
        assert result.exit_code == 0
    finally:
        os.chdir(original_dir)
