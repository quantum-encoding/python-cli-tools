#!/usr/bin/env python3
"""
Disk Usage Analyzer - Analyze disk usage with visual tree display

This tool analyzes disk usage in a specified directory, providing a visual tree display
of files and folders with their sizes. It supports sorting by size, filtering by file type,
and exporting reports to various formats.

Features:
- Tree visualization of directory structure with sizes
- Sort items by size (largest first)
- Filter files by type (e.g., *.py, *.txt)
- Export reports to JSON or CSV
- Progress bars for long operations
- Human-readable size formats

Usage:
    python disk-analyzer.py /path/to/directory [options]

Examples:
    python disk-analyzer.py --help
    python disk-analyzer.py /home/user/Documents --sort --depth 3
    python disk-analyzer.py /tmp --filter "*.log" --export report.json
    python disk-analyzer.py . --human-readable --verbose

Options:
    path                 Directory to analyze (default: current directory)
    --sort, -s           Sort items by size (descending)
    --filter TYPE        Filter files by type (e.g., *.py, image/*)
    --depth DEPTH        Maximum depth for tree display (default: unlimited)
    --export FILE        Export report to FILE (JSON or CSV)
    --human-readable     Display sizes in human-readable format (KB, MB, etc.)
    --verbose, -v        Verbose output
"""

import argparse
import os
import json
import csv
from pathlib import Path
from rich.console import Console
from rich.tree import Tree
from rich.table import Table
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich import print as rprint
from fnmatch import fnmatch

console = Console()

def human_readable_size(size_bytes):
    """Convert bytes to human-readable format."""
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if size_bytes < 1024.0:
            return f"{size_bytes:.1f}{unit}"
        size_bytes /= 1024.0
    return f"{size_bytes:.1f}PB"

def get_directory_size(path, filter_pattern=None, progress=None, task_id=None):
    """Recursively calculate directory size, optionally filtering files."""
    total_size = 0
    try:
        for entry in os.scandir(path):
            if entry.is_file():
                if filter_pattern and not fnmatch(entry.name, filter_pattern):
                    continue
                total_size += entry.stat().st_size
            elif entry.is_dir():
                total_size += get_directory_size(entry.path, filter_pattern, progress, task_id)
            if progress and task_id:
                progress.update(task_id, advance=1)
    except PermissionError:
        console.print(f"[yellow]Warning: Permission denied for {path}[/yellow]")
    return total_size

def build_tree(path, max_depth=None, filter_pattern=None, human_readable=False, sort=False):
    """Build a Rich Tree for directory visualization."""
    def add_node(node, current_path, depth):
        if max_depth is not None and depth > max_depth:
            return
        try:
            entries = list(os.scandir(current_path))
            if sort:
                # Sort by size descending, directories first if same size
                entries.sort(key=lambda e: (not e.is_dir(), - (e.stat().st_size if e.is_file() else get_directory_size(e.path, filter_pattern))), reverse=True)
            else:
                entries.sort(key=lambda e: (not e.is_dir(), e.name.lower()))

            for entry in entries:
                if entry.is_file():
                    if filter_pattern and not fnmatch(entry.name, filter_pattern):
                        continue
                    size = entry.stat().st_size
                    size_str = human_readable_size(size) if human_readable else f"{size} B"
                    node.add(f"[cyan]{entry.name}[/cyan] ({size_str})")
                elif entry.is_dir():
                    size = get_directory_size(entry.path, filter_pattern)
                    size_str = human_readable_size(size) if human_readable else f"{size} B"
                    sub_node = node.add(f"[green]{entry.name}[/green] ({size_str})")
                    add_node(sub_node, entry.path, depth + 1)
        except PermissionError:
            node.add("[yellow]Permission denied[/yellow]")

    tree = Tree(f"[bold blue]{Path(path).name}[/bold blue]")
    add_node(tree, path, 0)
    return tree

def collect_items_for_export(path, filter_pattern=None, human_readable=False, progress=None, task_id=None):
    """Collect directory items for export."""
    items = []
    def collect(current_path, parent=""):
        try:
            for entry in os.scandir(current_path):
                if entry.is_file():
                    if filter_pattern and not fnmatch(entry.name, filter_pattern):
                        continue
                    size = entry.stat().st_size
                    size_str = human_readable_size(size) if human_readable else size
                    items.append({
                        "type": "file",
                        "path": os.path.join(parent, entry.name),
                        "size": size_str
                    })
                elif entry.is_dir():
                    size = get_directory_size(entry.path, filter_pattern)
                    size_str = human_readable_size(size) if human_readable else size
                    items.append({
                        "type": "directory",
                        "path": os.path.join(parent, entry.name),
                        "size": size_str
                    })
                    collect(entry.path, os.path.join(parent, entry.name))
                if progress and task_id:
                    progress.update(task_id, advance=1)
        except PermissionError:
            pass
    collect(path)
    return items

def export_report(items, filename, format_type):
    """Export the report to file."""
    if format_type == "json":
        with open(filename, 'w') as f:
            json.dump(items, f, indent=4)
    elif format_type == "csv":
        with open(filename, 'w', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=["type", "path", "size"])
            writer.writeheader()
            writer.writerows(items)
    console.print(f"[green]Report exported to {filename}[/green]")

def main():
    parser = argparse.ArgumentParser(
        description="Analyze disk usage with visual tree display",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )
    parser.add_argument('path', nargs='?', default='.', help='Directory to analyze (default: current directory)')
    parser.add_argument('--sort', '-s', action='store_true', help='Sort items by size (descending)')
    parser.add_argument('--filter', help='Filter files by type (e.g., *.py)')
    parser.add_argument('--depth', type=int, help='Maximum depth for tree display')
    parser.add_argument('--export', help='Export report to FILE (supports JSON/CSV based on extension)')
    parser.add_argument('--human-readable', action='store_true', help='Display sizes in human-readable format')
    parser.add_argument('--verbose', '-v', action='store_true', help='Verbose output')

    args = parser.parse_args()

    path = Path(args.path).resolve()
    if not path.exists():
        console.print(f"[bold red]Error: Path {path} does not exist[/bold red]")
        return
    if not path.is_dir():
        console.print(f"[bold red]Error: {path} is not a directory[/bold red]")
        return

    console.print(Panel(f"Analyzing disk usage for: {path}", title="Disk Usage Analyzer", border_style="blue"))

    with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"), console=console) as progress:
        task = progress.add_task("[cyan]Scanning directory...", total=None)
        total_size = get_directory_size(str(path), args.filter, progress, task)
        progress.update(task, completed=True)

    size_str = human_readable_size(total_size) if args.human_readable else f"{total_size} B"
    console.print(f"[bold]Total size: {size_str}[/bold]")

    if args.verbose:
        console.print("[cyan]Building tree visualization...[/cyan]")
    tree = build_tree(str(path), args.depth, args.filter, args.human_readable, args.sort)
    console.print(tree)

    if args.export:
        format_type = "json" if args.export.endswith('.json') else "csv" if args.export.endswith('.csv') else "json"
        console.print(f"[cyan]Collecting items for export ({format_type})...[/cyan]")
        with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"), console=console) as progress:
            task = progress.add_task("[cyan]Collecting data...", total=None)
            items = collect_items_for_export(str(path), args.filter, args.human_readable, progress, task)
            progress.update(task, completed=True)
        export_report(items, args.export, format_type)

    console.print("[bold green]✓ Analysis complete![/bold green]")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user[/yellow]")
    except Exception as e:
        console.print(f"[bold red]Error: {e}[/bold red]")