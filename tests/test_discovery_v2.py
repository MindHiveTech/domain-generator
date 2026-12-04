"""Tests for v2 group-aware project discovery."""

import subprocess
from pathlib import Path

import pytest

from domain_generator.core.discovery import (
    ProjectGroup,
    VaultProjects,
    discover_all_projects,
    discover_grouped_projects,
)
from domain_generator.utils.paths import ensure_dir


def _make_git_repo(path: Path) -> None:
    """Create a minimal git repo at path."""
    path.mkdir(parents=True, exist_ok=True)
    (path / "README.md").write_text("# Test\n")
    subprocess.run(["git", "init"], cwd=path, capture_output=True, check=True)
    subprocess.run(
        ["git", "config", "user.email", "test@test.local"],
        cwd=path, capture_output=True, check=True,
    )
    subprocess.run(
        ["git", "config", "user.name", "Test User"],
        cwd=path, capture_output=True, check=True,
    )
    subprocess.run(["git", "add", "."], cwd=path, capture_output=True, check=True)
    subprocess.run(
        ["git", "commit", "-m", "init"],
        cwd=path, capture_output=True, check=True,
    )


class TestDiscoverGroupedProjects:
    """Tests for discover_grouped_projects()."""

    def test_empty_vault(self, tmp_vault: Path):
        result = discover_grouped_projects(tmp_vault)
        assert result.total_count == 0
        assert result.groups == []
        assert result.ungrouped == []

    def test_ungrouped_project(self, tmp_vault: Path):
        """Project directly in projects/ (no group)."""
        _make_git_repo(tmp_vault / "projects" / "my-app")

        result = discover_grouped_projects(tmp_vault)
        assert result.total_count == 1
        assert len(result.ungrouped) == 1
        assert result.ungrouped[0].name == "my-app"
        assert result.ungrouped[0].group is None

    def test_grouped_project(self, tmp_vault_with_project_group):
        vault_path, group_path, project_path = tmp_vault_with_project_group

        result = discover_grouped_projects(vault_path)
        assert len(result.groups) == 1
        assert result.groups[0].name == "test_group"
        assert len(result.groups[0].projects) == 1
        assert result.groups[0].projects[0].name == "test_project"
        assert result.groups[0].projects[0].group == "test_group"

    def test_mixed_grouped_and_ungrouped(self, tmp_vault: Path):
        """Both grouped and ungrouped projects."""
        _make_git_repo(tmp_vault / "projects" / "standalone")

        group_dir = tmp_vault / "projects" / "edge-ai"
        group_dir.mkdir()
        (group_dir / "CLAUDE.md").write_text("# Edge AI\n")
        _make_git_repo(group_dir / "detector")

        result = discover_grouped_projects(tmp_vault)
        assert result.total_count == 2
        assert len(result.ungrouped) == 1
        assert len(result.groups) == 1
        assert result.ungrouped[0].name == "standalone"
        assert result.groups[0].name == "edge-ai"

    def test_multiple_groups(self, tmp_vault: Path):
        for gname in ["alpha", "beta"]:
            group_dir = tmp_vault / "projects" / gname
            group_dir.mkdir()
            (group_dir / "CLAUDE.md").write_text(f"# {gname}\n")
            _make_git_repo(group_dir / f"project-{gname}")

        result = discover_grouped_projects(tmp_vault)
        assert len(result.groups) == 2
        assert result.total_count == 2

    def test_group_with_claude_md_no_projects(self, tmp_vault: Path):
        """Group with CLAUDE.md but no projects is included."""
        group_dir = tmp_vault / "projects" / "empty-group"
        group_dir.mkdir()
        (group_dir / "CLAUDE.md").write_text("# Empty\n")

        result = discover_grouped_projects(tmp_vault)
        assert len(result.groups) == 1
        assert result.groups[0].name == "empty-group"
        assert result.groups[0].has_claude_md
        assert len(result.groups[0].projects) == 0

    def test_all_projects_property(self, tmp_vault: Path):
        """VaultProjects.all_projects returns flat list."""
        _make_git_repo(tmp_vault / "projects" / "standalone")
        group_dir = tmp_vault / "projects" / "grp"
        group_dir.mkdir()
        (group_dir / "CLAUDE.md").write_text("# grp\n")
        _make_git_repo(group_dir / "grouped")

        result = discover_grouped_projects(tmp_vault)
        all_p = result.all_projects
        assert len(all_p) == 2
        names = [p.name for p in all_p]
        assert "standalone" in names
        assert "grouped" in names


class TestDiscoverAllProjects:
    """Tests for discover_all_projects() — recursive flat scan."""

    def test_flat_v1_domain(self, tmp_domain_with_project):
        domain_path, project_path = tmp_domain_with_project
        projects = discover_all_projects(domain_path)
        assert len(projects) == 1
        assert projects[0].name == "test_project"

    def test_grouped_v2_vault(self, tmp_vault: Path):
        group_dir = tmp_vault / "projects" / "mygroup"
        group_dir.mkdir()
        _make_git_repo(group_dir / "proj-a")
        _make_git_repo(group_dir / "proj-b")

        projects = discover_all_projects(tmp_vault)
        assert len(projects) == 2
        names = [p.name for p in projects]
        assert "proj-a" in names
        assert "proj-b" in names

    def test_mixed_layout(self, tmp_vault: Path):
        _make_git_repo(tmp_vault / "projects" / "direct")
        group_dir = tmp_vault / "projects" / "grouped"
        group_dir.mkdir()
        _make_git_repo(group_dir / "nested")

        projects = discover_all_projects(tmp_vault)
        assert len(projects) == 2

    def test_empty_projects(self, tmp_vault: Path):
        projects = discover_all_projects(tmp_vault)
        assert len(projects) == 0
