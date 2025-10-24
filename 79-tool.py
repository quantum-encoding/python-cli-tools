#!/usr/bin/env python3
"""
SQL Formatter - Format and beautify SQL queries

This tool formats SQL queries with support for pretty printing, minification, syntax highlighting,
and multiple SQL dialects. It uses sqlparse for parsing and rich for beautiful console output.

Features:
- Pretty print SQL with proper indentation and casing
- Minify SQL by removing unnecessary whitespace
- Syntax highlighting for better readability
- Support for multiple SQL dialects (MySQL, PostgreSQL, etc.)
- Input from file or stdin, output to file or stdout
- Progress indicators for large inputs
- Comprehensive error handling

Usage:
    python sql-formatter.py --help

Examples:
    # Pretty print from file
    python sql-formatter.py --input query.sql --dialect mysql

    # Minify and output to file
    python sql-formatter.py --input query.sql --minify --output minified.sql

    # Read from stdin, pretty print with highlighting
    cat query.sql | python sql-formatter.py --dialect postgresql

    # Format and highlight inline
    python sql-formatter.py --input query.sql --highlight
"""

import argparse
import sys
from rich.console import Console
from rich.panel import Panel
from rich.syntax import Syntax
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich import print as rprint
import sqlparse

console = Console()

def format_sql(sql, dialect='sql', pretty=True, minify=False):
    """Format SQL based on options."""
    if minify:
        return sqlparse.format(sql, dialect=dialect, strip_comments=True, strip_whitespace=True)
    else:
        return sqlparse.format(sql, dialect=dialect, reindent=True, keyword_case='upper')

def display_sql(formatted_sql, highlight=True):
    """Display SQL with optional highlighting."""
    if highlight:
        syntax = Syntax(formatted_sql, "sql", theme="monokai", line_numbers=False)
        console.print(syntax)
    else:
        console.print(formatted_sql)

def main():
    parser = argparse.ArgumentParser(
        description="Format and beautify SQL queries",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python sql-formatter.py --input query.sql --dialect mysql
  python sql-formatter.py --input query.sql --minify --output minified.sql
  cat query.sql | python sql-formatter.py --dialect postgresql
  python sql-formatter.py --input query.sql --highlight
        """
    )

    parser.add_argument('--input', '-i', help='Input SQL file (use - for stdin)', default='-')
    parser.add_argument('--output', '-o', help='Output file (use - for stdout)', default='-')
    parser.add_argument('--dialect', '-d', choices=['sql', 'mysql', 'postgresql', 'oracle', 'sqlite', 'mssql'],
                        default='sql', help='SQL dialect (default: sql)')
    parser.add_argument('--minify', action='store_true', help='Minify SQL (remove whitespace)')
    parser.add_argument('--highlight', action='store_true', default=True,
                        help='Enable syntax highlighting (default: enabled)')
    parser.add_argument('--verbose', '-v', action='store_true', help='Verbose output')

    args = parser.parse_args()

    # Mutually exclusive: pretty (default) vs minify
    if args.minify:
        pretty = False
    else:
        pretty = True

    try:
        # Read input
        if args.input == '-':
            sql = sys.stdin.read()
        else:
            with open(args.input, 'r') as f:
                sql = f.read()

        if not sql.strip():
            console.print("[yellow]Warning: Input SQL is empty[/yellow]")
            return

        # Show progress for large inputs
        show_progress = len(sql) > 10000
        if show_progress:
            with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}")) as progress:
                task = progress.add_task("Formatting SQL...", total=None)
                formatted_sql = format_sql(sql, args.dialect, pretty, args.minify)
                progress.update(task, completed=True)
        else:
            formatted_sql = format_sql(sql, args.dialect, pretty, args.minify)

        if args.verbose:
            console.print(Panel(f"Dialect: {args.dialect}\nMode: {'Minify' if args.minify else 'Pretty'}\nHighlight: {args.highlight}",
                                title="Options", border_style="blue"))

        # Write output
        if args.output == '-':
            display_sql(formatted_sql, args.highlight)
        else:
            with open(args.output, 'w') as f:
                f.write(formatted_sql)
            console.print(f"[green]Output written to {args.output}[/green]")

        console.print("[bold green]✓ SQL formatting complete![/bold green]")

    except FileNotFoundError:
        console.print(f"[bold red]Error: Input file '{args.input}' not found[/bold red]")
    except PermissionError:
        console.print(f"[bold red]Error: Permission denied for '{args.input}' or '{args.output}'[/bold red]")
    except sqlparse.exceptions.SQLParseError as e:
        console.print(f"[bold red]Error: Invalid SQL syntax - {e}[/bold red]")
    except Exception as e:
        console.print(f"[bold red]Error: {e}[/bold red]")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user[/yellow]")
    except Exception as e:
        console.print(f"[bold red]Unexpected error: {e}[/bold red]")