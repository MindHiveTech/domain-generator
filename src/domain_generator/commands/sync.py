"""domain sync command."""

import click
from rich.progress import Progress

from domain_generator.core.discovery import discover_all_projects
from domain_generator.core.git_ops import (
    GitError,
    git_fetch,
    git_pull,
    git_push,
    git_status,
)
from domain_generator.utils.console import error, info, success, warning
from domain_generator.utils.paths import find_domain_root


@click.command()
@click.option("--pull", is_flag=True, help="Pull from remote")
@click.option("--push", is_flag=True, help="Push to remote")
@click.option("--all", "sync_all", is_flag=True, help="Sync all projects")
def sync(pull: bool, push: bool, sync_all: bool) -> None:
    """Synchronize projects in the domain.

    Default (no flags): Fetch and show status
    --pull: Pull from remote
    --push: Push to remote
    --all: Perform sync on all projects (default if no other flag)

    Works with both v1 and v2 layouts, scanning recursively for
    all git repos under projects/.
    """
    try:
        # Find domain root
        domain_path = find_domain_root(".")
        if not domain_path:
            error("Not in a domain directory (domain.yaml not found)")
            raise click.Abort()

        # Use recursive discovery that handles both flat and grouped layouts
        projects = discover_all_projects(domain_path)

        if not projects:
            warning("No projects found in domain")
            return

        # Default to fetch if no action specified
        if not pull and not push:
            action = "fetch"
        elif pull:
            action = "pull"
        elif push:
            action = "push"
        else:
            action = "fetch"

        info(f"Performing '{action}' on {len(projects)} project(s)...")

        results: dict[str, list[str]] = {
            "success": [],
            "failed": [],
        }

        with Progress() as progress:
            task = progress.add_task("[cyan]Syncing...", total=len(projects))

            for project in projects:
                label = project.name
                if project.group:
                    label = f"{project.group}/{project.name}"

                try:
                    if action == "fetch":
                        git_fetch(project.path)
                        status = git_status(project.path)
                        if status["ahead"] > 0 or status["behind"] > 0:
                            results["success"].append(
                                f"{label} (ahead: {status['ahead']}, "
                                f"behind: {status['behind']})"
                            )
                        else:
                            results["success"].append(f"{label} (up to date)")

                    elif action == "pull":
                        git_pull(project.path)
                        results["success"].append(f"{label}")

                    elif action == "push":
                        status = git_status(project.path)
                        if status["ahead"] > 0:
                            git_push(project.path)
                            results["success"].append(
                                f"{label} (pushed {status['ahead']} commit(s))"
                            )
                        else:
                            results["success"].append(f"{label} (nothing to push)")

                except GitError as e:
                    results["failed"].append(f"{label}: {e}")

                progress.advance(task)

        # Print results
        if results["success"]:
            info(f"Successful: {len(results['success'])}")
            for item in results["success"]:
                success(f"  {item}")

        if results["failed"]:
            warning(f"Failed: {len(results['failed'])}")
            for item in results["failed"]:
                error(f"  {item}")

    except click.Abort:
        raise
    except Exception as e:
        error(f"Sync failed: {e}")
        raise click.Abort()
