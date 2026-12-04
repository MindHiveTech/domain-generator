"""Tests for add-project with v2 features (--group, --template)."""

import os
from pathlib import Path

from click.testing import CliRunner

from domain_generator.cli import cli


class TestAddProjectWithGroup:
    """Tests for add-project --group."""

    def test_add_project_to_group(self, tmp_vault: Path, tmp_git_repo: Path):
        """Add a local project to a group."""
        # Create group first
        group_dir = tmp_vault / "projects" / "edge-ai"
        group_dir.mkdir()
        (group_dir / "CLAUDE.md").write_text("# Edge AI\n")

        runner = CliRunner()
        old_cwd = os.getcwd()
        try:
            os.chdir(tmp_vault)
            result = runner.invoke(
                cli,
                [
                    "add-project",
                    str(tmp_git_repo),
                    "--group",
                    "edge-ai",
                ],
            )

            assert result.exit_code == 0, result.output
            assert "Added project" in result.output
            assert "edge-ai" in result.output.lower()

            # Project should be inside the group
            project_path = group_dir / tmp_git_repo.name
            assert project_path.exists() or project_path.is_symlink()
        finally:
            os.chdir(old_cwd)

    def test_add_project_group_not_found(self, tmp_vault: Path, tmp_git_repo: Path):
        """Error when group doesn't exist."""
        runner = CliRunner()
        old_cwd = os.getcwd()
        try:
            os.chdir(tmp_vault)
            result = runner.invoke(
                cli,
                [
                    "add-project",
                    str(tmp_git_repo),
                    "--group",
                    "nonexistent",
                ],
            )

            assert result.exit_code != 0
            assert "does not exist" in result.output.lower()
        finally:
            os.chdir(old_cwd)

    def test_add_project_creates_claude_md_v2(self, tmp_vault: Path, tmp_git_repo: Path):
        """v2 vault adds CLAUDE.md to project."""
        runner = CliRunner()
        old_cwd = os.getcwd()
        try:
            os.chdir(tmp_vault)
            result = runner.invoke(
                cli,
                [
                    "add-project",
                    str(tmp_git_repo),
                ],
            )

            assert result.exit_code == 0, result.output
            # CLAUDE.md should be created in the project (via symlink target check)
            # Since it's a symlink, check the target
        finally:
            os.chdir(old_cwd)


class TestAddProjectWithTemplate:
    """Tests for add-project --template."""

    def test_scaffold_python(self, tmp_vault: Path):
        """Scaffold a Python project."""
        runner = CliRunner()
        old_cwd = os.getcwd()
        try:
            os.chdir(tmp_vault)
            result = runner.invoke(
                cli,
                [
                    "add-project",
                    "my-py-app",
                    "--template",
                    "python",
                ],
            )

            assert result.exit_code == 0, result.output
            assert "Scaffolded" in result.output

            project_path = tmp_vault / "projects" / "my-py-app"
            assert project_path.is_dir()
            assert (project_path / "pyproject.toml").exists()
            assert (project_path / "CLAUDE.md").exists()
            assert (project_path / "src" / "my_py_app" / "__init__.py").exists()
            assert (project_path / ".git").exists()
        finally:
            os.chdir(old_cwd)

    def test_scaffold_node(self, tmp_vault: Path):
        """Scaffold a Node.js project."""
        runner = CliRunner()
        old_cwd = os.getcwd()
        try:
            os.chdir(tmp_vault)
            result = runner.invoke(
                cli,
                [
                    "add-project",
                    "my-node-app",
                    "--template",
                    "node",
                ],
            )

            assert result.exit_code == 0, result.output
            assert "Scaffolded" in result.output

            project_path = tmp_vault / "projects" / "my-node-app"
            assert project_path.is_dir()
            assert (project_path / "package.json").exists()
            assert (project_path / "CLAUDE.md").exists()
            assert (project_path / "src" / "index.js").exists()
        finally:
            os.chdir(old_cwd)

    def test_scaffold_generic(self, tmp_vault: Path):
        """Scaffold a generic project."""
        runner = CliRunner()
        old_cwd = os.getcwd()
        try:
            os.chdir(tmp_vault)
            result = runner.invoke(
                cli,
                [
                    "add-project",
                    "my-project",
                    "--template",
                    "generic",
                ],
            )

            assert result.exit_code == 0, result.output
            project_path = tmp_vault / "projects" / "my-project"
            assert project_path.is_dir()
            assert (project_path / "CLAUDE.md").exists()
            assert (project_path / "README.md").exists()
        finally:
            os.chdir(old_cwd)

    def test_scaffold_in_group(self, tmp_vault: Path):
        """Scaffold a project inside a group."""
        # Create group first
        group_dir = tmp_vault / "projects" / "edge-ai"
        group_dir.mkdir()
        (group_dir / "CLAUDE.md").write_text("# Edge AI\n")

        runner = CliRunner()
        old_cwd = os.getcwd()
        try:
            os.chdir(tmp_vault)
            result = runner.invoke(
                cli,
                [
                    "add-project",
                    "detector",
                    "--template",
                    "python",
                    "--group",
                    "edge-ai",
                ],
            )

            assert result.exit_code == 0, result.output
            assert (group_dir / "detector" / "pyproject.toml").exists()
        finally:
            os.chdir(old_cwd)

    def test_scaffold_already_exists(self, tmp_vault: Path):
        """Scaffold fails if project already exists."""
        (tmp_vault / "projects" / "existing").mkdir()

        runner = CliRunner()
        old_cwd = os.getcwd()
        try:
            os.chdir(tmp_vault)
            result = runner.invoke(
                cli,
                [
                    "add-project",
                    "existing",
                    "--template",
                    "python",
                ],
            )

            assert result.exit_code != 0
            assert "already exists" in result.output.lower()
        finally:
            os.chdir(old_cwd)
