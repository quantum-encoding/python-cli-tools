#!/usr/bin/env python3
"""
Random Data Generator - Generate random test data (names, emails, etc.)

This tool uses the Faker library to generate realistic fake data for testing purposes.
It supports multiple data types, locales, bulk generation, and various export formats.

Usage:
    python random-data-generator.py [options]

Examples:
    # Generate 5 random names in English (US)
    python random-data-generator.py --types name --count 5

    # Generate 10 emails and addresses in Spanish, export to JSON
    python random-data-generator.py --types email address --locale es_ES --count 10 --format json --output data.json

    # List available types
    python random-data-generator.py --list-types

    # List available locales
    python random-data-generator.py --list-locales
"""

import argparse
import json
import csv
import sys
from faker import Faker
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn
from rich.table import Table
from rich.panel import Panel
from rich import print as rprint

console = Console()

# Available data types and their Faker methods
AVAILABLE_TYPES = {
    'name': 'name',
    'email': 'email',
    'address': 'address',
    'phone_number': 'phone_number',
    'company': 'company',
    'job': 'job',
    'city': 'city',
    'country': 'country',
    'url': 'url',
    'date_of_birth': 'date_of_birth',
    'ssn': 'ssn',
    'credit_card': 'credit_card_full'
}

# Available locales (subset for simplicity)
AVAILABLE_LOCALES = ['en_US', 'es_ES', 'fr_FR', 'de_DE', 'it_IT', 'pt_BR', 'ja_JP', 'zh_CN']

def generate_data(fake, types, count, locale):
    """Generate random data using Faker."""
    data = []
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
    ) as progress:
        task = progress.add_task(f"[cyan]Generating {count} records in {locale}...", total=count)
        for _ in range(count):
            record = {}
            for t in types:
                if t in AVAILABLE_TYPES:
                    method = AVAILABLE_TYPES[t]
                    try:
                        record[t] = getattr(fake, method)()
                    except AttributeError:
                        record[t] = f"Unsupported method: {method}"
                else:
                    record[t] = f"Unknown type: {t}"
            data.append(record)
            progress.update(task, advance=1)
    return data

def export_data(data, format_type, output_file):
    """Export data to specified format and file."""
    if format_type == 'json':
        with open(output_file, 'w') as f:
            json.dump(data, f, indent=2, default=str)
    elif format_type == 'csv':
        if data:
            fieldnames = data[0].keys()
            with open(output_file, 'w', newline='') as f:
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(data)
    elif format_type == 'txt':
        with open(output_file, 'w') as f:
            for record in data:
                f.write(str(record) + '\n')
    console.print(f"[green]✓ Data exported to {output_file} in {format_type.upper()} format[/green]")

def display_data(data, format_type):
    """Display data in a table or panel."""
    if not data:
        console.print("[yellow]No data generated.[/yellow]")
        return

    if format_type == 'table':
        table = Table(title="Generated Data")
        for key in data[0].keys():
            table.add_column(key.capitalize(), style="cyan")
        for record in data:
            table.add_row(*[str(v) for v in record.values()])
        console.print(table)
    else:
        for i, record in enumerate(data, 1):
            panel = Panel.fit(
                "\n".join([f"{k}: {v}" for k, v in record.items()]),
                title=f"Record {i}",
                border_style="blue"
            )
            console.print(panel)

def main():
    parser = argparse.ArgumentParser(
        description="Generate random test data using Faker",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python random-data-generator.py --types name email --count 5
  python random-data-generator.py --types address --locale fr_FR --count 10 --format csv --output addresses.csv
  python random-data-generator.py --list-types
        """
    )

    parser.add_argument(
        '--types', '-t',
        nargs='+',
        default=['name'],
        help=f"Data types to generate. Available: {', '.join(AVAILABLE_TYPES.keys())}"
    )
    parser.add_argument(
        '--locale', '-l',
        default='en_US',
        help=f"Locale for data generation. Available: {', '.join(AVAILABLE_LOCALES)}"
    )
    parser.add_argument(
        '--count', '-c',
        type=int,
        default=1,
        help="Number of records to generate"
    )
    parser.add_argument(
        '--format', '-f',
        choices=['table', 'panel', 'json', 'csv', 'txt'],
        default='table',
        help="Output format (table/panel for console, json/csv/txt for export)"
    )
    parser.add_argument(
        '--output', '-o',
        help="Output file path (required for json/csv/txt formats)"
    )
    parser.add_argument(
        '--list-types',
        action='store_true',
        help="List available data types"
    )
    parser.add_argument(
        '--list-locales',
        action='store_true',
        help="List available locales"
    )

    args = parser.parse_args()

    if args.list_types:
        table = Table(title="Available Data Types")
        table.add_column("Type", style="cyan")
        table.add_column("Description", style="green")
        for t, method in AVAILABLE_TYPES.items():
            table.add_row(t, f"Generates {method.replace('_', ' ')}")
        console.print(table)
        return

    if args.list_locales:
        table = Table(title="Available Locales")
        table.add_column("Locale", style="cyan")
        table.add_column("Description", style="green")
        locale_desc = {
            'en_US': 'English (US)',
            'es_ES': 'Spanish (Spain)',
            'fr_FR': 'French (France)',
            'de_DE': 'German (Germany)',
            'it_IT': 'Italian (Italy)',
            'pt_BR': 'Portuguese (Brazil)',
            'ja_JP': 'Japanese (Japan)',
            'zh_CN': 'Chinese (China)'
        }
        for loc in AVAILABLE_LOCALES:
            table.add_row(loc, locale_desc.get(loc, loc))
        console.print(table)
        return

    if args.locale not in AVAILABLE_LOCALES:
        console.print(f"[red]Error: Unsupported locale '{args.locale}'. Use --list-locales to see options.[/red]")
        sys.exit(1)

    invalid_types = [t for t in args.types if t not in AVAILABLE_TYPES]
    if invalid_types:
        console.print(f"[red]Error: Unknown types: {', '.join(invalid_types)}. Use --list-types to see options.[/red]")
        sys.exit(1)

    if args.count < 1:
        console.print("[red]Error: Count must be at least 1.[/red]")
        sys.exit(1)

    if args.format in ['json', 'csv', 'txt'] and not args.output:
        console.print(f"[red]Error: Output file required for {args.format} format.[/red]")
        sys.exit(1)

    try:
        fake = Faker(args.locale)
        console.print(f"[bold blue]Generating {args.count} records with types: {', '.join(args.types)} in locale {args.locale}[/bold blue]")

        data = generate_data(fake, args.types, args.count, args.locale)

        if args.format in ['json', 'csv', 'txt']:
            export_data(data, args.format, args.output)
        else:
            display_data(data, args.format)

        console.print("[bold green]✓ Generation complete![/bold green]")

    except Exception as e:
        console.print(f"[bold red]Error during generation: {e}[/bold red]")
        sys.exit(1)

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user[/yellow]")
    except Exception as e:
        console.print(f"[bold red]Unexpected error: {e}[/bold red]")