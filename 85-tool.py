#!/usr/bin/env python3
"""
Temp File Cleaner - Clean temporary files and caches

This tool safely removes temporary files and caches based on predefined safe patterns.
It supports dry runs, size estimates, and whitelisting for protection.

Features:
- Safe patterns: Predefined patterns for common temp files (*.tmp, *~, etc.)
- Size estimate: Calculates total space that can be freed
- Dry run: Shows what would be deleted without actually deleting
- Whitelist: Excludes specified files or directories

Usage:
    python temp-file-cleaner.py [options]

Examples:
    # Dry run on default directories
    python temp-file-cleaner.py --dry-run

    # Clean specific directory with custom patterns
    python temp-file-cleaner.py --dirs /tmp /home/user/.cache --patterns "*.log" "*.bak"

    # Estimate size only
    python temp-file-cleaner.py --estimate

    # Whitelist certain files
    python temp-file-cleaner.py --whitelist /tmp/important.log
"""

import argparse
import os
import shutil
from pathlib import Path
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn
from rich.table import Table
from rich.panel import Panel
from rich import print as rprint

console = Console()

# Safe patterns for temp files
DEFAULT_PATTERNS = ["*.tmp", "*~", "*.bak", "*.log", "*.cache", "*.pyc", "__pycache__"]

def get_files_to_clean(dirs, patterns, whitelist):
    """Scan directories for files matching patterns, excluding whitelist."""
    files = []
    whitelist_paths = set(Path(p).resolve() for p in whitelist)
    
    for dir_path in dirs:
        path = Path(dir_path)
        if not path.exists():
            console.print(f"[yellow]Warning: Directory {dir_path} does not exist[/yellow]")
            continue
        for pattern in patterns:
            for file_path in path.rglob(pattern):
                if file_path.is_file() and file_path.resolve() not in whitelist_paths:
                    files.append(file_path)
    return files

def calculate_size(files):
    """Calculate total size of files."""
    total_size = 0
    for file_path in files:
        try:
            total_size += file_path.stat().st_size
        except OSError:
            pass  # Skip if can't stat
    return total_size

def format_size(size):
    """Format size in human-readable format."""
    for unit in ['B', 'KB', 'MB', 'GB']:
        if size < 1024:
            return f"{size:.2f} {unit}"
        size /= 1024
    return f"{size:.2f} TB"

def main():
    parser = argparse.ArgumentParser(
        description="Clean temporary files and caches",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )
    
    parser.add_argument(
        '--dirs', 
        nargs='+', 
        default=['/tmp', os.path.expanduser('~/.cache')],
        help='Directories to clean (default: /tmp ~/.cache)'
    )
    parser.add_argument(
        '--patterns', 
        nargs='+', 
        default=DEFAULT_PATTERNS,
        help='File patterns to match (default: *.tmp *~ *.bak *.log *.cache *.pyc __pycache__)'
    )
    parser.add_argument(
        '--dry-run', 
        action='store_true', 
        help='Show what would be deleted without deleting'
    )
    parser.add_argument(
        '--estimate', 
        action='store_true', 
        help='Only estimate size, do not clean'
    )
    parser.add_argument(
        '--whitelist', 
        nargs='+', 
        default=[],
        help='Files or directories to exclude from cleaning'
    )
    
    args = parser.parse_args()
    
    console.print(Panel("[bold cyan]Temp File Cleaner[/bold cyan]", title="Starting", border_style="blue"))
    
    # Scan for files
    with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"), console=console) as progress:
        task = progress.add_task("Scanning directories...", total=None)
        files = get_files_to_clean(args.dirs, args.patterns, args.whitelist)
        progress.update(task, completed=True)
    
    if not files:
        console.print("[yellow]No files found to clean.[/yellow]")
        return
    
    # Calculate size
    total_size = calculate_size(files)
    
    # Show table of files
    table = Table(title="Files to Clean")
    table.add_column("Path", style="cyan", no_wrap=True)
    table.add_column("Size", style="green", justify="right")
    for file_path in files:
        try:
            size = file_path.stat().st_size
            table.add_row(str(file_path), format_size(size))
        except OSError:
            table.add_row(str(file_path), "N/A")
    console.print(table)
    
    console.print(f"[bold]Total estimated space: {format_size(total_size)}[/bold]")
    
    if args.estimate:
        return
    
    if not args.dry_run:
        confirm = input("Proceed with deletion? (y/N): ").lower().strip()
        if confirm != 'y':
            console.print("[yellow]Operation cancelled.[/yellow]")
            return
    
    # Delete files
    with Progress(BarColumn(), TextColumn("[progress.percentage]{task.percentage:>3.0f}%"), TextColumn("({task.completed}/{task.total})"), console=console) as progress:
        task = progress.add_task("Deleting files...", total=len(files))
        deleted_size = 0
        for file_path in files:
            try:
                if args.dry_run:
                    console.print(f"[dim]Would delete: {file_path}[/dim]")
                else:
                    file_path.unlink()
                    deleted_size += file_path.stat().st_size if file_path.exists() else 0  # Size before delete
                progress.update(task, advance=1)
            except OSError as e:
                console.print(f"[red]Failed to delete {file_path}: {e}[/red]")
                progress.update(task, advance=1)
    
    if not args.dry_run:
        console.print(f"[bold green]✓ Cleaned {len(files)} files, freed {format_size(deleted_size)} space![/bold green]")
    else:
        console.print("[bold blue]Dry run complete. No files deleted.[/bold blue]")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user[/yellow]")
    except Exception as e:
        console.print(f"[bold red]Error: {e}[/bold red]")