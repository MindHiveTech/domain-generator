"""Tests for template bundling and accessibility."""

import json
from pathlib import Path

import pytest

from domain_generator.templates import (
    get_claude_template_path,
    get_scaffold_path,
    get_template_path,
)


class TestGetTemplatePath:
    """Tests for get_template_path()."""

    def test_vault_template_exists(self):
        path = get_template_path("vault")
        assert path.is_dir()
        assert (path / "cookiecutter.json").exists()

    def test_legacy_template_exists(self):
        path = get_template_path("domain-legacy")
        assert path.is_dir()
        assert (path / "cookiecutter.json").exists()

    def test_vault_template_has_structure(self):
        path = get_template_path("vault")
        # Find the cookiecutter output dir (contains {{cookiecutter.*)
        slug_dirs = [d for d in path.iterdir() if d.is_dir() and "cookiecutter" in d.name]
        assert len(slug_dirs) == 1
        tpl = slug_dirs[0]

        # Check v2 files exist in template
        assert (tpl / "domain.yaml").exists()
        assert (tpl / "CLAUDE.md").exists()
        assert (tpl / "STANDARDS.md").exists()
        assert (tpl / "index.md").exists()
        assert (tpl / "log.md").exists()
        assert (tpl / "README.md").exists()

    def test_vault_template_has_directories(self):
        path = get_template_path("vault")
        slug_dirs = [d for d in path.iterdir() if d.is_dir() and "cookiecutter" in d.name]
        tpl = slug_dirs[0]

        for subdir in ["raw", "wiki", "content", "specs", "standards", "projects", "output"]:
            assert (tpl / subdir).is_dir(), f"Missing directory: {subdir}"

    def test_vault_template_cookiecutter_json_valid(self):
        path = get_template_path("vault")
        with open(path / "cookiecutter.json") as f:
            data = json.load(f)
        assert "domain_name" in data
        assert "domain_slug" in data
        assert data["_schema_version"] == "2"

    def test_nonexistent_template_raises(self):
        with pytest.raises(FileNotFoundError):
            get_template_path("nonexistent")


class TestGetScaffoldPath:
    """Tests for get_scaffold_path()."""

    def test_python_scaffold_exists(self):
        path = get_scaffold_path("python")
        assert path.is_dir()
        assert (path / "CLAUDE.md").exists()
        assert (path / "pyproject.toml").exists()

    def test_node_scaffold_exists(self):
        path = get_scaffold_path("node")
        assert path.is_dir()
        assert (path / "CLAUDE.md").exists()
        assert (path / "package.json").exists()

    def test_generic_scaffold_exists(self):
        path = get_scaffold_path("generic")
        assert path.is_dir()
        assert (path / "CLAUDE.md").exists()
        assert (path / "README.md").exists()

    def test_nonexistent_scaffold_raises(self):
        with pytest.raises(FileNotFoundError):
            get_scaffold_path("nonexistent")


class TestGetClaudeTemplatePath:
    """Tests for get_claude_template_path()."""

    def test_vault_root_template(self):
        path = get_claude_template_path("vault_root")
        assert path.exists()
        assert path.suffix == ".j2"

    def test_projects_level_template(self):
        path = get_claude_template_path("projects_level")
        assert path.exists()

    def test_group_level_template(self):
        path = get_claude_template_path("group_level")
        assert path.exists()

    def test_project_level_template(self):
        path = get_claude_template_path("project_level")
        assert path.exists()

    def test_nonexistent_template_raises(self):
        with pytest.raises(FileNotFoundError):
            get_claude_template_path("nonexistent")

    def test_templates_contain_jinja_variables(self):
        """Verify templates have Jinja2 template variables."""
        path = get_claude_template_path("vault_root")
        content = path.read_text()
        assert "{{ name }}" in content or "{{name}}" in content

        path = get_claude_template_path("group_level")
        content = path.read_text()
        assert "{{ group_name }}" in content or "{{group_name}}" in content
