"""Tests for v2 vault validation via CLI."""

import os
import shutil
from pathlib import Path

from click.testing import CliRunner

from domain_generator.cli import cli


def test_validate_v2_valid(tmp_vault: Path):
    """Valid v2 vault passes validation."""
    runner = CliRunner()
    old_cwd = os.getcwd()
    try:
        os.chdir(tmp_vault)
        result = runner.invoke(cli, ["validate"])
        assert result.exit_code == 0, result.output
        assert "valid" in result.output.lower()
        assert "v2 Knowledge Base" in result.output
    finally:
        os.chdir(old_cwd)


def test_validate_v2_missing_dir(tmp_vault: Path):
    """Missing directory fails v2 validation."""
    shutil.rmtree(tmp_vault / "raw")
    runner = CliRunner()
    old_cwd = os.getcwd()
    try:
        os.chdir(tmp_vault)
        result = runner.invoke(cli, ["validate"])
        assert result.exit_code != 0
        assert "raw" in result.output.lower()
    finally:
        os.chdir(old_cwd)


def test_validate_v2_missing_standards_md(tmp_vault: Path):
    """Missing STANDARDS.md fails v2 validation."""
    (tmp_vault / "STANDARDS.md").unlink()
    runner = CliRunner()
    old_cwd = os.getcwd()
    try:
        os.chdir(tmp_vault)
        result = runner.invoke(cli, ["validate"])
        assert result.exit_code != 0
        assert "STANDARDS.md" in result.output
    finally:
        os.chdir(old_cwd)


def test_validate_v1_still_works(tmp_domain: Path):
    """v1 domain validation still works."""
    runner = CliRunner()
    old_cwd = os.getcwd()
    try:
        os.chdir(tmp_domain)
        result = runner.invoke(cli, ["validate"])
        assert result.exit_code == 0, result.output
        assert "valid" in result.output.lower()
        assert "v1 Domain" in result.output
    finally:
        os.chdir(old_cwd)


def test_validate_v2_shows_cascade_status(tmp_vault: Path):
    """v2 validation shows CLAUDE.md cascade check."""
    runner = CliRunner()
    old_cwd = os.getcwd()
    try:
        os.chdir(tmp_vault)
        result = runner.invoke(cli, ["validate"])
        assert "CLAUDE.md cascade" in result.output
    finally:
        os.chdir(old_cwd)


def test_validate_v2_shows_standards_check(tmp_vault: Path):
    """v2 validation shows standards check."""
    runner = CliRunner()
    old_cwd = os.getcwd()
    try:
        os.chdir(tmp_vault)
        result = runner.invoke(cli, ["validate"])
        assert "Standards" in result.output or "standards" in result.output
    finally:
        os.chdir(old_cwd)
