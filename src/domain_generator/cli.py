"""Click CLI entry point."""

import click

from domain_generator import __version__
from domain_generator.commands.add_project import add_project
from domain_generator.commands.convert import convert
from domain_generator.commands.discover import discover
from domain_generator.commands.init import init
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
        domain init my-domain              # Create new domain
        domain discover                    # List projects
        domain sync --pull                 # Sync all projects
        domain status                      # Show domain status
        domain validate                    # Validate structure
    """
    if ctx.invoked_subcommand is None:
        click.echo(ctx.get_help())


# Register commands
cli.add_command(init)
cli.add_command(convert)
cli.add_command(add_project, name="add-project")
cli.add_command(discover)
cli.add_command(sync)
cli.add_command(status)
cli.add_command(validate)


if __name__ == "__main__":
    cli()
