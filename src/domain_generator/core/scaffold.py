"""Small, additive Markdown scaffolds shared by init and convert."""

from pathlib import Path


def scaffold_workspace(path: Path, *, wiki: bool = True) -> None:
    """Create portable directory guides without replacing existing content."""
    files = {
        "docs/README.md": "# Documentation\n\nKeep setup guides and specifications here.\n",
        "docs/templates/README.md": "# Templates\n\nKeep reusable document outlines here.\n",
        "content/README.md": "# Content\n\nKeep deliverables and publishing drafts here.\n",
        "notes/README.md": "# Notes\n\nKeep working notes and questions here.\n",
        "projects/README.md": (
            "# Projects\n\nEach child directory is an independent Git repository.\n"
            "Record repository URLs and clone instructions here. Commit and push inside\n"
            "each project separately; the parent ignores `projects/*/`.\n"
        ),
        ".domain/.gitignore": "*\n!.gitignore\n",
    }
    if wiki:
        files.update(
            {
                "raw/README.md": (
                    "# Sources\n\nPreserve evidence here. Record author, URL, and capture date.\n"
                    "Put interpretations in `wiki/`; do not rewrite source evidence.\n"
                ),
                "wiki/index.md": (
                    "# Wiki index\n\nAdd a link and short description for each new page.\n\n"
                    "- [Maintenance rules](../docs/wiki-workflow.md)\n"
                    "- [Change log](log.md)\n"
                ),
                "wiki/log.md": (
                    "# Wiki log\n\nAppend dated entries for ingestion, answers, and reviews.\n"
                    "Use headings like `## [YYYY-MM-DD] ingest | Source title`.\n"
                ),
                "docs/wiki-workflow.md": (
                    "# Wiki workflow\n\n"
                    "Inspired by [Karpathy's LLM Wiki]"
                    "(https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f).\n\n"
                    "Read `wiki/index.md` first. Write linked summaries with citations;\n"
                    "mark uncertainty and conflicting evidence. Update the index and append to\n"
                    "`wiki/log.md`. Answer from pages and sources; save useful synthesis.\n"
                    "Review for stale claims, broken links, and orphan pages.\n\n"
                    "Keep existing paths stable during adoption. Human notes belong in `notes/`,\n"
                    "deliverables in `content/`, and setup instructions in `docs/`.\n"
                    "Use relative Markdown links and descriptive filenames. Search locally before\n"
                    "adding infrastructure. Review diffs and commit only task-owned files.\n"
                ),
                "AGENTS.md": (
                    "# Workspace instructions\n\n"
                    "Follow [wiki maintenance rules](docs/wiki-workflow.md).\n"
                    "Read each project's own instructions before editing it.\n"
                ),
            }
        )
    for relative_path, content in files.items():
        destination = path / relative_path
        destination.parent.mkdir(parents=True, exist_ok=True)
        if not destination.exists():
            destination.write_text(content, encoding="utf-8")

    # Old generators ignored the entire runtime directory. Keep its placeholder
    # trackable so fresh clones retain the directory required by validation.
    gitignore = path / ".gitignore"
    existing = gitignore.read_text(encoding="utf-8")
    if "!/.domain/.gitignore" not in existing.splitlines():
        with gitignore.open("a", encoding="utf-8") as stream:
            stream.write(
                "\n# Preserve runtime directory without tracking its contents\n"
                "!/.domain/\n/.domain/*\n!/.domain/.gitignore\n"
            )
