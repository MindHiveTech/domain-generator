"""domain add-project command."""

import shutil
from pathlib import Path
from typing import Optional

import click

from domain_generator.core.claude_cascade import generate_project_claude_md
from domain_generator.core.domain import Domain, DomainError
from domain_generator.core.git_ops import (
    GitError,
    get_remote_url,
    git_clone,
    is_git_repo,
)
from domain_generator.core.versioning import is_v2_vault
from domain_generator.templates import get_scaffold_path
from domain_generator.utils.console import error, info, success, warning
from domain_generator.utils.paths import ensure_dir, find_domain_root


@click.command()
@click.argument("url_or_path")
@click.option(
    "--group",
    default=None,
    help="Project group to add to (v2 vaults only)",
)
@click.option(
    "--template",
    "scaffold",
    default=None,
    type=click.Choice(["python", "node", "generic"]),
    help="Scaffold new project from template instead of cloning",
)
@click.option(
    "--external",
    is_flag=True,
    default=False,
    help="Inside a member of a single-repo meta domain: keep this project as a "
    "repository of its own and git-ignore it there",
)
def add_project(
    url_or_path: str, group: Optional[str], scaffold: Optional[str], external: bool
) -> None:
    """Add a project to the domain.

    Supports remote Git URLs, GitHub shorthand (org/repo), local paths,
    and scaffolding new projects.

    \b
    Examples:
        domain add-project https://github.com/org/repo
        domain add-project org/repo                        # GitHub shorthand
        domain add-project /path/to/local/repo
        domain add-project my-app --template python
        domain add-project org/repo --group edge-ai

    In a member of a meta domain with embedded members, everything is tracked
    by the meta repository: a scaffolded project is a plain folder, and
    cloning or linking a repository needs --external.
    """
    try:
        # Find domain root
        domain_path = find_domain_root(".")
        if not domain_path:
            error("Not in a domain directory (domain.yaml not found)")
            raise click.Abort()

        domain = Domain(domain_path)
        is_v2 = is_v2_vault(domain_path)

        # Determine target directory
        if group:
            if not is_v2:
                warning("Project groups require a v2 vault. Ignoring --group.")
                group = None

        projects_dir = domain.path / "projects"
        if group:
            target_dir = projects_dir / group
            if not target_dir.exists():
                error(f"Group does not exist: {group}")
                info(f"Create it first: domain add-group {group}")
                raise click.Abort()
        else:
            target_dir = projects_dir

        from domain_generator.core.meta import embedded_parent

        embedded = embedded_parent(domain.path) is not None
        own_repo = external or not embedded

        # Handle scaffold mode (create new project from template)
        if scaffold:
            if embedded and external:
                _ignore_external(domain.path, target_dir / url_or_path)
            _scaffold_project(url_or_path, target_dir, scaffold, is_v2, group, git=own_repo)
            return

        if not own_repo:
            error(
                "This vault is a member of a single-repo meta domain, so a cloned or linked "
                "repository cannot be tracked here."
            )
            info("Keep it as a separate, git-ignored repository: add --external")
            info("Or start a plain tracked folder: domain add-project <name> --template generic")
            raise click.Abort()

        # Determine if URL, GitHub shorthand, or local path
        resolved = _resolve_source(url_or_path)

        if resolved["type"] == "url":
            if embedded:
                _ignore_external(domain.path, target_dir / _project_name(resolved["url"]))
            _clone_project(resolved["url"], target_dir, is_v2, group)
        elif resolved["type"] == "local":
            if embedded:
                name = Path(resolved["path"]).resolve().name
                _ignore_external(domain.path, target_dir / name)
            _link_project(resolved["path"], target_dir, is_v2, group)
        else:
            error(f"Cannot resolve source: {url_or_path}")
            raise click.Abort()

    except DomainError as e:
        error(f"Domain error: {e}")
        raise click.Abort()
    except click.Abort:
        raise
    except Exception as e:
        error(f"Failed to add project: {e}")
        raise click.Abort()


def _resolve_source(url_or_path: str) -> dict[str, str]:
    """Resolve a source argument into a typed action.

    Handles:
    - Full URLs (http://, https://, git@)
    - GitHub shorthand (org/repo — exactly one slash, no protocol)
    - Local filesystem paths

    Returns:
        Dict with 'type' ("url" or "local") and 'url' or 'path'.
    """
    import re

    # Full URL
    if url_or_path.startswith(("http://", "https://", "git@")):
        return {"type": "url", "url": url_or_path}

    # GitHub shorthand: org/repo (exactly one slash, no path-like prefixes)
    # Must not start with . / ~ or contain multiple slashes
    if re.match(
        r"^[a-zA-Z0-9_-][a-zA-Z0-9_.-]*/[a-zA-Z0-9_.-]+$", url_or_path
    ) and not url_or_path.startswith((".", "/", "~")):
        github_url = f"https://github.com/{url_or_path}.git"
        return {"type": "url", "url": github_url}

    # Local path
    return {"type": "local", "path": url_or_path}


def _project_name(url: str) -> str:
    """Directory name a clone of ``url`` gets."""
    name = url.rstrip("/").split("/")[-1]
    return name[:-4] if name.endswith(".git") else name


def _ignore_external(vault: Path, project_path: Path) -> None:
    """Git-ignore one project in a member vault (no trailing slash: it may be a symlink)."""
    line = "/" + project_path.relative_to(vault).as_posix()
    gitignore = vault / ".gitignore"
    text = gitignore.read_text(encoding="utf-8") if gitignore.exists() else ""
    if line in text.splitlines():
        return
    if "# External projects" not in text:
        text = text.rstrip("\n") + "\n\n# External projects (repositories of their own)\n"
    gitignore.write_text(text.rstrip("\n") + "\n" + line + "\n", encoding="utf-8")
    info(f"Git-ignored {line.lstrip('/')} in {vault.name}/.gitignore")


def _clone_project(
    url: str,
    target_dir: Path,
    is_v2: bool,
    group: Optional[str],
) -> None:
    """Clone a remote repository."""
    info(f"Cloning repository: {url}")

    project_name = _project_name(url)

    project_path = target_dir / project_name

    if project_path.exists():
        error(f"Project already exists: {project_path}")
        raise click.Abort()

    try:
        git_clone(url, project_path)
        info(f"Cloned to {project_path}")
    except GitError as e:
        error(f"Clone failed: {e}")
        raise click.Abort()

    _finalize_project(project_path, project_name, is_v2, group)


def _link_project(
    local_path_str: str,
    target_dir: Path,
    is_v2: bool,
    group: Optional[str],
) -> None:
    """Symlink a local repository."""
    local_path = Path(local_path_str).resolve()

    if not local_path.exists():
        error(f"Path does not exist: {local_path}")
        raise click.Abort()

    if not is_git_repo(local_path):
        error(f"Not a git repository: {local_path}")
        raise click.Abort()

    project_name = local_path.name
    project_path = target_dir / project_name

    if project_path.exists():
        error(f"Project already exists: {project_path}")
        raise click.Abort()

    info(f"Adding project from: {local_path}")
    try:
        project_path.symlink_to(local_path)
        info(f"Symlinked from {local_path}")
    except Exception as e:
        error(f"Failed to create symlink: {e}")
        raise click.Abort()

    _finalize_project(project_path, project_name, is_v2, group)


def _scaffold_project(
    name: str,
    target_dir: Path,
    scaffold_type: str,
    is_v2: bool,
    group: Optional[str],
    git: bool = True,
) -> None:
    """Create a new project from a scaffold template.

    With ``git=False`` the project stays a plain folder (tracked by the
    repository that contains the vault).
    """
    project_path = target_dir / name

    if project_path.exists():
        error(f"Project already exists: {project_path}")
        raise click.Abort()

    info(f"Scaffolding {scaffold_type} project: {name}")

    try:
        scaffold_dir = get_scaffold_path(scaffold_type)
    except FileNotFoundError:
        error(f"Scaffold template not found: {scaffold_type}")
        raise click.Abort()

    try:
        ensure_dir(project_path)

        # Copy scaffold files, rendering template variables
        for item in scaffold_dir.iterdir():
            if item.name.startswith(".") and item.name == ".gitignore":
                # Copy .gitignore
                dest = project_path / item.name
                content = item.read_text()
                dest.write_text(content)
            elif item.name.startswith("."):
                continue
            elif item.is_file():
                content = item.read_text()
                # Simple template variable replacement
                content = content.replace("{{ project_name }}", name)
                content = content.replace(
                    "{{ project_name_underscored }}",
                    name.replace("-", "_"),
                )
                (project_path / item.name).write_text(content)

        # For Python scaffold, create src/ and tests/ directories
        if scaffold_type == "python":
            pkg_name = name.replace("-", "_")
            src_dir = project_path / "src" / pkg_name
            ensure_dir(src_dir)
            (src_dir / "__init__.py").write_text("")
            ensure_dir(project_path / "tests")
            (project_path / "tests" / "__init__.py").write_text("")

        # For Node scaffold, create src/ and tests/ directories
        elif scaffold_type == "node":
            ensure_dir(project_path / "src")
            (project_path / "src" / "index.js").write_text("// Entry point\n")
            ensure_dir(project_path / "tests")

        # Initialize git
        import subprocess

        if git:
            subprocess.run(["git", "init"], cwd=project_path, capture_output=True)
            subprocess.run(["git", "add", "."], cwd=project_path, capture_output=True)
            subprocess.run(
                ["git", "commit", "-m", "Initial scaffold"],
                cwd=project_path,
                capture_output=True,
                env={
                    **__import__("os").environ,
                    "GIT_AUTHOR_NAME": "domain-generator",
                    "GIT_AUTHOR_EMAIL": "noreply@domain-generator",
                    "GIT_COMMITTER_NAME": "domain-generator",
                    "GIT_COMMITTER_EMAIL": "noreply@domain-generator",
                },
            )

        success(f"Scaffolded project: {name} ({scaffold_type})")
        if group:
            info(f"Group: {group}")
        info(f"Path: {project_path}")

    except Exception as e:
        error(f"Scaffolding failed: {e}")
        # Clean up on failure
        if project_path.exists():
            shutil.rmtree(str(project_path), ignore_errors=True)
        raise click.Abort()


def _finalize_project(
    project_path: Path,
    project_name: str,
    is_v2: bool,
    group: Optional[str],
) -> None:
    """Verify project and optionally add CLAUDE.md for v2."""
    if not project_path.exists():
        error("Project directory not created")
        raise click.Abort()

    if not is_git_repo(project_path):
        error("Project is not a valid git repository")
        raise click.Abort()

    # For v2 vaults, add project-level CLAUDE.md if missing
    if is_v2:
        claude_md = project_path / "CLAUDE.md"
        if not claude_md.exists():
            content = generate_project_claude_md(project_name)
            claude_md.write_text(content)
            info("Created project CLAUDE.md")

    remote = get_remote_url(project_path)
    success(f"Added project: {project_name}")
    if group:
        info(f"Group: {group}")
    if remote:
        info(f"Remote: {remote}")
