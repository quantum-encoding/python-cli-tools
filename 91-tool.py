#!/usr/bin/env python3
"""
WHOIS Domain Lookup - Look up domain registration information

This tool performs WHOIS lookups for domain names, providing details such as
domain info (e.g., creation date, updated date, name servers), registrar,
and expiry date. It supports single domain lookups and batch processing
from a file.

Usage:
    python whois-lookup.py [options]

Examples:
    # Lookup a single domain
    python whois-lookup.py --domain example.com

    # Batch lookup from a file (one domain per line)
    python whois-lookup.py --file domains.txt

    # Lookup multiple domains directly
    python whois-lookup.py --domains example.com google.com

    # Verbose output with more details
    python whois-lookup.py --domain example.com --verbose

    # Output to a file (for batch, saves as JSON-like structure)
    python whois-lookup.py --file domains.txt --output results.txt
"""

import argparse
import sys
from typing import List, Dict, Any
import whois
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn
from rich.table import Table
from rich.panel import Panel
from rich import print as rprint

console = Console()

def lookup_domain(domain: str, verbose: bool = False) -> Dict[str, Any]:
    """
    Perform WHOIS lookup for a single domain.
    
    Args:
        domain (str): The domain name to lookup.
        verbose (bool): Whether to include additional details.
    
    Returns:
        Dict[str, Any]: WHOIS data or error info.
    """
    try:
        w = whois.whois(domain)
        data = {
            "domain": domain,
            "registrar": w.registrar or "N/A",
            "creation_date": str(w.creation_date) if w.creation_date else "N/A",
            "expiration_date": str(w.expiration_date) if w.expiration_date else "N/A",
            "updated_date": str(w.updated_date) if w.updated_date else "N/A",
            "name_servers": ", ".join(w.name_servers) if w.name_servers else "N/A",
            "status": ", ".join(w.status) if w.status else "N/A",
            "emails": ", ".join(w.emails) if w.emails else "N/A",
        }
        if verbose:
            data.update({
                "whois_server": w.whois_server or "N/A",
                "country": w.country or "N/A",
                "state": w.state or "N/A",
                "city": w.city or "N/A",
            })
        return data
    except Exception as e:
        return {"domain": domain, "error": str(e)}

def display_single_domain(data: Dict[str, Any], verbose: bool):
    """Display WHOIS data for a single domain using rich table."""
    if "error" in data:
        console.print(Panel(f"[bold red]Error for {data['domain']}: {data['error']}[/bold red]", title="Lookup Error", border_style="red"))
        return
    
    table = Table(title=f"WHOIS Info for {data['domain']}", show_header=True, header_style="bold magenta")
    table.add_column("Field", style="cyan", no_wrap=True)
    table.add_column("Value", style="green")
    
    fields = [
        ("Registrar", data["registrar"]),
        ("Creation Date", data["creation_date"]),
        ("Expiration Date", data["expiration_date"]),
        ("Updated Date", data["updated_date"]),
        ("Name Servers", data["name_servers"]),
        ("Status", data["status"]),
        ("Emails", data["emails"]),
    ]
    if verbose:
        fields.extend([
            ("WHOIS Server", data["whois_server"]),
            ("Country", data["country"]),
            ("State", data["state"]),
            ("City", data["city"]),
        ])
    
    for field, value in fields:
        table.add_row(field, value)
    
    console.print(table)

def process_batch(domains: List[str], verbose: bool, output_file: str = None) -> List[Dict[str, Any]]:
    """Process batch lookups with progress bar."""
    results = []
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
    ) as progress:
        task = progress.add_task("[cyan]Looking up domains...", total=len(domains))
        for domain in domains:
            data = lookup_domain(domain.strip(), verbose)
            results.append(data)
            progress.update(task, advance=1)
    
    if output_file:
        with open(output_file, 'w') as f:
            for result in results:
                f.write(f"{result}\n")
        console.print(f"[bold green]Results saved to {output_file}[/bold green]")
    
    return results

def display_batch_summary(results: List[Dict[str, Any]]):
    """Display summary of batch results."""
    success_count = sum(1 for r in results if "error" not in r)
    error_count = len(results) - success_count
    
    summary_table = Table(title="Batch Lookup Summary", show_header=True, header_style="bold blue")
    summary_table.add_column("Metric", style="cyan")
    summary_table.add_column("Count", style="yellow")
    summary_table.add_row("Successful Lookups", str(success_count))
    summary_table.add_row("Errors", str(error_count))
    console.print(summary_table)
    
    if error_count > 0:
        console.print("\n[bold red]Errors encountered:[/bold red]")
        for result in results:
            if "error" in result:
                console.print(f"- {result['domain']}: {result['error']}")

def read_domains_from_file(file_path: str) -> List[str]:
    """Read domains from a file, one per line."""
    try:
        with open(file_path, 'r') as f:
            domains = [line.strip() for line in f if line.strip()]
        return domains
    except FileNotFoundError:
        raise ValueError(f"File not found: {file_path}")
    except Exception as e:
        raise ValueError(f"Error reading file: {e}")

def main():
    parser = argparse.ArgumentParser(
        description="Look up domain registration information using WHOIS",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python whois-lookup.py --domain example.com
  python whois-lookup.py --file domains.txt --verbose
  python whois-lookup.py --domains example.com google.com --output results.txt
        """
    )
    
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--domain', '-d', help='Single domain to lookup (e.g., example.com)')
    group.add_argument('--domains', '-ds', nargs='+', help='Multiple domains to lookup (e.g., example.com google.com)')
    group.add_argument('--file', '-f', help='File containing domains to lookup (one per line)')
    
    parser.add_argument('--verbose', '-v', action='store_true', help='Show additional details in output')
    parser.add_argument('--output', '-o', help='Output file for batch results (JSON-like lines)')
    
    args = parser.parse_args()
    
    console.print(Panel("[bold blue]WHOIS Domain Lookup Tool[/bold blue]", title="Starting", border_style="blue"))
    
    if args.domain:
        # Single domain lookup
        console.print(f"[cyan]Looking up: {args.domain}[/cyan]")
        data = lookup_domain(args.domain, args.verbose)
        display_single_domain(data, args.verbose)
    elif args.domains:
        # Multiple domains
        domains = args.domains
        console.print(f"[cyan]Processing {len(domains)} domains...[/cyan]")
        results = process_batch(domains, args.verbose, args.output)
        display_batch_summary(results)
    elif args.file:
        # Batch from file
        try:
            domains = read_domains_from_file(args.file)
            console.print(f"[cyan]Processing {len(domains)} domains from {args.file}...[/cyan]")
            results = process_batch(domains, args.verbose, args.output)
            display_batch_summary(results)
        except ValueError as e:
            console.print(f"[bold red]Error: {e}[/bold red]")
            sys.exit(1)
    
    console.print("[bold green]✓ Lookup complete![/bold green]")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user[/yellow]")
    except Exception as e:
        console.print(f"[bold red]Unexpected error: {e}[/bold red]")