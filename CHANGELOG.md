# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.4.0] - 2026-12-18

### Added

- Single-repo meta domains. `domain init --archetype meta --members embedded`
  keeps every member as a real folder inside the meta domain, tracked by its
  one repository, instead of mounting separate vaults. `linked` (the previous
  behaviour) stays the default. See "Single-repo meta domains" in
  `docs/meta-domain.md`.
- `domain init --members-dir NAME` names the folder that holds the members
  (default `domains`), in either mode, e.g. `--members-dir clients`.
- `domain meta new <name>` creates a member in place with the standard `kb` or
  `crm` layout and no repository of its own.
- `domain meta add <path> --import` copies an outside vault into an embedded
  meta domain, leaving its `.git`, `.obsidian` and nested repositories behind.
- `domain add-project --external` keeps one project as a separate, git-ignored
  repository inside an embedded member.
- `domain meta check` findings for embedded members: `nested-repo`,
  `ignored-member`, `cross-member-link` and `escapes-member`.

### Changed

- `domains.yaml` records `members: linked | embedded`. A registry without the
  key is read as `linked`, so existing meta domains are unaffected.
- Inside an embedded member, `domain add-project --template` creates a plain
  tracked folder, and cloning or linking a repository requires `--external`.
- `domain validate` and `domain audit` follow the registry's members folder
  name instead of assuming `domains/`.

## [0.3.0] - 2026-12-04

### Added

- `meta` archetype: a vault that aggregates other, isolated vaults through
  git-ignored symlink mounts and a generated atlas. See `docs/meta-domain.md`.
- `domain meta add | remove | sync | status | check` to manage members and
  enforce the one-way link contract.
- `domain audit` and `domain tidy` for vault hygiene, with a `hygiene` block
  in `domain.yaml` (`declared`, `absent`, `protected`). See `docs/hygiene.md`.
- `hygiene.immutable` and `hygiene.mirrors`; `sealed` members in a meta domain.
- `domain init --into-existing`, and for the meta archetype `--personal`,
  `--area` and `--mount`.
- v2 archetype system (`kb`, `crm`), bundled cookiecutter templates,
  `migrate`, `lint`, `ingest`, `index`, `log`, `standards`, `spec`, `pipeline`,
  `move-deal`, `add-group`, `move-project` and `import-all` commands.

### Changed

- `domain convert` is additive for every format: it repairs v2 vaults and v1
  domains in place and converts unmanaged directories to v2.
- `domain validate` honours `hygiene.absent`, and reports a missing CLAUDE.md
  inside a project or project group as advisory instead of failing.

## [0.2.0]

### Added

- Default Markdown wiki scaffold for init and convert, with `--no-wiki` opt-out.
- Workspace setup guide and regression tests for Git clone portability.

### Fixed

- Conversion repairs incomplete domains that already contain domain.yaml.
- Directory guides and a runtime placeholder retain required folders in Git.
- Repeated setup preserves source files, instructions, wiki pages, and logs.

## [0.1.0] - 2024-01-01

### Added

- `domain init` command to create new domain workspaces with standard directory structure
- `domain convert` command to convert existing directories into domain workspaces
- `domain discover` command to scan and list all projects in a domain
- `domain add-project` command to add Git repositories (remote URL or local path) to a domain
- `domain sync` command to synchronize all projects (fetch, pull, push)
- `domain status` command to display domain metadata, project states, and file counts
- `domain validate` command to check domain structure and configuration integrity
- Domain configuration via `domain.yaml` with name, description, author, organization, and date fields
- Cookiecutter template support for domain initialization
- Rich-based terminal output with tables, panels, and styled text
- Git integration for cloning, fetching, pulling, pushing, and status checks
- Project discovery engine that scans `projects/` for Git repositories
- Configuration validation with detailed error reporting
- Path utilities for domain root detection and directory management
