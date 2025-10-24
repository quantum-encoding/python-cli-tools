#!/usr/bin/env python3
"""
Habit Tracker - Track daily habits with streak counting

This CLI tool allows you to manage multiple daily habits, track streaks,
view a calendar of habit completions, and display statistics.

Usage:
    python habit-tracker.py <command> [options]

Commands:
    add         Add a new habit
    remove      Remove an existing habit
    mark        Mark a habit as done for today or a specific date
    list        List all habits with current streaks
    calendar    Display a calendar view for a specific month
    stats       Show statistics for a habit or overall

Examples:
    python habit-tracker.py add "Drink water"
    python habit-tracker.py mark "Drink water" --date 2023-10-01
    python habit-tracker.py list
    python habit-tracker.py calendar --year 2023 --month 10
    python habit-tracker.py stats "Drink water"
    python habit-tracker.py stats

Data is stored in habits.json in the current directory.
"""

import argparse
import json
import os
from datetime import datetime, timedelta
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich import print as rprint
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.text import Text

console = Console()
DATA_FILE = "habits.json"

def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, 'r') as f:
            return json.load(f)
    return {}

def save_data(data):
    with open(DATA_FILE, 'w') as f:
        json.dump(data, f, indent=4)

def add_habit(name):
    data = load_data()
    if name in data:
        console.print(f"[bold red]Habit '{name}' already exists![/bold red]")
        return
    data[name] = []
    save_data(data)
    console.print(f"[bold green]Habit '{name}' added successfully![/bold green]")

def remove_habit(name):
    data = load_data()
    if name not in data:
        console.print(f"[bold red]Habit '{name}' does not exist![/bold red]")
        return
    del data[name]
    save_data(data)
    console.print(f"[bold green]Habit '{name}' removed successfully![/bold green]")

def mark_habit(name, date_str=None):
    data = load_data()
    if name not in data:
        console.print(f"[bold red]Habit '{name}' does not exist![/bold red]")
        return
    if date_str:
        try:
            date = datetime.strptime(date_str, "%Y-%m-%d").date()
        except ValueError:
            console.print("[bold red]Invalid date format. Use YYYY-MM-DD.[/bold red]")
            return
    else:
        date = datetime.now().date()
    date_str = date.isoformat()
    if date_str in data[name]:
        console.print(f"[bold yellow]Habit '{name}' already marked for {date_str}.[/bold yellow]")
        return
    data[name].append(date_str)
    data[name].sort()
    save_data(data)
    console.print(f"[bold green]Habit '{name}' marked for {date_str}![/bold green]")

def list_habits():
    data = load_data()
    if not data:
        console.print("[bold yellow]No habits found. Add one with 'add <name>'.[/bold yellow]")
        return
    table = Table(title="Habits and Streaks")
    table.add_column("Habit", style="cyan", no_wrap=True)
    table.add_column("Current Streak", style="green")
    table.add_column("Last Done", style="magenta")
    table.add_column("Total Completions", style="blue")
    for habit, dates in data.items():
        if not dates:
            streak = 0
            last = "Never"
        else:
            dates_sorted = sorted([datetime.strptime(d, "%Y-%m-%d").date() for d in dates])
            today = datetime.now().date()
            streak = 0
            check_date = today
            while check_date in dates_sorted:
                streak += 1
                check_date -= timedelta(days=1)
            last = max(dates_sorted).isoformat() if dates_sorted else "Never"
        total = len(dates)
        table.add_row(habit, str(streak), last, str(total))
    console.print(table)

def calendar_view(year, month):
    data = load_data()
    if not data:
        console.print("[bold yellow]No habits to display.[/bold yellow]")
        return
    try:
        first_day = datetime(year, month, 1).date()
    except ValueError:
        console.print("[bold red]Invalid year or month.[/bold red]")
        return
    last_day = (first_day + timedelta(days=32)).replace(day=1) - timedelta(days=1)
    cal_table = Table(title=f"Calendar - {year}-{month:02d}")
    days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    for day in days:
        cal_table.add_column(day, style="white", justify="center")
    # Find start day
    start_weekday = first_day.weekday()  # Monday=0
    row = [""] * start_weekday
    current_day = first_day
    while current_day <= last_day:
        day_str = str(current_day.day)
        marked_habits = [h for h, d in data.items() if current_day.isoformat() in d]
        if marked_habits:
            day_str = f"[bold green]{day_str}[/bold green]\n[cyan]{len(marked_habits)}[/cyan]"
        else:
            day_str = f"[dim]{day_str}[/dim]"
        row.append(day_str)
        if len(row) == 7:
            cal_table.add_row(*row)
            row = []
        current_day += timedelta(days=1)
    if row:
        row.extend([""] * (7 - len(row)))
        cal_table.add_row(*row)
    console.print(cal_table)

def stats(habit=None):
    data = load_data()
    if habit:
        if habit not in data:
            console.print(f"[bold red]Habit '{habit}' does not exist![/bold red]")
            return
        dates = sorted([datetime.strptime(d, "%Y-%m-%d").date() for d in data[habit]])
        if not dates:
            console.print(f"[bold yellow]No data for habit '{habit}'.[/bold yellow]")
            return
        total = len(dates)
        current_streak = 0
        today = datetime.now().date()
        check_date = today
        while check_date in dates:
            current_streak += 1
            check_date -= timedelta(days=1)
        longest_streak = 1
        streak = 1
        for i in range(1, len(dates)):
            if dates[i] == dates[i-1] + timedelta(days=1):
                streak += 1
            else:
                longest_streak = max(longest_streak, streak)
                streak = 1
        longest_streak = max(longest_streak, streak)
        first = dates[0].isoformat()
        last = dates[-1].isoformat()
        panel = Panel(f"Total Completions: {total}\nCurrent Streak: {current_streak}\nLongest Streak: {longest_streak}\nFirst Done: {first}\nLast Done: {last}",
                      title=f"Statistics for '{habit}'", border_style="green")
        console.print(panel)
    else:
        if not data:
            console.print("[bold yellow]No habits found.[/bold yellow]")
            return
        total_habits = len(data)
        total_completions = sum(len(d) for d in data.values())
        active_streaks = sum(1 for h in data if data[h] and datetime.now().date() in [datetime.strptime(d, "%Y-%m-%d").date() for d in data[h]])
        panel = Panel(f"Total Habits: {total_habits}\nTotal Completions: {total_completions}\nActive Streaks Today: {active_streaks}",
                      title="Overall Statistics", border_style="blue")
        console.print(panel)

def main():
    parser = argparse.ArgumentParser(
        description="Track daily habits with streak counting",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # Add habit
    add_parser = subparsers.add_parser("add", help="Add a new habit")
    add_parser.add_argument("name", help="Name of the habit")

    # Remove habit
    remove_parser = subparsers.add_parser("remove", help="Remove an existing habit")
    remove_parser.add_argument("name", help="Name of the habit")

    # Mark habit
    mark_parser = subparsers.add_parser("mark", help="Mark a habit as done")
    mark_parser.add_argument("name", help="Name of the habit")
    mark_parser.add_argument("--date", help="Date in YYYY-MM-DD format (default: today)")

    # List habits
    subparsers.add_parser("list", help="List all habits with streaks")

    # Calendar
    cal_parser = subparsers.add_parser("calendar", help="Display calendar view")
    cal_parser.add_argument("--year", type=int, default=datetime.now().year, help="Year (default: current)")
    cal_parser.add_argument("--month", type=int, default=datetime.now().month, help="Month (1-12, default: current)")

    # Stats
    stats_parser = subparsers.add_parser("stats", help="Show statistics")
    stats_parser.add_argument("habit", nargs="?", help="Name of the habit (optional for overall)")

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return

    with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}")) as progress:
        task = progress.add_task("Processing...", total=1)
        if args.command == "add":
            add_habit(args.name)
        elif args.command == "remove":
            remove_habit(args.name)
        elif args.command == "mark":
            mark_habit(args.name, args.date)
        elif args.command == "list":
            list_habits()
        elif args.command == "calendar":
            calendar_view(args.year, args.month)
        elif args.command == "stats":
            stats(args.habit)
        progress.update(task, advance=1)

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user[/yellow]")
    except Exception as e:
        console.print(f"[bold red]Error: {e}[/bold red]")