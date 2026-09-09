# Domain Generator: Process Overview

## Implementation status

For the tested CLI setup, follow [Workspace setup](workspace-setup.md).
`init` and `convert` use the built-in Python scaffold, enable a wiki by default,
and preserve existing files during conversion. Cookiecutter execution, generated
CI workflows, and publishing integrations described below are design context,
not functionality implemented by the current setup commands.


## Table of Contents

1. [Introduction](#introduction)
2. [Core Concepts](#core-concepts)
3. [System Architecture](#system-architecture)
4. [Directory Structure](#directory-structure)
5. [Key Design Principles](#key-design-principles)
6. [Domain Initialization](#domain-initialization)
7. [Converting Existing Vaults](#converting-existing-vaults)
8. [Project Management](#project-management)
9. [Documentation Pipeline](#documentation-pipeline)
10. [Content Creation Workflow](#content-creation-workflow)
11. [Project Operations](#project-operations)
12. [CI/CD and Deployment](#cicd-and-deployment)
13. [Cross-Domain Operations](#cross-domain-operations)
14. [Tools and Integration](#tools-and-integration)

---

## Introduction

The Domain Generator is a system for organizing complex technical projects, documentation, and content within a unified, semantically-rich environment. It combines the power of Obsidian as a knowledge management backbone with Git-based project isolation, enabling teams to manage requirements, specifications, implementation plans, content, and code all within a single coherent structure.

This document provides a comprehensive overview of how the Domain Generator system works, the workflows it enables, and the best practices for using it effectively. It is intended for technical teams, project managers, and content creators who need to coordinate across multiple projects, documentation requirements, and deliverables.

---

## Core Concepts

### What is a Domain?

A domain is a self-contained organizational unit that brings together all aspects of a product, initiative, or business area:

- **Projects**: Independent Git repositories containing source code and development artifacts. Projects are managed using Claude Code and the `ruvnet/ruflo` tooling, enabling LLM-assisted development workflows.
- **Documentation**: Structured requirements, specifications, and implementation plans that define what will be built and how it will be built.
- **Content**: Go-to-market materials, research documents, blog posts, presentations, and other assets that communicate the value and details of the domain.
- **Notes**: Unstructured and semi-structured knowledge capture including ideas, references, links, and journals.

### Why Domains?

Traditional approaches isolate these concerns: code lives in repositories, documentation in wikis, content in content management systems, and notes in scattered personal tools. This fragmentation creates:

- Broken links between specifications and implementations
- Duplicated information across multiple systems
- Context switching costs for teams
- Difficulty in discovering related work
- Challenges in maintaining consistency

Domains solve this by treating the entire organizational unit as a single, interconnected system where every component is discoverable, linkable, and versionable.

---

## System Architecture

The Domain Generator consists of two primary repositories that work together:

### MindHiveTech/domain-generator (CLI Tool)

The command-line tool that orchestrates domain operations. It provides commands for:

- Initializing new domains from templates
- Converting existing Obsidian vaults to domain structure
- Discovering projects within a domain
- Running batch operations across projects
- Managing domain configuration
- Validating domain integrity

### MindHiveTech/domain-generator-cookiecutter (Template)

A Python cookiecutter template that defines the canonical domain structure. When `domain init` or `domain convert` is executed, this template is instantiated with domain-specific parameters, creating:

- Directory structure with predefined folders
- Obsidian configuration files
- GitHub Actions workflow templates
- CLAUDE.md instructions for LLM integration
- Example documents and templates for specifications, plans, and requirements

The cookiecutter approach ensures consistency across all domains while remaining flexible enough to accommodate domain-specific customization.

---

## Directory Structure

Every domain follows a consistent, predictable structure:

```
my-domain/
├── .obsidian/              # Obsidian vault configuration
├── .github/
│   └── workflows/          # Domain-level GitHub Actions
├── CLAUDE.md               # Claude Code instructions for this domain
├── README.md               # Domain overview and quick start
├── .gitignore              # Ignores projects/*/ for git isolation
├── domain.yaml             # Domain metadata and configuration
├── docs/
│   ├── process/            # Process documentation and runbooks
│   ├── specs/              # Application and design specifications
│   ├── plans/              # Implementation and project plans
│   ├── requirements/       # Requirements documents
│   └── templates/          # Reusable document templates
├── content/
│   ├── research/           # Market research and competitive analysis
│   ├── gtm/                # Go-to-market strategies and collateral
│   ├── assets/             # Generated rich assets (decks, PDFs)
│   └── drafts/             # Blog posts, articles, social content
├── notes/
│   ├── ideas/              # Idea capture and brainstorming
│   ├── references/         # Links, bookmarks, and reference materials
│   └── journal/            # Daily/weekly notes and logs
├── projects/               # Project directories (auto-discovered)
│   └── .gitkeep
└── .domain/                # Internal tooling and automation
    ├── hooks/              # Git hooks and automation scripts
    └── scripts/            # Helper scripts (sync, discover, etc.)
```

### Directory Responsibilities

**docs/**: Contains all formal documentation including requirements that drive development, specifications that detail what will be built, and plans that outline the implementation approach. Templates guide LLM-assisted document creation.

**content/**: Holds marketing and communication materials. Research documents capture market analysis, GTM materials guide go-to-market strategy, assets contain polished deliverables, and drafts hold working versions of blog posts and articles.

**notes/**: Captures thinking and discovery. Ideas folder holds brainstormed concepts, references point to external sources, and journal maintains daily/weekly reflections.

**projects/**: Contains Git repositories as subdirectories. Each project manages its own Git history independently; the domain's `.gitignore` excludes `projects/*/` to prevent nesting issues.

**.domain/**: Internal tooling configuration including custom Git hooks and helper scripts for operations like batch syncing or project discovery.

---

## Key Design Principles

### Convention over Configuration

Projects are discovered automatically by scanning the `projects/` directory for `.git` subdirectories. There is no centralized registry to maintain. This reduces operational overhead and makes adding projects as simple as cloning or creating a repository within `projects/`.

### Git Isolation

Each project maintains its own Git repository within the `projects/` directory. The domain repository's `.gitignore` file excludes `projects/*/`, allowing each project's Git history to remain independent. This prevents Git nesting issues and allows projects to have their own branching, commit, and release strategies.

### Obsidian-Native Design

The domain is fundamentally an Obsidian vault. The `.obsidian/` configuration directory is included in the domain repository, enabling all Obsidian features including wiki-links, backlinks, graph view, and plugins. This allows documentation, content, and notes to be interconnected using Obsidian's linking syntax, creating a semantic web of knowledge.

### LLM-First Workflows

The `CLAUDE.md` file in every domain provides context and instructions specifically for Claude Code and LLM-assisted workflows. Templates in `docs/templates/` guide the creation of specifications, plans, and requirements using LLM assistance while maintaining quality and consistency.

### Domain-Level CI/CD via GitHub Actions

Workflow files in `.github/workflows/` provide domain-level continuous integration and continuous deployment. These handle tasks like documentation linting, link validation, and asset generation. Project-level CI/CD remains within each individual project repository.

### Markdown-First Content

All content, documentation, and notes are stored as Markdown files. This ensures portability, enables version control, and allows for rich text with embedded assets. Markdown's ubiquity in technical workflows makes it the ideal format for LLM-assisted content creation.

---

## Domain Initialization

Creating a new domain is accomplished through the `domain init` command, which instantiates the cookiecutter template:

```bash
domain init my-domain --description "Platform for managing distributed teams"
```

This command:

1. Creates a new directory with the domain name
2. Instantiates the cookiecutter template with the provided parameters
3. Initializes the directory as a Git repository
4. Creates initial Obsidian configuration
5. Sets up GitHub Actions workflow templates
6. Generates the CLAUDE.md file with LLM instructions
7. Creates example documents and templates

The resulting domain is ready for immediate use. Teams can begin adding projects, creating documentation, and capturing content without additional setup.

### Domain Configuration

The `domain.yaml` file stores metadata about the domain:

```yaml
name: my-domain
description: Platform for managing distributed teams
created: 2026-03-01
owner: team@company.com
topics:
  - collaboration
  - distributed-teams
  - productivity
```

This file enables domain discovery across a portfolio of domains and provides metadata for automation and reporting.

---

## Converting Existing Vaults

Many teams already have Obsidian vaults containing valuable documentation and notes. The `domain convert` command transforms an existing vault into a domain-structured repository:

```bash
domain convert /path/to/existing/vault --target-domain converted-domain
```

The conversion process:

1. Analyzes the existing vault structure
2. Creates a new domain directory with the standard structure
3. Migrates existing documents into appropriate directories based on content analysis or manual mapping
4. Preserves all wiki-links and ensures they continue to work
5. Initializes the domain as a Git repository
6. Sets up .gitignore, CLAUDE.md, and configuration files
7. Creates a mapping document for reference

This approach allows teams to adopt the domain structure incrementally, preserving existing work while gaining the benefits of standardized organization and project integration.

---

## Project Management

### Adding Projects to a Domain

Projects are added by cloning or creating Git repositories within the `projects/` directory:

```bash
cd my-domain/projects
git clone https://github.com/organization/my-project.git
# or
mkdir new-project && cd new-project && git init
```

The domain's `.gitignore` automatically excludes `projects/*/`, allowing each project to maintain its own Git history independently.

### Project Discovery

The domain-generator tool scans `projects/` to discover all repositories:

```bash
domain projects list
```

This returns all discovered projects, their git status, and metadata. Project discovery happens automatically and requires no manual registry.

### Project Configuration

Each project can include a `project.yaml` file at its root specifying metadata:

```yaml
name: my-project
description: Core platform service
language: python
templates:
  - api-service
related_docs:
  - /docs/specs/api-design.md
  - /docs/plans/development.md
```

This allows projects to reference related documentation within the domain and declare their type and purpose.

---

## Documentation Pipeline

The documentation system provides a structured pipeline from discovery through implementation planning:

### Requirements Documents

Requirements capture the business need and success criteria:

```
docs/requirements/user-authentication.md
```

Requirements use the `docs/templates/requirement-template.md` as a starting point and should answer:

- What problem are we solving?
- Who are the users?
- What are the acceptance criteria?
- What constraints exist?
- What are the dependencies?

LLM-assisted workflows can help expand initial requirement sketches into comprehensive documents.

### Specifications

Specifications detail the technical approach and design:

```
docs/specs/authentication-service.md
```

Specifications expand on requirements with:

- Architecture and component design
- API contracts and data models
- Integration points
- Security and performance considerations
- Testing strategy
- Alternatives considered

The `docs/templates/spec-template.md` provides structure and guidance. LLM assistance can help draft specifications based on requirements and technical discussions.

### Implementation Plans

Plans translate specifications into actionable work:

```
docs/plans/authentication-service-development.md
```

Plans outline:

- Development phases and milestones
- Task breakdown with effort estimates
- Dependencies and risk assessment
- Resource allocation
- Testing and deployment strategy
- Success metrics

Templates guide plan creation, and LLMs can assist in breaking down specifications into concrete tasks.

### Cross-Linking

Documents link to each other using wiki-link syntax:

```markdown
## Implements
- [[authentication-service]]

## Related
- [[user-authentication]] (requirement)
- [[api-design]] (spec)
```

This creates a traceable path from business need through design to implementation, with all artifacts discoverable through Obsidian's graph view and backlinks.

---

## Content Creation Workflow

Content creation follows a structured progression from research through publication:

### Research Phase

Conduct and capture research in `content/research/`:

```
content/research/market-analysis.md
content/research/competitive-landscape.md
content/research/user-interviews.md
```

Research documents should include sources, data points, and findings relevant to the domain's strategy.

### Go-to-Market Strategy

Document GTM approach in `content/gtm/`:

```
content/gtm/positioning.md
content/gtm/pricing-strategy.md
content/gtm/launch-plan.md
```

GTM documents translate research into action, defining how the domain will reach its market.

### Asset Generation

Polished deliverables go in `content/assets/`:

```
content/assets/product-deck.pptx
content/assets/one-pager.pdf
content/assets/website-copy.md
```

Assets can be generated from research and GTM documents using LLM assistance or design tools.

### Drafting and Publishing

Working content lives in `content/drafts/`:

```
content/drafts/blog-launch-announcement.md
content/drafts/feature-announcement.md
content/drafts/social-media-campaign.md
```

Content moves through review and refinement before being promoted to published assets or published directly.

### LLM-Assisted Content

The domain-generator system is designed to support LLM-assisted content creation. Claude Code can be directed to:

- Expand research notes into comprehensive analysis
- Draft specifications based on requirements
- Generate implementation plans from specifications
- Create marketing content from research and GTM strategy
- Maintain and update documentation as projects evolve

The `CLAUDE.md` file in each domain provides the context and instructions needed for effective LLM collaboration.

---

## Project Operations

### Batch Project Operations

The domain-generator CLI provides commands for batch operations across all projects:

```bash
# Sync all projects (pull latest changes)
domain projects sync

# Check status of all projects
domain projects status

# Run command in all projects
domain projects exec "npm test"
```

These commands simplify routine operations and provide a unified view of project state across the domain.

### Discovering Projects Programmatically

External tools can discover projects by:

1. Reading `domain.yaml` to identify the domain
2. Scanning `projects/` for `.git` subdirectories
3. Reading optional `project.yaml` in each project root
4. Querying git metadata (branches, remotes, latest commit)

This enables domain-aware tooling and dashboards that surface project information without maintaining a separate registry.

---

## CI/CD and Deployment

### Domain-Level Workflows

GitHub Actions workflows in `.github/workflows/` handle domain-level automation:

- **docs-lint.yml**: Validates Markdown syntax and structure
- **links-check.yml**: Validates internal wiki-links and external URLs
- **asset-generation.yml**: Generates PDFs or other assets from Markdown
- **vault-backup.yml**: Backs up the Obsidian vault regularly

These workflows ensure consistency and catch documentation issues early.

### Project-Level CI/CD

Each project manages its own CI/CD within its repository. The domain structure allows projects to:

- Deploy independently on their own schedule
- Maintain project-specific testing and build strategies
- Reference domain documentation in deployment runbooks
- Link to implementation plans and specs during releases

### Deployment Runbooks

Projects can include `docs/process/deploy-[project-name].md` documentation that:

- References the implementation plan
- Provides step-by-step deployment instructions
- Links to relevant specifications
- Documents rollback procedures
- Includes monitoring and alerting setup

---

## Cross-Domain Operations

### Moving Content Between Domains

Content can be promoted or moved between domains:

1. Copy the document to the target domain
2. Update all wiki-links to be domain-aware if needed
3. Commit both domains with cross-reference
4. Update related documentation

The Markdown-first approach makes this straightforward, though care should be taken to preserve link integrity.

### Sharing Projects Across Domains

A single project can be referenced from multiple domains:

1. Clone the project into one domain's `projects/`
2. In other domains, document the shared project with a link
3. Alternatively, use git submodules for tighter coupling (not recommended for most cases)

The preferred approach is to maintain one canonical project and reference it from other domains, avoiding duplication and merge conflicts.

### Domain Portfolios

Organizations with multiple domains can:

1. Create a portfolio directory containing multiple domain directories
2. Maintain a top-level portfolio README
3. Run discovery scripts to catalog all domains
4. Link common content (brand guidelines, process documentation) at the portfolio level

This enables scaling beyond single domains while maintaining the benefits of modular organization.

---

## Tools and Integration

### Claude Code Integration

Claude Code is the primary LLM tool for working within domains:

1. Clone the domain locally
2. Open the domain in Claude Code
3. Claude reads `CLAUDE.md` for domain-specific instructions
4. Claude can work on projects, create documentation, and generate content
5. Changes are committed and pushed back to the repository

The `CLAUDE.md` file should include:

- Domain overview and purpose
- Key projects and their relationships
- Documentation standards and templates
- Code style and project conventions
- Links to relevant specifications and plans

### Obsidian Integration

Teams use Obsidian as the primary interface for knowledge work:

1. Open the domain directory as a vault in Obsidian
2. Use backlinks and graph view to explore documentation
3. Use wiki-links in documents for cross-referencing
4. Leverage Obsidian plugins for enhanced capabilities (dataview, outline, etc.)
5. Commit changes to the domain repository

### GitHub Integration

Domain repositories live on GitHub:

1. Use standard Git workflows for collaboration
2. GitHub Actions run domain-level workflows
3. Projects can be public or private based on needs
4. Issues can reference documentation using links
5. Pull requests can link to relevant specifications and plans

### External Tool Integration

Domains can integrate with external tools:

- **Project management**: Link to Asana, Jira, or other tools from implementation plans
- **Analytics**: Reference analytics dashboards from GTM documents
- **Design tools**: Link to Figma designs from specifications
- **CI/CD platforms**: Reference build/test results from project documentation

All integrations are documented via links in Markdown files, making them discoverable and maintained alongside the domain structure.

---

## Conclusion

The Domain Generator system provides a unified approach to organizing complex technical initiatives. By combining structured documentation, project isolation, and LLM-friendly workflows, it enables teams to maintain consistency, discoverability, and coherence across requirements, specifications, implementations, and content.

The system is designed to be:

- **Intuitive**: Consistent structure across all domains
- **Scalable**: Works for single projects or large portfolios
- **Flexible**: Accommodates various workflows and team structures
- **Version-controlled**: All assets stored in Git for audit and collaboration
- **LLM-friendly**: Designed to work effectively with AI-assisted development and content creation

For detailed operational guidance on specific workflows, refer to the documentation in `docs/process/` within your domain.
