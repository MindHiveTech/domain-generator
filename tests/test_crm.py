"""Tests for CRM archetype — lifecycle, validation, capability gating."""

import os
from pathlib import Path

import yaml
from click.testing import CliRunner

from domain_generator.cli import cli
from domain_generator.core.vault import Vault


class TestCrmInit:
    """Tests for domain init --archetype crm."""

    def test_init_crm(self, tmp_path):
        runner = CliRunner()
        with runner.isolated_filesystem(temp_dir=tmp_path):
            result = runner.invoke(cli, ["init", "test-crm", "--archetype", "crm", "--no-git"])
            assert result.exit_code == 0, result.output
            assert "CRM" in result.output

            crm_path = Path("test-crm")
            assert crm_path.exists()
            assert (crm_path / "domain.yaml").exists()
            assert (crm_path / "pipeline").is_dir()
            assert (crm_path / "contacts").is_dir()
            assert (crm_path / "interactions").is_dir()
            assert (crm_path / "playbooks").is_dir()
            assert (crm_path / "projects").is_dir()

    def test_init_crm_domain_yaml(self, tmp_path):
        runner = CliRunner()
        with runner.isolated_filesystem(temp_dir=tmp_path):
            runner.invoke(cli, ["init", "test-crm", "--archetype", "crm", "--no-git"])

            with open(Path("test-crm") / "domain.yaml") as f:
                data = yaml.safe_load(f)

            assert data["schema_version"] == "2"
            assert data["archetype"] == "crm"

    def test_init_crm_has_pipeline_stages(self, tmp_path):
        runner = CliRunner()
        with runner.isolated_filesystem(temp_dir=tmp_path):
            runner.invoke(cli, ["init", "test-crm", "--archetype", "crm", "--no-git"])

            pipeline = Path("test-crm") / "pipeline"
            for stage in ["prospecting", "qualification", "proposal", "negotiation", "closed"]:
                assert (pipeline / stage).is_dir()

    def test_init_crm_has_contacts_subdirs(self, tmp_path):
        runner = CliRunner()
        with runner.isolated_filesystem(temp_dir=tmp_path):
            runner.invoke(cli, ["init", "test-crm", "--archetype", "crm", "--no-git"])

            contacts = Path("test-crm") / "contacts"
            assert (contacts / "companies").is_dir()
            assert (contacts / "people").is_dir()

    def test_init_crm_no_kb_dirs(self, tmp_path):
        """CRM should NOT have kb-specific directories."""
        runner = CliRunner()
        with runner.isolated_filesystem(temp_dir=tmp_path):
            runner.invoke(cli, ["init", "test-crm", "--archetype", "crm", "--no-git"])

            crm_path = Path("test-crm")
            assert not (crm_path / "raw").exists()
            assert not (crm_path / "wiki").exists()
            assert not (crm_path / "specs").exists()
            assert not (crm_path / "standards").exists()


class TestCrmValidation:
    """Tests for CRM vault validation."""

    def test_validate_valid_crm(self, tmp_crm_vault: Path):
        vault = Vault(tmp_crm_vault)
        valid, issues = vault.validate()
        assert valid, f"Issues: {issues}"

    def test_validate_crm_archetype_loaded(self, tmp_crm_vault: Path):
        vault = Vault(tmp_crm_vault)
        assert vault.archetype.name == "crm"

    def test_validate_crm_missing_dir(self, tmp_crm_vault: Path):
        import shutil

        shutil.rmtree(tmp_crm_vault / "pipeline")
        vault = Vault(tmp_crm_vault)
        valid, issues = vault.validate()
        assert not valid
        assert any("pipeline" in i for i in issues)

    def test_validate_crm_cli(self, tmp_crm_vault: Path):
        runner = CliRunner()
        old_cwd = os.getcwd()
        try:
            os.chdir(tmp_crm_vault)
            result = runner.invoke(cli, ["validate"])
            assert result.exit_code == 0, result.output
            assert "valid" in result.output.lower()
            assert "CRM" in result.output
        finally:
            os.chdir(old_cwd)


class TestCrmStatus:
    """Tests for CRM vault status."""

    def test_status_crm(self, tmp_crm_vault: Path):
        vault = Vault(tmp_crm_vault)
        s = vault.status()
        assert s["archetype"] == "crm"
        assert "Pipeline deals" in s["metrics"]
        assert "Companies" in s["metrics"]

    def test_status_crm_with_content(self, tmp_crm_vault: Path):
        (tmp_crm_vault / "pipeline" / "prospecting" / "acme-deal.md").write_text("# Acme Deal\n")
        (tmp_crm_vault / "contacts" / "companies" / "acme.md").write_text("# Acme Corp\n")

        vault = Vault(tmp_crm_vault)
        s = vault.status()
        assert s["metrics"]["Pipeline deals"] >= 1
        assert s["metrics"]["Companies"] >= 1

    def test_status_crm_cli(self, tmp_crm_vault: Path):
        runner = CliRunner()
        old_cwd = os.getcwd()
        try:
            os.chdir(tmp_crm_vault)
            result = runner.invoke(cli, ["status"])
            assert result.exit_code == 0, result.output
            assert "CRM" in result.output
        finally:
            os.chdir(old_cwd)


class TestCrmCapabilityGating:
    """Tests that kb-only commands are rejected on CRM vaults."""

    def test_ingest_rejected(self, tmp_crm_vault: Path, tmp_path: Path):
        source = tmp_path / "article.md"
        source.write_text("# Article\n")

        runner = CliRunner()
        old_cwd = os.getcwd()
        try:
            os.chdir(tmp_crm_vault)
            result = runner.invoke(cli, ["ingest", str(source)])
            assert result.exit_code != 0
            assert "not available" in result.output.lower() or "CRM" in result.output
        finally:
            os.chdir(old_cwd)

    def test_index_rejected(self, tmp_crm_vault: Path):
        runner = CliRunner()
        old_cwd = os.getcwd()
        try:
            os.chdir(tmp_crm_vault)
            result = runner.invoke(cli, ["index"])
            assert result.exit_code != 0
            assert "not available" in result.output.lower() or "CRM" in result.output
        finally:
            os.chdir(old_cwd)

    def test_standards_rejected(self, tmp_crm_vault: Path):
        runner = CliRunner()
        old_cwd = os.getcwd()
        try:
            os.chdir(tmp_crm_vault)
            result = runner.invoke(cli, ["standards", "show"])
            assert result.exit_code != 0
            assert "not available" in result.output.lower() or "CRM" in result.output
        finally:
            os.chdir(old_cwd)

    def test_log_works_on_crm(self, tmp_crm_vault: Path):
        runner = CliRunner()
        old_cwd = os.getcwd()
        try:
            os.chdir(tmp_crm_vault)
            result = runner.invoke(cli, ["log", "Contacted Acme", "-c", "call"])
            assert result.exit_code == 0, result.output
            assert "Logged" in result.output
        finally:
            os.chdir(old_cwd)

    def test_log_invalid_category_on_crm(self, tmp_crm_vault: Path):
        """kb-specific category rejected on CRM."""
        runner = CliRunner()
        old_cwd = os.getcwd()
        try:
            os.chdir(tmp_crm_vault)
            result = runner.invoke(cli, ["log", "test", "-c", "ingest"])
            assert result.exit_code != 0
            assert "invalid" in result.output.lower()
        finally:
            os.chdir(old_cwd)

    def test_add_project_works_on_crm(self, tmp_crm_vault: Path):
        """add-project should work on CRM (it has projects/)."""
        runner = CliRunner()
        old_cwd = os.getcwd()
        try:
            os.chdir(tmp_crm_vault)
            result = runner.invoke(cli, ["add-project", "crm-api", "--template", "python"])
            assert result.exit_code == 0, result.output
            assert "Scaffolded" in result.output
        finally:
            os.chdir(old_cwd)


class TestCrmInitUnknownArchetype:
    """Test that unknown archetypes are rejected."""

    def test_unknown_archetype(self, tmp_path):
        runner = CliRunner()
        with runner.isolated_filesystem(temp_dir=tmp_path):
            result = runner.invoke(cli, ["init", "test", "--archetype", "unknown"])
            assert result.exit_code != 0
            assert "unknown" in result.output.lower()
