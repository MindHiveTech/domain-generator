"""Tests for domain pipeline command."""

import os
from pathlib import Path

from click.testing import CliRunner

from domain_generator.cli import cli


def _create_deal(
    vault: Path, stage: str, name: str, value: int = 0, prob: int = 0, company: str = ""
) -> Path:
    deal = vault / "pipeline" / stage / f"{name}.md"
    deal.parent.mkdir(parents=True, exist_ok=True)
    fm = f'title: "{name}"\nstage: {stage}\nvalue: {value}\nprobability: {prob}\nupdated: "2026-04-10"'  # noqa: E501
    if company:
        fm += f'\ncompany: "{company}"'
    deal.write_text(f"---\n{fm}\n---\n\n# {name}\n")
    return deal


def test_pipeline_help():
    runner = CliRunner()
    result = runner.invoke(cli, ["pipeline", "--help"])
    assert result.exit_code == 0
    assert "pipeline" in result.output.lower()


def test_pipeline_empty(tmp_crm_vault: Path):
    runner = CliRunner()
    old_cwd = os.getcwd()
    try:
        os.chdir(tmp_crm_vault)
        result = runner.invoke(cli, ["pipeline"])
        assert result.exit_code == 0
        assert "empty" in result.output.lower()
    finally:
        os.chdir(old_cwd)


def test_pipeline_with_deals(tmp_crm_vault: Path):
    _create_deal(tmp_crm_vault, "prospecting", "alpha", value=50000, prob=20, company="Acme")
    _create_deal(tmp_crm_vault, "qualification", "beta", value=100000, prob=50, company="Beta Corp")

    runner = CliRunner()
    old_cwd = os.getcwd()
    try:
        os.chdir(tmp_crm_vault)
        result = runner.invoke(cli, ["pipeline"])
        assert result.exit_code == 0, result.output
        assert "alpha" in result.output
        assert "beta" in result.output
        assert "Acme" in result.output
    finally:
        os.chdir(old_cwd)


def test_pipeline_summary(tmp_crm_vault: Path):
    _create_deal(tmp_crm_vault, "prospecting", "deal-a", value=50000, prob=25)
    _create_deal(tmp_crm_vault, "proposal", "deal-b", value=100000, prob=75)

    runner = CliRunner()
    old_cwd = os.getcwd()
    try:
        os.chdir(tmp_crm_vault)
        result = runner.invoke(cli, ["pipeline"])
        assert result.exit_code == 0, result.output
        assert "2 deal" in result.output
        assert "$150,000" in result.output  # total value
    finally:
        os.chdir(old_cwd)


def test_pipeline_stale_flag(tmp_crm_vault: Path):
    _create_deal(tmp_crm_vault, "prospecting", "old-deal", value=10000, prob=10)

    runner = CliRunner()
    old_cwd = os.getcwd()
    try:
        os.chdir(tmp_crm_vault)
        result = runner.invoke(cli, ["pipeline", "--stale", "1"])
        assert result.exit_code == 0, result.output
        assert "!" in result.output  # stale marker
    finally:
        os.chdir(old_cwd)


def test_pipeline_rejected_on_kb(tmp_vault: Path):
    runner = CliRunner()
    old_cwd = os.getcwd()
    try:
        os.chdir(tmp_vault)
        result = runner.invoke(cli, ["pipeline"])
        assert result.exit_code != 0
        assert "not available" in result.output.lower()
    finally:
        os.chdir(old_cwd)


def test_pipeline_requires_v2(tmp_domain: Path):
    runner = CliRunner()
    old_cwd = os.getcwd()
    try:
        os.chdir(tmp_domain)
        result = runner.invoke(cli, ["pipeline"])
        assert result.exit_code != 0
    finally:
        os.chdir(old_cwd)
