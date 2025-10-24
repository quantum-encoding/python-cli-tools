#!/usr/bin/env python3
"""
Terminal Calendar - Display calendar with event reminders

This CLI tool allows you to view a monthly calendar with event highlights, add events to specific dates,
list all events, view upcoming reminders, and export events to JSON or CSV files.
Events are stored persistently in a local 'events.json' file.

Examples:
    python calendar-viewer.py --view-month 2023 10
    python calendar-viewer.py --add-event 2023-10-15 "Team meeting at 10 AM"
    python calendar-viewer.py --list-events
    python calendar-viewer.py --reminders 5
    python calendar-viewer.py --export events.csv
"""

import argparse
import json
import os
import calendar
import csv
from datetime import datetime, timedelta
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.progress import Progress

console = Console()

def load_events():
    """Load events from events.json if it exists."""
    if os.path.exists('events.json'):
        try:
            with open('events.json', 'r') as f:
                return json.load(f)
        except json.JSONDecodeError:
            console.print("[red]Error: events.json is corrupted. Starting with empty events.[/red]")
            return {}
    return {}

def save_events(events):
    """Save events to events.json."""
    with open('events.json', 'w') as f:
        json.dump(events, f, indent=4)

def view_month(year, month):
    """Display the month calendar with event highlights."""
    if not (1 <= month <= 12):
        console.print("[red]Error: Month must be between 1 and 12.[/red]")
        return
    if year < 1 or year > 9999:
        console.print("[red]Error: Invalid year.[/red]")
        return

    cal = calendar.monthcalendar(year, month)
    events = load_events()

    table = Table(title=f"[bold blue]{calendar.month_name[month]} {year}[/bold blue]", box=None)
    days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    for day in days:
        table.add_column(day, justify="center", style="dim")

    for week in cal:
        row = []
        for day in week:
            if day == 0:
                row.append("")
            else:
                date_str = f"{year}-{month:02d}-{day:02d}"
                if date_str in events:
                    row.append(f"[bold cyan]{day}[/bold cyan]")
                else:
                    row.append(str(day))
        table.add_row(*row)

    console.print(table)
    # Show events for the month
    month_events = {d: e for d, e in events.items() if d.startswith(f"{year}-{month:02d}")}
    if month_events:
        panel_content = ""
        for date, evs in sorted(month_events.items()):
            panel_content += f"[bold]{date}:[/bold] {', '.join(evs)}\n"
        console.print(Panel(panel_content.rstrip(), title="Events This Month", border_style="green"))

def add_event(date_str, event):
    """Add an event to a specific date."""
    try:
        datetime.strptime(date_str, '%Y-%m-%d')
    except ValueError:
        console.print("[red]Error: Invalid date format. Use YYYY-MM-DD.[/red]")
        return

    events = load_events()
    if date_str not in events:
        events[date_str] = []
    events[date_str].append(event)
    save_events(events)
    console.print(f"[green]✓ Event added: '{event}' on {date_str}[/green]")

def list_events():
    """List all events in a table."""
    events = load_events()
    if not events:
        console.print("[yellow]No events found.[/yellow]")
        return

    table = Table(title="All Events")
    table.add_column("Date", style="cyan", no_wrap=True)
    table.add_column("Events", style="green")
    for date, evs in sorted(events.items()):
        table.add_row(date, "\n".join(evs))
    console.print(table)

def reminders(days=7):
    """Show upcoming reminders for the next 'days' days."""
    events = load_events()
    today = datetime.now().date()
    upcoming = {}
    for i in range(days + 1):  # Include today
        date = today + timedelta(days=i)
        date_str = date.isoformat()
        if date_str in events:
            upcoming[date_str] = events[date_str]

    if not upcoming:
        console.print(f"[yellow]No reminders in the next {days} days.[/yellow]")
        return

    panel_content = ""
    for date, evs in sorted(upcoming.items()):
        panel_content += f"[bold]{date}:[/bold] {', '.join(evs)}\n"
    console.print(Panel(panel_content.rstrip(), title=f"Upcoming Reminders (Next {days} Days)", border_style="yellow"))

def export_events(filename):
    """Export events to JSON or CSV with progress bar."""
    events = load_events()
    if not events:
        console.print("[yellow]No events to export.[/yellow]")
        return

    with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"), BarColumn()) as progress:
        task = progress.add_task("[cyan]Exporting events...", total=len(events))
        try:
            if filename.endswith('.json'):
                with open(filename, 'w') as f:
                    json.dump(events, f, indent=4)
            elif filename.endswith('.csv'):
                with open(filename, 'w', newline='') as f:
                    writer = csv.writer(f)
                    writer.writerow(['Date', 'Event'])
                    for date, evs in events.items():
                        for ev in evs:
                            writer.writerow([date, ev])
            else:
                console.print("[red]Error: Unsupported file format. Use .json or .csv[/red]")
                return
            progress.update(task, completed=len(events))
            console.print(f"[green]✓ Events exported to {filename}[/green]")
        except Exception as e:
            console.print(f"[red]Error during export: {e}[/red]")

def main():
    parser = argparse.ArgumentParser(
        description="Terminal Calendar - Display calendar with event reminders",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python calendar-viewer.py --view-month 2023 10
  python calendar-viewer.py --add-event 2023-10-15 "Team meeting"
  python calendar-viewer.py --list-events
  python calendar-viewer.py --reminders 5
  python calendar-viewer.py --export events.csv
        """
    )

    parser.add_argument('--view-month', nargs=2, metavar=('YEAR', 'MONTH'), type=int,
                        help='View month calendar (YEAR MONTH, e.g., 2023 10)')
    parser.add_argument('--add-event', nargs=2, metavar=('DATE', 'EVENT'),
                        help='Add event (DATE format: YYYY-MM-DD)')
    parser.add_argument('--list-events', action='store_true',
                        help='List all events')
    parser.add_argument('--reminders', nargs='?', const=7, type=int, metavar='DAYS',
                        help='Show upcoming reminders (default 7 days)')
    parser.add_argument('--export', metavar='FILE',
                        help='Export events to file (.json or .csv)')

    args = parser.parse_args()

    if args.view_month:
        view_month(*args.view_month)
    elif args.add_event:
        add_event(*args.add_event)
    elif args.list_events:
        list_events()
    elif args.reminders is not None:
        reminders(args.reminders)
    elif args.export:
        export_events(args.export)
    else:
        parser.print_help()

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user.[/yellow]")
    except Exception as e:
        console.print(f"[bold red]Unexpected error: {e}[/bold red]")