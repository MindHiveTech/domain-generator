# CLAUDE.md Template for Domain Vaults

This is the reference template for creating CLAUDE.md files in domain vaults. Replace placeholder values with actual domain information.

---

# CLAUDE.md - [DOMAIN_NAME]

Claude Code instructions for working within the [DOMAIN_NAME] domain.

## Domain Overview

**Domain**: [DOMAIN_NAME]

**Description**: [DESCRIPTION]

This domain serves as the organizational hub for [DOMAIN_NAME] work, including documentation, research, go-to-market materials, and independent project repositories.

## Directory Structure

```
[domain-slug]/
├── docs/                      # Documentation pipeline
│   ├── requirements/          # Requirements documents
│   ├── specs/                 # Specification documents
│   ├── plans/                 # Implementation plans and checklists
│   └── templates/             # Document templates
├── content/                   # Go-to-market and research
│   ├── gtm/                   # GTM strategies, messaging, positioning
│   ├── research/              # Research findings and analysis
│   ├── drafts/                # Draft blog posts, articles, social content
│   └── assets/                # Generated slide decks, PDFs, one-pagers
├── notes/                     # Ideas and references
│   ├── ideas/                 # Dated idea files
│   ├── references/            # Links, bookmarks, annotated resources
│   └── journal/               # Daily/weekly progress logs
├── projects/                  # Independent git repositories
│   ├── project-name-1/
│   ├── project-name-2/
│   └── ...
├── domain.yaml                # Domain configuration file
├── .domain/scripts/           # Domain helper scripts
└── CLAUDE.md                  # This file
```

## Working with Projects

Projects in `projects/` are independent git repositories with their own code, tests, and history.

**Key Principles**:
- Each project has its own `CLAUDE.md` with project-specific instructions
- Projects manage their own git workflow independently
- Never commit project code to the domain repo
- When working on a project, `cd` into the project directory and follow its CLAUDE.md

**Common Project Commands**:
```bash
domain discover          # List all projects in this domain
domain sync             # Sync all projects (pull latest)
domain status           # Show status of all projects
```

When you need to work on a specific project, navigate to it and read its CLAUDE.md first.

## Creating Documents

Use these templates and workflows for creating domain-level documentation:

### Requirements Documents
1. Start from `docs/templates/REQUIREMENTS_TEMPLATE.md`
2. Save completed document to `docs/requirements/`
3. Filename format: `requirement-name.md`
4. Always cross-link related docs using `[[document-name]]`

### Specification Documents
1. Start from `docs/templates/SPEC_TEMPLATE.md`
2. Save completed document to `docs/specs/`
3. Filename format: `spec-name.md`
4. Include links to related requirements and implementation plans

### Implementation Plans
1. Start from `docs/templates/PLAN_TEMPLATE.md`
2. Save completed document to `docs/plans/`
3. Filename format: `plan-name.md`
4. Link to relevant specs and requirements

### Checklists
1. Start from `docs/templates/CHECKLIST_TEMPLATE.md`
2. Save to `docs/plans/`
3. Use for tracking implementation phases
4. Update checklist items as work progresses

## Content Organization

### Research (`content/research/`)
- Original research, analysis, and findings
- Include sources, dates, and key findings
- Organize by topic or research question
- Link to projects that use this research

### Go-to-Market (`content/gtm/`)
- Market positioning and messaging
- Launch strategies and timelines
- Customer segment definitions
- Competitive analysis

### Drafts (`content/drafts/`)
- Blog posts, articles, and social content
- Work-in-progress materials
- Move to published location once finalized
- Include metadata: author, date, status

### Assets (`content/assets/`)
- Generated slide decks and presentations
- PDFs and one-pagers
- Infographics and diagrams
- Video scripts and transcripts

All content should reference related projects using `[[project-name]]` wiki-links.

## Notes and Ideas

### Ideas (`notes/ideas/`)
- One file per idea with date in filename
- Format: `YYYY-MM-DD-idea-title.md`
- Capture raw thoughts, potential directions
- Link to related requirements or research

### References (`notes/references/`)
- Curated links and bookmarks
- Annotated with key insights
- Organized by theme or project
- Include author, date accessed, and summary

### Journal (`notes/journal/`)
- Daily or weekly progress notes
- Format: `YYYY-MM-DD-journal.md`
- Log decisions, blockers, and achievements
- Link to related documents and projects

## Git Conventions

**Domain Repository**:
- Tracks docs, content, notes, and domain configuration
- Does NOT contain project source code
- Commit message format (conventional commits):
  - `docs: description` - Documentation changes
  - `content: description` - Content creation/updates
  - `notes: description` - Notes and ideas
  - `chore: description` - Configuration or housekeeping

**Project Repositories**:
- Each project manages its own git workflow
- Follow project-specific CLAUDE.md for commit conventions
- Do not force-push or rewrite project history from domain level

## Multi-Agent Development with ruflo

When coordinating multi-agent project development, use ruflo for coordinating work:

```bash
npx ruflo@latest hive-mind spawn \
  --auto-scale \
  --monitor \
  --auto-spawn \
  --claude "<command>"
```

**Workflow**:
1. Create an implementation checklist in `docs/plans/`
2. Break work into discrete tasks by phase
3. Spawn agents with specific tasks
4. Monitor progress via checklist
5. Validate each phase before spawning next wave

Always reference the implementation checklist when building and mark items complete as you progress.

## Domain Commands Reference

```bash
# Domain initialization and management
domain init <name>              # Create new domain
domain convert [path]           # Convert existing vault to domain
domain validate                 # Validate domain structure
domain status                   # Show overall domain status

# Project management
domain add-project <url>        # Add git repo as project
domain discover                 # List all projects
domain sync                     # Pull latest for all projects

# Utilities
domain help                     # Show all available commands
```

## Starting a Session

When beginning work in this domain:

1. Review this CLAUDE.md for context and conventions
2. Check `domain status` to see overall state
3. If working on a project, `cd` into it and read its CLAUDE.md
4. If creating documentation, use the templates in `docs/templates/`
5. For content work, follow patterns in `content/`
6. Always cross-link related documents
7. Commit progress to domain repo with conventional commit messages

## Additional Resources

- Domain configuration: See `domain.yaml`
- Helper scripts: Check `.domain/scripts/` for automation
- Project templates: Reference individual project CLAUDE.md files
- Document templates: Located in `docs/templates/`
