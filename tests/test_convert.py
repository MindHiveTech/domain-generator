"""Tests for domain convert command."""

from pathlib import Path

from click.testing import CliRunner

from domain_generator.cli import cli
from domain_generator.utils.paths import is_domain


def test_convert_empty_directory(tmp_path: Path) -> None:
    """Test converting empty directory."""
    runner = CliRunner()
    empty_dir = tmp_path / "empty"
    empty_dir.mkdir()

    result = runner.invoke(cli, ["convert", str(empty_dir)])

    assert result.exit_code == 0
    assert "converted" in result.output.lower()
    assert is_domain(empty_dir)


def test_convert_with_obsidian_vault(tmp_path: Path) -> None:
    """Test converting Obsidian vault."""
    runner = CliRunner()
    vault_dir = tmp_path / "vault"
    vault_dir.mkdir()
    (vault_dir / ".obsidian").mkdir()

    result = runner.invoke(cli, ["convert", str(vault_dir)])

    assert result.exit_code == 0
    assert "obsidian vault" in result.output.lower()
    assert is_domain(vault_dir)
    assert (vault_dir / ".obsidian").exists()  # Preserved


def test_convert_already_domain(tmp_domain: Path) -> None:
    """Test converting already-a-domain directory."""
    runner = CliRunner()

    result = runner.invoke(cli, ["convert", str(tmp_domain)])

    assert result.exit_code == 0
    assert "already a valid domain" in result.output.lower()


def test_convert_creates_gitignore(tmp_path: Path) -> None:
    """Test that convert creates/updates .gitignore."""
    runner = CliRunner()
    empty_dir = tmp_path / "empty"
    empty_dir.mkdir()

    result = runner.invoke(cli, ["convert", str(empty_dir)])

    assert result.exit_code == 0
    gitignore = empty_dir / ".gitignore"
    assert gitignore.exists()
    assert "projects/*/" in gitignore.read_text()


def test_convert_nonexistent_path(tmp_path: Path) -> None:
    """Test convert fails for nonexistent path."""
    runner = CliRunner()
    nonexistent = tmp_path / "nonexistent"

    result = runner.invoke(cli, ["convert", str(nonexistent)])

    assert result.exit_code != 0
    assert "does not exist" in result.output.lower() or "no such file" in result.output.lower()


def test_convert_file_not_directory(tmp_path: Path) -> None:
    """Test convert fails for file path."""
    runner = CliRunner()
    file_path = tmp_path / "file.txt"
    file_path.write_text("test")

    result = runner.invoke(cli, ["convert", str(file_path)])

    assert result.exit_code != 0
    assert "not a directory" in result.output.lower()
