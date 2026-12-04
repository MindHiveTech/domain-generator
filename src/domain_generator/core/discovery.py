"""Project discovery engine."""

from dataclasses import dataclass, field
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
    group: Optional[str] = None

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


@dataclass
class ProjectGroup:
    """Represents a group of projects in a v2 vault."""

    name: str
    path: Path
    projects: list[Project] = field(default_factory=list)
    has_claude_md: bool = False


@dataclass
class VaultProjects:
    """Result of group-aware project discovery in a v2 vault."""

    groups: list[ProjectGroup] = field(default_factory=list)
    ungrouped: list[Project] = field(default_factory=list)

    @property
    def all_projects(self) -> list[Project]:
        """Get all projects across all groups and ungrouped."""
        projects = list(self.ungrouped)
        for group in self.groups:
            projects.extend(group.projects)
        return sorted(projects, key=lambda p: p.name)

    @property
    def total_count(self) -> int:
        """Total number of projects."""
        return len(self.ungrouped) + sum(len(g.projects) for g in self.groups)


def discover_projects(domain_path: Path | str) -> list[Project]:
    """Discover all projects in a domain (v1 flat scan).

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


def discover_grouped_projects(vault_path: Path | str) -> VaultProjects:
    """Discover projects with group-aware scanning (v2).

    For each subdirectory of projects/:
    - If it has .git -> it's a direct (ungrouped) project
    - If it doesn't have .git but has subdirectories with .git -> it's a group

    Args:
        vault_path: Path to vault root

    Returns:
        VaultProjects with groups and ungrouped projects
    """
    vault_path = Path(vault_path)
    projects_dir = vault_path / "projects"

    result = VaultProjects()

    if not projects_dir.exists():
        return result

    for item in sorted(projects_dir.iterdir()):
        if not item.is_dir():
            continue
        if item.name.startswith("."):
            continue

        if is_git_repo(item):
            # Direct project (ungrouped)
            try:
                project = get_project_info(item)
                result.ungrouped.append(project)
            except GitError:
                continue
        else:
            # Potential group directory
            group = _scan_group(item)
            if group.projects or group.has_claude_md:
                result.groups.append(group)

    return result


def discover_all_projects(domain_path: Path | str) -> list[Project]:
    """Discover all projects regardless of grouping (v1 + v2 compatible).

    Recursively scans projects/ for git repos, handling both flat
    and grouped layouts. Returns a flat list.

    Args:
        domain_path: Path to domain/vault root

    Returns:
        Flat list of all Project objects
    """
    domain_path = Path(domain_path)
    projects_dir = domain_path / "projects"

    if not projects_dir.exists():
        return []

    projects: list[Project] = []
    _scan_recursive(projects_dir, projects, group_name=None)
    return sorted(projects, key=lambda p: p.name)


def get_project_info(project_path: Path | str, group: str | None = None) -> Project:
    """Get information about a project.

    Args:
        project_path: Path to project directory
        group: Optional group name this project belongs to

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
        group=group,
    )


def _scan_group(group_dir: Path) -> ProjectGroup:
    """Scan a group directory for projects.

    Args:
        group_dir: Path to a potential group directory

    Returns:
        ProjectGroup with discovered projects
    """
    group = ProjectGroup(
        name=group_dir.name,
        path=group_dir,
        has_claude_md=(group_dir / "CLAUDE.md").is_file(),
    )

    for item in sorted(group_dir.iterdir()):
        if not item.is_dir():
            continue
        if item.name.startswith("."):
            continue

        if is_git_repo(item):
            try:
                project = get_project_info(item, group=group_dir.name)
                group.projects.append(project)
            except GitError:
                continue

    return group


def _scan_recursive(
    directory: Path,
    projects: list[Project],
    group_name: str | None,
) -> None:
    """Recursively scan for git repos.

    Args:
        directory: Directory to scan
        projects: List to append found projects to
        group_name: Current group name (None for top-level)
    """
    for item in sorted(directory.iterdir()):
        if not item.is_dir():
            continue
        if item.name.startswith("."):
            continue

        if is_git_repo(item):
            try:
                project = get_project_info(item, group=group_name)
                projects.append(project)
            except GitError:
                continue
        else:
            # Not a git repo — might be a group containing repos
            _scan_recursive(item, projects, group_name=item.name)
