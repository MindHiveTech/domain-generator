"""Tests for the archetype system."""

from pathlib import Path

import pytest
import yaml

from domain_generator.core.archetype import (
    CRM_SCHEMA,
    KB_SCHEMA,
    ArchetypeSchema,
    get_archetype,
    get_default_archetype,
    list_archetypes,
    load_archetype_for_vault,
    register_archetype,
)


class TestArchetypeSchema:
    """Tests for ArchetypeSchema dataclass."""

    def test_kb_schema_exists(self):
        assert KB_SCHEMA.name == "kb"
        assert KB_SCHEMA.display_name == "Knowledge Base"

    def test_crm_schema_exists(self):
        assert CRM_SCHEMA.name == "crm"
        assert CRM_SCHEMA.display_name == "CRM"

    def test_kb_has_expected_dirs(self):
        assert "raw" in KB_SCHEMA.dirs
        assert "wiki" in KB_SCHEMA.dirs
        assert "projects" in KB_SCHEMA.dirs
        assert "specs" in KB_SCHEMA.dirs
        assert "standards" in KB_SCHEMA.dirs

    def test_crm_has_expected_dirs(self):
        assert "pipeline" in CRM_SCHEMA.dirs
        assert "contacts" in CRM_SCHEMA.dirs
        assert "interactions" in CRM_SCHEMA.dirs
        assert "projects" in CRM_SCHEMA.dirs

    def test_kb_capabilities(self):
        assert KB_SCHEMA.has_standards is True
        assert KB_SCHEMA.has_wiki is True
        assert KB_SCHEMA.has_ingest is True
        assert KB_SCHEMA.has_specs is True
        assert KB_SCHEMA.has_log is True
        assert KB_SCHEMA.has_index is True

    def test_crm_capabilities(self):
        assert CRM_SCHEMA.has_standards is False
        assert CRM_SCHEMA.has_wiki is False
        assert CRM_SCHEMA.has_ingest is False
        assert CRM_SCHEMA.has_specs is False
        assert CRM_SCHEMA.has_log is True
        assert CRM_SCHEMA.has_index is False

    def test_kb_has_ingest_config(self):
        assert KB_SCHEMA.ingest_dir == "raw"
        assert len(KB_SCHEMA.ingest_valid_types) > 0
        assert ".md" in KB_SCHEMA.ingest_extension_map

    def test_kb_has_status_metrics(self):
        assert len(KB_SCHEMA.status_metrics) > 0
        labels = [m[0] for m in KB_SCHEMA.status_metrics]
        assert "Raw sources" in labels
        assert "Wiki pages" in labels

    def test_crm_has_status_metrics(self):
        assert len(CRM_SCHEMA.status_metrics) > 0
        labels = [m[0] for m in CRM_SCHEMA.status_metrics]
        assert "Pipeline deals" in labels
        assert "Companies" in labels

    def test_kb_has_standards_skeleton(self):
        assert len(KB_SCHEMA.standards_skeleton) > 0
        assert "cicd.md" in KB_SCHEMA.standards_skeleton

    def test_crm_has_no_standards_skeleton(self):
        assert len(CRM_SCHEMA.standards_skeleton) == 0

    def test_schema_is_frozen(self):
        with pytest.raises(AttributeError):
            KB_SCHEMA.name = "modified"  # type: ignore[misc]


class TestRegistry:
    """Tests for the archetype registry."""

    def test_get_kb(self):
        schema = get_archetype("kb")
        assert schema is KB_SCHEMA

    def test_get_crm(self):
        schema = get_archetype("crm")
        assert schema is CRM_SCHEMA

    def test_get_unknown_raises(self):
        with pytest.raises(KeyError) as exc_info:
            get_archetype("unknown")
        assert "unknown" in str(exc_info.value).lower()

    def test_default_is_kb(self):
        assert get_default_archetype() is KB_SCHEMA

    def test_list_includes_both(self):
        archetypes = list_archetypes()
        names = [a.name for a in archetypes]
        assert "kb" in names
        assert "crm" in names

    def test_register_custom(self):
        custom = ArchetypeSchema(
            name="test-custom",
            display_name="Test Custom",
            description="A test archetype",
            dirs=("data", "projects"),
            required_files=("domain.yaml", "CLAUDE.md", ".gitignore"),
        )
        register_archetype(custom)
        assert get_archetype("test-custom") is custom
        # Clean up
        from domain_generator.core.archetype import _REGISTRY

        del _REGISTRY["test-custom"]


class TestLoadArchetypeForVault:
    """Tests for load_archetype_for_vault()."""

    def test_kb_vault(self, tmp_vault: Path):
        schema = load_archetype_for_vault(tmp_vault)
        assert schema.name == "kb"

    def test_missing_archetype_defaults_to_kb(self, tmp_vault: Path):
        """Vault without archetype field defaults to kb."""
        # tmp_vault domain.yaml doesn't have archetype field
        schema = load_archetype_for_vault(tmp_vault)
        assert schema.name == "kb"

    def test_explicit_kb(self, tmp_path: Path):
        data = {"schema_version": "2", "archetype": "kb", "name": "Test"}
        (tmp_path / "domain.yaml").write_text(yaml.dump(data))
        schema = load_archetype_for_vault(tmp_path)
        assert schema.name == "kb"

    def test_explicit_crm(self, tmp_path: Path):
        data = {"schema_version": "2", "archetype": "crm", "name": "Test"}
        (tmp_path / "domain.yaml").write_text(yaml.dump(data))
        schema = load_archetype_for_vault(tmp_path)
        assert schema.name == "crm"

    def test_no_domain_yaml(self, tmp_path: Path):
        schema = load_archetype_for_vault(tmp_path)
        assert schema.name == "kb"

    def test_empty_domain_yaml(self, tmp_path: Path):
        (tmp_path / "domain.yaml").write_text("")
        schema = load_archetype_for_vault(tmp_path)
        assert schema.name == "kb"

    def test_v1_domain_defaults_to_kb(self, tmp_domain: Path):
        schema = load_archetype_for_vault(tmp_domain)
        assert schema.name == "kb"


class TestBackwardCompat:
    """Tests that the archetype system doesn't break existing code."""

    def test_paths_vault_dirs_matches_kb(self):
        from domain_generator.utils.paths import VAULT_DIRS

        assert VAULT_DIRS == list(KB_SCHEMA.dirs)

    def test_paths_vault_subdirs_matches_kb(self):
        from domain_generator.utils.paths import VAULT_SUBDIRS

        for key, val in KB_SCHEMA.subdirs.items():
            assert VAULT_SUBDIRS[key] == list(val)

    def test_paths_vault_required_files_matches_kb(self):
        from domain_generator.utils.paths import VAULT_REQUIRED_FILES

        assert VAULT_REQUIRED_FILES == list(KB_SCHEMA.required_files)

    def test_paths_vault_gitignore_patterns_matches_kb(self):
        from domain_generator.utils.paths import VAULT_GITIGNORE_PATTERNS

        assert VAULT_GITIGNORE_PATTERNS == list(KB_SCHEMA.gitignore_patterns)

    def test_vault_config_has_archetype_default(self):
        from domain_generator.core.vault_config import VaultConfig

        config = VaultConfig(name="Test")
        assert config.archetype == "kb"

    def test_vault_config_round_trip_with_archetype(self, tmp_path: Path):
        from domain_generator.core.vault_config import (
            VaultConfig,
            load_vault_config,
            save_vault_config,
        )

        config = VaultConfig(name="Test", slug="test", archetype="crm")
        path = tmp_path / "domain.yaml"
        save_vault_config(path, config)

        loaded = load_vault_config(path)
        assert loaded is not None
        assert loaded.archetype == "crm"
