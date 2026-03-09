"""domain add-project command."""

from pathlib import Path

import click

from domain_generator.core.domain import Domain, DomainError
from domain_generator.core.git_ops import (
    GitError,
    get_remote_url,
    git_clone,
    is_git_repo,
)
from domain_generator.utils.console import error, info, success
from domain_generator.utils.paths import find_domain_root


@click.command()
@click.argument("url_or_path")
def add_project(url_or_path: str) -> None:
    """Add a project to the domain.

    Supports both remote Git URLs and local paths.
    Project is cloned or symlinked into projects/ directory.
    """
    try:
        # Find domain root
        domain_path = find_domain_root(".")
        if not domain_path:
            error("Not in a domain directory (domain.yaml not found)")
            raise click.Abort()

        domain = Domain(domain_path)
        projects_dir = domain.path / "projects"

        # Determine if URL or local path
        is_url = url_or_path.startswith(("http://", "https://", "git@"))

        if is_url:
            info(f"Cloning repository: {url_or_path}")
            # Extract project name from URL
            project_name = url_or_path.split("/")[-1]
            if project_name.endswith(".git"):
                project_name = project_name[:-4]

            project_path = projects_dir / project_name

            if project_path.exists():
                error(f"Project already exists: {project_path}")
                raise click.Abort()

            try:
                git_clone(url_or_path, project_path)
                info(f"Cloned to {project_path}")
            except GitError as e:
                error(f"Clone failed: {e}")
                raise click.Abort()

        else:
            # Local path
            local_path = Path(url_or_path).resolve()

            if not local_path.exists():
                error(f"Path does not exist: {local_path}")
                raise click.Abort()

            if not is_git_repo(local_path):
                error(f"Not a git repository: {local_path}")
                raise click.Abort()

            project_name = local_path.name
            project_path = projects_dir / project_name

            if project_path.exists():
                error(f"Project already exists: {project_path}")
                raise click.Abort()

            info(f"Adding project from: {local_path}")
            # Create symlink to local project
            try:
                project_path.symlink_to(local_path)
                info(f"Symlinked from {local_path}")
            except Exception as e:
                error(f"Failed to create symlink: {e}")
                raise click.Abort()

        # Verify project was added
        if not project_path.exists():
            error("Project directory not created")
            raise click.Abort()

        if not is_git_repo(project_path):
            error("Project is not a valid git repository")
            raise click.Abort()

        # Get project info
        remote = get_remote_url(project_path)
        success(f"Added project: {project_name}")
        if remote:
            info(f"Remote: {remote}")

    except DomainError as e:
        error(f"Domain error: {e}")
        raise click.Abort()
    except Exception as e:
        error(f"Failed to add project: {e}")
        raise click.Abort()
