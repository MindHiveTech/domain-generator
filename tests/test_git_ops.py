"""Tests for core/git_ops.py."""

import subprocess
from pathlib import Path

import pytest

from domain_generator.core.git_ops import (
    GitError,
    get_remote_url,
    git_clone,
    git_fetch,
    git_init,
    git_pull,
    git_push,
    git_status,
    is_git_repo,
)


def _init_git_repo(path: Path) -> None:
    """Initialize a git repo with an initial commit."""
    git_init(path)
    (path / "README.md").write_text("# Test\n")
    subprocess.run(["git", "config", "user.email", "test@test.local"], cwd=path, check=True)
    subprocess.run(["git", "config", "user.name", "Test User"], cwd=path, check=True)
    subprocess.run(["git", "add", "."], cwd=path, check=True)
    subprocess.run(["git", "commit", "-m", "Initial commit"], cwd=path, check=True)


def test_is_git_repo_true(tmp_git_repo: Path) -> None:
    """Test is_git_repo returns True for a git repo."""
    assert is_git_repo(tmp_git_repo) is True


def test_is_git_repo_false(tmp_path: Path) -> None:
    """Test is_git_repo returns False for non-repo."""
    assert is_git_repo(tmp_path) is False


def test_is_git_repo_string_path(tmp_git_repo: Path) -> None:
    """Test is_git_repo accepts string path."""
    assert is_git_repo(str(tmp_git_repo)) is True


def test_git_init(tmp_path: Path) -> None:
    """Test git_init creates a git repo."""
    repo_path = tmp_path / "new_repo"
    repo_path.mkdir()
    git_init(repo_path)
    assert (repo_path / ".git").is_dir()


def test_git_init_string_path(tmp_path: Path) -> None:
    """Test git_init with string path."""
    repo_path = tmp_path / "new_repo"
    repo_path.mkdir()
    git_init(str(repo_path))
    assert (repo_path / ".git").is_dir()


def test_git_init_nonexistent_dir(tmp_path: Path) -> None:
    """Test git_init raises error for nonexistent directory."""
    with pytest.raises((GitError, FileNotFoundError)):
        git_init(tmp_path / "nonexistent")


def test_git_clone(tmp_path: Path) -> None:
    """Test git_clone clones a local repo."""
    # Create a source repo
    source = tmp_path / "source"
    source.mkdir()
    _init_git_repo(source)

    # Clone it
    dest = tmp_path / "cloned"
    git_clone(str(source), dest)

    assert dest.exists()
    assert is_git_repo(dest)
    assert (dest / "README.md").exists()


def test_git_clone_invalid_url(tmp_path: Path) -> None:
    """Test git_clone raises error for invalid URL."""
    dest = tmp_path / "cloned"
    with pytest.raises(GitError, match="Failed to clone"):
        git_clone("https://invalid.example.com/nonexistent.git", dest)


def test_git_status_clean(tmp_git_repo: Path) -> None:
    """Test git_status on clean repo."""
    status = git_status(tmp_git_repo)
    assert status["is_clean"] is True
    assert status["ahead"] == 0
    assert status["behind"] == 0
    assert isinstance(status["branch"], str)
    assert len(status["branch"]) > 0


def test_git_status_dirty(tmp_git_repo: Path) -> None:
    """Test git_status on dirty repo."""
    (tmp_git_repo / "new_file.txt").write_text("new content")
    status = git_status(tmp_git_repo)
    assert status["is_clean"] is False


def test_git_status_after_staged(tmp_git_repo: Path) -> None:
    """Test git_status after staging a file."""
    (tmp_git_repo / "staged.txt").write_text("staged content")
    subprocess.run(["git", "add", "staged.txt"], cwd=tmp_git_repo, check=True)
    status = git_status(tmp_git_repo)
    assert status["is_clean"] is False


def test_git_status_string_path(tmp_git_repo: Path) -> None:
    """Test git_status with string path."""
    status = git_status(str(tmp_git_repo))
    assert "is_clean" in status
    assert "branch" in status


def test_git_status_nonexistent(tmp_path: Path) -> None:
    """Test git_status raises error for nonexistent directory."""
    with pytest.raises((GitError, FileNotFoundError)):
        git_status(tmp_path / "nonexistent")


def test_get_remote_url_no_remote(tmp_git_repo: Path) -> None:
    """Test get_remote_url returns None for repo without remote."""
    result = get_remote_url(tmp_git_repo)
    assert result is None


def test_get_remote_url_with_remote(tmp_path: Path) -> None:
    """Test get_remote_url returns URL for repo with remote."""
    # Create a "remote" repo
    remote_repo = tmp_path / "remote"
    remote_repo.mkdir()
    _init_git_repo(remote_repo)

    # Clone it (sets up origin remote)
    cloned = tmp_path / "cloned"
    git_clone(str(remote_repo), cloned)

    url = get_remote_url(cloned)
    assert url is not None
    assert "remote" in url


def test_get_remote_url_string_path(tmp_git_repo: Path) -> None:
    """Test get_remote_url with string path."""
    result = get_remote_url(str(tmp_git_repo))
    assert result is None


def test_git_fetch_no_remote(tmp_git_repo: Path) -> None:
    """Test git_fetch succeeds even without a remote (no-op)."""
    # git fetch with no remote configured does not error
    git_fetch(tmp_git_repo)


def test_git_fetch_with_remote(tmp_path: Path) -> None:
    """Test git_fetch with a valid remote."""
    # Create remote and clone
    remote_repo = tmp_path / "remote"
    remote_repo.mkdir()
    _init_git_repo(remote_repo)

    cloned = tmp_path / "cloned"
    git_clone(str(remote_repo), cloned)

    # Fetch should succeed
    git_fetch(cloned)


def test_git_pull_no_remote(tmp_git_repo: Path) -> None:
    """Test git_pull raises error when no remote."""
    with pytest.raises(GitError, match="Failed to pull"):
        git_pull(tmp_git_repo)


def test_git_pull_with_remote(tmp_path: Path) -> None:
    """Test git_pull with a valid remote."""
    remote_repo = tmp_path / "remote"
    remote_repo.mkdir()
    _init_git_repo(remote_repo)

    cloned = tmp_path / "cloned"
    git_clone(str(remote_repo), cloned)
    subprocess.run(["git", "config", "user.email", "test@test.local"], cwd=cloned, check=True)
    subprocess.run(["git", "config", "user.name", "Test User"], cwd=cloned, check=True)

    # Pull should succeed (nothing new to pull)
    git_pull(cloned)


def test_git_push_no_remote(tmp_git_repo: Path) -> None:
    """Test git_push raises error when no remote."""
    with pytest.raises(GitError, match="Failed to push"):
        git_push(tmp_git_repo)


def test_git_push_with_remote(tmp_path: Path) -> None:
    """Test git_push with a valid remote."""
    # Create a bare remote to push to
    remote_repo = tmp_path / "remote.git"
    remote_repo.mkdir()
    subprocess.run(["git", "init", "--bare"], cwd=remote_repo, check=True)

    # Create a local repo and add remote
    local_repo = tmp_path / "local"
    local_repo.mkdir()
    _init_git_repo(local_repo)
    subprocess.run(
        ["git", "remote", "add", "origin", str(remote_repo)],
        cwd=local_repo,
        check=True,
    )

    # Get the current branch name and set upstream
    branch_result = subprocess.run(
        ["git", "rev-parse", "--abbrev-ref", "HEAD"],
        cwd=local_repo,
        capture_output=True,
        text=True,
        check=True,
    )
    branch = branch_result.stdout.strip()
    subprocess.run(
        ["git", "push", "-u", "origin", branch],
        cwd=local_repo,
        check=True,
    )

    # Now git_push (without -u) should succeed
    # Make a new commit so there is something to push
    (local_repo / "file2.txt").write_text("new file")
    subprocess.run(["git", "add", "."], cwd=local_repo, check=True)
    subprocess.run(["git", "commit", "-m", "second"], cwd=local_repo, check=True)
    git_push(local_repo)


def test_git_status_branch_name(tmp_path: Path) -> None:
    """Test git_status returns correct branch name."""
    repo = tmp_path / "repo"
    repo.mkdir()
    _init_git_repo(repo)

    # Create and checkout a new branch
    subprocess.run(["git", "checkout", "-b", "feature-branch"], cwd=repo, check=True)

    status = git_status(repo)
    assert status["branch"] == "feature-branch"


def test_git_error_is_exception() -> None:
    """Test GitError is an Exception."""
    err = GitError("test error")
    assert isinstance(err, Exception)
    assert str(err) == "test error"
