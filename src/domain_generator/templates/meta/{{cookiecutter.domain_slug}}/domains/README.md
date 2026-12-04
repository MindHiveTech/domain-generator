# Domains

Each subdirectory is a mount of a member domain registered in `../domains.yaml`.
Mounts are symlinks, are ignored by git, and are rebuilt by `domain meta sync`.

- Read through a mount freely. Never write through one: a member domain is
  changed only from a session opened in that domain.
- Link into a member with a full path, e.g. `[[domains/<slug>/wiki/concepts/x|x]]`.
- Nothing inside a member may link back to this vault. `domain meta check` enforces it.
