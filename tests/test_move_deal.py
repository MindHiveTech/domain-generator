"""Tests for domain move-deal command."""

import os
from pathlib import Path

from click.testing import CliRunner

from domain_generator.cli import cli


def _create_deal(vault: Path, stage: str, name: str, frontmatter: str = "") -> Path:
    deal = vault / "pipeline" / stage / f"{name}.md"
    deal.parent.mkdir(parents=True, exist_ok=True)
    if frontmatter:
        deal.write_text(f"---\n{frontmatter}\n---\n\n# {name}\n")
    else:
        deal.write_text(f"# {name}\n")
    return deal


def test_move_deal_help():
    runner = CliRunner()
    result = runner.invoke(cli, ["move-deal", "--help"])
    assert result.exit_code == 0
    assert "stage" in result.output.lower()


def test_move_deal_basic(tmp_crm_vault: Path):
    """Move a deal from prospecting to qualification."""
    _create_deal(tmp_crm_vault, "prospecting", "acme",
        'title: "Acme Deal"\nstage: prospecting\nvalue: 50000')

    runner = CliRunner()
    old_cwd = os.getcwd()
    try:
        os.chdir(tmp_crm_vault)
        result = runner.invoke(cli, ["move-deal", "acme.md", "--to", "qualification"])
        assert result.exit_code == 0, result.output
        assert "Moved" in result.output

        assert (tmp_crm_vault / "pipeline" / "qualification" / "acme.md").exists()
        assert not (tmp_crm_vault / "pipeline" / "prospecting" / "acme.md").exists()
    finally:
        os.chdir(old_cwd)


def test_move_deal_updates_frontmatter(tmp_crm_vault: Path):
    """Frontmatter stage field is updated."""
    _create_deal(tmp_crm_vault, "prospecting", "beta",
        'title: "Beta Deal"\nstage: prospecting')

    runner = CliRunner()
    old_cwd = os.getcwd()
    try:
        os.chdir(tmp_crm_vault)
        runner.invoke(cli, ["move-deal", "beta.md", "--to", "proposal"])

        content = (tmp_crm_vault / "pipeline" / "proposal" / "beta.md").read_text()
        assert "proposal" in content
    finally:
        os.chdir(old_cwd)


def test_move_deal_logs_action(tmp_crm_vault: Path):
    """Move-deal appends to log.md."""
    _create_deal(tmp_crm_vault, "prospecting", "gamma")

    runner = CliRunner()
    old_cwd = os.getcwd()
    try:
        os.chdir(tmp_crm_vault)
        runner.invoke(cli, ["move-deal", "gamma.md", "--to", "qualification"])

        log = (tmp_crm_vault / "log.md").read_text()
        assert "gamma" in log
        assert "deal" in log
    finally:
        os.chdir(old_cwd)


def test_move_deal_invalid_stage(tmp_crm_vault: Path):
    """Error for nonexistent target stage."""
    _create_deal(tmp_crm_vault, "prospecting", "test")

    runner = CliRunner()
    old_cwd = os.getcwd()
    try:
        os.chdir(tmp_crm_vault)
        result = runner.invoke(cli, ["move-deal", "test.md", "--to", "nonexistent"])
        assert result.exit_code != 0
        assert "invalid" in result.output.lower() or "available" in result.output.lower()
    finally:
        os.chdir(old_cwd)


def test_move_deal_not_found(tmp_crm_vault: Path):
    runner = CliRunner()
    old_cwd = os.getcwd()
    try:
        os.chdir(tmp_crm_vault)
        result = runner.invoke(cli, ["move-deal", "nonexistent.md", "--to", "qualification"])
        assert result.exit_code != 0
        assert "not found" in result.output.lower()
    finally:
        os.chdir(old_cwd)


def test_move_deal_search_by_name(tmp_crm_vault: Path):
    """Finds deal by bare filename across stages."""
    _create_deal(tmp_crm_vault, "proposal", "delta")

    runner = CliRunner()
    old_cwd = os.getcwd()
    try:
        os.chdir(tmp_crm_vault)
        result = runner.invoke(cli, ["move-deal", "delta", "--to", "negotiation"])
        assert result.exit_code == 0, result.output
        assert (tmp_crm_vault / "pipeline" / "negotiation" / "delta.md").exists()
    finally:
        os.chdir(old_cwd)


def test_move_deal_already_in_stage(tmp_crm_vault: Path):
    _create_deal(tmp_crm_vault, "qualification", "same")

    runner = CliRunner()
    old_cwd = os.getcwd()
    try:
        os.chdir(tmp_crm_vault)
        result = runner.invoke(cli, ["move-deal", "same.md", "--to", "qualification"])
        assert result.exit_code == 0
        assert "already" in result.output.lower()
    finally:
        os.chdir(old_cwd)


def test_move_deal_rejected_on_kb(tmp_vault: Path):
    runner = CliRunner()
    old_cwd = os.getcwd()
    try:
        os.chdir(tmp_vault)
        result = runner.invoke(cli, ["move-deal", "test.md", "--to", "qualification"])
        assert result.exit_code != 0
        assert "not available" in result.output.lower()
    finally:
        os.chdir(old_cwd)
