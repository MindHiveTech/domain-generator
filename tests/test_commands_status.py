"""Tests for domain status command."""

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


def test_status_not_in_domain(tmp_path: Path) -> None:
    """Test status outside a domain directory."""
    runner = CliRunner()
    original_dir = os.getcwd()
    try:
        os.chdir(tmp_path)
        result = runner.invoke(cli, ["status"])
        assert result.exit_code != 0
        assert "domain" in result.output.lower()
    finally:
        os.chdir(original_dir)


def test_status_empty_domain(tmp_domain: Path) -> None:
    """Test status in an empty domain (no projects)."""
    runner = CliRunner()
    original_dir = os.getcwd()
    try:
        os.chdir(tmp_domain)
        result = runner.invoke(cli, ["status"])
        assert result.exit_code == 0
        assert "Domain Info" in result.output
        assert "Test Domain" in result.output
        assert "No projects" in result.output
    finally:
        os.chdir(original_dir)


def test_status_shows_content_stats(tmp_domain: Path) -> None:
    """Test status shows content statistics."""
    # Add some docs and notes
    (tmp_domain / "docs" / "guide.md").write_text("# Guide\n")
    (tmp_domain / "docs" / "api.md").write_text("# API\n")
    (tmp_domain / "notes" / "note1.txt").write_text("Note 1\n")
    (tmp_domain / "content" / "item1.txt").write_text("Item 1\n")

    runner = CliRunner()
    original_dir = os.getcwd()
    try:
        os.chdir(tmp_domain)
        result = runner.invoke(cli, ["status"])
        assert result.exit_code == 0
        assert "Content Stats" in result.output
        assert "Documents" in result.output
        assert "Notes" in result.output
        assert "Content" in result.output
        assert "Projects" in result.output
    finally:
        os.chdir(original_dir)


def test_status_with_project(tmp_domain_with_project: tuple[Path, Path]) -> None:
    """Test status with a project present."""
    domain_path, project_path = tmp_domain_with_project
    runner = CliRunner()
    original_dir = os.getcwd()
    try:
        os.chdir(domain_path)
        result = runner.invoke(cli, ["status"])
        assert result.exit_code == 0
        assert "test_project" in result.output
        assert "Domain Info" in result.output
    finally:
        os.chdir(original_dir)


def test_status_shows_valid_domain(tmp_domain: Path) -> None:
    """Test status shows domain validity."""
    runner = CliRunner()
    original_dir = os.getcwd()
    try:
        os.chdir(tmp_domain)
        result = runner.invoke(cli, ["status"])
        assert result.exit_code == 0
        assert "Valid" in result.output
        assert "Yes" in result.output
    finally:
        os.chdir(original_dir)


def test_status_shows_invalid_domain(tmp_domain: Path) -> None:
    """Test status shows invalid when missing required components."""
    # Remove CLAUDE.md to make domain invalid
    (tmp_domain / "CLAUDE.md").unlink()

    runner = CliRunner()
    original_dir = os.getcwd()
    try:
        os.chdir(tmp_domain)
        result = runner.invoke(cli, ["status"])
        assert result.exit_code == 0
        assert "Valid" in result.output
        assert "No" in result.output
    finally:
        os.chdir(original_dir)


def test_status_multiple_projects(tmp_domain: Path) -> None:
    """Test status with multiple projects."""
    projects_dir = tmp_domain / "projects"
    for name in ["proj_a", "proj_b"]:
        p = projects_dir / name
        p.mkdir()
        _init_git_repo(p)

    runner = CliRunner()
    original_dir = os.getcwd()
    try:
        os.chdir(tmp_domain)
        result = runner.invoke(cli, ["status"])
        assert result.exit_code == 0
        assert "proj_a" in result.output
        assert "proj_b" in result.output
    finally:
        os.chdir(original_dir)


def test_status_from_subdirectory(tmp_domain: Path) -> None:
    """Test status works from a subdirectory."""
    subdir = tmp_domain / "docs"

    runner = CliRunner()
    original_dir = os.getcwd()
    try:
        os.chdir(subdir)
        result = runner.invoke(cli, ["status"])
        assert result.exit_code == 0
        assert "Domain Info" in result.output
    finally:
        os.chdir(original_dir)
