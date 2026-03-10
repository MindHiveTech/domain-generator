"""Full tests for domain validate command."""

import os
from pathlib import Path

from click.testing import CliRunner

from domain_generator.cli import cli


def test_validate_not_in_domain(tmp_path: Path) -> None:
    """Test validate outside a domain directory."""
    runner = CliRunner()
    original_dir = os.getcwd()
    try:
        os.chdir(tmp_path)
        result = runner.invoke(cli, ["validate"])
        assert result.exit_code != 0
        assert "domain" in result.output.lower()
    finally:
        os.chdir(original_dir)


def test_validate_valid_domain(tmp_domain: Path) -> None:
    """Test validate on a fully valid domain."""
    runner = CliRunner()
    original_dir = os.getcwd()
    try:
        os.chdir(tmp_domain)
        result = runner.invoke(cli, ["validate"])
        assert result.exit_code == 0
        assert "valid" in result.output.lower()
    finally:
        os.chdir(original_dir)


def test_validate_shows_table(tmp_domain: Path) -> None:
    """Test validate shows validation results table."""
    runner = CliRunner()
    original_dir = os.getcwd()
    try:
        os.chdir(tmp_domain)
        result = runner.invoke(cli, ["validate"])
        assert result.exit_code == 0
        assert "Validation Results" in result.output
        assert "Check" in result.output
        assert "Status" in result.output
    finally:
        os.chdir(original_dir)


def test_validate_checks_directories(tmp_domain: Path) -> None:
    """Test validate checks for required directories."""
    runner = CliRunner()
    original_dir = os.getcwd()
    try:
        os.chdir(tmp_domain)
        result = runner.invoke(cli, ["validate"])
        assert result.exit_code == 0
        assert "docs" in result.output
        assert "content" in result.output
        assert "notes" in result.output
        assert "projects" in result.output
        assert ".domain" in result.output
    finally:
        os.chdir(original_dir)


def test_validate_checks_files(tmp_domain: Path) -> None:
    """Test validate checks for required files."""
    runner = CliRunner()
    original_dir = os.getcwd()
    try:
        os.chdir(tmp_domain)
        result = runner.invoke(cli, ["validate"])
        assert result.exit_code == 0
        assert "domain.yaml" in result.output
        assert "CLAUDE.md" in result.output
        assert ".gitignore" in result.output
    finally:
        os.chdir(original_dir)


def test_validate_missing_directory(tmp_domain: Path) -> None:
    """Test validate detects missing directory."""
    # Remove a required directory
    import shutil

    shutil.rmtree(tmp_domain / "notes")

    runner = CliRunner()
    original_dir = os.getcwd()
    try:
        os.chdir(tmp_domain)
        result = runner.invoke(cli, ["validate"])
        # Should exit with code 1 (validation issues)
        assert result.exit_code == 1
        assert "MISSING" in result.output or "Missing" in result.output
    finally:
        os.chdir(original_dir)


def test_validate_missing_claude_md(tmp_domain: Path) -> None:
    """Test validate detects missing CLAUDE.md."""
    (tmp_domain / "CLAUDE.md").unlink()

    runner = CliRunner()
    original_dir = os.getcwd()
    try:
        os.chdir(tmp_domain)
        result = runner.invoke(cli, ["validate"])
        assert result.exit_code == 1
        assert "CLAUDE.md" in result.output
    finally:
        os.chdir(original_dir)


def test_validate_missing_gitignore(tmp_domain: Path) -> None:
    """Test validate detects missing .gitignore."""
    (tmp_domain / ".gitignore").unlink()

    runner = CliRunner()
    original_dir = os.getcwd()
    try:
        os.chdir(tmp_domain)
        result = runner.invoke(cli, ["validate"])
        assert result.exit_code == 1
        assert ".gitignore" in result.output
    finally:
        os.chdir(original_dir)


def test_validate_gitignore_missing_pattern(tmp_domain: Path) -> None:
    """Test validate detects .gitignore missing projects/*/ pattern."""
    (tmp_domain / ".gitignore").write_text("*.pyc\n")

    runner = CliRunner()
    original_dir = os.getcwd()
    try:
        os.chdir(tmp_domain)
        result = runner.invoke(cli, ["validate"])
        assert result.exit_code == 1
        assert "projects" in result.output.lower()
    finally:
        os.chdir(original_dir)


def test_validate_missing_templates_dir(tmp_domain: Path) -> None:
    """Test validate detects missing docs/templates directory."""
    import shutil

    shutil.rmtree(tmp_domain / "docs" / "templates")

    runner = CliRunner()
    original_dir = os.getcwd()
    try:
        os.chdir(tmp_domain)
        result = runner.invoke(cli, ["validate"])
        assert result.exit_code == 1
        assert "templates" in result.output.lower()
    finally:
        os.chdir(original_dir)


def test_validate_multiple_issues(tmp_domain: Path) -> None:
    """Test validate reports multiple issues."""
    import shutil

    (tmp_domain / "CLAUDE.md").unlink()
    shutil.rmtree(tmp_domain / "notes")

    runner = CliRunner()
    original_dir = os.getcwd()
    try:
        os.chdir(tmp_domain)
        result = runner.invoke(cli, ["validate"])
        assert result.exit_code == 1
        assert "CLAUDE.md" in result.output
        assert "notes" in result.output.lower()
    finally:
        os.chdir(original_dir)


def test_validate_from_subdirectory(tmp_domain: Path) -> None:
    """Test validate works from a subdirectory."""
    subdir = tmp_domain / "docs"

    runner = CliRunner()
    original_dir = os.getcwd()
    try:
        os.chdir(subdir)
        result = runner.invoke(cli, ["validate"])
        assert result.exit_code == 0
        assert "valid" in result.output.lower()
    finally:
        os.chdir(original_dir)
