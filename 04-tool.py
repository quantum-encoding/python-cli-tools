#!/usr/bin/env python3
"""
Batch File Renamer - Rename multiple files with patterns, regex, and numbering

This tool allows batch renaming of files in a directory using regex patterns,
with support for preview mode, undo operations, and sequential numbering.

Features:
- Regex-based find and replace for renaming
- Preview mode to see changes before applying
- Undo support by reverting to original names (requires a log file)
- Sequential numbering with customizable padding

Usage Examples:
    # Preview renaming files matching pattern
    python batch-renamer.py --dir /path/to/files --pattern "*.txt" --find "old" --replace "new" --preview

    # Apply renaming with sequential numbering
    python batch-renamer.py --dir /path/to/files --pattern "*.jpg" --rename "photo_{n:03d}.jpg"

    # Undo last operation
    python batch-renamer.py --undo

    # Dry run to see what would happen
    python batch-renamer.py --dir /path/to/files --pattern "*.log" --find "^(.*)$" --replace "\\1_backup" --dry-run

Arguments:
    --dir: Directory containing files to rename (default: current directory)
    --pattern: Glob pattern to match files (e.g., "*.txt")
    --find: Regex pattern to find in filenames
    --replace: Replacement string for find (use \\1 for groups, etc.)
    --rename: Direct rename pattern with {n} for numbering
    --preview: Show preview without renaming
    --dry-run: Alias for --preview
    --undo: Undo the last rename operation (requires rename.log)
    --verbose: Enable verbose output
    --help: Show this help message

Notes:
- For regex, use Python's re module syntax.
- Sequential numbering uses {n} placeholder, e.g., "file_{n:02d}.jpg" for zero-padded numbers.
- Undo creates/uses a rename.log file in the directory to track changes.
- Progress bars are shown for operations on many files.
"""

import argparse
import glob
import os
import re
import shutil
from pathlib import Path
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn
from rich.table import Table
from rich.panel import Panel
from rich import print as rprint

console = Console()

LOG_FILE = "rename.log"

def load_log(dir_path):
    log_path = Path(dir_path) / LOG_FILE
    if log_path.exists():
        with open(log_path, 'r') as f:
            return [line.strip().split('|') for line in f if line.strip()]
    return []

def save_log(dir_path, changes):
    log_path = Path(dir_path) / LOG_FILE
    with open(log_path, 'w') as f:
        for old, new in changes:
            f.write(f"{old}|{new}\n")

def get_files(dir_path, pattern):
    path = Path(dir_path)
    return list(path.glob(pattern))

def preview_rename(files, find_pattern, replace_pattern, rename_pattern, verbose=False):
    table = Table(title="Preview of Changes")
    table.add_column("Original Name", style="cyan")
    table.add_column("New Name", style="green")
    changes = []
    if rename_pattern:
        for i, file_path in enumerate(files, start=1):
            new_name = rename_pattern.format(n=i)
            table.add_row(file_path.name, new_name)
            changes.append((file_path.name, new_name))
    else:
        for file_path in files:
            new_name = re.sub(find_pattern, replace_pattern, file_path.name)
            table.add_row(file_path.name, new_name)
            changes.append((file_path.name, new_name))
    console.print(table)
    return changes

def apply_rename(dir_path, changes, verbose=False):
    path = Path(dir_path)
    with Progress(
        SpinnerColumn(),
        BarColumn(),
        TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
        TextColumn("Renaming..."),
    ) as progress:
        task = progress.add_task("Renaming", total=len(changes))
        for old, new in changes:
            old_path = path / old
            new_path = path / new
            if verbose:
                console.print(f"[dim]Renaming {old} -> {new}[/dim]")
            shutil.move(str(old_path), str(new_path))
            progress.update(task, advance=1)
    save_log(dir_path, changes)
    console.print(Panel("[bold green]Renaming complete![/bold green]", border_style="green"))

def undo_rename(dir_path, verbose=False):
    changes = load_log(dir_path)
    if not changes:
        console.print("[yellow]No rename log found. Cannot undo.[/yellow]")
        return
    reversed_changes = [(new, old) for old, new in changes]
    path = Path(dir_path)
    with Progress(
        SpinnerColumn(),
        BarColumn(),
        TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
        TextColumn("Undoing..."),
    ) as progress:
        task = progress.add_task("Undoing", total=len(reversed_changes))
        for old, new in reversed_changes:
            old_path = path / old
            new_path = path / new
            if verbose:
                console.print(f"[dim]Undoing {old} -> {new}[/dim]")
            shutil.move(str(old_path), str(new_path))
            progress.update(task, advance=1)
    log_path = path / LOG_FILE
    if log_path.exists():
        log_path.unlink()
    console.print(Panel("[bold blue]Undo complete![/bold blue]", border_style="blue"))

def main():
    parser = argparse.ArgumentParser(
        description="Batch File Renamer",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )
    parser.add_argument('--dir', default='.', help='Directory to work in (default: current)')
    parser.add_argument('--pattern', required=True, help='Glob pattern for files (e.g., "*.txt")')
    parser.add_argument('--find', help='Regex to find in filenames')
    parser.add_argument('--replace', help='Replacement for find')
    parser.add_argument('--rename', help='Rename pattern with {n} for numbering')
    parser.add_argument('--preview', '--dry-run', action='store_true', help='Preview changes without applying')
    parser.add_argument('--undo', action='store_true', help='Undo last rename operation')
    parser.add_argument('--verbose', '-v', action='store_true', help='Verbose output')

    args = parser.parse_args()

    if args.undo:
        undo_rename(args.dir, args.verbose)
        return

    if not args.find and not args.replace and not args.rename:
        console.print("[bold red]Error: Must specify --find/--replace or --rename[/bold red]")
        return

    if (args.find and not args.replace) or (args.replace and not args.find):
        console.print("[bold red]Error: --find and --replace must be used together[/bold red]")
        return

    files = get_files(args.dir, args.pattern)
    if not files:
        console.print("[yellow]No files match the pattern.[/yellow]")
        return

    console.print(Panel(f"Found {len(files)} file(s) matching '{args.pattern}' in {args.dir}", title="Info", border_style="cyan"))

    changes = preview_rename(files, args.find, args.replace, args.rename, args.verbose)

    if args.preview:
        console.print("[bold blue]Preview mode - no changes applied.[/bold blue]")
    else:
        apply_rename(args.dir, changes, args.verbose)

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user[/yellow]")
    except Exception as e:
        console.print(f"[bold red]Error: {e}[/bold red]")