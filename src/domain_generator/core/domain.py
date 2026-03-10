"""Domain class and model."""

from pathlib import Path
from typing import Any, Optional, Union

from domain_generator.core.config import DomainConfig, load_config
from domain_generator.core.discovery import Project, discover_projects
from domain_generator.utils.paths import get_domain_structure, is_domain


class DomainError(Exception):
    """Domain error."""

    pass


class Domain:
    """Represents a domain workspace."""

    def __init__(self, path: Union[Path, str]):
        """Initialize Domain.

        Args:
            path: Path to domain directory

        Raises:
            DomainError: If path is not a valid domain
        """
        self.path = Path(path).resolve()

        if not self.path.exists():
            raise DomainError(f"Domain path does not exist: {self.path}")

        if not is_domain(self.path):
            raise DomainError(f"Not a valid domain (missing domain.yaml): {self.path}")

    @property
    def config(self) -> Optional[DomainConfig]:
        """Load and return domain configuration."""
        return load_config(self.path / "domain.yaml")

    @property
    def projects(self) -> list[Project]:
        """Discover and return all projects."""
        return discover_projects(self.path)

    @property
    def is_valid(self) -> bool:
        """Check if domain is valid."""
        structure = get_domain_structure(self.path)
        required_dirs = ["docs", "content", "notes", "projects", ".domain"]
        required_files = ["domain.yaml", "CLAUDE.md", ".gitignore"]

        for d in required_dirs:
            if not structure.get(d, False):
                return False

        for f in required_files:
            if not structure.get(f, False):
                return False

        return True

    def validate(self) -> tuple[bool, list[str]]:
        """Validate domain structure and configuration.

        Returns:
            Tuple of (is_valid, list_of_issues)
        """
        issues = []
        structure = get_domain_structure(self.path)

        # Check required directories
        required_dirs = ["docs", "content", "notes", "projects", ".domain"]
        for d in required_dirs:
            if not structure.get(d, False):
                issues.append(f"Missing directory: {d}")

        # Check required files
        required_files = ["domain.yaml", "CLAUDE.md", ".gitignore"]
        for f in required_files:
            if not structure.get(f, False):
                issues.append(f"Missing file: {f}")

        # Check .gitignore contains projects/*/
        gitignore_path = self.path / ".gitignore"
        if gitignore_path.exists():
            with open(gitignore_path) as fh:
                content = fh.read()
                if "projects/*/" not in content:
                    issues.append(".gitignore does not contain 'projects/*/'")

        # Check domain.yaml validity
        config = self.config
        if not config:
            issues.append("domain.yaml is invalid or empty")

        # Check doc templates
        templates_dir = self.path / "docs" / "templates"
        if not templates_dir.exists():
            issues.append("Missing docs/templates directory")

        return len(issues) == 0, issues

    def status(self) -> dict[str, Any]:
        """Get domain status information.

        Returns:
            Dict with status information
        """
        config = self.config
        projects = self.projects

        # Count files
        docs_count = (
            len(list((self.path / "docs").glob("*.md"))) if (self.path / "docs").exists() else 0
        )
        content_count = (
            len(list((self.path / "content").glob("*"))) if (self.path / "content").exists() else 0
        )
        notes_count = (
            len(list((self.path / "notes").glob("*"))) if (self.path / "notes").exists() else 0
        )

        return {
            "name": config.name if config else "Unknown",
            "description": config.description if config else "",
            "path": str(self.path),
            "is_valid": self.is_valid,
            "projects_count": len(projects),
            "docs_count": docs_count,
            "content_count": content_count,
            "notes_count": notes_count,
            "projects": projects,
        }
