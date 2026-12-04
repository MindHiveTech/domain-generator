"""Tests for domain convert command."""

from pathlib import Path

import yaml
from click.testing import CliRunner

from domain_generator.cli import cli
from domain_generator.utils.paths import is_domain


def test_convert_empty_directory(tmp_path: Path) -> None:
    """Test converting empty directory creates v2 vault."""
    runner = CliRunner()
    empty_dir = tmp_path / "empty"
    empty_dir.mkdir()

    result = runner.invoke(cli, ["convert", str(empty_dir)])

    assert result.exit_code == 0
    assert "converted" in result.output.lower() or "vault" in result.output.lower()
    assert is_domain(empty_dir)

    # Verify v2 structure
    assert (empty_dir / "raw").is_dir()
    assert (empty_dir / "wiki").is_dir()
    assert (empty_dir / "specs").is_dir()

    with open(empty_dir / "domain.yaml") as f:
        data = yaml.safe_load(f)
    assert data["schema_version"] == "2"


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


def test_convert_already_v1_domain_suggests_migrate(tmp_domain: Path) -> None:
    """Test converting a v1 domain suggests 'domain migrate'."""
    runner = CliRunner()

    result = runner.invoke(cli, ["convert", str(tmp_domain)])

    assert result.exit_code == 0
    assert "already a v1 domain" in result.output.lower()
    assert "converted" in result.output.lower()
    assert "migrate" in result.output.lower()


def test_convert_already_v2_vault(tmp_vault: Path) -> None:
    """Test converting a v2 vault is a no-op."""
    runner = CliRunner()

    result = runner.invoke(cli, ["convert", str(tmp_vault)])

    assert result.exit_code == 0
    assert "already a v2 vault" in result.output.lower()


def test_convert_legacy_mode(tmp_path: Path) -> None:
    """Test convert --legacy creates v1 structure."""
    runner = CliRunner()
    empty_dir = tmp_path / "empty"
    empty_dir.mkdir()

    result = runner.invoke(cli, ["convert", str(empty_dir), "--legacy"])

    assert result.exit_code == 0
    assert is_domain(empty_dir)
    assert (empty_dir / "docs").is_dir()
    assert (empty_dir / "notes").is_dir()
    assert (empty_dir / ".domain").is_dir()


def test_convert_creates_gitignore(tmp_path: Path) -> None:
    """Test that convert creates .gitignore with correct patterns."""
    runner = CliRunner()
    empty_dir = tmp_path / "empty"
    empty_dir.mkdir()

    result = runner.invoke(cli, ["convert", str(empty_dir)])

    assert result.exit_code == 0
    gitignore = empty_dir / ".gitignore"
    assert gitignore.exists()
    content = gitignore.read_text()
    assert "projects/*/" in content
    assert "output/" in content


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


def test_convert_creates_v2_required_files(tmp_path: Path) -> None:
    """Test that v2 convert creates all required files."""
    runner = CliRunner()
    empty_dir = tmp_path / "empty"
    empty_dir.mkdir()

    result = runner.invoke(cli, ["convert", str(empty_dir)])

    assert result.exit_code == 0
    assert (empty_dir / "STANDARDS.md").exists()
    assert (empty_dir / "index.md").exists()
    assert (empty_dir / "log.md").exists()
    assert (empty_dir / "projects" / "CLAUDE.md").exists()
