"""Tests for configuration module."""

from pathlib import Path

import pytest
import yaml

from domain_generator.core.config import (
    DomainConfig,
    create_default_config,
    load_config,
    save_config,
    validate_config,
)


def test_domain_config_to_dict() -> None:
    """Test DomainConfig.to_dict()."""
    config = DomainConfig(
        name="Test",
        description="Desc",
        author="Author",
        organization="Org",
    )
    data = config.to_dict()
    assert data["name"] == "Test"
    assert data["description"] == "Desc"
    assert data["author"] == "Author"
    assert data["organization"] == "Org"


def test_create_default_config() -> None:
    """Test create_default_config()."""
    config = create_default_config("My Domain")
    assert config.name == "My Domain"
    assert config.created is not None
    assert config.last_updated is not None


def test_save_and_load_config(tmp_path: Path) -> None:
    """Test save and load config."""
    config_path = tmp_path / "domain.yaml"
    config = create_default_config("Test Domain")

    # Save
    assert save_config(config_path, config)
    assert config_path.exists()

    # Load
    loaded = load_config(config_path)
    assert loaded is not None
    assert loaded.name == "Test Domain"


def test_load_nonexistent_config(tmp_path: Path) -> None:
    """Test loading nonexistent config."""
    config_path = tmp_path / "domain.yaml"
    result = load_config(config_path)
    assert result is None


def test_load_invalid_yaml(tmp_path: Path) -> None:
    """Test loading invalid YAML."""
    config_path = tmp_path / "domain.yaml"
    config_path.write_text("invalid: yaml: content:")

    with pytest.raises(yaml.YAMLError):
        load_config(config_path)


def test_load_empty_yaml(tmp_path: Path) -> None:
    """Test loading empty YAML."""
    config_path = tmp_path / "domain.yaml"
    config_path.write_text("")
    result = load_config(config_path)
    assert result is None


def test_validate_config_valid() -> None:
    """Test validate_config with valid config."""
    config = DomainConfig(name="Test")
    is_valid, errors = validate_config(config)
    assert is_valid
    assert len(errors) == 0


def test_validate_config_missing_name() -> None:
    """Test validate_config with missing name."""
    config = DomainConfig(name="")
    is_valid, errors = validate_config(config)
    assert not is_valid
    assert len(errors) > 0


def test_config_extra_fields(tmp_path: Path) -> None:
    """Test config with extra fields."""
    config_path = tmp_path / "domain.yaml"
    config = DomainConfig(
        name="Test",
        extra_fields={"custom_field": "custom_value"},
    )

    save_config(config_path, config)
    loaded = load_config(config_path)

    assert loaded is not None
    assert loaded.extra_fields.get("custom_field") == "custom_value"
