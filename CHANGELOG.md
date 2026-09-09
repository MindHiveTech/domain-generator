# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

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
