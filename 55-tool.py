#!/usr/bin/env python3
"""
Simple Task Tracker - Track tasks with SQLite backend

This tool allows you to manage tasks efficiently with priorities, due dates,
and search capabilities. All data is stored in a local SQLite database.

Features:
- Add new tasks with description, priority, and due date
- Mark tasks as completed
- List tasks with filtering by status, priority, due date, and search
- Beautiful colored output using Rich library
- Progress bars for operations involving multiple tasks

Usage Examples:
    # Add a new task
    python task-tracker.py add --desc "Finish project report" --priority high --due 2023-12-31

    # Complete a task by ID
    python task-tracker.py complete 1

    # List all pending tasks
    python task-tracker.py list --status pending

    # List high priority tasks
    python task-tracker.py list --priority high

    # Search for tasks containing "project"
    python task-tracker.py list --search "project"

    # List tasks due before a date
    python task-tracker.py list --due-before 2023-12-31

    # Show help
    python task-tracker.py --help
"""

import argparse
import sqlite3
import os
from datetime import datetime, date
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.table import Table
from rich.panel import Panel
from rich import print as rprint
from rich.prompt import Prompt, Confirm

console = Console()
DB_FILE = "task_tracker.db"

def init_db():
    """Initialize the SQLite database if it doesn't exist."""
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS tasks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        description TEXT NOT NULL,
        priority TEXT NOT NULL,
        due_date TEXT,
        status TEXT DEFAULT 'pending',
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    )''')
    conn.commit()
    conn.close()

def validate_priority(priority):
    """Validate priority level."""
    valid_priorities = ['low', 'medium', 'high']
    if priority.lower() not in valid_priorities:
        raise ValueError(f"Priority must be one of: {', '.join(valid_priorities)}")
    return priority.lower()

def validate_date(date_str):
    """Validate and parse date string."""
    if not date_str:
        return None
    try:
        datetime.strptime(date_str, '%Y-%m-%d')
        return date_str
    except ValueError:
        raise ValueError("Date must be in YYYY-MM-DD format")

def add_task(description, priority, due_date):
    """Add a new task to the database."""
    init_db()
    priority = validate_priority(priority)
    due_date = validate_date(due_date)
    
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("INSERT INTO tasks (description, priority, due_date) VALUES (?, ?, ?)",
              (description, priority, due_date))
    task_id = c.lastrowid
    conn.commit()
    conn.close()
    
    console.print(Panel(f"[bold green]Task added successfully![/bold green]\nID: {task_id}\nDescription: {description}\nPriority: {priority}\nDue Date: {due_date or 'None'}",
                        title="Task Added", border_style="green"))

def complete_task(task_id):
    """Mark a task as completed."""
    init_db()
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("UPDATE tasks SET status = 'completed' WHERE id = ?", (task_id,))
    if c.rowcount == 0:
        conn.close()
        console.print(Panel(f"[bold red]No task found with ID {task_id}[/bold red]", title="Error", border_style="red"))
        return
    conn.commit()
    conn.close()
    
    console.print(Panel(f"[bold green]Task {task_id} marked as completed![/bold green]", title="Task Completed", border_style="green"))

def list_tasks(status=None, priority=None, search=None, due_before=None, due_after=None):
    """List tasks with optional filters."""
    init_db()
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    
    query = "SELECT id, description, priority, due_date, status, created_at FROM tasks WHERE 1=1"
    params = []
    
    if status:
        query += " AND status = ?"
        params.append(status.lower())
    if priority:
        priority = validate_priority(priority)
        query += " AND priority = ?"
        params.append(priority)
    if search:
        query += " AND description LIKE ?"
        params.append(f"%{search}%")
    if due_before:
        due_before = validate_date(due_before)
        query += " AND due_date <= ?"
        params.append(due_before)
    if due_after:
        due_after = validate_date(due_after)
        query += " AND due_date >= ?"
        params.append(due_after)
    
    query += " ORDER BY priority DESC, due_date ASC"
    
    c.execute(query, params)
    tasks = c.fetchall()
    conn.close()
    
    if not tasks:
        console.print(Panel("[yellow]No tasks found matching the criteria.[/yellow]", title="No Results", border_style="yellow"))
        return
    
    # Use progress bar for displaying if many tasks
    with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"), console=console) as progress:
        task_progress = progress.add_task("[cyan]Loading tasks...", total=len(tasks))
        
        table = Table(title="Tasks")
        table.add_column("ID", style="cyan", no_wrap=True)
        table.add_column("Description", style="white")
        table.add_column("Priority", style="magenta")
        table.add_column("Due Date", style="yellow")
        table.add_column("Status", style="green")
        table.add_column("Created", style="blue")
        
        for task in tasks:
            task_id, desc, prio, due, stat, created = task
            # Color code status and priority
            status_color = "green" if stat == "completed" else "red"
            prio_color = {"high": "red", "medium": "yellow", "low": "green"}.get(prio, "white")
            table.add_row(str(task_id), desc, f"[{prio_color}]{prio}[/{prio_color}]", due or "N/A", f"[{status_color}]{stat}[/{status_color}]", created)
            progress.update(task_progress, advance=1)
    
    console.print(table)
    console.print(f"[dim]Total tasks: {len(tasks)}[/dim]")

def main():
    parser = argparse.ArgumentParser(
        description="Simple Task Tracker - Track tasks with SQLite backend",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python task-tracker.py add --desc "Buy groceries" --priority medium --due 2023-12-01
  python task-tracker.py complete 1
  python task-tracker.py list --status pending --priority high
  python task-tracker.py list --search "project"
        """
    )
    
    subparsers = parser.add_subparsers(dest='command', help='Available commands')
    
    # Add command
    add_parser = subparsers.add_parser('add', help='Add a new task')
    add_parser.add_argument('--desc', required=True, help='Task description')
    add_parser.add_argument('--priority', required=True, choices=['low', 'medium', 'high'], help='Task priority')
    add_parser.add_argument('--due', help='Due date in YYYY-MM-DD format')
    
    # Complete command
    complete_parser = subparsers.add_parser('complete', help='Mark a task as completed')
    complete_parser.add_argument('task_id', type=int, help='Task ID to complete')
    
    # List command
    list_parser = subparsers.add_parser('list', help='List tasks with optional filters')
    list_parser.add_argument('--status', choices=['pending', 'completed'], help='Filter by status')
    list_parser.add_argument('--priority', choices=['low', 'medium', 'high'], help='Filter by priority')
    list_parser.add_argument('--search', help='Search in task description')
    list_parser.add_argument('--due-before', help='Show tasks due before this date (YYYY-MM-DD)')
    list_parser.add_argument('--due-after', help='Show tasks due after this date (YYYY-MM-DD)')
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return
    
    try:
        if args.command == 'add':
            add_task(args.desc, args.priority, args.due)
        elif args.command == 'complete':
            complete_task(args.task_id)
        elif args.command == 'list':
            list_tasks(args.status, args.priority, args.search, args.due_before, args.due_after)
    except ValueError as e:
        console.print(Panel(f"[bold red]Error: {e}[/bold red]", title="Validation Error", border_style="red"))
    except sqlite3.Error as e:
        console.print(Panel(f"[bold red]Database error: {e}[/bold red]", title="Database Error", border_style="red"))
    except Exception as e:
        console.print(Panel(f"[bold red]Unexpected error: {e}[/bold red]", title="Error", border_style="red"))

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user[/yellow]")
    except Exception as e:
        console.print(f"[bold red]Fatal error: {e}[/bold red]")