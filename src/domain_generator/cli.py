"""Click CLI entry point."""

import click

from domain_generator import __version__
from domain_generator.commands.add_group import add_group
from domain_generator.commands.add_project import add_project
from domain_generator.commands.audit import audit_cmd, tidy_cmd
from domain_generator.commands.convert import convert
from domain_generator.commands.discover import discover
from domain_generator.commands.import_all import import_all
from domain_generator.commands.index_cmd import index_cmd
from domain_generator.commands.ingest import ingest
from domain_generator.commands.init import init
from domain_generator.commands.lint import lint
from domain_generator.commands.log_cmd import log_cmd
from domain_generator.commands.meta import meta
from domain_generator.commands.migrate import migrate
from domain_generator.commands.move_deal import move_deal
from domain_generator.commands.move_project import move_project
from domain_generator.commands.pipeline import pipeline
from domain_generator.commands.spec import spec
from domain_generator.commands.standards import standards
from domain_generator.commands.status import status
from domain_generator.commands.sync import sync
from domain_generator.commands.validate import validate


@click.group(invoke_without_command=True)
@click.version_option(version=__version__)
@click.option("--verbose", "-v", is_flag=True, help="Verbose output")
@click.pass_context
def cli(ctx: click.Context, verbose: bool) -> None:
    """Domain Generator - CLI tool for managing domain workspaces.

    Domains are Obsidian vaults that organize projects, documentation,
    content, and notes. Use this tool to initialize, manage, and sync
    projects within a domain.

    Examples:
        domain init my-vault               # Create new v2 vault
        domain discover                    # List projects
        domain sync --pull                 # Sync all projects
        domain status                      # Show domain status
        domain validate                    # Validate structure
        domain ingest article.md           # Ingest source material
        domain standards show              # Show standards files
        domain init hub --archetype meta   # Create a meta domain
        domain meta add ../other-vault     # Mount a member domain
        domain meta new acme               # Create a member in a single-repo meta domain
        domain audit                       # Hygiene report
    """
    if ctx.invoked_subcommand is None:
        click.echo(ctx.get_help())


# Register commands
cli.add_command(init)
cli.add_command(convert)
cli.add_command(migrate)
cli.add_command(add_project, name="add-project")
cli.add_command(add_group, name="add-group")
cli.add_command(move_project, name="move-project")
cli.add_command(import_all, name="import-all")
cli.add_command(discover)
cli.add_command(ingest)
cli.add_command(index_cmd, name="index")
cli.add_command(lint)
cli.add_command(move_deal, name="move-deal")
cli.add_command(pipeline)
cli.add_command(spec)
cli.add_command(log_cmd, name="log")
cli.add_command(sync)
cli.add_command(standards)
cli.add_command(status)
cli.add_command(validate)
cli.add_command(meta)
cli.add_command(audit_cmd, name="audit")
cli.add_command(tidy_cmd, name="tidy")


if __name__ == "__main__":
    cli()
