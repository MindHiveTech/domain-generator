# Projects - {{ cookiecutter.domain_name }}

## Context

This directory contains implementation projects for {{ cookiecutter.domain_name }}.
Each project is an independent git repository. The vault monorepo ignores this directory.

## Standards

Inherit from vault root STANDARDS.md and standards/global/.
Group-level CLAUDE.md files may add or override standards for their group.
Project-level CLAUDE.md files may override with justification.

## Navigation

- Specs live in: ../specs/
- Wiki context lives in: ../wiki/
- Standards live in: ../standards/
- Feedback log: ../log.md

## Cross-Project Concerns

When working in one project that depends on another:
1. Check the dependent project's CLAUDE.md for its current interface contract
2. Check wiki/entities/ for the canonical description of each project
3. If the interface has changed, update both projects' docs and the wiki

## Feedback Protocol

When working in any project, file feedback to the vault wiki when:
- An architectural decision is made
- A spec assumption proves wrong
- A reusable pattern emerges
- An integration contract changes
- A significant dependency is added/removed

Feedback path: ../wiki/
Log path: ../log.md
