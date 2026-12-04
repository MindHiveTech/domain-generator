"""Tests for domain standards CLI commands."""

import os
from pathlib import Path

from click.testing import CliRunner

from domain_generator.cli import cli
from domain_generator.utils.paths import ensure_dir


def test_standards_help():
    runner = CliRunner()
    result = runner.invoke(cli, ["standards", "--help"])
    assert result.exit_code == 0
    assert "show" in result.output
    assert "validate" in result.output
    assert "cascade" in result.output
    assert "init" in result.output


def test_standards_show(tmp_vault: Path):
    runner = CliRunner()
    old_cwd = os.getcwd()
    try:
        os.chdir(tmp_vault)
        result = runner.invoke(cli, ["standards", "show"])
        assert result.exit_code == 0, result.output
        assert "STANDARDS.md" in result.output
        assert "cicd" in result.output.lower()
    finally:
        os.chdir(old_cwd)


def test_standards_validate_valid(tmp_vault: Path):
    runner = CliRunner()
    old_cwd = os.getcwd()
    try:
        os.chdir(tmp_vault)
        result = runner.invoke(cli, ["standards", "validate"])
        assert result.exit_code == 0, result.output
        assert "valid" in result.output.lower()
    finally:
        os.chdir(old_cwd)


def test_standards_validate_missing(tmp_vault: Path):
    (tmp_vault / "STANDARDS.md").unlink()
    runner = CliRunner()
    old_cwd = os.getcwd()
    try:
        os.chdir(tmp_vault)
        result = runner.invoke(cli, ["standards", "validate"])
        assert result.exit_code != 0
        assert "STANDARDS.md" in result.output
    finally:
        os.chdir(old_cwd)


def test_standards_cascade(tmp_vault: Path):
    """Test cascade command with a project."""
    import subprocess

    # Create a group and project
    group = tmp_vault / "projects" / "edge-ai"
    group.mkdir()
    (group / "CLAUDE.md").write_text("# Edge AI\n")

    project = group / "detector"
    project.mkdir()
    (project / "README.md").write_text("# Test\n")
    (project / "CLAUDE.md").write_text("# Detector\n")
    subprocess.run(["git", "init"], cwd=project, capture_output=True)
    subprocess.run(["git", "config", "user.email", "t@t"], cwd=project, capture_output=True)
    subprocess.run(["git", "config", "user.name", "T"], cwd=project, capture_output=True)
    subprocess.run(["git", "add", "."], cwd=project, capture_output=True)
    subprocess.run(["git", "commit", "-m", "init"], cwd=project, capture_output=True)

    runner = CliRunner()
    old_cwd = os.getcwd()
    try:
        os.chdir(tmp_vault)
        result = runner.invoke(cli, ["standards", "cascade", "projects/edge-ai/detector"])
        assert result.exit_code == 0, result.output
        assert "vault" in result.output.lower()
        assert "global" in result.output.lower()
        assert "group" in result.output.lower()
        assert "project" in result.output.lower()
    finally:
        os.chdir(old_cwd)


def test_standards_cascade_nonexistent(tmp_vault: Path):
    runner = CliRunner()
    old_cwd = os.getcwd()
    try:
        os.chdir(tmp_vault)
        result = runner.invoke(cli, ["standards", "cascade", "projects/nonexistent"])
        assert result.exit_code != 0
        assert "does not exist" in result.output.lower()
    finally:
        os.chdir(old_cwd)


def test_standards_init(tmp_vault: Path):
    """Test standards init when files already exist."""
    runner = CliRunner()
    old_cwd = os.getcwd()
    try:
        os.chdir(tmp_vault)
        result = runner.invoke(cli, ["standards", "init"])
        assert result.exit_code == 0, result.output
        assert "already exist" in result.output.lower()
    finally:
        os.chdir(old_cwd)


def test_standards_init_creates_missing(tmp_vault: Path):
    """Test standards init creates missing files."""
    # Remove some standards files
    (tmp_vault / "standards" / "global" / "cicd.md").unlink()
    (tmp_vault / "standards" / "global" / "testing.md").unlink()

    runner = CliRunner()
    old_cwd = os.getcwd()
    try:
        os.chdir(tmp_vault)
        result = runner.invoke(cli, ["standards", "init"])
        assert result.exit_code == 0, result.output
        assert "Created" in result.output

        # Files should now exist
        assert (tmp_vault / "standards" / "global" / "cicd.md").exists()
        assert (tmp_vault / "standards" / "global" / "testing.md").exists()
    finally:
        os.chdir(old_cwd)


def test_standards_requires_v2(tmp_domain: Path):
    """Standards commands require v2 vault."""
    runner = CliRunner()
    old_cwd = os.getcwd()
    try:
        os.chdir(tmp_domain)
        result = runner.invoke(cli, ["standards", "show"])
        assert result.exit_code != 0
        assert "v2" in result.output.lower() or "migrate" in result.output.lower()
    finally:
        os.chdir(old_cwd)
