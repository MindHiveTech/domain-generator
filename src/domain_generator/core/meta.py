"""Meta-domain support: a vault that aggregates other, isolated vaults.

A meta domain keeps a registry of member domains (``domains.yaml``) and
generates an ``atlas/`` of portal notes that link into them. Members come in
one of two modes, set once per meta domain:

- ``linked`` (default): members are separate vaults, each its own repository,
  exposed inside ``domains/<slug>/`` through git-ignored symlink mounts.
- ``embedded``: members are real folders inside the meta domain, tracked by
  its repository. Everything lives in one repo.

Links are one-way by contract in both modes: the meta domain may link into
its members, members never link back. ``check_isolation`` enforces that.
"""

import hashlib
import os
import re
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any, Iterator, Optional, Union
from urllib.parse import quote

import yaml

REGISTRY_FILE = "domains.yaml"
DEFAULT_MOUNT_DIR = "domains"
MOUNT_MODES = ("selective", "root", "none")
MEMBER_MODES = ("linked", "embedded")
# Mount value carried by every member of an embedded meta domain (never written).
EMBEDDED = "embedded"

# Top-level entries of a member domain that are never mounted or scanned.
# Dot-entries are always skipped as well.
DEFAULT_EXCLUDES = ("projects", "node_modules", "graphify-out", "_to_delete")

# Runtime state files that are never mounted, whatever their name.
EXCLUDED_SUFFIXES = (".db", ".rvf", ".lock", ".sqlite")

# Directory names skipped at any depth when walking a member domain.
_WALK_SKIP = {"node_modules", "__pycache__", "graphify-out"}

ENTRY_POINTS = (
    "CLAUDE.md",
    "AGENTS.md",
    "README.md",
    "index.md",
    "wiki/index.md",
    "log.md",
    "STANDARDS.md",
)

ATLAS_BEGIN = "<!-- domain-generator:atlas:begin (generated; edits here are overwritten) -->"
ATLAS_END = "<!-- domain-generator:atlas:end -->"

_REGISTRY_HEADER = (
    "# Member domains of this meta domain. Managed by `domain meta`.\n"
    "# Links are one-way: this vault may link into a member, never the reverse.\n"
    "# After editing by hand, run `domain meta sync`.\n"
)


class MetaError(Exception):
    """Raised for invalid meta-domain operations."""


@dataclass
class MemberDomain:
    """One registered member domain."""

    slug: str
    path: str
    name: str = ""
    archetype: str = "unmanaged"
    group: str = ""
    description: str = ""
    mount: str = "selective"
    exclude: list[str] = field(default_factory=list)
    allow_backlinks: list[str] = field(default_factory=list)
    sealed: bool = False

    def resolve(self, root: Path) -> Path:
        """Absolute path of the member domain."""
        return (root / self.path).resolve()

    def excluded(self) -> set[str]:
        """Top-level entry names that are not mounted or scanned."""
        return set(DEFAULT_EXCLUDES) | set(self.exclude)

    def to_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {
            "slug": self.slug,
            "path": self.path,
            "name": self.name,
            "archetype": self.archetype,
            "group": self.group,
            "description": self.description,
        }
        if self.mount != EMBEDDED:
            data["mount"] = self.mount
        if self.exclude:
            data["exclude"] = list(self.exclude)
        if self.allow_backlinks:
            data["allow_backlinks"] = list(self.allow_backlinks)
        if self.sealed:
            data["sealed"] = True
        return data


@dataclass
class Registry:
    """Contents of ``domains.yaml``."""

    mount_dir: str = DEFAULT_MOUNT_DIR
    domains: list[MemberDomain] = field(default_factory=list)
    members: str = "linked"

    @property
    def embedded(self) -> bool:
        """True when members are real folders tracked by the meta repository."""
        return self.members == EMBEDDED

    def get(self, slug: str) -> Optional[MemberDomain]:
        for member in self.domains:
            if member.slug == slug:
                return member
        return None


@dataclass
class Finding:
    """One result of an isolation check."""

    level: str  # "error" or "warning"
    code: str
    domain: str
    location: str
    message: str


# ── Registry ────────────────────────────────────────────────────


def load_registry(root: Union[Path, str]) -> Registry:
    """Load ``domains.yaml`` from a meta domain root (empty if absent)."""
    path = Path(root) / REGISTRY_FILE
    if not path.exists():
        return Registry()
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    if not isinstance(data, dict):
        raise MetaError(f"{REGISTRY_FILE} must be a mapping")
    mode = str(data.get("members") or "linked")
    if mode not in MEMBER_MODES:
        raise MetaError(f"{REGISTRY_FILE}: unknown members mode {mode!r}")
    mount_dir = str(data.get("mount_dir") or DEFAULT_MOUNT_DIR)
    if not valid_members_dir(mount_dir):
        raise MetaError(f"{REGISTRY_FILE}: mount_dir must be a single folder name")
    members = []
    for raw in data.get("domains") or []:
        if not isinstance(raw, dict) or not raw.get("slug") or not raw.get("path"):
            raise MetaError(f"{REGISTRY_FILE}: every domain needs 'slug' and 'path'")
        mount = EMBEDDED if mode == EMBEDDED else str(raw.get("mount", "selective"))
        if mount != EMBEDDED and mount not in MOUNT_MODES:
            raise MetaError(f"{REGISTRY_FILE}: unknown mount mode {mount!r} for {raw['slug']}")
        members.append(
            MemberDomain(
                slug=str(raw["slug"]),
                path=str(raw["path"]),
                name=str(raw.get("name") or raw["slug"]),
                archetype=str(raw.get("archetype") or "unmanaged"),
                group=str(raw.get("group") or ""),
                description=str(raw.get("description") or ""),
                mount=mount,
                exclude=[str(x) for x in raw.get("exclude") or []],
                allow_backlinks=[str(x) for x in raw.get("allow_backlinks") or []],
                sealed=bool(raw.get("sealed", False)),
            )
        )
    return Registry(mount_dir=mount_dir, domains=members, members=mode)


def valid_members_dir(name: str) -> bool:
    """True when ``name`` is a plain, visible, single-level folder name."""
    return bool(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", name))


def embedded_parent(path: Union[Path, str]) -> Optional[Path]:
    """Root of the embedded meta domain that ``path`` is a member of, if any.

    A member sits at ``<meta>/<mount_dir>/<slug>``; anything else returns None.
    """
    path = Path(path).resolve()
    candidate = path.parent.parent
    if candidate == path.parent or not (candidate / REGISTRY_FILE).is_file():
        return None
    try:
        registry = load_registry(candidate)
    except (MetaError, yaml.YAMLError, OSError):
        return None
    if registry.embedded and path.parent == candidate / registry.mount_dir:
        return candidate
    return None


def save_registry(root: Union[Path, str], registry: Registry) -> None:
    """Write ``domains.yaml``."""
    data = {
        "version": 1,
        "mount_dir": registry.mount_dir,
        "members": registry.members,
        "domains": [member.to_dict() for member in registry.domains],
    }
    body = yaml.safe_dump(data, sort_keys=False, allow_unicode=True, width=100)
    (Path(root) / REGISTRY_FILE).write_text(_REGISTRY_HEADER + body, encoding="utf-8")


def slugify(name: str) -> str:
    """Lowercase, hyphenated slug safe for a directory name."""
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return slug or "domain"


def describe_domain(path: Union[Path, str]) -> dict[str, str]:
    """Read name, archetype and description from a directory's domain.yaml.

    Directories without a readable domain.yaml are reported as ``unmanaged``;
    a v1 domain.yaml (no schema_version) is reported as ``legacy``.
    """
    path = Path(path)
    info = {"name": path.name, "archetype": "unmanaged", "description": ""}
    config = path / "domain.yaml"
    if not config.is_file():
        return info
    try:
        data = yaml.safe_load(config.read_text(encoding="utf-8"))
    except (yaml.YAMLError, OSError):
        return info
    if not isinstance(data, dict):
        return info
    info["name"] = str(data.get("name") or path.name)
    info["description"] = str(data.get("description") or "")
    if str(data.get("schema_version", "1")) == "2":
        info["archetype"] = str(data.get("archetype") or "kb")
    else:
        info["archetype"] = "legacy"
    return info


def add_member(
    root: Union[Path, str],
    registry: Registry,
    target: Union[Path, str],
    *,
    slug: Optional[str] = None,
    group: str = "",
    mount: str = "selective",
    exclude: Optional[list[str]] = None,
) -> MemberDomain:
    """Register a directory as a member domain (does not create the mount)."""
    root = Path(root).resolve()
    target_path = Path(target).expanduser()
    if not target_path.is_absolute():
        target_path = Path.cwd() / target_path
    target_path = target_path.resolve()

    if not target_path.is_dir():
        raise MetaError(f"Not a directory: {target_path}")
    if registry.embedded:
        members_root = root / registry.mount_dir
        if target_path.parent != members_root:
            raise MetaError(
                f"Members of this meta domain live in {registry.mount_dir}/. Create one with "
                "`domain meta new <name>`, or copy an existing vault in with "
                "`domain meta add <path> --import`."
            )
        if slug and slug != target_path.name:
            raise MetaError("An embedded member's slug is its folder name; rename the folder")
        if slugify(target_path.name) != target_path.name:
            raise MetaError(
                f"Folder name {target_path.name!r} is not a valid slug "
                f"(try {slugify(target_path.name)!r})"
            )
        mount = EMBEDDED
    else:
        if target_path == root or root in target_path.parents:
            raise MetaError(
                "A member domain cannot live inside a meta domain with linked members "
                "(use `domain init --members embedded` for a single-repo meta domain)"
            )
        if target_path in root.parents:
            raise MetaError("A member domain cannot contain the meta domain")
        if mount not in MOUNT_MODES:
            raise MetaError(f"Unknown mount mode: {mount!r} (expected one of {MOUNT_MODES})")

    slug = slugify(slug or target_path.name)
    if registry.get(slug):
        raise MetaError(f"A domain with slug {slug!r} is already registered")
    for member in registry.domains:
        if member.resolve(root) == target_path:
            raise MetaError(f"{target_path} is already registered as {member.slug!r}")

    described = describe_domain(target_path)
    member = MemberDomain(
        slug=slug,
        path=os.path.relpath(target_path, root),
        name=described["name"],
        archetype=described["archetype"],
        group=group,
        description=described["description"],
        mount=mount,
        exclude=list(exclude or []),
    )
    registry.domains.append(member)
    return member


def refresh_member(root: Union[Path, str], member: MemberDomain) -> None:
    """Re-read name, archetype and description from the member's domain.yaml."""
    target = member.resolve(Path(root))
    if not target.is_dir():
        return
    described = describe_domain(target)
    member.name = described["name"]
    member.archetype = described["archetype"]
    if described["description"]:
        member.description = described["description"]


# ── Mounts ──────────────────────────────────────────────────────


def _mountable_entries(member: MemberDomain, target: Path) -> list[Path]:
    excluded = member.excluded()
    return sorted(
        entry
        for entry in target.iterdir()
        if not entry.name.startswith(".")
        and entry.name not in excluded
        and not entry.name.endswith(EXCLUDED_SUFFIXES)
    )


def _is_managed_mount_dir(path: Path) -> bool:
    """True when a directory holds nothing but symlinks (safe to remove)."""
    return path.is_dir() and not path.is_symlink() and all(c.is_symlink() for c in path.iterdir())


def _remove_mount(mount: Path) -> bool:
    if mount.is_symlink():
        mount.unlink()
        return True
    if _is_managed_mount_dir(mount):
        for child in mount.iterdir():
            child.unlink()
        mount.rmdir()
        return True
    return False


def sync_mounts(root: Union[Path, str], registry: Registry) -> list[str]:
    """Create, refresh and prune symlink mounts so they match the registry.

    Only symlinks are ever created or removed; real files are never touched,
    and nothing is written inside a member domain.

    Returns:
        Human-readable list of the changes made.
    """
    root = Path(root).resolve()
    mount_root = root / registry.mount_dir
    mount_root.mkdir(parents=True, exist_ok=True)
    actions: list[str] = []
    known = {member.slug for member in registry.domains}

    if registry.embedded:
        # Members are real, tracked folders: there is nothing to link or prune.
        for member in registry.domains:
            if not member.resolve(root).is_dir():
                actions.append(f"missing {member.slug}: {member.path} does not exist")
        for child in sorted(mount_root.iterdir()):
            if child.is_dir() and not child.name.startswith(".") and child.name not in known:
                actions.append(
                    f"unregistered folder {registry.mount_dir}/{child.name} "
                    f"(register it with `domain meta add {registry.mount_dir}/{child.name}`)"
                )
        return actions

    for member in registry.domains:
        target = member.resolve(root)
        mount = mount_root / member.slug
        if not target.is_dir():
            actions.append(f"skipped {member.slug}: {target} does not exist")
            continue

        if member.mount == "none":
            if (mount.is_symlink() or mount.exists()) and _remove_mount(mount):
                actions.append(f"unmounted {member.slug}")
            continue

        if member.mount == "root":
            link_target = os.path.relpath(target, mount_root)
            if mount.is_symlink() and os.readlink(mount) == link_target:
                continue
            if mount.is_symlink() or mount.exists():
                if not _remove_mount(mount):
                    raise MetaError(f"{mount} exists and is not a managed mount")
            mount.symlink_to(link_target, target_is_directory=True)
            actions.append(f"mounted {member.slug} -> {link_target}")
            continue

        # selective: a real directory of per-entry symlinks
        if mount.is_symlink():
            mount.unlink()
        mount.mkdir(exist_ok=True)
        wanted = {entry.name: entry for entry in _mountable_entries(member, target)}
        for child in list(mount.iterdir()):
            if not child.is_symlink():
                actions.append(f"left untouched (not a symlink): {child.relative_to(root)}")
                continue
            if child.name not in wanted:
                child.unlink()
                actions.append(f"pruned {member.slug}/{child.name}")
        for name, entry in wanted.items():
            link = mount / name
            link_target = os.path.relpath(entry, mount)
            if link.is_symlink():
                if os.readlink(link) == link_target:
                    continue
                link.unlink()
            elif link.exists():
                continue
            link.symlink_to(link_target, target_is_directory=entry.is_dir())
            actions.append(f"linked {member.slug}/{name}")

    for child in sorted(mount_root.iterdir()):
        if child.name.startswith(".") or child.name == "README.md" or child.name in known:
            continue
        if _remove_mount(child):
            actions.append(f"removed stale mount {child.name}")
    return actions


# ── Walking member content ──────────────────────────────────────


def iter_notes(member: MemberDomain, target: Path) -> Iterator[Path]:
    """Yield the member's own Markdown notes (no projects, tooling or nested repos)."""
    excluded = member.excluded()
    for dirpath, dirnames, filenames in os.walk(target):
        here = Path(dirpath)
        top_level = here == target
        dirnames[:] = sorted(
            d
            for d in dirnames
            if not d.startswith(".")
            and d not in _WALK_SKIP
            and not (top_level and d in excluded)
            and not (here / d / ".git").exists()
        )
        for filename in sorted(filenames):
            if filename.endswith(".md") and not filename.startswith("."):
                yield here / filename


def note_counts(member: MemberDomain, target: Path) -> dict[str, int]:
    """Markdown note counts per top-level entry ('.' for root-level notes)."""
    counts: dict[str, int] = {}
    for note in iter_notes(member, target):
        relative = note.relative_to(target)
        key = relative.parts[0] if len(relative.parts) > 1 else "."
        counts[key] = counts.get(key, 0) + 1
    return counts


# ── Atlas ───────────────────────────────────────────────────────


def obsidian_uri(vault_dir_name: str, file: str = "") -> str:
    """``obsidian://`` URI that opens a file in the member's own vault."""
    uri = f"obsidian://open?vault={quote(vault_dir_name)}"
    if file:
        uri += f"&file={quote(file)}"
    return uri


def _portal_block(root: Path, registry: Registry, member: MemberDomain) -> str:
    target = member.resolve(root)
    lines = [ATLAS_BEGIN, ""]
    if not target.is_dir():
        lines += [f"> [!warning] Not found at `{member.path}`. Run `domain meta status`.", ""]
        lines.append(ATLAS_END)
        return "\n".join(lines)

    mounted = member.mount != "none"
    mount_prefix = f"{registry.mount_dir}/{member.slug}"
    lines += [
        "| | |",
        "|---|---|",
        f"| Archetype | `{member.archetype}` |",
        f"| Group | {member.group or '-'} |",
    ]
    if registry.embedded:
        lines += [f"| Folder | `{mount_prefix}/` (in this repository) |", ""]
    else:
        lines += [
            f"| Location | `{member.path}` |",
            f"| Mount | `{mount_prefix}/` ({member.mount}) |"
            if mounted
            else "| Mount | not mounted |",
            f"| Open in its own vault | [{target.name}]({obsidian_uri(target.name)}) |",
            "",
        ]
    if member.sealed:
        lines += [
            "> [!warning] Sealed domain",
            "> Nothing from this domain is restated outside it. Link to its notes;",
            "> do not quote, summarise or copy their content into this vault.",
            "",
        ]
    lines += [
        "## Entry points",
        "",
    ]
    found = False
    for entry in ENTRY_POINTS:
        if not (target / entry).is_file():
            continue
        found = True
        stem = entry[:-3]
        if mounted:
            lines.append(f"- [[{mount_prefix}/{stem}|{entry}]]")
        else:
            lines.append(f"- [{entry}]({obsidian_uri(target.name, stem)})")
    if not found:
        lines.append("_No standard entry points found._")

    counts = note_counts(member, target)
    lines += ["", "## Layout", "", "| Folder | Notes |", "|---|---|"]
    for name in sorted(counts, key=lambda k: (k == ".", k)):
        label = "(root)" if name == "." else f"`{name}/`"
        lines.append(f"| {label} | {counts[name]} |")
    lines += ["", f"_Generated {date.today().isoformat()} by `domain meta sync`._", "", ATLAS_END]
    return "\n".join(lines)


def _replace_block(existing: str, block: str) -> str:
    start = existing.find(ATLAS_BEGIN)
    end = existing.find(ATLAS_END)
    if start == -1 or end == -1 or end < start:
        return existing.rstrip("\n") + "\n\n" + block + "\n"
    return existing[:start] + block + existing[end + len(ATLAS_END) :]


def build_atlas(root: Union[Path, str], registry: Registry) -> list[Path]:
    """Write one portal note per member plus ``atlas/index.md``.

    Only the generated block between the atlas markers is replaced, so notes
    written around it survive regeneration.

    Returns:
        Paths written.
    """
    root = Path(root).resolve()
    atlas = root / "atlas"
    atlas.mkdir(exist_ok=True)
    today = date.today().isoformat()
    written: list[Path] = []

    for member in registry.domains:
        page = atlas / f"{member.slug}.md"
        block = _portal_block(root, registry, member)
        if page.exists():
            content = _replace_block(page.read_text(encoding="utf-8"), block)
        else:
            tldr = (member.description or f"Portal into the {member.name} domain.").replace(
                '"', "'"
            )
            content = (
                "---\n"
                f'title: "{member.name}"\n'
                "type: domain-portal\n"
                f"domain: {member.slug}\n"
                f"tags: [atlas, domain/{member.slug}]\n"
                f"created: {today}\n"
                f"updated: {today}\n"
                f'tldr: "{tldr}"\n'
                "---\n\n"
                f"# {member.name}\n\n"
                f"{member.description or '_No description in its domain.yaml yet._'}\n\n"
                f"{block}\n\n"
                "## Cross-domain notes\n\n"
                "_What this domain means for the others. Link in; never copy out._\n"
            )
        page.write_text(content, encoding="utf-8")
        written.append(page)

    groups: dict[str, list[MemberDomain]] = {}
    for member in registry.domains:
        groups.setdefault(member.group or "ungrouped", []).append(member)
    lines = [ATLAS_BEGIN, ""]
    for group in sorted(groups):
        lines += [f"## {group}", ""]
        for member in groups[group]:
            summary = f" - {member.description}" if member.description else ""
            lines.append(f"- [[atlas/{member.slug}|{member.name}]] (`{member.archetype}`){summary}")
        lines.append("")
    lines.append(ATLAS_END)
    block = "\n".join(lines)

    index = atlas / "index.md"
    if index.exists():
        content = _replace_block(index.read_text(encoding="utf-8"), block)
    else:
        content = (
            "---\n"
            'title: "Atlas"\n'
            "type: atlas-index\n"
            "tags: [atlas]\n"
            f"created: {today}\n"
            f"updated: {today}\n"
            'tldr: "Map of every member domain, grouped by context area."\n'
            "---\n\n"
            "# Atlas\n\n"
            "One portal per member domain. Each domain is operated in isolation;\n"
            "this vault links into them and they never link back.\n\n"
            f"{block}\n"
        )
    index.write_text(content, encoding="utf-8")
    written.append(index)
    return written


def retire_portal(root: Union[Path, str], slug: str, note: str = "") -> bool:
    """Replace a removed member's generated block with a retirement notice.

    The portal note is kept as a record, but its generated links would point
    into a mount that no longer exists, so they are dropped.

    Returns:
        True when a portal existed and was rewritten.
    """
    page = Path(root) / "atlas" / f"{slug}.md"
    if not page.exists():
        return False
    lines = [
        ATLAS_BEGIN,
        "",
        "> [!warning] No longer a member domain",
        f"> Removed from `domains.yaml` on {date.today().isoformat()}; "
        "it is no longer part of this vault's atlas.",
    ]
    if note:
        lines.append(f"> {note}")
    lines += ["", ATLAS_END]
    page.write_text(
        _replace_block(page.read_text(encoding="utf-8"), "\n".join(lines)), encoding="utf-8"
    )
    return True


# ── Isolation checks ────────────────────────────────────────────

_LINK_RE = re.compile(r"\[\[([^\]|#^]+)")
_MD_LINK_RE = re.compile(r"\]\(([^)\s]+)")


def backlink_patterns(root: Path, meta_name: str = "") -> list[re.Pattern[str]]:
    """Patterns that mean 'this text links to the meta domain'."""
    names = {root.name, quote(root.name)}
    if meta_name:
        names |= {meta_name, quote(meta_name)}
    alternatives = "|".join(re.escape(n) for n in sorted(names))
    return [
        re.compile(re.escape(str(root))),
        re.compile(rf"obsidian://[^\s)\]]*vault=(?:{alternatives})(?:[&\s)\]]|$)"),
        re.compile(rf"\.\./(?:{re.escape(root.name)})/"),
    ]


def _own_notes(root: Path, registry: Registry) -> Iterator[Path]:
    skip_top = {registry.mount_dir, "projects", "output"}
    for dirpath, dirnames, filenames in os.walk(root):
        here = Path(dirpath)
        top_level = here == root
        dirnames[:] = sorted(
            d
            for d in dirnames
            if not d.startswith(".") and d not in _WALK_SKIP and not (top_level and d in skip_top)
        )
        for filename in sorted(filenames):
            if filename.endswith(".md"):
                yield here / filename


def _digest(path: Path) -> str:
    return hashlib.md5(path.read_bytes(), usedforsecurity=False).hexdigest()


def find_nested_repos(target: Union[Path, str]) -> list[Path]:
    """Directories below ``target`` that are git repositories of their own."""
    target = Path(target)
    found: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(target):
        here = Path(dirpath)
        if ".git" in dirnames or ".git" in filenames:
            found.append(here)
            dirnames[:] = []
            continue
        dirnames[:] = sorted(d for d in dirnames if d not in _WALK_SKIP)
    return found


def embedded_candidates(root: Union[Path, str], registry: Registry) -> list[str]:
    """Paths (relative, POSIX) whose git-ignore state matters to an embedded check.

    Member folders must not be ignored; nested repositories must be.
    """
    root = Path(root).resolve()
    paths: list[str] = []
    for member in registry.domains:
        target = member.resolve(root)
        if not target.is_dir():
            continue
        paths.append(target.relative_to(root).as_posix())
        paths += [repo.relative_to(root).as_posix() for repo in find_nested_repos(target)]
    return paths


def import_member(
    root: Union[Path, str], registry: Registry, source: Union[Path, str], slug: Optional[str] = None
) -> tuple[Path, list[str]]:
    """Copy an external vault into an embedded meta domain's members folder.

    The source's own ``.git`` and ``.obsidian`` are left behind, and so is any
    nested repository (it cannot be tracked by the meta repository).

    Returns:
        The new member folder and the nested repositories that were skipped.
    """
    import shutil

    root = Path(root).resolve()
    source = Path(source).expanduser().resolve()
    if not registry.embedded:
        raise MetaError("--import needs a meta domain with embedded members")
    if not source.is_dir():
        raise MetaError(f"Not a directory: {source}")
    if source == root or root in source.parents or source in root.parents:
        raise MetaError("--import copies a vault from outside this meta domain")
    name = slugify(slug or source.name)
    destination = root / registry.mount_dir / name
    if destination.exists():
        raise MetaError(f"{registry.mount_dir}/{name} already exists")

    skipped: list[str] = []

    def ignore(directory: str, names: list[str]) -> set[str]:
        here = Path(directory)
        drop = {n for n in names if n in _WALK_SKIP}
        if here == source:
            drop |= {n for n in names if n in (".git", ".obsidian")}
        for n in names:
            child = here / n
            if n not in drop and child.is_dir() and (child / ".git").exists():
                drop.add(n)
                skipped.append(child.relative_to(source).as_posix())
        return drop

    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(source, destination, symlinks=True, ignore=ignore)
    return destination, sorted(skipped)


def prepare_embedded_member(member_root: Union[Path, str]) -> None:
    """Adapt a freshly scaffolded vault to life inside an embedded meta domain.

    The meta domain is the one Obsidian vault and the one repository, so the
    member loses its own ``.obsidian`` and stops ignoring its ``projects/``.
    """
    import shutil

    member_root = Path(member_root)
    shutil.rmtree(member_root / ".obsidian", ignore_errors=True)
    gitignore = member_root / ".gitignore"
    if not gitignore.is_file():
        return
    drop = {"projects/*/", "!projects/.gitkeep", "!projects/CLAUDE.md"}
    kept = [
        line
        for line in gitignore.read_text(encoding="utf-8").splitlines()
        if line.strip() not in drop and not line.startswith("# Project directories")
    ]
    gitignore.write_text("\n".join(kept).lstrip("\n") + "\n", encoding="utf-8")


def _embedded_escapes(
    text: str, note: Path, target: Path, root: Path, registry: Registry, hub_only: set[str]
) -> Iterator[tuple[int, str, str]]:
    """Yield (line, code, link) for links in a member note that leave the member."""
    prefix = registry.mount_dir + "/"
    own = f"{prefix}{target.name}/"
    for number, line in enumerate(text.splitlines(), start=1):
        links = [m.group(1).strip() for m in _LINK_RE.finditer(line)]
        links += [m.group(1) for m in _MD_LINK_RE.finditer(line) if "://" not in m.group(1)]
        for link in links:
            link = link.split("#", 1)[0]
            if not link or re.search(r"[<>{}*]", link):
                continue
            if link.startswith(prefix):
                if not (link + "/").startswith(own):
                    yield number, "cross-member-link", link
                continue
            if link.startswith("../") or "/../" in link:
                resolved = Path(os.path.normpath(note.parent / link))
                if resolved != target and target not in resolved.parents:
                    yield number, "escapes-member", link
                continue
            if link.split("/", 1)[0] in hub_only and "/" in link:
                yield number, "backlink", link


def check_isolation(
    root: Union[Path, str],
    registry: Registry,
    *,
    meta_name: str = "",
    tracked_files: Optional[list[str]] = None,
    ignored_paths: Optional[set[str]] = None,
) -> list[Finding]:
    """Verify the meta domain's one-way contract.

    Checks that every member exists and is mounted as registered, that no
    member note links back to the meta domain, that no member content is
    tracked by the meta domain's git repository, and that the meta domain's
    own links into members resolve and its notes do not duplicate member notes.

    Args:
        root: Meta domain root.
        registry: Loaded registry.
        meta_name: Display name of the meta vault (for obsidian:// matching).
        tracked_files: Output of ``git ls-files`` for the meta repo, if any.
        ignored_paths: Embedded mode only. Which of ``embedded_candidates`` the
            meta repository ignores; None when it is not a git repository.

    With embedded members the repository rules invert: member folders must be
    trackable, a member must not contain a repository of its own (unless the
    meta repository ignores it), and the one-way contract is checked by path,
    so a member note may not link to the hub or to another member.
    """
    root = Path(root).resolve()
    findings: list[Finding] = []
    patterns = backlink_patterns(root, meta_name)
    mount_prefix = registry.mount_dir + "/"
    member_hashes: dict[str, str] = {}
    embedded = registry.embedded
    hub_only: set[str] = set()
    if embedded:
        hub_only = {
            entry.name
            for entry in root.iterdir()
            if entry.is_dir() and not entry.name.startswith(".")
        } - {registry.mount_dir, "projects", "output"}

    for member in registry.domains:
        target = member.resolve(root)
        if not target.is_dir():
            findings.append(
                Finding("error", "missing-domain", member.slug, member.path, "Directory not found")
            )
            continue

        mount = root / registry.mount_dir / member.slug
        if embedded:
            relative_member = target.relative_to(root).as_posix()
            if ignored_paths is not None and relative_member in ignored_paths:
                findings.append(
                    Finding(
                        "error",
                        "ignored-member",
                        member.slug,
                        relative_member,
                        "Member folder is git-ignored; embedded members are tracked here",
                    )
                )
            for repo in find_nested_repos(target):
                where = repo.relative_to(root).as_posix()
                if ignored_paths is not None and where in ignored_paths:
                    continue
                findings.append(
                    Finding(
                        "error",
                        "nested-repo",
                        member.slug,
                        where,
                        "Repository inside an embedded member; remove its .git to track it "
                        "here, or git-ignore it (`domain add-project --external`)",
                    )
                )
        elif member.mount == "none":
            if mount.exists() or mount.is_symlink():
                findings.append(
                    Finding(
                        "warning",
                        "stale-mount",
                        member.slug,
                        str(mount.relative_to(root)),
                        "Mounted but registered as mount: none; run `domain meta sync`",
                    )
                )
        elif not mount.exists():
            findings.append(
                Finding(
                    "error",
                    "not-mounted",
                    member.slug,
                    str(mount.relative_to(root)),
                    "Mount is missing; run `domain meta sync`",
                )
            )
        elif member.mount == "selective":
            for child in mount.iterdir():
                if child.is_symlink() and not child.exists():
                    findings.append(
                        Finding(
                            "warning",
                            "dangling-link",
                            member.slug,
                            str(child.relative_to(root)),
                            "Target no longer exists; run `domain meta sync`",
                        )
                    )

        allowed = [re.compile(_glob_to_regex(glob)) for glob in member.allow_backlinks]
        for note in iter_notes(member, target):
            relative = note.relative_to(target).as_posix()
            try:
                data = note.read_bytes()
            except OSError:
                continue
            if len(data) > 64:
                member_hashes.setdefault(
                    hashlib.md5(data, usedforsecurity=False).hexdigest(),
                    f"{member.slug}:{relative}",
                )
            if any(rx.fullmatch(relative) for rx in allowed):
                continue
            text = data.decode("utf-8", errors="replace")
            if embedded:
                member_only = hub_only - {e.name for e in target.iterdir() if e.is_dir()}
                for number, code, link in _embedded_escapes(
                    text, note, target, root, registry, member_only
                ):
                    findings.append(
                        Finding(
                            "error",
                            code,
                            member.slug,
                            f"{relative}:{number}",
                            f"Member note links outside its own folder: {link}",
                        )
                    )
            for number, line in enumerate(text.splitlines(), start=1):
                if any(pattern.search(line) for pattern in patterns):
                    findings.append(
                        Finding(
                            "error",
                            "backlink",
                            member.slug,
                            f"{relative}:{number}",
                            "Member note links back to the meta domain",
                        )
                    )

    for tracked in [] if embedded else tracked_files or []:
        if tracked.startswith(mount_prefix) and tracked != mount_prefix + "README.md":
            findings.append(
                Finding(
                    "error",
                    "tracked-member-content",
                    "-",
                    tracked,
                    "Member content is tracked by the meta repository",
                )
            )

    for note in _own_notes(root, registry):
        relative = note.relative_to(root).as_posix()
        try:
            data = note.read_bytes()
        except OSError:
            continue
        duplicate_of = member_hashes.get(hashlib.md5(data, usedforsecurity=False).hexdigest())
        if duplicate_of and len(data) > 64:
            owner = registry.get(duplicate_of.split(":", 1)[0])
            findings.append(
                Finding(
                    "error" if owner is not None and owner.sealed else "warning",
                    "copied-content",
                    duplicate_of.split(":", 1)[0],
                    relative,
                    f"Identical to {duplicate_of}; link to it instead of copying",
                )
            )
        text = data.decode("utf-8", errors="replace")
        targets = [m.group(1).strip() for m in _LINK_RE.finditer(text)]
        targets += [m.group(1) for m in _MD_LINK_RE.finditer(text) if "://" not in m.group(1)]
        for link in targets:
            link = link.split("#", 1)[0]
            if not link.startswith(mount_prefix):
                continue
            slug = link[len(mount_prefix) :].split("/", 1)[0]
            if not slug or re.search(r"[<>{}*]", link):
                continue  # documentation placeholder, not a real link
            member = registry.get(slug)
            if member is None:
                findings.append(
                    Finding(
                        "error",
                        "unknown-domain",
                        slug,
                        relative,
                        f"Link into unregistered domain: {link}",
                    )
                )
                continue
            if not _link_resolves(root / link):
                findings.append(
                    Finding("warning", "broken-link", slug, relative, f"Does not resolve: {link}")
                )
    return findings


def _link_resolves(path: Path) -> bool:
    return path.exists() or path.with_name(path.name + ".md").exists()


def _glob_to_regex(glob: str) -> str:
    out = ""
    i = 0
    while i < len(glob):
        if glob[i : i + 2] == "**":
            out += ".*"
            i += 2
        elif glob[i] == "*":
            out += "[^/]*"
            i += 1
        else:
            out += re.escape(glob[i])
            i += 1
    return out


# ── Area hubs ───────────────────────────────────────────────────


def create_area_hubs(root: Union[Path, str], areas: list[str]) -> list[Path]:
    """Create one hub page per subject area in ``wiki/areas/`` (never overwrites)."""
    root = Path(root)
    hub_dir = root / "wiki" / "areas"
    hub_dir.mkdir(parents=True, exist_ok=True)
    today = date.today().isoformat()
    created: list[Path] = []
    for area in areas:
        title = area.strip()
        if not title:
            continue
        slug = slugify(title)
        page = hub_dir / f"{slug}.md"
        if page.exists():
            continue
        page.write_text(
            "---\n"
            f'title: "{title.title()}"\n'
            "type: area\n"
            f"tags: [area, area/{slug}]\n"
            f"created: {today}\n"
            f"updated: {today}\n"
            f'tldr: "Hub for everything this vault knows about {title}."\n'
            "---\n\n"
            f"# {title.title()}\n\n"
            "## Core concepts\n\n"
            "## Protocols\n\n"
            "## Sources and programs\n\n"
            "## Related domains\n\n"
            "## Open questions\n",
            encoding="utf-8",
        )
        created.append(page)
    return created


def record_areas(root: Union[Path, str], areas: list[str]) -> None:
    """Store the area slugs in domain.yaml's ``areas`` list, keeping the rest of the file."""
    config = Path(root) / "domain.yaml"
    slugs = [slugify(a) for a in areas if a.strip()]
    if not config.exists() or not slugs:
        return
    text = config.read_text(encoding="utf-8")
    rendered = "areas:\n" + "".join(f"  - {slug}\n" for slug in slugs)
    if re.search(r"^areas:\s*\[\]\s*$", text, flags=re.MULTILINE):
        text = re.sub(r"^areas:\s*\[\]\s*\n", rendered, text, count=1, flags=re.MULTILINE)
    elif not re.search(r"^areas:", text, flags=re.MULTILINE):
        text = text.rstrip("\n") + "\n\n" + rendered
    config.write_text(text, encoding="utf-8")
