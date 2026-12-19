# Workspace instructions

Read [CLAUDE.md](CLAUDE.md) first; it is the operating contract for every agent.

The three rules that are never bent:

{% if cookiecutter.members_mode == "embedded" %}1. Change a member in `{{ cookiecutter.members_dir }}/` only from a session opened in its folder.
2. Links go one way: from this vault into a member, never back, and never
   from one member to another.
{% else %}1. `{{ cookiecutter.members_dir }}/` is read-only. Change a member domain only from a session opened in it.
2. Links go one way: from this vault into a member, never back.
{% endif %}3. Do not copy member content here. Summarise, cite with a full-path link, and stop.

Run `domain meta check` before committing.
