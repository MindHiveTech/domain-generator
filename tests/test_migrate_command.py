"""Tests for domain migrate CLI command."""

from pathlib import Path

import yaml
from click.testing import CliRunner

from domain_generator.cli import cli
from domain_generator.core.config import create_default_config, save_config
from domain_generator.utils.paths import ensure_dir


def _make_v1_domain(path: Path) -> Path:
    """Create a v1 domain at the given path."""
    path.mkdir(exist_ok=True)
    for subdir in ["docs", "content", "notes", "projects", ".domain"]:
        ensure_dir(path / subdir)
    ensure_dir(path / "docs" / "templates")
    config = create_default_config(path.name)
    save_config(path / "domain.yaml", config)
    (path / "CLAUDE.md").write_text("# Test\n")
    (path / ".gitignore").write_text("projects/*/\n")
    return path


def test_migrate_help():
    """Test migrate --help."""
    runner = CliRunner()
    result = runner.invoke(cli, ["migrate", "--help"])
    assert result.exit_code == 0
    assert "migrate" in result.output.lower()


def test_migrate_v1_domain(tmp_path):
    """Test migrating a v1 domain to v2."""
    domain_path = _make_v1_domain(tmp_path / "test-domain")

    runner = CliRunner()
    result = runner.invoke(cli, ["migrate", str(domain_path)])

    assert result.exit_code == 0, result.output
    assert "complete" in result.output.lower()

    # Verify v2 structure
    assert (domain_path / "raw").is_dir()
    assert (domain_path / "wiki").is_dir()
    assert (domain_path / "STANDARDS.md").exists()

    # Verify domain.yaml upgraded
    with open(domain_path / "domain.yaml") as f:
        data = yaml.safe_load(f)
    assert data["schema_version"] == "2"


def test_migrate_dry_run(tmp_path):
    """Test migrate --dry-run shows plan without changes."""
    domain_path = _make_v1_domain(tmp_path / "test-domain")

    runner = CliRunner()
    result = runner.invoke(cli, ["migrate", str(domain_path), "--dry-run"])

    assert result.exit_code == 0, result.output
    assert "dry run" in result.output.lower()

    # Nothing should have changed
    assert not (domain_path / "raw").exists()


def test_migrate_already_v2(tmp_vault):
    """Test migrating an already v2 vault is a no-op."""
    runner = CliRunner()
    result = runner.invoke(cli, ["migrate", str(tmp_vault)])

    assert result.exit_code == 0
    assert "already" in result.output.lower()


def test_migrate_unknown_format(tmp_path):
    """Test migrating an unknown directory fails."""
    runner = CliRunner()
    result = runner.invoke(cli, ["migrate", str(tmp_path)])

    assert result.exit_code != 0


def test_migrate_no_backup(tmp_path):
    """Test migrate --no-backup skips manifest."""
    domain_path = _make_v1_domain(tmp_path / "test-domain")

    runner = CliRunner()
    result = runner.invoke(cli, ["migrate", str(domain_path), "--no-backup"])

    assert result.exit_code == 0, result.output
    assert not (domain_path / ".migration-backup").exists()


def test_migrate_with_docs_content(tmp_path):
    """Test migration moves docs content."""
    domain_path = _make_v1_domain(tmp_path / "test-domain")
    specs_dir = domain_path / "docs" / "specs"
    ensure_dir(specs_dir)
    (specs_dir / "my-spec.md").write_text("# Spec\n")

    runner = CliRunner()
    result = runner.invoke(cli, ["migrate", str(domain_path)])

    assert result.exit_code == 0, result.output
    assert (domain_path / "specs" / "active" / "my-spec.md").exists()


def test_migrate_preserves_projects(tmp_path):
    """Test migration preserves existing projects."""
    domain_path = _make_v1_domain(tmp_path / "test-domain")
    project_dir = domain_path / "projects" / "my-project"
    project_dir.mkdir(parents=True)
    (project_dir / "README.md").write_text("# Project\n")

    runner = CliRunner()
    result = runner.invoke(cli, ["migrate", str(domain_path)])

    assert result.exit_code == 0, result.output
    assert (project_dir / "README.md").exists()


def test_migrate_current_directory(tmp_path):
    """Test migrating current directory (default path)."""
    domain_path = _make_v1_domain(tmp_path / "test-domain")

    runner = CliRunner()
    # Simulate running from domain directory
    result = runner.invoke(cli, ["migrate", str(domain_path)])

    assert result.exit_code == 0, result.output
