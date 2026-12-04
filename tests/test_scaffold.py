"""Regression coverage for additive setup and Git round trips."""

import subprocess
from pathlib import Path

import pytest
from click.testing import CliRunner

from domain_generator.cli import cli
from domain_generator.core.domain import Domain


def test_repair_preserves_existing_content(tmp_domain: Path) -> None:
    """A metadata-only vault can be repaired without replacing user files."""
    (tmp_domain / "projects").rmdir()
    originals = {
        "domain.yaml": (tmp_domain / "domain.yaml").read_bytes(),
        "CLAUDE.md": b"# Existing agent rules\n",
        "AGENTS.md": b"# Existing cross-agent rules\n",
        "raw/evidence.md": b"Original evidence\n",
        "wiki/index.md": b"# Curated index\n",
        "wiki/log.md": b"# Existing history\n",
    }
    for name, data in originals.items():
        target = tmp_domain / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)

    runner = CliRunner()
    assert runner.invoke(cli, ["convert", str(tmp_domain), "--wiki"]).exit_code == 0
    assert Domain(tmp_domain).validate() == (True, [])
    first = {
        p.relative_to(tmp_domain): p.read_bytes() for p in tmp_domain.rglob("*") if p.is_file()
    }
    assert runner.invoke(cli, ["convert", str(tmp_domain), "--wiki"]).exit_code == 0
    assert first == {
        p.relative_to(tmp_domain): p.read_bytes() for p in tmp_domain.rglob("*") if p.is_file()
    }
    for name, data in originals.items():
        assert (tmp_domain / name).read_bytes() == data


@pytest.mark.parametrize("command", ["init", "convert"])
@pytest.mark.parametrize("wiki", [False, True])
def test_setup_survives_git_clone(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, command: str, wiki: bool
) -> None:
    """Committed v1 setup retains required folders while excluding project code."""
    workspace = tmp_path / "workspace"
    monkeypatch.chdir(tmp_path)
    if command == "convert":
        workspace.mkdir()
        arguments = ["convert", str(workspace), "--legacy"]
    else:
        arguments = ["init", "workspace", "--legacy", "--no-git"]
    arguments += [] if wiki else ["--no-wiki"]
    result = CliRunner().invoke(cli, arguments)
    assert result.exit_code == 0, result.output
    project = workspace / "projects" / "example"
    project.mkdir()
    (project / "private-code.txt").write_text("Independent project\n")
    (workspace / ".domain" / "cache.json").write_text("{}")
    for args in [
        ["init"],
        ["add", "."],
        [
            "-c",
            "user.name=Test",
            "-c",
            "user.email=test@example.invalid",
            "commit",
            "-m",
            "Workspace",
        ],
    ]:
        subprocess.run(["git", *args], cwd=workspace, check=True, capture_output=True)
    clone = tmp_path / "clone"
    subprocess.run(["git", "clone", str(workspace), str(clone)], check=True, capture_output=True)
    assert Domain(clone).validate() == (True, [])
    assert not (clone / "projects" / "example").exists()
    assert not (clone / ".domain" / "cache.json").exists()
    assert (clone / "wiki" / "index.md").exists() == wiki
    assert (clone / "AGENTS.md").exists() == wiki


@pytest.mark.parametrize("archetype", ["kb", "crm", "meta"])
def test_v2_vault_survives_git_clone(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, archetype: str
) -> None:
    """A freshly initialised v2 vault still validates after a clone."""
    from domain_generator.core.vault import Vault

    monkeypatch.chdir(tmp_path)
    result = CliRunner().invoke(cli, ["init", "workspace", "--archetype", archetype])
    assert result.exit_code == 0, result.output
    (tmp_path / "workspace" / "output").mkdir(exist_ok=True)
    (tmp_path / "workspace" / "output" / "scratch.md").write_text("ephemeral\n")
    clone = tmp_path / "clone"
    subprocess.run(
        ["git", "clone", str(tmp_path / "workspace"), str(clone)], check=True, capture_output=True
    )
    assert Vault(clone).validate() == (True, [])
    assert not (clone / "output" / "scratch.md").exists()
