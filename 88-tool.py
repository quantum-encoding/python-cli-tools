#!/usr/bin/env python3
"""
IP Address Information - Get information about IP addresses

This tool provides geolocation, reverse DNS lookup, batch processing, and export functionality
for IP addresses using public APIs and standard library modules.

Usage:
    python ip-info.py [OPTIONS]

Examples:
    # Get info for a single IP
    python ip-info.py --ip 8.8.8.8

    # Batch lookup from file
    python ip-info.py --file ips.txt

    # Batch with export to JSON
    python ip-info.py --file ips.txt --export results.json --format json

    # Verbose output
    python ip-info.py --ip 8.8.8.8 --verbose
"""

import argparse
import socket
import json
import csv
import urllib.request
import urllib.error
from typing import Dict, List, Optional
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn
from rich.table import Table
from rich.panel import Panel
from rich import print as rprint

console = Console()

def get_geolocation(ip: str) -> Dict[str, str]:
    """Fetch geolocation data for an IP address using ipapi.co API."""
    try:
        with urllib.request.urlopen(f"http://ipapi.co/{ip}/json/") as response:
            data = json.loads(response.read().decode())
            if data.get('error'):
                return {'error': data['error']}
            return {
                'country': data.get('country_name', 'N/A'),
                'region': data.get('region', 'N/A'),
                'city': data.get('city', 'N/A'),
                'latitude': str(data.get('latitude', 'N/A')),
                'longitude': str(data.get('longitude', 'N/A')),
                'timezone': data.get('timezone', 'N/A'),
                'asn': str(data.get('asn', 'N/A')),
                'org': data.get('org', 'N/A')
            }
    except (urllib.error.URLError, json.JSONDecodeError) as e:
        return {'error': str(e)}

def get_reverse_dns(ip: str) -> str:
    """Perform reverse DNS lookup for an IP address."""
    try:
        hostname = socket.gethostbyaddr(ip)[0]
        return hostname
    except socket.herror:
        return 'N/A'

def process_single_ip(ip: str, verbose: bool = False) -> Dict[str, str]:
    """Process a single IP address and return all information."""
    if verbose:
        console.print(f"[cyan]Processing IP: {ip}[/cyan]")
    
    geo = get_geolocation(ip)
    rdns = get_reverse_dns(ip)
    
    result = {
        'ip': ip,
        'reverse_dns': rdns,
        **geo
    }
    return result

def process_batch(ips: List[str], verbose: bool = False) -> List[Dict[str, str]]:
    """Process a batch of IP addresses with progress bar."""
    results = []
    with Progress(
        SpinnerColumn(),
        BarColumn(),
        TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
        TextColumn("• {task.completed}/{task.total} IPs processed"),
        console=console,
    ) as progress:
        task = progress.add_task("Processing IPs...", total=len(ips))
        for ip in ips:
            if verbose:
                console.print(f"[cyan]Processing IP: {ip}[/cyan]")
            result = process_single_ip(ip.strip(), verbose)
            results.append(result)
            progress.update(task, advance=1)
    return results

def display_result(result: Dict[str, str]):
    """Display a single IP result in a rich table."""
    table = Table(title=f"IP Information for {result['ip']}")
    table.add_column("Property", style="cyan", no_wrap=True)
    table.add_column("Value", style="green")
    
    for key, value in result.items():
        if key != 'ip':
            table.add_row(key.replace('_', ' ').title(), value)
    
    console.print(table)

def display_batch_results(results: List[Dict[str, str]]):
    """Display batch results in a rich table."""
    if not results:
        console.print("[yellow]No results to display.[/yellow]")
        return
    
    table = Table(title="Batch IP Results")
    table.add_column("IP", style="cyan")
    table.add_column("Reverse DNS", style="green")
    table.add_column("Country", style="magenta")
    table.add_column("City", style="blue")
    table.add_column("ASN", style="yellow")
    
    for result in results:
        table.add_row(
            result['ip'],
            result['reverse_dns'],
            result.get('country', 'N/A'),
            result.get('city', 'N/A'),
            result.get('asn', 'N/A')
        )
    
    console.print(table)

def export_results(results: List[Dict[str, str]], output_file: str, format_type: str):
    """Export results to JSON or CSV."""
    if format_type.lower() == 'json':
        with open(output_file, 'w') as f:
            json.dump(results, f, indent=4)
        console.print(f"[green]Results exported to {output_file} (JSON)[/green]")
    elif format_type.lower() == 'csv':
        if results:
            fieldnames = results[0].keys()
            with open(output_file, 'w', newline='') as f:
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(results)
        console.print(f"[green]Results exported to {output_file} (CSV)[/green]")
    else:
        console.print("[red]Invalid export format. Use 'json' or 'csv'.[/red]")

def load_ips_from_file(file_path: str) -> List[str]:
    """Load IP addresses from a file, one per line."""
    try:
        with open(file_path, 'r') as f:
            ips = [line.strip() for line in f if line.strip()]
        return ips
    except FileNotFoundError:
        raise ValueError(f"File not found: {file_path}")

def validate_ip(ip: str) -> bool:
    """Basic IP address validation."""
    parts = ip.split('.')
    if len(parts) != 4:
        return False
    for part in parts:
        if not part.isdigit() or not 0 <= int(part) <= 255:
            return False
    return True

def main():
    parser = argparse.ArgumentParser(
        description="Get information about IP addresses",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )
    
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--ip', '-i', help='Single IP address to lookup')
    group.add_argument('--file', '-f', help='File containing IP addresses (one per line)')
    
    parser.add_argument('--export', '-e', help='Export results to file (JSON or CSV)')
    parser.add_argument('--format', choices=['json', 'csv'], default='json', help='Export format (default: json)')
    parser.add_argument('--verbose', '-v', action='store_true', help='Verbose output')
    
    args = parser.parse_args()
    
    try:
        if args.ip:
            if not validate_ip(args.ip):
                console.print(f"[red]Error: Invalid IP address format: {args.ip}[/red]")
                return
            result = process_single_ip(args.ip, args.verbose)
            display_result(result)
            if args.export:
                export_results([result], args.export, args.format)
        elif args.file:
            ips = load_ips_from_file(args.file)
            if not ips:
                console.print("[yellow]No IP addresses found in file.[/yellow]")
                return
            invalid_ips = [ip for ip in ips if not validate_ip(ip)]
            if invalid_ips:
                console.print(f"[red]Invalid IP addresses in file: {', '.join(invalid_ips)}[/red]")
                return
            results = process_batch(ips, args.verbose)
            display_batch_results(results)
            if args.export:
                export_results(results, args.export, args.format)
        
        console.print("[bold green]✓ Operation complete![/bold green]")
    
    except Exception as e:
        console.print(f"[bold red]Error: {e}[/bold red]")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user[/yellow]")
    except Exception as e:
        console.print(f"[bold red]Unexpected error: {e}[/bold red]")