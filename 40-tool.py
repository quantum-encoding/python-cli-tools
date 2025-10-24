#!/usr/bin/env python3
"""
Text Diff Viewer - Compare two text files with colored diff

This tool allows you to compare two text files and view the differences in various formats,
including side-by-side comparison, unified diff, and HTML export. It uses the rich library
for beautiful colored output and progress bars for long operations.

Features:
- Side-by-side diff with colored highlighting
- Unified diff with context lines
- HTML export for web viewing
- Configurable context lines
- Progress bars for file reading and processing

Usage:
    python text-differ.py file1.txt file2.txt [options]

Examples:
    # Basic side-by-side diff
    python text-differ.py old.txt new.txt --mode side-by-side

    # Unified diff with 5 context lines
    python text-differ.py old.txt new.txt --mode unified --context 5

    # Export to HTML
    python text-differ.py old.txt new.txt --html diff.html

    # Verbose output with progress
    python text-differ.py old.txt new.txt -v
"""

import argparse
import difflib
import os
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn
from rich.text import Text
from rich import print as rprint

console = Console()

def read_file_with_progress(filepath, progress, task_id):
    """Read file contents with progress bar."""
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        progress.update(task_id, completed=len(lines))
        return lines
    except FileNotFoundError:
        raise FileNotFoundError(f"File not found: {filepath}")
    except UnicodeDecodeError:
        raise UnicodeDecodeError(f"Unable to decode file: {filepath}")

def colorize_diff_line(line, mode='unified'):
    """Colorize a diff line based on its prefix."""
    if line.startswith('+'):
        return f"[bold green]{line}[/bold green]"
    elif line.startswith('-'):
        return f"[bold red]{line}[/bold red]"
    elif line.startswith('@@'):
        return f"[bold cyan]{line}[/bold cyan]"
    else:
        return line

def display_side_by_side(file1_lines, file2_lines, context=3):
    """Display side-by-side diff using rich table."""
    differ = difflib.SequenceMatcher(None, file1_lines, file2_lines)
    blocks = differ.get_matching_blocks()

    table = Table(title="Side-by-Side Diff", show_header=True, header_style="bold magenta")
    table.add_column("File 1", style="cyan", no_wrap=True, min_width=40)
    table.add_column("File 2", style="green", no_wrap=True, min_width=40)

    current_pos = 0
    for block in blocks:
        # Add context before the difference
        start = max(0, current_pos - context)
        end = min(len(file1_lines), current_pos + context)
        for i in range(start, end):
            if i < current_pos:
                table.add_row(f"{i+1}: {file1_lines[i].rstrip()}", f"{i+1}: {file2_lines[i].rstrip()}")

        # Add the differing block
        if block.size == 0:
            # Non-matching block
            for i in range(block.a, block.a + block.size):
                table.add_row(f"[bold red]{i+1}: {file1_lines[i].rstrip()}[/bold red]", "")
            for i in range(block.b, block.b + block.size):
                table.add_row("", f"[bold green]{i+1}: {file2_lines[i].rstrip()}[/bold green]")
        else:
            # Matching block
            for i in range(block.a, block.a + block.size):
                table.add_row(f"{i+1}: {file1_lines[i].rstrip()}", f"{i+1}: {file2_lines[i].rstrip()}")

        current_pos = block.a + block.size

    console.print(table)

def display_unified_diff(file1_lines, file2_lines, file1_name, file2_name, context=3):
    """Display unified diff with rich coloring."""
    diff = list(difflib.unified_diff(
        file1_lines, file2_lines,
        fromfile=file1_name, tofile=file2_name,
        lineterm='', n=context
    ))

    if not diff:
        console.print("[bold green]No differences found![/bold green]")
        return

    panel = Panel(
        "\n".join(colorize_diff_line(line) for line in diff),
        title=f"Unified Diff ({context} context lines)",
        border_style="blue"
    )
    console.print(panel)

def export_html(file1_lines, file2_lines, file1_name, file2_name, output_path):
    """Export diff to HTML file."""
    html_diff = difflib.HtmlDiff()
    html_content = html_diff.make_file(
        file1_lines, file2_lines,
        fromdesc=file1_name, todesc=file2_name,
        context=True, numlines=3
    )

    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(html_content)

    console.print(f"[bold green]HTML diff exported to {output_path}[/bold green]")

def main():
    parser = argparse.ArgumentParser(
        description="Compare two text files with colored diff",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python text-differ.py old.txt new.txt --mode side-by-side
  python text-differ.py old.txt new.txt --mode unified --context 5
  python text-differ.py old.txt new.txt --html diff.html
        """
    )

    parser.add_argument('file1', help='First file to compare')
    parser.add_argument('file2', help='Second file to compare')
    parser.add_argument(
        '--mode', choices=['side-by-side', 'unified'], default='unified',
        help='Diff display mode (default: unified)'
    )
    parser.add_argument(
        '--context', type=int, default=3,
        help='Number of context lines for unified diff (default: 3)'
    )
    parser.add_argument(
        '--html', metavar='OUTPUT_FILE',
        help='Export diff to HTML file'
    )
    parser.add_argument(
        '-v', '--verbose', action='store_true',
        help='Show progress bars and verbose output'
    )

    args = parser.parse_args()

    # Validate input files
    if not os.path.isfile(args.file1):
        console.print(f"[bold red]Error: File not found: {args.file1}[/bold red]")
        return
    if not os.path.isfile(args.file2):
        console.print(f"[bold red]Error: File not found: {args.file2}[/bold red]")
        return

    # Read files with progress
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
        console=console,
        disable=not args.verbose
    ) as progress:
        task1 = progress.add_task(f"Reading {args.file1}...", total=100)
        file1_lines = read_file_with_progress(args.file1, progress, task1)

        task2 = progress.add_task(f"Reading {args.file2}...", total=100)
        file2_lines = read_file_with_progress(args.file2, progress, task2)

        progress.update(task1, completed=100)
        progress.update(task2, completed=100)

    # Display diff
    if args.mode == 'side-by-side':
        display_side_by_side(file1_lines, file2_lines, args.context)
    elif args.mode == 'unified':
        display_unified_diff(file1_lines, file2_lines, args.file1, args.file2, args.context)

    # Export HTML if requested
    if args.html:
        export_html(file1_lines, file2_lines, args.file1, args.file2, args.html)

    console.print("[bold green]✓ Diff comparison complete![/bold green]")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user[/yellow]")
    except Exception as e:
        console.print(f"[bold red]Error: {e}[/bold red]")