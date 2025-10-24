#!/usr/bin/env python3
"""
Memory Usage Monitor - Monitor system and process memory usage in real-time.

This tool provides a real-time view of system memory usage and a list of processes
sorted by various criteria. It includes alerts for high memory usage and uses
rich library for beautiful colored output.

Usage:
    python memory-monitor.py [options]

Examples:
    python memory-monitor.py --help
    python memory-monitor.py --refresh-rate 2 --sort-by memory --limit 10 --alert-threshold 80
    python memory-monitor.py --pid 1234 --sort-by pid
"""

import argparse
import time
import psutil
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.live import Live
from rich import print as rprint
from rich.progress import Progress, SpinnerColumn, TextColumn

console = Console()

def get_system_memory():
    mem = psutil.virtual_memory()
    return {
        'total': mem.total,
        'available': mem.available,
        'used': mem.used,
        'percentage': mem.percent
    }

def get_processes(limit=None, sort_by='memory'):
    processes = []
    for proc in psutil.process_iter(['pid', 'name', 'memory_info', 'memory_percent']):
        try:
            info = proc.info
            if info['memory_info']:
                processes.append({
                    'pid': info['pid'],
                    'name': info['name'],
                    'memory_used': info['memory_info'].rss,
                    'memory_percent': info['memory_percent'] or 0
                })
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    
    if sort_by == 'memory':
        processes.sort(key=lambda x: x['memory_used'], reverse=True)
    elif sort_by == 'pid':
        processes.sort(key=lambda x: x['pid'])
    elif sort_by == 'name':
        processes.sort(key=lambda x: x['name'])
    elif sort_by == 'percent':
        processes.sort(key=lambda x: x['memory_percent'], reverse=True)
    
    if limit:
        processes = processes[:limit]
    return processes

def format_bytes(bytes_val):
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if bytes_val < 1024.0:
            return f"{bytes_val:.2f} {unit}"
        bytes_val /= 1024.0
    return f"{bytes_val:.2f} PB"

def display_memory_table(processes, system_mem, alert_threshold):
    table = Table(title="[bold cyan]Process Memory Usage[/bold cyan]")
    table.add_column("PID", style="magenta", justify="right")
    table.add_column("Name", style="cyan")
    table.add_column("Memory Used", style="green", justify="right")
    table.add_column("Memory %", style="yellow", justify="right")
    
    alert_triggered = False
    for proc in processes:
        if proc['memory_percent'] >= alert_threshold:
            style = "bold red"
            alert_triggered = True
        else:
            style = "white"
        table.add_row(
            str(proc['pid']),
            proc['name'],
            format_bytes(proc['memory_used']),
            f"{proc['memory_percent']:.2f}%",
            style=style
        )
    
    sys_panel = Panel(
        f"Total: {format_bytes(system_mem['total'])}\n"
        f"Used: {format_bytes(system_mem['used'])} ({system_mem['percentage']:.2f}%)\n"
        f"Available: {format_bytes(system_mem['available'])}",
        title="[bold blue]System Memory[/bold blue]",
        border_style="blue"
    )
    
    if alert_triggered:
        console.print("[bold red]⚠️ ALERT: Some processes exceed memory threshold![/bold red]")
    
    console.print(sys_panel)
    console.print(table)

def main():
    parser = argparse.ArgumentParser(
        description="Monitor system and process memory usage in real-time.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s --help
  %(prog)s --refresh-rate 2 --sort-by memory --limit 10 --alert-threshold 80
  %(prog)s --pid 1234 --sort-by pid
        """
    )
    parser.add_argument(
        '--refresh-rate', '-r',
        type=int,
        default=1,
        help='Refresh rate in seconds (default: 1)'
    )
    parser.add_argument(
        '--sort-by', '-s',
        choices=['memory', 'pid', 'name', 'percent'],
        default='memory',
        help='Sort processes by: memory (default), pid, name, percent'
    )
    parser.add_argument(
        '--limit', '-l',
        type=int,
        default=20,
        help='Limit number of processes to display (default: 20)'
    )
    parser.add_argument(
        '--alert-threshold', '-a',
        type=float,
        default=90.0,
        help='Alert threshold for process memory percentage (default: 90.0)'
    )
    parser.add_argument(
        '--pid',
        type=int,
        help='Monitor only specific PID (overrides process list)'
    )
    parser.add_argument(
        '--once', '-o',
        action='store_true',
        help='Run once and exit (no real-time monitoring)'
    )
    
    args = parser.parse_args()
    
    if args.pid:
        # Monitor specific process
        try:
            proc = psutil.Process(args.pid)
            with console.status(f"[bold green]Monitoring PID {args.pid}...[/bold green]") as status:
                while True:
                    mem_info = proc.memory_info()
                    mem_percent = proc.memory_percent()
                    console.clear()
                    panel = Panel(
                        f"PID: {args.pid}\n"
                        f"Name: {proc.name()}\n"
                        f"Memory Used: {format_bytes(mem_info.rss)}\n"
                        f"Memory %: {mem_percent:.2f}%",
                        title="[bold cyan]Process Memory Monitor[/bold cyan]",
                        border_style="cyan"
                    )
                    console.print(panel)
                    if mem_percent >= args.alert_threshold:
                        console.print("[bold red]⚠️ ALERT: Memory usage exceeded threshold![/bold red]")
                    if args.once:
                        break
                    time.sleep(args.refresh_rate)
        except psutil.NoSuchProcess:
            console.print(f"[bold red]Error: Process with PID {args.pid} not found.[/bold red]")
        except KeyboardInterrupt:
            console.print("\n[yellow]Monitoring stopped.[/yellow]")
    else:
        # System-wide monitoring
        try:
            with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                console=console,
                transient=True
            ) as progress:
                task = progress.add_task("[cyan]Initializing memory monitor...", total=None)
                time.sleep(0.5)  # Simulate init
                progress.update(task, completed=True)
            
            if args.once:
                system_mem = get_system_memory()
                processes = get_processes(limit=args.limit, sort_by=args.sort_by)
                display_memory_table(processes, system_mem, args.alert_threshold)
            else:
                with Live(console=console, refresh_per_second=1, screen=True) as live:
                    while True:
                        system_mem = get_system_memory()
                        processes = get_processes(limit=args.limit, sort_by=args.sort_by)
                        live.update(display_memory_table(processes, system_mem, args.alert_threshold))
                        time.sleep(args.refresh_rate)
        except KeyboardInterrupt:
            console.print("\n[yellow]Monitoring stopped.[/yellow]")
        except Exception as e:
            console.print(f"[bold red]Error: {e}[/bold red]")

if __name__ == "__main__":
    main()