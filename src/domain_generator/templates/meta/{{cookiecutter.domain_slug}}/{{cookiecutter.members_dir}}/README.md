# {{ cookiecutter.members_dir | capitalize }}
{% if cookiecutter.members_mode == "embedded" %}
Each subdirectory is a member domain registered in `../domains.yaml`. Members
are real folders, tracked by this repository: everything lives in one repo.

- Create a member with `domain meta new <name>`. It gets the standard vault
  layout and its own `domain.yaml`, so `domain` commands run inside it act on it.
- Work on a member from a session opened in its folder, following its CLAUDE.md.
- Link into a member with a full path, e.g. `[[{{ cookiecutter.members_dir }}/<slug>/wiki/concepts/x|x]]`.
- Nothing inside a member may link to this vault's own pages or to another
  member. `domain meta check` enforces it.
- A member holds no repository of its own. A project that must stay a separate
  repository is added with `domain add-project <url> --external`, which
  git-ignores it.
{% else %}
Each subdirectory is a mount of a member domain registered in `../domains.yaml`.
Mounts are symlinks, are ignored by git, and are rebuilt by `domain meta sync`.

- Read through a mount freely. Never write through one: a member domain is
  changed only from a session opened in that domain.
- Link into a member with a full path, e.g. `[[{{ cookiecutter.members_dir }}/<slug>/wiki/concepts/x|x]]`.
- Nothing inside a member may link back to this vault. `domain meta check` enforces it.
{% endif %}
