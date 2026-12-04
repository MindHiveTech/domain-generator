"""Tests for domain import-all command."""

import os
import subprocess
from pathlib import Path

from click.testing import CliRunner

from domain_generator.cli import cli
from domain_generator.utils.paths import ensure_dir


def _make_git_repo(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)
    (path / "README.md").write_text("# Test\n")
    subprocess.run(["git", "init"], cwd=path, capture_output=True, check=True)
    subprocess.run(["git", "config", "user.email", "t@t"], cwd=path, capture_output=True, check=True)
    subprocess.run(["git", "config", "user.name", "T"], cwd=path, capture_output=True, check=True)
    subprocess.run(["git", "add", "."], cwd=path, capture_output=True, check=True)
    subprocess.run(["git", "commit", "-m", "init"], cwd=path, capture_output=True, check=True)


def _make_source_dir(tmp_path: Path) -> Path:
    """Create a directory with several git repos for import testing."""
    source = tmp_path / "source_repos"
    source.mkdir()
    _make_git_repo(source / "repo-a")
    _make_git_repo(source / "repo-b")
    _make_git_repo(source / "repo-c")
    # Also create a non-git directory (should be skipped)
    (source / "not-a-repo").mkdir()
    (source / "not-a-repo" / "readme.txt").write_text("not a git repo")
    return source


def test_import_all_help():
    runner = CliRunner()
    result = runner.invoke(cli, ["import-all", "--help"])
    assert result.exit_code == 0
    assert "directory" in result.output.lower()


def test_import_all_basic(tmp_vault: Path, tmp_path: Path):
    """Import all repos from a directory."""
    source = _make_source_dir(tmp_path)

    runner = CliRunner()
    old_cwd = os.getcwd()
    try:
        os.chdir(tmp_vault)
        result = runner.invoke(cli, ["import-all", str(source)])
        assert result.exit_code == 0, result.output
        assert "3 imported" in result.output

        # Check symlinks were created
        for name in ["repo-a", "repo-b", "repo-c"]:
            link = tmp_vault / "projects" / name
            assert link.exists() or link.is_symlink()

        # Non-git directory should not be imported
        assert not (tmp_vault / "projects" / "not-a-repo").exists()
    finally:
        os.chdir(old_cwd)


def test_import_all_dry_run(tmp_vault: Path, tmp_path: Path):
    """Dry run shows what would happen."""
    source = _make_source_dir(tmp_path)

    runner = CliRunner()
    old_cwd = os.getcwd()
    try:
        os.chdir(tmp_vault)
        result = runner.invoke(cli, ["import-all", str(source), "--dry-run"])
        assert result.exit_code == 0, result.output
        assert "DRY RUN" in result.output
        assert "IMPORT" in result.output

        # Nothing should be created
        assert not (tmp_vault / "projects" / "repo-a").exists()
    finally:
        os.chdir(old_cwd)


def test_import_all_into_group(tmp_vault: Path, tmp_path: Path):
    """Import repos into a specific group."""
    source = _make_source_dir(tmp_path)
    group = tmp_vault / "projects" / "imported"
    group.mkdir()
    (group / "CLAUDE.md").write_text("# Imported\n")

    runner = CliRunner()
    old_cwd = os.getcwd()
    try:
        os.chdir(tmp_vault)
        result = runner.invoke(cli, ["import-all", str(source), "--group", "imported"])
        assert result.exit_code == 0, result.output
        assert "3 imported" in result.output

        for name in ["repo-a", "repo-b", "repo-c"]:
            assert (tmp_vault / "projects" / "imported" / name).exists()
    finally:
        os.chdir(old_cwd)


def test_import_all_skips_existing(tmp_vault: Path, tmp_path: Path):
    """Already-existing projects are skipped."""
    source = _make_source_dir(tmp_path)
    # Pre-create one
    (tmp_vault / "projects" / "repo-a").mkdir()

    runner = CliRunner()
    old_cwd = os.getcwd()
    try:
        os.chdir(tmp_vault)
        result = runner.invoke(cli, ["import-all", str(source)])
        assert result.exit_code == 0, result.output
        assert "2 imported" in result.output
        assert "1 skipped" in result.output
    finally:
        os.chdir(old_cwd)


def test_import_all_empty_dir(tmp_vault: Path, tmp_path: Path):
    """No repos found in directory."""
    empty = tmp_path / "empty"
    empty.mkdir()

    runner = CliRunner()
    old_cwd = os.getcwd()
    try:
        os.chdir(tmp_vault)
        result = runner.invoke(cli, ["import-all", str(empty)])
        assert result.exit_code == 0
        assert "No git repositories" in result.output
    finally:
        os.chdir(old_cwd)


def test_import_all_nonexistent_dir(tmp_vault: Path):
    """Error for nonexistent directory."""
    runner = CliRunner()
    old_cwd = os.getcwd()
    try:
        os.chdir(tmp_vault)
        result = runner.invoke(cli, ["import-all", "/tmp/nonexistent_dir_xyz"])
        assert result.exit_code != 0
        assert "not found" in result.output.lower()
    finally:
        os.chdir(old_cwd)


def test_import_all_copy_mode(tmp_vault: Path, tmp_path: Path):
    """Copy mode copies instead of symlinking."""
    source = tmp_path / "source"
    source.mkdir()
    _make_git_repo(source / "repo-x")

    runner = CliRunner()
    old_cwd = os.getcwd()
    try:
        os.chdir(tmp_vault)
        result = runner.invoke(cli, ["import-all", str(source), "--copy"])
        assert result.exit_code == 0, result.output
        assert "1 imported" in result.output

        dest = tmp_vault / "projects" / "repo-x"
        assert dest.is_dir()
        assert not dest.is_symlink()  # Copied, not symlinked
    finally:
        os.chdir(old_cwd)


def test_import_all_creates_claude_md_v2(tmp_vault: Path, tmp_path: Path):
    """v2 vault adds CLAUDE.md to imported projects."""
    source = tmp_path / "source"
    source.mkdir()
    _make_git_repo(source / "repo-y")

    runner = CliRunner()
    old_cwd = os.getcwd()
    try:
        os.chdir(tmp_vault)
        result = runner.invoke(cli, ["import-all", str(source)])
        assert result.exit_code == 0, result.output

        # Follow the symlink and check for CLAUDE.md
        dest = tmp_vault / "projects" / "repo-y"
        assert (dest / "CLAUDE.md").exists()
    finally:
        os.chdir(old_cwd)
