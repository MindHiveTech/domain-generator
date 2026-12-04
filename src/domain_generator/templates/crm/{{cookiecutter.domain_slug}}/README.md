# {{ cookiecutter.domain_name }} CRM

{{ cookiecutter.description }}

## Structure

| Directory | Purpose |
|-----------|---------|
| `pipeline/` | Deals organized by stage (prospecting -> closed) |
| `contacts/` | Companies and people |
| `interactions/` | Meeting notes, call logs |
| `playbooks/` | Sales playbooks and objection handling |
| `reports/` | Pipeline reports and forecasts |
| `templates/` | Email and proposal templates |
| `projects/` | Integration repositories |

## Quick Start

```bash
domain status        # Show CRM stats
domain validate      # Validate structure
domain discover      # List projects
```

See `CLAUDE.md` for detailed workflows.
