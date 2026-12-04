"""Tests for the meta archetype: registry, mounts, atlas and isolation checks."""

import os
import subprocess
from pathlib import Path

import pytest
import yaml
from click.testing import CliRunner

from domain_generator.cli import cli
from domain_generator.core.archetype import META_SCHEMA, get_archetype
from domain_generator.core.meta import (
    ATLAS_END,
    MetaError,
    add_member,
    build_atlas,
    check_isolation,
    load_registry,
    save_registry,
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


def _member(parent: Path, name: str, archetype: str = "kb") -> Path:
    """A small member vault with a wiki note, a project repo and tool state."""
    vault = parent / name
    (vault / "wiki" / "concepts").mkdir(parents=True)
    (vault / "projects" / "app" / ".git").mkdir(parents=True)
    (vault / "projects" / "app" / "README.md").write_text("# app\n")
    (vault / ".claude").mkdir()
    (vault / ".claude" / "x.md").write_text("tool\n")
    (vault / "domain.yaml").write_text(
        f'schema_version: "2"\narchetype: "{archetype}"\nname: "{name.title()}"\n'
        f'description: "About {name}"\n'
    )
    (vault / "CLAUDE.md").write_text(f"# {name}\n")
    (vault / "ruvector.db").write_bytes(b"\0")
    (vault / "index.md").write_text("# Index\n")
    (vault / "wiki" / "concepts" / "alpha.md").write_text(
        "---\ntitle: Alpha\n---\n\n" + "Alpha is a concept with enough text to hash. " * 3
    )
    return vault


@pytest.fixture
def meta(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A freshly initialised meta domain next to two member vaults."""
    monkeypatch.chdir(tmp_path)
    _member(tmp_path, "alpha")
    _member(tmp_path, "beta", archetype="crm")
    result = CliRunner().invoke(
        cli,
        [
            "init",
            "hub",
            "--archetype",
            "meta",
            "--personal",
            "--area",
            "Fitness Science",
            "--mount",
            "alpha",
        ],
    )
    assert result.exit_code == 0, result.output
    monkeypatch.chdir(tmp_path / "hub")
    return tmp_path / "hub"


def test_meta_archetype_registered() -> None:
    assert get_archetype("meta") is META_SCHEMA
    assert "domains/*" in META_SCHEMA.gitignore_patterns
    assert "domains.yaml" in META_SCHEMA.required_files


def test_init_creates_valid_meta_domain(meta: Path) -> None:
    assert Vault(meta).validate() == (True, [])
    assert (meta / "self" / "quick-fixes" / "_QUICK_FIX_TEMPLATE.md").is_file()
    assert (meta / "programs" / "_PROGRAM_TEMPLATE.md").is_file()
    assert (meta / "wiki" / "areas" / "fitness-science.md").is_file()
    config = yaml.safe_load((meta / "domain.yaml").read_text())
    assert config["archetype"] == "meta"
    assert config["personal"] is True
    assert config["areas"] == ["fitness-science"]
    assert "YYYY" not in (meta / "domain.yaml").read_text()


def test_init_without_personal_omits_overlay(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    result = CliRunner().invoke(cli, ["init", "plain", "--archetype", "meta", "--no-git"])
    assert result.exit_code == 0, result.output
    assert not (tmp_path / "plain" / "self").exists()
    assert not (tmp_path / "plain" / "programs").exists()
    assert Vault(tmp_path / "plain").validate() == (True, [])


def test_meta_options_rejected_for_other_archetypes(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    result = CliRunner().invoke(cli, ["init", "kb", "--personal", "--no-git"])
    assert result.exit_code != 0
    assert not (tmp_path / "kb").exists()


def test_init_into_existing_keeps_files(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    existing = tmp_path / "hub"
    (existing / "projects" / "tool").mkdir(parents=True)
    (existing / "projects" / "tool" / "keep.txt").write_text("mine\n")
    (existing / "README.md").write_text("# Mine\n")
    args = ["init", "hub", "--archetype", "meta", "--no-git"]
    assert CliRunner().invoke(cli, args).exit_code != 0
    result = CliRunner().invoke(cli, [*args, "--into-existing"])
    assert result.exit_code == 0, result.output
    assert (existing / "README.md").read_text() == "# Mine\n"
    assert (existing / "projects" / "tool" / "keep.txt").read_text() == "mine\n"
    assert (existing / "domains.yaml").is_file()
    assert (existing / "CLAUDE.md").is_file()


def test_selective_mount_links_content_not_tooling(meta: Path) -> None:
    mount = meta / "domains" / "alpha"
    assert mount.is_dir() and not mount.is_symlink()
    assert (mount / "wiki").is_symlink()
    assert (mount / "wiki" / "concepts" / "alpha.md").is_file()
    assert not (mount / "projects").exists()
    assert not (mount / ".claude").exists()
    assert not (mount / "ruvector.db").exists()
    assert not os.path.isabs(os.readlink(mount / "wiki"))


def test_mounts_are_not_tracked_by_git(meta: Path) -> None:
    _git(meta, "add", "-A")
    tracked = _git(meta, "ls-files", "domains").split()
    assert tracked == ["domains/README.md"]


def test_meta_survives_clone(meta: Path, tmp_path: Path) -> None:
    clone = tmp_path / "clone"
    subprocess.run(["git", "clone", str(meta), str(clone)], check=True, capture_output=True)
    assert Vault(clone).validate() == (True, [])
    assert not (clone / "domains" / "alpha").exists()


def test_add_sync_and_remove(meta: Path) -> None:
    runner = CliRunner()
    result = runner.invoke(cli, ["meta", "add", "../beta", "--group", "sales"])
    assert result.exit_code == 0, result.output
    registry = load_registry(meta)
    assert [m.slug for m in registry.domains] == ["alpha", "beta"]
    assert registry.get("beta").archetype == "crm"
    assert (meta / "atlas" / "beta.md").is_file()
    assert "## sales" in (meta / "atlas" / "index.md").read_text()

    # A new top-level entry in the member appears after sync; a removed one is pruned.
    (meta.parent / "beta" / "playbooks").mkdir()
    (meta.parent / "beta" / "index.md").unlink()
    assert runner.invoke(cli, ["meta", "sync"]).exit_code == 0
    assert (meta / "domains" / "beta" / "playbooks").is_symlink()
    assert not (meta / "domains" / "beta" / "index.md").is_symlink()

    assert runner.invoke(cli, ["meta", "remove", "beta"]).exit_code == 0
    assert not (meta / "domains" / "beta").exists()
    assert (meta.parent / "beta" / "CLAUDE.md").is_file()
    portal = (meta / "atlas" / "beta.md").read_text()
    assert "No longer a member domain" in portal
    assert "domains/beta/" not in portal
    assert check_isolation(meta, load_registry(meta)) == []


def test_add_rejects_bad_targets(meta: Path) -> None:
    registry = load_registry(meta)
    with pytest.raises(MetaError):
        add_member(meta, registry, meta.parent / "alpha")  # already registered
    with pytest.raises(MetaError):
        add_member(meta, registry, meta / "wiki")  # inside the meta domain
    with pytest.raises(MetaError):
        add_member(meta, registry, meta.parent)  # contains the meta domain


def test_root_and_none_mount_modes(meta: Path) -> None:
    registry = load_registry(meta)
    registry.get("alpha").mount = "root"
    save_registry(meta, registry)
    sync_mounts(meta, registry)
    assert (meta / "domains" / "alpha").is_symlink()
    registry.get("alpha").mount = "none"
    sync_mounts(meta, registry)
    assert not (meta / "domains" / "alpha").exists()
    build_atlas(meta, registry)
    assert "obsidian://open?vault=alpha" in (meta / "atlas" / "alpha.md").read_text()


def test_sync_never_writes_into_member(meta: Path) -> None:
    member = meta.parent / "alpha"
    before = sorted(p.relative_to(member) for p in member.rglob("*"))
    assert CliRunner().invoke(cli, ["meta", "sync"]).exit_code == 0
    assert sorted(p.relative_to(member) for p in member.rglob("*")) == before


def test_atlas_preserves_hand_written_notes(meta: Path) -> None:
    page = meta / "atlas" / "alpha.md"
    page.write_text(page.read_text() + "\nMy own observation.\n")
    build_atlas(meta, load_registry(meta))
    text = page.read_text()
    assert "My own observation." in text
    assert text.count(ATLAS_END) == 1
    assert "[[domains/alpha/CLAUDE|CLAUDE.md]]" in text


def test_check_passes_on_clean_meta(meta: Path) -> None:
    result = CliRunner().invoke(cli, ["meta", "check"])
    assert result.exit_code == 0, result.output
    assert "isolation holds" in result.output.lower()


def test_check_flags_backlinks_and_honours_exceptions(meta: Path) -> None:
    note = meta.parent / "alpha" / "wiki" / "concepts" / "leak.md"
    note.write_text(f"See {meta}/wiki/x.md\nand obsidian://open?vault=hub&file=a\n")
    registry = load_registry(meta)
    findings = check_isolation(meta, registry, meta_name="Hub")
    assert [f.code for f in findings] == ["backlink", "backlink"]
    assert CliRunner().invoke(cli, ["meta", "check"]).exit_code == 1

    registry.get("alpha").allow_backlinks = ["wiki/concepts/leak.md"]
    assert check_isolation(meta, registry, meta_name="Hub") == []


def test_check_flags_copies_broken_links_and_tracked_content(meta: Path) -> None:
    source = meta.parent / "alpha" / "wiki" / "concepts" / "alpha.md"
    (meta / "wiki" / "concepts" / "alpha.md").write_bytes(source.read_bytes())
    (meta / "inbox" / "n.md").write_text(
        "[[domains/alpha/wiki/concepts/alpha|ok]] [[domains/alpha/wiki/missing]] "
        "[[domains/ghost/index]] [[domains/<slug>/x]]\n"
    )
    findings = check_isolation(
        meta, load_registry(meta), tracked_files=["domains/README.md", "domains/alpha/wiki"]
    )
    assert sorted(f.code for f in findings) == [
        "broken-link",
        "copied-content",
        "tracked-member-content",
        "unknown-domain",
    ]


def test_meta_commands_require_meta_archetype(tmp_vault: Path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_vault)
    result = CliRunner().invoke(cli, ["meta", "status"])
    assert result.exit_code != 0
    assert "meta domain" in result.output.lower()


def test_sealed_member_copy_is_an_error(meta: Path) -> None:
    registry = load_registry(meta)
    registry.get("alpha").sealed = True
    save_registry(meta, registry)
    assert load_registry(meta).get("alpha").sealed is True
    build_atlas(meta, registry)
    assert "Sealed domain" in (meta / "atlas" / "alpha.md").read_text()

    source = meta.parent / "alpha" / "wiki" / "concepts" / "alpha.md"
    (meta / "wiki" / "concepts" / "alpha.md").write_bytes(source.read_bytes())
    findings = check_isolation(meta, registry)
    assert [(f.level, f.code) for f in findings] == [("error", "copied-content")]
