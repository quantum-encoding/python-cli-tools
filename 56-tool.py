#!/usr/bin/env python3
"""
Terminal Note Taker - Quick note-taking with search and tags

A command-line tool for managing notes with categories, tags, search functionality,
and markdown export capabilities. Notes are stored in a JSON file (notes.json) in the
current directory.

Features:
- Add notes with title, content, tags, and category
- List notes with filtering by category or tags
- Search notes by query (searches title, content, and tags)
- Export notes to markdown format with filtering options

Usage:
    python note-taker.py add --title "My Note" --content "Note content" --tags "work,important" --category "Personal"
    python note-taker.py list --category "Work"
    python note-taker.py search --query "important"
    python note-taker.py export --output notes.md --category "Work"

Examples:
    # Add a note
    python note-taker.py add -t "Meeting Notes" -c "Discussed project deadlines" -tags "meeting,project" -cat "Work"

    # List all notes
    python note-taker.py list

    # Search for notes containing "project"
    python note-taker.py search -q "project"

    # Export work notes to markdown
    python note-taker.py export -o work_notes.md -cat "Work"
"""

import argparse
import json
import os
from datetime import datetime
from typing import List, Dict, Optional

from rich.console import Console
from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn
from rich.table import Table
from rich.panel import Panel
from rich import print as rprint

console = Console()
NOTES_FILE = "notes.json"


class Note:
    def __init__(self, id: int, title: str, content: str, tags: List[str], category: str, timestamp: str):
        self.id = id
        self.title = title
        self.content = content
        self.tags = tags
        self.category = category
        self.timestamp = timestamp

    def to_dict(self):
        return {
            "id": self.id,
            "title": self.title,
            "content": self.content,
            "tags": self.tags,
            "category": self.category,
            "timestamp": self.timestamp,
        }

    @classmethod
    def from_dict(cls, data):
        return cls(
            id=data["id"],
            title=data["title"],
            content=data["content"],
            tags=data["tags"],
            category=data["category"],
            timestamp=data["timestamp"],
        )


class NoteManager:
    def __init__(self, file_path: str = NOTES_FILE):
        self.file_path = file_path
        self.notes: Dict[int, Note] = {}
        self.load_notes()

    def load_notes(self):
        if os.path.exists(self.file_path):
            with open(self.file_path, "r") as f:
                data = json.load(f)
                self.notes = {note["id"]: Note.from_dict(note) for note in data}

    def save_notes(self):
        with open(self.file_path, "w") as f:
            json.dump([note.to_dict() for note in self.notes.values()], f, indent=2)

    def add_note(self, title: str, content: str, tags: List[str], category: str):
        note_id = max(self.notes.keys(), default=0) + 1
        timestamp = datetime.now().isoformat()
        note = Note(note_id, title, content, tags, category, timestamp)
        self.notes[note_id] = note
        self.save_notes()
        return note

    def list_notes(self, category: Optional[str] = None, tags: Optional[List[str]] = None) -> List[Note]:
        notes = list(self.notes.values())
        if category:
            notes = [n for n in notes if n.category.lower() == category.lower()]
        if tags:
            notes = [n for n in notes if any(tag.lower() in [t.lower() for t in n.tags] for tag in tags)]
        return notes

    def search_notes(self, query: str, tags: Optional[List[str]] = None) -> List[Note]:
        query_lower = query.lower()
        notes = list(self.notes.values())
        if tags:
            notes = [n for n in notes if any(tag.lower() in [t.lower() for t in n.tags] for tag in tags)]
        return [
            n for n in notes
            if query_lower in n.title.lower() or query_lower in n.content.lower() or any(query_lower in tag.lower() for tag in n.tags)
        ]

    def export_markdown(self, output_file: str, category: Optional[str] = None, tags: Optional[List[str]] = None):
        notes = self.list_notes(category, tags)
        with open(output_file, "w") as f:
            f.write("# Exported Notes\n\n")
            for note in notes:
                f.write(f"## {note.title}\n\n")
                f.write(f"**Category:** {note.category}\n\n")
                f.write(f"**Tags:** {', '.join(note.tags)}\n\n")
                f.write(f"**Timestamp:** {note.timestamp}\n\n")
                f.write(f"{note.content}\n\n---\n\n")


def add_command(args):
    if not args.title or not args.content:
        console.print("[bold red]Error: Title and content are required for adding a note.[/bold red]")
        return
    tags = [tag.strip() for tag in args.tags.split(",")] if args.tags else []
    category = args.category or "General"
    manager = NoteManager()
    note = manager.add_note(args.title, args.content, tags, category)
    console.print(Panel(f"Note added successfully!\n\nTitle: {note.title}\nCategory: {note.category}\nTags: {', '.join(note.tags)}", title="[green]Success[/green]", border_style="green"))


def list_command(args):
    manager = NoteManager()
    tags = [tag.strip() for tag in args.tags.split(",")] if args.tags else None
    notes = manager.list_notes(args.category, tags)
    if not notes:
        console.print(Panel("No notes found matching the criteria.", title="[yellow]Info[/yellow]", border_style="yellow"))
        return
    table = Table(title="Notes")
    table.add_column("ID", style="cyan", justify="right")
    table.add_column("Title", style="bold white")
    table.add_column("Category", style="magenta")
    table.add_column("Tags", style="green")
    table.add_column("Timestamp", style="dim")
    for note in notes:
        table.add_row(str(note.id), note.title, note.category, ", ".join(note.tags), note.timestamp)
    console.print(table)


def search_command(args):
    if not args.query:
        console.print("[bold red]Error: Query is required for searching.[/bold red]")
        return
    manager = NoteManager()
    tags = [tag.strip() for tag in args.tags.split(",")] if args.tags else None
    notes = manager.search_notes(args.query, tags)
    if not notes:
        console.print(Panel(f"No notes found matching query '{args.query}'.", title="[yellow]Info[/yellow]", border_style="yellow"))
        return
    table = Table(title=f"Search Results for '{args.query}'")
    table.add_column("ID", style="cyan", justify="right")
    table.add_column("Title", style="bold white")
    table.add_column("Category", style="magenta")
    table.add_column("Tags", style="green")
    table.add_column("Content Preview", style="dim")
    for note in notes:
        preview = note.content[:50] + "..." if len(note.content) > 50 else note.content
        table.add_row(str(note.id), note.title, note.category, ", ".join(note.tags), preview)
    console.print(table)


def export_command(args):
    if not args.output:
        console.print("[bold red]Error: Output file is required for export.[/bold red]")
        return
    manager = NoteManager()
    tags = [tag.strip() for tag in args.tags.split(",")] if args.tags else None
    notes = manager.list_notes(args.category, tags)
    if not notes:
        console.print(Panel("No notes to export matching the criteria.", title="[yellow]Info[/yellow]", border_style="yellow"))
        return
    with Progress(SpinnerColumn(), BarColumn(), TextColumn("[progress.description]{task.description}")) as progress:
        task = progress.add_task("Exporting notes...", total=len(notes))
        manager.export_markdown(args.output, args.category, tags)
        for _ in notes:
            progress.update(task, advance=1)
    console.print(Panel(f"Notes exported to {args.output}", title="[green]Success[/green]", border_style="green"))


def main():
    parser = argparse.ArgumentParser(
        description="Quick note-taking with search and tags",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  Add a note:    python note-taker.py add -t "Title" -c "Content" --tags "tag1,tag2" --category "Cat"
  List notes:    python note-taker.py list --category "Work"
  Search notes:  python note-taker.py search -q "query" --tags "tag"
  Export notes:  python note-taker.py export -o notes.md --category "Work"
        """
    )
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # Add command
    add_parser = subparsers.add_parser("add", help="Add a new note")
    add_parser.add_argument("-t", "--title", required=True, help="Note title")
    add_parser.add_argument("-c", "--content", required=True, help="Note content")
    add_parser.add_argument("--tags", help="Comma-separated tags")
    add_parser.add_argument("--category", help="Note category (default: General)")
    add_parser.set_defaults(func=add_command)

    # List command
    list_parser = subparsers.add_parser("list", help="List notes")
    list_parser.add_argument("--category", help="Filter by category")
    list_parser.add_argument("--tags", help="Filter by comma-separated tags")
    list_parser.set_defaults(func=list_command)

    # Search command
    search_parser = subparsers.add_parser("search", help="Search notes")
    search_parser.add_argument("-q", "--query", required=True, help="Search query")
    search_parser.add_argument("--tags", help="Filter by comma-separated tags")
    search_parser.set_defaults(func=search_command)

    # Export command
    export_parser = subparsers.add_parser("export", help="Export notes to markdown")
    export_parser.add_argument("-o", "--output", required=True, help="Output markdown file")
    export_parser.add_argument("--category", help="Filter by category")
    export_parser.add_argument("--tags", help="Filter by comma-separated tags")
    export_parser.set_defaults(func=export_command)

    args = parser.parse_args()
    if not args.command:
        parser.print_help()
        return

    args.func(args)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user[/yellow]")
    except Exception as e:
        console.print(f"[bold red]Error: {e}[/bold red]")