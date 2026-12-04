# Vault hygiene: audit and tidy

Vaults drift. Agents leave output folders, tools commit their runtime state,
backups pile up next to the vault, and links rot. `domain audit` reports the
drift; `domain tidy` fixes the part that is safe to fix automatically.

## The rule tidy follows

**Tidy never moves, renames or deletes a note.** In a working vault, paths are
an interface: skills, scheduled jobs, sync tools and other vaults refer to
files by path, and most wikilinks are path-qualified. A reorganisation that
looks tidy can break a nightly job silently. So tidy is limited to changes no
consumer can observe:

- create archetype subdirectories that are missing (with `.gitkeep`);
- add missing lines to `.gitignore`;
- untrack tool runtime state that was committed by mistake.

Everything else is reported with `fix: review`, for a person or the vault's
own agents to decide.

> Untracking keeps the file on disk in the checkout where tidy runs. Other
> checkouts lose the file when they pull the commit. Runtime state is
> regenerated, but copy anything you want to keep before pulling.

Tool *configuration* is left alone even when it sits beside runtime state:
`.claude-flow/config.yaml` and `.swarm/schema.sql` stay tracked;
`.claude-flow/metrics/` and `.playwright-mcp/` do not. Agent memory databases
(`memory.db`) are data: the audit reports them, tidy leaves them alone.

## Commands

```bash
domain audit                 # this domain
domain audit ../other-vault  # any directory, with or without domain.yaml
domain audit --report audit.md --all
domain tidy                  # dry run: show the plan
domain tidy --apply          # carry it out
domain tidy --apply --adopt  # also record today's layout as intentional
```

## What the audit checks

| Check | Fix | Meaning |
|-------|-----|---------|
| `undeclared-entry` | review | A top-level entry the archetype does not define |
| `missing-dir` | auto / review | A missing subdirectory is created; a missing top-level directory is never recreated |
| `gitignore-missing` | auto | An archetype ignore pattern is absent |
| `tracked-junk` | auto | Tool runtime state is tracked |
| `tracked-but-ignored` | review | Files are tracked although `.gitignore` excludes them |
| `tracked-sensitive` | review | A secret-looking or per-machine file is tracked |
| `duplicate-note` | review | Two notes are byte-identical |
| `broken-link` | review | A wikilink resolves to nothing |
| `absolute-path` | review | A note contains a home-directory path into this vault or a sibling; write `wiki/page.md` or `../<vault>/<path>` |
| `link-outside-vault` | review | A wikilink points above the vault root, which Obsidian cannot resolve |
| `immutable-changed` | review | A file under a write-once path (`raw/` by default) was modified or deleted after it was added |
| `stale-backup` | review | `<vault>.bak` beside the vault, or a backup directory inside it |
| `git-drift`, `git-dirty`, `git-stash` | none | Branch state worth knowing before a migration |

It also reports, per top-level folder, how many notes have no inbound link
and how many have valid frontmatter.

## Linking rules the audit enforces

A vault is an Obsidian graph, so references follow Obsidian's rules:

- Inside a vault, link with a wikilink, written from the vault root
  (`[[wiki/concepts/x]]`) or relative to the note. Never an absolute
  filesystem path: it breaks when the vault moves and is not a graph edge.
- A sibling vault is cited as plain text, `../<vault>/<path>`. A wikilink
  cannot leave the vault, so do not write one.
- A meta domain reaches its members through its mounts, which are inside its
  root: `[[domains/<slug>/wiki/concepts/x]]`.

## Declaring what is intentional

A vault that has grown its own structure says so in `domain.yaml`:

```yaml
hygiene:
  declared: [ops, crm, commitments.md]   # extra top-level entries that belong
  absent: [pipeline]                     # archetype directories not used here
  protected: [raw, crm]                  # paths tidy must never touch
  immutable: [raw, research/captures]    # write-once paths (default: raw)
  mirrors: ['research/work/*/final/*']   # copies that are meant to exist
```

`mirrors` keeps a deliberate delivery copy out of `duplicate-note`.
`declared` silences `undeclared-entry`. `absent` silences `missing-dir` and is
honoured by `domain validate`. `--adopt` writes both from the current state;
review what it wrote, and remove anything that is really a leftover so the
audit keeps reporting it.

## Migrating an existing vault

1. `git fetch`, then make sure the branch is neither ahead nor behind. Do not
   tidy a diverged branch.
2. Work in a separate worktree so running agents are not disturbed:
   `git worktree add ../.worktrees/<vault>-hygiene -b chore/hygiene origin/main`.
3. `domain audit . --report /tmp/audit.md --all` and read it.
4. Add a `hygiene` block by hand, or with `domain tidy --apply --adopt` and
   then prune it.
5. `domain tidy --apply`, review `git diff --cached`, commit.
6. Re-run `domain audit`; the auto-fixable findings should be gone.
7. Open a pull request. Merge when no agent is mid-write.

Findings marked `review` become ordinary, individually reviewed changes
afterwards, made by whoever owns that part of the vault.
