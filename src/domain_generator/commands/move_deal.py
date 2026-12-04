"""domain move-deal command — move deals between pipeline stages."""

import shutil
from pathlib import Path
from typing import Optional

import click

from domain_generator.core.archetype import load_archetype_for_vault
from domain_generator.core.frontmatter import has_frontmatter, update_frontmatter
from domain_generator.core.versioning import is_v2_vault
from domain_generator.utils.console import error, info, success
from domain_generator.utils.paths import find_domain_root


@click.command("move-deal")
@click.argument("deal_file")
@click.option("--to", "target_stage", required=True, help="Target pipeline stage")
def move_deal(deal_file: str, target_stage: str) -> None:
    """Move a deal to a different pipeline stage.

    Moves the deal file and updates its frontmatter stage field.

    DEAL_FILE can be a relative path (pipeline/prospecting/acme.md)
    or just the filename (acme.md) — the tool will search all stages.

    \b
    Example:
        domain move-deal acme.md --to qualification
    """
    domain_path = find_domain_root(".")
    if not domain_path:
        error("Not in a domain directory (domain.yaml not found)")
        raise click.Abort()

    if not is_v2_vault(domain_path):
        error("move-deal requires a v2 vault.")
        raise click.Abort()

    schema = load_archetype_for_vault(domain_path)

    if not schema.has_pipeline:
        error(f"move-deal is not available for {schema.display_name} vaults.")
        raise click.Abort()

    pipeline_dir = domain_path / "pipeline"
    if not pipeline_dir.is_dir():
        error("pipeline/ directory not found")
        raise click.Abort()

    # Validate target stage
    target_dir = pipeline_dir / target_stage
    if not target_dir.is_dir():
        stages = [
            d.name for d in pipeline_dir.iterdir() if d.is_dir() and not d.name.startswith(".")
        ]
        error(f"Invalid stage: {target_stage}. Available: {', '.join(sorted(stages))}")
        raise click.Abort()

    # Find the deal file
    source_path = _find_deal(domain_path, pipeline_dir, deal_file)
    if not source_path:
        error(f"Deal not found: {deal_file}")
        info("Search looked in all pipeline stages")
        raise click.Abort()

    # Determine current stage
    current_stage = source_path.parent.name

    if current_stage == target_stage:
        info(f"Deal is already in {target_stage}")
        return

    # Move the file
    dest_path = target_dir / source_path.name
    if dest_path.exists():
        error(f"Deal already exists in {target_stage}: {source_path.name}")
        raise click.Abort()

    try:
        shutil.move(str(source_path), str(dest_path))

        # Update frontmatter stage field if present
        content = dest_path.read_text()
        if has_frontmatter(content):
            new_content = update_frontmatter(content, {"stage": target_stage})
            dest_path.write_text(new_content)

        # Log the action
        from datetime import datetime

        log_path = domain_path / "log.md"
        if log_path.exists():
            now = datetime.now().strftime("%Y-%m-%d %H:%M")
            entry = f"\n## [{now}] deal | Moved {source_path.stem} from {current_stage} to {target_stage}\n"  # noqa: E501
            with open(log_path, "a") as f:
                f.write(entry)

        success(f"Moved deal: {source_path.stem}")
        info(f"{current_stage} -> {target_stage}")

    except Exception as e:
        error(f"Move failed: {e}")
        raise click.Abort()


def _find_deal(domain_path: Path, pipeline_dir: Path, deal_ref: str) -> Optional[Path]:
    """Find a deal file by path or name."""
    # Try as relative path from domain root
    as_path = domain_path / deal_ref
    if as_path.is_file():
        return as_path

    # Try as relative path from pipeline/
    as_pipeline_path = pipeline_dir / deal_ref
    if as_pipeline_path.is_file():
        return as_pipeline_path

    # Search all stages by filename
    filename = Path(deal_ref).name
    if not filename.endswith(".md"):
        filename = filename + ".md"

    for stage_dir in sorted(pipeline_dir.iterdir()):
        if not stage_dir.is_dir() or stage_dir.name.startswith("."):
            continue
        candidate = stage_dir / filename
        if candidate.is_file():
            return candidate

    return None
