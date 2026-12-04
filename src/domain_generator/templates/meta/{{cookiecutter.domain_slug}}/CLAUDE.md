# CLAUDE.md - {{ cookiecutter.domain_name }} (Meta Domain)

## Identity

**{{ cookiecutter.domain_name }}** is a meta domain. {{ cookiecutter.description }}

It sits above a set of member domains, each of which is a complete vault
operated in isolation. This vault is where work that spans them happens:
finding things, comparing, synthesising, and deciding. It is the single place
to *see* everything; it is not a place to *store* everything.

## The contract

These rules hold for every agent and every session.

1. **Members are read-only from here.** Never create, edit, move or delete
   anything under `domains/`. To change a member, open a session in that
   member's own directory and follow its CLAUDE.md. Its agents own its layout.
2. **Links are one-way.** This vault links into members. Nothing in a member
   links back here, mentions this vault's path, or depends on it existing.
   Exceptions are rare, decided case by case, and recorded as
   `allow_backlinks` globs in `domains.yaml`.
3. **Member information stays in the member.** Do not copy notes out of a
   member. Write a short summary of what matters across domains, link to the
   source with a full path, and leave the detail where it lives.
4. **Private stays private.** A CRM member holds personal contact data. Refer
   to a contact by linking to its note; do not restate contact details here.

`domain meta check` verifies rules 1-3 mechanically. Run it before committing.

## Structure

```
{{ cookiecutter.domain_slug }}/
├── domains.yaml         # Registry of member domains (managed by `domain meta`)
├── domains/             # Read-only symlink mounts, one per member (git-ignored)
├── atlas/               # Generated portal note per member + atlas/index.md
│
├── raw/                 # Immutable sources that belong to THIS vault
│   ├── articles/  papers/  transcripts/  datasets/  assets/
│   └── programs/        # Source material handed out by programs
├── wiki/                # Compiled knowledge owned by this vault
│   ├── areas/           # One hub page per subject area
│   ├── concepts/        # Ideas, models, mechanisms
│   ├── entities/        # People, organisations, tools, programs
│   ├── protocols/       # Repeatable procedures with evidence
│   ├── comparisons/     # Side-by-side analyses
│   └── glossary/        # Term definitions
├── syntheses/
│   ├── cross-domain/    # Analysis that draws on two or more members
│   └── reviews/         # Periodic reviews across everything
{%- if cookiecutter.include_personal == "yes" %}
├── self/                # The person at the centre of the domains
│   ├── plans/           # Dated plans with a horizon and a review date
│   ├── strategies/      # Standing approaches; why they were chosen
│   ├── quick-fixes/     # Short break-glass cards for hard moments
│   └── reviews/         # Weekly / monthly / quarterly reflections
├── programs/            # One folder per program joined: notes and takeaways
{%- endif %}
├── inbox/               # New notes land here until filed
├── projects/            # Tooling repositories (independent git repos)
└── output/              # Ephemeral results
```

## Linking

- Into a member: always the full path from this vault's root,
  `[[domains/<slug>/wiki/concepts/zero-trust|zero trust]]`. Never a bare
  `[[zero-trust]]`: the same title can exist in several members.
- To a member as a whole: its portal, `[[atlas/<slug>]]`.
- Within this vault: full paths as well (`[[wiki/concepts/allostasis]]`).
- Tag notes that draw on members with `domain/<slug>` and list the slugs in
  the `domains:` frontmatter field.

## Conventions

- Every wiki and synthesis page has frontmatter: title, tags, created,
  updated, tldr; plus `sources` and `domains` where they apply.
- A TLDR at the top of every page.
- Separate what is known from what is inferred:
  `> [!fact]`, `> [!inference]`, `> [!open-question]`.
- Health, psychology and physiology claims cite a source in `raw/` and carry
  a `confidence` value (high, medium, low). Mark n=1 observations as such.

## Workflows

### Orient (start of every session)
1. Read `atlas/index.md`, then the portal of each member the task touches.
2. Through the mount, read that member's own CLAUDE.md and index before
   reading anything else in it.
3. Run `domain meta status` if freshness matters.

### Cross-domain query
1. Find the relevant notes in each member through `domains/`.
2. Answer with full-path links to every note used.
3. If the answer will be needed again, file it in `syntheses/cross-domain/`.

### Ingest (this vault's own material)
1. Put the source in `raw/` (`domain ingest <file>`).
2. Compile into `wiki/`, update the area hub in `wiki/areas/`, update `index.md`.
3. Append to `log.md`.

### Something belongs in a member
Do not write it there from here. Leave a note in `inbox/` naming the member
and what should change, or open a session in that member.
{%- if cookiecutter.include_personal == "yes" %}

### A hard moment
1. Open `self/quick-fixes/`. Cards are short on purpose: pick one, do it.
2. Afterwards, add one line to the card's log: what happened, did it help.
3. If no card fit, write the missing one while the experience is fresh.

### Program material
1. Raw handouts and recordings go in `raw/programs/<program>/`.
2. Notes and takeaways go in `programs/<program>/`.
3. Anything that generalises is compiled into `wiki/` and linked from both.

### Review
Weekly in `self/reviews/`, wider reviews in `syntheses/reviews/`. A review
reads the atlas, each member's log through its mount, and the open plans in
`self/plans/`, then records decisions, not narration.
{%- endif %}

## Commands

```bash
domain meta add <path> [--group G] [--slug S] [--mount selective|root|none]
domain meta remove <slug>
domain meta status            # members, archetype, git state, note counts
domain meta sync              # rebuild mounts and regenerate the atlas
domain meta check             # enforce the contract (non-zero exit on errors)
domain audit [path]           # hygiene report for this vault or a member
domain tidy [path]            # plan (and with --apply, perform) safe fixes
domain ingest <file>          # add a source to raw/
domain index --rebuild        # rebuild index.md from wiki frontmatter
domain log <message>          # append to log.md
domain validate               # validate this vault's structure
```
