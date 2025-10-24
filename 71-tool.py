#!/usr/bin/env python3
"""
Folder Synchronizer - Sync folders with diff detection

This tool synchronizes two folders, detecting differences based on modification time and size.
It supports bidirectional syncing, dry runs, deletion of extra files, and exclusion patterns.

Features:
- Bidirectional syncing: Sync changes in both directions (source to destination and vice versa).
- Dry run: Preview changes without applying them.
- Delete sync: Remove files in destination (and source if bidirectional) that don't exist in the other.
- Exclude patterns: Skip files matching specified patterns (supports wildcards like *.tmp).

Usage:
    python folder-sync.py SOURCE DEST [options]

Examples:
    # Unidirectional sync from src to dest, with dry run
    python folder-sync.py /path/to/src /path/to/dest --dry-run

    # Bidirectional sync with deletion of extras
    python folder-sync.py /path/to/src /path/to/dest --bidirectional --delete

    # Exclude .tmp files and sync bidirectionally
    python folder-sync.py /path/to/src /path/to/dest --bidirectional --exclude "*.tmp" --exclude "cache/*"
"""

import argparse
import os
import shutil
import fnmatch
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn
from rich.table import Table
from rich.panel import Panel
from rich import print as rprint

console = Console()

def get_files(root, exclude_patterns):
    """Get all files in root with relative paths, excluding patterns."""
    files = {}
    for dirpath, dirnames, filenames in os.walk(root):
        rel_dir = os.path.relpath(dirpath, root)
        if rel_dir == '.':
            rel_dir = ''
        for f in filenames:
            rel_path = os.path.join(rel_dir, f) if rel_dir else f
            if any(fnmatch.fnmatch(rel_path, pat) for pat in exclude_patterns):
                continue
            full_path = os.path.join(dirpath, f)
            try:
                stat = os.stat(full_path)
                files[rel_path] = {'mtime': stat.st_mtime, 'size': stat.st_size, 'path': full_path}
            except OSError as e:
                console.print(f"[yellow]Warning: Could not stat {full_path}: {e}[/yellow]")
    return files

def collect_actions(src_files, dst_files, src_root, dst_root, delete):
    """Collect copy and delete actions."""
    copies = []
    deletes = []
    for rel, info in src_files.items():
        dst_path = os.path.join(dst_root, rel)
        dst_info = dst_files.get(rel)
        if dst_info is None or dst_info['mtime'] != info['mtime'] or dst_info['size'] != info['size']:
            copies.append((info['path'], dst_path, rel))
    if delete:
        for rel in dst_files:
            if rel not in src_files:
                deletes.append((os.path.join(dst_root, rel), rel))
    return copies, deletes

def execute_sync(copies, deletes, dry_run):
    """Execute or simulate sync actions."""
    actions = copies + deletes
    if not actions:
        console.print("[green]No changes needed.[/green]")
        return
    if dry_run:
        console.print(Panel("Dry run - no changes will be made", title="Dry Run Mode", border_style="yellow"))
        for src, dst, rel in copies:
            console.print(f"[cyan]Would copy: {rel} → {dst}[/cyan]")
        for path, rel in deletes:
            console.print(f"[red]Would delete: {rel}[/red]")
    else:
        console.print(Panel("Applying changes", title="Syncing", border_style="green"))
        with Progress(SpinnerColumn(), BarColumn(), TextColumn("[progress.percentage]{task.percentage:>3.0f}%")) as progress:
            task = progress.add_task("Syncing...", total=len(actions))
            for src, dst, rel in copies:
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.copy2(src, dst)
                console.print(f"[green]Copied: {rel}[/green]")
                progress.update(task, advance=1)
            for path, rel in deletes:
                try:
                    if os.path.isfile(path):
                        os.remove(path)
                    elif os.path.isdir(path):
                        shutil.rmtree(path)
                    console.print(f"[red]Deleted: {rel}[/red]")
                except OSError as e:
                    console.print(f"[yellow]Warning: Could not delete {rel}: {e}[/yellow]")
                progress.update(task, advance=1)
        console.print("[bold green]Sync complete![/bold green]")

def sync_folders(src, dst, exclude_patterns, dry_run, delete, bidirectional):
    """Main sync logic."""
    if not os.path.isdir(src):
        raise ValueError(f"Source {src} is not a directory")
    if not os.path.isdir(dst):
        raise ValueError(f"Destination {dst} is not a directory")
    
    console.print(Panel(f"Syncing {src} ↔ {dst}" if bidirectional else f"Syncing {src} → {dst}", title="Folder Sync", border_style="blue"))
    
    src_files = get_files(src, exclude_patterns)
    dst_files = get_files(dst, exclude_patterns)
    
    if bidirectional:
        # Sync src to dst
        copies1, deletes1 = collect_actions(src_files, dst_files, src, dst, delete)
        # Sync dst to src
        copies2, deletes2 = collect_actions(dst_files, src_files, dst, src, delete)
        copies = copies1 + copies2
        deletes = deletes1 + deletes2
    else:
        copies, deletes = collect_actions(src_files, dst_files, src, dst, delete)
    
    execute_sync(copies, deletes, dry_run)

def main():
    parser = argparse.ArgumentParser(
        description="Sync folders with diff detection",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python folder-sync.py /src /dst --dry-run
  python folder-sync.py /src /dst --bidirectional --delete --exclude "*.log"
        """
    )
    parser.add_argument('source', help='Source folder path')
    parser.add_argument('dest', help='Destination folder path')
    parser.add_argument('--dry-run', action='store_true', help='Show what would be done without making changes')
    parser.add_argument('--delete', action='store_true', help='Delete files in destination (and source if bidirectional) not present in the other')
    parser.add_argument('--exclude', action='append', default=[], help='Patterns to exclude (e.g., *.tmp; can be used multiple times)')
    parser.add_argument('--bidirectional', action='store_true', help='Sync bidirectionally (default is unidirectional from source to dest)')
    
    args = parser.parse_args()
    
    try:
        sync_folders(args.source, args.dest, args.exclude, args.dry_run, args.delete, args.bidirectional)
    except Exception as e:
        console.print(f"[bold red]Error: {e}[/bold red]")
        return 1
    return 0

if __name__ == "__main__":
    try:
        exit(main())
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user[/yellow]")
        exit(1)