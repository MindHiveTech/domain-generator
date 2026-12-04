"""Tests for domain add-group command."""

from pathlib import Path

from click.testing import CliRunner

from domain_generator.cli import cli


def test_add_group_help():
    runner = CliRunner()
    result = runner.invoke(cli, ["add-group", "--help"])
    assert result.exit_code == 0
    assert "group" in result.output.lower()


def test_add_group_basic(tmp_vault: Path):
    runner = CliRunner()

    import os

    old_cwd = os.getcwd()
    try:
        os.chdir(tmp_vault)
        result = runner.invoke(cli, ["add-group", "edge-ai"])

        assert result.exit_code == 0, result.output
        assert "edge-ai" in result.output

        group_path = tmp_vault / "projects" / "edge-ai"
        assert group_path.is_dir()
        assert (group_path / "CLAUDE.md").exists()
    finally:
        os.chdir(old_cwd)


def test_add_group_with_metadata(tmp_vault: Path):
    runner = CliRunner()

    import os

    old_cwd = os.getcwd()
    try:
        os.chdir(tmp_vault)
        result = runner.invoke(
            cli,
            [
                "add-group",
                "detection",
                "--description",
                "Detection tools",
                "--technology",
                "Python",
            ],
        )

        assert result.exit_code == 0, result.output
        assert "Detection tools" in result.output

        claude_md = (tmp_vault / "projects" / "detection" / "CLAUDE.md").read_text()
        assert "detection" in claude_md.lower()
        assert "Python" in claude_md
    finally:
        os.chdir(old_cwd)


def test_add_group_already_exists(tmp_vault: Path):
    runner = CliRunner()

    import os

    old_cwd = os.getcwd()
    try:
        os.chdir(tmp_vault)
        # Create group first
        (tmp_vault / "projects" / "existing").mkdir()

        result = runner.invoke(cli, ["add-group", "existing"])
        assert result.exit_code != 0
        assert "already exists" in result.output.lower()
    finally:
        os.chdir(old_cwd)


def test_add_group_requires_v2(tmp_domain: Path):
    """add-group fails on v1 domain."""
    runner = CliRunner()

    import os

    old_cwd = os.getcwd()
    try:
        os.chdir(tmp_domain)
        result = runner.invoke(cli, ["add-group", "mygroup"])
        assert result.exit_code != 0
        assert "v2" in result.output.lower() or "migrate" in result.output.lower()
    finally:
        os.chdir(old_cwd)


def test_add_group_not_in_domain(tmp_path: Path):
    runner = CliRunner()

    import os

    old_cwd = os.getcwd()
    try:
        os.chdir(tmp_path)
        result = runner.invoke(cli, ["add-group", "mygroup"])
        assert result.exit_code != 0
    finally:
        os.chdir(old_cwd)
