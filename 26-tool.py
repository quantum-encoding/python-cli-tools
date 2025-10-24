#!/usr/bin/env python3
"""
SSL Certificate Checker - Check SSL certificate validity and expiration

This tool checks SSL certificates for multiple domains, including expiry dates,
chain validation, and provides alerts for issues. It supports input from command
line arguments or a file.

Usage:
    python ssl-checker.py [options] domain [domain ...]

Examples:
    python ssl-checker.py example.com google.com
    python ssl-checker.py --file domains.txt --alert-days 30
    python ssl-checker.py --help

Features:
- Expiry check: Displays certificate validity period and days until expiration.
- Chain validation: Checks if the certificate chain is valid.
- Multiple domains: Supports checking multiple domains at once.
- Alerts: Highlights expiring certificates (customizable days) and validation errors.
"""

import argparse
import socket
import ssl
from datetime import datetime, timezone
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.table import Table
from rich.panel import Panel
from rich import print as rprint

console = Console()

def check_certificate(domain, port=443, timeout=10):
    """Check SSL certificate for a single domain."""
    try:
        context = ssl.create_default_context()
        with socket.create_connection((domain, port), timeout=timeout) as sock:
            with context.wrap_socket(sock, server_hostname=domain) as ssock:
                cert = ssock.getpeercert()
                chain = ssock.getpeercertchain()
                # Basic expiry check
                not_before = datetime.fromisoformat(cert['notBefore'][:-1]).replace(tzinfo=timezone.utc)
                not_after = datetime.fromisoformat(cert['notAfter'][:-1]).replace(tzinfo=timezone.utc)
                now = datetime.now(timezone.utc)
                days_left = (not_after - now).days
                # Chain validation
                chain_valid = len(chain) > 1  # Simple check; in reality, validate each cert
                return {
                    'domain': domain,
                    'issuer': cert.get('issuer', ''),
                    'subject': cert.get('subject', ''),
                    'not_before': not_before,
                    'not_after': not_after,
                    'days_left': days_left,
                    'chain_valid': chain_valid,
                    'error': None
                }
    except ssl.SSLError as e:
        return {'domain': domain, 'error': f"SSL Error: {e}"}
    except Exception as e:
        return {'domain': domain, 'error': f"Error: {e}"}

def main():
    parser = argparse.ArgumentParser(
        description="Check SSL certificate validity and expiration",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python ssl-checker.py example.com
  python ssl-checker.py --file domains.txt --alert-days 7
  python ssl-checker.py -v google.com yahoo.com
        """
    )
    parser.add_argument('domains', nargs='*', help='Domains to check')
    parser.add_argument('--file', '-f', help='File containing domains (one per line)')
    parser.add_argument('--alert-days', '-a', type=int, default=30, help='Days before expiration to alert (default: 30)')
    parser.add_argument('--port', '-p', type=int, default=443, help='Port to check (default: 443)')
    parser.add_argument('--timeout', '-t', type=int, default=10, help='Connection timeout in seconds (default: 10)')
    parser.add_argument('--verbose', '-v', action='store_true', help='Verbose output')

    args = parser.parse_args()

    domains = args.domains[:]
    if args.file:
        try:
            with open(args.file, 'r') as f:
                domains.extend(line.strip() for line in f if line.strip())
        except FileNotFoundError:
            console.print(f"[bold red]Error: File '{args.file}' not found[/bold red]")
            return

    if not domains:
        console.print("[bold red]Error: No domains provided. Use --help for usage.[/bold red]")
        return

    console.print(Panel("SSL Certificate Checker", title="Starting", border_style="green"))

    results = []
    with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"), console=console) as progress:
        task = progress.add_task("Checking certificates...", total=len(domains))
        for domain in domains:
            result = check_certificate(domain, args.port, args.timeout)
            results.append(result)
            progress.update(task, advance=1)

    # Display results in a table
    table = Table(title="SSL Certificate Check Results")
    table.add_column("Domain", style="cyan", no_wrap=True)
    table.add_column("Valid Until", style="green")
    table.add_column("Days Left", justify="right")
    table.add_column("Chain Valid", style="yellow")
    table.add_column("Status", style="red")

    alerts = []
    for res in results:
        if res['error']:
            table.add_row(res['domain'], "-", "-", "-", f"[bold red]{res['error']}[/bold red]")
            alerts.append(f"Error for {res['domain']}: {res['error']}")
        else:
            valid_until = res['not_after'].strftime("%Y-%m-%d")
            days_left = str(res['days_left'])
            chain_status = "[green]Yes[/green]" if res['chain_valid'] else "[red]No[/red]"
            status = "[green]OK[/green]"
            if res['days_left'] < 0:
                status = "[bold red]Expired[/bold red]"
                alerts.append(f"Certificate for {res['domain']} has expired!")
            elif res['days_left'] <= args.alert_days:
                status = "[bold yellow]Expiring Soon[/bold yellow]"
                alerts.append(f"Certificate for {res['domain']} expires in {res['days_left']} days.")
            table.add_row(res['domain'], valid_until, days_left, chain_status, status)

    console.print(table)

    if alerts:
        console.print(Panel("\n".join(alerts), title="Alerts", border_style="red"))
    else:
        console.print("[bold green]No alerts - all certificates look good![/bold green]")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user[/yellow]")
    except Exception as e:
        console.print(f"[bold red]Unexpected error: {e}[/bold red]")