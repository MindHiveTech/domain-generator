"""Tests for vault configuration (v2 schema)."""

from pathlib import Path

import pytest
import yaml

from domain_generator.core.vault_config import (
    AuthorConfig,
    FrontmatterConfig,
    GitHubConfig,
    ProjectGroupConfig,
    VaultConfig,
    create_default_vault_config,
    load_vault_config,
    save_vault_config,
    validate_vault_config,
)


class TestVaultConfig:
    """Tests for VaultConfig dataclass."""

    def test_default_values(self):
        config = VaultConfig(name="Test")
        assert config.schema_version == "2"
        assert config.name == "Test"
        assert config.slug == ""
        assert config.status == "active"
        assert config.tags == []
        assert config.project_groups == []

    def test_to_dict(self):
        config = VaultConfig(
            name="Test Vault",
            slug="test-vault",
            description="A test vault",
            author=AuthorConfig(name="Alice", email="alice@test.com"),
            organization="TestOrg",
            tags=["test", "demo"],
        )
        d = config.to_dict()
        assert d["schema_version"] == "2"
        assert d["name"] == "Test Vault"
        assert d["slug"] == "test-vault"
        assert d["author"]["name"] == "Alice"
        assert d["author"]["email"] == "alice@test.com"
        assert d["tags"] == ["test", "demo"]

    def test_to_dict_with_github(self):
        config = VaultConfig(
            name="Test",
            github=GitHubConfig(org="myorg", repo="myrepo"),
        )
        d = config.to_dict()
        assert d["github"]["org"] == "myorg"
        assert d["github"]["repo"] == "myrepo"

    def test_to_dict_without_github(self):
        config = VaultConfig(name="Test")
        d = config.to_dict()
        assert "github" not in d

    def test_to_dict_with_project_groups(self):
        config = VaultConfig(
            name="Test",
            project_groups=[
                ProjectGroupConfig(name="edge-ai", path="edge-ai", technology="Python"),
            ],
        )
        d = config.to_dict()
        assert len(d["project_groups"]) == 1
        assert d["project_groups"][0]["name"] == "edge-ai"

    def test_extra_fields_preserved(self):
        config = VaultConfig(name="Test", extra_fields={"custom_key": "custom_value"})
        d = config.to_dict()
        assert d["custom_key"] == "custom_value"


class TestLoadVaultConfig:
    """Tests for load_vault_config()."""

    def test_load_valid_v2(self, tmp_vault: Path):
        config = load_vault_config(tmp_vault / "domain.yaml")
        assert config is not None
        assert config.schema_version == "2"
        assert config.name == "Test Vault"

    def test_load_nonexistent(self, tmp_path: Path):
        config = load_vault_config(tmp_path / "domain.yaml")
        assert config is None

    def test_load_v1_returns_none(self, tmp_domain: Path):
        """Loading a v1 config via vault loader returns None."""
        config = load_vault_config(tmp_domain / "domain.yaml")
        assert config is None

    def test_load_empty_file(self, tmp_path: Path):
        (tmp_path / "domain.yaml").write_text("")
        config = load_vault_config(tmp_path / "domain.yaml")
        assert config is None

    def test_load_with_author_dict(self, tmp_path: Path):
        data = {
            "schema_version": "2",
            "name": "Test",
            "slug": "test",
            "author": {"name": "Alice", "email": "alice@test.com"},
        }
        (tmp_path / "domain.yaml").write_text(yaml.dump(data))
        config = load_vault_config(tmp_path / "domain.yaml")
        assert config is not None
        assert config.author.name == "Alice"
        assert config.author.email == "alice@test.com"

    def test_load_with_author_string(self, tmp_path: Path):
        data = {
            "schema_version": "2",
            "name": "Test",
            "slug": "test",
            "author": "Bob",
        }
        (tmp_path / "domain.yaml").write_text(yaml.dump(data))
        config = load_vault_config(tmp_path / "domain.yaml")
        assert config is not None
        assert config.author.name == "Bob"

    def test_load_with_github(self, tmp_path: Path):
        data = {
            "schema_version": "2",
            "name": "Test",
            "slug": "test",
            "github": {"org": "myorg", "repo": "myrepo"},
        }
        (tmp_path / "domain.yaml").write_text(yaml.dump(data))
        config = load_vault_config(tmp_path / "domain.yaml")
        assert config is not None
        assert config.github is not None
        assert config.github.org == "myorg"

    def test_load_with_project_groups(self, tmp_path: Path):
        data = {
            "schema_version": "2",
            "name": "Test",
            "slug": "test",
            "project_groups": [
                {"name": "edge-ai", "path": "edge-ai", "technology": "Python"},
            ],
        }
        (tmp_path / "domain.yaml").write_text(yaml.dump(data))
        config = load_vault_config(tmp_path / "domain.yaml")
        assert config is not None
        assert len(config.project_groups) == 1
        assert config.project_groups[0].name == "edge-ai"

    def test_load_extra_fields(self, tmp_path: Path):
        data = {
            "schema_version": "2",
            "name": "Test",
            "slug": "test",
            "custom_field": "custom_value",
        }
        (tmp_path / "domain.yaml").write_text(yaml.dump(data))
        config = load_vault_config(tmp_path / "domain.yaml")
        assert config is not None
        assert config.extra_fields["custom_field"] == "custom_value"

    def test_load_invalid_yaml_raises(self, tmp_path: Path):
        (tmp_path / "domain.yaml").write_text(":\n  invalid: [")
        with pytest.raises(yaml.YAMLError):
            load_vault_config(tmp_path / "domain.yaml")


class TestSaveVaultConfig:
    """Tests for save_vault_config()."""

    def test_save_and_reload(self, tmp_path: Path):
        config = create_default_vault_config(
            "Round Trip Test",
            description="Testing round trip",
            author="Alice",
        )
        path = tmp_path / "domain.yaml"
        assert save_vault_config(path, config) is True

        loaded = load_vault_config(path)
        assert loaded is not None
        assert loaded.name == "Round Trip Test"
        assert loaded.schema_version == "2"
        assert loaded.description == "Testing round trip"
        assert loaded.author.name == "Alice"

    def test_save_creates_file(self, tmp_path: Path):
        config = VaultConfig(name="Test", slug="test")
        path = tmp_path / "domain.yaml"
        save_vault_config(path, config)
        assert path.exists()

    def test_saved_yaml_has_schema_version(self, tmp_path: Path):
        config = VaultConfig(name="Test", slug="test")
        path = tmp_path / "domain.yaml"
        save_vault_config(path, config)

        with open(path) as f:
            data = yaml.safe_load(f)
        assert data["schema_version"] == "2"


class TestValidateVaultConfig:
    """Tests for validate_vault_config()."""

    def test_valid_config(self):
        config = VaultConfig(name="Test", slug="test")
        valid, errors = validate_vault_config(config)
        assert valid is True
        assert errors == []

    def test_missing_name(self):
        config = VaultConfig(name="", slug="test")
        valid, errors = validate_vault_config(config)
        assert valid is False
        assert any("name" in e for e in errors)

    def test_missing_slug(self):
        config = VaultConfig(name="Test", slug="")
        valid, errors = validate_vault_config(config)
        assert valid is False
        assert any("slug" in e for e in errors)

    def test_invalid_slug(self):
        config = VaultConfig(name="Test", slug="Invalid Slug!")
        valid, errors = validate_vault_config(config)
        assert valid is False
        assert any("slug" in e for e in errors)

    def test_valid_slug_formats(self):
        for slug in ["a", "test", "my-vault", "cyber-2024", "a1"]:
            config = VaultConfig(name="Test", slug=slug)
            valid, errors = validate_vault_config(config)
            assert valid is True, f"Slug '{slug}' should be valid but got errors: {errors}"

    def test_invalid_status(self):
        config = VaultConfig(name="Test", slug="test", status="invalid")
        valid, errors = validate_vault_config(config)
        assert valid is False
        assert any("status" in e for e in errors)

    def test_wrong_schema_version(self):
        config = VaultConfig(name="Test", slug="test", schema_version="1")
        valid, errors = validate_vault_config(config)
        assert valid is False
        assert any("schema_version" in e for e in errors)


class TestCreateDefaultVaultConfig:
    """Tests for create_default_vault_config()."""

    def test_basic_creation(self):
        config = create_default_vault_config("My Vault")
        assert config.name == "My Vault"
        assert config.slug == "my-vault"
        assert config.schema_version == "2"
        assert config.status == "active"
        assert config.created != ""
        assert config.last_updated != ""

    def test_slug_generation(self):
        config = create_default_vault_config("My Cool Vault")
        assert config.slug == "my-cool-vault"

    def test_slug_with_underscores(self):
        config = create_default_vault_config("my_vault_name")
        assert config.slug == "my-vault-name"

    def test_custom_slug(self):
        config = create_default_vault_config("My Vault", slug="custom-slug")
        assert config.slug == "custom-slug"

    def test_with_author(self):
        config = create_default_vault_config("Test", author="Alice")
        assert config.author.name == "Alice"

    def test_with_author_email(self):
        config = create_default_vault_config("Test", author_name="Alice", author_email="a@b.com")
        assert config.author.name == "Alice"
        assert config.author.email == "a@b.com"

    def test_with_github(self):
        config = create_default_vault_config("Test", github_org="myorg", github_repo="myrepo")
        assert config.github is not None
        assert config.github.org == "myorg"
        assert config.github.repo == "myrepo"

    def test_github_repo_defaults_to_slug(self):
        config = create_default_vault_config("My Vault", github_org="myorg")
        assert config.github is not None
        assert config.github.repo == "my-vault"

    def test_with_tags(self):
        config = create_default_vault_config("Test", tags=["cyber", "research"])
        assert config.tags == ["cyber", "research"]
