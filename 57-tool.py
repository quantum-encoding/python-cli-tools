#!/usr/bin/env python3
"""
Clipboard History Manager - Save and manage clipboard history

This tool allows you to save, search, restore, and clear your clipboard history.
All data is stored locally in ~/.clipboard_history.json.

Features:
- Save: Capture current clipboard content and add to history.
- List: Display all saved clipboard entries in a table.
- Search: Find entries by keyword (case-insensitive).
- Restore: Copy a selected entry back to clipboard by index.
- Clear: Remove all history.

Usage:
    python clipboard-manager.py save
    python clipboard-manager.py list
    python clipboard-manager.py search "query"
    python clipboard-manager.py restore 1
    python clipboard-manager.py clear

Examples:
    # Save current clipboard
    python clipboard-manager.py save

    # List all history
    python clipboard-manager.py list

    # Search for "password"
    python clipboard-manager.py search password

    # Restore the 1st item
    python clipboard-manager.py restore 1

    # Clear history
    python clipboard-manager.py clear
"""

import argparse
import json
import os
from datetime import datetime

import pyperclip
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.table import Table
from rich.panel import Panel
from rich import print as rprint

console = Console()
HISTORY_FILE = os.path.expanduser("~/.clipboard_history.json")

def load_history():
    """Load clipboard history from file."""
    if not os.path.exists(HISTORY_FILE):
        return []
    try:
        with open(HISTORY_FILE, 'r') as f:
            return json.load(f)
    except json.JSONDecodeError:
        console.print("[bold red]Error: History file is corrupted. Clearing it.[/bold red]")
        return []

def save_history(history):
    """Save clipboard history to file."""
    with open(HISTORY_FILE, 'w') as f:
        json.dump(history, f, indent=4)

def save_clipboard():
    """Save current clipboard content to history."""
    content = pyperclip.paste()
    if not content.strip():
        console.print("[yellow]Warning: Clipboard is empty, nothing saved.[/yellow]")
        return
    history = load_history()
    entry = {
        "content": content,
        "timestamp": datetime.now().isoformat()
    }
    history.append(entry)
    save_history(history)
    console.print("[bold green]✓ Clipboard saved to history![/bold green]")

def list_history():
    """List all clipboard history in a table."""
    history = load_history()
    if not history:
        console.print(Panel("No clipboard history found.", title="Info", border_style="cyan"))
        return
    table = Table(title="Clipboard History")
    table.add_column("Index", style="cyan", justify="right")
    table.add_column("Content", style="green")
    table.add_column("Timestamp", style="magenta")
    for idx, entry in enumerate(history, start=1):
        content_preview = entry["content"][:50] + "..." if len(entry["content"]) > 50 else entry["content"]
        table.add_row(str(idx), content_preview, entry["timestamp"])
    console.print(table)

def search_history(query):
    """Search history by query."""
    history = load_history()
    if not history:
        console.print(Panel("No clipboard history found.", title="Info", border_style="cyan"))
        return
    matches = []
    with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"), transient=True) as progress:
        task = progress.add_task("Searching...", total=len(history))
        for entry in history:
            if query.lower() in entry["content"].lower():
                matches.append(entry)
            progress.update(task, advance=1)
    if not matches:
        console.print(f"[yellow]No matches found for '{query}'.[/yellow]")
        return
    table = Table(title=f"Search Results for '{query}'")
    table.add_column("Index", style="cyan", justify="right")
    table.add_column("Content", style="green")
    table.add_column("Timestamp", style="magenta")
    for idx, entry in enumerate(matches, start=1):
        content_preview = entry["content"][:50] + "..." if len(entry["content"]) > 50 else entry["content"]
        table.add_row(str(idx), content_preview, entry["timestamp"])
    console.print(table)

def restore_clipboard(index):
    """Restore a clipboard entry by index."""
    try:
        index = int(index) - 1
    except ValueError:
        console.print("[bold red]Error: Index must be a number.[/bold red]")
        return
    history = load_history()
    if index < 0 or index >= len(history):
        console.print("[bold red]Error: Invalid index.[/bold red]")
        return
    content = history[index]["content"]
    pyperclip.copy(content)
    console.print(f"[bold green]✓ Restored to clipboard: {content[:30]}...[/bold green]")

def clear_history():
    """Clear all clipboard history."""
    if not os.path.exists(HISTORY_FILE):
        console.print("[yellow]No history file to clear.[/yellow]")
        return
    os.remove(HISTORY_FILE)
    console.print("[bold green]✓ History cleared![/bold green]")

def main():
    parser = argparse.ArgumentParser(
        description="Clipboard History Manager - Save and manage clipboard history",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # Save command
    subparsers.add_parser("save", help="Save current clipboard content")

    # List command
    subparsers.add_parser("list", help="List all clipboard history")

    # Search command
    search_parser = subparsers.add_parser("search", help="Search history by query")
    search_parser.add_argument("query", help="Search query")

    # Restore command
    restore_parser = subparsers.add_parser("restore", help="Restore clipboard by index")
    restore_parser.add_argument("index", help="Index of history item (1-based)")

    # Clear command
    subparsers.add_parser("clear", help="Clear all history")

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return

    with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"), transient=True) as progress:
        task = progress.add_task("Processing...", total=1)
        if args.command == "save":
            save_clipboard()
        elif args.command == "list":
            list_history()
        elif args.command == "search":
            search_history(args.query)
        elif args.command == "restore":
            restore_clipboard(args.index)
        elif args.command == "clear":
            clear_history()
        progress.update(task, advance=1)

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user[/yellow]")
    except Exception as e:
        console.print(f"[bold red]Error: {e}[/bold red]")