"""Tests for CLAUDE.md cascade generation and validation."""

import subprocess
from pathlib import Path

import pytest

from domain_generator.core.claude_cascade import (
    generate_group_claude_md,
    generate_project_claude_md,
    generate_projects_claude_md,
    generate_vault_claude_md,
    resolve_cascade,
    validate_claude_cascade,
)
from domain_generator.utils.paths import ensure_dir


class TestGenerateClaudeMd:
    """Tests for CLAUDE.md generation functions."""

    def test_vault_root(self):
        content = generate_vault_claude_md("Cyber Research", description="Security research vault")
        assert "Cyber Research" in content
        assert "Security research vault" in content

    def test_vault_root_no_description(self):
        content = generate_vault_claude_md("My Vault")
        assert "My Vault" in content

    def test_projects_level(self):
        content = generate_projects_claude_md("Cyber Research")
        assert "Cyber Research" in content
        assert "standards" in content.lower()

    def test_group_level(self):
        content = generate_group_claude_md(
            "edge-ai",
            description="Edge AI projects",
            technology="Python",
        )
        assert "edge-ai" in content
        assert "Edge AI projects" in content
        assert "Python" in content

    def test_group_level_minimal(self):
        content = generate_group_claude_md("detection")
        assert "detection" in content

    def test_project_level(self):
        content = generate_project_claude_md("aktoh-siem-agent")
        assert "aktoh-siem-agent" in content
        assert "Feedback" in content


class TestValidateClaudeCascade:
    """Tests for validate_claude_cascade()."""

    def test_valid_vault(self, tmp_vault: Path):
        """Complete vault passes validation."""
        valid, issues = validate_claude_cascade(tmp_vault)
        assert valid, f"Issues: {issues}"

    def test_missing_vault_root(self, tmp_vault: Path):
        (tmp_vault / "CLAUDE.md").unlink()
        valid, issues = validate_claude_cascade(tmp_vault)
        assert not valid
        assert any("vault root" in i for i in issues)

    def test_missing_projects_claude_md(self, tmp_vault: Path):
        (tmp_vault / "projects" / "CLAUDE.md").unlink()
        valid, issues = validate_claude_cascade(tmp_vault)
        assert not valid
        assert any("projects/CLAUDE.md" in i for i in issues)

    def test_missing_group_claude_md(self, tmp_vault_with_project_group):
        vault_path, group_path, project_path = tmp_vault_with_project_group
        (group_path / "CLAUDE.md").unlink()
        valid, issues = validate_claude_cascade(vault_path)
        assert not valid
        assert any("group" in i.lower() for i in issues)

    def test_missing_project_claude_md(self, tmp_vault_with_project_group):
        vault_path, group_path, project_path = tmp_vault_with_project_group
        (project_path / "CLAUDE.md").unlink()
        valid, issues = validate_claude_cascade(vault_path)
        assert not valid
        assert any("project" in i.lower() for i in issues)

    def test_full_cascade_valid(self, tmp_vault_with_project_group):
        vault_path, _, _ = tmp_vault_with_project_group
        valid, issues = validate_claude_cascade(vault_path)
        assert valid, f"Issues: {issues}"

    def test_ungrouped_project_missing_claude(self, tmp_vault: Path):
        """Ungrouped project (direct in projects/) missing CLAUDE.md."""
        project = tmp_vault / "projects" / "direct-project"
        project.mkdir()
        (project / ".git").mkdir()
        valid, issues = validate_claude_cascade(tmp_vault)
        assert not valid
        assert any("direct-project" in i for i in issues)


class TestResolveCascade:
    """Tests for resolve_cascade()."""

    def test_vault_with_group_project(self, tmp_vault_with_project_group):
        vault_path, group_path, project_path = tmp_vault_with_project_group
        chain = resolve_cascade(project_path)
        # Should find: vault root, projects/, group, project
        assert len(chain) == 4
        assert chain[0] == vault_path / "CLAUDE.md"
        assert chain[1] == vault_path / "projects" / "CLAUDE.md"
        assert chain[2] == group_path / "CLAUDE.md"
        assert chain[3] == project_path / "CLAUDE.md"

    def test_vault_root_only(self, tmp_vault: Path):
        chain = resolve_cascade(tmp_vault)
        assert len(chain) == 1
        assert chain[0] == tmp_vault / "CLAUDE.md"

    def test_projects_level(self, tmp_vault: Path):
        chain = resolve_cascade(tmp_vault / "projects")
        assert len(chain) == 2
        assert chain[0] == tmp_vault / "CLAUDE.md"
        assert chain[1] == tmp_vault / "projects" / "CLAUDE.md"
