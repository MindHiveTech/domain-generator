"""Tests for schema versioning."""

from pathlib import Path

import pytest

from domain_generator.core.versioning import (
    CURRENT_SCHEMA_VERSION,
    detect_format,
    detect_schema_version,
    is_legacy_domain,
    is_v2_vault,
)


class TestDetectSchemaVersion:
    """Tests for detect_schema_version()."""

    def test_v1_no_schema_version_field(self, tmp_domain: Path):
        """v1 domain without schema_version field returns '1'."""
        assert detect_schema_version(tmp_domain) == "1"

    def test_v1_explicit_schema_version(self, tmp_path: Path):
        """Explicit schema_version: '1' returns '1'."""
        config_path = tmp_path / "domain.yaml"
        config_path.write_text('schema_version: "1"\nname: test\n')
        assert detect_schema_version(tmp_path) == "1"

    def test_v2_schema_version(self, tmp_vault: Path):
        """v2 vault returns '2'."""
        assert detect_schema_version(tmp_vault) == "2"

    def test_missing_domain_yaml(self, tmp_path: Path):
        """Missing domain.yaml returns '1' (default)."""
        assert detect_schema_version(tmp_path) == "1"

    def test_empty_domain_yaml(self, tmp_path: Path):
        """Empty domain.yaml returns '1'."""
        (tmp_path / "domain.yaml").write_text("")
        assert detect_schema_version(tmp_path) == "1"

    def test_invalid_yaml(self, tmp_path: Path):
        """Invalid YAML returns '1'."""
        (tmp_path / "domain.yaml").write_text(":\n  :\n    invalid: [")
        assert detect_schema_version(tmp_path) == "1"

    def test_unknown_version(self, tmp_path: Path):
        """Unknown schema version returns '1'."""
        (tmp_path / "domain.yaml").write_text('schema_version: "99"\nname: test\n')
        assert detect_schema_version(tmp_path) == "1"

    def test_numeric_version(self, tmp_path: Path):
        """Numeric schema_version (not string) is handled."""
        (tmp_path / "domain.yaml").write_text("schema_version: 2\nname: test\n")
        assert detect_schema_version(tmp_path) == "2"

    def test_accepts_file_path(self, tmp_domain: Path):
        """Can pass path to domain.yaml directly."""
        assert detect_schema_version(tmp_domain / "domain.yaml") == "1"


class TestIsLegacyDomain:
    """Tests for is_legacy_domain()."""

    def test_v1_is_legacy(self, tmp_domain: Path):
        assert is_legacy_domain(tmp_domain) is True

    def test_v2_is_not_legacy(self, tmp_vault: Path):
        assert is_legacy_domain(tmp_vault) is False

    def test_missing_is_legacy(self, tmp_path: Path):
        assert is_legacy_domain(tmp_path) is True


class TestIsV2Vault:
    """Tests for is_v2_vault()."""

    def test_v2_vault(self, tmp_vault: Path):
        assert is_v2_vault(tmp_vault) is True

    def test_v1_domain(self, tmp_domain: Path):
        assert is_v2_vault(tmp_domain) is False


class TestDetectFormat:
    """Tests for detect_format()."""

    def test_v1_domain(self, tmp_domain: Path):
        assert detect_format(tmp_domain) == "v1"

    def test_v2_vault(self, tmp_vault: Path):
        assert detect_format(tmp_vault) == "v2"

    def test_obsidian_vault(self, tmp_path: Path):
        """Directory with .obsidian/ but no domain.yaml is an Obsidian vault."""
        (tmp_path / ".obsidian").mkdir()
        assert detect_format(tmp_path) == "obsidian_vault"

    def test_unknown_directory(self, tmp_path: Path):
        """Empty directory is unknown."""
        assert detect_format(tmp_path) == "unknown"

    def test_nonexistent_path(self, tmp_path: Path):
        """Nonexistent path is unknown."""
        assert detect_format(tmp_path / "nonexistent") == "unknown"

    def test_obsidian_vault_with_domain_yaml(self, tmp_domain: Path):
        """Obsidian vault that also has domain.yaml is detected as domain."""
        (tmp_domain / ".obsidian").mkdir()
        assert detect_format(tmp_domain) == "v1"


class TestCurrentSchemaVersion:
    """Tests for CURRENT_SCHEMA_VERSION constant."""

    def test_current_version_is_2(self):
        assert CURRENT_SCHEMA_VERSION == "2"
