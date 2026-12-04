"""Tests for domain lint command."""

import os
from datetime import date
from pathlib import Path

from click.testing import CliRunner

from domain_generator.cli import cli


def _write_wiki_page(
    vault: Path, section: str, name: str, frontmatter: str, body: str = ""
) -> Path:
    page = vault / "wiki" / section / f"{name}.md"
    page.parent.mkdir(parents=True, exist_ok=True)
    page.write_text(f"---\n{frontmatter}\n---\n\n{body}")
    return page


def test_lint_help():
    runner = CliRunner()
    result = runner.invoke(cli, ["lint", "--help"])
    assert result.exit_code == 0
    assert "wiki" in result.output.lower() or "lint" in result.output.lower()


def test_lint_clean_vault(tmp_vault: Path):
    """No issues on well-formed page."""
    _write_wiki_page(
        tmp_vault,
        "concepts",
        "good-page",
        'title: "Good Page"\ntags: [test]\nsources:\n  - "[[raw/articles/source.md]]"\n'
        f'created: 2026-01-01\nupdated: {date.today().isoformat()}\ntldr: "A good summary"',
    )

    runner = CliRunner()
    old_cwd = os.getcwd()
    try:
        os.chdir(tmp_vault)
        result = runner.invoke(cli, ["lint"])
        assert result.exit_code == 0, result.output
        assert "pass" in result.output.lower()
    finally:
        os.chdir(old_cwd)


def test_lint_missing_frontmatter(tmp_vault: Path):
    """Detects page with no frontmatter."""
    page = tmp_vault / "wiki" / "concepts" / "no-fm.md"
    page.parent.mkdir(parents=True, exist_ok=True)
    page.write_text("# No Frontmatter\n\nJust content.\n")

    runner = CliRunner()
    old_cwd = os.getcwd()
    try:
        os.chdir(tmp_vault)
        result = runner.invoke(cli, ["lint"])
        assert "missing-frontmatter" in result.output.lower() or "no yaml" in result.output.lower()
    finally:
        os.chdir(old_cwd)


def test_lint_missing_field(tmp_vault: Path):
    """Detects page missing required fields."""
    _write_wiki_page(
        tmp_vault, "concepts", "incomplete", 'title: "Incomplete"\ntags: [test]'
    )  # missing created, updated, tldr

    runner = CliRunner()
    old_cwd = os.getcwd()
    try:
        os.chdir(tmp_vault)
        result = runner.invoke(cli, ["lint"])
        assert "missing" in result.output.lower()
    finally:
        os.chdir(old_cwd)


def test_lint_empty_tldr(tmp_vault: Path):
    """Detects empty tldr."""
    _write_wiki_page(
        tmp_vault,
        "concepts",
        "empty-tldr",
        'title: "Empty TLDR"\ntags: [test]\ncreated: 2026-01-01\nupdated: 2026-04-13\ntldr: ""',
    )

    runner = CliRunner()
    old_cwd = os.getcwd()
    try:
        os.chdir(tmp_vault)
        result = runner.invoke(cli, ["lint"])
        assert "empty-tldr" in result.output.lower() or "empty tldr" in result.output.lower()
    finally:
        os.chdir(old_cwd)


def test_lint_unsourced(tmp_vault: Path):
    """Detects page with no sources."""
    _write_wiki_page(
        tmp_vault,
        "concepts",
        "unsourced",
        'title: "No Sources"\ntags: [test]\ncreated: 2026-01-01\nupdated: 2026-04-13\ntldr: "Has summary"\nsources: []',  # noqa: E501
    )

    runner = CliRunner()
    old_cwd = os.getcwd()
    try:
        os.chdir(tmp_vault)
        result = runner.invoke(cli, ["lint"])
        assert "unsourced" in result.output.lower()
    finally:
        os.chdir(old_cwd)


def test_lint_stale(tmp_vault: Path):
    """Detects stale page."""
    _write_wiki_page(
        tmp_vault,
        "concepts",
        "stale-page",
        'title: "Stale"\ntags: [test]\nsources:\n  - "[[raw/articles/x.md]]"\n'
        'created: 2020-01-01\nupdated: 2020-01-01\ntldr: "Old"',
    )

    runner = CliRunner()
    old_cwd = os.getcwd()
    try:
        os.chdir(tmp_vault)
        result = runner.invoke(cli, ["lint", "--stale-days", "30"])
        assert "stale" in result.output.lower()
    finally:
        os.chdir(old_cwd)


def test_lint_rejected_on_crm(tmp_crm_vault: Path):
    runner = CliRunner()
    old_cwd = os.getcwd()
    try:
        os.chdir(tmp_crm_vault)
        result = runner.invoke(cli, ["lint"])
        assert result.exit_code != 0
        assert "not available" in result.output.lower()
    finally:
        os.chdir(old_cwd)


def test_lint_requires_v2(tmp_domain: Path):
    runner = CliRunner()
    old_cwd = os.getcwd()
    try:
        os.chdir(tmp_domain)
        result = runner.invoke(cli, ["lint"])
        assert result.exit_code != 0
    finally:
        os.chdir(old_cwd)


def test_lint_no_pages(tmp_vault: Path):
    """Empty wiki is fine."""
    runner = CliRunner()
    old_cwd = os.getcwd()
    try:
        os.chdir(tmp_vault)
        result = runner.invoke(cli, ["lint"])
        assert result.exit_code == 0
        assert "no wiki pages" in result.output.lower()
    finally:
        os.chdir(old_cwd)
