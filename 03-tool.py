#!/usr/bin/env python3
"""
Smart File Organizer - Organize files into folders by type, date, or pattern

This CLI tool helps organize files in a directory based on different strategies:
- type: Organizes by file extension (e.g., Images, Documents).
- date: Organizes by modification date (e.g., YYYY-MM-DD folders).
- pattern: Uses custom regex patterns to group files into specified folders.

Features:
- Multiple strategies for organization.
- Dry run mode to preview changes without executing them.
- Undo log to revert operations.
- Custom rules via a JSON file for pattern-based organization.
- Beautiful colored output with progress bars and tables.
- Comprehensive error handling and verbose logging.

Usage:
    python file-organizer.py --directory /path/to/folder --strategy type --dry-run
    python file-organizer.py --directory /path/to/folder --strategy date --verbose
    python file-organizer.py --directory /path/to/folder --strategy pattern --custom-rules rules.json
    python file-organizer.py --undo --log-file operations.log

Custom Rules JSON Format (for --strategy pattern):
[
    {"pattern": "*.jpg", "folder": "Images"},
    {"pattern": "report_.*\\.pdf", "folder": "Reports"}
]

Examples:
    # Organize by type with dry run
    python file-organizer.py -d /home/user/Downloads -s type --dry-run

    # Organize by date with verbose output
    python file-organizer.py -d /home/user/Downloads -s date -v

    # Organize by custom patterns
    python file-organizer.py -d /home/user/Downloads -s pattern --custom-rules /path/to/rules.json

    # Undo previous operations
    python file-organizer.py --undo --log-file /path/to/operations.log
"""

import argparse
import os
import shutil
import json
import re
from pathlib import Path
from datetime import datetime
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn, TaskID
from rich.table import Table
from rich.panel import Panel
from rich import print as rprint

console = Console()

def get_file_type_category(extension: str) -> str:
    """Map file extension to a category folder."""
    categories = {
        'Images': ['jpg', 'jpeg', 'png', 'gif', 'bmp', 'tiff', 'webp'],
        'Videos': ['mp4', 'avi', 'mkv', 'mov', 'wmv', 'flv'],
        'Documents': ['pdf', 'doc', 'docx', 'txt', 'rtf', 'odt'],
        'Spreadsheets': ['xls', 'xlsx', 'csv'],
        'Presentations': ['ppt', 'pptx'],
        'Archives': ['zip', 'rar', 'tar', 'gz', '7z'],
        'Audio': ['mp3', 'wav', 'flac', 'aac'],
        'Code': ['py', 'js', 'html', 'css', 'java', 'cpp'],
        'Others': []
    }
    for category, exts in categories.items():
        if extension.lower() in exts:
            return category
    return 'Others'

def organize_by_type(file_path: Path) -> str:
    """Determine folder for type-based organization."""
    ext = file_path.suffix.lstrip('.')
    return get_file_type_category(ext)

def organize_by_date(file_path: Path) -> str:
    """Determine folder for date-based organization."""
    mtime = datetime.fromtimestamp(file_path.stat().st_mtime)
    return mtime.strftime('%Y-%m-%d')

def organize_by_pattern(file_path: Path, rules: list) -> str:
    """Determine folder for pattern-based organization."""
    for rule in rules:
        if re.match(rule['pattern'], file_path.name):
            return rule['folder']
    return 'Others'  # Default if no pattern matches

def load_custom_rules(file_path: str) -> list:
    """Load custom rules from JSON file."""
    try:
        with open(file_path, 'r') as f:
            return json.load(f)
    except Exception as e:
        raise ValueError(f"Failed to load custom rules: {e}")

def log_operation(log_file: Path, operation: dict):
    """Log an operation to the log file."""
    try:
        with open(log_file, 'a') as f:
            json.dump(operation, f)
            f.write('\n')
    except Exception as e:
        console.print(f"[bold red]Error logging operation: {e}[/bold red]")

def undo_operations(log_file: Path, dry_run: bool):
    """Undo operations from the log file."""
    if not log_file.exists():
        console.print("[bold red]Log file does not exist![/bold red]")
        return

    operations = []
    try:
        with open(log_file, 'r') as f:
            for line in f:
                operations.append(json.loads(line.strip()))
    except Exception as e:
        console.print(f"[bold red]Error reading log file: {e}[/bold red]")
        return

    console.print(Panel(f"Undoing {len(operations)} operations", title="Undo Mode", border_style="yellow"))

    with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"), BarColumn()) as progress:
        task = progress.add_task("Undoing...", total=len(operations))
        for op in reversed(operations):
            src = Path(op['to'])
            dst = Path(op['from'])
            if src.exists():
                if not dry_run:
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    shutil.move(str(src), str(dst))
                progress.update(task, description=f"Moved {src.name} back to {dst.parent.name}")
            else:
                console.print(f"[yellow]Skipped: {src} not found[/yellow]")
            progress.update(task, advance=1)

    if not dry_run:
        log_file.unlink()  # Remove log after undo
        console.print("[bold green]Undo complete![/bold green]")
    else:
        console.print("[cyan]Dry run: No changes made.[/cyan]")

def organize_files(directory: Path, strategy: str, dry_run: bool, log_file: Path, rules: list = None, verbose: bool = False):
    """Organize files in the directory."""
    if not directory.is_dir():
        raise ValueError("Provided path is not a directory")

    files = [f for f in directory.iterdir() if f.is_file()]
    if not files:
        console.print("[yellow]No files found to organize.[/yellow]")
        return

    console.print(Panel(f"Organizing {len(files)} files in {directory} using strategy: {strategy}", title="Organization", border_style="blue"))

    operations = []

    with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"), BarColumn()) as progress:
        task = progress.add_task("Scanning and organizing...", total=len(files))
        for file_path in files:
            if strategy == 'type':
                folder = organize_by_type(file_path)
            elif strategy == 'date':
                folder = organize_by_date(file_path)
            elif strategy == 'pattern':
                if not rules:
                    raise ValueError("Custom rules required for pattern strategy")
                folder = organize_by_pattern(file_path, rules)
            else:
                raise ValueError(f"Unknown strategy: {strategy}")

            target_dir = directory / folder
            target_path = target_dir / file_path.name

            # Handle duplicates
            counter = 1
            while target_path.exists():
                stem = file_path.stem
                suffix = file_path.suffix
                new_name = f"{stem}_{counter}{suffix}"
                target_path = target_dir / new_name
                counter += 1

            if not dry_run:
                target_dir.mkdir(exist_ok=True)
                shutil.move(str(file_path), str(target_path))

            op = {'from': str(file_path), 'to': str(target_path)}
            operations.append(op)
            log_operation(log_file, op)

            if verbose:
                progress.update(task, description=f"Moved {file_path.name} to {folder}/")
            progress.update(task, advance=1)

    if dry_run:
        console.print("[cyan]Dry run complete: No files moved.[/cyan]")
    else:
        console.print("[bold green]Organization complete![/bold green]")

    # Display summary table
    table = Table(title="Organization Summary")
    table.add_column("Strategy", style="cyan")
    table.add_column("Files Moved", style="green")
    table.add_column("Dry Run", style="yellow")
    table.add_row(strategy, str(len(operations)), str(dry_run))
    console.print(table)

def main():
    parser = argparse.ArgumentParser(
        description="Organize files into folders by type, date, or pattern",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )
    parser.add_argument('-d', '--directory', type=str, required=True, help='Directory to organize')
    parser.add_argument('-s', '--strategy', type=str, choices=['type', 'date', 'pattern'], required=True, help='Organization strategy')
    parser.add_argument('--dry-run', action='store_true', help='Preview changes without executing')
    parser.add_argument('--undo', action='store_true', help='Undo previous operations')
    parser.add_argument('--log-file', type=str, default='operations.log', help='Path to log file for operations')
    parser.add_argument('--custom-rules', type=str, help='Path to JSON file with custom rules (required for pattern strategy)')
    parser.add_argument('-v', '--verbose', action='store_true', help='Enable verbose output')

    args = parser.parse_args()

    log_file = Path(args.log_file)

    if args.undo:
        undo_operations(log_file, args.dry_run)
        return

    directory = Path(args.directory)
    rules = None
    if args.strategy == 'pattern':
        if not args.custom_rules:
            console.print("[bold red]Custom rules file required for pattern strategy![/bold red]")
            return
        rules = load_custom_rules(args.custom_rules)

    organize_files(directory, args.strategy, args.dry_run, log_file, rules, args.verbose)

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user[/yellow]")
    except Exception as e:
        console.print(f"[bold red]Error: {e}[/bold red]")