#!/usr/bin/env python3
"""
Subnet Calculator - Calculate subnet masks and IP ranges

This tool calculates and displays subnet information for a given IP address and CIDR prefix.
It supports CIDR notation, displays IP ranges, usable IPs, and allows exporting results to a file.

Usage:
    python subnet-calculator.py <ip/cidr> [options]

Examples:
    python subnet-calculator.py 192.168.1.0/24
    python subnet-calculator.py 10.0.0.0/16 --export results.json --format json
    python subnet-calculator.py 172.16.0.0/20 --export results.csv --format csv --verbose

Required features:
- CIDR notation input
- IP ranges calculation
- Usable IPs count and range
- Export to JSON or CSV
"""

import argparse
import json
import csv
import ipaddress
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich import print as rprint

console = Console()

def calculate_subnet_info(ip_cidr):
    """Calculate subnet details from IP/CIDR."""
    try:
        network = ipaddress.ip_network(ip_cidr, strict=False)
        broadcast = network.broadcast_address
        num_addresses = network.num_addresses
        usable_ips = num_addresses - 2 if network.prefixlen < 31 else num_addresses
        first_usable = network.network_address + 1 if usable_ips > 0 else None
        last_usable = broadcast - 1 if usable_ips > 0 else None
        
        return {
            "network_address": str(network.network_address),
            "subnet_mask": str(network.netmask),
            "broadcast_address": str(broadcast),
            "cidr": ip_cidr,
            "total_addresses": num_addresses,
            "usable_ips": usable_ips,
            "usable_range": f"{first_usable} - {last_usable}" if first_usable else "N/A",
            "ip_version": "IPv6" if network.version == 6 else "IPv4"
        }
    except ValueError as e:
        raise ValueError(f"Invalid IP/CIDR: {e}")

def display_results(info):
    """Display subnet information in a rich table."""
    table = Table(title="[bold cyan]Subnet Calculator Results[/bold cyan]")
    table.add_column("Property", style="yellow", justify="right")
    table.add_column("Value", style="green")
    
    table.add_row("Network Address", info["network_address"])
    table.add_row("Subnet Mask", info["subnet_mask"])
    table.add_row("Broadcast Address", info["broadcast_address"])
    table.add_row("CIDR", info["cidr"])
    table.add_row("Total Addresses", str(info["total_addresses"]))
    table.add_row("Usable IPs", str(info["usable_ips"]))
    table.add_row("Usable Range", info["usable_range"])
    table.add_row("IP Version", info["ip_version"])
    
    console.print(table)

def export_results(info, output_file, format_type):
    """Export results to a file in JSON or CSV format."""
    with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}")) as progress:
        task = progress.add_task("Exporting results...", total=1)
        
        if format_type.lower() == "json":
            with open(output_file, 'w') as f:
                json.dump(info, f, indent=4)
        elif format_type.lower() == "csv":
            with open(output_file, 'w', newline='') as f:
                writer = csv.writer(f)
                writer.writerow(["Property", "Value"])
                for key, value in info.items():
                    writer.writerow([key, value])
        else:
            raise ValueError("Unsupported export format. Use 'json' or 'csv'.")
        
        progress.update(task, advance=1)
    
    console.print(f"[bold green]Results exported to {output_file}[/bold green]")

def main():
    parser = argparse.ArgumentParser(
        description="Calculate subnet masks and IP ranges",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python subnet-calculator.py 192.168.1.0/24
  python subnet-calculator.py 10.0.0.0/16 --export results.json --format json
  python subnet-calculator.py 172.16.0.0/20 --export results.csv --format csv --verbose
        """
    )
    
    parser.add_argument("ip_cidr", help="IP address with CIDR notation (e.g., 192.168.1.0/24)")
    parser.add_argument("--export", "-e", help="Export results to file")
    parser.add_argument("--format", "-f", choices=["json", "csv"], default="json", help="Export format (default: json)")
    parser.add_argument("--verbose", "-v", action="store_true", help="Verbose output")
    
    args = parser.parse_args()
    
    try:
        console.print(Panel("[bold blue]Subnet Calculator[/bold blue]\nCalculating subnet information...", border_style="blue"))
        
        info = calculate_subnet_info(args.ip_cidr)
        
        display_results(info)
        
        if args.export:
            export_results(info, args.export, args.format)
        
        console.print("[bold green]✓ Calculation complete![/bold green]")
        
        if args.verbose:
            console.print(f"[dim]Processed: {args.ip_cidr}[/dim]")
    
    except Exception as e:
        console.print(f"[bold red]Error: {e}[/bold red]")
        return 1
    
    return 0

if __name__ == "__main__":
    try:
        exit(main())
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user[/yellow]")