#!/usr/bin/env python3
"""
Ping Monitor - Monitor host availability with ping and alerts

This tool continuously pings multiple hosts at specified intervals, tracks consecutive failures,
alerts when the failure threshold is exceeded, and logs all ping results to a file.
Uses the rich library for beautiful colored output, tables, and progress indicators.

Features:
- Monitor multiple hosts simultaneously
- Configurable ping interval
- Alert threshold for consecutive failures
- History logging to a file
- Rich CLI output with colors, tables, and progress bars

Examples:
    # Basic usage: monitor google.com and 8.8.8.8 every 60 seconds, alert after 3 failures
    python ping-monitor.py --hosts google.com 8.8.8.8

    # Custom interval, threshold, and log file
    python ping-monitor.py --hosts google.com 8.8.8.8 --interval 30 --threshold 2 --log-file my_ping.log

    # Monitor localhost with verbose output
    python ping-monitor.py --hosts localhost --verbose --interval 10

    # Help
    python ping-monitor.py --help
"""

import argparse
import subprocess
import time
import datetime
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn

console = Console()

def ping_host(host):
    """Ping a host once and return success status."""
    try:
        result = subprocess.run(['ping', '-c', '1', host], capture_output=True, text=True, timeout=5)
        return result.returncode == 0
    except subprocess.TimeoutExpired:
        return False
    except Exception:
        return False

def log_ping(log_file, timestamp, host, success):
    """Log a ping result to the log file."""
    with open(log_file, 'a') as f:
        status = 'up' if success else 'down'
        f.write(f"{timestamp.isoformat()} {host} {status}\n")

def main():
    parser = argparse.ArgumentParser(
        description="Monitor host availability with ping and alerts",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
    python ping-monitor.py --hosts google.com 8.8.8.8
    python ping-monitor.py --hosts google.com 8.8.8.8 --interval 30 --threshold 2 --log-file ping.log
    python ping-monitor.py --hosts localhost --verbose --interval 10
        """
    )
    parser.add_argument('--hosts', nargs='+', required=True, help='List of hosts to monitor (e.g., google.com 8.8.8.8)')
    parser.add_argument('--interval', type=int, default=60, help='Ping interval in seconds (default: 60)')
    parser.add_argument('--threshold', type=int, default=3, help='Consecutive failure threshold for alerts (default: 3)')
    parser.add_argument('--log-file', default='ping_monitor.log', help='Path to log file (default: ping_monitor.log)')
    parser.add_argument('--verbose', action='store_true', help='Enable verbose output')

    args = parser.parse_args()

    hosts = args.hosts
    interval = args.interval
    threshold = args.threshold
    log_file = args.log_file
    verbose = args.verbose

    # Initialize status for each host
    status = {host: {'last_time': None, 'status': 'unknown', 'fail_count': 0, 'alerted': False} for host in hosts}

    console.print(Panel(f"Starting Ping Monitor for hosts: {', '.join(hosts)}\nInterval: {interval}s, Threshold: {threshold}, Log: {log_file}",
                        title="Info", border_style="blue"))

    try:
        while True:
            with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}")) as progress:
                task = progress.add_task(f"Pinging {len(hosts)} hosts...", total=len(hosts))
                for host in hosts:
                    success = ping_host(host)
                    now = datetime.datetime.now()
                    if success:
                        status[host]['fail_count'] = 0
                        status[host]['alerted'] = False
                        status[host]['status'] = '[green]up[/green]'
                    else:
                        status[host]['fail_count'] += 1
                        status[host]['status'] = '[red]down[/red]'

                    status[host]['last_time'] = now

                    log_ping(log_file, now, host, success)

                    if status[host]['fail_count'] >= threshold and not status[host]['alerted']:
                        console.print(f"[bold red]ALERT: {host} is down ({status[host]['fail_count']} consecutive failures)[/bold red]")
                        status[host]['alerted'] = True

                    if verbose:
                        console.print(f"[cyan]{host}[/cyan]: {'up' if success else 'down'}")

                    progress.update(task, advance=1)

            # Display status table
            table = Table(title="Current Host Status")
            table.add_column("Host", style="cyan", no_wrap=True)
            table.add_column("Status", style="bold")
            table.add_column("Last Check", style="yellow")
            table.add_column("Consecutive Fails", style="red")
            for host in hosts:
                last_time = status[host]['last_time'].strftime('%Y-%m-%d %H:%M:%S') if status[host]['last_time'] else 'Never'
                table.add_row(host, status[host]['status'], last_time, str(status[host]['fail_count']))
            console.print(table)

            console.print(f"[dim]Next check in {interval} seconds...[/dim]")
            time.sleep(interval)

    except KeyboardInterrupt:
        console.print("\n[yellow]Monitoring stopped by user[/yellow]")
    except Exception as e:
        console.print(f"[bold red]Error: {e}[/bold red]")

if __name__ == "__main__":
    main()