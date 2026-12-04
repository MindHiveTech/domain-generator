# CLAUDE.md - {{ cookiecutter.domain_name }} Knowledge Base

## Identity

This vault covers **{{ cookiecutter.domain_name }}**. {{ cookiecutter.description }}

The LLM acts as research librarian, wiki compiler, content factory, and solutions architect.

## Vault Structure

```
{{ cookiecutter.domain_slug }}/
├── raw/                 # Immutable source material. Never modify.
│   ├── articles/        # Web articles and blog posts
│   ├── papers/          # Research papers and whitepapers
│   ├── repo-snapshots/  # README/arch docs from external repos
│   ├── transcripts/     # Meeting notes, interviews
│   ├── rfps/            # RFPs and client documents
│   ├── datasets/        # Data files (CSV, JSON, etc.)
│   └── assets/          # Images, diagrams, media
│
├── wiki/                # LLM-compiled knowledge. LLM owns entirely.
│   ├── concepts/        # Core concepts and frameworks
│   ├── entities/        # Vendors, tools, frameworks, clients
│   ├── comparisons/     # Side-by-side analyses
│   ├── syntheses/       # Cross-source insights
│   ├── solutions/       # Solution area overviews linking specs & projects
│   └── glossary/        # Term definitions
│
├── content/             # Generated content artifacts
│   ├── blog-drafts/     # Blog post drafts
│   ├── social/          # Social media content
│   ├── presentations/   # Slide decks (Marp format)
│   ├── case-studies/    # Case study documents
│   └── thought-leadership/
│
├── specs/               # Spec-driven development artifacts
│   ├── templates/       # PRD, TDD, ADR templates
│   ├── active/          # Specs currently being drafted
│   ├── approved/        # Specs approved for implementation
│   └── archive/         # Superseded specs
│
├── standards/           # Hierarchical standards documents
│   ├── global/          # Inherited by all projects
│   └── overrides/       # Area-specific overrides
│
├── projects/            # Implementation repositories (.gitignored)
│   ├── CLAUDE.md        # Projects-level agent context
│   └── [groups]/        # Grouped projects
│
└── output/              # Ephemeral: query results, charts, mini-KBs
```

## Conventions

- Every wiki page has YAML frontmatter: title, tags, sources, created, updated, tldr
- Use [[wikilinks]] for all cross-references
- Every claim links back to its source in raw/
- TLDRs at the top of every article
- Separate facts, inferences, and open questions with callouts:
  - `> [!fact]` for sourced claims
  - `> [!inference]` for derived conclusions
  - `> [!open-question]` for unresolved items

## Standards Inheritance

Read standards top-down: STANDARDS.md -> standards/global/ -> applicable overrides.
Projects inherit all standards unless they explicitly override with justification.

## Workflows

### Ingest
1. Read the new source in raw/
2. Discuss key takeaways
3. Write/update summary page in wiki/
4. Update index.md
5. Update all affected entity and concept pages
6. Append entry to log.md

### Query
1. Read index.md to find relevant pages
2. Read those pages
3. Synthesize answer with citations
4. If answer is reusable, file it back into wiki/ or content/

### Lint
1. Find contradictions between pages
2. Flag stale claims superseded by newer sources
3. Identify orphan pages with no inbound links
4. Suggest missing concept pages
5. Check for unsourced claims
6. Verify project references are current

### Content Generation
1. Identify topic from wiki knowledge
2. Pull relevant wiki articles
3. Draft content artifact in content/
4. Cross-reference against source material for accuracy
5. File final version and update log.md

### Spec Generation
1. Pull requirements from wiki (client needs, technical constraints)
2. Apply appropriate template from specs/templates/
3. Draft spec in specs/active/
4. Cross-reference against wiki for technical accuracy
5. Flag open questions and dependencies

## Solutions Development Workflow
1. Research phase: ingest sources, build wiki knowledge
2. Spec phase: draft specs from wiki knowledge
3. Implementation phase: create/update projects, referencing specs
4. Feedback phase: file implementation learnings back to wiki
5. Repeat: new knowledge triggers spec revisions and further implementation

## Domain Commands Reference

```bash
# Domain management
domain init <name>              # Create new domain/vault
domain convert [path]           # Convert existing vault to domain
domain migrate [path]           # Migrate v1 domain to v2 vault
domain validate                 # Validate structure
domain status                   # Show overall status

# Project management
domain add-project <url>        # Add git repo as project
domain add-group <name>         # Create project group
domain discover                 # List all projects
domain sync                     # Sync all projects

# Knowledge management
domain ingest <file>            # Add source to raw/
domain index --rebuild          # Rebuild wiki index
domain log <message>            # Add entry to log.md

# Standards
domain standards show           # Show standards files
domain standards validate       # Validate standards structure
```

## Starting a Session

1. Review this CLAUDE.md for context and conventions
2. Check `domain status` to see overall state
3. If working on a project, `cd` into it and read its CLAUDE.md
4. If ingesting sources, use `domain ingest`
5. If creating content, pull from wiki/ and write to content/
6. Always cross-link related documents
7. Commit progress with conventional commit messages
