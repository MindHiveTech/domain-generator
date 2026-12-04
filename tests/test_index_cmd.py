"""Tests for domain index command."""

import os
from pathlib import Path

from click.testing import CliRunner

from domain_generator.cli import cli


def _create_wiki_page(
    vault: Path, section: str, name: str, title: str = "", tldr: str = ""
) -> Path:
    """Create a wiki page with optional frontmatter."""
    page_path = vault / "wiki" / section / f"{name}.md"
    page_path.parent.mkdir(parents=True, exist_ok=True)

    if title or tldr:
        content = f'---\ntitle: "{title or name}"\ntldr: "{tldr}"\ntags: [test]\n---\n\n# {title or name}\n'  # noqa: E501
    else:
        content = f"# {name}\n\nContent here.\n"

    page_path.write_text(content)
    return page_path


def test_index_help():
    runner = CliRunner()
    result = runner.invoke(cli, ["index", "--help"])
    assert result.exit_code == 0
    assert "rebuild" in result.output.lower()


def test_index_rebuild_empty(tmp_vault: Path):
    """Rebuild with no wiki pages."""
    runner = CliRunner()
    old_cwd = os.getcwd()
    try:
        os.chdir(tmp_vault)
        result = runner.invoke(cli, ["index", "--rebuild"])
        assert result.exit_code == 0, result.output
    finally:
        os.chdir(old_cwd)


def test_index_rebuild_with_pages(tmp_vault: Path):
    """Rebuild with wiki pages."""
    _create_wiki_page(
        tmp_vault, "concepts", "zero-trust", title="Zero Trust", tldr="Eliminate implicit trust"
    )
    _create_wiki_page(tmp_vault, "entities", "splunk", title="Splunk", tldr="SIEM platform")

    runner = CliRunner()
    old_cwd = os.getcwd()
    try:
        os.chdir(tmp_vault)
        result = runner.invoke(cli, ["index", "--rebuild"])
        assert result.exit_code == 0, result.output
        assert "rebuilt" in result.output.lower()
        assert "2 page" in result.output

        # Check index.md content
        index_content = (tmp_vault / "index.md").read_text()
        assert "zero-trust" in index_content
        assert "splunk" in index_content
        assert "Eliminate implicit trust" in index_content
    finally:
        os.chdir(old_cwd)


def test_index_update_adds_new(tmp_vault: Path):
    """Default (no --rebuild) adds new pages to existing index."""
    _create_wiki_page(tmp_vault, "concepts", "first-concept", title="First")

    runner = CliRunner()
    old_cwd = os.getcwd()
    try:
        os.chdir(tmp_vault)
        # First build
        result = runner.invoke(cli, ["index", "--rebuild"])
        assert result.exit_code == 0, result.output

        # Add a new page
        _create_wiki_page(tmp_vault, "concepts", "second-concept", title="Second")

        # Update (not rebuild) — should find the new page
        result = runner.invoke(cli, ["index"])
        assert result.exit_code == 0, result.output
        assert "new page" in result.output

        # Both should be in index
        index_content = (tmp_vault / "index.md").read_text()
        assert "first-concept" in index_content
        assert "second-concept" in index_content
    finally:
        os.chdir(old_cwd)


def test_index_no_changes(tmp_vault: Path):
    """No new pages reports up to date."""
    runner = CliRunner()
    old_cwd = os.getcwd()
    try:
        os.chdir(tmp_vault)
        # No wiki pages at all
        result = runner.invoke(cli, ["index"])
        assert result.exit_code == 0, result.output
        assert "no wiki pages" in result.output.lower()
    finally:
        os.chdir(old_cwd)


def test_index_reads_frontmatter(tmp_vault: Path):
    """Index extracts title and tldr from frontmatter."""
    _create_wiki_page(
        tmp_vault,
        "concepts",
        "xdr",
        title="Extended Detection and Response",
        tldr="Unified security platform",
    )

    runner = CliRunner()
    old_cwd = os.getcwd()
    try:
        os.chdir(tmp_vault)
        result = runner.invoke(cli, ["index", "--rebuild"])
        assert result.exit_code == 0, result.output

        index_content = (tmp_vault / "index.md").read_text()
        assert "Extended Detection and Response" in index_content
        assert "Unified security platform" in index_content
    finally:
        os.chdir(old_cwd)


def test_index_requires_v2(tmp_domain: Path):
    """Index command requires v2 vault."""
    runner = CliRunner()
    old_cwd = os.getcwd()
    try:
        os.chdir(tmp_domain)
        result = runner.invoke(cli, ["index"])
        assert result.exit_code != 0
    finally:
        os.chdir(old_cwd)
