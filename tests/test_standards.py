"""Tests for standards cascade resolution and validation."""

import subprocess
from pathlib import Path

import pytest

from domain_generator.core.standards import (
    list_standards_files,
    resolve_standards_cascade,
    validate_standards,
)
from domain_generator.utils.paths import ensure_dir


class TestListStandardsFiles:
    """Tests for list_standards_files()."""

    def test_full_vault(self, tmp_vault: Path):
        files = list_standards_files(tmp_vault)
        # Should have STANDARDS.md + 6 global files = 7
        assert len(files) >= 7
        paths_str = [str(f) for f in files]
        assert any("STANDARDS.md" in p for p in paths_str)
        assert any("cicd.md" in p for p in paths_str)

    def test_with_overrides(self, tmp_vault: Path):
        override_dir = tmp_vault / "standards" / "overrides" / "edge-ai"
        ensure_dir(override_dir)
        (override_dir / "gpu.md").write_text("# GPU Standards\n")

        files = list_standards_files(tmp_vault)
        paths_str = [str(f) for f in files]
        assert any("gpu.md" in p for p in paths_str)

    def test_empty_vault(self, tmp_path: Path):
        files = list_standards_files(tmp_path)
        assert len(files) == 0


class TestValidateStandards:
    """Tests for validate_standards()."""

    def test_valid_vault(self, tmp_vault: Path):
        valid, issues = validate_standards(tmp_vault)
        assert valid, f"Issues: {issues}"

    def test_missing_standards_md(self, tmp_vault: Path):
        (tmp_vault / "STANDARDS.md").unlink()
        valid, issues = validate_standards(tmp_vault)
        assert not valid
        assert any("STANDARDS.md" in i for i in issues)

    def test_empty_global(self, tmp_vault: Path):
        # Remove all .md files from standards/global
        for f in (tmp_vault / "standards" / "global").glob("*.md"):
            f.unlink()
        valid, issues = validate_standards(tmp_vault)
        assert not valid
        assert any("no .md files" in i for i in issues)

    def test_orphan_override(self, tmp_vault: Path):
        """Override dir that doesn't match a project group."""
        override_dir = tmp_vault / "standards" / "overrides" / "nonexistent-group"
        ensure_dir(override_dir)
        (override_dir / "special.md").write_text("# Special\n")

        valid, issues = validate_standards(tmp_vault)
        assert not valid
        assert any("nonexistent-group" in i for i in issues)

    def test_valid_override(self, tmp_vault: Path):
        """Override dir matching an actual project group is fine."""
        # Create matching group
        group_dir = tmp_vault / "projects" / "edge-ai"
        group_dir.mkdir()
        (group_dir / "CLAUDE.md").write_text("# Edge AI\n")

        # Create matching override
        override_dir = tmp_vault / "standards" / "overrides" / "edge-ai"
        ensure_dir(override_dir)
        (override_dir / "gpu.md").write_text("# GPU\n")

        valid, issues = validate_standards(tmp_vault)
        assert valid, f"Issues: {issues}"


def _make_git_repo(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)
    (path / "README.md").write_text("# Test\n")
    subprocess.run(["git", "init"], cwd=path, capture_output=True, check=True)
    subprocess.run(["git", "config", "user.email", "t@t.local"], cwd=path, capture_output=True, check=True)
    subprocess.run(["git", "config", "user.name", "T"], cwd=path, capture_output=True, check=True)
    subprocess.run(["git", "add", "."], cwd=path, capture_output=True, check=True)
    subprocess.run(["git", "commit", "-m", "init"], cwd=path, capture_output=True, check=True)


class TestResolveStandardsCascade:
    """Tests for resolve_standards_cascade()."""

    def test_ungrouped_project(self, tmp_vault: Path):
        """Ungrouped project gets vault + global standards."""
        project = tmp_vault / "projects" / "my-app"
        _make_git_repo(project)
        (project / "CLAUDE.md").write_text("# My App\n")

        cascade = resolve_standards_cascade(tmp_vault, project)
        levels = [c["level"] for c in cascade]
        assert "vault" in levels
        assert "global" in levels
        assert "project" in levels
        assert "group" not in levels

    def test_grouped_project(self, tmp_vault: Path):
        """Grouped project gets vault + global + group + project."""
        group = tmp_vault / "projects" / "edge-ai"
        group.mkdir()
        (group / "CLAUDE.md").write_text("# Edge AI\n")

        project = group / "detector"
        _make_git_repo(project)
        (project / "CLAUDE.md").write_text("# Detector\n")

        cascade = resolve_standards_cascade(tmp_vault, project)
        levels = [c["level"] for c in cascade]
        assert "vault" in levels
        assert "global" in levels
        assert "group" in levels
        assert "project" in levels

    def test_grouped_with_override(self, tmp_vault: Path):
        """Grouped project with override gets all 5 levels."""
        group = tmp_vault / "projects" / "edge-ai"
        group.mkdir()
        (group / "CLAUDE.md").write_text("# Edge AI\n")

        override_dir = tmp_vault / "standards" / "overrides" / "edge-ai"
        ensure_dir(override_dir)
        (override_dir / "gpu.md").write_text("# GPU\n")

        project = group / "detector"
        _make_git_repo(project)
        (project / "CLAUDE.md").write_text("# Detector\n")

        cascade = resolve_standards_cascade(tmp_vault, project)
        levels = [c["level"] for c in cascade]
        assert "override" in levels

    def test_cascade_order(self, tmp_vault: Path):
        """Cascade entries are in top-down order."""
        group = tmp_vault / "projects" / "grp"
        group.mkdir()
        (group / "CLAUDE.md").write_text("# Grp\n")

        project = group / "proj"
        _make_git_repo(project)
        (project / "CLAUDE.md").write_text("# Proj\n")

        cascade = resolve_standards_cascade(tmp_vault, project)
        levels = [c["level"] for c in cascade]
        # vault should come before global, global before group, group before project
        assert levels.index("vault") < levels.index("global")
        assert levels.index("global") < levels.index("group")
        assert levels.index("group") < levels.index("project")
