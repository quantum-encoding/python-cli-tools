#!/usr/bin/env python3
"""
Simple Backup Tool - Backup files and directories with compression

This tool provides incremental backups with compression, scheduling, and restore capabilities.
All operations use rich for beautiful colored output, progress bars, and tables.

Features:
- Incremental backups: Only backup changed files since last backup
- Compression: ZIP format with DEFLATE compression
- Scheduled backups: Run backups periodically in the background
- Restore: Extract backups to a specified directory

Usage:
    python backup-tool.py backup --source /path/to/source --dest /path/to/backup
    python backup-tool.py backup --source /path/to/source --dest /path/to/backup --incremental --schedule 60
    python backup-tool.py restore --backup /path/to/backup.zip --dest /path/to/restore

Examples:
    # Full backup of a directory
    python backup-tool.py backup --source ~/Documents --dest ~/Backups

    # Incremental backup every hour
    python backup-tool.py backup --source ~/Documents --dest ~/Backups --incremental --schedule 60

    # Restore from a backup
    python backup-tool.py restore --backup ~/Backups/backup_1234567890.zip --dest ~/Restored
"""

import os
import sys
import argparse
import zipfile
import json
import time
import threading
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn
from rich.table import Table
from rich.panel import Panel
from rich import print as rprint

console = Console()

def get_files(source):
    """Get list of relative file paths from source directory."""
    files = []
    for root, dirs, filenames in os.walk(source):
        for f in filenames:
            files.append(os.path.relpath(os.path.join(root, f), source))
    return files

def backup(source, dest, incremental=False, compression='zip', schedule=None):
    """Perform backup with options."""
    if not os.path.exists(source):
        console.print(f"[bold red]Error: Source path '{source}' does not exist.[/bold red]")
        return
    if not os.path.exists(dest):
        os.makedirs(dest)

    if schedule:
        def run_backup():
            while True:
                do_backup(source, dest, incremental, compression)
                time.sleep(schedule * 60)
        thread = threading.Thread(target=run_backup, daemon=True)
        thread.start()
        console.print(Panel(f"Scheduled incremental backup every {schedule} minutes.\nPress Ctrl+C to stop.", title="Scheduling", border_style="green"))
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            console.print("[yellow]Stopped scheduled backup.[/yellow]")
        return
    else:
        do_backup(source, dest, incremental, compression)

def do_backup(source, dest, incremental, compression):
    """Internal backup function."""
    files = get_files(source)
    metadata_file = os.path.join(dest, '.metadata.json')
    prev_meta = {}

    if incremental:
        if os.path.exists(metadata_file):
            try:
                with open(metadata_file) as f:
                    prev_meta = json.load(f)
            except json.JSONDecodeError:
                console.print("[yellow]Warning: Corrupted metadata file, performing full backup.[/yellow]")
        else:
            console.print("[cyan]No previous metadata found, performing full backup.[/cyan]")

        changed_files = []
        for f in files:
            full_path = os.path.join(source, f)
            try:
                mtime = os.stat(full_path).st_mtime
                if f not in prev_meta or prev_meta[f]['mtime'] != mtime:
                    changed_files.append(f)
            except OSError as e:
                console.print(f"[yellow]Warning: Skipping {f} - {e}[/yellow]")
        files = changed_files
        backup_type = "Incremental"
    else:
        backup_type = "Full"

    if not files:
        console.print("[green]No changes detected. Backup skipped.[/green]")
        return

    archive_name = f"backup_{int(time.time())}.zip"
    archive_path = os.path.join(dest, archive_name)

    with Progress(SpinnerColumn(), BarColumn(), TextColumn("[progress.percentage]{task.percentage:>3.0f}%")) as progress:
        task = progress.add_task(f"{backup_type} backup to {archive_name}", total=len(files))
        try:
            with zipfile.ZipFile(archive_path, 'w', zipfile.ZIP_DEFLATED) as zf:
                for f in files:
                    full_path = os.path.join(source, f)
                    try:
                        zf.write(full_path, f)
                        progress.update(task, advance=1)
                    except OSError as e:
                        console.print(f"[yellow]Warning: Skipping {f} - {e}[/yellow]")
        except Exception as e:
            console.print(f"[bold red]Error creating backup: {e}[/bold red]")
            return

    # Update metadata
    meta = {f: {'mtime': os.stat(os.path.join(source, f)).st_mtime} for f in get_files(source) if os.path.exists(os.path.join(source, f))}
    try:
        with open(metadata_file, 'w') as f:
            json.dump(meta, f)
    except Exception as e:
        console.print(f"[yellow]Warning: Failed to update metadata - {e}[/yellow]")

    # Display summary
    table = Table(title=f"{backup_type} Backup Complete")
    table.add_column("Files Backed Up", style="cyan")
    table.add_column("Archive Size", style="green")
    table.add_row(str(len(files)), f"{os.path.getsize(archive_path)} bytes")
    console.print(table)
    console.print(f"[bold green]✓ Backup saved to {archive_path}[/bold green]")

def restore(backup_file, dest):
    """Restore from backup."""
    if not os.path.exists(backup_file):
        console.print(f"[bold red]Error: Backup file '{backup_file}' does not exist.[/bold red]")
        return
    if not os.path.exists(dest):
        os.makedirs(dest)

    try:
        with zipfile.ZipFile(backup_file, 'r') as zf:
            files = zf.namelist()
            with Progress(SpinnerColumn(), BarColumn(), TextColumn("[progress.percentage]{task.percentage:>3.0f}%")) as progress:
                task = progress.add_task("Restoring files", total=len(files))
                for f in files:
                    try:
                        zf.extract(f, dest)
                        progress.update(task, advance=1)
                    except Exception as e:
                        console.print(f"[yellow]Warning: Skipping {f} - {e}[/yellow]")
    except zipfile.BadZipFile:
        console.print("[bold red]Error: Invalid backup file.[/bold red]")
        return
    except Exception as e:
        console.print(f"[bold red]Error during restore: {e}[/bold red]")
        return

    console.print(f"[bold green]✓ Restored to {dest}[/bold green]")

def main():
    parser = argparse.ArgumentParser(
        description="Backup files and directories with compression",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )

    subparsers = parser.add_subparsers(dest='command', help='Available commands')

    # Backup subcommand
    backup_parser = subparsers.add_parser('backup', help='Perform a backup')
    backup_parser.add_argument('--source', '-s', required=True, help='Source directory to backup')
    backup_parser.add_argument('--dest', '-d', required=True, help='Destination directory for backups')
    backup_parser.add_argument('--incremental', '-i', action='store_true', help='Perform incremental backup (only changed files)')
    backup_parser.add_argument('--compression', '-c', choices=['zip'], default='zip', help='Compression format (default: zip)')
    backup_parser.add_argument('--schedule', '-sch', type=int, metavar='MINUTES', help='Schedule backup every N minutes (runs in background)')

    # Restore subcommand
    restore_parser = subparsers.add_parser('restore', help='Restore from a backup')
    restore_parser.add_argument('--backup', '-b', required=True, help='Path to backup ZIP file')
    restore_parser.add_argument('--dest', '-d', required=True, help='Destination directory to restore to')

    args = parser.parse_args()

    if args.command == 'backup':
        backup(args.source, args.dest, args.incremental, args.compression, args.schedule)
    elif args.command == 'restore':
        restore(args.backup, args.dest)
    else:
        parser.print_help()

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user[/yellow]")
    except Exception as e:
        console.print(f"[bold red]Unexpected error: {e}[/bold red]")