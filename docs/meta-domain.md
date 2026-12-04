# Meta domain

A meta domain is a vault that sits above other vaults. Each member stays a
complete, separately operated domain with its own repository, agents and
conventions. The meta domain is the one place where all of them can be read
together, and where work that spans them is written down.

```bash
domain init hub --archetype meta
cd hub
domain meta add ../product-vault --group product
domain meta add ../sales-crm --group product
domain meta status
domain meta check
```

## The contract

1. **Members are read-only from the meta domain.** A member is changed only
   from a session opened in that member.
2. **Links are one-way.** The meta domain links into members; a member never
   links back and never depends on the meta domain existing.
3. **Member information stays in the member.** The meta domain summarises and
   links. It does not hold copies.

`domain meta check` enforces all three and exits non-zero on a violation.

## How members are embedded

Each member is registered in `domains.yaml` and exposed under
`domains/<slug>/`. Three mount modes exist:

| Mode | What it creates | Use it when |
|------|-----------------|-------------|
| `selective` (default) | A real directory holding one symlink per top-level entry of the member, minus dot-entries, `projects/`, `node_modules/`, `graphify-out/`, `_to_delete/` and runtime databases | Almost always |
| `root` | One symlink to the whole member | The member is small and holds nothing but notes |
| `none` | Nothing; the portal note links with `obsidian://` URIs | The member must not be readable from here |

Selective mounting is the default because a knowledge vault usually contains
far more than notes. One real vault measured during design held 38,286
Markdown files, of which about 570 were its own notes; the rest belonged to
cloned project repositories and their dependencies. Mounting the root would
have put all of them in the meta vault's index, graph and search.

The alternatives were considered and rejected:

- **Git submodules** tie the meta repository to every member's history and
  remote, and members often belong to different organisations.
- **Copying or syncing notes** breaks rule 3 and creates two sources of truth.
- **URI links only** keeps isolation but gives up search, graph and backlinks
  across members, which is the point of the meta vault.

Mounts are relative symlinks, so a directory of sibling vaults can be moved as
a unit. They are ignored by git. A symlink is a file to git, so the ignore
rule is `domains/*`, not `domains/*/`.

A new top-level entry in a member appears after `domain meta sync`. Sync only
ever creates or removes symlinks; it never writes inside a member.

## Layout

```
hub/
├── domains.yaml     registry of members
├── domains/         mounts (git-ignored)
├── atlas/           generated portal note per member, plus atlas/index.md
├── raw/             this vault's own sources
├── wiki/            this vault's own compiled knowledge (areas, concepts,
│                    entities, protocols, comparisons, glossary)
├── syntheses/       cross-domain analysis and reviews
├── inbox/           where new notes land
├── projects/        tooling repositories
└── output/          ephemeral results
```

`--personal` adds `self/` (plans, strategies, quick-fixes, reviews) and
`programs/`, for a meta domain that is also its owner's operating vault.
`--area NAME` (repeatable) creates a hub page in `wiki/areas/`.

Portal notes are regenerated between two HTML comment markers. Anything
written outside the markers is preserved.

## domains.yaml

```yaml
version: 1
mount_dir: domains
domains:
  - slug: product-vault
    path: ../product-vault      # relative to the meta domain
    name: Product Vault
    archetype: kb               # read from the member's domain.yaml
    group: product              # context area; groups the atlas
    description: ...
    mount: selective            # selective | root | none
    exclude: [scratch]          # extra top-level entries to leave unmounted
    sealed: true                # link-only: copying its content here is an error
    allow_backlinks:            # rare, deliberate exceptions to rule 2
      - wiki/ops/handoff.md
```

## What `domain meta check` verifies

| Check | Level | Meaning |
|-------|-------|---------|
| `missing-domain` | error | A registered member is not on disk |
| `not-mounted` | error | The mount is missing; run `domain meta sync` |
| `backlink` | error | A member note contains the meta domain's path, an `obsidian://` link to it, or a `../<meta>/` path |
| `tracked-member-content` | error | Something under `domains/` is tracked by the meta repository |
| `unknown-domain` | error | A meta note links into an unregistered member |
| `broken-link` | warning | A link into a member does not resolve |
| `copied-content` | warning; error if the member is `sealed` | A meta note is byte-identical to a member note |
| `dangling-link`, `stale-mount` | warning | Mounts are out of date |

## Safeguards in the generated vault

- `.obsidian/app.json` sets `alwaysUpdateLinks: false`, so renaming a note in
  the meta vault never rewrites files inside a member; new notes go to
  `inbox/`; new links use full paths, so a link into a member always names it.
- `.claude/settings.json` denies edits under `domains/`.
- `CLAUDE.md` and `AGENTS.md` state the contract for every agent.

## Limits

- Obsidian follows symlinks on desktop only. On mobile, use `mount: none`.
- Obsidian does not watch for new top-level entries behind a selective mount
  until `domain meta sync` has linked them.
- A member's own `CLAUDE.md` is visible through the mount. Agents should read
  it to learn the member's conventions, and must still not write there.
