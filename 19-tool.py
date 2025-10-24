#!/usr/bin/env python3
"""
Port Scanner - Scan open ports on local or remote hosts

This tool scans a specified range of ports on a given host, detects open ports,
attempts basic service detection by reading banners, displays results with a
progress bar, and optionally exports the report to a JSON file.

Features:
- Range scanning: Specify start and end ports.
- Service detection: Attempts to read service banners on open ports.
- Progress bar: Visual progress during scanning using Rich.
- Report export: Saves results to a JSON file.

Usage:
    python port-scanner.py -h
    python port-scanner.py --host 127.0.0.1 --start 1 --end 100
    python port-scanner.py --host example.com --ports 22,80,443 --output results.json --timeout 2

Examples:
    Scan localhost for ports 1 to 1024:
    python port-scanner.py --host localhost --start 1 --end 1024

    Scan specific ports on a remote host with custom timeout and export:
    python port-scanner.py --host 192.168.1.1 --ports 21,22,23,25,53,80,110,143,443,993,995 --timeout 3 --output scan_results.json
"""

import argparse
import socket
import json
import sys
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn
from rich.table import Table
from rich.panel import Panel
from rich import print as rprint

console = Console()

def scan_port(host, port, timeout=1):
    """Scan a single port and attempt service detection."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.settimeout(timeout)
            result = sock.connect_ex((host, port))
            if result == 0:
                # Try to get service banner
                try:
                    sock.send(b'HEAD / HTTP/1.0\r\n\r\n')  # For HTTP-like services
                    banner = sock.recv(1024).decode('utf-8', errors='ignore').strip()
                    if not banner:
                        banner = "Open (no banner)"
                except:
                    banner = "Open (no banner)"
                return True, banner
            else:
                return False, None
    except socket.gaierror:
        raise ValueError(f"Invalid host: {host}")
    except Exception as e:
        return False, str(e)

def main():
    parser = argparse.ArgumentParser(
        description="Scan open ports on local or remote hosts",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python port-scanner.py --host 127.0.0.1 --start 1 --end 100
  python port-scanner.py --host example.com --ports 22,80,443 --output results.json --timeout 2
        """
    )
    parser.add_argument('--host', '-H', required=True, help='Target host (IP or domain)')
    parser.add_argument('--start', '-s', type=int, default=1, help='Start port (default: 1)')
    parser.add_argument('--end', '-e', type=int, default=1024, help='End port (default: 1024)')
    parser.add_argument('--ports', '-p', help='Comma-separated list of specific ports (overrides start/end)')
    parser.add_argument('--timeout', '-t', type=float, default=1.0, help='Timeout for each port scan in seconds (default: 1.0)')
    parser.add_argument('--output', '-o', help='Output file to save results as JSON')
    parser.add_argument('--verbose', '-v', action='store_true', help='Enable verbose output')

    args = parser.parse_args()

    # Validate arguments
    if args.ports:
        try:
            ports = [int(p.strip()) for p in args.ports.split(',')]
        except ValueError:
            console.print("[bold red]Error: Invalid port list. Use comma-separated integers.[/bold red]")
            sys.exit(1)
    else:
        if args.start < 1 or args.end > 65535 or args.start > args.end:
            console.print("[bold red]Error: Invalid port range. Ports must be between 1 and 65535, start <= end.[/bold red]")
            sys.exit(1)
        ports = list(range(args.start, args.end + 1))

    console.print(Panel(f"Scanning host: {args.host}\nPorts: {len(ports)} ({min(ports)} to {max(ports)} if range)\nTimeout: {args.timeout}s", title="Port Scanner", border_style="cyan"))

    results = []
    open_ports = 0

    with Progress(SpinnerColumn(), BarColumn(), TextColumn("[progress.percentage]{task.percentage:>3.0f}%"), TextColumn("Scanning port {task.fields[port]}...")) as progress:
        task = progress.add_task("Scanning", total=len(ports), port="")

        for port in ports:
            progress.update(task, advance=0, port=str(port))
            is_open, banner = scan_port(args.host, port, args.timeout)
            if is_open:
                open_ports += 1
                results.append({"port": port, "service": banner})
                if args.verbose:
                    console.print(f"[green]Port {port}: OPEN - {banner}[/green]")
            progress.update(task, advance=1)

    # Display results
    if results:
        table = Table(title=f"Open Ports on {args.host}")
        table.add_column("Port", style="cyan", justify="right")
        table.add_column("Service", style="green")
        for res in results:
            table.add_row(str(res["port"]), res["service"])
        console.print(table)
    else:
        console.print("[yellow]No open ports found.[/yellow]")

    console.print(f"[bold blue]Scan complete. Found {open_ports} open ports.[/bold blue]")

    # Export report
    if args.output:
        try:
            with open(args.output, 'w') as f:
                json.dump({"host": args.host, "open_ports": results}, f, indent=4)
            console.print(f"[bold green]Results exported to {args.output}[/bold green]")
        except Exception as e:
            console.print(f"[bold red]Error exporting to {args.output}: {e}[/bold red]")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]Scan interrupted by user.[/yellow]")
    except ValueError as e:
        console.print(f"[bold red]Error: {e}[/bold red]")
        sys.exit(1)
    except Exception as e:
        console.print(f"[bold red]Unexpected error: {e}[/bold red]")
        sys.exit(1)