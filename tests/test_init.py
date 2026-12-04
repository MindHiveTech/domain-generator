"""Tests for domain init command."""

from pathlib import Path

import yaml
from click.testing import CliRunner

from domain_generator.cli import cli
from domain_generator.utils.paths import is_domain


def test_init_basic(tmp_path) -> None:
    """Test basic domain init creates v2 vault structure."""
    runner = CliRunner()
    with runner.isolated_filesystem(temp_dir=tmp_path):
        result = runner.invoke(cli, ["init", "test-vault"])

        assert result.exit_code == 0, result.output
        assert "initialized" in result.output.lower()

        vault_path = Path("test-vault")
        assert is_domain(vault_path)
        # v2 directories
        assert (vault_path / "raw").exists()
        assert (vault_path / "wiki").exists()
        assert (vault_path / "content").exists()
        assert (vault_path / "specs").exists()
        assert (vault_path / "standards").exists()
        assert (vault_path / "projects").exists()
        assert (vault_path / "output").exists()
        # v2 required files
        assert (vault_path / "domain.yaml").exists()
        assert (vault_path / "CLAUDE.md").exists()
        assert (vault_path / "STANDARDS.md").exists()
        assert (vault_path / "index.md").exists()
        assert (vault_path / "log.md").exists()
        assert (vault_path / ".gitignore").exists()
        assert (vault_path / "projects" / "CLAUDE.md").exists()


def test_init_creates_v2_config(tmp_path) -> None:
    """Test that init creates domain.yaml with schema_version 2."""
    runner = CliRunner()
    with runner.isolated_filesystem(temp_dir=tmp_path):
        result = runner.invoke(cli, ["init", "test-vault"])
        assert result.exit_code == 0, result.output

        with open(Path("test-vault") / "domain.yaml") as f:
            data = yaml.safe_load(f)

        assert data["schema_version"] == "2"
        assert data["name"] == "test-vault"


def test_init_with_metadata(tmp_path) -> None:
    """Test init with metadata options."""
    runner = CliRunner()
    with runner.isolated_filesystem(temp_dir=tmp_path):
        result = runner.invoke(
            cli,
            [
                "init",
                "My Test Vault",
                "--description",
                "Test Description",
                "--author",
                "Test Author",
                "--organization",
                "Test Org",
            ],
        )

        assert result.exit_code == 0, result.output
        assert "Author: Test Author" in result.output
        assert "Organization: Test Org" in result.output

        # Check the generated slug
        vault_path = Path("my-test-vault")
        assert vault_path.exists()


def test_init_existing_directory(tmp_path) -> None:
    """Test init fails if directory exists."""
    runner = CliRunner()
    with runner.isolated_filesystem(temp_dir=tmp_path):
        Path("existing").mkdir()

        result = runner.invoke(cli, ["init", "existing"])
        assert result.exit_code != 0
        assert "already exists" in result.output.lower()


def test_init_creates_spec_templates(tmp_path) -> None:
    """Test that v2 init creates spec templates directory."""
    runner = CliRunner()
    with runner.isolated_filesystem(temp_dir=tmp_path):
        result = runner.invoke(cli, ["init", "test-vault"])

        assert result.exit_code == 0, result.output
        templates_dir = Path("test-vault") / "specs" / "templates"
        assert templates_dir.exists()
        # Check at least one template exists
        template_files = list(templates_dir.glob("*.md"))
        assert len(template_files) > 0


def test_init_creates_standards(tmp_path) -> None:
    """Test that v2 init creates standards skeleton."""
    runner = CliRunner()
    with runner.isolated_filesystem(temp_dir=tmp_path):
        result = runner.invoke(cli, ["init", "test-vault"])

        assert result.exit_code == 0, result.output
        standards_dir = Path("test-vault") / "standards" / "global"
        assert standards_dir.exists()
        # Check standards files exist
        assert (standards_dir / "cicd.md").exists()
        assert (standards_dir / "testing.md").exists()


def test_init_creates_wiki_subdirs(tmp_path) -> None:
    """Test that v2 init creates wiki subdirectories."""
    runner = CliRunner()
    with runner.isolated_filesystem(temp_dir=tmp_path):
        result = runner.invoke(cli, ["init", "test-vault"])

        assert result.exit_code == 0, result.output
        wiki_path = Path("test-vault") / "wiki"
        for subdir in ["concepts", "entities", "comparisons", "syntheses", "solutions", "glossary"]:
            assert (wiki_path / subdir).exists()


def test_init_creates_raw_subdirs(tmp_path) -> None:
    """Test that v2 init creates raw subdirectories."""
    runner = CliRunner()
    with runner.isolated_filesystem(temp_dir=tmp_path):
        result = runner.invoke(cli, ["init", "test-vault"])

        assert result.exit_code == 0, result.output
        raw_path = Path("test-vault") / "raw"
        for subdir in [
            "articles",
            "papers",
            "repo-snapshots",
            "transcripts",
            "rfps",
            "datasets",
            "assets",
        ]:
            assert (raw_path / subdir).exists()


def test_init_legacy_mode(tmp_path) -> None:
    """Test init --legacy creates v1 domain structure."""
    runner = CliRunner()
    with runner.isolated_filesystem(temp_dir=tmp_path):
        result = runner.invoke(cli, ["init", "test-domain", "--legacy"])

        assert result.exit_code == 0, result.output
        domain_path = Path("test-domain")
        assert is_domain(domain_path)
        # v1 directories
        assert (domain_path / "docs").exists()
        assert (domain_path / "content").exists()
        assert (domain_path / "notes").exists()
        assert (domain_path / "projects").exists()


def test_init_no_git(tmp_path) -> None:
    """Test init --no-git skips git initialization."""
    runner = CliRunner()
    with runner.isolated_filesystem(temp_dir=tmp_path):
        result = runner.invoke(cli, ["init", "test-vault", "--no-git"])

        assert result.exit_code == 0, result.output
        vault_path = Path("test-vault")
        assert vault_path.exists()
        # No .git directory
        assert not (vault_path / ".git").exists()


def test_init_slug_from_name_with_spaces(tmp_path) -> None:
    """Test that names with spaces generate correct slugs."""
    runner = CliRunner()
    with runner.isolated_filesystem(temp_dir=tmp_path):
        result = runner.invoke(cli, ["init", "My Cool Vault"])

        assert result.exit_code == 0, result.output
        assert Path("my-cool-vault").exists()
