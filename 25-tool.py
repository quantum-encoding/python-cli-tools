#!/usr/bin/env python3
"""
Bandwidth Monitor - Monitor network bandwidth usage in real-time

DESCRIPTION:
This tool provides real-time monitoring of network bandwidth usage, including:
- Real-time graph of bandwidth rates per interface
- Data usage statistics (sent, received, total bytes)
- Speed test for download bandwidth

The tool uses psutil for network statistics and rich for beautiful console output.

EXAMPLES:
    python bandwidth-monitor.py --help
    python bandwidth-monitor.py --real-time
    python bandwidth-monitor.py --usage
    python bandwidth-monitor.py --speed-test
"""

import argparse
import time
import urllib.request
from rich.console import Console
from rich.live import Live
from rich.table import Table
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn
import psutil

console = Console()

def get_interfaces():
    """Get list of network interfaces."""
    return list(psutil.net_if_addrs().keys())

def get_usage():
    """Get current network usage counters per interface."""
    counters = psutil.net_io_counters(pernic=True)
    return {iface: (c.bytes_sent, c.bytes_recv, c.bytes_sent + c.bytes_recv) for iface, c in counters.items() if c}

def real_time_monitor():
    """Display real-time bandwidth graph per interface."""
    console.print(Panel("[bold cyan]Real-Time Bandwidth Monitor[/bold cyan]\nPress Ctrl+C to stop.", border_style="cyan"))
    
    initial = get_usage()
    time.sleep(1)
    
    with Live(console=console, refresh_per_second=1) as live:
        while True:
            current = get_usage()
            table = Table(title="Real-Time Bandwidth (MB/s)")
            table.add_column("Interface", style="cyan", no_wrap=True)
            table.add_column("Sent", style="green", justify="right")
            table.add_column("Received", style="red", justify="right")
            table.add_column("Total Rate", style="yellow", justify="right")
            
            for iface in get_interfaces():
                if iface in initial and iface in current:
                    sent_rate = (current[iface][0] - initial[iface][0]) / 1024 / 1024
                    recv_rate = (current[iface][1] - initial[iface][1]) / 1024 / 1024
                    total_rate = sent_rate + recv_rate
                    table.add_row(iface, f"{sent_rate:.2f}", f"{recv_rate:.2f}", f"{total_rate:.2f}")
            
            live.update(table)
            initial = current
            time.sleep(1)

def data_usage():
    """Display data usage per interface."""
    console.print("[bold cyan]Fetching data usage...[/bold cyan]")
    
    with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"), BarColumn(), TextColumn("[progress.percentage]{task.percentage:>3.0f}%")) as progress:
        task = progress.add_task("Collecting data...", total=100)
        for i in range(100):
            progress.update(task, advance=1)
            time.sleep(0.01)
    
    usage = get_usage()
    if not usage:
        console.print("[bold red]No network interfaces found or accessible.[/bold red]")
        return
    
    table = Table(title="Data Usage (MB)")
    table.add_column("Interface", style="cyan", no_wrap=True)
    table.add_column("Sent", style="green", justify="right")
    table.add_column("Received", style="red", justify="right")
    table.add_column("Total", style="yellow", justify="right")
    
    for iface, (sent, recv, total) in usage.items():
        table.add_row(iface, f"{sent/1024/1024:.2f}", f"{recv/1024/1024:.2f}", f"{total/1024/1024:.2f}")
    
    console.print(table)

def speed_test():
    """Perform a simple download speed test."""
    console.print("[bold cyan]Running download speed test...[/bold cyan]")
    
    url = "http://speedtest.tele2.net/1MB.zip"  # 1MB test file
    test_size_mb = 1.0
    
    with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"), BarColumn(), TextColumn("[progress.percentage]{task.percentage:>3.0f}%")) as progress:
        task = progress.add_task("Downloading test file...", total=100)
        
        start_time = time.time()
        try:
            with urllib.request.urlopen(url) as response:
                data = b""
                total_size = int(response.headers.get('content-length', 0))
                chunk_size = 8192
                downloaded = 0
                
                while True:
                    chunk = response.read(chunk_size)
                    if not chunk:
                        break
                    data += chunk
                    downloaded += len(chunk)
                    if total_size:
                        progress.update(task, completed=(downloaded / total_size) * 100)
                    time.sleep(0.01)  # Simulate progress
            
            end_time = time.time()
            actual_size = len(data) / 1024 / 1024  # MB
            duration = end_time - start_time
            if duration > 0:
                speed = actual_size / duration  # MB/s
                console.print(f"[bold green]✓ Download speed: {speed:.2f} MB/s[/bold green]")
            else:
                console.print("[bold red]Speed test failed: Invalid duration.[/bold red]")
        except Exception as e:
            console.print(f"[bold red]Speed test failed: {e}[/bold red]")

def main():
    parser = argparse.ArgumentParser(
        description="Monitor network bandwidth usage in real-time",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python bandwidth-monitor.py --real-time    # Real-time bandwidth graph
  python bandwidth-monitor.py --usage        # Data usage per interface
  python bandwidth-monitor.py --speed-test   # Download speed test
        """
    )
    
    parser.add_argument('--real-time', action='store_true', help='Start real-time bandwidth monitoring with graph')
    parser.add_argument('--usage', action='store_true', help='Show data usage statistics per interface')
    parser.add_argument('--speed-test', action='store_true', help='Run a download speed test')
    
    args = parser.parse_args()
    
    if args.real_time:
        real_time_monitor()
    elif args.usage:
        data_usage()
    elif args.speed_test:
        speed_test()
    else:
        parser.print_help()

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user.[/yellow]")
    except Exception as e:
        console.print(f"[bold red]Error: {e}[/bold red]")