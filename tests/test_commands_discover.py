"""Tests for domain discover command."""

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


def test_discover_not_in_domain(tmp_path: Path) -> None:
    """Test discover outside a domain directory."""
    runner = CliRunner()
    original_dir = os.getcwd()
    try:
        os.chdir(tmp_path)
        result = runner.invoke(cli, ["discover"])
        assert result.exit_code != 0
        assert "domain" in result.output.lower()
    finally:
        os.chdir(original_dir)


def test_discover_no_projects(tmp_domain: Path) -> None:
    """Test discover in domain with no projects."""
    runner = CliRunner()
    original_dir = os.getcwd()
    try:
        os.chdir(tmp_domain)
        result = runner.invoke(cli, ["discover"])
        assert result.exit_code == 0
        assert "no projects" in result.output.lower()
    finally:
        os.chdir(original_dir)


def test_discover_with_project(tmp_domain_with_project: tuple[Path, Path]) -> None:
    """Test discover with a project present."""
    domain_path, project_path = tmp_domain_with_project
    runner = CliRunner()
    original_dir = os.getcwd()
    try:
        os.chdir(domain_path)
        result = runner.invoke(cli, ["discover"])
        assert result.exit_code == 0
        assert "test_project" in result.output
        assert "1 project(s)" in result.output
    finally:
        os.chdir(original_dir)


def test_discover_multiple_projects(tmp_domain: Path) -> None:
    """Test discover with multiple projects."""
    projects_dir = tmp_domain / "projects"
    for name in ["alpha", "beta", "gamma"]:
        p = projects_dir / name
        p.mkdir()
        _init_git_repo(p)

    runner = CliRunner()
    original_dir = os.getcwd()
    try:
        os.chdir(tmp_domain)
        result = runner.invoke(cli, ["discover"])
        assert result.exit_code == 0
        assert "alpha" in result.output
        assert "beta" in result.output
        assert "gamma" in result.output
        assert "3 project(s)" in result.output
    finally:
        os.chdir(original_dir)


def test_discover_shows_table_columns(tmp_domain_with_project: tuple[Path, Path]) -> None:
    """Test discover shows table with expected columns."""
    domain_path, _ = tmp_domain_with_project
    runner = CliRunner()
    original_dir = os.getcwd()
    try:
        os.chdir(domain_path)
        result = runner.invoke(cli, ["discover"])
        assert result.exit_code == 0
        assert "Name" in result.output
        assert "Remote" in result.output
        assert "Branch" in result.output
        assert "Status" in result.output
    finally:
        os.chdir(original_dir)


def test_discover_shows_dirty_status(tmp_domain_with_project: tuple[Path, Path]) -> None:
    """Test discover shows dirty status for modified project."""
    domain_path, project_path = tmp_domain_with_project
    # Make the project dirty
    (project_path / "new_file.txt").write_text("dirty content")

    runner = CliRunner()
    original_dir = os.getcwd()
    try:
        os.chdir(domain_path)
        result = runner.invoke(cli, ["discover"])
        assert result.exit_code == 0
        assert "dirty" in result.output
    finally:
        os.chdir(original_dir)


def test_discover_from_subdirectory(tmp_domain_with_project: tuple[Path, Path]) -> None:
    """Test discover works from a subdirectory of the domain."""
    domain_path, _ = tmp_domain_with_project
    subdir = domain_path / "docs"

    runner = CliRunner()
    original_dir = os.getcwd()
    try:
        os.chdir(subdir)
        result = runner.invoke(cli, ["discover"])
        assert result.exit_code == 0
        assert "test_project" in result.output
    finally:
        os.chdir(original_dir)
