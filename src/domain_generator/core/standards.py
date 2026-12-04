"""Standards cascade resolution and validation."""

from pathlib import Path
from typing import Union


def list_standards_files(vault_path: Union[Path, str]) -> list[Path]:
    """List all standards files in a vault.

    Includes STANDARDS.md, all files in standards/global/,
    and all files in standards/overrides/.

    Args:
        vault_path: Path to vault root.

    Returns:
        List of Paths to standards files.
    """
    root = Path(vault_path).resolve()
    files: list[Path] = []

    # Root STANDARDS.md
    root_standards = root / "STANDARDS.md"
    if root_standards.is_file():
        files.append(root_standards)

    # standards/global/*.md
    global_dir = root / "standards" / "global"
    if global_dir.is_dir():
        files.extend(sorted(f for f in global_dir.glob("*.md") if f.is_file()))

    # standards/overrides/**/*.md
    overrides_dir = root / "standards" / "overrides"
    if overrides_dir.is_dir():
        files.extend(sorted(f for f in overrides_dir.rglob("*.md") if f.is_file()))

    return files


def validate_standards(vault_path: Union[Path, str]) -> tuple[bool, list[str]]:
    """Validate the standards structure of a vault.

    Checks:
    - STANDARDS.md exists at vault root
    - standards/global/ exists and has at least one .md file
    - Override directories correspond to actual project groups

    Args:
        vault_path: Path to vault root.

    Returns:
        Tuple of (is_valid, list_of_issues).
    """
    root = Path(vault_path).resolve()
    issues: list[str] = []

    # Check STANDARDS.md
    if not (root / "STANDARDS.md").is_file():
        issues.append("Missing STANDARDS.md at vault root")

    # Check standards/global/
    global_dir = root / "standards" / "global"
    if not global_dir.is_dir():
        issues.append("Missing standards/global/ directory")
    else:
        md_files = list(global_dir.glob("*.md"))
        if not md_files:
            issues.append("standards/global/ has no .md files")

    # Check overrides reference actual groups
    overrides_dir = root / "standards" / "overrides"
    if overrides_dir.is_dir():
        projects_dir = root / "projects"
        for item in overrides_dir.iterdir():
            if item.is_dir():
                # Override directory should correspond to a project group
                group_dir = projects_dir / item.name
                if not group_dir.is_dir():
                    issues.append(
                        f"Override directory 'standards/overrides/{item.name}/' "
                        f"has no matching project group 'projects/{item.name}/'"
                    )

    return len(issues) == 0, issues


def resolve_standards_cascade(
    vault_path: Union[Path, str],
    project_path: Union[Path, str],
) -> list[dict[str, str]]:
    """Resolve the effective standards cascade for a project.

    Reads the cascade top-down:
    1. STANDARDS.md (vault root)
    2. standards/global/*.md
    3. Applicable standards/overrides/<group>/*.md
    4. Group-level CLAUDE.md (standards sections)
    5. Project-level CLAUDE.md (standards overrides)

    Args:
        vault_path: Path to vault root.
        project_path: Path to the project directory.

    Returns:
        List of dicts with {level, path, description} for each cascade entry.
    """
    root = Path(vault_path).resolve()
    project = Path(project_path).resolve()
    cascade: list[dict[str, str]] = []

    # Level 1: Vault root STANDARDS.md
    root_standards = root / "STANDARDS.md"
    if root_standards.is_file():
        cascade.append(
            {
                "level": "vault",
                "path": str(root_standards.relative_to(root)),
                "description": "Vault-level standards overview",
            }
        )

    # Level 2: standards/global/*.md
    global_dir = root / "standards" / "global"
    if global_dir.is_dir():
        for f in sorted(global_dir.glob("*.md")):
            if f.is_file():
                cascade.append(
                    {
                        "level": "global",
                        "path": str(f.relative_to(root)),
                        "description": f"Global standard: {f.stem}",
                    }
                )

    # Determine group name (if project is in a group)
    group_name = _detect_group(root, project)

    # Level 3: standards/overrides/<group>/*.md
    if group_name:
        override_dir = root / "standards" / "overrides" / group_name
        if override_dir.is_dir():
            for f in sorted(override_dir.glob("*.md")):
                if f.is_file():
                    cascade.append(
                        {
                            "level": "override",
                            "path": str(f.relative_to(root)),
                            "description": f"Override for {group_name}: {f.stem}",
                        }
                    )

    # Level 4: Group CLAUDE.md
    if group_name:
        group_claude = root / "projects" / group_name / "CLAUDE.md"
        if group_claude.is_file():
            cascade.append(
                {
                    "level": "group",
                    "path": str(group_claude.relative_to(root)),
                    "description": f"Group conventions: {group_name}",
                }
            )

    # Level 5: Project CLAUDE.md
    project_claude = project / "CLAUDE.md"
    if project_claude.is_file():
        cascade.append(
            {
                "level": "project",
                "path": str(project_claude.relative_to(root)),
                "description": f"Project overrides: {project.name}",
            }
        )

    return cascade


def _detect_group(vault_root: Path, project_path: Path) -> str | None:
    """Detect which group a project belongs to.

    A project is in a group if its parent directory is under
    projects/ and is not the projects/ directory itself.

    Args:
        vault_root: Vault root path.
        project_path: Project path.

    Returns:
        Group name or None.
    """
    projects_dir = vault_root / "projects"
    try:
        rel = project_path.relative_to(projects_dir)
        parts = rel.parts
        if len(parts) >= 2:
            return parts[0]
    except ValueError:
        pass
    return None
