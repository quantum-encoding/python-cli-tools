#!/usr/bin/env python3
"""
Duplicate File Finder - Find duplicate files using MD5/SHA256 hashing

This tool scans a directory recursively, groups files by size, then computes hashes
to identify duplicates. It supports size filtering, hash type selection, report
generation, and optional deletion of duplicates (keeping the first occurrence).

Features:
- Hash comparison using MD5 or SHA256
- Size filtering to skip small files
- Delete mode to remove duplicates (keeps the first file in each group)
- Report generation to a file or console output
- Beautiful colored output with progress bars using rich
- Comprehensive error handling

Usage:
    python duplicate-finder.py <directory> [options]

Examples:
    python duplicate-finder.py /home/user/documents --hash sha256 --min-size 1024 --verbose
    python duplicate-finder.py /tmp --delete --output duplicates.txt
    python duplicate-finder.py . --help
"""

import os
import hashlib
import argparse
from pathlib import Path
from collections import defaultdict
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn
from rich.table import Table
from rich.panel import Panel
from rich import print as rprint

console = Console()

def compute_hash(file_path: Path, hash_type: str) -> str:
    """Compute MD5 or SHA256 hash of a file."""
    hash_func = hashlib.md5 if hash_type == 'md5' else hashlib.sha256
    with open(file_path, 'rb') as f:
        h = hash_func()
        for chunk in iter(lambda: f.read(4096), b''):
            h.update(chunk)
    return h.hexdigest()

def find_duplicates(directory: str, hash_type: str, min_size: int, console: Console, verbose: bool) -> dict:
    """Find duplicate files by size and hash."""
    size_groups = defaultdict(list)
    
    # Phase 1: Scan files and group by size
    with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"), console=console) as progress:
        task = progress.add_task("Scanning files...", total=None)
        for root, dirs, files in os.walk(directory):
            for file in files:
                path = Path(root) / file
                try:
                    size = path.stat().st_size
                    if size >= min_size:
                        size_groups[size].append(path)
                except (OSError, PermissionError) as e:
                    if verbose:
                        console.print(f"[yellow]Warning: Skipping {path} - {e}[/yellow]")
                progress.update(task, advance=1)
    
    # Only process groups with potential duplicates
    hash_groups = defaultdict(list)
    total_files_to_hash = sum(len(paths) for paths in size_groups.values() if len(paths) > 1)
    
    if total_files_to_hash == 0:
        return {}
    
    # Phase 2: Hash files in groups with multiple files
    with Progress(SpinnerColumn(), BarColumn(), TextColumn("[progress.description]{task.description}"), console=console) as progress:
        task = progress.add_task("Hashing files...", total=total_files_to_hash)
        for size, paths in size_groups.items():
            if len(paths) > 1:
                for path in paths:
                    try:
                        hash_val = compute_hash(path, hash_type)
                        hash_groups[hash_val].append(path)
                        progress.update(task, advance=1)
                    except (OSError, PermissionError) as e:
                        if verbose:
                            console.print(f"[yellow]Warning: Skipping {path} - {e}[/yellow]")
    
    # Filter to only duplicates
    duplicates = {k: v for k, v in hash_groups.items() if len(v) > 1}
    return duplicates

def display_duplicates(duplicates: dict, console: Console):
    """Display duplicates in a rich table."""
    if not duplicates:
        console.print("[green]No duplicates found.[/green]")
        return
    
    table = Table(title="Duplicate Files", show_header=True, header_style="bold magenta")
    table.add_column("Hash", style="cyan", no_wrap=True)
    table.add_column("Count", style="yellow", justify="right")
    table.add_column("Files", style="green")
    
    for hash_val, files in duplicates.items():
        files_str = "\n".join(f"• {str(f)}" for f in files)
        table.add_row(hash_val, str(len(files)), files_str)
    
    console.print(table)

def generate_report(duplicates: dict, output_file: str, console: Console):
    """Generate a text report of duplicates."""
    try:
        with open(output_file, 'w') as f:
            f.write("Duplicate Files Report\n")
            f.write("=" * 50 + "\n\n")
            for hash_val, files in duplicates.items():
                f.write(f"Hash: {hash_val}\n")
                f.write(f"Duplicates: {len(files)}\n")
                for file in files:
                    f.write(f"  {file}\n")
                f.write("\n")
        console.print(f"[bold green]Report saved to {output_file}[/bold green]")
    except Exception as e:
        console.print(f"[bold red]Error generating report: {e}[/bold red]")

def delete_duplicates(duplicates: dict, console: Console):
    """Delete duplicate files, keeping the first in each group."""
    total_to_delete = sum(len(files) - 1 for files in duplicates.values())
    if total_to_delete == 0:
        console.print("[yellow]No files to delete.[/yellow]")
        return
    
    console.print(Panel(f"This will delete {total_to_delete} duplicate files, keeping the first in each group. Proceed? (y/N)", title="Confirm Deletion", border_style="red"))
    response = input().strip().lower()
    if response != 'y':
        console.print("[yellow]Deletion cancelled.[/yellow]")
        return
    
    deleted_count = 0
    with Progress(SpinnerColumn(), BarColumn(), TextColumn("[progress.description]{task.description}"), console=console) as progress:
        task = progress.add_task("Deleting duplicates...", total=total_to_delete)
        for files in duplicates.values():
            for file in files[1:]:  # Skip the first file
                try:
                    file.unlink()
                    deleted_count += 1
                    progress.update(task, advance=1)
                except (OSError, PermissionError) as e:
                    console.print(f"[yellow]Warning: Could not delete {file} - {e}[/yellow]")
    
    console.print(f"[bold green]Deleted {deleted_count} duplicate files.[/bold green]")

def main():
    parser = argparse.ArgumentParser(
        description="Find duplicate files using MD5/SHA256 hashing",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python duplicate-finder.py /home/user/docs --hash sha256 --min-size 1024
  python duplicate-finder.py /tmp --delete --output report.txt --verbose
        """
    )
    parser.add_argument('directory', help='Directory to scan for duplicates')
    parser.add_argument('--hash', choices=['md5', 'sha256'], default='md5', help='Hash algorithm to use (default: md5)')
    parser.add_argument('--min-size', type=int, default=0, help='Minimum file size in bytes to consider (default: 0)')
    parser.add_argument('--delete', action='store_true', help='Delete duplicate files (keeps the first occurrence)')
    parser.add_argument('--output', help='Output report to a file')
    parser.add_argument('--verbose', action='store_true', help='Enable verbose output for warnings')
    
    args = parser.parse_args()
    
    dir_path = Path(args.directory)
    if not dir_path.is_dir():
        console.print(f"[bold red]Error: '{args.directory}' is not a valid directory.[/bold red]")
        return
    
    console.print(Panel(f"Scanning directory: {args.directory}\nHash type: {args.hash}\nMin size: {args.min_size} bytes", title="Starting Duplicate Scan", border_style="blue"))
    
    duplicates = find_duplicates(args.directory, args.hash, args.min_size, console, args.verbose)
    
    display_duplicates(duplicates, console)
    
    if args.output:
        generate_report(duplicates, args.output, console)
    
    if args.delete:
        delete_duplicates(duplicates, console)
    
    console.print("[bold green]✓ Scan complete![/bold green]")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user.[/yellow]")
    except Exception as e:
        console.print(f"[bold red]Unexpected error: {e}[/bold red]")