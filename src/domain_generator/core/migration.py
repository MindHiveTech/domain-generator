"""Migration engine for upgrading v1 domains to v2 vaults."""

import json
import shutil
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Union

import yaml

from domain_generator.core.versioning import detect_format
from domain_generator.utils.paths import (
    VAULT_DIRS,
    VAULT_SUBDIRS,
    ensure_dir,
)


@dataclass
class MigrationAction:
    """A single migration action."""

    action: str  # "create_dir", "move_dir", "move_file", "create_file", "update_file"
    source: str = ""  # relative path from domain root
    destination: str = ""  # relative path from domain root
    description: str = ""
    requires_confirmation: bool = False  # for ambiguous moves


@dataclass
class MigrationPlan:
    """A plan of migration actions to execute."""

    source_format: str  # "v1", "obsidian_vault", "unknown"
    target_format: str = "v2"
    actions: list[MigrationAction] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def is_empty(self) -> bool:
        return len(self.actions) == 0

    def summary(self) -> dict[str, int]:
        counts: dict[str, int] = {}
        for action in self.actions:
            counts[action.action] = counts.get(action.action, 0) + 1
        return counts


def plan_migration(path: Union[Path, str]) -> MigrationPlan:
    """Analyze a domain and create a migration plan to v2.

    Args:
        path: Path to the domain root.

    Returns:
        MigrationPlan with actions needed.
    """
    root = Path(path).resolve()
    fmt = detect_format(root)

    if fmt == "v2":
        return MigrationPlan(source_format="v2", warnings=["Already a v2 vault. Nothing to do."])

    plan = MigrationPlan(source_format=fmt)

    if fmt == "v1":
        _plan_v1_to_v2(root, plan)
    elif fmt == "obsidian_vault":
        _plan_obsidian_to_v2(root, plan)
    else:
        plan.warnings.append("Unknown format. Cannot plan migration.")

    return plan


def execute_migration(
    path: Union[Path, str],
    plan: MigrationPlan,
    dry_run: bool = False,
    backup: bool = True,
) -> tuple[bool, list[str]]:
    """Execute a migration plan.

    Args:
        path: Path to the domain root.
        plan: MigrationPlan to execute.
        dry_run: If True, only report what would be done.
        backup: If True, create a backup manifest before migrating.

    Returns:
        Tuple of (success, list_of_messages).
    """
    root = Path(path).resolve()
    messages: list[str] = []

    if plan.is_empty:
        messages.append("Nothing to migrate.")
        return True, messages

    if dry_run:
        messages.append("DRY RUN - no changes will be made:")
        for action in plan.actions:
            messages.append(f"  [{action.action}] {action.description}")
        return True, messages

    # Create backup manifest
    if backup:
        _create_backup_manifest(root, plan)
        messages.append("Created migration backup manifest.")

    # Execute actions
    errors: list[str] = []
    for action in plan.actions:
        try:
            _execute_action(root, action)
            messages.append(f"  [OK] {action.description}")
        except Exception as e:
            errors.append(f"  [FAIL] {action.description}: {e}")

    if errors:
        messages.extend(errors)
        return False, messages

    messages.append("Migration complete.")
    return True, messages


def _plan_v1_to_v2(root: Path, plan: MigrationPlan) -> None:
    """Plan migration from v1 domain to v2 vault."""

    # 1. Create new v2 directories
    for directory in VAULT_DIRS:
        dir_path = root / directory
        if not dir_path.exists():
            plan.actions.append(
                MigrationAction(
                    action="create_dir",
                    destination=directory,
                    description=f"Create directory: {directory}/",
                )
            )

    # Create subdirectories
    for parent, children in VAULT_SUBDIRS.items():
        for child in children:
            subdir = f"{parent}/{child}"
            if not (root / subdir).exists():
                plan.actions.append(
                    MigrationAction(
                        action="create_dir",
                        destination=subdir,
                        description=f"Create directory: {subdir}/",
                    )
                )

    # 2. Move docs/ contents to new locations
    _plan_docs_migration(root, plan)

    # 3. Move notes/ contents to new locations
    _plan_notes_migration(root, plan)

    # 4. Create new required files
    for filename in ["STANDARDS.md", "index.md", "log.md"]:
        if not (root / filename).exists():
            plan.actions.append(
                MigrationAction(
                    action="create_file",
                    destination=filename,
                    description=f"Create file: {filename}",
                )
            )

    # 5. Create projects/CLAUDE.md if missing
    if not (root / "projects" / "CLAUDE.md").exists():
        plan.actions.append(
            MigrationAction(
                action="create_file",
                destination="projects/CLAUDE.md",
                description="Create projects/CLAUDE.md (cascade level)",
            )
        )

    # 6. Update domain.yaml with schema_version
    plan.actions.append(
        MigrationAction(
            action="update_file",
            destination="domain.yaml",
            description='Update domain.yaml: add schema_version: "2"',
        )
    )

    # 7. Update CLAUDE.md with v2 content
    plan.actions.append(
        MigrationAction(
            action="update_file",
            destination="CLAUDE.md",
            description="Update CLAUDE.md with v2 vault template",
        )
    )

    # 8. Update .gitignore
    plan.actions.append(
        MigrationAction(
            action="update_file",
            destination=".gitignore",
            description="Update .gitignore: ensure output/ is excluded",
        )
    )

    # 9. Clean up old directories if empty after moves
    for old_dir in [".domain"]:
        if (root / old_dir).exists():
            plan.actions.append(
                MigrationAction(
                    action="cleanup_empty_dir",
                    source=old_dir,
                    description=f"Remove {old_dir}/ if empty after migration",
                )
            )


def _plan_obsidian_to_v2(root: Path, plan: MigrationPlan) -> None:
    """Plan migration from bare Obsidian vault to v2."""

    # Create all v2 directories
    for directory in VAULT_DIRS:
        if not (root / directory).exists():
            plan.actions.append(
                MigrationAction(
                    action="create_dir",
                    destination=directory,
                    description=f"Create directory: {directory}/",
                )
            )

    for parent, children in VAULT_SUBDIRS.items():
        for child in children:
            subdir = f"{parent}/{child}"
            if not (root / subdir).exists():
                plan.actions.append(
                    MigrationAction(
                        action="create_dir",
                        destination=subdir,
                        description=f"Create directory: {subdir}/",
                    )
                )

    # Create all required files
    for filename in [
        "domain.yaml",
        "CLAUDE.md",
        "STANDARDS.md",
        "index.md",
        "log.md",
        ".gitignore",
    ]:
        if not (root / filename).exists():
            plan.actions.append(
                MigrationAction(
                    action="create_file",
                    destination=filename,
                    description=f"Create file: {filename}",
                )
            )

    if not (root / "projects" / "CLAUDE.md").exists():
        plan.actions.append(
            MigrationAction(
                action="create_file",
                destination="projects/CLAUDE.md",
                description="Create projects/CLAUDE.md (cascade level)",
            )
        )


def _plan_docs_migration(root: Path, plan: MigrationPlan) -> None:
    """Plan migration of docs/ subdirectories to v2 locations."""
    docs = root / "docs"
    if not docs.exists():
        return

    # Direct mappings
    mappings = {
        "docs/specs": "specs/active",
        "docs/templates": "specs/templates",
        "docs/plans": "specs/active",
        "docs/requirements": "specs/active",
    }

    for src, dst in mappings.items():
        src_path = root / src
        if src_path.exists() and any(src_path.iterdir()):
            # Check if there are actual files (not just .gitkeep)
            real_files = [f for f in src_path.iterdir() if f.name != ".gitkeep"]
            if real_files:
                plan.actions.append(
                    MigrationAction(
                        action="move_contents",
                        source=src,
                        destination=dst,
                        description=f"Move contents: {src}/ -> {dst}/",
                        requires_confirmation=src in ("docs/plans", "docs/requirements"),
                    )
                )

    # docs/process -> standards/global (with confirmation)
    process_path = root / "docs" / "process"
    if process_path.exists():
        real_files = [f for f in process_path.iterdir() if f.name != ".gitkeep"]
        if real_files:
            plan.actions.append(
                MigrationAction(
                    action="move_contents",
                    source="docs/process",
                    destination="standards/global",
                    description="Move contents: docs/process/ -> standards/global/",
                    requires_confirmation=True,
                )
            )

    # Any remaining docs that don't match a mapping -> wiki/
    known_subdirs = {"specs", "templates", "plans", "requirements", "process"}
    if docs.exists():
        for item in docs.iterdir():
            if item.is_dir() and item.name not in known_subdirs:
                real_files = [f for f in item.iterdir() if f.name != ".gitkeep"]
                if real_files:
                    plan.actions.append(
                        MigrationAction(
                            action="move_contents",
                            source=f"docs/{item.name}",
                            destination=f"wiki/{item.name}",
                            description=f"Move contents: docs/{item.name}/ -> wiki/{item.name}/",
                            requires_confirmation=True,
                        )
                    )
            elif item.is_file() and item.name != ".gitkeep":
                plan.actions.append(
                    MigrationAction(
                        action="move_file",
                        source=f"docs/{item.name}",
                        destination=f"wiki/{item.name}",
                        description=f"Move file: docs/{item.name} -> wiki/{item.name}",
                        requires_confirmation=True,
                    )
                )


def _plan_notes_migration(root: Path, plan: MigrationPlan) -> None:
    """Plan migration of notes/ subdirectories to v2 locations."""
    notes = root / "notes"
    if not notes.exists():
        return

    mappings = {
        "notes/references": "raw/articles",
        "notes/ideas": "wiki/concepts",
    }

    for src, dst in mappings.items():
        src_path = root / src
        if src_path.exists():
            real_files = [f for f in src_path.iterdir() if f.name != ".gitkeep"]
            if real_files:
                plan.actions.append(
                    MigrationAction(
                        action="move_contents",
                        source=src,
                        destination=dst,
                        description=f"Move contents: {src}/ -> {dst}/",
                        requires_confirmation=True,
                    )
                )

    # notes/journal stays or goes to raw/transcripts
    journal = root / "notes" / "journal"
    if journal.exists():
        real_files = [f for f in journal.iterdir() if f.name != ".gitkeep"]
        if real_files:
            plan.actions.append(
                MigrationAction(
                    action="move_contents",
                    source="notes/journal",
                    destination="raw/transcripts",
                    description="Move contents: notes/journal/ -> raw/transcripts/",
                    requires_confirmation=True,
                )
            )


def _execute_action(root: Path, action: MigrationAction) -> None:
    """Execute a single migration action."""
    if action.action == "create_dir":
        ensure_dir(root / action.destination)

    elif action.action == "create_file":
        _create_migration_file(root, action.destination)

    elif action.action == "move_file":
        src = root / action.source
        dst = root / action.destination
        ensure_dir(dst.parent)
        if src.exists() and not dst.exists():
            shutil.move(str(src), str(dst))

    elif action.action == "move_contents":
        src_dir = root / action.source
        dst_dir = root / action.destination
        ensure_dir(dst_dir)
        if src_dir.exists():
            for item in src_dir.iterdir():
                if item.name == ".gitkeep":
                    continue
                dst_item = dst_dir / item.name
                if not dst_item.exists():
                    shutil.move(str(item), str(dst_item))

    elif action.action == "update_file":
        _update_migration_file(root, action.destination)

    elif action.action == "cleanup_empty_dir":
        dir_path = root / action.source
        if dir_path.exists():
            # Only remove if truly empty (or just has .gitkeep)
            contents = list(dir_path.rglob("*"))
            real_contents = [c for c in contents if c.name != ".gitkeep" and not c.is_dir()]
            if not real_contents:
                shutil.rmtree(str(dir_path), ignore_errors=True)


def _create_migration_file(root: Path, filename: str) -> None:
    """Create a file needed for v2 migration."""
    filepath = root / filename
    ensure_dir(filepath.parent)

    if filename == "domain.yaml":
        _create_v2_domain_yaml(root)
    elif filename == "STANDARDS.md":
        filepath.write_text(
            "# Standards\n\nVault-level standards. See standards/global/ for details.\n"
        )
    elif filename == "index.md":
        filepath.write_text(
            f"# Index - {root.name}\n\nContent catalog. Run `domain index --rebuild` to populate.\n"
        )
    elif filename == "log.md":
        today = datetime.now().strftime("%Y-%m-%d")
        filepath.write_text(
            f"# Log - {root.name}\n\n"
            f"## [{today}] migration | Migrated from v1 to v2\n\n"
            "Vault structure upgraded to v2 format.\n"
        )
    elif filename == ".gitignore":
        filepath.write_text(
            "# Project directories\nprojects/*/\n"
            "!projects/.gitkeep\n!projects/CLAUDE.md\n\n"
            "# Ephemeral output\noutput/\n\n"
            "# OS files\n.DS_Store\nThumbs.db\n"
        )
    elif filename == "CLAUDE.md":
        filepath.write_text(
            f"# CLAUDE.md - {root.name} Knowledge Base\n\n"
            "## Identity\n\n"
            f"This vault covers **{root.name}**.\n\n"
            "## Structure\n\n"
            "- raw/ -- Immutable sources\n"
            "- wiki/ -- LLM-compiled knowledge\n"
            "- content/ -- Generated content\n"
            "- specs/ -- Development specifications\n"
            "- standards/ -- Project standards\n"
            "- projects/ -- Implementation repositories\n"
            "- output/ -- Ephemeral results\n"
        )
    elif filename == "projects/CLAUDE.md":
        filepath.write_text(
            f"# Projects - {root.name}\n\n"
            "## Context\n\n"
            f"Implementation projects for {root.name}.\n"
            "Each project is an independent git repository.\n\n"
            "## Standards\n\n"
            "Inherit from vault root STANDARDS.md and standards/global/.\n"
        )
    else:
        filepath.write_text("")


def _create_v2_domain_yaml(root: Path) -> None:
    """Create a v2 domain.yaml for an Obsidian vault that doesn't have one."""
    today = datetime.now().strftime("%Y-%m-%d")
    slug = root.name.lower().replace(" ", "-").replace("_", "-")
    data = {
        "schema_version": "2",
        "archetype": "kb",
        "name": root.name,
        "slug": slug,
        "description": "",
        "author": {"name": "", "email": ""},
        "organization": "",
        "created": today,
        "last_updated": today,
        "tags": [],
        "status": "active",
    }
    with open(root / "domain.yaml", "w") as f:
        yaml.dump(data, f, default_flow_style=False, sort_keys=False)


def _update_migration_file(root: Path, filename: str) -> None:
    """Update an existing file during migration."""
    filepath = root / filename

    if filename == "domain.yaml":
        _upgrade_domain_yaml(root)

    elif filename == "CLAUDE.md":
        # Rewrite with v2 template
        name = root.name
        try:
            with open(root / "domain.yaml") as f:
                data = yaml.safe_load(f)
            if data and isinstance(data, dict):
                name = data.get("name", root.name)
        except Exception:
            pass

        filepath.write_text(
            f"# CLAUDE.md - {name} Knowledge Base\n\n"
            "## Identity\n\n"
            f"This vault covers **{name}**.\n\n"
            "## Structure\n\n"
            "- raw/ -- Immutable sources\n"
            "- wiki/ -- LLM-compiled knowledge\n"
            "- content/ -- Generated content\n"
            "- specs/ -- Development specifications\n"
            "- standards/ -- Project standards\n"
            "- projects/ -- Implementation repositories\n"
            "- output/ -- Ephemeral results\n"
        )

    elif filename == ".gitignore":
        if filepath.exists():
            content = filepath.read_text()
            additions = []
            if "output/" not in content:
                additions.append("\n# Ephemeral output\noutput/\n")
            if "!projects/CLAUDE.md" not in content:
                additions.append("!projects/CLAUDE.md\n")
            if additions:
                with open(filepath, "a") as f:
                    f.writelines(additions)


def _upgrade_domain_yaml(root: Path) -> None:
    """Upgrade a v1 domain.yaml to v2 format in-place."""
    filepath = root / "domain.yaml"
    if not filepath.exists():
        return

    with open(filepath) as f:
        data = yaml.safe_load(f)

    if not data or not isinstance(data, dict):
        return

    # Already v2
    if str(data.get("schema_version", "")) == "2":
        return

    today = datetime.now().strftime("%Y-%m-%d")

    # Add schema_version and archetype
    data["schema_version"] = "2"
    data["archetype"] = "kb"

    # Ensure slug exists
    if "slug" not in data:
        name = data.get("name", root.name)
        data["slug"] = name.lower().replace(" ", "-").replace("_", "-")

    # Normalize author to dict if it's a string
    author = data.get("author", "")
    if isinstance(author, str):
        data["author"] = {"name": author, "email": ""}

    # Update last_updated
    data["last_updated"] = today

    # Ensure tags and status exist
    if "tags" not in data:
        data["tags"] = []
    if "status" not in data:
        data["status"] = "active"

    # Remove v1-only fields that are now directory-based
    for old_field in ["documentation", "content", "notes", "projects"]:
        if old_field in data and isinstance(data[old_field], dict):
            # These were directory path configs in v1 — no longer needed
            del data[old_field]

    # Write back — put schema_version first
    ordered: dict = {"schema_version": "2"}
    for k, v in data.items():
        if k != "schema_version":
            ordered[k] = v

    with open(filepath, "w") as f:
        yaml.dump(ordered, f, default_flow_style=False, sort_keys=False)


def _create_backup_manifest(root: Path, plan: MigrationPlan) -> None:
    """Create a backup manifest file recording the pre-migration state."""
    backup_dir = root / ".migration-backup"
    ensure_dir(backup_dir)

    manifest = {
        "timestamp": datetime.now().isoformat(),
        "source_format": plan.source_format,
        "target_format": plan.target_format,
        "actions_planned": len(plan.actions),
        "actions": [
            {
                "action": a.action,
                "source": a.source,
                "destination": a.destination,
                "description": a.description,
            }
            for a in plan.actions
        ],
    }

    with open(backup_dir / "manifest.json", "w") as f:
        json.dump(manifest, f, indent=2)
