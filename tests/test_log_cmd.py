"""Tests for domain log command."""

import os
from pathlib import Path

from click.testing import CliRunner

from domain_generator.cli import cli


def test_log_help():
    runner = CliRunner()
    result = runner.invoke(cli, ["log", "--help"])
    assert result.exit_code == 0
    assert "category" in result.output.lower()


def test_log_basic(tmp_vault: Path):
    """Log a basic message."""
    runner = CliRunner()
    old_cwd = os.getcwd()
    try:
        os.chdir(tmp_vault)
        result = runner.invoke(cli, ["log", "Ingested article about zero trust"])
        assert result.exit_code == 0, result.output
        assert "Logged" in result.output

        # Check log.md content
        log_content = (tmp_vault / "log.md").read_text()
        assert "Ingested article about zero trust" in log_content
        assert "maintenance" in log_content  # default category
    finally:
        os.chdir(old_cwd)


def test_log_with_category(tmp_vault: Path):
    """Log with explicit category."""
    runner = CliRunner()
    old_cwd = os.getcwd()
    try:
        os.chdir(tmp_vault)
        result = runner.invoke(cli, ["log", "Added new paper", "-c", "ingest"])
        assert result.exit_code == 0, result.output

        log_content = (tmp_vault / "log.md").read_text()
        assert "ingest" in log_content
        assert "Added new paper" in log_content
    finally:
        os.chdir(old_cwd)


def test_log_multiple_entries(tmp_vault: Path):
    """Multiple log entries accumulate."""
    runner = CliRunner()
    old_cwd = os.getcwd()
    try:
        os.chdir(tmp_vault)
        runner.invoke(cli, ["log", "First entry", "-c", "ingest"])
        runner.invoke(cli, ["log", "Second entry", "-c", "content"])
        runner.invoke(cli, ["log", "Third entry", "-c", "query"])

        log_content = (tmp_vault / "log.md").read_text()
        assert "First entry" in log_content
        assert "Second entry" in log_content
        assert "Third entry" in log_content
    finally:
        os.chdir(old_cwd)


def test_log_creates_file_if_missing(tmp_vault: Path):
    """Log creates log.md if it doesn't exist."""
    (tmp_vault / "log.md").unlink()

    runner = CliRunner()
    old_cwd = os.getcwd()
    try:
        os.chdir(tmp_vault)
        result = runner.invoke(cli, ["log", "First entry"])
        assert result.exit_code == 0, result.output
        assert (tmp_vault / "log.md").exists()
    finally:
        os.chdir(old_cwd)


def test_log_invalid_category(tmp_vault: Path):
    """Invalid category is rejected."""
    runner = CliRunner()
    old_cwd = os.getcwd()
    try:
        os.chdir(tmp_vault)
        result = runner.invoke(cli, ["log", "test", "-c", "invalid"])
        assert result.exit_code != 0
    finally:
        os.chdir(old_cwd)


def test_log_requires_v2(tmp_domain: Path):
    """Log command requires v2 vault."""
    runner = CliRunner()
    old_cwd = os.getcwd()
    try:
        os.chdir(tmp_domain)
        result = runner.invoke(cli, ["log", "test message"])
        assert result.exit_code != 0
    finally:
        os.chdir(old_cwd)


def test_log_timestamp_format(tmp_vault: Path):
    """Log entries have timestamps in the correct format."""
    runner = CliRunner()
    old_cwd = os.getcwd()
    try:
        os.chdir(tmp_vault)
        runner.invoke(cli, ["log", "test entry"])

        log_content = (tmp_vault / "log.md").read_text()
        # Should contain pattern like [2026-04-13 14:30]
        import re

        assert re.search(r"\[\d{4}-\d{2}-\d{2} \d{2}:\d{2}\]", log_content)
    finally:
        os.chdir(old_cwd)
