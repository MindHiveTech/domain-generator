"""Vault class (v2 schema) and workspace factory."""

from pathlib import Path
from typing import TYPE_CHECKING, Any, Optional, Union

from domain_generator.core.archetype import (
    ArchetypeSchema,
    load_archetype_for_vault,
)
from domain_generator.core.claude_cascade import validate_claude_cascade
from domain_generator.core.discovery import (
    VaultProjects,
    discover_grouped_projects,
)
from domain_generator.core.domain import DomainError
from domain_generator.core.vault_config import VaultConfig, load_vault_config
from domain_generator.utils.paths import (
    get_vault_structure,
    is_domain,
)

if TYPE_CHECKING:
    from domain_generator.core.domain import Domain


class Vault:
    """Represents a v2 vault workspace."""

    def __init__(self, path: Union[Path, str]):
        """Initialize Vault.

        Args:
            path: Path to vault directory.

        Raises:
            DomainError: If path is not a valid vault.
        """
        self.path = Path(path).resolve()

        if not self.path.exists():
            raise DomainError(f"Vault path does not exist: {self.path}")

        if not is_domain(self.path):
            raise DomainError(f"Not a valid vault (missing domain.yaml): {self.path}")

        self.archetype: ArchetypeSchema = load_archetype_for_vault(self.path)

    @property
    def config(self) -> Optional[VaultConfig]:
        """Load and return vault configuration."""
        return load_vault_config(self.path / "domain.yaml")

    @property
    def projects(self) -> VaultProjects:
        """Discover and return all projects with group structure."""
        return discover_grouped_projects(self.path)

    def validate(self) -> tuple[bool, list[str]]:
        """Validate vault structure, files, and cascade.

        Uses the archetype schema to determine which directories
        and files are required.

        Returns:
            Tuple of (is_valid, list_of_issues).
        """
        issues: list[str] = []
        schema = self.archetype
        structure = get_vault_structure(self.path, schema=schema)

        # Check top-level directories (minus those the vault declares unused)
        from domain_generator.core.hygiene import load_hygiene_config

        absent = set(load_hygiene_config(self.path).absent)
        for directory in schema.dirs:
            key = f"dir:{directory}"
            if directory in absent:
                continue
            if not structure.get(key, False):
                issues.append(f"Missing directory: {directory}/")

        # Check required files
        for filename in schema.required_files:
            key = f"file:{filename}"
            if not structure.get(key, False):
                issues.append(f"Missing file: {filename}")

        # Check projects/CLAUDE.md if projects/ is in the schema
        if "projects" in schema.dirs:
            if not structure.get("file:projects/CLAUDE.md", False):
                issues.append("Missing file: projects/CLAUDE.md")

        # Check .gitignore content
        gitignore_path = self.path / ".gitignore"
        if gitignore_path.exists():
            content = gitignore_path.read_text()
            for pattern in schema.gitignore_patterns:
                if pattern not in content:
                    issues.append(f".gitignore does not contain '{pattern}'")

        # Check domain.yaml validity
        config = self.config
        if not config:
            issues.append("domain.yaml is invalid or not a v2 config")
        elif config.schema_version != "2":
            issues.append("domain.yaml schema_version is not '2'")

        # CLAUDE.md cascade: the vault's own levels are required. Gaps inside
        # groups and projects are advisory (see cascade_warnings): those are
        # independent repositories the vault may not own.
        if "projects" in schema.dirs:
            _, cascade_issues = validate_claude_cascade(self.path)
            issues.extend(i for i in cascade_issues if not _is_project_level(i))

        # Check standards structure (only for archetypes with standards)
        if schema.has_standards:
            standards_global = self.path / schema.standards_global_dir
            if standards_global.exists():
                md_files = list(standards_global.glob("*.md"))
                if not md_files:
                    issues.append(f"{schema.standards_global_dir}/ has no .md files")
            else:
                issues.append(f"Missing directory: {schema.standards_global_dir}/")

        return len(issues) == 0, issues

    def cascade_warnings(self) -> list[str]:
        """CLAUDE.md gaps inside project groups and projects (advisory)."""
        if "projects" not in self.archetype.dirs:
            return []
        _, cascade_issues = validate_claude_cascade(self.path)
        return [i for i in cascade_issues if _is_project_level(i)]

    def status(self) -> dict[str, Any]:
        """Get vault status information.

        Builds metrics from the archetype schema's status_metrics.

        Returns:
            Dict with status information.
        """
        config = self.config
        schema = self.archetype
        vault_projects = self.projects

        result: dict[str, Any] = {
            "name": config.name if config else "Unknown",
            "description": config.description if config else "",
            "path": str(self.path),
            "schema_version": "2",
            "archetype": schema.name,
            "archetype_display": schema.display_name,
            "status": config.status if config else "unknown",
            "is_valid": self.validate()[0],
            "group_count": len(vault_projects.groups),
            "projects_count": vault_projects.total_count,
            "projects": vault_projects,
            "metrics": {},
        }

        # Build metrics from archetype schema
        for label, dir_path, pattern in schema.status_metrics:
            if ";" in dir_path:
                # Sum across multiple directories
                total = 0
                for d in dir_path.split(";"):
                    total += self._count_files(d.strip(), pattern)
                result["metrics"][label] = total
            else:
                result["metrics"][label] = self._count_files(dir_path, pattern)

        return result

    def _count_files(self, subdir: str, pattern: str) -> int:
        """Count files matching pattern in a subdirectory."""
        d = self.path / subdir
        if not d.exists():
            return 0
        count = 0
        for f in d.rglob(pattern):
            if f.is_file() and f.name != ".gitkeep":
                count += 1
        return count


def _is_project_level(issue: str) -> bool:
    return issue.startswith(("Missing CLAUDE.md in project:", "Missing CLAUDE.md in group:"))


def load_workspace(path: Union[Path, str]) -> Union["Vault", "Domain"]:
    """Load a workspace as the appropriate type based on schema version.

    Args:
        path: Path to domain/vault root.

    Returns:
        Vault (v2) or Domain (v1) instance.

    Raises:
        DomainError: If path is not valid.
    """
    from domain_generator.core.domain import Domain
    from domain_generator.core.versioning import is_v2_vault

    p = Path(path).resolve()

    if is_v2_vault(p):
        return Vault(p)
    else:
        return Domain(p)
