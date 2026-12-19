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

Members come in one of two modes, chosen once when the meta domain is created:

| Mode | Members are | Repositories | Create a member with |
|------|-------------|--------------|----------------------|
| `linked` (default) | Separate vaults, mounted here through git-ignored symlinks | One per member, plus the meta domain's | `domain init`, then `domain meta add <path>` |
| `embedded` | Real folders inside the meta domain, tracked by it | One | `domain meta new <name>` |

Everything up to [Single-repo meta domains](#single-repo-meta-domains)
describes linked members. The contract is the same in both modes.

## The contract

1. **Members are read-only from the meta domain.** A member is changed only
   from a session opened in that member.
2. **Links are one-way.** The meta domain links into members; a member never
   links back and never depends on the meta domain existing.
3. **Member information stays in the member.** The meta domain summarises and
   links. It does not hold copies.

`domain meta check` enforces all three and exits non-zero on a violation.

## How linked members are mounted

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
mount_dir: domains              # folder that holds the members (--members-dir)
members: linked                 # linked | embedded; absent means linked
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

## Single-repo meta domains

Use embedded members when the whole thing should be one repository: one
clone, one history, one set of permissions. A typical case is a folder of
clients, each with the standard vault layout.

```bash
domain init hub --archetype meta --members embedded --members-dir clients
cd hub
domain meta new acme --group retail          # kb layout
domain meta new acme-sales --archetype crm   # crm layout
domain meta add ../old-vault --import        # copy an existing vault in
domain meta status
domain meta check
```

```
hub/                     one git repository, one Obsidian vault
├── domains.yaml         members: embedded, mount_dir: clients
├── clients/
│   ├── acme/            a complete kb vault: its own domain.yaml, CLAUDE.md,
│   │   ├── raw/  wiki/  content/  specs/  standards/  projects/  output/
│   └── acme-sales/      a crm vault
├── atlas/               generated portal note per member
├── wiki/  syntheses/  raw/  inbox/  projects/  output/
```

What changes compared with linked members:

- **A member is a folder, not a mount.** `domain meta sync` creates no
  symlinks and never removes a folder; it regenerates the atlas and reports
  member folders that are missing or not registered. A member's slug is its
  folder name.
- **Each member keeps its own `domain.yaml`**, so `domain` commands run from
  inside `clients/acme/` (`validate`, `ingest`, `index`, `log`, `audit`, ...)
  act on that member. Run `domain meta ...` from the meta domain's root.
- **A member has no repository and no `.obsidian/` of its own.** `domain meta
  new` creates neither, and `--import` leaves them behind, along with any
  nested repository (each one is reported).
- **A member's `projects/` is tracked.** `domain add-project <name> --template
  ...` creates a plain folder. Cloning or linking a repository is refused
  unless you pass `--external`, which keeps it as a repository of its own and
  adds it to the member's `.gitignore`. The meta domain's own top-level
  `projects/` still holds independent, git-ignored repositories.
- **`domain meta remove` only unregisters.** The folder stays where it is.
- **`mount`, `exclude` and `--slug` do not apply**, and `domain init --mount`
  is rejected.

The contract is enforced by path instead of by repository boundary:

| Check | Level | Meaning |
|-------|-------|---------|
| `nested-repo` | error | A member contains a `.git` that the meta repository does not ignore |
| `ignored-member` | error | A member folder is git-ignored, so it would not be tracked |
| `cross-member-link` | error | A member note links into another member (`[[clients/other/...]]`) |
| `backlink` | error | A member note links to a folder only the meta domain has (`[[atlas/...]]`, `[[syntheses/...]]`), or names the meta domain's path |
| `escapes-member` | error | A relative link (`../..`) in a member note resolves outside the member |

`missing-domain`, `unknown-domain`, `broken-link` and `copied-content` work as
they do for linked members. `tracked-member-content`, `not-mounted`,
`dangling-link` and `stale-mount` do not apply. `allow_backlinks` globs exempt
a note from the link checks, and `sealed` still makes copying an error.

Limits of this mode:

- Obsidian opens the meta domain as one vault, so a full-path link inside a
  member is written from the meta root: `[[clients/acme/wiki/concepts/x]]`.
  A link written as `[[wiki/concepts/x]]` resolves against the meta domain's
  own `wiki/`, and the check cannot tell that it was meant for the member.
- `domain discover` and `domain sync` find projects by their `.git`, so plain
  tracked project folders in a member are not listed. `--external` projects are.
- The generated `.claude/settings.json` does not deny edits under the members
  folder, because sessions opened inside a member must be able to write there.
  The rule that the root reads members and does not edit them is stated in
  `CLAUDE.md` and is not enforced mechanically.
- Members share the repository's access. If two members must not be readable
  by the same people, use linked members.
- The mode is set at creation. To convert, create a new meta domain in the
  other mode and bring members across (`--import` one way, `domain init` plus
  `domain meta add` the other).

## Safeguards in the generated vault

- `.obsidian/app.json` sets `alwaysUpdateLinks: false`, so renaming a note in
  the meta vault never rewrites files inside a member; new notes go to
  `inbox/`; new links use full paths, so a link into a member always names it.
- `.claude/settings.json` denies edits under the members folder (linked members only).
- `CLAUDE.md` and `AGENTS.md` state the contract for every agent.

## Limits

- Obsidian follows symlinks on desktop only. On mobile, use `mount: none`.
- Obsidian does not watch for new top-level entries behind a selective mount
  until `domain meta sync` has linked them.
- A member's own `CLAUDE.md` is visible through the mount. Agents should read
  it to learn the member's conventions, and must still not write there.
