# {{ cookiecutter.domain_name }}

{{ cookiecutter.description }}

## Structure

| Directory | Purpose |
|-----------|---------|
| `raw/` | Immutable source material (articles, papers, transcripts) |
| `wiki/` | LLM-compiled knowledge (concepts, entities, comparisons) |
| `content/` | Generated content (blog drafts, social, presentations) |
| `specs/` | Development specifications (PRDs, TDDs, ADRs) |
| `standards/` | Project standards that cascade to all implementations |
| `projects/` | Implementation repositories (git repos) |
| `output/` | Ephemeral query results, charts, mini knowledge bases |

## Quick Start

```bash
# Check vault status
domain status

# Ingest a source
domain ingest article.md --type articles

# List all projects
domain discover

# Sync projects
domain sync --pull

# Validate structure
domain validate
```

## Workflow

1. **Ingest** sources into `raw/`
2. **Compile** knowledge into `wiki/`
3. **Generate** content from wiki knowledge
4. **Spec** development requirements from wiki
5. **Implement** in project repositories
6. **Feed back** learnings to wiki

See `CLAUDE.md` for detailed workflows and conventions.
