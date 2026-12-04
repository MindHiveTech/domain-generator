"""Tests for domain move-project command."""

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


def test_move_project_help():
    runner = CliRunner()
    result = runner.invoke(cli, ["move-project", "--help"])
    assert result.exit_code == 0
    assert "group" in result.output.lower()


def test_move_ungrouped_to_group(tmp_vault: Path):
    """Move a project from ungrouped to a group."""
    _make_git_repo(tmp_vault / "projects" / "my-app")
    group = tmp_vault / "projects" / "edge-ai"
    group.mkdir()
    (group / "CLAUDE.md").write_text("# Edge AI\n")

    runner = CliRunner()
    old_cwd = os.getcwd()
    try:
        os.chdir(tmp_vault)
        result = runner.invoke(cli, ["move-project", "my-app", "--group", "edge-ai"])
        assert result.exit_code == 0, result.output
        assert "Moved" in result.output

        assert (tmp_vault / "projects" / "edge-ai" / "my-app").exists()
        assert not (tmp_vault / "projects" / "my-app").exists()
    finally:
        os.chdir(old_cwd)


def test_move_grouped_to_ungrouped(tmp_vault: Path):
    """Move a project from a group to ungrouped."""
    group = tmp_vault / "projects" / "edge-ai"
    group.mkdir()
    (group / "CLAUDE.md").write_text("# Edge AI\n")
    _make_git_repo(group / "my-app")

    runner = CliRunner()
    old_cwd = os.getcwd()
    try:
        os.chdir(tmp_vault)
        result = runner.invoke(cli, ["move-project", "my-app", "--ungrouped"])
        assert result.exit_code == 0, result.output
        assert "Moved" in result.output

        assert (tmp_vault / "projects" / "my-app").exists()
        assert not (tmp_vault / "projects" / "edge-ai" / "my-app").exists()
    finally:
        os.chdir(old_cwd)


def test_move_between_groups(tmp_vault: Path):
    """Move a project from one group to another."""
    g1 = tmp_vault / "projects" / "alpha"
    g1.mkdir()
    (g1 / "CLAUDE.md").write_text("# Alpha\n")
    _make_git_repo(g1 / "my-app")

    g2 = tmp_vault / "projects" / "beta"
    g2.mkdir()
    (g2 / "CLAUDE.md").write_text("# Beta\n")

    runner = CliRunner()
    old_cwd = os.getcwd()
    try:
        os.chdir(tmp_vault)
        result = runner.invoke(cli, ["move-project", "my-app", "--group", "beta"])
        assert result.exit_code == 0, result.output

        assert (tmp_vault / "projects" / "beta" / "my-app").exists()
        assert not (tmp_vault / "projects" / "alpha" / "my-app").exists()
    finally:
        os.chdir(old_cwd)


def test_move_already_in_group(tmp_vault: Path):
    """Moving to current group is a no-op."""
    group = tmp_vault / "projects" / "edge-ai"
    group.mkdir()
    (group / "CLAUDE.md").write_text("# Edge AI\n")
    _make_git_repo(group / "my-app")

    runner = CliRunner()
    old_cwd = os.getcwd()
    try:
        os.chdir(tmp_vault)
        result = runner.invoke(cli, ["move-project", "my-app", "--group", "edge-ai"])
        assert result.exit_code == 0
        assert "already" in result.output.lower()
    finally:
        os.chdir(old_cwd)


def test_move_project_not_found(tmp_vault: Path):
    """Error when project doesn't exist."""
    runner = CliRunner()
    old_cwd = os.getcwd()
    try:
        os.chdir(tmp_vault)
        result = runner.invoke(cli, ["move-project", "nonexistent", "--ungrouped"])
        assert result.exit_code != 0
        assert "not found" in result.output.lower()
    finally:
        os.chdir(old_cwd)


def test_move_group_not_found(tmp_vault: Path):
    """Error when target group doesn't exist."""
    _make_git_repo(tmp_vault / "projects" / "my-app")

    runner = CliRunner()
    old_cwd = os.getcwd()
    try:
        os.chdir(tmp_vault)
        result = runner.invoke(cli, ["move-project", "my-app", "--group", "nonexistent"])
        assert result.exit_code != 0
        assert "does not exist" in result.output.lower()
    finally:
        os.chdir(old_cwd)


def test_move_no_flags(tmp_vault: Path):
    """Error when neither --group nor --ungrouped specified."""
    runner = CliRunner()
    old_cwd = os.getcwd()
    try:
        os.chdir(tmp_vault)
        result = runner.invoke(cli, ["move-project", "my-app"])
        assert result.exit_code != 0
    finally:
        os.chdir(old_cwd)


def test_move_symlink(tmp_vault: Path, tmp_git_repo: Path):
    """Move a symlinked project."""
    symlink = tmp_vault / "projects" / "linked-app"
    symlink.symlink_to(tmp_git_repo)

    group = tmp_vault / "projects" / "mygroup"
    group.mkdir()
    (group / "CLAUDE.md").write_text("# Group\n")

    runner = CliRunner()
    old_cwd = os.getcwd()
    try:
        os.chdir(tmp_vault)
        result = runner.invoke(cli, ["move-project", "linked-app", "--group", "mygroup"])
        assert result.exit_code == 0, result.output

        new_path = tmp_vault / "projects" / "mygroup" / "linked-app"
        assert new_path.exists() or new_path.is_symlink()
        assert not symlink.exists()
    finally:
        os.chdir(old_cwd)


def test_move_requires_v2(tmp_domain: Path):
    """move-project requires v2 vault."""
    runner = CliRunner()
    old_cwd = os.getcwd()
    try:
        os.chdir(tmp_domain)
        result = runner.invoke(cli, ["move-project", "test", "--ungrouped"])
        assert result.exit_code != 0
    finally:
        os.chdir(old_cwd)
