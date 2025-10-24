#!/usr/bin/env python3
"""
Time Tracker - Track time spent on tasks and projects

This CLI tool allows you to track time spent on various tasks organized under projects.
It supports starting and stopping timers, listing projects and tasks, generating reports,
and exporting data to JSON or CSV formats.

Usage:
    python time-tracker.py <command> [options]

Commands:
    start <task> [--project PROJECT]  Start tracking time for a task in a project
    stop                                Stop the current tracking session
    projects                           List all projects
    tasks [--project PROJECT]          List tasks (all or for a specific project)
    report [--project PROJECT] [--format table|summary]  Generate time reports
    export <file> [--format json|csv]  Export data to a file

Examples:
    # Start tracking a task
    python time-tracker.py start "Fix bug" --project "MyApp"

    # Stop tracking
    python time-tracker.py stop

    # List projects
    python time-tracker.py projects

    # List tasks for a project
    python time-tracker.py tasks --project "MyApp"

    # Generate a report
    python time-tracker.py report --project "MyApp" --format summary

    # Export to CSV
    python time-tracker.py export times.csv --format csv
"""

import argparse
import json
import csv
from datetime import datetime, timedelta
from pathlib import Path
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.table import Table
from rich.panel import Panel
from rich import print as rprint

console = Console()
DATA_FILE = Path.home() / ".timetracker.json"

def load_data():
    if DATA_FILE.exists():
        with open(DATA_FILE, 'r') as f:
            data = json.load(f)
            # Convert datetime strings back to datetime objects
            for entry in data.get('entries', []):
                entry['start'] = datetime.fromisoformat(entry['start'])
                if entry['end']:
                    entry['end'] = datetime.fromisoformat(entry['end'])
            return data
    return {'current': None, 'entries': []}

def save_data(data):
    # Convert datetime objects to strings
    save_data = {
        'current': data['current'],
        'entries': []
    }
    for entry in data['entries']:
        save_entry = entry.copy()
        save_entry['start'] = entry['start'].isoformat()
        if entry['end']:
            save_entry['end'] = entry['end'].isoformat()
        save_data['entries'].append(save_entry)
    with open(DATA_FILE, 'w') as f:
        json.dump(save_data, f, indent=2)

def start_tracking(task, project):
    data = load_data()
    if data['current']:
        console.print("[bold red]Error: Already tracking a task. Stop it first.[/bold red]")
        return
    start_time = datetime.now()
    data['current'] = {'task': task, 'project': project or 'Default', 'start': start_time}
    save_data(data)
    console.print(Panel(f"Started tracking '{task}' in project '{project or 'Default'}' at {start_time.strftime('%H:%M:%S')}", title="[green]Tracking Started[/green]", border_style="green"))

def stop_tracking():
    data = load_data()
    if not data['current']:
        console.print("[bold red]Error: No active task to stop.[/bold red]")
        return
    end_time = datetime.now()
    entry = data['current']
    entry['end'] = end_time
    entry['duration'] = (end_time - entry['start']).total_seconds() / 3600  # hours
    data['entries'].append(entry)
    data['current'] = None
    save_data(data)
    console.print(Panel(f"Stopped tracking '{entry['task']}' after {entry['duration']:.2f} hours", title="[red]Tracking Stopped[/red]", border_style="red"))

def list_projects():
    data = load_data()
    projects = set(entry['project'] for entry in data['entries'])
    if data['current']:
        projects.add(data['current']['project'])
    if not projects:
        console.print("[yellow]No projects found.[/yellow]")
        return
    table = Table(title="[cyan]Projects[/cyan]")
    table.add_column("Project", style="cyan")
    for project in sorted(projects):
        table.add_row(project)
    console.print(table)

def list_tasks(project=None):
    data = load_data()
    tasks = []
    for entry in data['entries']:
        if not project or entry['project'] == project:
            tasks.append((entry['project'], entry['task']))
    if data['current'] and (not project or data['current']['project'] == project):
        tasks.append((data['current']['project'], data['current']['task']))
    if not tasks:
        console.print("[yellow]No tasks found.[/yellow]")
        return
    table = Table(title=f"[cyan]Tasks{' for ' + project if project else ''}[/cyan]")
    table.add_column("Project", style="cyan")
    table.add_column("Task", style="green")
    for proj, task in sorted(set(tasks)):
        table.add_row(proj, task)
    console.print(table)

def generate_report(project=None, format_type="table"):
    data = load_data()
    entries = [e for e in data['entries'] if not project or e['project'] == project]
    if not entries:
        console.print("[yellow]No data for report.[/yellow]")
        return
    if format_type == "summary":
        proj_times = {}
        for entry in entries:
            proj = entry['project']
            proj_times[proj] = proj_times.get(proj, 0) + entry['duration']
        table = Table(title="[magenta]Time Summary[/magenta]")
        table.add_column("Project", style="cyan")
        table.add_column("Total Hours", style="green")
        for proj, hours in sorted(proj_times.items()):
            table.add_row(proj, f"{hours:.2f}")
        console.print(table)
    else:
        table = Table(title=f"[magenta]Detailed Report{' for ' + project if project else ''}[/magenta]")
        table.add_column("Project", style="cyan")
        table.add_column("Task", style="green")
        table.add_column("Start", style="blue")
        table.add_column("End", style="red")
        table.add_column("Duration (h)", style="yellow")
        for entry in sorted(entries, key=lambda x: x['start']):
            table.add_row(
                entry['project'],
                entry['task'],
                entry['start'].strftime('%Y-%m-%d %H:%M'),
                entry['end'].strftime('%Y-%m-%d %H:%M') if entry['end'] else "N/A",
                f"{entry['duration']:.2f}"
            )
        console.print(table)

def export_data(file_path, format_type):
    data = load_data()
    with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"), console=console) as progress:
        task = progress.add_task("Exporting data...", total=1)
        if format_type == "json":
            export_data = {'entries': data['entries']}
            with open(file_path, 'w') as f:
                json.dump(export_data, f, indent=2, default=str)
        elif format_type == "csv":
            with open(file_path, 'w', newline='') as f:
                writer = csv.DictWriter(f, fieldnames=['project', 'task', 'start', 'end', 'duration'])
                writer.writeheader()
                for entry in data['entries']:
                    writer.writerow({
                        'project': entry['project'],
                        'task': entry['task'],
                        'start': entry['start'].isoformat(),
                        'end': entry['end'].isoformat() if entry['end'] else '',
                        'duration': entry['duration']
                    })
        progress.update(task, advance=1)
    console.print(Panel(f"Data exported to {file_path}", title="[green]Export Complete[/green]", border_style="green"))

def main():
    parser = argparse.ArgumentParser(
        description="Track time spent on tasks and projects",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )
    subparsers = parser.add_subparsers(dest='command', help='Available commands')

    # Start command
    start_parser = subparsers.add_parser('start', help='Start tracking a task')
    start_parser.add_argument('task', help='Task name')
    start_parser.add_argument('--project', '-p', help='Project name (default: Default)')

    # Stop command
    subparsers.add_parser('stop', help='Stop tracking the current task')

    # Projects command
    subparsers.add_parser('projects', help='List all projects')

    # Tasks command
    tasks_parser = subparsers.add_parser('tasks', help='List tasks')
    tasks_parser.add_argument('--project', '-p', help='Filter by project')

    # Report command
    report_parser = subparsers.add_parser('report', help='Generate time reports')
    report_parser.add_argument('--project', '-p', help='Filter by project')
    report_parser.add_argument('--format', '-f', choices=['table', 'summary'], default='table', help='Report format')

    # Export command
    export_parser = subparsers.add_parser('export', help='Export data')
    export_parser.add_argument('file', help='Output file path')
    export_parser.add_argument('--format', '-f', choices=['json', 'csv'], default='json', help='Export format')

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return

    try:
        if args.command == 'start':
            start_tracking(args.task, args.project)
        elif args.command == 'stop':
            stop_tracking()
        elif args.command == 'projects':
            list_projects()
        elif args.command == 'tasks':
            list_tasks(args.project)
        elif args.command == 'report':
            generate_report(args.project, args.format)
        elif args.command == 'export':
            export_data(args.file, args.format)
    except Exception as e:
        console.print(f"[bold red]Error: {e}[/bold red]")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user[/yellow]")
    except Exception as e:
        console.print(f"[bold red]Unexpected error: {e}[/bold red]")