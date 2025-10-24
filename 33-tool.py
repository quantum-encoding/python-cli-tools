#!/usr/bin/env python3
"""
TODO Comment Finder - Find TODO, FIXME, HACK comments in codebase

This tool scans a specified directory (or current if none) for files containing
TODO, FIXME, HACK, or custom tags in comments. It supports file filtering by
extensions, grouping output by file or tag, and exporting results to JSON.

Features:
- Multiple tags support (default: TODO, FIXME, HACK)
- File filtering by extensions (default: .py, .js, .java, .cpp, .c, .h, .rs, .go, .ts)
- Grouped output (by file or tag)
- Export to JSON
- Beautiful colored output with Rich
- Progress bars for scanning
- Comprehensive error handling

Usage:
    python todo-finder.py [options] [path]

Examples:
    python todo-finder.py --help
    python todo-finder.py /path/to/project
    python todo-finder.py --tags TODO,FIXME --extensions .py,.js
    python todo-finder.py --group-by tag --export results.json
    python todo-finder.py --verbose --path /src
"""

import argparse
import json
import os
import re
from collections import defaultdict
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn
from rich.table import Table
from rich.panel import Panel
from rich import print as rprint

console = Console()

def find_comments_in_file(filepath, tags, comment_patterns):
    """Find comments with specified tags in a file."""
    results = []
    try:
        with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
            lines = f.readlines()
            for line_num, line in enumerate(lines, 1):
                stripped = line.strip()
                for pattern in comment_patterns:
                    if pattern.match(stripped):
                        for tag in tags:
                            if tag.upper() in stripped.upper():
                                results.append({
                                    'file': filepath,
                                    'line': line_num,
                                    'comment': stripped,
                                    'tag': tag.upper()
                                })
                                break
                        break
    except Exception as e:
        console.print(f"[bold red]Error reading {filepath}: {e}[/bold red]")
    return results

def get_comment_patterns():
    """Return regex patterns for common comment styles."""
    # Patterns for single-line comments
    patterns = [
        re.compile(r'^\s*#.*'),  # Python, Shell
        re.compile(r'^\s*//.*'),  # C++, Java, JS
        re.compile(r'^\s*--.*'),  # SQL, Lua
        re.compile(r'^\s*;.*'),  # Assembly, Lisp
        re.compile(r'^\s*\' .*'),  # VB
        re.compile(r'^\s*REM .*', re.IGNORECASE),  # Batch
    ]
    # For multi-line, it's trickier, but for simplicity, include /* */ but only if the tag is in it
    # Actually, to keep simple, just check if line starts with comment marker and contains tag
    return patterns

def scan_directory(path, extensions, tags, progress, task):
    """Scan directory for files and find comments."""
    all_results = []
    comment_patterns = get_comment_patterns()
    for root, dirs, files in os.walk(path):
        for file in files:
            if extensions and not any(file.endswith(ext) for ext in extensions):
                continue
            filepath = os.path.join(root, file)
            results = find_comments_in_file(filepath, tags, comment_patterns)
            all_results.extend(results)
            progress.update(task, advance=1)
    return all_results

def group_results(results, group_by):
    """Group results by file or tag."""
    if group_by == 'file':
        grouped = defaultdict(list)
        for res in results:
            grouped[res['file']].append(res)
    elif group_by == 'tag':
        grouped = defaultdict(list)
        for res in results:
            grouped[res['tag']].append(res)
    return grouped

def print_results(grouped, group_by):
    """Print results using Rich tables."""
    if not grouped:
        console.print("[yellow]No TODO comments found.[/yellow]")
        return

    if group_by == 'file':
        for file, items in grouped.items():
            table = Table(title=f"File: {file}", show_header=True, header_style="bold magenta")
            table.add_column("Line", style="cyan", justify="right")
            table.add_column("Tag", style="green")
            table.add_column("Comment", style="white")
            for item in items:
                table.add_row(str(item['line']), item['tag'], item['comment'])
            console.print(table)
    elif group_by == 'tag':
        for tag, items in grouped.items():
            table = Table(title=f"Tag: {tag}", show_header=True, header_style="bold magenta")
            table.add_column("File", style="cyan")
            table.add_column("Line", style="green", justify="right")
            table.add_column("Comment", style="white")
            for item in items:
                table.add_row(item['file'], str(item['line']), item['comment'])
            console.print(table)

def export_results(results, export_path):
    """Export results to JSON."""
    try:
        with open(export_path, 'w', encoding='utf-8') as f:
            json.dump(results, f, indent=2)
        console.print(f"[bold green]Results exported to {export_path}[/bold green]")
    except Exception as e:
        console.print(f"[bold red]Error exporting to {export_path}: {e}[/bold red]")

def main():
    parser = argparse.ArgumentParser(
        description="Find TODO, FIXME, HACK comments in codebase",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python todo-finder.py /path/to/project
  python todo-finder.py --tags TODO,FIXME --extensions .py,.js
  python todo-finder.py --group-by tag --export results.json
        """
    )
    parser.add_argument('path', nargs='?', default='.', help='Directory to scan (default: current)')
    parser.add_argument('--tags', default='TODO,FIXME,HACK', help='Comma-separated tags to search (default: TODO,FIXME,HACK)')
    parser.add_argument('--extensions', default='.py,.js,.java,.cpp,.c,.h,.rs,.go,.ts', help='Comma-separated file extensions (default: common code files)')
    parser.add_argument('--group-by', choices=['file', 'tag'], default='file', help='Group output by file or tag (default: file)')
    parser.add_argument('--export', help='Export results to JSON file')
    parser.add_argument('--verbose', '-v', action='store_true', help='Verbose output')

    args = parser.parse_args()

    # Parse arguments
    tags = [tag.strip().upper() for tag in args.tags.split(',')]
    extensions = [ext.strip() for ext in args.extensions.split(',')] if args.extensions else None
    path = args.path

    if not os.path.exists(path):
        console.print(f"[bold red]Error: Path '{path}' does not exist.[/bold red]")
        return

    console.print(Panel("TODO Comment Finder", title="Starting", border_style="blue"))

    # Count files for progress
    total_files = sum(1 for root, dirs, files in os.walk(path) for file in files if not extensions or any(file.endswith(ext) for ext in extensions))

    with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"), BarColumn(), TextColumn("[progress.percentage]{task.percentage:>3.0f}%")) as progress:
        task = progress.add_task("[cyan]Scanning files...", total=total_files)
        results = scan_directory(path, extensions, tags, progress, task)

    if args.verbose:
        console.print(f"[dim]Found {len(results)} comments in {total_files} files.[/dim]")

    if args.export:
        export_results(results, args.export)
    else:
        grouped = group_results(results, args.group_by)
        print_results(grouped, args.group_by)

    console.print("[bold green]✓ Scan complete![/bold green]")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user[/yellow]")
    except Exception as e:
        console.print(f"[bold red]Unexpected error: {e}[/bold red]")