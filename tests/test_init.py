"""Tests for domain init command."""

from pathlib import Path

from click.testing import CliRunner

from domain_generator.cli import cli
from domain_generator.utils.paths import is_domain


def test_init_basic(tmp_path) -> None:
    """Test basic domain init."""
    runner = CliRunner()
    with runner.isolated_filesystem(temp_dir=tmp_path):
        result = runner.invoke(cli, ["init", "test_domain"])

        assert result.exit_code == 0
        assert "initialized" in result.output.lower()

        # Check structure in current working directory
        domain_path = Path("test_domain")
        assert is_domain(domain_path)
        assert (domain_path / "docs").exists()
        assert (domain_path / "content").exists()
        assert (domain_path / "notes").exists()
        assert (domain_path / "projects").exists()
        assert (domain_path / ".domain").exists()
        assert (domain_path / "domain.yaml").exists()
        assert (domain_path / "CLAUDE.md").exists()
        assert (domain_path / ".gitignore").exists()


def test_init_with_metadata(tmp_path) -> None:
    """Test init with metadata options."""
    runner = CliRunner()
    with runner.isolated_filesystem(temp_dir=tmp_path):
        result = runner.invoke(
            cli,
            [
                "init",
                "test_domain",
                "--description",
                "Test Description",
                "--author",
                "Test Author",
                "--organization",
                "Test Org",
            ],
        )

        assert result.exit_code == 0
        assert "Author: Test Author" in result.output
        assert "Organization: Test Org" in result.output


def test_init_existing_directory(tmp_path) -> None:
    """Test init fails if directory exists."""
    runner = CliRunner()
    with runner.isolated_filesystem(temp_dir=tmp_path):
        Path("existing").mkdir()

        result = runner.invoke(cli, ["init", "existing"])
        assert result.exit_code != 0
        assert "already exists" in result.output.lower()


def test_init_creates_templates(tmp_path) -> None:
    """Test that init creates templates directory."""
    runner = CliRunner()
    with runner.isolated_filesystem(temp_dir=tmp_path):
        result = runner.invoke(cli, ["init", "test_domain"])

        assert result.exit_code == 0
        templates_dir = Path("test_domain") / "docs" / "templates"
        assert templates_dir.exists()
