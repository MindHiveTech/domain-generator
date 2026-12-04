"""Tests for migration engine (core/migration.py)."""

import json
from pathlib import Path

import yaml

from domain_generator.core.migration import (
    MigrationAction,
    MigrationPlan,
    execute_migration,
    plan_migration,
)
from domain_generator.core.versioning import detect_schema_version
from domain_generator.utils.paths import ensure_dir


class TestPlanMigration:
    """Tests for plan_migration()."""

    def test_v2_vault_returns_empty_plan(self, tmp_vault: Path):
        """v2 vault needs no migration."""
        plan = plan_migration(tmp_vault)
        assert plan.is_empty
        assert plan.source_format == "v2"
        assert any("Nothing to do" in w for w in plan.warnings)

    def test_v1_domain_returns_actions(self, tmp_domain: Path):
        """v1 domain produces migration actions."""
        plan = plan_migration(tmp_domain)
        assert not plan.is_empty
        assert plan.source_format == "v1"
        assert len(plan.actions) > 0

    def test_v1_plan_creates_new_dirs(self, tmp_domain: Path):
        """v1 migration plan includes creating raw/, wiki/, specs/, etc."""
        plan = plan_migration(tmp_domain)
        created_dirs = [a.destination for a in plan.actions if a.action == "create_dir"]
        assert "raw" in created_dirs
        assert "wiki" in created_dirs
        assert "specs" in created_dirs
        assert "standards" in created_dirs
        assert "output" in created_dirs

    def test_v1_plan_creates_subdirs(self, tmp_domain: Path):
        """v1 migration plan includes creating subdirectories."""
        plan = plan_migration(tmp_domain)
        created_dirs = [a.destination for a in plan.actions if a.action == "create_dir"]
        assert "raw/articles" in created_dirs
        assert "wiki/concepts" in created_dirs
        assert "specs/active" in created_dirs

    def test_v1_plan_creates_required_files(self, tmp_domain: Path):
        """v1 migration plan creates STANDARDS.md, index.md, log.md."""
        plan = plan_migration(tmp_domain)
        created_files = [a.destination for a in plan.actions if a.action == "create_file"]
        assert "STANDARDS.md" in created_files
        assert "index.md" in created_files
        assert "log.md" in created_files
        assert "projects/CLAUDE.md" in created_files

    def test_v1_plan_updates_domain_yaml(self, tmp_domain: Path):
        """v1 migration plan updates domain.yaml."""
        plan = plan_migration(tmp_domain)
        updates = [
            a for a in plan.actions if a.action == "update_file" and a.destination == "domain.yaml"
        ]
        assert len(updates) == 1

    def test_v1_plan_updates_claude_md(self, tmp_domain: Path):
        """v1 migration plan updates CLAUDE.md."""
        plan = plan_migration(tmp_domain)
        updates = [
            a for a in plan.actions if a.action == "update_file" and a.destination == "CLAUDE.md"
        ]
        assert len(updates) == 1

    def test_obsidian_vault_plan(self, tmp_path: Path):
        """Bare Obsidian vault generates plan."""
        (tmp_path / ".obsidian").mkdir()
        plan = plan_migration(tmp_path)
        assert plan.source_format == "obsidian_vault"
        assert not plan.is_empty

    def test_obsidian_plan_creates_domain_yaml(self, tmp_path: Path):
        """Obsidian vault plan creates domain.yaml."""
        (tmp_path / ".obsidian").mkdir()
        plan = plan_migration(tmp_path)
        created_files = [a.destination for a in plan.actions if a.action == "create_file"]
        assert "domain.yaml" in created_files

    def test_unknown_format_warns(self, tmp_path: Path):
        """Unknown format returns empty plan with warning."""
        plan = plan_migration(tmp_path)
        assert plan.is_empty
        assert any("Unknown" in w for w in plan.warnings)

    def test_v1_with_docs_content_plans_moves(self, tmp_domain: Path):
        """v1 domain with actual docs content plans file moves."""
        # Add some content to docs/specs
        specs_dir = tmp_domain / "docs" / "specs"
        ensure_dir(specs_dir)
        (specs_dir / "my-spec.md").write_text("# My Spec\n")

        plan = plan_migration(tmp_domain)
        moves = [a for a in plan.actions if a.action == "move_contents"]
        specs_move = [m for m in moves if m.source == "docs/specs"]
        assert len(specs_move) == 1
        assert specs_move[0].destination == "specs/active"

    def test_v1_with_notes_plans_moves(self, tmp_domain: Path):
        """v1 domain with notes content plans moves."""
        ideas_dir = tmp_domain / "notes" / "ideas"
        ensure_dir(ideas_dir)
        (ideas_dir / "idea.md").write_text("# Idea\n")

        plan = plan_migration(tmp_domain)
        moves = [a for a in plan.actions if a.action == "move_contents"]
        ideas_move = [m for m in moves if m.source == "notes/ideas"]
        assert len(ideas_move) == 1
        assert ideas_move[0].destination == "wiki/concepts"

    def test_empty_dirs_not_moved(self, tmp_domain: Path):
        """Directories with only .gitkeep are not moved."""
        specs_dir = tmp_domain / "docs" / "specs"
        ensure_dir(specs_dir)
        (specs_dir / ".gitkeep").write_text("")

        plan = plan_migration(tmp_domain)
        moves = [
            a for a in plan.actions if a.action == "move_contents" and a.source == "docs/specs"
        ]
        assert len(moves) == 0


class TestExecuteMigration:
    """Tests for execute_migration()."""

    def test_dry_run(self, tmp_domain: Path):
        """Dry run reports actions without changing anything."""
        plan = plan_migration(tmp_domain)
        ok, messages = execute_migration(tmp_domain, plan, dry_run=True)
        assert ok
        assert any("DRY RUN" in m for m in messages)
        # Nothing should be created
        assert not (tmp_domain / "raw").exists()

    def test_full_migration(self, tmp_domain: Path):
        """Full migration creates v2 structure."""
        plan = plan_migration(tmp_domain)
        ok, messages = execute_migration(tmp_domain, plan)
        assert ok

        # Verify v2 structure exists
        assert (tmp_domain / "raw").is_dir()
        assert (tmp_domain / "wiki").is_dir()
        assert (tmp_domain / "specs").is_dir()
        assert (tmp_domain / "standards").is_dir()
        assert (tmp_domain / "output").is_dir()
        assert (tmp_domain / "raw" / "articles").is_dir()
        assert (tmp_domain / "wiki" / "concepts").is_dir()

        # Verify required files
        assert (tmp_domain / "STANDARDS.md").exists()
        assert (tmp_domain / "index.md").exists()
        assert (tmp_domain / "log.md").exists()
        assert (tmp_domain / "projects" / "CLAUDE.md").exists()

    def test_domain_yaml_upgraded(self, tmp_domain: Path):
        """Migration upgrades domain.yaml to v2."""
        plan = plan_migration(tmp_domain)
        execute_migration(tmp_domain, plan)

        assert detect_schema_version(tmp_domain) == "2"

        with open(tmp_domain / "domain.yaml") as f:
            data = yaml.safe_load(f)
        assert data["schema_version"] == "2"
        assert "slug" in data

    def test_gitignore_updated(self, tmp_domain: Path):
        """Migration adds output/ to .gitignore."""
        plan = plan_migration(tmp_domain)
        execute_migration(tmp_domain, plan)

        content = (tmp_domain / ".gitignore").read_text()
        assert "output/" in content

    def test_backup_manifest_created(self, tmp_domain: Path):
        """Migration creates backup manifest."""
        plan = plan_migration(tmp_domain)
        execute_migration(tmp_domain, plan, backup=True)

        manifest_path = tmp_domain / ".migration-backup" / "manifest.json"
        assert manifest_path.exists()

        with open(manifest_path) as f:
            manifest = json.load(f)
        assert manifest["source_format"] == "v1"
        assert manifest["target_format"] == "v2"
        assert manifest["actions_planned"] > 0

    def test_no_backup_flag(self, tmp_domain: Path):
        """Migration without backup skips manifest."""
        plan = plan_migration(tmp_domain)
        execute_migration(tmp_domain, plan, backup=False)

        assert not (tmp_domain / ".migration-backup").exists()

    def test_idempotent_migration(self, tmp_domain: Path):
        """Running migration twice is safe."""
        plan1 = plan_migration(tmp_domain)
        ok1, _ = execute_migration(tmp_domain, plan1)
        assert ok1

        plan2 = plan_migration(tmp_domain)
        assert plan2.is_empty or all("Nothing" in w for w in plan2.warnings)

    def test_docs_content_moved(self, tmp_domain: Path):
        """Migration moves docs content to new locations."""
        specs_dir = tmp_domain / "docs" / "specs"
        ensure_dir(specs_dir)
        (specs_dir / "api-spec.md").write_text("# API Spec\n")

        plan = plan_migration(tmp_domain)
        execute_migration(tmp_domain, plan)

        # File should be in specs/active now
        assert (tmp_domain / "specs" / "active" / "api-spec.md").exists()

    def test_notes_content_moved(self, tmp_domain: Path):
        """Migration moves notes content to new locations."""
        ideas_dir = tmp_domain / "notes" / "ideas"
        ensure_dir(ideas_dir)
        (ideas_dir / "brainstorm.md").write_text("# Brainstorm\n")

        plan = plan_migration(tmp_domain)
        execute_migration(tmp_domain, plan)

        assert (tmp_domain / "wiki" / "concepts" / "brainstorm.md").exists()

    def test_obsidian_vault_migration(self, tmp_path: Path):
        """Can migrate a bare Obsidian vault to v2."""
        (tmp_path / ".obsidian").mkdir()

        plan = plan_migration(tmp_path)
        ok, _ = execute_migration(tmp_path, plan)
        assert ok

        assert (tmp_path / "domain.yaml").exists()
        assert detect_schema_version(tmp_path) == "2"
        assert (tmp_path / "raw").is_dir()
        assert (tmp_path / "wiki").is_dir()

    def test_empty_plan_noop(self, tmp_vault: Path):
        """Empty plan does nothing."""
        plan = plan_migration(tmp_vault)
        ok, messages = execute_migration(tmp_vault, plan)
        assert ok
        assert any("Nothing" in m for m in messages)

    def test_projects_directory_preserved(self, tmp_domain_with_project):
        """Migration preserves existing projects/ and its contents."""
        domain_path, project_path = tmp_domain_with_project

        plan = plan_migration(domain_path)
        execute_migration(domain_path, plan)

        # Project should still be there
        assert project_path.exists()
        assert (project_path / ".git").exists()


class TestMigrationPlan:
    """Tests for MigrationPlan dataclass."""

    def test_empty_plan(self):
        plan = MigrationPlan(source_format="v1")
        assert plan.is_empty

    def test_non_empty_plan(self):
        plan = MigrationPlan(
            source_format="v1",
            actions=[MigrationAction(action="create_dir", destination="raw")],
        )
        assert not plan.is_empty

    def test_summary(self):
        plan = MigrationPlan(
            source_format="v1",
            actions=[
                MigrationAction(action="create_dir", destination="raw"),
                MigrationAction(action="create_dir", destination="wiki"),
                MigrationAction(action="create_file", destination="index.md"),
            ],
        )
        summary = plan.summary()
        assert summary["create_dir"] == 2
        assert summary["create_file"] == 1
