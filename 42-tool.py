#!/usr/bin/env python3
"""
Line Sorter & Deduplicator - Sort and deduplicate lines in text files

This tool reads lines from an input text file, sorts them, removes duplicates if specified,
and writes the result to an output file or stdout. Supports case-insensitive sorting,
reverse order, and various sorting modes.

Features:
- Sort lines alphabetically (lexicographical)
- Sort lines numerically (if applicable)
- Deduplicate lines
- Reverse sort order
- Case-insensitive sorting
- Progress bars for large files
- Beautiful colored output using Rich library

Usage:
    python line-sorter.py -i input.txt -o output.txt --sort alpha --dedup --reverse --case-insensitive

Examples:
    # Sort alphabetically, deduplicate, reverse order, case insensitive
    python line-sorter.py -i file.txt -o sorted.txt --sort alpha --dedup --reverse --case-insensitive

    # Sort numerically, deduplicate
    python line-sorter.py -i numbers.txt --sort numeric --dedup

    # Read from stdin, write to stdout (omit -o)
    cat file.txt | python line-sorter.py --sort alpha --dedup

    # Help
    python line-sorter.py --help
"""

import argparse
import sys
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn
from rich.table import Table
from rich.panel import Panel
from rich import print as rprint

console = Console()


def read_lines(input_file):
    """Read lines from input file or stdin."""
    if input_file:
        try:
            with open(input_file, 'r', encoding='utf-8') as f:
                lines = f.readlines()
        except FileNotFoundError:
            raise FileNotFoundError(f"Input file '{input_file}' not found.")
        except PermissionError:
            raise PermissionError(f"Permission denied reading '{input_file}'.")
    else:
        lines = sys.stdin.readlines()
    return [line.rstrip('\n\r') for line in lines]


def write_lines(output_file, lines):
    """Write lines to output file or stdout."""
    if output_file:
        try:
            with open(output_file, 'w', encoding='utf-8') as f:
                f.writelines(line + '\n' for line in lines)
        except PermissionError:
            raise PermissionError(f"Permission denied writing to '{output_file}'.")
    else:
        for line in lines:
            print(line)


def sort_lines(lines, sort_mode, reverse, case_insensitive):
    """Sort lines based on mode."""
    if sort_mode == 'alpha':
        key_func = str.lower if case_insensitive else str
    elif sort_mode == 'numeric':
        def key_func(line):
            try:
                return float(line.strip()) if case_insensitive else float(line.strip())
            except ValueError:
                return float('inf')  # Non-numeric lines go to end
    else:
        raise ValueError(f"Unknown sort mode: {sort_mode}")
    
    return sorted(lines, key=key_func, reverse=reverse)


def deduplicate_lines(lines):
    """Remove duplicate lines while preserving order."""
    seen = set()
    result = []
    for line in lines:
        if line not in seen:
            seen.add(line)
            result.append(line)
    return result


def main():
    parser = argparse.ArgumentParser(
        description="Sort and deduplicate lines in text files",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python line-sorter.py -i input.txt -o output.txt --sort alpha --dedup --reverse --case-insensitive
  python line-sorter.py -i numbers.txt --sort numeric --dedup
  cat file.txt | python line-sorter.py --sort alpha --dedup
        """
    )

    parser.add_argument('-i', '--input', help='Input file (omit to read from stdin)')
    parser.add_argument('-o', '--output', help='Output file (omit to write to stdout)')
    parser.add_argument('--sort', choices=['alpha', 'numeric'], default='alpha',
                        help='Sort mode: alpha (default) or numeric')
    parser.add_argument('--dedup', action='store_true', help='Remove duplicate lines')
    parser.add_argument('--reverse', action='store_true', help='Reverse sort order')
    parser.add_argument('--case-insensitive', action='store_true', help='Case-insensitive sorting')
    parser.add_argument('-v', '--verbose', action='store_true', help='Verbose output')

    args = parser.parse_args()

    console.print(Panel("Line Sorter & Deduplicator", title="Starting", border_style="green"))

    try:
        # Read input
        with Progress(SpinnerColumn(), TextColumn("[cyan]Reading input...[/cyan]")) as progress:
            task = progress.add_task("Reading", total=1)
            lines = read_lines(args.input)
            progress.update(task, completed=1)

        if args.verbose:
            console.print(f"[blue]Read {len(lines)} lines.[/blue]")

        # Deduplicate if requested (before sorting to reduce work)
        if args.dedup:
            with Progress(SpinnerColumn(), TextColumn("[cyan]Deduplicating...[/cyan]")) as progress:
                task = progress.add_task("Deduplicating", total=len(lines))
                lines = deduplicate_lines(lines)
                progress.update(task, completed=len(lines))
            if args.verbose:
                console.print(f"[blue]After deduplication: {len(lines)} lines.[/blue]")

        # Sort
        with Progress(SpinnerColumn(), BarColumn(), TextColumn("[cyan]Sorting...[/cyan]")) as progress:
            task = progress.add_task("Sorting", total=len(lines))
            lines = sort_lines(lines, args.sort, args.reverse, args.case_insensitive)
            progress.update(task, completed=len(lines))

        # Write output
        with Progress(SpinnerColumn(), TextColumn("[cyan]Writing output...[/cyan]")) as progress:
            task = progress.add_task("Writing", total=1)
            write_lines(args.output, lines)
            progress.update(task, completed=1)

        # Summary table
        table = Table(title="Summary")
        table.add_column("Operation", style="cyan")
        table.add_column("Details", style="green")
        table.add_row("Input", f"{args.input or 'stdin'} ({len(lines)} lines)")
        table.add_row("Output", f"{args.output or 'stdout'}")
        table.add_row("Sort Mode", args.sort)
        table.add_row("Reverse", "Yes" if args.reverse else "No")
        table.add_row("Case Insensitive", "Yes" if args.case_insensitive else "No")
        table.add_row("Deduplicated", "Yes" if args.dedup else "No")
        console.print(table)

        console.print("[bold green]✓ Processing complete![/bold green]")

    except Exception as e:
        console.print(f"[bold red]Error: {e}[/bold red]")
        sys.exit(1)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user[/yellow]")
    except Exception as e:
        console.print(f"[bold red]Unexpected error: {e}[/bold red]")
        sys.exit(1)