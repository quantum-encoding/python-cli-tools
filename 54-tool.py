#!/usr/bin/env python3
"""
Pomodoro Timer - Terminal-based Pomodoro technique timer

Description: Implements the Pomodoro technique with customizable work and break intervals.
Features:
- Work/break cycles with progress bars
- Sound alerts at cycle ends
- Session logging to JSON file
- Statistics display

Examples:
  python pomodoro.py start --work 25 --short-break 5 --long-break 15 --cycles 4
  python pomodoro.py stats
"""

import argparse
import time
import os
import json
from datetime import datetime
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn, TimeRemainingColumn
from rich.table import Table
from rich.panel import Panel

console = Console()

LOG_FILE = os.path.expanduser("~/.pomodoro_log.json")

def load_log():
    if os.path.exists(LOG_FILE):
        with open(LOG_FILE, 'r') as f:
            return json.load(f)
    return []

def save_log(log):
    with open(LOG_FILE, 'w') as f:
        json.dump(log, f, indent=2)

def alert():
    os.system('echo -e "\a"')  # Bell sound, works on most terminals

def run_timer(duration_minutes, label):
    duration_seconds = duration_minutes * 60
    console.print(Panel(f"Starting {label} for {duration_minutes} minutes", title="Timer", border_style="green"))
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
        TimeRemainingColumn(),
    ) as progress:
        task = progress.add_task(f"{label}...", total=duration_seconds)
        start_time = time.time()
        while not progress.finished:
            elapsed = time.time() - start_time
            progress.update(task, completed=min(elapsed, duration_seconds))
            time.sleep(1)
            if elapsed >= duration_seconds:
                break
    console.print(f"[bold green]{label} complete![/bold green]")
    alert()

def start_sessions(work, short_break, long_break, cycles):
    log = load_log()
    for i in range(cycles):
        run_timer(work, f"Work Session {i+1}")
        log.append({
            "type": "work",
            "duration": work,
            "timestamp": datetime.now().isoformat()
        })
        if i < cycles - 1:
            if (i + 1) % 4 == 0:  # Every 4th work, long break
                run_timer(long_break, "Long Break")
                log.append({
                    "type": "long_break",
                    "duration": long_break,
                    "timestamp": datetime.now().isoformat()
                })
            else:
                run_timer(short_break, "Short Break")
                log.append({
                    "type": "short_break",
                    "duration": short_break,
                    "timestamp": datetime.now().isoformat()
                })
    save_log(log)
    console.print("[bold green]All sessions complete![/bold green]")

def show_stats():
    log = load_log()
    total_work = sum(s['duration'] for s in log if s['type'] == 'work')
    total_short_breaks = sum(s['duration'] for s in log if s['type'] == 'short_break')
    total_long_breaks = sum(s['duration'] for s in log if s['type'] == 'long_break')
    num_cycles = len([s for s in log if s['type'] == 'work'])
    table = Table(title="Pomodoro Statistics")
    table.add_column("Metric", style="cyan")
    table.add_column("Value", style="green")
    table.add_row("Total Work Time (minutes)", str(total_work))
    table.add_row("Total Short Break Time (minutes)", str(total_short_breaks))
    table.add_row("Total Long Break Time (minutes)", str(total_long_breaks))
    table.add_row("Number of Cycles", str(num_cycles))
    console.print(table)

def main():
    parser = argparse.ArgumentParser(
        description="Terminal-based Pomodoro technique timer",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""Examples:
  python pomodoro.py start --work 25 --short-break 5 --long-break 15 --cycles 4
  python pomodoro.py stats
        """
    )
    subparsers = parser.add_subparsers(dest='command', help='Available commands')
    start_parser = subparsers.add_parser('start', help='Start Pomodoro sessions')
    start_parser.add_argument('--work', type=int, default=25, help='Work duration in minutes (default: 25)')
    start_parser.add_argument('--short-break', type=int, default=5, help='Short break duration in minutes (default: 5)')
    start_parser.add_argument('--long-break', type=int, default=15, help='Long break duration in minutes (default: 15)')
    start_parser.add_argument('--cycles', type=int, default=4, help='Number of work cycles (default: 4)')
    stats_parser = subparsers.add_parser('stats', help='Show statistics')
    args = parser.parse_args()
    if args.command == 'start':
        start_sessions(args.work, args.short_break, args.long_break, args.cycles)
    elif args.command == 'stats':
        show_stats()
    else:
        parser.print_help()

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user[/yellow]")
    except Exception as e:
        console.print(f"[bold red]Error: {e}[/bold red]")