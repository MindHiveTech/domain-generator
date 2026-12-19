"""Tests for meta domains with embedded members: everything in one repository."""

import subprocess
from pathlib import Path

import pytest
import yaml
from click.testing import CliRunner

from domain_generator.cli import cli
from domain_generator.core.archetype import META_SCHEMA, load_archetype_for_vault
from domain_generator.core.hygiene import audit
from domain_generator.core.meta import (
    MetaError,
    add_member,
    check_isolation,
    embedded_parent,
    load_registry,
    sync_mounts,
)
from domain_generator.core.vault import Vault


def _git(path: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", "-c", "user.name=T", "-c", "user.email=t@example.invalid", *args],
        cwd=path,
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout


def _run(*args: str) -> object:
    return CliRunner().invoke(cli, list(args))


def _codes(hub: Path, **kwargs: object) -> set[str]:
    return {f.code for f in check_isolation(hub, load_registry(hub), **kwargs)}


@pytest.fixture
def hub(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A single-repo meta domain with two members under clients/."""
    monkeypatch.chdir(tmp_path)
    result = _run(
        "init", "hub", "--archetype", "meta", "--members", "embedded", "--members-dir", "clients"
    )
    assert result.exit_code == 0, result.output
    monkeypatch.chdir(tmp_path / "hub")
    assert _run("meta", "new", "Acme Corp", "--group", "retail").exit_code == 0
    assert _run("meta", "new", "beta", "--archetype", "crm").exit_code == 0
    return tmp_path / "hub"


def test_init_renders_embedded_layout(hub: Path) -> None:
    registry = load_registry(hub)
    assert registry.embedded and registry.mount_dir == "clients"
    assert not (hub / "domains").exists()
    assert (hub / "clients" / "README.md").is_file()
    ignore = (hub / ".gitignore").read_text()
    assert "clients/*" not in ignore and "domains/*" not in ignore
    assert "`clients/<slug>/`" in (hub / "CLAUDE.md").read_text()
    assert "domains/" not in (hub / "CLAUDE.md").read_text().replace("domains.yaml", "")
    assert Vault(hub).validate() == (True, [])


def test_schema_follows_registry(hub: Path) -> None:
    schema = load_archetype_for_vault(hub)
    assert "clients" in schema.dirs and "domains" not in schema.dirs
    assert not any(p.endswith("/*") and "clients" in p for p in schema.gitignore_patterns)
    assert "domains" in META_SCHEMA.dirs  # the shared schema is not mutated


def test_new_member_has_standard_layout_and_no_repo(hub: Path) -> None:
    member = hub / "clients" / "acme-corp"
    for name in ("raw", "wiki", "content", "specs", "standards", "projects", "output"):
        assert (member / name).is_dir()
    assert not (member / ".git").exists()
    assert not (member / ".obsidian").exists()
    assert "projects/*/" not in (member / ".gitignore").read_text()
    assert "YYYY" not in (member / "domain.yaml").read_text()
    assert Vault(member).validate() == (True, [])
    assert Vault(hub / "clients" / "beta").archetype.name == "crm"
    assert embedded_parent(member) == hub
    assert embedded_parent(hub) is None

    data = yaml.safe_load((hub / "domains.yaml").read_text())
    assert data["members"] == "embedded"
    entry = next(d for d in data["domains"] if d["slug"] == "acme-corp")
    assert entry["path"] == "clients/acme-corp" and entry["group"] == "retail"
    assert "mount" not in entry


def test_everything_is_tracked_by_one_repository(hub: Path) -> None:
    _git(hub, "add", "-A")
    tracked = _git(hub, "ls-files")
    assert "clients/acme-corp/domain.yaml" in tracked
    assert "clients/beta/domain.yaml" in tracked
    assert not any(p.is_symlink() for p in (hub / "clients").rglob("*"))
    result = _run("meta", "check")
    assert result.exit_code == 0, result.output


def test_portal_links_into_the_folder(hub: Path) -> None:
    portal = (hub / "atlas" / "acme-corp.md").read_text()
    assert "[[clients/acme-corp/CLAUDE|CLAUDE.md]]" in portal
    assert "(in this repository)" in portal
    assert "obsidian://" not in portal
    assert "[[atlas/acme-corp|Acme Corp]]" in (hub / "atlas" / "index.md").read_text()


def test_new_refuses_duplicates_and_linked_mode(hub: Path, tmp_path: Path, monkeypatch) -> None:
    assert _run("meta", "new", "beta").exit_code != 0
    monkeypatch.chdir(tmp_path)
    assert _run("init", "linked", "--archetype", "meta", "--no-git").exit_code == 0
    monkeypatch.chdir(tmp_path / "linked")
    result = _run("meta", "new", "x")
    assert result.exit_code != 0
    assert "domain meta add" in result.output


def test_sync_never_touches_member_folders(hub: Path) -> None:
    (hub / "clients" / "loose").mkdir()
    (hub / "clients" / "loose" / "note.md").write_text("# keep\n")
    actions = sync_mounts(hub, load_registry(hub))
    assert any("unregistered folder clients/loose" in a for a in actions)
    assert (hub / "clients" / "loose" / "note.md").is_file()
    assert (hub / "clients" / "acme-corp" / "domain.yaml").is_file()


def test_add_registers_existing_folder_and_rejects_outside(hub: Path, tmp_path: Path) -> None:
    (hub / "clients" / "loose").mkdir()
    result = _run("meta", "add", "clients/loose")
    assert result.exit_code == 0, result.output
    assert load_registry(hub).get("loose").archetype == "unmanaged"

    outside = tmp_path / "outside"
    outside.mkdir()
    with pytest.raises(MetaError, match="--import"):
        add_member(hub, load_registry(hub), outside)


def test_add_import_copies_without_repositories(hub: Path, tmp_path: Path) -> None:
    source = tmp_path / "Old Vault"
    (source / "wiki").mkdir(parents=True)
    (source / "wiki" / "a.md").write_text("# A\n")
    (source / ".git").mkdir()
    (source / ".obsidian").mkdir()
    (source / "projects" / "app" / ".git").mkdir(parents=True)
    (source / "projects" / "plain").mkdir()
    (source / "projects" / "plain" / "x.txt").write_text("x\n")
    (source / ".gitignore").write_text("projects/*/\n!projects/.gitkeep\n*.tmp\n")

    result = _run("meta", "add", str(source), "--import")
    assert result.exit_code == 0, result.output
    assert "projects/app" in result.output
    copy = hub / "clients" / "old-vault"
    assert (copy / "wiki" / "a.md").is_file()
    assert not (copy / ".git").exists() and not (copy / ".obsidian").exists()
    assert not (copy / "projects" / "app").exists()
    assert (copy / "projects" / "plain" / "x.txt").is_file()
    assert (copy / ".gitignore").read_text() == "*.tmp\n"
    assert (source / ".git").is_dir()  # the original is untouched
    assert load_registry(hub).get("old-vault") is not None
    assert _run("meta", "check").exit_code == 0


def test_import_needs_embedded_members(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    (tmp_path / "other").mkdir()
    assert _run("init", "linked", "--archetype", "meta", "--no-git").exit_code == 0
    monkeypatch.chdir(tmp_path / "linked")
    assert _run("meta", "add", "../other", "--import").exit_code != 0
    assert not (tmp_path / "linked" / "domains" / "other").exists()


def test_linked_mode_still_rejects_inner_members(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    assert _run("init", "linked", "--archetype", "meta", "--no-git").exit_code == 0
    inner = tmp_path / "linked" / "wiki"
    with pytest.raises(MetaError, match="embedded"):
        add_member(tmp_path / "linked", load_registry(tmp_path / "linked"), inner)


def test_check_flags_nested_repo_unless_ignored(hub: Path) -> None:
    repo = hub / "clients" / "acme-corp" / "projects" / "app"
    (repo / ".git").mkdir(parents=True)
    assert "nested-repo" in _codes(hub)
    result = _run("meta", "check")
    assert result.exit_code == 1
    assert "nested-repo" in result.output

    (hub / "clients" / "acme-corp" / ".gitignore").write_text("/projects/app\n")
    assert _run("meta", "check").exit_code == 0


def test_check_flags_ignored_member(hub: Path) -> None:
    with (hub / ".gitignore").open("a") as handle:
        handle.write("clients/*\n")
    result = _run("meta", "check")
    assert result.exit_code == 1
    assert "ignored-member" in result.output


def test_check_flags_links_that_leave_the_member(hub: Path) -> None:
    notes = hub / "clients" / "acme-corp" / "wiki" / "concepts"
    (notes / "ok.md").write_text(
        "See [[clients/acme-corp/wiki/index]], [[other-note]] and [up](../index.md).\n"
    )
    assert _codes(hub) == set()

    (notes / "sibling.md").write_text("See [[clients/beta/contacts/someone]].\n")
    (notes / "hub.md").write_text("See [[atlas/beta|Beta]].\n")
    (notes / "climb.md").write_text("See [hub log](../../../../log.md).\n")
    findings = check_isolation(hub, load_registry(hub))
    by_note = {f.location.split(":")[0]: f.code for f in findings}
    assert by_note == {
        "wiki/concepts/sibling.md": "cross-member-link",
        "wiki/concepts/hub.md": "backlink",
        "wiki/concepts/climb.md": "escapes-member",
    }
    assert all(f.level == "error" for f in findings)


def test_allow_backlinks_exempts_a_note(hub: Path) -> None:
    note = hub / "clients" / "acme-corp" / "wiki" / "concepts" / "hub.md"
    note.write_text("See [[atlas/beta|Beta]].\n")
    data = yaml.safe_load((hub / "domains.yaml").read_text())
    data["domains"][0]["allow_backlinks"] = ["wiki/concepts/hub.md"]
    (hub / "domains.yaml").write_text(yaml.safe_dump(data))
    assert _codes(hub) == set()


def test_hub_links_into_members_are_checked(hub: Path) -> None:
    (hub / "syntheses" / "cross-domain" / "s.md").write_text(
        "[[clients/acme-corp/index]] [[clients/acme-corp/wiki/nope]] [[clients/ghost/x]]\n"
    )
    assert _codes(hub) == {"broken-link", "unknown-domain"}


def test_remove_keeps_the_folder(hub: Path) -> None:
    result = _run("meta", "remove", "beta")
    assert result.exit_code == 0, result.output
    assert (hub / "clients" / "beta" / "domain.yaml").is_file()
    assert load_registry(hub).get("beta") is None
    assert "No longer a member domain" in (hub / "atlas" / "beta.md").read_text()


def test_audit_of_hub_skips_member_notes(hub: Path) -> None:
    report = audit(hub)
    assert not any(f.code in ("undeclared-entry", "gitignore-missing") for f in report.findings)
    member_notes = len(list((hub / "clients").rglob("*.md")))
    assert member_notes > 10 and report.notes < member_notes


def test_scaffolded_project_in_member_is_a_plain_folder(hub: Path, monkeypatch) -> None:
    monkeypatch.chdir(hub / "clients" / "acme-corp")
    result = _run("add-project", "tool", "--template", "generic")
    assert result.exit_code == 0, result.output
    assert (hub / "clients" / "acme-corp" / "projects" / "tool").is_dir()
    assert not (hub / "clients" / "acme-corp" / "projects" / "tool" / ".git").exists()
    monkeypatch.chdir(hub)
    assert _run("meta", "check").exit_code == 0


def test_repository_in_member_needs_external(hub: Path, tmp_path: Path, monkeypatch) -> None:
    repo = tmp_path / "upstream"
    repo.mkdir()
    _git(repo, "init", "-q")
    (repo / "README.md").write_text("# upstream\n")
    _git(repo, "add", ".")
    _git(repo, "commit", "-qm", "init")

    member = hub / "clients" / "acme-corp"
    monkeypatch.chdir(member)
    refused = _run("add-project", str(repo))
    assert refused.exit_code != 0
    assert "--external" in refused.output
    assert not (member / "projects" / "upstream").exists()

    result = _run("add-project", str(repo), "--external")
    assert result.exit_code == 0, result.output
    assert "/projects/upstream" in (member / ".gitignore").read_text().splitlines()
    monkeypatch.chdir(hub)
    _git(hub, "add", "-A")
    assert "projects/upstream" not in _git(hub, "ls-files")
    assert _run("meta", "check").exit_code == 0


def test_external_flag_is_harmless_in_a_standalone_vault(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    assert _run("init", "solo", "--no-git").exit_code == 0
    monkeypatch.chdir(tmp_path / "solo")
    before = (tmp_path / "solo" / ".gitignore").read_text()
    result = _run("add-project", "tool", "--template", "generic", "--external")
    assert result.exit_code == 0, result.output
    assert (tmp_path / "solo" / "projects" / "tool" / ".git").exists()
    assert (tmp_path / "solo" / ".gitignore").read_text() == before


def test_linked_members_dir_can_be_renamed(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    other = tmp_path / "other"
    (other / "wiki").mkdir(parents=True)
    (other / "index.md").write_text("# Index\n")
    result = _run(
        "init", "hub", "--archetype", "meta", "--members-dir", "vaults", "--mount", "other"
    )
    assert result.exit_code == 0, result.output
    hub = tmp_path / "hub"
    assert (hub / "vaults" / "other" / "wiki").is_symlink()
    assert "vaults/*" in (hub / ".gitignore").read_text()
    assert load_registry(hub).members == "linked"
    assert Vault(hub).validate() == (True, [])
    assert "vaults/other" not in _git(hub, "ls-files")
    assert "[[vaults/other/index|index.md]]" in (hub / "atlas" / "other.md").read_text()


@pytest.mark.parametrize(
    "args",
    [
        ["--archetype", "meta", "--members-dir", "wiki"],
        ["--archetype", "meta", "--members-dir", "a/b"],
        ["--archetype", "meta", "--members", "embedded", "--mount", "."],
        ["--members", "embedded"],
        ["--members-dir", "clients"],
    ],
)
def test_init_rejects_bad_member_options(tmp_path: Path, monkeypatch, args: list[str]) -> None:
    monkeypatch.chdir(tmp_path)
    result = _run("init", "hub", "--no-git", *args)
    assert result.exit_code != 0
    assert not (tmp_path / "hub").exists()


def test_registry_rejects_unknown_members_mode(hub: Path) -> None:
    text = (hub / "domains.yaml").read_text().replace("members: embedded", "members: mixed")
    (hub / "domains.yaml").write_text(text)
    with pytest.raises(MetaError, match="members mode"):
        load_registry(hub)
