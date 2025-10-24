#!/usr/bin/env python3
"""
System Information Display - Display comprehensive system information

This tool gathers and displays detailed system information including CPU, RAM, Disk,
OS details, and network interfaces. It uses rich for beautiful colored output and
supports exporting reports to JSON or text files.

Usage:
    python system-info.py [options]

Examples:
    python system-info.py                              # Display all info
    python system-info.py --cpu --ram                  # Display only CPU and RAM
    python system-info.py --export system-report.json  # Export to JSON
    python system-info.py --export system-report.txt   # Export to text
    python system-info.py --help                       # Show help

Options:
    --cpu              Show CPU information
    --ram              Show RAM information
    --disk             Show Disk information
    --os               Show OS information
    --network          Show Network information
    --all              Show all information (default if no specific options)
    --export FILE      Export report to FILE (supports .json or .txt)
    --progress         Show progress bar during info gathering
    --help             Show this help message
"""

import argparse
import json
import platform
import socket
import psutil
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn
from rich.table import Table
from rich.panel import Panel
from rich import print as rprint

console = Console()

def get_cpu_info():
    """Gather CPU information."""
    cpu_percent = psutil.cpu_percent(interval=1, percpu=True)
    cpu_count = psutil.cpu_count(logical=True)
    cpu_physical = psutil.cpu_count(logical=False)
    cpu_freq = psutil.cpu_freq()
    return {
        'Logical CPUs': cpu_count,
        'Physical CPUs': cpu_physical,
        'CPU Usage (%)': cpu_percent,
        'CPU Frequency (MHz)': f"{cpu_freq.current:.2f}" if cpu_freq else "N/A"
    }

def get_ram_info():
    """Gather RAM information."""
    mem = psutil.virtual_memory()
    return {
        'Total RAM (GB)': f"{mem.total / (1024**3):.2f}",
        'Used RAM (GB)': f"{mem.used / (1024**3):.2f}",
        'Free RAM (GB)': f"{mem.available / (1024**3):.2f}",
        'RAM Usage (%)': f"{mem.percent:.1f}"
    }

def get_disk_info():
    """Gather Disk information."""
    partitions = psutil.disk_partitions()
    disk_info = []
    for part in partitions:
        try:
            usage = psutil.disk_usage(part.mountpoint)
            disk_info.append({
                'Device': part.device,
                'Mountpoint': part.mountpoint,
                'File System': part.fstype,
                'Total (GB)': f"{usage.total / (1024**3):.2f}",
                'Used (GB)': f"{usage.used / (1024**3):.2f}",
                'Free (GB)': f"{usage.free / (1024**3):.2f}",
                'Usage (%)': f"{usage.percent:.1f}"
            })
        except PermissionError:
            continue
    return disk_info

def get_os_info():
    """Gather OS information."""
    return {
        'System': platform.system(),
        'Node Name': platform.node(),
        'Release': platform.release(),
        'Version': platform.version(),
        'Machine': platform.machine(),
        'Processor': platform.processor()
    }

def get_network_info():
    """Gather Network information."""
    interfaces = psutil.net_if_addrs()
    network_info = []
    for interface, addrs in interfaces.items():
        for addr in addrs:
            if addr.family == socket.AF_INET:  # IPv4
                network_info.append({
                    'Interface': interface,
                    'IP Address': addr.address,
                    'Netmask': addr.netmask,
                    'Broadcast': addr.broadcast
                })
            elif addr.family == socket.AF_INET6:  # IPv6
                network_info.append({
                    'Interface': interface,
                    'IP Address': addr.address,
                    'Netmask': addr.netmask,
                    'Broadcast': addr.broadcast
                })
    return network_info

def display_info(title, data, as_table=True):
    """Display information using rich."""
    if as_table and isinstance(data, list):
        table = Table(title=title)
        if data:
            for key in data[0].keys():
                table.add_column(key, style="cyan", no_wrap=True)
            for item in data:
                table.add_row(*[str(v) for v in item.values()])
        console.print(table)
    elif isinstance(data, dict):
        table = Table(title=title)
        table.add_column("Property", style="cyan", no_wrap=True)
        table.add_column("Value", style="green")
        for k, v in data.items():
            table.add_row(k, str(v))
        console.print(table)
    else:
        console.print(Panel(str(data), title=title, border_style="cyan"))

def export_report(data, filepath):
    """Export data to file."""
    if filepath.endswith('.json'):
        with open(filepath, 'w') as f:
            json.dump(data, f, indent=4)
        console.print(f"[bold green]Report exported to {filepath}[/bold green]")
    elif filepath.endswith('.txt'):
        with open(filepath, 'w') as f:
            for section, info in data.items():
                f.write(f"{section}:\n")
                if isinstance(info, dict):
                    for k, v in info.items():
                        f.write(f"  {k}: {v}\n")
                elif isinstance(info, list):
                    for item in info:
                        if isinstance(item, dict):
                            for k, v in item.items():
                                f.write(f"  {k}: {v}\n")
                            f.write("\n")
                f.write("\n")
        console.print(f"[bold green]Report exported to {filepath}[/bold green]")
    else:
        raise ValueError("Unsupported file format. Use .json or .txt")

def main():
    parser = argparse.ArgumentParser(
        description="Display comprehensive system information",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )
    parser.add_argument('--cpu', action='store_true', help='Show CPU information')
    parser.add_argument('--ram', action='store_true', help='Show RAM information')
    parser.add_argument('--disk', action='store_true', help='Show Disk information')
    parser.add_argument('--os', action='store_true', help='Show OS information')
    parser.add_argument('--network', action='store_true', help='Show Network information')
    parser.add_argument('--all', action='store_true', help='Show all information')
    parser.add_argument('--export', type=str, help='Export report to FILE (.json or .txt)')
    parser.add_argument('--progress', action='store_true', help='Show progress bar during info gathering')

    args = parser.parse_args()

    # If no specific options, show all
    if not any([args.cpu, args.ram, args.disk, args.os, args.network]):
        args.all = True

    console.print(Panel("[bold blue]System Information Display[/bold blue]", border_style="blue"))

    data = {}
    sections = []

    if args.cpu or args.all:
        sections.append(('CPU Information', get_cpu_info, 'cpu'))
    if args.ram or args.all:
        sections.append(('RAM Information', get_ram_info, 'ram'))
    if args.disk or args.all:
        sections.append(('Disk Information', get_disk_info, 'disk'))
    if args.os or args.all:
        sections.append(('OS Information', get_os_info, 'os'))
    if args.network or args.all:
        sections.append(('Network Information', get_network_info, 'network'))

    with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"), BarColumn(), disable=not args.progress) as progress:
        for title, func, key in sections:
            task = progress.add_task(f"Gathering {key} info...", total=1)
            info = func()
            progress.update(task, advance=1)
            display_info(title, info, as_table=(key in ['disk', 'network']))
            data[key] = info

    if args.export:
        try:
            export_report(data, args.export)
        except Exception as e:
            console.print(f"[bold red]Export error: {e}[/bold red]")

    console.print("[bold green]✓ Complete![/bold green]")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user[/yellow]")
    except Exception as e:
        console.print(f"[bold red]Error: {e}[/bold red]")