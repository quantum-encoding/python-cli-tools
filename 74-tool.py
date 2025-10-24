#!/usr/bin/env python3
"""
File System Watcher - Monitor file changes and trigger actions

This tool uses the watchdog library to monitor a directory for file system events
in real-time. It supports pattern matching for specific files, custom actions
(e.g., running commands), and logging of events.

Features:
- Real-time file system monitoring
- Pattern matching (e.g., *.py, *.txt)
- Custom actions (e.g., run scripts or commands on changes)
- Logging to console and optional file
- Beautiful colored output with Rich

Usage:
    python file-watcher.py [options]

Examples:
    # Watch current directory for .py files and run a command
    python file-watcher.py -p "*.py" -c "echo 'Python file changed'"

    # Watch a specific directory with verbose output and logging
    python file-watcher.py -d /path/to/watch -p "*.txt" -v -l events.log

    # Watch multiple patterns and trigger a script
    python file-watcher.py -p "*.js" -p "*.html" -c "npm run build"
"""

import argparse
import logging
import os
import subprocess
import sys
import time
from pathlib import Path

from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.table import Table
from rich import print as rprint

try:
    from watchdog.observers import Observer
    from watchdog.events import FileSystemEventHandler
except ImportError:
    print("Error: watchdog library is required. Install with: pip install watchdog")
    sys.exit(1)

console = Console()

class ChangeHandler(FileSystemEventHandler):
    def __init__(self, patterns, command, log_file, verbose):
        self.patterns = patterns
        self.command = command
        self.log_file = log_file
        self.verbose = verbose
        self.event_count = 0

    def matches_pattern(self, path):
        if not self.patterns:
            return True
        from fnmatch import fnmatch
        for pattern in self.patterns:
            if fnmatch(os.path.basename(path), pattern):
                return True
        return False

    def log_event(self, event_type, src_path):
        timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
        message = f"[{timestamp}] {event_type}: {src_path}"
        if self.verbose:
            console.print(f"[cyan]{message}[/cyan]")
        if self.log_file:
            with open(self.log_file, 'a') as f:
                f.write(message + '\n')

    def run_command(self):
        if self.command:
            try:
                result = subprocess.run(self.command, shell=True, capture_output=True, text=True)
                if result.returncode == 0:
                    console.print(f"[green]Command executed successfully: {self.command}[/green]")
                    if self.verbose and result.stdout:
                        console.print(f"[dim]{result.stdout.strip()}[/dim]")
                else:
                    console.print(f"[red]Command failed: {self.command}[/red]")
                    if self.verbose and result.stderr:
                        console.print(f"[dim red]{result.stderr.strip()}[/dim red]")
            except Exception as e:
                console.print(f"[bold red]Error running command: {e}[/bold red]")

    def on_modified(self, event):
        if not event.is_directory and self.matches_pattern(event.src_path):
            self.event_count += 1
            self.log_event("MODIFIED", event.src_path)
            self.run_command()

    def on_created(self, event):
        if not event.is_directory and self.matches_pattern(event.src_path):
            self.event_count += 1
            self.log_event("CREATED", event.src_path)
            self.run_command()

    def on_deleted(self, event):
        if not event.is_directory and self.matches_pattern(event.src_path):
            self.event_count += 1
            self.log_event("DELETED", event.src_path)
            self.run_command()

    def on_moved(self, event):
        if not event.is_directory and (self.matches_pattern(event.src_path) or self.matches_pattern(event.dest_path)):
            self.event_count += 1
            self.log_event("MOVED", f"{event.src_path} -> {event.dest_path}")
            self.run_command()

def main():
    parser = argparse.ArgumentParser(
        description="Monitor file changes and trigger actions",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python file-watcher.py -p "*.py" -c "echo 'Change detected'"
  python file-watcher.py -d /tmp -p "*.txt" -v -l log.txt
        """
    )
    parser.add_argument('-d', '--directory', default='.', help='Directory to watch (default: current directory)')
    parser.add_argument('-p', '--patterns', action='append', help='File patterns to match (e.g., *.py). Can specify multiple.')
    parser.add_argument('-c', '--command', help='Command to run on file changes')
    parser.add_argument('-l', '--log', help='Log file to write events to')
    parser.add_argument('-v', '--verbose', action='store_true', help='Enable verbose output')

    args = parser.parse_args()

    watch_dir = Path(args.directory).resolve()
    if not watch_dir.is_dir():
        console.print(f"[bold red]Error: Directory '{watch_dir}' does not exist or is not a directory.[/bold red]")
        return

    console.print(Panel(f"Watching directory: {watch_dir}\nPatterns: {args.patterns or ['all']}\nCommand: {args.command or 'none'}", title="File System Watcher", border_style="blue"))

    handler = ChangeHandler(args.patterns, args.command, args.log, args.verbose)
    observer = Observer()
    observer.schedule(handler, str(watch_dir), recursive=True)

    with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}")) as progress:
        task = progress.add_task("Monitoring for file changes... (Ctrl+C to stop)", total=None)
        try:
            observer.start()
            console.print("[green]Watcher started. Press Ctrl+C to stop.[/green]")
            observer.join()
        except KeyboardInterrupt:
            observer.stop()
            observer.join()
            console.print("\n[yellow]Watcher stopped by user.[/yellow]")
            # Show summary
            table = Table(title="Session Summary")
            table.add_column("Metric", style="cyan")
            table.add_column("Value", style="green")
            table.add_row("Events detected", str(handler.event_count))
            table.add_row("Watch directory", str(watch_dir))
            console.print(table)
        except Exception as e:
            console.print(f"[bold red]Error: {e}[/bold red]")

if __name__ == "__main__":
    main()