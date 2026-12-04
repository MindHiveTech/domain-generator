"""Tests for Vault class (v2 schema)."""

from pathlib import Path

import pytest

from domain_generator.core.domain import DomainError
from domain_generator.core.vault import Vault, load_workspace


class TestVault:
    """Tests for Vault class."""

    def test_init(self, tmp_vault: Path):
        vault = Vault(tmp_vault)
        assert vault.path == tmp_vault

    def test_init_nonexistent(self, tmp_path: Path):
        with pytest.raises(DomainError):
            Vault(tmp_path / "nonexistent")

    def test_init_not_domain(self, tmp_path: Path):
        with pytest.raises(DomainError):
            Vault(tmp_path)

    def test_config(self, tmp_vault: Path):
        vault = Vault(tmp_vault)
        config = vault.config
        assert config is not None
        assert config.schema_version == "2"
        assert config.name == "Test Vault"

    def test_archetype_loaded(self, tmp_vault: Path):
        vault = Vault(tmp_vault)
        assert vault.archetype.name == "kb"

    def test_validate_valid(self, tmp_vault: Path):
        vault = Vault(tmp_vault)
        valid, issues = vault.validate()
        assert valid, f"Issues: {issues}"

    def test_validate_missing_dir(self, tmp_vault: Path):
        import shutil

        shutil.rmtree(tmp_vault / "raw")
        vault = Vault(tmp_vault)
        valid, issues = vault.validate()
        assert not valid
        assert any("raw" in i for i in issues)

    def test_validate_missing_standards_md(self, tmp_vault: Path):
        (tmp_vault / "STANDARDS.md").unlink()
        vault = Vault(tmp_vault)
        valid, issues = vault.validate()
        assert not valid
        assert any("STANDARDS.md" in i for i in issues)

    def test_validate_missing_index_md(self, tmp_vault: Path):
        (tmp_vault / "index.md").unlink()
        vault = Vault(tmp_vault)
        valid, issues = vault.validate()
        assert not valid
        assert any("index.md" in i for i in issues)

    def test_validate_missing_log_md(self, tmp_vault: Path):
        (tmp_vault / "log.md").unlink()
        vault = Vault(tmp_vault)
        valid, issues = vault.validate()
        assert not valid
        assert any("log.md" in i for i in issues)

    def test_validate_missing_gitignore_output(self, tmp_vault: Path):
        (tmp_vault / ".gitignore").write_text("projects/*/\n")
        vault = Vault(tmp_vault)
        valid, issues = vault.validate()
        assert not valid
        assert any("output" in i for i in issues)

    def test_validate_missing_projects_claude(self, tmp_vault: Path):
        (tmp_vault / "projects" / "CLAUDE.md").unlink()
        vault = Vault(tmp_vault)
        valid, issues = vault.validate()
        assert not valid
        assert any("projects/CLAUDE.md" in i for i in issues)

    def test_status(self, tmp_vault: Path):
        vault = Vault(tmp_vault)
        s = vault.status()
        assert s["name"] == "Test Vault"
        assert s["schema_version"] == "2"
        assert s["archetype"] == "kb"
        assert s["projects_count"] == 0
        assert "metrics" in s
        assert "Raw sources" in s["metrics"]
        assert "Wiki pages" in s["metrics"]
        assert "Specs" in s["metrics"]

    def test_status_with_content(self, tmp_vault: Path):
        (tmp_vault / "wiki" / "concepts" / "test.md").write_text("# Test\n")
        (tmp_vault / "raw" / "articles" / "article.md").write_text("# Article\n")

        vault = Vault(tmp_vault)
        s = vault.status()
        assert s["metrics"]["Wiki pages"] == 1
        assert s["metrics"]["Raw sources"] == 1

    def test_projects_property(self, tmp_vault_with_project_group):
        vault_path, _, _ = tmp_vault_with_project_group
        vault = Vault(vault_path)
        projects = vault.projects
        assert projects.total_count == 1


class TestLoadWorkspace:
    """Tests for load_workspace() factory."""

    def test_load_v2_vault(self, tmp_vault: Path):
        workspace = load_workspace(tmp_vault)
        assert isinstance(workspace, Vault)

    def test_load_v1_domain(self, tmp_domain: Path):
        from domain_generator.core.domain import Domain

        workspace = load_workspace(tmp_domain)
        assert isinstance(workspace, Domain)

    def test_load_nonexistent(self, tmp_path: Path):
        with pytest.raises(DomainError):
            load_workspace(tmp_path / "nonexistent")
