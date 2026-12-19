"""Vault hygiene: audit a domain for drift, and plan the fixes that are safe.

The audit is read-only. ``plan_tidy`` turns a subset of its findings into
actions that cannot disturb an agent working in the vault: nothing is moved,
renamed or deleted from the working tree. Everything else is reported for a
person, or the vault's own agents, to decide.

A vault states what is intentional in ``domain.yaml``::

    hygiene:
      declared: [ops, crm]       # extra top-level entries that belong here
      protected: [raw, crm]      # paths tidy must never touch
      absent: [pipeline]         # archetype directories deliberately not used
      immutable: [raw]           # write-once paths (default for wiki archetypes: raw)
      mirrors: ["research/work/*/final/*"]   # copies that are meant to exist
"""

import fnmatch
import hashlib
import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterator, Optional, Union

import yaml

from domain_generator.core.archetype import load_archetype_for_vault
from domain_generator.core.frontmatter import extract_frontmatter
from domain_generator.core.git_ops import git_lines, is_git_repo
from domain_generator.core.versioning import detect_schema_version
from domain_generator.utils.paths import DOMAIN_DIRS

# Root entries every archetype may have without declaring them.
COMMON_ROOT = {
    "README.md",
    "AGENTS.md",
    "CLAUDE.md",
    "STANDARDS.md",
    "index.md",
    "log.md",
    "domain.yaml",
    "domains.yaml",
    "projects.yaml",
    "LICENSE",
    "CHANGELOG.md",
}

# Tool state that should be ignored, never tracked: (path pattern, .gitignore line).
# Deliberately narrow. Tools also keep real configuration in these directories
# (.claude-flow/config.yaml, .swarm/schema.sql), and that stays tracked. Agent
# memory databases are data, not disposable state: they are reported, not untracked.
JUNK_RULES: tuple[tuple[str, str], ...] = (
    (".playwright-mcp/*", ".playwright-mcp/"),
    (".hive-mind/sessions/*", ".hive-mind/sessions/"),
    (".swarm/backups/*", ".swarm/backups/"),
    (".claude-flow/data/*", ".claude-flow/data/"),
    (".claude-flow/logs/*", ".claude-flow/logs/"),
    (".claude-flow/sessions/*", ".claude-flow/sessions/"),
    (".claude-flow/metrics/*", ".claude-flow/metrics/"),
    (".claude-flow/daemon*", ".claude-flow/daemon*"),
    (".claude-flow/agents.json", ".claude-flow/agents.json"),
    (".claude-flow/hive-mind/state.json", ".claude-flow/hive-mind/state.json"),
    (".smart-env/*", ".smart-env/"),
    (".pytest_cache/*", ".pytest_cache/"),
    ("*/.pytest_cache/*", ".pytest_cache/"),
    (".ruff_cache/*", ".ruff_cache/"),
    (".mypy_cache/*", ".mypy_cache/"),
    ("__pycache__/*", "__pycache__/"),
    ("*/__pycache__/*", "__pycache__/"),
    ("*.pyc", "*.py[cod]"),
    (".DS_Store", ".DS_Store"),
    ("*/.DS_Store", ".DS_Store"),
    ("*.rvf", "*.rvf"),
    ("*.rvf.lock", "*.rvf.lock"),
    ("graphify-out/cache/*", "graphify-out/cache/"),
)
JUNK_PATTERNS = tuple(pattern for pattern, _ in JUNK_RULES)

SENSITIVE_PATTERNS = (
    ".env",
    ".env.*",
    "*/.env",
    "*/.env.*",
    "*.pem",
    "*.key",
    "id_rsa*",
    "*/id_rsa*",
    ".secrets/*",
    "*/settings.local.json",
    "*credentials*.json",
)
SENSITIVE_ALLOW = (".env.example", ".env.sample", ".env.template")

# Root entries written by tools; never part of a layout, never worth declaring.
TOOL_ROOT_DIRS = {"graphify-out", "node_modules"}
TOOL_ROOT_SUFFIXES = (".db", ".rvf", ".lock", ".sqlite")

_SKIP_DIRS = {"node_modules", "__pycache__", "target", "dist", "build"}
_WIKILINK = re.compile(r"!?\[\[([^\]]+?)\]\]")
_FENCE = re.compile(r"^(```|~~~)")


@dataclass
class Finding:
    """One audit result."""

    level: str  # "error" | "warning" | "info"
    code: str
    path: str
    message: str
    fix: str = "review"  # "auto" (tidy can do it) | "review" | "none"


@dataclass
class AuditReport:
    """Everything an audit learned about a vault."""

    root: Path
    archetype: str
    notes: int = 0
    findings: list[Finding] = field(default_factory=list)
    orphans_by_folder: dict[str, tuple[int, int]] = field(default_factory=dict)
    frontmatter_by_folder: dict[str, tuple[int, int]] = field(default_factory=dict)

    def count(self, code: str) -> int:
        return sum(1 for f in self.findings if f.code == code)

    def summary(self) -> dict[str, int]:
        counts: dict[str, int] = {}
        for finding in self.findings:
            counts[finding.code] = counts.get(finding.code, 0) + 1
        return dict(sorted(counts.items()))


@dataclass
class TidyAction:
    """One safe change tidy can make."""

    kind: str  # "mkdir" | "gitignore" | "untrack"
    target: str
    detail: str = ""


@dataclass
class HygieneConfig:
    """The ``hygiene`` block of domain.yaml."""

    declared: list[str] = field(default_factory=list)
    protected: list[str] = field(default_factory=list)
    absent: list[str] = field(default_factory=list)
    immutable: Optional[list[str]] = None
    mirrors: list[str] = field(default_factory=list)


def load_hygiene_config(root: Union[Path, str]) -> HygieneConfig:
    """Read the hygiene block from domain.yaml (empty when absent)."""
    path = Path(root) / "domain.yaml"
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except (OSError, yaml.YAMLError):
        return HygieneConfig()
    block = data.get("hygiene") if isinstance(data, dict) else None
    if not isinstance(block, dict):
        return HygieneConfig()
    return HygieneConfig(
        declared=[str(x).strip("/") for x in block.get("declared") or []],
        protected=[str(x).strip("/") for x in block.get("protected") or []],
        absent=[str(x).strip("/") for x in block.get("absent") or []],
        immutable=(
            [str(x).strip("/") for x in block["immutable"] or []] if "immutable" in block else None
        ),
        mirrors=[str(x) for x in block.get("mirrors") or []],
    )


def expected_layout(root: Path) -> tuple[str, set[str], list[str], list[str]]:
    """Return (archetype name, allowed root entries, required dirs, gitignore patterns)."""
    if not (root / "domain.yaml").exists():
        return "unmanaged", set(), [], []
    if detect_schema_version(root) == "2":
        schema = load_archetype_for_vault(root)
        dirs = list(schema.dirs)
        required = [
            f"{parent}/{child}" for parent, kids in schema.subdirs.items() for child in kids
        ]
        allowed = set(dirs) | set(schema.required_files) | COMMON_ROOT
        if schema.name == "meta":
            allowed |= {"self", "programs"}
        return schema.name, allowed, dirs + required, list(schema.gitignore_patterns)
    dirs = [d for d in DOMAIN_DIRS if not d.startswith(".")]
    allowed = set(dirs) | {"raw", "wiki", "output"} | COMMON_ROOT
    return "legacy", allowed, dirs, ["projects/*/"]


def _members_dir(root: Path, archetype: str) -> set[str]:
    """A meta domain's members folder (its notes belong to the members)."""
    if archetype != "meta":
        return set()
    from domain_generator.core.meta import load_registry

    try:
        return {load_registry(root).mount_dir}
    except Exception:
        return set()


def iter_own_notes(root: Path, skip_top: Optional[set[str]] = None) -> Iterator[Path]:
    """Yield the vault's own notes: no dot-dirs, nested repos, projects or mounts."""
    skip_top = {"projects", "domains", "output"} | (skip_top or set())
    for dirpath, dirnames, filenames in os.walk(root):
        here = Path(dirpath)
        top = here == root
        dirnames[:] = sorted(
            d
            for d in dirnames
            if not d.startswith(".")
            and d not in _SKIP_DIRS
            and d != "graphify-out"
            and not (top and d in skip_top)
            and not (here / d).is_symlink()
            and not (here / d / ".git").exists()
        )
        for name in sorted(filenames):
            if name.endswith(".md") and not name.startswith("."):
                yield here / name


def _links(text: str) -> Iterator[str]:
    """Wikilink targets outside fenced code, without alias, heading or block parts."""
    fenced = False
    for line in text.splitlines():
        if _FENCE.match(line.strip()):
            fenced = not fenced
            continue
        if fenced:
            continue
        for match in _WIKILINK.finditer(re.sub(r"`[^`]*`", "", line)):
            target = match.group(1).split("|", 1)[0].split("#", 1)[0].split("^", 1)[0].strip()
            if target and not re.search(r"[<>{}$\"]|^wikilinks?$|^\.\.\.$", target):
                yield target.rstrip("\\")


def _absolute_references(text: str, root: Path) -> tuple[int, int]:
    """Count absolute paths into this vault and into sibling vaults.

    Both the literal form and the home-relative (~) form are recognised.
    """
    own = peer = 0
    home = str(Path.home())
    parents = {str(root.parent)}
    if str(root.parent).startswith(home):
        parents.add("~" + str(root.parent)[len(home) :])
    for parent in parents:
        for match in re.finditer(re.escape(parent) + r"/([^/\s)\]|\"'`>]+)", text):
            if match.group(1) == root.name:
                own += 1
            else:
                peer += 1
    return own, peer


def _top(relative: str) -> str:
    return relative.split("/", 1)[0] if "/" in relative else "(root)"


def audit(root: Union[Path, str]) -> AuditReport:
    """Audit a vault. Reads only; writes nothing."""
    root = Path(root).resolve()
    archetype, allowed, required_dirs, ignore_patterns = expected_layout(root)
    config = load_hygiene_config(root)
    report = AuditReport(root=root, archetype=archetype)
    add = report.findings.append

    # Layout
    for entry in sorted(root.iterdir()):
        name = entry.name
        if name.startswith("."):
            if name in (".obsidian.bak", ".migration-backup"):
                add(Finding("warning", "stale-backup", name, "Leftover backup inside the vault"))
            continue
        if name in allowed or name in config.declared or archetype == "unmanaged":
            continue
        if name in TOOL_ROOT_DIRS or name.endswith(TOOL_ROOT_SUFFIXES):
            continue
        kind = "directory" if entry.is_dir() else "file"
        add(
            Finding(
                "warning",
                "undeclared-entry",
                name,
                f"Top-level {kind} is not part of the {archetype} layout; "
                "relocate it or list it under hygiene.declared",
            )
        )
    for relative in required_dirs:
        top = relative.split("/", 1)[0]
        if top in config.absent or (root / relative).is_dir():
            continue
        if (root / top).is_dir():
            add(Finding("info", "missing-dir", relative, "Expected directory is missing", "auto"))
        elif relative == top:
            add(
                Finding(
                    "warning",
                    "missing-dir",
                    relative,
                    "Archetype directory is missing; create it or list it under hygiene.absent",
                )
            )
    sibling = root.with_name(root.name + ".bak")
    if sibling.exists():
        add(
            Finding(
                "warning",
                "stale-backup",
                f"../{sibling.name}",
                "Backup copy next to the vault; verify it holds nothing unique, then archive it",
            )
        )

    gitignore = root / ".gitignore"
    ignore_text = gitignore.read_text(encoding="utf-8") if gitignore.exists() else ""
    for pattern in ignore_patterns:
        if pattern not in ignore_text:
            add(
                Finding(
                    "warning",
                    "gitignore-missing",
                    pattern,
                    "Pattern absent from .gitignore",
                    "auto",
                )
            )

    # Notes
    notes: dict[str, Path] = {}
    for note in iter_own_notes(root, _members_dir(root, archetype)):
        notes[note.relative_to(root).as_posix()] = note
    report.notes = len(notes)
    by_stem: dict[str, list[str]] = {}
    for relative in notes:
        by_stem.setdefault(Path(relative).stem.lower(), []).append(relative)
    lower_paths = {relative.lower(): relative for relative in notes}

    def resolve(source: str, target: str) -> Optional[str]:
        target = target.strip("/")
        candidates = [target, target + ".md"]
        base = Path(source).parent
        joined = os.path.normpath((base / target).as_posix())
        candidates += [joined, joined + ".md"]
        for candidate in candidates:
            hit = lower_paths.get(candidate.lower())
            if hit:
                return hit
        if any((root / c).exists() for c in candidates):
            return ""  # a folder, attachment, or file outside the note set
        stem = Path(target).name.lower()
        if stem.endswith(".md"):
            stem = stem[:-3]
        matches = by_stem.get(stem)
        if matches and "/" not in target:
            return matches[0]
        return None

    inbound: dict[str, int] = {relative: 0 for relative in notes}
    hashes: dict[str, list[str]] = {}
    fm_total: dict[str, int] = {}
    fm_have: dict[str, int] = {}
    tiny = 0
    for relative, path in notes.items():
        try:
            data = path.read_bytes()
        except OSError:
            continue
        text = data.decode("utf-8", errors="replace")
        folder = _top(relative)
        fm_total[folder] = fm_total.get(folder, 0) + 1
        if extract_frontmatter(text) is not None:
            fm_have[folder] = fm_have.get(folder, 0) + 1
        if len(data) < 200 and path.name not in ("README.md", "CLAUDE.md"):
            tiny += 1
        if len(data) > 64:
            hashes.setdefault(hashlib.md5(data, usedforsecurity=False).hexdigest(), []).append(
                relative
            )
        own, peer = _absolute_references(text, root)
        if own:
            add(
                Finding(
                    "warning",
                    "absolute-path",
                    relative,
                    f"{own} absolute path(s) into this vault; write them from the vault root "
                    "(wiki/page.md) so they survive a move and can link in Obsidian",
                )
            )
        if peer:
            add(
                Finding(
                    "warning",
                    "absolute-path",
                    relative,
                    f"{peer} absolute path(s) into a sibling vault; write them as "
                    "../<vault>/<path>",
                )
            )
        seen_broken: set[str] = set()
        outside = 0
        for target in _links(text):
            joined = os.path.normpath((Path(relative).parent / target).as_posix())
            if target.startswith(("/", "~")) or (
                target.startswith("..") and joined.startswith("..")
            ):
                outside += 1
                continue
            resolved = resolve(relative, target)
            if resolved is None:
                if target not in seen_broken:
                    seen_broken.add(target)
                    add(
                        Finding(
                            "warning", "broken-link", relative, f"[[{target}]] does not resolve"
                        )
                    )
            elif resolved and resolved != relative:
                inbound[resolved] += 1
        if outside:
            add(
                Finding(
                    "warning",
                    "link-outside-vault",
                    relative,
                    f"{outside} wikilink(s) point outside the vault; Obsidian cannot resolve "
                    "them. Cite a sibling vault as plain text (../<vault>/<path>), not a link",
                )
            )

    for group in hashes.values():
        group = [g for g in group if not any(fnmatch.fnmatch(g, m) for m in config.mirrors)]
        if len(group) > 1:
            add(
                Finding(
                    "warning",
                    "duplicate-note",
                    group[0],
                    "Identical content also at: " + ", ".join(group[1:]),
                )
            )
    if tiny:
        add(Finding("info", "near-empty", "-", f"{tiny} note(s) under 200 bytes", "none"))

    for relative, count in inbound.items():
        folder = _top(relative)
        total, orphaned = report.orphans_by_folder.get(folder, (0, 0))
        report.orphans_by_folder[folder] = (total + 1, orphaned + (1 if count == 0 else 0))
    for folder, total in fm_total.items():
        report.frontmatter_by_folder[folder] = (total, fm_have.get(folder, 0))

    # Git
    if is_git_repo(root) and (root / ".git").exists():
        tracked = _ls_files(root)
        junk = [f for f in tracked if any(fnmatch.fnmatch(f, p) for p in JUNK_PATTERNS)]
        if junk:
            families: dict[str, int] = {}
            for f in junk:
                key = _family(f)
                families[key] = families.get(key, 0) + 1
            for key, count in sorted(families.items()):
                add(
                    Finding(
                        "warning",
                        "tracked-junk",
                        key,
                        f"{count} tracked tool-state file(s); untrack and ignore",
                        "auto",
                    )
                )
        ignored = _ls_files(root, "-ci", "--exclude-standard")
        ignored = [f for f in ignored if f not in junk]
        if ignored:
            families = {}
            for f in ignored:
                key = "/".join(f.split("/")[:2]) if "/" in f else f
                families[key] = families.get(key, 0) + 1
            for key, count in sorted(families.items(), key=lambda kv: -kv[1])[:15]:
                add(
                    Finding(
                        "warning",
                        "tracked-but-ignored",
                        key,
                        f"{count} file(s) tracked although .gitignore excludes them",
                    )
                )
        for f in tracked:
            name = f.rsplit("/", 1)[-1]
            if name in SENSITIVE_ALLOW:
                continue
            if any(fnmatch.fnmatch(f, p) or fnmatch.fnmatch(name, p) for p in SENSITIVE_PATTERNS):
                add(
                    Finding(
                        "error", "tracked-sensitive", f, "Looks like a secret or per-machine file"
                    )
                )
        immutable = config.immutable
        if immutable is None:
            immutable = ["raw"] if (root / "raw").is_dir() else []
        for zone in immutable:
            changed = sorted(
                set(
                    git_lines(
                        root,
                        "-c",
                        "core.quotepath=off",
                        "log",
                        "--diff-filter=MD",
                        "--name-only",
                        "--format=",
                        "--",
                        zone,
                    )
                )
            )
            if changed:
                sample = ", ".join(c.strip('"') for c in changed[:3])
                add(
                    Finding(
                        "warning",
                        "immutable-changed",
                        zone,
                        f"{len(changed)} file(s) were modified or deleted after being added "
                        f"(e.g. {sample}); a correction should be a new file beside the original",
                    )
                )
            pending = [
                line[3:]
                for line in git_lines(root, "status", "--porcelain", "--", zone)
                if line[:2].strip() and "?" not in line[:2] and "A" not in line[:2]
            ]
            if pending:
                add(
                    Finding(
                        "error",
                        "immutable-changed",
                        zone,
                        f"{len(pending)} uncommitted modification(s) or deletion(s) in a "
                        "write-once path",
                    )
                )
        status = git_lines(root, "status", "--porcelain", "--branch")
        if status:
            head = status[0]
            match = re.search(r"\[(.+?)\]", head)
            if match:
                add(Finding("warning", "git-drift", "-", f"Branch is {match.group(1)}", "none"))
            if len(status) > 1:
                add(
                    Finding(
                        "info", "git-dirty", "-", f"{len(status) - 1} uncommitted change(s)", "none"
                    )
                )
        if git_lines(root, "stash", "list"):
            add(Finding("info", "git-stash", "-", "There are stashed changes", "none"))
    return report


def _family(path: str) -> str:
    """Group a file under its directory, two levels deep at most."""
    parts = path.split("/")
    return "/".join(parts[:2]) if len(parts) > 2 else parts[0]


def _ls_files(root: Path, *args: str) -> list[str]:
    """Tracked paths, unquoted even when they contain spaces or non-ASCII."""
    lines = git_lines(root, "-c", "core.quotepath=off", "ls-files", *args)
    return [line.strip('"') for line in lines]


def plan_tidy(report: AuditReport) -> list[TidyAction]:
    """Turn the audit's auto-fixable findings into concrete, non-destructive actions."""
    root = report.root
    config = load_hygiene_config(root)

    def protected(path: str) -> bool:
        return any(path == p or path.startswith(p + "/") for p in config.protected)

    actions: list[TidyAction] = []
    for finding in report.findings:
        if finding.fix != "auto" or protected(finding.path):
            continue
        if finding.code == "missing-dir":
            actions.append(TidyAction("mkdir", finding.path, "create with .gitkeep"))
        elif finding.code == "gitignore-missing":
            actions.append(TidyAction("gitignore", finding.path, "append to .gitignore"))

    if is_git_repo(root) and (root / ".git").exists():
        tracked = _ls_files(root)
        junk = [
            f
            for f in tracked
            if any(fnmatch.fnmatch(f, p) for p in JUNK_PATTERNS) and not protected(f)
        ]
        if junk:
            gitignore = root / ".gitignore"
            text = gitignore.read_text(encoding="utf-8") if gitignore.exists() else ""
            present = {line.strip() for line in text.splitlines()}
            wanted: list[str] = []
            for pattern, line in JUNK_RULES:
                if line in present or line in wanted:
                    continue
                if any(fnmatch.fnmatch(f, pattern) for f in junk):
                    wanted.append(line)
            for line in wanted:
                actions.append(TidyAction("gitignore", line, "append to .gitignore"))
            for f in junk:
                actions.append(TidyAction("untrack", f, "git rm --cached (file stays on disk)"))
    return actions


def apply_tidy(root: Union[Path, str], actions: list[TidyAction]) -> dict[str, int]:
    """Carry out tidy actions. Never moves or deletes working-tree files."""
    from domain_generator.core.git_ops import git_untrack

    root = Path(root).resolve()
    done = {"mkdir": 0, "gitignore": 0, "untrack": 0}
    lines = [a.target for a in actions if a.kind == "gitignore"]
    if lines:
        gitignore = root / ".gitignore"
        text = gitignore.read_text(encoding="utf-8") if gitignore.exists() else ""
        addition = "\n# Added by domain tidy\n" + "\n".join(lines) + "\n"
        gitignore.write_text(text.rstrip("\n") + "\n" + addition if text else addition.lstrip("\n"))
        done["gitignore"] = len(lines)
    for action in actions:
        if action.kind == "mkdir":
            target = root / action.target
            target.mkdir(parents=True, exist_ok=True)
            keep = target / ".gitkeep"
            if not any(target.iterdir()):
                keep.touch()
            done["mkdir"] += 1
    untrack = [a.target for a in actions if a.kind == "untrack"]
    if untrack:
        git_untrack(root, untrack)
        done["untrack"] = len(untrack)
    return done


def adopt_layout(root: Union[Path, str], report: AuditReport) -> list[str]:
    """Record today's undeclared top-level entries under hygiene.declared.

    Appends a ``hygiene`` block to domain.yaml (or extends an existing one by
    rewriting just that block), leaving the rest of the file byte-for-byte.
    """
    root = Path(root).resolve()
    names = sorted({f.path for f in report.findings if f.code == "undeclared-entry"})
    missing = sorted(
        {f.path for f in report.findings if f.code == "missing-dir" and f.fix != "auto"}
    )
    if not names and not missing:
        return []
    config = load_hygiene_config(root)
    block: dict[str, Any] = {"hygiene": {}}
    declared = sorted(set(config.declared) | set(names))
    if declared:
        block["hygiene"]["declared"] = declared
    absent = sorted(set(config.absent) | set(missing))
    if absent:
        block["hygiene"]["absent"] = absent
    if config.protected:
        block["hygiene"]["protected"] = config.protected
    if config.immutable is not None:
        block["hygiene"]["immutable"] = config.immutable
    if config.mirrors:
        block["hygiene"]["mirrors"] = config.mirrors
    rendered = (
        "# declared: top-level entries that are intentional although the archetype does\n"
        "# not define them. absent: archetype directories deliberately not used.\n"
        "# `domain audit` reports anything not covered here.\n"
        + yaml.safe_dump(block, sort_keys=False, allow_unicode=True)
    )
    path = root / "domain.yaml"
    text = path.read_text(encoding="utf-8")
    pattern = re.compile(r"(?:^#[^\n]*\n)*^hygiene:\n(?:^[ \t]+[^\n]*\n?|^\s*\n)*", re.MULTILINE)
    if re.search(r"^hygiene:", text, flags=re.MULTILINE):
        text = pattern.sub(rendered, text, count=1)
    else:
        text = text.rstrip("\n") + "\n\n" + rendered
    path.write_text(text, encoding="utf-8")
    return names + missing
