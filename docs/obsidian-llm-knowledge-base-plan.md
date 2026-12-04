# Obsidian LLM Knowledge Base Plan

## Based on Karpathy's "LLM Wiki" Pattern — Adapted for Knowledge Creation, Content Generation, Spec-Driven Development & Solutions Engineering

---

## The Core Idea

Instead of treating an LLM as a stateless Q&A tool that re-derives answers from raw documents every session, you build a **persistent, LLM-maintained wiki** in Obsidian. The LLM incrementally compiles raw sources into structured, interlinked markdown. Knowledge compounds over time — cross-references are already built, contradictions are already flagged, synthesis already reflects everything you've ingested.

You never (or rarely) write the wiki yourself. You curate sources, direct analysis, and ask the right questions. The LLM handles summarizing, cross-referencing, filing, and maintenance. Obsidian is the IDE; the LLM is the programmer; the wiki is the codebase.

This plan extends the pattern beyond research and content generation into **solutions development** — where the wiki maintains documentation about an idea and its manifestation while implementation repositories live alongside it. The wiki is the brain; the repos are the hands.

---

## Multi-Vault Architecture

Each major solution area gets its own Obsidian vault. This keeps concerns separated, allows different standards per domain, and lets you open only the context you need at any given time.

```
~/vaults/
├── aktoh-cyber/               # Cybersecurity solution area
├── robotics-lab/              # Robotics & edge AI (includes video pipeline)
├── solopreneur-ops/           # Freelancing, content creation, workflows
├── personal-kb/               # Personal human-curated notes (not agent-managed)
└── shared-standards/          # Cross-vault conventions & global standards (optional)
```

Each vault is an independent git monorepo for its documentation layer. Implementation repos live inside the vault but are .gitignored by the vault's monorepo — they have their own git histories.

---

## Single Vault Architecture (Detailed)

Every vault follows the same structural pattern, customized for its domain. Here's the full layout using cybersecurity as the example:

```
aktoh-cyber/
├── .gitignore                 # Ignores repos/ directory
├── CLAUDE.md                  # Vault-level schema: identity, conventions, workflows
├── STANDARDS.md               # Vault-level standards: CI/CD, platforms, testing, linting
├── index.md                   # Content catalog — every wiki page listed with summary
├── log.md                     # Chronological record of all operations
│
├── raw/                       # Immutable source material (LLM reads, never modifies)
│   ├── articles/
│   ├── papers/
│   ├── repo-snapshots/        # README/arch docs clipped from external repos
│   ├── transcripts/
│   ├── rfps/
│   ├── datasets/
│   └── assets/
│
├── wiki/                      # LLM-compiled knowledge (LLM owns entirely)
│   ├── concepts/              # e.g., zero-trust, SIEM, XDR, threat modeling
│   ├── entities/              # Vendors, tools, frameworks, clients
│   ├── comparisons/
│   ├── syntheses/
│   ├── solutions/             # Solution area overviews linking to specs & repos
│   └── glossary/
│
├── content/                   # Generated content artifacts
│   ├── blog-drafts/
│   ├── social/
│   ├── presentations/         # Marp slide decks
│   ├── case-studies/
│   └── thought-leadership/
│
├── specs/                     # Spec-driven development artifacts
│   ├── templates/             # PRD, TDD, ADR, Security Spec, Integration Spec
│   ├── active/
│   ├── approved/
│   └── archive/
│
├── standards/                 # Hierarchical standards documents
│   ├── global/                # Inherited by all repos in this vault
│   │   ├── cicd.md            # CI/CD pipeline standards
│   │   ├── testing.md         # Testing strategy, coverage requirements
│   │   ├── linting.md         # Code style, linters, formatters
│   │   ├── platforms.md       # Approved platforms, backend services, infra
│   │   ├── security.md        # Security baseline for all repos
│   │   └── documentation.md   # How repos must document themselves
│   └── overrides/             # Area-specific or repo-specific overrides
│       ├── detection-tools/   # Standards specific to detection tool repos
│       └── client-deployments/ # Standards for client-facing deployment repos
│
├── repos/                     # ← .gitignored by vault monorepo
│   ├── CLAUDE.md              # Repos-level agent context (inherits from vault root)
│   │
│   ├── detection/             # Grouping: detection & response tools
│   │   ├── CLAUDE.md          # Group-level agent context & standards
│   │   ├── aktoh-siem-agent/  # Individual repo (its own git repo)
│   │   │   ├── .git/
│   │   │   ├── CLAUDE.md      # Repo-level agent context
│   │   │   ├── src/
│   │   │   ├── tests/
│   │   │   └── docs/          # Repo-specific documentation
│   │   └── log-normalizer/
│   │       ├── .git/
│   │       ├── CLAUDE.md
│   │       └── ...
│   │
│   ├── identity/              # Grouping: identity & access management
│   │   ├── CLAUDE.md
│   │   ├── zta-policy-engine/
│   │   └── sso-connector/
│   │
│   └── integrations/          # Grouping: client integration packages
│       ├── CLAUDE.md
│       ├── client-a/
│       │   ├── deployment/
│       │   └── monitoring/
│       └── client-b/
│
└── output/                    # Ephemeral: query results, charts, mini-KBs
    ├── reports/
    ├── charts/
    └── mini-kbs/
```

### Example: Robotics Vault

```
robotics-lab/
├── CLAUDE.md
├── STANDARDS.md
├── raw/ wiki/ content/ specs/ standards/ output/   # Same structural pattern
│
└── repos/                     # .gitignored
    ├── CLAUDE.md
    ├── edge-ai/
    │   ├── CLAUDE.md
    │   ├── video-workflow-pipeline/    # The Jetson Orin video-to-workflow system
    │   │   ├── CLAUDE.md
    │   │   └── ...
    │   ├── qwen-vl-runner/
    │   └── yolo-detector/
    │
    ├── hardware/
    │   ├── jetson-deploy-scripts/
    │   └── sensor-integrations/
    │
    └── research/
        ├── action-segmentation-benchmarks/
        └── vlm-comparison-harness/
```

### Example: Solopreneur Vault

```
solopreneur-ops/
├── CLAUDE.md
├── STANDARDS.md
├── raw/ wiki/ content/ specs/ standards/ output/
│
└── repos/                     # .gitignored
    ├── CLAUDE.md
    ├── content-creation/
    │   ├── CLAUDE.md
    │   ├── blog-publisher/
    │   ├── social-scheduler/
    │   └── thumbnail-generator/
    │
    ├── asset-management/
    │   ├── media-library/
    │   └── template-vault/
    │
    └── community/
        ├── newsletter-engine/
        └── course-platform/
```

---

## The Standards Hierarchy

Standards cascade downward. A repo inherits everything above it unless it explicitly overrides at its own level. The agent reads these top-down when entering any repo context.

```
STANDARDS.md (vault root)          ← Global: CI/CD, platforms, testing baseline
  └── standards/global/*.md        ← Detailed global standards documents
       └── standards/overrides/    ← Area-specific overrides
            └── repos/CLAUDE.md    ← Repos-level conventions
                 └── repos/group/CLAUDE.md    ← Group-level conventions
                      └── repos/group/repo/CLAUDE.md  ← Repo-specific overrides
```

### What Lives at Each Level

**Vault root (STANDARDS.md + standards/global/)**
- Default CI/CD pipeline pattern (e.g., GitHub Actions, standard stages)
- Approved backend platforms (e.g., Supabase, Cloudflare Workers)
- Testing requirements (e.g., minimum coverage, testing frameworks)
- Linting & formatting rules (e.g., Ruff for Python, ESLint for JS)
- Security baselines (e.g., dependency scanning, secret detection)
- Documentation requirements for all repos

**Group-level (repos/group/CLAUDE.md)**
- Technology stack constraints for this group (e.g., "all detection tools use Python 3.12+")
- Shared dependencies and interface contracts between repos in this group
- Group-specific testing patterns (e.g., "integration tests require mock SIEM data")
- Deployment targets (e.g., "all edge-ai repos must run on Jetson Orin NX 16GB")

**Repo-level (repos/group/repo/CLAUDE.md)**
- Project-specific architecture and decisions
- Overrides with justification (e.g., "uses Rust instead of Python because of latency requirements — see ADR-007")
- Active spec references: links back into specs/approved/ for this repo's requirements
- Current state: what's built, what's in progress, known issues
- Memory: accumulated context from previous sessions

### How the Agent Uses the Cascade

When you `cd` into a repo and start a Claude Code session, the agent reads:

1. `../../CLAUDE.md` (vault root — identity, conventions, workflows)
2. `../../STANDARDS.md` + `../../standards/global/*.md` (vault-level standards)
3. Any applicable `../../standards/overrides/` documents
4. `../CLAUDE.md` (repos-level context)
5. `CLAUDE.md` in the current group directory (if exists)
6. `CLAUDE.md` in the current repo (project-specific context)

This gives the agent full inherited context without you re-explaining anything. If the vault says "use GitHub Actions" and the repo doesn't override, the agent uses GitHub Actions. If the repo says "this project uses GitLab CI because of client requirements," the agent respects the override.

---

## The Spec-to-Repo Relationship

Specs and repos are **loosely coupled**. A spec may inform multiple repos. A repo may draw from multiple specs. The linkage is maintained through wiki cross-references, not rigid directory mappings.

```
wiki/solutions/detection-platform.md
    ├── References: specs/approved/detection-agent-prd.md
    ├── References: specs/approved/log-normalizer-tdd.md
    ├── Implemented by: repos/detection/aktoh-siem-agent/
    └── Implemented by: repos/detection/log-normalizer/

specs/approved/detection-agent-prd.md
    ├── Sources from: wiki/concepts/siem.md, wiki/entities/splunk.md
    └── Implemented by: repos/detection/aktoh-siem-agent/

repos/detection/aktoh-siem-agent/CLAUDE.md
    ├── Spec: ../../specs/approved/detection-agent-prd.md
    ├── Design: ../../specs/approved/detection-agent-tdd.md
    └── Wiki context: ../../wiki/solutions/detection-platform.md
```

### Solution Pages as the Glue

Each solution area gets a page in `wiki/solutions/` that acts as a hub — linking the relevant concepts, specs, and repos together. The LLM maintains these pages, updating them as specs are written and repos evolve.

```yaml
---
title: "Detection Platform"
tags: [solution, detection, siem]
specs:
  - "[[specs/approved/detection-agent-prd.md]]"
  - "[[specs/approved/log-normalizer-tdd.md]]"
repos:
  - detection/aktoh-siem-agent
  - detection/log-normalizer
status: active
updated: 2026-04-13
tldr: "Modular detection platform combining custom SIEM agent with log normalization..."
---
```

---

## The Documentation Feedback Loop

Implementation generates knowledge. That knowledge must flow back into the wiki automatically, not disappear into git commit messages.

### How It Works

```
Wiki ──→ Spec ──→ Repo Implementation
 ↑                        │
 │    ┌───────────────────┘
 │    ▼
 │  CHANGELOG.md / docs/ (repo-level)
 │    │
 │    ▼ (automatic on significant events)
 │  Feedback filed to wiki
 └────────────────────────┘
```

### Trigger Events for Automatic Feedback

The repo-level CLAUDE.md should instruct the agent to file feedback to the wiki when any of the following occur:

**Architecture decisions** — When the agent makes or discovers a significant architectural choice during implementation, it writes an ADR in the repo's `docs/` AND updates the relevant wiki concept/entity page.

**Discovered limitations** — When a library, platform, or approach doesn't work as the spec anticipated. The agent updates the wiki's entity page for that tool and flags the spec as needing revision.

**Pattern emergence** — When the same solution pattern appears across multiple repos (e.g., a particular error-handling strategy that works well on Jetson). The agent creates or updates a wiki concept page.

**Integration contracts** — When a repo exposes or consumes an API, the agent updates the wiki's entity page for that repo with the current interface contract.

**Dependency changes** — When a repo adds or drops a significant dependency, the agent updates the relevant wiki entity pages.

### Feedback Filing Workflow

The agent, when operating inside a repo, should:

1. Detect a feedback trigger event (listed above)
2. Write the implementation-level documentation in the repo's `docs/` directory
3. Navigate up to the vault's wiki directory
4. Update or create the relevant wiki page with a summary and link back to the repo docs
5. Append a feedback entry to `log.md`: `## [2026-04-13] feedback | aktoh-siem-agent | Discovered Splunk HEC rate limit at 10K events/sec`
6. Update `index.md` if a new page was created

### Repo-Level CLAUDE.md Feedback Instructions

Each repo's CLAUDE.md should include:

```markdown
## Feedback Protocol
When working in this repo, file feedback to the vault wiki when:
- An architectural decision is made → update wiki + write ADR in docs/
- A spec assumption proves wrong → flag in wiki, note in docs/
- A reusable pattern emerges → create/update wiki concept page
- An integration contract changes → update wiki entity page
- A significant dependency is added/removed → update wiki entity page

Feedback path: ../../wiki/ (relative to this repo)
Log path: ../../log.md
```

---

## The CLAUDE.md Cascade (Detailed)

### Vault Root CLAUDE.md

```markdown
# CLAUDE.md — [Solution Area] Knowledge Base

## Identity
This vault covers [domain]. The LLM acts as research librarian, wiki compiler,
content factory, and solutions architect.

## Vault Structure
- raw/ — immutable sources. Never modify.
- wiki/ — LLM-compiled knowledge. LLM owns entirely.
- content/ — generated content artifacts.
- specs/ — development specifications.
- standards/ — hierarchical standards documents.
- repos/ — implementation repositories (.gitignored by vault).
- output/ — ephemeral results.

## Conventions
- Every wiki page has YAML frontmatter: title, tags, sources, created, updated, tldr
- Use [[wikilinks]] for all cross-references
- Every claim links back to its source in raw/
- TLDRs at the top of every article
- Separate facts, inferences, and open questions with callouts

## Standards Inheritance
Read standards top-down: STANDARDS.md → standards/global/ → applicable overrides.
Repos inherit all standards unless they explicitly override with justification.

## Workflows
[Ingest, Query, Lint, Content Generation, Spec Generation — as defined below]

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
6. Verify repo references are current (interfaces, status)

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
3. Implementation phase: create/update repos, referencing specs
4. Feedback phase: file implementation learnings back to wiki
5. Repeat: new knowledge triggers spec revisions and further implementation
```

### Repos-Level CLAUDE.md (repos/CLAUDE.md)

```markdown
# CLAUDE.md — Implementation Repositories

## Context
This directory contains implementation repos for [solution area].
Each repo is an independent git repository. The vault monorepo ignores this directory.

## Standards
Inherit from vault root STANDARDS.md and standards/global/.
Group-level CLAUDE.md files may add or override standards for their group.
Repo-level CLAUDE.md files may override with justification.

## Navigation
- Specs live in: ../specs/
- Wiki context lives in: ../wiki/
- Standards live in: ../standards/
- Feedback log: ../log.md

## Cross-Repo Concerns
When working in one repo that depends on another:
1. Check the dependent repo's CLAUDE.md for its current interface contract
2. Check wiki/entities/ for the canonical description of each repo
3. If the interface has changed, update both repos' docs and the wiki
```

### Group-Level CLAUDE.md (repos/group/CLAUDE.md)

```markdown
# CLAUDE.md — [Group Name] Repos

## Purpose
[What this group of repos collectively does]

## Technology Constraints
- Language: [e.g., Python 3.12+]
- Deployment target: [e.g., Jetson Orin NX 16GB]
- Shared dependencies: [e.g., all repos use Pydantic for data models]

## Inter-Repo Contracts
- [repo-a] provides [interface X] consumed by [repo-b]
- [repo-c] provides [interface Y] consumed by [repo-a]

## Standards Overrides
[Any deviations from vault-level standards, with justification]
```

### Repo-Level CLAUDE.md (repos/group/repo/CLAUDE.md)

```markdown
# CLAUDE.md — [Repo Name]

## Purpose
[What this repo does, in one paragraph]

## Spec References
- PRD: [[../../specs/approved/repo-name-prd.md]]
- TDD: [[../../specs/approved/repo-name-tdd.md]]
- ADRs: docs/adrs/

## Architecture
[Current architecture summary — updated by the agent as implementation evolves]

## Current State
- [x] Core data models
- [x] API layer
- [ ] Integration tests
- [ ] CI/CD pipeline
Status: MVP in progress

## Standards Overrides
[Any deviations from group or vault standards, with justification]

## Memory
[Accumulated context from previous sessions — patterns discovered,
decisions made, gotchas encountered. The agent appends here.]

## Feedback Protocol
When working in this repo, file feedback to the vault wiki when:
- An architectural decision is made
- A spec assumption proves wrong
- A reusable pattern emerges
- An integration contract changes
- A significant dependency is added/removed

Feedback path: ../../wiki/
Log path: ../../log.md
```

---

## Phase-by-Phase Implementation

### Phase 1: Foundation Setup (Week 1)

**1.1 Install & Configure Obsidian**
- Install Obsidian and create your first vault (start with the most active solution area).
- Essential plugins: Obsidian Web Clipper, Dataview, Marp Slides, Templater, Git.
- Settings: attachment folder path → `raw/assets/`, bind download hotkey to `Ctrl+Shift+D`.

**1.2 Create Vault Structure**
- Create all top-level directories.
- Initialize the repos/ directory with a .gitignore at the vault root:
  ```
  # .gitignore
  repos/
  output/
  ```
- Set up vault-level git repo for the documentation layer.

**1.3 Write the Schema & Standards**
- Write vault root CLAUDE.md (identity, conventions, workflows).
- Write STANDARDS.md with your initial standards (CI/CD, platforms, testing, linting).
- Flesh out standards/global/ documents for each standards area.
- Initialize index.md and log.md.

### Phase 2: Knowledge Ingestion (Weeks 2–4)

**2.1 Source Collection**

| Source Type | Capture Method |
|---|---|
| Web articles | Obsidian Web Clipper → raw/articles/ |
| Research papers | PDF extract to markdown → raw/papers/ |
| GitHub repos | Clip README + architecture docs → raw/repo-snapshots/ |
| Meeting notes | Paste transcript → raw/transcripts/ |
| Client RFPs | Drop document → raw/rfps/ |
| Industry data | CSV/JSON → raw/datasets/ |

**2.2 Compilation**
- Ingest one source at a time initially. LLM reads, summarizes, cross-references, files.
- Each source touches ~10–15 wiki pages.
- All wiki pages get YAML frontmatter: title, tags, sources, created, updated, tldr, confidence.

**2.3 Frontmatter Standard**

```yaml
---
title: "Zero Trust Architecture"
tags: [concept, security-architecture, framework]
sources:
  - "[[raw/articles/nist-zero-trust-guide.md]]"
  - "[[raw/papers/forrester-zta-2024.md]]"
repos:
  - detection/zta-policy-engine
created: 2026-04-13
updated: 2026-04-13
tldr: "Zero Trust eliminates implicit trust in network architecture..."
confidence: high
---
```

### Phase 3: Knowledge Curation & Quality (Ongoing)

**3.1 Weekly Lint Passes**
- Contradictions between wiki pages
- Stale claims superseded by newer sources
- Orphan pages with no inbound links
- Missing concept pages for frequently mentioned terms
- Unsourced claims
- Stale repo references (wiki mentions a repo interface that has changed)

**3.2 Epistemic Integrity Rules**
- Source linkage is mandatory for all factual claims.
- Use callouts: `> [!fact]`, `> [!inference]`, `> [!open-question]`.
- Idempotent ingest — re-ingesting a source should not distort the wiki.
- Diff-based updates for high-stakes content.
- Contradiction tracking with both positions documented.

**3.3 Cross-Vault Consistency**
- Each vault is independent. Cross-vault links aren't supported natively in Obsidian.
- Common patterns documented in shared-standards vault or synced convention docs.
- Consider a lightweight script that validates standards consistency across vaults if drift becomes a problem.

### Phase 4: Content Generation Engine (Weeks 3+)

Once the wiki reaches critical mass (~50+ articles), it becomes a content factory.

**4.1 Blog Posts & Thought Leadership** — LLM generates from compiled wiki knowledge. Output to content/blog-drafts/ or content/thought-leadership/.

**4.2 Social Content** — Distill wiki insights into LinkedIn posts, tweet threads. Output to content/social/.

**4.3 Presentations** — Marp-format slide decks from wiki articles. Renders inside Obsidian.

**4.4 Ephemeral Mini-Knowledge-Bases** — Focused wiki subsets for specific tasks. Output to output/mini-kbs/, disposable after use.

### Phase 5: Spec-Driven Development (Weeks 4+)

**5.1 Spec Templates** in specs/templates/: PRD, TDD, ADR, Security Spec, Integration Spec.

**5.2 Spec Workflow**

```
Wiki Knowledge → Spec Draft → Review → Approved Spec → Implementation
     ↑                                                       │
     └──── Feedback loop (automatic) ────────────────────────┘
```

**5.3 Spec-to-Code Bridge** — Approved specs are the persistent context for coding sessions. Point the coding agent at the spec + the wiki for full context. No more re-explaining architecture on session reset.

### Phase 6: Solutions Development (Weeks 5+)

**6.1 Create Repo Groups** — Establish group directories under repos/ for each cluster of related work. Write group-level CLAUDE.md files with technology constraints and inter-repo contracts.

**6.2 Initialize Repos** — Each repo gets its own git init. Write repo-level CLAUDE.md with spec references, architecture summary, current state, and feedback protocol.

**6.3 Implement the Feedback Loop** — Configure repo CLAUDE.md files with feedback trigger events. On each significant implementation event, the agent files feedback to the wiki. Review wiki updates during lint passes.

**6.4 Cross-Repo Coordination** — Use wiki/solutions/ pages as hubs linking specs and repos. Use wiki/entities/ pages for each repo's canonical interface. Agent checks wiki entity pages for current contracts when working across repos.

### Phase 7: Scale & Tooling (As Needed)

**7.1 Search** — Small scale: index.md with TLDRs. Larger scale: qmd (hybrid BM25/vector) or SQLite FTS5.

**7.2 Visualization** — Obsidian Graph View, Dataview queries, Matplotlib/HTML for charts.

**7.3 Multi-Vault Management** — Each vault independent. Common patterns in shared-standards vault. Lightweight validation script if drift becomes a problem.

---

## Quick-Start Checklist

- [ ] Install Obsidian + Web Clipper + Dataview + Marp + Git plugins
- [ ] Create first vault with full directory structure
- [ ] Write vault root CLAUDE.md and STANDARDS.md
- [ ] Write standards/global/ documents (cicd, testing, linting, platforms)
- [ ] Add repos/ and output/ to .gitignore
- [ ] Initialize index.md and log.md
- [ ] Ingest first 5 sources with LLM supervision
- [ ] Review compiled wiki, refine CLAUDE.md conventions
- [ ] Run first lint pass after ~10 sources
- [ ] Generate first content piece from wiki knowledge
- [ ] Create spec templates and draft first spec from wiki
- [ ] Initialize first repo group with CLAUDE.md cascade
- [ ] Initialize first repo with feedback protocol
- [ ] Validate feedback loop: implement something, verify wiki updates
- [ ] Set up git repos (vault monorepo + individual implementation repos)
- [ ] Establish weekly lint cadence
- [ ] Stand up second vault when ready to expand

---

## Key Principles

**The human's job** is to curate sources, direct analysis, ask good questions, and think about what it all means.

**The LLM's job** is everything else — summarizing, cross-referencing, filing, maintaining consistency, generating content, drafting specs, implementing solutions, and feeding lessons back.

**The wiki is the brain.** Every query strengthens it. Every lint pass raises integrity. Every content piece validates the synthesis. Knowledge compounds.

**The repos are the hands.** They do the work. But they report back to the brain, so the brain gets smarter with every line of code.

**Standards cascade downward.** Global rules flow to groups, groups flow to repos. Overrides are allowed but must be justified. The agent reads top-down so it always has full context.

**The loop never stops.** Research → Spec → Implement → Learn → Research. Each cycle makes the next one faster and more informed.
