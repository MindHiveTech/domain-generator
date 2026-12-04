"""domain audit and domain tidy - vault hygiene."""

import sys
from datetime import date
from pathlib import Path

import click
from rich.markup import escape
from rich.table import Table

from domain_generator.core.hygiene import (
    AuditReport,
    _family,
    adopt_layout,
    apply_tidy,
    audit,
    plan_tidy,
)
from domain_generator.utils.console import console, error, info, success, warning
from domain_generator.utils.paths import find_domain_root

_MAX_ROWS = 40


def _resolve_root(path: str) -> Path:
    start = Path(path).resolve()
    if not start.is_dir():
        error(f"Not a directory: {start}")
        raise click.Abort()
    if (start / "domain.yaml").exists() or path != ".":
        return start  # an explicit path may be an unmanaged vault
    root = find_domain_root(start)
    if not root:
        error("Not in a domain directory (domain.yaml not found); pass a path to audit it anyway")
        raise click.Abort()
    return Path(root)


def render_markdown(report: AuditReport) -> str:
    """Render an audit report as Markdown."""
    lines = [
        f"# Hygiene audit - {report.root.name}",
        "",
        f"- Date: {date.today().isoformat()}",
        f"- Archetype: `{report.archetype}`",
        f"- Notes scanned: {report.notes}",
        "",
        "## Summary",
        "",
        "| Check | Findings |",
        "|---|---|",
    ]
    for code, count in report.summary().items():
        lines.append(f"| {code} | {count} |")
    lines += [
        "",
        "## Notes without inbound links",
        "",
        "| Folder | Notes | Orphans |",
        "|---|---|---|",
    ]
    for folder, (total, orphaned) in sorted(report.orphans_by_folder.items()):
        lines.append(f"| {folder} | {total} | {orphaned} |")
    lines += [
        "",
        "## Frontmatter coverage",
        "",
        "| Folder | Notes | With frontmatter |",
        "|---|---|---|",
    ]
    for folder, (total, have) in sorted(report.frontmatter_by_folder.items()):
        lines.append(f"| {folder} | {total} | {have} |")
    lines += [
        "",
        "## Findings",
        "",
        "| Level | Check | Path | Detail | Fix |",
        "|---|---|---|---|---|",
    ]
    for f in report.findings:
        detail = f.message.replace("|", "\\|")
        lines.append(f"| {f.level} | {f.code} | `{f.path}` | {detail} | {f.fix} |")
    return "\n".join(lines) + "\n"


@click.command("audit")
@click.argument("path", default=".", required=False)
@click.option("--report", "report_path", default=None, help="Also write a Markdown report here")
@click.option("--all", "show_all", is_flag=True, help="List every finding (default: first 40)")
@click.option("--strict", is_flag=True, help="Exit non-zero on warnings as well as errors")
def audit_cmd(path: str, report_path: str | None, show_all: bool, strict: bool) -> None:
    """Report layout drift, duplicates, broken links and git hygiene.

    Read-only. Works on any domain, v1 or v2, including a member domain
    reached through a meta domain's mount.
    """
    root = _resolve_root(path)
    report = audit(root)

    summary = Table(title=f"Hygiene audit: {root.name} ({report.archetype}, {report.notes} notes)")
    summary.add_column("Check", style="cyan")
    summary.add_column("Findings", justify="right")
    for code, count in report.summary().items():
        summary.add_row(code, str(count))
    console.print(summary)

    orphans = Table(title="Notes without inbound links")
    for column in ("Folder", "Notes", "Orphans", "With frontmatter"):
        orphans.add_column(column)
    for folder, (total, orphaned) in sorted(report.orphans_by_folder.items()):
        have = report.frontmatter_by_folder.get(folder, (total, 0))[1]
        orphans.add_row(folder, str(total), str(orphaned), str(have))
    console.print(orphans)

    shown = report.findings if show_all else report.findings[:_MAX_ROWS]
    if shown:
        table = Table(title="Findings")
        for column in ("Level", "Check", "Path", "Detail", "Fix"):
            table.add_column(column, overflow="fold")
        for f in shown:
            table.add_row(f.level, f.code, escape(f.path), escape(f.message), f.fix)
        console.print(table)
        if len(shown) < len(report.findings):
            info(f"{len(report.findings) - len(shown)} more; use --all or --report FILE")

    if report_path:
        target = Path(report_path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(render_markdown(report), encoding="utf-8")
        info(f"Report written to {target}")

    errors = sum(1 for f in report.findings if f.level == "error")
    warnings = sum(1 for f in report.findings if f.level == "warning")
    if not errors and not warnings:
        success("No hygiene issues found")
    else:
        warning(f"{errors} error(s), {warnings} warning(s)")
    if errors or (strict and warnings):
        sys.exit(1)


@click.command("tidy")
@click.argument("path", default=".", required=False)
@click.option("--apply", "do_apply", is_flag=True, help="Carry out the plan (default: dry run)")
@click.option(
    "--adopt",
    is_flag=True,
    help="Record current undeclared top-level entries as intentional in domain.yaml",
)
def tidy_cmd(path: str, do_apply: bool, adopt: bool) -> None:
    """Apply the hygiene fixes that cannot disturb anyone working in the vault.

    Tidy creates missing directories, completes .gitignore, and untracks
    tool state that was committed by mistake (the files stay on disk). It
    never moves, renames or deletes notes: agents and skills depend on paths.
    Everything else in 'domain audit' is left for a person to decide.

    Run it on a branch and review the diff before merging.
    """
    root = _resolve_root(path)
    report = audit(root)
    actions = plan_tidy(report)
    undeclared = sorted({f.path for f in report.findings if f.code == "undeclared-entry"})
    absent = sorted(
        {f.path for f in report.findings if f.code == "missing-dir" and f.fix != "auto"}
    )

    if not actions and not (adopt and (undeclared or absent)):
        success("Nothing to tidy")
        return

    counts: dict[str, int] = {}
    for action in actions:
        counts[action.kind] = counts.get(action.kind, 0) + 1
    table = Table(title="Tidy plan" + ("" if do_apply else " (dry run)"))
    table.add_column("Action", style="cyan")
    table.add_column("Target", overflow="fold")
    table.add_column("Detail")
    for action in [a for a in actions if a.kind != "untrack"]:
        table.add_row(action.kind, escape(action.target), action.detail)
    families: dict[str, int] = {}
    for action in actions:
        if action.kind == "untrack":
            key = _family(action.target)
            families[key] = families.get(key, 0) + 1
    for key, count in sorted(families.items()):
        table.add_row("untrack", key, f"{count} file(s), kept on disk")
    if adopt:
        for name in undeclared:
            table.add_row("adopt", name, "add to hygiene.declared")
        for name in absent:
            table.add_row("adopt", name, "add to hygiene.absent")
    console.print(table)

    if not do_apply:
        info("Dry run. Re-run with --apply on a branch to make these changes.")
        return

    done = apply_tidy(root, actions)
    if adopt:
        adopted = adopt_layout(root, report)
        if adopted:
            info(f"Recorded {len(adopted)} layout decision(s) under hygiene in domain.yaml")
    success(
        f"Tidied: {done['mkdir']} director(ies), {done['gitignore']} ignore line(s), "
        f"{done['untrack']} file(s) untracked"
    )
    info("Review with 'git status' and 'git diff --cached', then commit.")
