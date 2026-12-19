# {{ cookiecutter.domain_name }}

{{ cookiecutter.description }}

A meta domain: one vault that sees every member domain without merging them.

| Directory | Purpose |
|-----------|---------|
{% if cookiecutter.members_mode == "embedded" %}| `{{ cookiecutter.members_dir }}/` | The member domains: real folders with the standard vault layout, tracked here |
{% else %}| `{{ cookiecutter.members_dir }}/` | Read-only symlink mounts of the member domains (git-ignored) |
{% endif %}| `atlas/` | One generated portal note per member, plus the map of all of them |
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
{% if cookiecutter.members_mode == "embedded" %}domain meta new acme --group some-area            # create a member in {{ cookiecutter.members_dir }}/
domain meta add ../some-vault --import            # copy an existing vault in
domain meta status                                # every member at a glance
domain meta sync                                  # regenerate the atlas
domain meta check                                 # enforce one-way isolation
domain audit {{ cookiecutter.members_dir }}/acme                   # hygiene report for a member
```

Everything lives in this one repository. `domain meta check` fails if a member
holds a repository of its own, or links to this vault's pages or another member.
{% else %}domain meta add ../some-vault --group some-area   # register and mount a member
domain meta status                                # every member at a glance
domain meta sync                                  # rebuild mounts and the atlas
domain meta check                                 # enforce one-way isolation
domain audit {{ cookiecutter.members_dir }}/some-vault                   # hygiene report for a member
```

Member content never enters this repository: `{{ cookiecutter.members_dir }}/*` is ignored, and
`domain meta check` fails if anything under it is tracked or if a member links back.
{% endif %}