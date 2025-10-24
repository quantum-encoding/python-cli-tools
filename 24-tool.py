#!/usr/bin/env python3
"""
DNS Lookup Tool - Query DNS records with detailed output

This tool allows querying various DNS record types for a given domain or IP address.
It supports reverse lookups, custom DNS servers, and batch processing from a file.

Features:
- Query all standard DNS record types (A, AAAA, MX, CNAME, TXT, NS, SOA, PTR, SRV, etc.)
- Perform reverse DNS lookups for IP addresses
- Use custom DNS servers for queries
- Batch mode: Process multiple domains/IPs from an input file
- Beautiful colored output with tables and progress bars
- Comprehensive error handling

Usage:
    python dns-lookup.py [options]

Examples:
    # Query all records for a domain
    python dns-lookup.py example.com

    # Query specific record type
    python dns-lookup.py example.com --type A

    # Reverse lookup for an IP
    python dns-lookup.py 8.8.8.8 --reverse

    # Use custom DNS server
    python dns-lookup.py example.com --server 1.1.1.1

    # Batch mode from file
    python dns-lookup.py --batch input.txt --output results.txt

    # Query with multiple servers and verbose output
    python dns-lookup.py example.com --servers 8.8.8.8 1.1.1.1 --verbose
"""

import argparse
import sys
from typing import List, Optional

import dns.resolver
import dns.reversename
import dns.rdatatype
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.table import Table
from rich.panel import Panel
from rich import print as rprint

console = Console()

# Common DNS record types to query when --all is used
COMMON_RECORD_TYPES = [
    'A', 'AAAA', 'MX', 'CNAME', 'TXT', 'NS', 'SOA', 'PTR', 'SRV', 'CAA'
]

def query_dns_record(domain: str, record_type: str, servers: Optional[List[str]] = None) -> List[str]:
    """Query a specific DNS record type for a domain."""
    resolver = dns.resolver.Resolver()
    if servers:
        resolver.nameservers = servers
    
    try:
        answers = resolver.resolve(domain, record_type)
        return [str(rdata) for rdata in answers]
    except dns.resolver.NXDOMAIN:
        raise ValueError(f"No such domain: {domain}")
    except dns.resolver.NoAnswer:
        raise ValueError(f"No {record_type} records found for {domain}")
    except dns.exception.Timeout:
        raise ValueError(f"Query timeout for {domain}")
    except Exception as e:
        raise ValueError(f"DNS query failed: {str(e)}")

def reverse_lookup(ip: str, servers: Optional[List[str]] = None) -> List[str]:
    """Perform reverse DNS lookup for an IP address."""
    resolver = dns.resolver.Resolver()
    if servers:
        resolver.nameservers = servers
    
    try:
        rev_name = dns.reversename.from_address(ip)
        answers = resolver.resolve(rev_name, 'PTR')
        return [str(rdata) for rdata in answers]
    except dns.resolver.NXDOMAIN:
        raise ValueError(f"No PTR record for {ip}")
    except dns.exception.Timeout:
        raise ValueError(f"Reverse lookup timeout for {ip}")
    except Exception as e:
        raise ValueError(f"Reverse lookup failed: {str(e)}")

def is_ip_address(value: str) -> bool:
    """Check if the input is an IP address."""
    import ipaddress
    try:
        ipaddress.ip_address(value)
        return True
    except ValueError:
        return False

def process_single_target(target: str, record_type: Optional[str], servers: Optional[List[str]], 
                         reverse: bool, verbose: bool) -> None:
    """Process a single DNS query."""
    table = Table(title=f"DNS Lookup Results for {target}", show_header=True, header_style="bold magenta")
    table.add_column("Record Type", style="cyan", justify="right")
    table.add_column("Value", style="green")

    if reverse or is_ip_address(target):
        if not reverse and is_ip_address(target):
            console.print(f"[yellow]Detected IP address. Performing reverse lookup for {target}[/yellow]")
        try:
            ptr_records = reverse_lookup(target, servers)
            for record in ptr_records:
                table.add_row("PTR", record)
        except ValueError as e:
            console.print(f"[red]Error: {e}[/red]")
            return
    else:
        record_types = [record_type] if record_type else COMMON_RECORD_TYPES
        for rtype in record_types:
            try:
                if verbose:
                    console.print(f"[dim]Querying {rtype} records for {target}...[/dim]")
                records = query_dns_record(target, rtype, servers)
                for record in records:
                    table.add_row(rtype, record)
            except ValueError as e:
                if record_type:  # If specific type requested, show error
                    console.print(f"[red]Error querying {rtype}: {e}[/red]")
                else:  # For all types, just skip quietly unless verbose
                    if verbose:
                        console.print(f"[dim yellow]No {rtype} records: {e}[/dim yellow]")
    
    if table.row_count > 0:
        console.print(table)
    else:
        console.print(Panel("No records found", title="Info", border_style="yellow"))

def process_batch_file(input_file: str, record_type: Optional[str], servers: Optional[List[str]], 
                      reverse: bool, output_file: Optional[str], verbose: bool) -> None:
    """Process multiple targets from a file."""
    try:
        with open(input_file, 'r') as f:
            targets = [line.strip() for line in f if line.strip()]
    except FileNotFoundError:
        console.print(f"[red]Error: Input file '{input_file}' not found[/red]")
        return
    except Exception as e:
        console.print(f"[red]Error reading input file: {e}[/red]")
        return

    if not targets:
        console.print("[yellow]Warning: Input file is empty[/yellow]")
        return

    console.print(f"[bold blue]Processing {len(targets)} targets from {input_file}[/bold blue]")

    results = []
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        task = progress.add_task(f"Processing targets...", total=len(targets))
        
        for target in targets:
            progress.update(task, description=f"Querying {target}...")
            
            # Capture output for batch mode
            from io import StringIO
            old_stdout = sys.stdout
            sys.stdout = captured_output = StringIO()
            
            try:
                process_single_target(target, record_type, servers, reverse, verbose)
                result = captured_output.getvalue()
                results.append(f"=== {target} ===\n{result}")
            except Exception as e:
                results.append(f"=== {target} ===\n[red]Error: {e}[/red]\n")
            finally:
                sys.stdout = old_stdout
            
            progress.update(task, advance=1)

    # Output results
    if output_file:
        try:
            with open(output_file, 'w') as f:
                f.write("\n".join(results))
            console.print(f"[green]Results saved to {output_file}[/green]")
        except Exception as e:
            console.print(f"[red]Error writing to output file: {e}[/red]")
    else:
        for result in results:
            console.print(result)

def main():
    parser = argparse.ArgumentParser(
        description="DNS Lookup Tool - Query DNS records with detailed output",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python dns-lookup.py example.com
  python dns-lookup.py 8.8.8.8 --reverse
  python dns-lookup.py example.com --type MX --server 1.1.1.1
  python dns-lookup.py --batch domains.txt --output results.txt
        """
    )
    
    parser.add_argument(
        'target',
        nargs='?',
        help='Domain name or IP address to query (not needed in batch mode)'
    )
    
    parser.add_argument(
        '--type', '-t',
        choices=[rtype.name for rtype in dns.rdatatype.RdataType],
        help='Specific DNS record type to query (default: all common types)'
    )
    
    parser.add_argument(
        '--reverse', '-r',
        action='store_true',
        help='Perform reverse DNS lookup (for IP addresses)'
    )
    
    parser.add_argument(
        '--server', '-s',
        help='Custom DNS server to use (IP address)'
    )
    
    parser.add_argument(
        '--servers',
        nargs='+',
        help='Multiple custom DNS servers to use (space-separated IP addresses)'
    )
    
    parser.add_argument(
        '--batch', '-b',
        help='Input file containing multiple domains/IPs (one per line)'
    )
    
    parser.add_argument(
        '--output', '-o',
        help='Output file to save results (for batch mode)'
    )
    
    parser.add_argument(
        '--verbose', '-v',
        action='store_true',
        help='Enable verbose output'
    )

    args = parser.parse_args()

    # Validate arguments
    if not args.batch and not args.target:
        parser.error("Target is required unless using --batch mode")
    
    if args.batch and args.target:
        parser.error("Cannot specify both target and --batch mode")
    
    if args.reverse and args.type:
        parser.error("--reverse and --type cannot be used together")
    
    # Determine servers
    servers = args.servers or ([args.server] if args.server else None)

    try:
        if args.batch:
            process_batch_file(args.batch, args.type, servers, args.reverse, args.output, args.verbose)
        else:
            process_single_target(args.target, args.type, servers, args.reverse, args.verbose)
        
        console.print("[bold green]✓ DNS lookup completed![/bold green]")
    
    except KeyboardInterrupt:
        console.print("\n[yellow]Operation interrupted by user[/yellow]")
        sys.exit(1)
    except Exception as e:
        console.print(f"[bold red]Unexpected error: {e}[/bold red]")
        if args.verbose:
            import traceback
            console.print(f"[dim red]{traceback.format_exc()}[/dim red]")
        sys.exit(1)

if __name__ == "__main__":
    main()