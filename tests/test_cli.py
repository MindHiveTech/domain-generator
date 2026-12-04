"""Tests for CLI."""

from click.testing import CliRunner

from domain_generator import __version__
from domain_generator.cli import cli


def test_cli_help() -> None:
    """Test CLI help."""
    runner = CliRunner()
    result = runner.invoke(cli, ["--help"])
    assert result.exit_code == 0
    assert "Domain Generator" in result.output
    assert "Usage:" in result.output


def test_cli_version() -> None:
    """Test CLI version."""
    runner = CliRunner()
    result = runner.invoke(cli, ["--version"])
    assert result.exit_code == 0
    assert __version__ in result.output


def test_cli_no_command() -> None:
    """Test CLI with no command shows help."""
    runner = CliRunner()
    result = runner.invoke(cli, [])
    assert result.exit_code == 0
    assert "Domain Generator" in result.output


def test_init_help() -> None:
    """Test init command help."""
    runner = CliRunner()
    result = runner.invoke(cli, ["init", "--help"])
    assert result.exit_code == 0
    assert "Initialize a new domain" in result.output


def test_convert_help() -> None:
    """Test convert command help."""
    runner = CliRunner()
    result = runner.invoke(cli, ["convert", "--help"])
    assert result.exit_code == 0
    assert "Convert" in result.output


def test_discover_help() -> None:
    """Test discover command help."""
    runner = CliRunner()
    result = runner.invoke(cli, ["discover", "--help"])
    assert result.exit_code == 0
    assert "Discover" in result.output


def test_sync_help() -> None:
    """Test sync command help."""
    runner = CliRunner()
    result = runner.invoke(cli, ["sync", "--help"])
    assert result.exit_code == 0
    assert "Synchronize" in result.output


def test_status_help() -> None:
    """Test status command help."""
    runner = CliRunner()
    result = runner.invoke(cli, ["status", "--help"])
    assert result.exit_code == 0
    assert "status" in result.output.lower()


def test_validate_help() -> None:
    """Test validate command help."""
    runner = CliRunner()
    result = runner.invoke(cli, ["validate", "--help"])
    assert result.exit_code == 0
    assert "Validate" in result.output


def test_add_project_help() -> None:
    """Test add-project command help."""
    runner = CliRunner()
    result = runner.invoke(cli, ["add-project", "--help"])
    assert result.exit_code == 0
    assert "Add a project" in result.output
