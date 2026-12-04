"""domain pipeline command — view and analyze the sales pipeline."""

import os
from datetime import datetime
from pathlib import Path

import click
from rich.table import Table

from domain_generator.core.archetype import load_archetype_for_vault
from domain_generator.core.frontmatter import extract_frontmatter
from domain_generator.core.versioning import is_v2_vault
from domain_generator.utils.console import console, error, info, success, warning
from domain_generator.utils.paths import find_domain_root


@click.command("pipeline")
@click.option("--stale", type=int, default=None, help="Highlight deals with no update in N days")
def pipeline(stale: int | None) -> None:
    """View the sales pipeline.

    Shows all deals grouped by stage with value, probability,
    and time-in-stage metrics.

    Use --stale N to highlight deals that haven't been updated
    in N or more days.
    """
    domain_path = find_domain_root(".")
    if not domain_path:
        error("Not in a domain directory (domain.yaml not found)")
        raise click.Abort()

    if not is_v2_vault(domain_path):
        error("Pipeline requires a v2 vault.")
        raise click.Abort()

    schema = load_archetype_for_vault(domain_path)

    if not schema.has_pipeline:
        error(f"Pipeline is not available for {schema.display_name} vaults.")
        raise click.Abort()

    pipeline_dir = domain_path / "pipeline"
    if not pipeline_dir.is_dir():
        error("pipeline/ directory not found")
        raise click.Abort()

    # Scan pipeline stages
    stages = _scan_pipeline(pipeline_dir)

    total_deals = sum(len(deals) for deals in stages.values())
    if total_deals == 0:
        info("Pipeline is empty")
        return

    # Build table
    table = Table(title="Sales Pipeline")
    table.add_column("Stage", style="blue")
    table.add_column("Deal", style="cyan")
    table.add_column("Company", style="white")
    table.add_column("Value", style="green", justify="right")
    table.add_column("Prob", style="yellow", justify="right")
    table.add_column("Days", style="magenta", justify="right")

    total_value = 0
    weighted_value = 0

    for stage_name in ["prospecting", "qualification", "proposal", "negotiation", "closed"]:
        deals = stages.get(stage_name, [])
        for i, deal in enumerate(deals):
            value = deal.get("value", 0) or 0
            prob = deal.get("probability", 0) or 0
            days = deal.get("days_in_stage", "?")

            total_value += value
            weighted_value += value * (prob / 100) if prob else 0

            value_str = f"${value:,.0f}" if value else "-"
            prob_str = f"{prob}%" if prob else "-"
            days_str = str(days)

            # Highlight stale deals
            row_style = None
            if stale and isinstance(days, int) and days >= stale:
                row_style = "bold red"
                days_str = f"{days} (!)"

            table.add_row(
                stage_name if i == 0 else "",
                deal.get("title", deal["filename"]),
                deal.get("company", "-"),
                value_str,
                prob_str,
                days_str,
                style=row_style,
            )

    console.print(table)

    # Summary
    info(
        f"Total: {total_deals} deal(s) | "
        f"Pipeline value: ${total_value:,.0f} | "
        f"Weighted: ${weighted_value:,.0f}"
    )


def _scan_pipeline(pipeline_dir: Path) -> dict[str, list[dict]]:
    """Scan all pipeline stages and extract deal metadata."""
    stages: dict[str, list[dict]] = {}

    for stage_dir in sorted(pipeline_dir.iterdir()):
        if not stage_dir.is_dir() or stage_dir.name.startswith("."):
            continue

        deals: list[dict] = []
        for md_file in sorted(stage_dir.glob("*.md")):
            if md_file.name.startswith("_") or md_file.name == ".gitkeep":
                continue

            deal: dict = {"filename": md_file.stem, "path": md_file}

            try:
                content = md_file.read_text()
                fm = extract_frontmatter(content)
                if fm:
                    deal["title"] = fm.get("title", md_file.stem)
                    deal["value"] = _parse_number(fm.get("value"))
                    deal["company"] = _extract_link_name(fm.get("company", ""))
                    deal["probability"] = _parse_number(fm.get("probability"))
                    deal["close_date"] = fm.get("close_date", "")

                    # Compute days in stage
                    updated = fm.get("updated")
                    if updated:
                        try:
                            updated_date = datetime.strptime(str(updated), "%Y-%m-%d")
                            deal["days_in_stage"] = (datetime.now() - updated_date).days
                        except ValueError:
                            deal["days_in_stage"] = _days_from_mtime(md_file)
                    else:
                        deal["days_in_stage"] = _days_from_mtime(md_file)
                else:
                    deal["title"] = md_file.stem
                    deal["days_in_stage"] = _days_from_mtime(md_file)
            except Exception:
                deal["title"] = md_file.stem
                deal["days_in_stage"] = "?"

            deals.append(deal)

        if deals:
            stages[stage_dir.name] = deals

    return stages


def _parse_number(value) -> int | float | None:
    """Parse a numeric value from frontmatter."""
    if value is None:
        return None
    try:
        return float(value)
    except (ValueError, TypeError):
        return None


def _extract_link_name(value: str) -> str:
    """Extract display name from a wikilink or return as-is."""
    if not value:
        return ""
    # Handle [[path/to/file.md]] or [[path|Display Name]]
    if "[[" in value:
        inner = value.split("[[", 1)[1].split("]]", 1)[0]
        if "|" in inner:
            return inner.split("|", 1)[1]
        # Extract filename without extension
        return Path(inner).stem
    return str(value)


def _days_from_mtime(path: Path) -> int:
    """Compute days since file was last modified."""
    mtime = datetime.fromtimestamp(os.path.getmtime(path))
    return (datetime.now() - mtime).days
