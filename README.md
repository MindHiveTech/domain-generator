# Domain Generator

Stop losing track of scattered repositories, orphaned docs, and disconnected notes. Domain Generator gives you a single workspace that ties your projects, documentation, and knowledge together -- and keeps them in sync.

## The Problem

Modern development sprawls across dozens of repositories, each with its own docs, its own conventions, and its own context. You end up with:

- **Scattered knowledge** -- decisions live in Slack, docs live in Google Drive, code lives in GitHub
- **Stale documentation** -- READMEs rot because there's no structure encouraging you to maintain them
- **No birds-eye view** -- you can't easily see what's ahead, what's behind, or what's changed across projects
- **Onboarding friction** -- new team members spend days piecing together how things connect

## The Solution

A **domain** is a structured workspace that groups related projects alongside their documentation, plans, research, and notes. Think of it as a mono-repo for context, not code.

```
my-domain/
  raw/                 # Preserved source evidence
  wiki/                # Maintained Markdown knowledge, index, and log
  AGENTS.md            # Wiki maintenance entry point
  domain.yaml          # What this domain is about
  docs/                # Specs, plans, architecture decisions
  content/             # Research, go-to-market, assets
  notes/               # Ideas, journals, references
  projects/            # Your git repositories, all in one place
    api-server/
    web-client/
    shared-lib/
```

Each project stays an independent git repo. The domain wraps them with shared context and gives you tools to manage them as a group.

## What You Can Do

**See everything at once.** One command shows which projects have unpushed commits, which are behind their remote, and how much documentation you actually have.

**Keep projects in sync.** Fetch, pull, or push across every project in the domain with a single command. No more tabbing through terminals.

**Validate your structure.** Catch missing docs, broken conventions, and configuration problems before they become real issues.

**Convert what you already have.** Got an existing Obsidian vault or a directory full of projects? Convert it into a domain without moving anything around.

## Getting Started

### Install

```bash
pip install domain-generator
```

Or install from source:

```bash
git clone https://github.com/MindHiveTech/domain-generator.git
cd domain-generator
pip install -e .
```

### Create Your First Domain

```bash
domain init my-domain --description "Platform services" --author "Your Name"
cd my-domain
```

This creates a Markdown wiki by default, alongside the domain directories, a `.gitignore` configured for independent repositories, and agent instructions. Use `--no-wiki` to skip the wiki scaffold. See [the setup process](docs/workspace-setup.md) for the complete workflow.

### Add Projects

```bash
# Clone from a remote
domain add-project https://github.com/your-org/api-server.git

# Or link a local repo
domain add-project /path/to/existing/repo
```

### See What's Going On

```bash
domain status
```

```
+------------------------------ Domain Info -------------------------------+
| Name:        my-domain                                                   |
| Description: Platform services                                           |
| Valid:       Yes                                                         |
+--------------------------------------------------------------------------+
+----------------------------- Content Stats ------------------------------+
| Documents: 3 files                                                       |
| Projects:  2 repositories                                                |
+--------------------------------------------------------------------------+
 Projects
+-------------+--------+---------+
| Name        | Branch | Status  |
+-------------+--------+---------+
| api-server  | main   | 2 ahead |
| web-client  | main   | clean   |
+-------------+--------+---------+
```

### Sync All Projects

```bash
# Fetch updates from all remotes
domain sync

# Pull everything
domain sync --pull

# Push all projects with unpushed commits
domain sync --push
```

### Validate Your Domain

```bash
domain validate
```

```
              Validation Results
+------------------------------------------+--------+
| Check                                    | Status |
+------------------------------------------+--------+
| Directory: docs                          | OK     |
| Directory: projects                      | OK     |
| File: domain.yaml                        | OK     |
| File: CLAUDE.md                          | OK     |
| File: .gitignore contains 'projects/*/' | OK     |
| Config: domain.yaml valid                | OK     |
+------------------------------------------+--------+
Domain is valid!
```

### Convert an Existing Directory

Already have an Obsidian vault or a directory with projects in it?

```bash
cd /path/to/existing-directory
domain convert
```

This repairs missing domain structure even when `domain.yaml` already exists, without replacing existing files. Wiki setup is enabled by default; use `domain convert --no-wiki` to skip it. This flag does not delete an existing wiki.

## Commands

| Command | What it does |
|---------|-------------|
| `domain init <name>` | Create a new domain workspace |
| `domain convert` | Turn an existing directory into a domain |
| `domain add-project <source>` | Add a git repo (URL or local path) |
| `domain discover` | List all projects and their status |
| `domain sync` | Fetch, pull, or push across all projects |
| `domain status` | Show domain overview and project health |
| `domain validate` | Check structure and configuration |
| `domain meta ...` | Manage the member domains of a meta domain (linked vaults or one repo) |
| `domain audit` | Report layout drift, duplicates, broken links, git hygiene |
| `domain tidy` | Apply the hygiene fixes that are safe to automate |

Every command supports `--help` for full options.

## Working Across Domains

A **meta domain** mounts other domains read-only and links into them, so you
can search, compare and synthesise across all of them while each one stays
isolated in its own repository.

```bash
domain init hub --archetype meta
cd hub
domain meta add ../product-vault --group product
domain meta check        # members never link back; nothing is copied or tracked
```

To keep everything in **one repository** instead, embed the members. Each one
is a folder with the standard vault layout, tracked by the meta domain's repo:

```bash
domain init hub --archetype meta --members embedded --members-dir clients
cd hub
domain meta new acme     # clients/acme/ with raw/, wiki/, content/, specs/, ...
domain meta check        # no nested repos; members never link to each other
```

See [docs/meta-domain.md](docs/meta-domain.md) and, for keeping any vault in
shape, [docs/hygiene.md](docs/hygiene.md).

## Configuration

Domains are configured with a simple `domain.yaml`:

```yaml
name: "My Domain"
description: "Platform services for the core product"
author: "Your Name"
organization: "Your Org"
created: "2026-03-16"
last_updated: "2026-03-16"
```

See [docs/configuration.md](docs/configuration.md) for the full schema.

## Works With

- **Obsidian** -- domains can include `.obsidian/` config for seamless vault integration
- **Git** -- directory guides keep the workspace structure present after cloning
- **Claude Code** -- every domain includes a `CLAUDE.md` tailored for AI-assisted development
- **Any git workflow** -- projects stay as independent repos; the domain layer is additive

## Development

```bash
# Install with dev dependencies
pip install -e ".[dev]"

# Run tests
pytest

# Lint
ruff check src/ tests/

```

## License

MIT -- see [LICENSE](LICENSE) for details.
