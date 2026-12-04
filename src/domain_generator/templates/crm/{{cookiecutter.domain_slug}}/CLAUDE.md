# CLAUDE.md - {{ cookiecutter.domain_name }} CRM

## Identity

This is the CRM vault for **{{ cookiecutter.domain_name }}**. {{ cookiecutter.description }}

The LLM acts as a sales operations assistant — managing pipeline, tracking contacts, preparing for calls, and drafting outreach.

## Vault Structure

```
{{ cookiecutter.domain_slug }}/
├── pipeline/            # Deals organized by stage
│   ├── prospecting/     # Initial outreach, cold leads
│   ├── qualification/   # Discovery calls, need assessment
│   ├── proposal/        # Proposals sent, pricing discussions
│   ├── negotiation/     # Contract negotiation, legal review
│   └── closed/          # Won and lost deals (archived)
│
├── contacts/            # People and companies
│   ├── companies/       # One page per company
│   └── people/          # One page per contact
│
├── interactions/        # Meeting notes, call logs, emails
├── playbooks/           # Sales playbooks, objection handling
├── reports/             # Pipeline reports, forecasts
├── templates/           # Email templates, proposal templates
└── projects/            # Integration repos (optional)
```

## Frontmatter Schemas

### Deal Pages (`pipeline/<stage>/<deal>.md`)

```yaml
---
title: "Deal Name"
stage: prospecting        # Current pipeline stage
value: 50000              # Deal value in dollars
company: "[[contacts/companies/acme.md]]"
contact: "[[contacts/people/john-smith.md]]"
probability: 25           # Win probability (0-100)
close_date: "2026-06-30"
source: "inbound"         # How the lead was sourced
created: "2026-04-14"
updated: "2026-04-14"
---
```

### Contact Pages (`contacts/people/<name>.md`)

```yaml
---
title: "John Smith"
company: "[[contacts/companies/acme.md]]"
role: "VP Engineering"
email: "john@acme.com"
phone: ""
relationship: "champion"  # decision-maker | champion | coach | influencer | blocker
created: "2026-04-14"
updated: "2026-04-14"
---
```

### Company Pages (`contacts/companies/<name>.md`)

```yaml
---
title: "Acme Corp"
industry: "SaaS"
size: "50-200"
status: "prospect"        # prospect | customer | churned | partner
website: "https://acme.com"
created: "2026-04-14"
updated: "2026-04-14"
---
```

## Contact Relationship Taxonomy

| Level | Meaning | How to engage |
|-------|---------|--------------|
| **Decision-maker** | Controls budget and purchase authority | Direct value prop, ROI focus |
| **Champion** | Actively supports our solution internally | Enable with materials, keep informed |
| **Coach** | Provides insider perspective on process | Ask for org dynamics, timing |
| **Influencer** | Affects decision but not accountable | Address their specific concerns |
| **Blocker** | Opposes our solution | Understand objections, work around or convert |

## Workflows

### New Deal
1. Copy `pipeline/prospecting/_DEAL_TEMPLATE.md` to a new file
2. Fill in frontmatter (title, value, company, contact)
3. Create company and contact pages if they don't exist
4. Log: `domain log "Created deal: Acme" -c deal`
5. Log initial interaction in `interactions/`

### Deal Progression
1. Move the deal: `domain move-deal acme.md --to qualification`
2. The tool updates the frontmatter `stage:` field automatically
3. Update probability based on qualification progress
4. Log the triggering event: `domain log "Acme qualified after discovery call" -c deal`

### Call Prep
1. Read the deal page and all related interactions
2. Read the company page for context
3. Read the contact page for relationship level and preferences
4. Check `playbooks/` for relevant guidance:
   - `qualification-framework.md` for discovery calls
   - `deal-stages-guide.md` for stage-specific questions
5. Prepare talking points and questions

### Pipeline Review
1. Run `domain pipeline` to see all deals by stage
2. Run `domain pipeline --stale 14` to flag stale deals
3. For each stale deal, check last interaction and decide: follow up, deprioritize, or close lost
4. Run `domain status` for high-level metrics

## Stale Deal Thresholds

| Stage | Stale after |
|-------|-------------|
| Prospecting | 30 days |
| Qualification | 21 days |
| Proposal | 14 days |
| Negotiation | 7 days |

## Domain Commands

```bash
# Pipeline management
domain pipeline                         # View pipeline with metrics
domain pipeline --stale 14              # Highlight stale deals
domain move-deal acme.md --to proposal  # Advance a deal

# CRM operations
domain status                           # Show CRM stats
domain validate                         # Validate structure
domain log "Called Acme" -c call        # Log an interaction
domain log "Sent proposal" -c proposal  # Log a proposal event
domain log "John left Acme" -c contact  # Log a contact change

# Project management (for integrations)
domain discover                         # List integration projects
domain add-project <url>                # Add integration repo
```

## Starting a Session

1. Review this CLAUDE.md for context
2. Run `domain pipeline` to see current state
3. Check for stale deals that need attention
4. If preparing for a call, run the Call Prep workflow above
5. Always log interactions with `domain log`
