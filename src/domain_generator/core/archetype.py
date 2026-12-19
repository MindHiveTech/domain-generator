"""Vault archetype system — schemas, registry, and built-in archetypes."""

from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Union

import yaml


@dataclass(frozen=True)
class ArchetypeSchema:
    """Structural blueprint for a vault archetype.

    Defines the directories, files, capabilities, and configuration
    that characterize a specific type of vault.
    """

    # Identity
    name: str
    display_name: str
    description: str

    # Directory structure
    dirs: tuple[str, ...]
    subdirs: dict[str, tuple[str, ...]] = field(default_factory=dict)
    required_files: tuple[str, ...] = field(default_factory=tuple)
    gitignore_patterns: tuple[str, ...] = field(default_factory=tuple)

    # Capability flags (gate which commands are available)
    has_standards: bool = False
    has_wiki: bool = False
    has_ingest: bool = False
    has_specs: bool = False
    has_log: bool = True
    has_index: bool = False
    has_pipeline: bool = False

    # Ingest config (only when has_ingest=True)
    ingest_dir: str = ""
    ingest_valid_types: tuple[str, ...] = field(default_factory=tuple)
    ingest_extension_map: dict[str, str] = field(default_factory=dict)

    # Index config (only when has_index=True)
    index_scan_dir: str = ""
    index_file: str = "index.md"

    # Status metrics: (label, dir_path, glob_pattern)
    # dir_path can be "a;b" to sum across multiple directories
    status_metrics: tuple[tuple[str, str, str], ...] = field(default_factory=tuple)

    # Log categories (only when has_log=True)
    log_categories: tuple[str, ...] = field(default_factory=tuple)

    # Standards config (only when has_standards=True)
    standards_root_file: str = "STANDARDS.md"
    standards_global_dir: str = "standards/global"
    standards_overrides_dir: str = "standards/overrides"
    standards_skeleton: dict[str, str] = field(default_factory=dict)


# ── Built-in Archetypes ─────────────────────────────────────────


KB_SCHEMA = ArchetypeSchema(
    name="kb",
    display_name="Knowledge Base",
    description="LLM knowledge base with raw sources, wiki, content, specs, and standards",
    dirs=("raw", "wiki", "content", "specs", "standards", "projects", "output"),
    subdirs={
        "raw": (
            "articles",
            "papers",
            "repo-snapshots",
            "transcripts",
            "rfps",
            "datasets",
            "assets",
        ),
        "wiki": ("concepts", "entities", "comparisons", "syntheses", "solutions", "glossary"),
        "content": ("blog-drafts", "social", "presentations", "case-studies", "thought-leadership"),
        "specs": ("templates", "active", "approved", "archive"),
        "standards": ("global", "overrides"),
        "output": ("reports", "charts", "mini-kbs"),
    },
    required_files=("domain.yaml", "CLAUDE.md", "STANDARDS.md", "index.md", "log.md", ".gitignore"),
    gitignore_patterns=("projects/*/", "output/"),
    has_standards=True,
    has_wiki=True,
    has_ingest=True,
    has_specs=True,
    has_log=True,
    has_index=True,
    ingest_dir="raw",
    ingest_valid_types=(
        "articles",
        "papers",
        "repo-snapshots",
        "transcripts",
        "rfps",
        "datasets",
        "assets",
    ),
    ingest_extension_map={
        ".md": "articles",
        ".txt": "articles",
        ".html": "articles",
        ".pdf": "papers",
        ".tex": "papers",
        ".csv": "datasets",
        ".json": "datasets",
        ".jsonl": "datasets",
        ".tsv": "datasets",
        ".xml": "datasets",
        ".yaml": "datasets",
        ".yml": "datasets",
        ".png": "assets",
        ".jpg": "assets",
        ".jpeg": "assets",
        ".gif": "assets",
        ".svg": "assets",
        ".webp": "assets",
        ".mp3": "assets",
        ".mp4": "assets",
        ".wav": "assets",
    },
    index_scan_dir="wiki",
    index_file="index.md",
    status_metrics=(
        ("Raw sources", "raw", "*.md"),
        ("Wiki pages", "wiki", "*.md"),
        ("Content", "content", "*"),
        ("Specs", "specs/active;specs/approved", "*.md"),
        ("Standards", "standards/global", "*.md"),
    ),
    log_categories=("ingest", "query", "feedback", "content", "spec", "maintenance"),
    standards_root_file="STANDARDS.md",
    standards_global_dir="standards/global",
    standards_overrides_dir="standards/overrides",
    standards_skeleton={
        "cicd.md": (
            "# CI/CD Standards\n\n"
            "Default CI/CD pipeline patterns for all projects.\n\n"
            "## Pipeline Pattern\n\n"
            "_Define your CI/CD platform (e.g., GitHub Actions, GitLab CI)._\n\n"
            "## Required Stages\n\n"
            "- Lint\n- Test (unit + integration)\n- Build\n"
            "- Deploy (staging) -- automatic on merge to main\n"
            "- Deploy (production) -- manual approval gate\n\n"
            "## Branch Strategy\n\n"
            "_Define branching strategy (e.g., trunk-based, GitHub Flow)._\n\n"
            "## Deployment Targets\n\n"
            "_List default deployment environments._\n"
        ),
        "testing.md": (
            "# Testing Standards\n\n"
            "Testing requirements for all projects.\n\n"
            "## Coverage Requirements\n\n"
            "- Minimum coverage target: _define %_\n"
            "- Critical paths must have 100% coverage\n\n"
            "## Testing Frameworks\n\n"
            "_List approved frameworks per language (e.g., pytest for Python, Jest for JS)._\n\n"
            "## Test Types\n\n"
            "### Unit Tests\n_Requirements and patterns._\n\n"
            "### Integration Tests\n_Requirements and patterns._\n\n"
            "### End-to-End Tests\n_When required and how to run._\n"
        ),
        "linting.md": (
            "# Linting & Formatting Standards\n\n"
            "Code style rules for all projects.\n\n"
            "## Python\n\n"
            "- Formatter: _e.g., Ruff_\n- Linter: _e.g., Ruff_\n"
            "- Line length: _e.g., 100_\n\n"
            "## JavaScript / TypeScript\n\n"
            "- Formatter: _e.g., Prettier_\n- Linter: _e.g., ESLint_\n\n"
            "## Markdown\n\n"
            "- Linter: _e.g., markdownlint_\n"
        ),
        "platforms.md": (
            "# Platform Standards\n\n"
            "Approved platforms and infrastructure.\n\n"
            "## Compute\n\n"
            "_List approved compute platforms (e.g., AWS Lambda, Cloudflare Workers)._\n\n"
            "## Data Storage\n\n"
            "_List approved databases and storage services._\n\n"
            "## Authentication\n\n"
            "_List approved auth providers and patterns._\n\n"
            "## Monitoring\n\n"
            "_List approved observability tools._\n"
        ),
        "security.md": (
            "# Security Standards\n\n"
            "Security baseline for all projects.\n\n"
            "## Dependency Scanning\n\n"
            "_Requirements for vulnerability scanning (e.g., Dependabot, Snyk)._\n\n"
            "## Secret Detection\n\n"
            "_Requirements for detecting secrets in code and commits._\n\n"
            "## Authentication & Authorization\n\n"
            "_Security requirements for auth implementations._\n\n"
            "## Data Handling\n\n"
            "_Requirements for encryption, PII handling, data retention._\n"
        ),
        "documentation.md": (
            "# Documentation Standards\n\n"
            "How projects must document themselves.\n\n"
            "## Required Files\n\n"
            "Every project must have:\n"
            "- `CLAUDE.md` -- Agent context with architecture, state, feedback protocol\n"
            "- `README.md` -- Human-readable project overview\n\n"
            "## CLAUDE.md Requirements\n\n"
            "Must include: purpose, spec references, architecture, current state,\n"
            "standards overrides (with justification), feedback protocol.\n\n"
            "## Code Documentation\n\n"
            "_Requirements for inline docs, docstrings, type hints._\n"
        ),
    },
)


CRM_SCHEMA = ArchetypeSchema(
    name="crm",
    display_name="CRM",
    description="Sales CRM with pipeline stages, contacts, interactions, and playbooks",
    dirs=("pipeline", "contacts", "interactions", "playbooks", "reports", "templates", "projects"),
    subdirs={
        "pipeline": ("prospecting", "qualification", "proposal", "negotiation", "closed"),
        "contacts": ("companies", "people"),
    },
    required_files=("domain.yaml", "CLAUDE.md", "log.md", ".gitignore"),
    gitignore_patterns=("projects/*/",),
    has_standards=False,
    has_wiki=False,
    has_ingest=False,
    has_specs=False,
    has_log=True,
    has_index=False,
    has_pipeline=True,
    status_metrics=(
        ("Pipeline deals", "pipeline", "*.md"),
        ("Companies", "contacts/companies", "*.md"),
        ("People", "contacts/people", "*.md"),
        ("Interactions", "interactions", "*.md"),
        ("Playbooks", "playbooks", "*.md"),
        ("Reports", "reports", "*.md"),
        ("Templates", "templates", "*.md"),
    ),
    log_categories=(
        "deal",
        "meeting",
        "call",
        "email",
        "note",
        "proposal",
        "contact",
        "task",
        "maintenance",
    ),
)


META_SCHEMA = ArchetypeSchema(
    name="meta",
    display_name="Meta Domain",
    description=(
        "Aggregating vault that mounts other isolated domains, links into them one-way, "
        "and keeps its own wiki for cross-domain synthesis"
    ),
    dirs=("domains", "atlas", "raw", "wiki", "syntheses", "projects", "output", "inbox"),
    subdirs={
        "raw": ("articles", "papers", "transcripts", "programs", "datasets", "assets"),
        "wiki": ("areas", "concepts", "entities", "protocols", "comparisons", "glossary"),
        "syntheses": ("cross-domain", "reviews"),
        "output": ("reports",),
    },
    required_files=(
        "domain.yaml",
        "domains.yaml",
        "CLAUDE.md",
        "AGENTS.md",
        "index.md",
        "log.md",
        ".gitignore",
    ),
    # A mount is a symlink, which git treats as a file: "domains/*/" would not ignore it.
    gitignore_patterns=("projects/*/", "domains/*", "output/"),
    has_standards=False,
    has_wiki=True,
    has_ingest=True,
    has_specs=False,
    has_log=True,
    has_index=True,
    ingest_dir="raw",
    ingest_valid_types=("articles", "papers", "transcripts", "programs", "datasets", "assets"),
    ingest_extension_map={
        ".md": "articles",
        ".txt": "articles",
        ".html": "articles",
        ".pdf": "papers",
        ".tex": "papers",
        ".csv": "datasets",
        ".json": "datasets",
        ".jsonl": "datasets",
        ".tsv": "datasets",
        ".yaml": "datasets",
        ".yml": "datasets",
        ".png": "assets",
        ".jpg": "assets",
        ".jpeg": "assets",
        ".gif": "assets",
        ".svg": "assets",
        ".webp": "assets",
        ".mp3": "assets",
        ".mp4": "assets",
        ".wav": "assets",
    },
    index_scan_dir="wiki",
    index_file="index.md",
    status_metrics=(
        ("Domain portals", "atlas", "*.md"),
        ("Raw sources", "raw", "*.md"),
        ("Wiki pages", "wiki", "*.md"),
        ("Syntheses", "syntheses", "*.md"),
        ("Inbox", "inbox", "*.md"),
    ),
    log_categories=("ingest", "query", "synthesis", "review", "domain", "maintenance"),
)


# ── Registry ────────────────────────────────────────────────────


_REGISTRY: dict[str, ArchetypeSchema] = {}


def register_archetype(schema: ArchetypeSchema) -> None:
    """Register an archetype schema in the global registry."""
    _REGISTRY[schema.name] = schema


def get_archetype(name: str) -> ArchetypeSchema:
    """Get an archetype schema by name.

    Args:
        name: Archetype name (e.g., "kb", "crm").

    Returns:
        ArchetypeSchema for the given name.

    Raises:
        KeyError: If archetype is not registered.
    """
    if name not in _REGISTRY:
        raise KeyError(f"Unknown archetype: {name!r}. Known: {sorted(_REGISTRY.keys())}")
    return _REGISTRY[name]


def list_archetypes() -> list[ArchetypeSchema]:
    """List all registered archetypes."""
    return list(_REGISTRY.values())


def get_default_archetype() -> ArchetypeSchema:
    """Get the default archetype (kb)."""
    return _REGISTRY["kb"]


def load_archetype_for_vault(vault_path: Union[Path, str]) -> ArchetypeSchema:
    """Load the archetype schema for an existing vault.

    Reads the `archetype` field from domain.yaml. Defaults to "kb"
    if the field is absent or the file cannot be read.

    The schema is adjusted to the vault's place in a meta domain: a meta
    domain's members folder follows its registry (name and whether it is
    git-ignored), and a member embedded in a meta domain does not ignore its
    `projects/`, because the meta repository tracks them.

    Args:
        vault_path: Path to the vault root directory.

    Returns:
        ArchetypeSchema for the vault.
    """
    config_path = Path(vault_path) / "domain.yaml"
    if not config_path.exists():
        return get_default_archetype()
    try:
        with open(config_path) as f:
            data = yaml.safe_load(f)
        archetype_name = data.get("archetype", "kb") if data and isinstance(data, dict) else "kb"
        schema = get_archetype(archetype_name)
    except Exception:
        return get_default_archetype()
    try:
        return _schema_in_context(schema, Path(vault_path))
    except Exception:
        return schema


def _schema_in_context(schema: ArchetypeSchema, vault_path: Path) -> ArchetypeSchema:
    """Adjust a schema for a meta domain's registry or an embedded member."""
    from domain_generator.core.meta import DEFAULT_MOUNT_DIR, embedded_parent, load_registry

    if schema.name == "meta":
        registry = load_registry(vault_path)
        if registry.mount_dir == DEFAULT_MOUNT_DIR and not registry.embedded:
            return schema
        dirs = tuple(registry.mount_dir if d == DEFAULT_MOUNT_DIR else d for d in schema.dirs)
        patterns = tuple(
            f"{registry.mount_dir}/*" if p == f"{DEFAULT_MOUNT_DIR}/*" else p
            for p in schema.gitignore_patterns
            if not (registry.embedded and p == f"{DEFAULT_MOUNT_DIR}/*")
        )
        return replace(schema, dirs=dirs, gitignore_patterns=patterns)
    if embedded_parent(vault_path) is not None:
        patterns = tuple(p for p in schema.gitignore_patterns if p != "projects/*/")
        return replace(schema, gitignore_patterns=patterns)
    return schema


# Auto-register built-in archetypes
register_archetype(KB_SCHEMA)
register_archetype(CRM_SCHEMA)
register_archetype(META_SCHEMA)
