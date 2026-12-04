"""Tests for domain spec command."""

import os
from pathlib import Path

from click.testing import CliRunner

from domain_generator.cli import cli


def test_spec_help():
    runner = CliRunner()
    result = runner.invoke(cli, ["spec", "--help"])
    assert result.exit_code == 0
    assert "template" in result.output.lower()


def test_spec_create_prd(tmp_vault: Path):
    """Create a spec from PRD template."""
    # Ensure specs/templates has a PRD template
    prd = tmp_vault / "specs" / "templates" / "PRD_TEMPLATE.md"
    prd.parent.mkdir(parents=True, exist_ok=True)
    prd.write_text(
        "# Specification Template\n\n**Title:** [Name of Feature/Component]\n**Author:** [Your Name]\n**Date:** [YYYY-MM-DD]\n**Status:** [Draft | Review | Approved | Implemented]\n"  # noqa: E501
    )

    runner = CliRunner()
    old_cwd = os.getcwd()
    try:
        os.chdir(tmp_vault)
        result = runner.invoke(cli, ["spec", "my-api", "-t", "prd", "--author", "Alice"])
        assert result.exit_code == 0, result.output
        assert "Created spec" in result.output

        output = tmp_vault / "specs" / "active" / "my-api.md"
        assert output.exists()

        content = output.read_text()
        assert "my-api" in content
        assert "Alice" in content
        assert "[YYYY-MM-DD]" not in content  # Date replaced
        assert "Draft" in content  # Status set
    finally:
        os.chdir(old_cwd)


def test_spec_create_adr(tmp_vault: Path):
    """Create an ADR with auto-numbering."""
    adr_tpl = tmp_vault / "specs" / "templates" / "ADR_TEMPLATE.md"
    adr_tpl.parent.mkdir(parents=True, exist_ok=True)
    adr_tpl.write_text(
        "# Architecture Decision Record\n\n**ADR Number:** ADR-NNN\n**Title:** [Name of Feature/Component]\n**Date:** [YYYY-MM-DD]\n**Status:** [Proposed | Accepted | Deprecated | Superseded]\n"  # noqa: E501
    )

    runner = CliRunner()
    old_cwd = os.getcwd()
    try:
        os.chdir(tmp_vault)
        result = runner.invoke(cli, ["spec", "use-postgres", "-t", "adr"])
        assert result.exit_code == 0, result.output

        content = (tmp_vault / "specs" / "active" / "use-postgres.md").read_text()
        assert "ADR-001" in content
        assert "Proposed" in content
    finally:
        os.chdir(old_cwd)


def test_spec_logs_action(tmp_vault: Path):
    """Spec creation appends to log.md."""
    prd = tmp_vault / "specs" / "templates" / "PRD_TEMPLATE.md"
    prd.parent.mkdir(parents=True, exist_ok=True)
    prd.write_text("# Template\n")

    runner = CliRunner()
    old_cwd = os.getcwd()
    try:
        os.chdir(tmp_vault)
        runner.invoke(cli, ["spec", "my-feature", "-t", "prd"])

        log_content = (tmp_vault / "log.md").read_text()
        assert "my-feature" in log_content
        assert "spec" in log_content
    finally:
        os.chdir(old_cwd)


def test_spec_duplicate_name(tmp_vault: Path):
    """Error when spec already exists."""
    prd = tmp_vault / "specs" / "templates" / "PRD_TEMPLATE.md"
    prd.parent.mkdir(parents=True, exist_ok=True)
    prd.write_text("# Template\n")
    (tmp_vault / "specs" / "active").mkdir(parents=True, exist_ok=True)
    (tmp_vault / "specs" / "active" / "existing.md").write_text("# Existing\n")

    runner = CliRunner()
    old_cwd = os.getcwd()
    try:
        os.chdir(tmp_vault)
        result = runner.invoke(cli, ["spec", "existing", "-t", "prd"])
        assert result.exit_code != 0
        assert "already exists" in result.output.lower()
    finally:
        os.chdir(old_cwd)


def test_spec_rejected_on_crm(tmp_crm_vault: Path):
    runner = CliRunner()
    old_cwd = os.getcwd()
    try:
        os.chdir(tmp_crm_vault)
        result = runner.invoke(cli, ["spec", "test", "-t", "prd"])
        assert result.exit_code != 0
        assert "not available" in result.output.lower()
    finally:
        os.chdir(old_cwd)


def test_spec_requires_v2(tmp_domain: Path):
    runner = CliRunner()
    old_cwd = os.getcwd()
    try:
        os.chdir(tmp_domain)
        result = runner.invoke(cli, ["spec", "test", "-t", "prd"])
        assert result.exit_code != 0
    finally:
        os.chdir(old_cwd)
