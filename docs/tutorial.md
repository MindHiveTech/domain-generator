# Tutorial

This guide walks through common Domain Generator workflows from initial setup
to ongoing management.

## Prerequisites

Install Domain Generator:

```bash
pip install domain-generator
```

Or install from source for development:

```bash
git clone https://github.com/MindHiveTech/domain-generator.git
cd domain-generator
pip install -e ".[dev]"
```

## Creating Your First Domain

Use `domain init` to create a new domain with the standard directory structure:

```bash
domain init my-workspace --description "My project workspace" --author "Your Name"
```

The wiki is enabled by default; `--no-wiki` skips it. For installation, repair,
and separate-repository commits, see [Workspace setup](workspace-setup.md).

This creates:

```
my-workspace/
  raw/
  wiki/
    index.md
    log.md
  AGENTS.md
  domain.yaml
  CLAUDE.md
  .gitignore
  docs/
    templates/
  content/
  notes/
  projects/
  .domain/
```

## Converting an Existing Directory

If you have an existing Obsidian vault or directory you want to manage as a
domain:

```bash
cd /path/to/existing-vault
domain convert
```

This adds the required `domain.yaml` and directory structure without
overwriting existing files.

## Adding Projects

Add a remote Git repository:

```bash
domain add-project https://github.com/user/my-project.git
```

Add a local repository:

```bash
domain add-project /path/to/local/project
```

Projects are cloned or linked into the `projects/` directory.

## Discovering Projects

List all projects currently in the domain:

```bash
domain discover
```

This scans `projects/` for Git repositories and displays each project's name,
branch, remote URL, and status.

## Synchronizing Projects

Fetch updates for all projects:

```bash
domain sync
```

Pull changes for all projects:

```bash
domain sync --pull
```

Push local changes for all projects:

```bash
domain sync --push
```

## Checking Domain Status

View a summary of the domain including project counts, document counts, and
project states:

```bash
domain status
```

## Validating Domain Structure

Check that the domain has the required files and directories:

```bash
domain validate
```

This reports any missing directories, missing files, or configuration issues.

## Common Workflows

### Setting Up a Team Workspace

```bash
domain init team-workspace --description "Team projects" --organization "Engineering"
cd team-workspace
domain add-project https://github.com/org/service-api.git
domain add-project https://github.com/org/web-frontend.git
domain add-project https://github.com/org/shared-libs.git
domain status
```

### Daily Sync Routine

```bash
cd my-workspace
domain sync --pull
domain status
```

### Auditing Domain Health

```bash
domain validate
domain discover
domain status
```

### Adding Documentation

Place markdown files in the appropriate directories:

- `docs/` -- Technical documentation and specifications
- `content/` -- Published or draft content
- `notes/` -- Personal or working notes

These directories are tracked by `domain status` which reports file counts for
each section.
