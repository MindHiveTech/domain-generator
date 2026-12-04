# {{ cookiecutter.domain_name }}

{{ cookiecutter.description }}

A meta domain: one vault that sees every member domain without merging them.

| Directory | Purpose |
|-----------|---------|
| `domains/` | Read-only symlink mounts of the member domains (git-ignored) |
| `atlas/` | One generated portal note per member, plus the map of all of them |
| `raw/` | Immutable sources that belong to this vault |
| `wiki/` | This vault's own compiled knowledge |
| `syntheses/` | Cross-domain analysis and periodic reviews |
{%- if cookiecutter.include_personal == "yes" %}
| `self/` | Plans, strategies, quick fixes and reviews |
| `programs/` | Material from programs joined |
{%- endif %}
| `inbox/` | Where new notes land before they are filed |
| `projects/` | Tooling repositories (independent git repos) |
| `output/` | Ephemeral results |

## Everyday commands

```bash
domain meta add ../some-vault --group some-area   # register and mount a member
domain meta status                                # every member at a glance
domain meta sync                                  # rebuild mounts and the atlas
domain meta check                                 # enforce one-way isolation
domain audit domains/some-vault                   # hygiene report for a member
```

Member content never enters this repository: `domains/*` is ignored, and
`domain meta check` fails if anything under it is tracked or if a member links back.
