"""Rich console output helpers."""


from rich.console import Console
from rich.panel import Panel
from rich.syntax import Syntax
from rich.table import Table

# Shared console instance
console = Console()


def success(message: str) -> None:
    """Print a success message."""
    console.print(f"[green]+[/green] {message}")


def error(message: str) -> None:
    """Print an error message."""
    console.print(f"[red]-[/red] {message}")


def warning(message: str) -> None:
    """Print a warning message."""
    console.print(f"[yellow]![/yellow] {message}")


def info(message: str) -> None:
    """Print an info message."""
    console.print(f"[blue]i[/blue] {message}")


def print_table(
    title: str,
    columns: list[str],
    rows: list[list[str]],
    show_header: bool = True,
) -> None:
    """Print a Rich formatted table.

    Args:
        title: Table title
        columns: List of column names
        rows: List of rows, each row is a list of cell values
        show_header: Whether to show header row
    """
    table = Table(title=title, show_header=show_header)

    for column in columns:
        table.add_column(column, style="cyan")

    for row in rows:
        table.add_row(*row)

    console.print(table)


def print_panel(
    content: str, title: str = "", expand: bool = True, border_style: str = "blue"
) -> None:
    """Print a Rich panel.

    Args:
        content: Panel content
        title: Panel title
        expand: Whether to expand panel width
        border_style: Panel border style
    """
    panel = Panel(content, title=title, expand=expand, border_style=border_style)
    console.print(panel)


def print_code(code: str, language: str = "python", line_numbers: bool = True) -> None:
    """Print syntax-highlighted code.

    Args:
        code: Code content
        language: Programming language
        line_numbers: Whether to show line numbers
    """
    syntax = Syntax(code, language, line_numbers=line_numbers, word_wrap=True)
    console.print(syntax)
