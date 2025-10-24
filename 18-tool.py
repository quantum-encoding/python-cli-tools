#!/usr/bin/env python3
"""
Process Monitor - Monitor system processes with CPU/memory usage

This tool provides real-time monitoring of system processes, displaying CPU and memory usage.
It allows sorting by usage, killing processes, and exporting data to CSV or JSON.

Usage:
    python process-monitor.py [options]

Examples:
    # Monitor processes sorted by CPU usage, updating every 2 seconds
    python process-monitor.py --sort cpu --interval 2

    # Monitor processes sorted by memory usage
    python process-monitor.py --sort memory

    # Kill a process by PID
    python process-monitor.py --kill 1234

    # Export process data to CSV
    python process-monitor.py --export processes.csv

    # Export process data to JSON
    python process-monitor.py --export processes.json

    # Display help
    python process-monitor.py --help
"""

import argparse
import csv
import json
import time
import psutil
from rich.console import Console
from rich.live import Live
from rich.table import Table
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn
from rich import print as rprint

console = Console()

def get_processes(sort_by='cpu', interval=1.0):
    """Get list of processes with CPU and memory usage."""
    processes = []
    # Get initial CPU percentages
    for proc in psutil.process_iter(attrs=['pid', 'name']):
        try:
            proc.cpu_percent(interval=0.1)  # Short interval for initial
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass

    time.sleep(interval)  # Wait for accurate CPU measurement

    for proc in psutil.process_iter(attrs=['pid', 'name', 'cpu_percent', 'memory_percent']):
        try:
            info = proc.info
            processes.append({
                'pid': info['pid'],
                'name': info['name'],
                'cpu': info['cpu_percent'] or 0,
                'memory': info['memory_percent'] or 0
            })
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass

    if sort_by == 'cpu':
        processes.sort(key=lambda x: x['cpu'], reverse=True)
    elif sort_by == 'memory':
        processes.sort(key=lambda x: x['memory'], reverse=True)

    return processes

def create_table(processes):
    """Create a Rich table for processes."""
    table = Table(title="System Processes")
    table.add_column("PID", style="cyan", justify="right")
    table.add_column("Name", style="magenta")
    table.add_column("CPU %", style="green", justify="right")
    table.add_column("Memory %", style="yellow", justify="right")

    for proc in processes:
        table.add_row(
            str(proc['pid']),
            proc['name'],
            f"{proc['cpu']:.1f}",
            f"{proc['memory']:.1f}"
        )

    return table

def kill_process(pid):
    """Kill a process by PID."""
    try:
        proc = psutil.Process(pid)
        proc.kill()
        console.print(f"[bold green]✓ Killed process {pid} ({proc.name()})[/bold green]")
    except psutil.NoSuchProcess:
        console.print(f"[bold red]✗ No process with PID {pid}[/bold red]")
    except psutil.AccessDenied:
        console.print(f"[bold red]✗ Permission denied to kill process {pid}[/bold red]")
    except Exception as e:
        console.print(f"[bold red]✗ Error killing process: {e}[/bold red]")

def export_data(processes, filename):
    """Export process data to file."""
    with Progress(SpinnerColumn(), BarColumn(), TextColumn("[progress.description]{task.description}")) as progress:
        task = progress.add_task(f"Exporting to {filename}...", total=len(processes))

        if filename.endswith('.json'):
            with open(filename, 'w') as f:
                json.dump(processes, f, indent=2)
        elif filename.endswith('.csv'):
            with open(filename, 'w', newline='') as f:
                writer = csv.DictWriter(f, fieldnames=['pid', 'name', 'cpu', 'memory'])
                writer.writeheader()
                for proc in processes:
                    writer.writerow(proc)
                    progress.update(task, advance=1)
        else:
            raise ValueError("Unsupported file format. Use .csv or .json")

    console.print(f"[bold green]✓ Exported {len(processes)} processes to {filename}[/bold green]")

def monitor_processes(sort_by, interval):
    """Monitor processes in real-time."""
    console.print(Panel("Press Ctrl+C to stop monitoring", title="Info", border_style="cyan"))

    with Live(console=console, refresh_per_second=1) as live:
        try:
            while True:
                processes = get_processes(sort_by, interval)
                table = create_table(processes)
                live.update(table)
                time.sleep(interval)
        except KeyboardInterrupt:
            console.print("\n[yellow]Monitoring stopped[/yellow]")

def main():
    parser = argparse.ArgumentParser(
        description="Monitor system processes with CPU/memory usage",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )

    parser.add_argument(
        '--sort', '-s',
        choices=['cpu', 'memory'],
        default='cpu',
        help='Sort processes by CPU or memory usage (default: cpu)'
    )
    parser.add_argument(
        '--interval', '-i',
        type=float,
        default=2.0,
        help='Update interval in seconds for monitoring (default: 2.0)'
    )
    parser.add_argument(
        '--kill', '-k',
        type=int,
        help='Kill process by PID'
    )
    parser.add_argument(
        '--export', '-e',
        help='Export process data to file (CSV or JSON)'
    )

    args = parser.parse_args()

    if args.kill:
        kill_process(args.kill)
    elif args.export:
        try:
            processes = get_processes(args.sort, 1.0)
            export_data(processes, args.export)
        except Exception as e:
            console.print(f"[bold red]✗ Export error: {e}[/bold red]")
    else:
        monitor_processes(args.sort, args.interval)

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user[/yellow]")
    except Exception as e:
        console.print(f"[bold red]Error: {e}[/bold red]")