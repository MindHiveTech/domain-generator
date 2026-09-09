# Workspace setup

This is the supported CLI process, including repairs of existing vaults.
The built-in scaffold is in `src/domain_generator/core/scaffold.py`.
No external template, account, or AI service is required for scaffolding.

## Install into an existing workspace

Requires Git and Python 3.10+. Check `python3 --version` first.
Run from the workspace root:

```bash
mkdir -p projects
git clone --branch main https://github.com/MindHiveTech/domain-generator.git projects/domain-generator
python3 -m venv projects/domain-generator/.venv
projects/domain-generator/.venv/bin/python -m pip install --upgrade pip
projects/domain-generator/.venv/bin/python -m pip install -e './projects/domain-generator[dev]'
projects/domain-generator/.venv/bin/domain convert .
projects/domain-generator/.venv/bin/domain validate
projects/domain-generator/.venv/bin/domain discover
```

Conversion creates missing folders even when metadata already exists.
It preserves existing files and appends missing Git ignore rules. Resolve invalid
metadata separately; conversion does not rewrite it. Existing `AGENTS.md` and
`CLAUDE.md` are retained: link them to `docs/wiki-workflow.md` if needed.

## Create a new workspace

With the installed CLI on your PATH:

```bash
domain init my-domain --description 'Shared project knowledge'
cd my-domain
domain validate
domain add-project https://github.com/your-org/your-project.git
```

Both commands enable the wiki by default. `domain init my-domain --no-wiki` and
`domain convert --no-wiki` skip adding it; they do not remove existing content.
The optional `--template` argument currently does not execute cookiecutter.

## Review the result

The domain keeps `docs/`, `content/`, `notes/`, and `projects/`. The wiki scaffold
adds `raw/`, `wiki/index.md`, `wiki/log.md`, `docs/wiki-workflow.md`, and `AGENTS.md`.
Read the generated maintenance rules before adding knowledge. Preserve legacy
paths and introduce links incrementally. The CLI scaffolds files; it does not
perform ingestion, semantic reviews, or automatic wiki updates.

Directory guides keep empty work areas present in Git. `.domain/.gitignore`
keeps the runtime directory present while excluding its contents. Project code
is ignored through `projects/*/`. Record URLs and restoration commands in
`projects/README.md`; project discovery itself reads local checkouts.

For vaults that exclude all of `projects/`, add `/projects/` to the vault ignore
rules and keep the catalog in `docs/projects.md` instead. Recreate the local
projects directory before validation on a fresh clone. The MindHive vault uses
this stricter boundary; no files under `projects/` belong in its source control.

## Verify and commit

Run `pytest` and `ruff check src/ tests/` from the generator repository with its
virtual environment activated. Tests include both default and opt-out setup,
conversion repeated without overwrites, and commit/clone/validate round trips.
`domain validate` checks the base domain structure; it is not a semantic wiki
linter. Review wiki links, citations, and unresolved claims separately.

Review changes in each repository. Commit explicit paths and push that
repository's branch. Never add the nested checkout to the parent's index.
When unrelated changes are staged, `git commit --only -- <task paths>` commits
only your listed paths. Do not run a blanket commit across someone else's work.

## MindHive adoption, 2026-09-09

The MindHive vault already had metadata and a project ignore rule but lacked
standard directories. Conversion previously returned early upon finding the
metadata. This repair path was exercised on that vault; validation passed and
project discovery found the independent domain-generator checkout. The vault's
legacy collections remained in place, with wiki navigation added around them.
