"""Git operation helpers."""

import subprocess
from pathlib import Path
from typing import Any, Optional, Union


class GitError(Exception):
    """Git operation error."""

    pass


def is_git_repo(path: Union[Path, str]) -> bool:
    """Check if a path is a git repository.

    Args:
        path: Directory path to check

    Returns:
        True if .git exists (a directory, or a file in a linked worktree)
    """
    return (Path(path) / ".git").exists()


def git_init(path: Union[Path, str]) -> None:
    """Initialize a git repository.

    Args:
        path: Directory to initialize

    Raises:
        GitError: If git init fails
    """
    path = Path(path)
    try:
        subprocess.run(
            ["git", "init"],
            cwd=path,
            capture_output=True,
            check=True,
            text=True,
        )
    except subprocess.CalledProcessError as e:
        raise GitError(f"Failed to init git repo: {e.stderr}") from e


def git_clone(url: str, dest: Union[Path, str]) -> None:
    """Clone a git repository.

    Args:
        url: Repository URL
        dest: Destination path

    Raises:
        GitError: If clone fails
    """
    dest = Path(dest)
    try:
        subprocess.run(
            ["git", "clone", url, str(dest)],
            capture_output=True,
            check=True,
            text=True,
        )
    except subprocess.CalledProcessError as e:
        raise GitError(f"Failed to clone repository: {e.stderr}") from e


def git_fetch(path: Union[Path, str]) -> None:
    """Fetch from remote repository.

    Args:
        path: Repository path

    Raises:
        GitError: If fetch fails
    """
    path = Path(path)
    try:
        subprocess.run(
            ["git", "fetch"],
            cwd=path,
            capture_output=True,
            check=True,
            text=True,
        )
    except subprocess.CalledProcessError as e:
        raise GitError(f"Failed to fetch: {e.stderr}") from e


def git_pull(path: Union[Path, str]) -> None:
    """Pull from remote repository.

    Args:
        path: Repository path

    Raises:
        GitError: If pull fails
    """
    path = Path(path)
    try:
        subprocess.run(
            ["git", "pull"],
            cwd=path,
            capture_output=True,
            check=True,
            text=True,
        )
    except subprocess.CalledProcessError as e:
        raise GitError(f"Failed to pull: {e.stderr}") from e


def git_push(path: Union[Path, str]) -> None:
    """Push to remote repository.

    Args:
        path: Repository path

    Raises:
        GitError: If push fails
    """
    path = Path(path)
    try:
        subprocess.run(
            ["git", "push"],
            cwd=path,
            capture_output=True,
            check=True,
            text=True,
        )
    except subprocess.CalledProcessError as e:
        raise GitError(f"Failed to push: {e.stderr}") from e


def git_status(path: Union[Path, str]) -> dict[str, Any]:
    """Get git repository status.

    Args:
        path: Repository path

    Returns:
        Dict with status information:
        - is_clean: bool - True if no uncommitted changes
        - ahead: int - Commits ahead of remote
        - behind: int - Commits behind remote
        - branch: str - Current branch name

    Raises:
        GitError: If status check fails
    """
    path = Path(path)
    try:
        # Get current branch
        branch_result = subprocess.run(
            ["git", "rev-parse", "--abbrev-ref", "HEAD"],
            cwd=path,
            capture_output=True,
            check=True,
            text=True,
        )
        branch = branch_result.stdout.strip()

        # Check if clean
        status_result = subprocess.run(
            ["git", "status", "--porcelain"],
            cwd=path,
            capture_output=True,
            check=True,
            text=True,
        )
        is_clean = len(status_result.stdout.strip()) == 0

        # Get ahead/behind counts
        ahead_result = subprocess.run(
            ["git", "rev-list", "--count", f"{branch}@{{u}}..{branch}"],
            cwd=path,
            capture_output=True,
            text=True,
        )
        ahead = int(ahead_result.stdout.strip()) if ahead_result.returncode == 0 else 0

        behind_result = subprocess.run(
            ["git", "rev-list", "--count", f"{branch}..{branch}@{{u}}"],
            cwd=path,
            capture_output=True,
            text=True,
        )
        behind = int(behind_result.stdout.strip()) if behind_result.returncode == 0 else 0

        return {
            "is_clean": is_clean,
            "ahead": ahead,
            "behind": behind,
            "branch": branch,
        }
    except subprocess.CalledProcessError as e:
        raise GitError(f"Failed to get git status: {e.stderr}") from e


def get_remote_url(path: Union[Path, str]) -> Optional[str]:
    """Get remote URL of a git repository.

    Args:
        path: Repository path

    Returns:
        Remote URL or None if no remote
    """
    path = Path(path)
    try:
        result = subprocess.run(
            ["git", "config", "--get", "remote.origin.url"],
            cwd=path,
            capture_output=True,
            text=True,
        )
        if result.returncode == 0:
            return result.stdout.strip()
    except subprocess.CalledProcessError:
        pass
    return None


def git_lines(path: Union[Path, str], *args: str) -> list[str]:
    """Run a read-only git command and return its non-empty output lines.

    Returns an empty list when the command fails (for example outside a repo).
    """
    result = subprocess.run(
        ["git", *args],
        cwd=str(path),
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        return []
    return [line for line in result.stdout.splitlines() if line]


def git_untrack(path: Union[Path, str], files: list[str]) -> None:
    """Stop tracking files without deleting them from the working tree."""
    for start in range(0, len(files), 200):
        try:
            subprocess.run(
                ["git", "rm", "--cached", "--quiet", "--", *files[start : start + 200]],
                cwd=str(path),
                capture_output=True,
                text=True,
                check=True,
            )
        except subprocess.CalledProcessError as e:
            raise GitError(f"Failed to untrack files: {e.stderr}") from e
