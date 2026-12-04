"""Tests for domain audit and domain tidy."""

import subprocess
from pathlib import Path

import yaml
from click.testing import CliRunner

from domain_generator.cli import cli
from domain_generator.core.hygiene import audit, load_hygiene_config, plan_tidy


def _git(path: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-c", "user.name=T", "-c", "user.email=t@example.invalid", *args],
        cwd=path,
        check=True,
        capture_output=True,
        text=True,
    ).stdout


def _messy(vault: Path) -> None:
    body = "The same paragraph, long enough to be hashed as real content. " * 2
    (vault / "wiki" / "concepts" / "a.md").write_text(f"---\ntitle: A\n---\n{body}[[b]] [[nope]]\n")
    (vault / "wiki" / "concepts" / "b.md").write_text("No frontmatter. " + body)
    (vault / "Research").mkdir()
    (vault / "Research" / "dup.md").write_text(body)
    (vault / "raw" / "papers" / "dup.md").write_text(body)
    (vault / "_inbox.md").write_text("```\n[[not-a-link]]\n```\n`[[also-not]]` [[<placeholder>]]\n")
    (vault / ".playwright-mcp").mkdir()
    (vault / ".playwright-mcp" / "page.yml").write_text("x: 1\n")
    (vault / ".claude-flow").mkdir()
    (vault / ".claude-flow" / "config.yaml").write_text("kept: true\n")
    (vault / ".env.local").write_text("KEY=value\n")
    (vault / "output" / "reports").rmdir()
    (vault.parent / (vault.name + ".bak")).mkdir()


def test_audit_clean_vault_has_no_warnings(tmp_vault: Path) -> None:
    report = audit(tmp_vault)
    assert [f for f in report.findings if f.level != "info"] == []


def test_audit_reports_drift(tmp_vault: Path) -> None:
    _messy(tmp_vault)
    _git(tmp_vault, "init", "-q")
    _git(tmp_vault, "add", "-A", "-f")
    _git(tmp_vault, "commit", "-qm", "all")
    report = audit(tmp_vault)
    summary = report.summary()

    assert summary["undeclared-entry"] == 2  # Research/, _inbox.md
    assert summary["duplicate-note"] == 1
    assert summary["broken-link"] == 1  # [[nope]] only; code and placeholders are skipped
    assert summary["missing-dir"] == 1
    assert [f.fix for f in report.findings if f.code == "missing-dir"] == ["auto"]
    assert summary["stale-backup"] == 1
    assert summary["tracked-junk"] == 1
    assert summary["tracked-sensitive"] == 1
    assert report.orphans_by_folder["wiki"] == (2, 1)
    assert report.frontmatter_by_folder["wiki"] == (2, 1)


def test_audit_is_read_only(tmp_vault: Path) -> None:
    _messy(tmp_vault)
    before = {p: p.read_bytes() for p in tmp_vault.rglob("*") if p.is_file()}
    assert CliRunner().invoke(cli, ["audit", str(tmp_vault)]).exit_code == 0
    assert {p: p.read_bytes() for p in tmp_vault.rglob("*") if p.is_file()} == before


def test_tidy_dry_run_changes_nothing(tmp_vault: Path) -> None:
    _messy(tmp_vault)
    _git(tmp_vault, "init", "-q")
    _git(tmp_vault, "add", "-A", "-f")
    _git(tmp_vault, "commit", "-qm", "all")
    result = CliRunner().invoke(cli, ["tidy", str(tmp_vault)])
    assert result.exit_code == 0, result.output
    assert "dry run" in result.output.lower()
    assert _git(tmp_vault, "status", "--porcelain") == ""


def test_tidy_apply_untracks_without_deleting(tmp_vault: Path) -> None:
    _messy(tmp_vault)
    _git(tmp_vault, "init", "-q")
    _git(tmp_vault, "add", "-A", "-f")
    _git(tmp_vault, "commit", "-qm", "all")
    notes_before = {p: p.read_bytes() for p in tmp_vault.rglob("*.md")}

    result = CliRunner().invoke(cli, ["tidy", str(tmp_vault), "--apply", "--adopt"])
    assert result.exit_code == 0, result.output

    assert (tmp_vault / ".playwright-mcp" / "page.yml").is_file()
    assert ".playwright-mcp/page.yml" not in _git(tmp_vault, "ls-files").split()
    assert ".playwright-mcp/" in (tmp_vault / ".gitignore").read_text()
    assert ".claude-flow/config.yaml" in _git(tmp_vault, "ls-files").split()  # real config
    assert (tmp_vault / "output" / "reports" / ".gitkeep").is_file()
    assert {p: p.read_bytes() for p in tmp_vault.rglob("*.md")} == notes_before
    assert load_hygiene_config(tmp_vault).declared == ["Research", "_inbox.md"]
    assert yaml.safe_load((tmp_vault / "domain.yaml").read_text())["schema_version"] == "2"

    after = audit(tmp_vault)
    assert after.count("undeclared-entry") == 0
    assert after.count("tracked-junk") == 0
    assert plan_tidy(after) == []


def test_tidy_respects_protected_paths(tmp_vault: Path) -> None:
    (tmp_vault / "output" / "reports").rmdir()
    with (tmp_vault / "domain.yaml").open("a") as stream:
        stream.write("\nhygiene:\n  protected: [output]\n")
    assert plan_tidy(audit(tmp_vault)) == []


def test_audit_works_on_v1_domain(tmp_domain: Path) -> None:
    (tmp_domain / "ops").mkdir()
    report = audit(tmp_domain)
    assert report.archetype == "legacy"
    assert [f.path for f in report.findings if f.code == "undeclared-entry"] == ["ops"]


def test_audit_writes_markdown_report(tmp_vault: Path, tmp_path: Path) -> None:
    target = tmp_path / "out" / "audit.md"
    result = CliRunner().invoke(cli, ["audit", str(tmp_vault), "--report", str(target)])
    assert result.exit_code == 0, result.output
    assert target.read_text().startswith("# Hygiene audit - test_vault")


def test_adopt_records_absent_archetype_dirs(tmp_crm_vault: Path) -> None:
    """A CRM that organises deals its own way can say so, and then validates."""
    from domain_generator.core.vault import Vault

    for stage in (tmp_crm_vault / "pipeline").iterdir():
        stage.rmdir()
    (tmp_crm_vault / "pipeline").rmdir()
    (tmp_crm_vault / "consulting").mkdir()
    assert Vault(tmp_crm_vault).validate()[0] is False
    assert plan_tidy(audit(tmp_crm_vault)) == []  # never recreates a top-level directory

    result = CliRunner().invoke(cli, ["tidy", str(tmp_crm_vault), "--apply", "--adopt"])
    assert result.exit_code == 0, result.output
    config = load_hygiene_config(tmp_crm_vault)
    assert config.absent == ["pipeline"]
    assert config.declared == ["consulting"]
    assert not (tmp_crm_vault / "pipeline").exists()
    assert Vault(tmp_crm_vault).validate() == (True, [])


def test_audit_unmanaged_directory(tmp_path: Path) -> None:
    (tmp_path / "notes").mkdir()
    (tmp_path / "notes" / "a.md").write_text("[[missing]]\n")
    result = CliRunner().invoke(cli, ["audit", str(tmp_path)])
    assert result.exit_code == 0, result.output
    assert audit(tmp_path).count("broken-link") == 1


def test_tidy_works_in_a_linked_worktree(tmp_vault: Path, tmp_path: Path) -> None:
    """Migrations run in a worktree, where .git is a file rather than a directory."""
    _messy(tmp_vault)
    _git(tmp_vault, "init", "-q")
    _git(tmp_vault, "add", "-A", "-f")
    _git(tmp_vault, "commit", "-qm", "all")
    tree = tmp_path / "tree"
    _git(tmp_vault, "worktree", "add", "-q", str(tree), "-b", "chore/hygiene")
    assert audit(tree).count("tracked-junk") == 1
    assert CliRunner().invoke(cli, ["tidy", str(tree), "--apply"]).exit_code == 0
    assert ".playwright-mcp/page.yml" not in _git(tree, "ls-files").split()
    assert ".playwright-mcp/page.yml" in _git(tmp_vault, "ls-files").split()


def test_immutable_paths_and_declared_mirrors(tmp_vault: Path) -> None:
    body = "A delivered research brief, long enough to count as content. " * 2
    (tmp_vault / "research" / "work" / "r1" / "final").mkdir(parents=True)
    (tmp_vault / "research" / "work" / "r1" / "final" / "brief.md").write_text(body)
    (tmp_vault / "wiki" / "syntheses" / "brief.md").write_text(body)
    (tmp_vault / "raw" / "papers" / "source.md").write_text("original\n")
    with (tmp_vault / "domain.yaml").open("a") as stream:
        stream.write("\nhygiene:\n  declared: [research]\n  mirrors: ['research/work/*/final/*']\n")
    _git(tmp_vault, "init", "-q")
    _git(tmp_vault, "add", "-A")
    _git(tmp_vault, "commit", "-qm", "add")
    clean = audit(tmp_vault)
    assert clean.count("duplicate-note") == 0  # the delivery copy is declared
    assert clean.count("immutable-changed") == 0

    (tmp_vault / "raw" / "papers" / "source.md").write_text("edited\n")
    pending = [f for f in audit(tmp_vault).findings if f.code == "immutable-changed"]
    assert [f.level for f in pending] == ["error"]

    _git(tmp_vault, "commit", "-qam", "edit a source")
    history = [f for f in audit(tmp_vault).findings if f.code == "immutable-changed"]
    assert [f.level for f in history] == ["warning"]
    assert "raw/papers/source.md" in history[0].message


def test_project_level_claude_gaps_are_advisory(tmp_vault: Path) -> None:
    from domain_generator.core.vault import Vault

    (tmp_vault / "projects" / "third-party" / ".git").mkdir(parents=True)
    vault = Vault(tmp_vault)
    assert vault.validate() == (True, [])
    assert vault.cascade_warnings() == ["Missing CLAUDE.md in project: projects/third-party/"]
    (tmp_vault / "projects" / "CLAUDE.md").unlink()
    assert vault.validate()[0] is False


def test_absolute_and_outside_vault_references(tmp_vault: Path) -> None:
    note = tmp_vault / "wiki" / "concepts" / "paths.md"
    sibling = tmp_vault.parent / "peer"
    note.write_text(
        f"Own: {tmp_vault}/wiki/index.md\n"
        f"Peer: {sibling}/wiki/x.md\n"
        "Fine: ../peer/wiki/x.md and wiki/concepts/other.md\n"
        "[[../../../peer/wiki/x]] [[../entities/thing]]\n"
    )
    (tmp_vault / "wiki" / "entities" / "thing.md").write_text("# Thing\n")
    findings = [f for f in audit(tmp_vault).findings if f.path == "wiki/concepts/paths.md"]
    assert sorted(f.code for f in findings) == [
        "absolute-path",
        "absolute-path",
        "link-outside-vault",
    ]
    assert audit(tmp_vault).count("broken-link") == 0
