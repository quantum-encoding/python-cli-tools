#!/usr/bin/env python3
"""
UUID Generator - Generate UUIDs in various formats

This tool allows generating UUIDs in versions 1, 4, and 5. It supports bulk generation,
validation of UUID strings, and decoding timestamps from version 1 UUIDs. Output is
formatted beautifully using the Rich library.

Usage:
    python uuid-generator.py generate --version 4 --count 5
    python uuid-generator.py validate --uuid 12345678-1234-5678-9012-123456789012
    python uuid-generator.py decode --uuid 12345678-1234-5678-9012-123456789012

Examples:
    Generate 10 random UUIDs (v4):
        python uuid-generator.py generate --version 4 --count 10

    Generate a v1 UUID:
        python uuid-generator.py generate --version 1

    Generate a v5 UUID with custom namespace and name:
        python uuid-generator.py generate --version 5 --namespace dns --name example.com

    Validate a UUID:
        python uuid-generator.py validate --uuid 550e8400-e29b-41d4-a716-446655440000

    Decode timestamp from a v1 UUID:
        python uuid-generator.py decode --uuid 550e8400-e29b-41d4-a716-446655440000

    Use custom output format (json, csv, or table):
        python uuid-generator.py generate --version 4 --count 3 --format json
"""

import argparse
import json
import uuid
from datetime import datetime, timezone
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.table import Table
from rich.panel import Panel
from rich import print as rprint

console = Console()

# Predefined namespaces for v5
NAMESPACES = {
    'dns': uuid.UUID('6ba7b810-9dad-11d1-80b4-00c04fd430c8'),
    'url': uuid.UUID('6ba7b811-9dad-11d1-80b4-00c04fd430c8'),
    'oid': uuid.UUID('6ba7b812-9dad-11d1-80b4-00c04fd430c8'),
    'x500': uuid.UUID('6ba7b814-9dad-11d1-80b4-00c04fd430c8'),
}

def generate_uuid(version, count=1, namespace=None, name=None):
    """Generate UUIDs based on version."""
    if version not in [1, 4, 5]:
        raise ValueError("Invalid UUID version. Supported: 1, 4, 5")
    if version == 5:
        if namespace not in NAMESPACES and not isinstance(namespace, uuid.UUID):
            raise ValueError("Invalid namespace for v5. Use 'dns', 'url', 'oid', 'x500' or a valid UUID.")
        if not name:
            raise ValueError("Name required for v5 UUID.")
        ns_uuid = NAMESPACES.get(namespace, namespace)
        return [uuid.uuid5(ns_uuid, name) for _ in range(count)]

    if version == 1:
        return [uuid.uuid1() for _ in range(count)]
    elif version == 4:
        return [uuid.uuid4() for _ in range(count)]

def validate_uuid(uuid_str):
    """Validate if a string is a valid UUID."""
    try:
        parsed = uuid.UUID(uuid_str)
        return True, parsed
    except ValueError:
        return False, None

def decode_timestamp(uuid_obj):
    """Decode timestamp from a v1 UUID."""
    if uuid_obj.version != 1:
        raise ValueError("Timestamp decoding only supported for v1 UUIDs.")
    # Extract timestamp (60-bit value, Gregorian epoch)
    timestamp = uuid_obj.time
    # Convert to datetime
    dt = datetime.fromtimestamp((timestamp - 0x01B21DD213814000) / 1e7, timezone.utc)
    return dt.strftime('%Y-%m-%d %H:%M:%S.%f UTC')

def format_output(uuids, format_type, operation):
    """Format and display UUIDs."""
    if format_type == 'json':
        data = {operation: [str(u) for u in uuids]}
        console.print_json(data=json.dumps(data))
    elif format_type == 'csv':
        console.print("UUID")
        for u in uuids:
            console.print(str(u))
    else:  # table
        table = Table(title=f"{operation.title()} UUIDs")
        table.add_column("UUID", style="cyan", no_wrap=True)
        for u in uuids:
            table.add_row(str(u))
        console.print(table)

def main():
    parser = argparse.ArgumentParser(
        description="Generate UUIDs in various formats",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )
    subparsers = parser.add_subparsers(dest='command', help='Available commands')

    # Generate subcommand
    gen_parser = subparsers.add_parser('generate', help='Generate UUIDs')
    gen_parser.add_argument('--version', '-v', type=int, choices=[1, 4, 5], default=4, help='UUID version (default: 4)')
    gen_parser.add_argument('--count', '-c', type=int, default=1, help='Number of UUIDs to generate (default: 1)')
    gen_parser.add_argument('--namespace', '-n', help='Namespace for v5 (dns, url, oid, x500 or UUID)')
    gen_parser.add_argument('--name', help='Name for v5 UUID')
    gen_parser.add_argument('--format', choices=['table', 'json', 'csv'], default='table', help='Output format')

    # Validate subcommand
    val_parser = subparsers.add_parser('validate', help='Validate a UUID')
    val_parser.add_argument('--uuid', required=True, help='UUID string to validate')

    # Decode subcommand
    dec_parser = subparsers.add_parser('decode', help='Decode timestamp from v1 UUID')
    dec_parser.add_argument('--uuid', required=True, help='v1 UUID string to decode')

    args = parser.parse_args()

    if args.command == 'generate':
        if args.version == 5 and not args.name:
            parser.error("--name is required for v5 UUIDs")

        with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"), console=console) as progress:
            task = progress.add_task("Generating UUIDs...", total=args.count)
            uuids = []
            for _ in range(args.count):
                uuids.extend(generate_uuid(args.version, 1, args.namespace, args.name))
                progress.update(task, advance=1)

        format_output(uuids, args.format, 'generated')

    elif args.command == 'validate':
        valid, parsed = validate_uuid(args.uuid)
        if valid:
            console.print(Panel(f"[bold green]✓ Valid UUID[/bold green]\nVersion: {parsed.version}\nVariant: {parsed.variant}", title="Validation Result", border_style="green"))
        else:
            console.print(Panel("[bold red]✗ Invalid UUID[/bold red]", title="Validation Result", border_style="red"))

    elif args.command == 'decode':
        valid, parsed = validate_uuid(args.uuid)
        if not valid:
            console.print(Panel("[bold red]✗ Invalid UUID[/bold red]", title="Decode Result", border_style="red"))
            return
        try:
            timestamp = decode_timestamp(parsed)
            console.print(Panel(f"[bold blue]Timestamp: {timestamp}[/bold blue]", title="Decoded Timestamp", border_style="blue"))
        except ValueError as e:
            console.print(Panel(f"[bold red]{e}[/bold red]", title="Decode Error", border_style="red"))

    else:
        parser.print_help()

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user[/yellow]")
    except Exception as e:
        console.print(f"[bold red]Error: {e}[/bold red]")