"""Tests for domain ingest command."""

import os
from pathlib import Path

from click.testing import CliRunner

from domain_generator.cli import cli


def _make_source_file(tmp_path: Path, name: str, content: str = "test content") -> Path:
    """Create a source file for ingestion."""
    filepath = tmp_path / name
    filepath.write_text(content)
    return filepath


def test_ingest_help():
    runner = CliRunner()
    result = runner.invoke(cli, ["ingest", "--help"])
    assert result.exit_code == 0
    assert "source" in result.output.lower()


def test_ingest_markdown(tmp_vault: Path, tmp_path: Path):
    """Ingest a markdown file into raw/articles/."""
    source = _make_source_file(tmp_path, "article.md", "# My Article\n")

    runner = CliRunner()
    old_cwd = os.getcwd()
    try:
        os.chdir(tmp_vault)
        result = runner.invoke(cli, ["ingest", str(source)])
        assert result.exit_code == 0, result.output
        assert "Ingested" in result.output
        assert "articles" in result.output

        # File should be in raw/articles/
        assert (tmp_vault / "raw" / "articles" / "article.md").exists()
    finally:
        os.chdir(old_cwd)


def test_ingest_pdf(tmp_vault: Path, tmp_path: Path):
    """Ingest a PDF file into raw/papers/."""
    source = _make_source_file(tmp_path, "paper.pdf", "fake pdf content")

    runner = CliRunner()
    old_cwd = os.getcwd()
    try:
        os.chdir(tmp_vault)
        result = runner.invoke(cli, ["ingest", str(source)])
        assert result.exit_code == 0, result.output
        assert "papers" in result.output

        assert (tmp_vault / "raw" / "papers" / "paper.pdf").exists()
    finally:
        os.chdir(old_cwd)


def test_ingest_csv(tmp_vault: Path, tmp_path: Path):
    """Ingest a CSV file into raw/datasets/."""
    source = _make_source_file(tmp_path, "data.csv", "a,b,c\n1,2,3\n")

    runner = CliRunner()
    old_cwd = os.getcwd()
    try:
        os.chdir(tmp_vault)
        result = runner.invoke(cli, ["ingest", str(source)])
        assert result.exit_code == 0, result.output
        assert "datasets" in result.output
    finally:
        os.chdir(old_cwd)


def test_ingest_image(tmp_vault: Path, tmp_path: Path):
    """Ingest an image into raw/assets/."""
    source = _make_source_file(tmp_path, "diagram.png", "fake png")

    runner = CliRunner()
    old_cwd = os.getcwd()
    try:
        os.chdir(tmp_vault)
        result = runner.invoke(cli, ["ingest", str(source)])
        assert result.exit_code == 0, result.output
        assert "assets" in result.output
    finally:
        os.chdir(old_cwd)


def test_ingest_explicit_type(tmp_vault: Path, tmp_path: Path):
    """Ingest with explicit --type overrides auto-detection."""
    source = _make_source_file(tmp_path, "notes.md", "# Meeting Notes\n")

    runner = CliRunner()
    old_cwd = os.getcwd()
    try:
        os.chdir(tmp_vault)
        result = runner.invoke(cli, ["ingest", str(source), "--type", "transcripts"])
        assert result.exit_code == 0, result.output
        assert "transcripts" in result.output

        assert (tmp_vault / "raw" / "transcripts" / "notes.md").exists()
    finally:
        os.chdir(old_cwd)


def test_ingest_logs_action(tmp_vault: Path, tmp_path: Path):
    """Ingest appends to log.md."""
    source = _make_source_file(tmp_path, "article.md", "# Article\n")

    runner = CliRunner()
    old_cwd = os.getcwd()
    try:
        os.chdir(tmp_vault)
        runner.invoke(cli, ["ingest", str(source)])

        log_content = (tmp_vault / "log.md").read_text()
        assert "article.md" in log_content
        assert "ingest" in log_content
    finally:
        os.chdir(old_cwd)


def test_ingest_with_wiki_page(tmp_vault: Path, tmp_path: Path):
    """Ingest with --create-wiki-page creates a placeholder."""
    source = _make_source_file(tmp_path, "zero-trust.md", "# Zero Trust\n")

    runner = CliRunner()
    old_cwd = os.getcwd()
    try:
        os.chdir(tmp_vault)
        result = runner.invoke(cli, ["ingest", str(source), "--create-wiki-page"])
        assert result.exit_code == 0, result.output
        assert "wiki" in result.output.lower()

        wiki_page = tmp_vault / "wiki" / "concepts" / "zero-trust.md"
        assert wiki_page.exists()
        content = wiki_page.read_text()
        assert "zero-trust" in content.lower()
        assert "raw/articles/zero-trust.md" in content
    finally:
        os.chdir(old_cwd)


def test_ingest_nonexistent_file(tmp_vault: Path):
    """Ingest fails for nonexistent file."""
    runner = CliRunner()
    old_cwd = os.getcwd()
    try:
        os.chdir(tmp_vault)
        result = runner.invoke(cli, ["ingest", "/tmp/nonexistent.md"])
        assert result.exit_code != 0
        assert "not found" in result.output.lower()
    finally:
        os.chdir(old_cwd)


def test_ingest_requires_v2(tmp_domain: Path, tmp_path: Path):
    """Ingest requires v2 vault."""
    source = _make_source_file(tmp_path, "article.md")

    runner = CliRunner()
    old_cwd = os.getcwd()
    try:
        os.chdir(tmp_domain)
        result = runner.invoke(cli, ["ingest", str(source)])
        assert result.exit_code != 0
    finally:
        os.chdir(old_cwd)


def test_ingest_preserves_content(tmp_vault: Path, tmp_path: Path):
    """Ingested file content matches original."""
    original_content = "# Important Research\n\nKey findings here.\n"
    source = _make_source_file(tmp_path, "research.md", original_content)

    runner = CliRunner()
    old_cwd = os.getcwd()
    try:
        os.chdir(tmp_vault)
        runner.invoke(cli, ["ingest", str(source)])

        dest = tmp_vault / "raw" / "articles" / "research.md"
        assert dest.read_text() == original_content
    finally:
        os.chdir(old_cwd)
