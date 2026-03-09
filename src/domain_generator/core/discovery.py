"""Project discovery engine."""

from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from domain_generator.core.git_ops import (
    GitError,
    get_remote_url,
    git_status,
    is_git_repo,
)


@dataclass
class Project:
    """Represents a project in a domain."""

    name: str
    path: Path
    remote_url: Optional[str]
    branch: str
    is_dirty: bool
    ahead: int
    behind: int

    @property
    def status_symbol(self) -> str:
        """Get status symbol."""
        if self.is_dirty:
            return "!"
        if self.ahead > 0:
            return "^"
        if self.behind > 0:
            return "v"
        return "."

    @property
    def status_description(self) -> str:
        """Get human-readable status."""
        if self.is_dirty:
            return "dirty"
        if self.ahead > 0 and self.behind > 0:
            return f"diverged (+{self.ahead}/-{self.behind})"
        if self.ahead > 0:
            return f"ahead +{self.ahead}"
        if self.behind > 0:
            return f"behind -{self.behind}"
        return "clean"


def discover_projects(domain_path: Path | str) -> list[Project]:
    """Discover all projects in a domain.

    Scans the projects/ directory for .git directories and
    gathers information about each project.

    Args:
        domain_path: Path to domain root

    Returns:
        List of Project objects
    """
    domain_path = Path(domain_path)
    projects_dir = domain_path / "projects"

    if not projects_dir.exists():
        return []

    projects = []

    for project_dir in projects_dir.iterdir():
        if not project_dir.is_dir():
            continue

        if not is_git_repo(project_dir):
            continue

        try:
            project = get_project_info(project_dir)
            projects.append(project)
        except GitError:
            # Skip projects with git errors
            continue

    return sorted(projects, key=lambda p: p.name)


def get_project_info(project_path: Path | str) -> Project:
    """Get information about a project.

    Args:
        project_path: Path to project directory

    Returns:
        Project object

    Raises:
        GitError: If unable to read git info
    """
    project_path = Path(project_path)
    name = project_path.name

    remote_url = get_remote_url(project_path)
    status = git_status(project_path)

    return Project(
        name=name,
        path=project_path,
        remote_url=remote_url,
        branch=status["branch"],
        is_dirty=not status["is_clean"],
        ahead=status["ahead"],
        behind=status["behind"],
    )
