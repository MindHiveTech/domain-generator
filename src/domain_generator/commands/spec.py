"""domain spec command — create specs from templates."""

import shutil
from datetime import datetime
from pathlib import Path
from typing import Optional

import click

from domain_generator.core.archetype import load_archetype_for_vault
from domain_generator.core.versioning import is_v2_vault
from domain_generator.utils.console import error, info, success, warning
from domain_generator.utils.paths import find_domain_root


TEMPLATE_MAP = {
    "prd": "PRD_TEMPLATE.md",
    "tdd": "TDD_TEMPLATE.md",
    "adr": "ADR_TEMPLATE.md",
    "plan": "PLAN_TEMPLATE.md",
    "requirements": "REQUIREMENTS_TEMPLATE.md",
    "checklist": "CHECKLIST_TEMPLATE.md",
}


@click.command("spec")
@click.argument("name")
@click.option(
    "--template",
    "-t",
    "template_type",
    required=True,
    type=click.Choice(sorted(TEMPLATE_MAP.keys())),
    help="Spec template to use",
)
@click.option("--author", default="", help="Author name")
def spec(name: str, template_type: str, author: str) -> None:
    """Create a new spec from a template.

    Copies a template from specs/templates/ to specs/active/ with
    the given name, replacing placeholder text.

    \b
    Templates: prd, tdd, adr, plan, requirements, checklist
    """
    domain_path = find_domain_root(".")
    if not domain_path:
        error("Not in a domain directory (domain.yaml not found)")
        raise click.Abort()

    if not is_v2_vault(domain_path):
        error("Spec command requires a v2 vault. Run 'domain migrate' first.")
        raise click.Abort()

    schema = load_archetype_for_vault(domain_path)

    if not schema.has_specs:
        error(f"Spec is not available for {schema.display_name} vaults.")
        raise click.Abort()

    templates_dir = domain_path / "specs" / "templates"
    active_dir = domain_path / "specs" / "active"

    if not templates_dir.is_dir():
        error("specs/templates/ directory not found")
        raise click.Abort()

    # Find the template file
    template_filename = TEMPLATE_MAP[template_type]
    template_path = templates_dir / template_filename
    if not template_path.exists():
        error(f"Template not found: specs/templates/{template_filename}")
        raise click.Abort()

    # Determine output path
    output_filename = f"{name}.md"
    output_path = active_dir / output_filename

    if output_path.exists():
        error(f"Spec already exists: specs/active/{output_filename}")
        raise click.Abort()

    # Ensure active directory exists
    active_dir.mkdir(parents=True, exist_ok=True)

    # Copy and customize
    today = datetime.now().strftime("%Y-%m-%d")
    content = template_path.read_text()

    # Replace common placeholders
    content = content.replace("[Name of Feature/Component]", name)
    content = content.replace("[Feature/Component Name]", name)
    content = content.replace("[Project Name]", name)
    content = content.replace("[Your Name]", author or "[Author]")
    content = content.replace("[YYYY-MM-DD]", today)

    # Set status to Draft
    content = content.replace(
        "[Draft | Review | Approved | Implemented]", "Draft"
    )
    content = content.replace(
        "[Proposed | Accepted | Deprecated | Superseded]", "Proposed"
    )

    # Auto-number ADRs
    if template_type == "adr":
        existing_adrs = list(active_dir.glob("*.md"))
        adr_num = len(existing_adrs) + 1
        content = content.replace("ADR-NNN", f"ADR-{adr_num:03d}")

    output_path.write_text(content)

    # Log the action
    log_path = domain_path / "log.md"
    if log_path.exists():
        now = datetime.now().strftime("%Y-%m-%d %H:%M")
        entry = f"\n## [{now}] spec | Created {name} from {template_type} template\n"
        with open(log_path, "a") as f:
            f.write(entry)

    success(f"Created spec: specs/active/{output_filename}")
    info(f"Template: {template_type}")
    if author:
        info(f"Author: {author}")
