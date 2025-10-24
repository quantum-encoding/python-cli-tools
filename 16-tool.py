#!/usr/bin/env python3
"""
CSV Column Extractor - Extract specific columns from CSV files

This tool allows you to extract specific columns from a CSV file, rename them,
filter rows based on conditions, and output in various formats with beautiful,
colored output using the Rich library.

Features:
- Multi-column extraction: Specify multiple columns to extract.
- Column renaming: Rename extracted columns.
- Row filtering: Filter rows based on exact matches (column=value).
- Output formats: CSV, JSON, or tabular display.
- Progress bars for processing large files.
- Error handling with clear messages.
- Verbose mode for detailed output.

Usage:
    python column-extractor.py -i input.csv -c name,age -o output.csv
    python column-extractor.py -i data.csv -c name,score -r name:full_name,score:points -f age=25 -fmt json -o result.json
    python column-extractor.py -i file.csv -c col1,col2 --verbose

Examples:
    1. Extract columns 'name' and 'age' from input.csv and save to output.csv:
       python column-extractor.py -i input.csv -c name,age -o output.csv

    2. Extract and rename columns, filter rows where 'status=active', output as JSON:
       python column-extractor.py -i input.csv -c id,name -r name:full_name -f status=active -fmt json -o data.json

    3. Display extracted data in a table without saving (default output is table):
       python column-extractor.py -i input.csv -c name,age
"""

import argparse
import csv
import json
import sys
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.table import Table
from rich.panel import Panel
from rich import print as rprint

console = Console()

def parse_rename(renames_str):
    """Parse rename string into a dict."""
    if not renames_str:
        return {}
    renames = {}
    for pair in renames_str.split(','):
        if ':' in pair:
            old, new = pair.split(':', 1)
            renames[old.strip()] = new.strip()
        else:
            raise ValueError(f"Invalid rename format: {pair}")
    return renames

def parse_filter(filter_str):
    """Parse filter string into column and value."""
    if not filter_str:
        return None, None
    if '=' not in filter_str:
        raise ValueError("Filter must be in format column=value")
    col, val = filter_str.split('=', 1)
    return col.strip(), val.strip()

def main():
    parser = argparse.ArgumentParser(
        description="Extract specific columns from CSV files with rich output",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )

    parser.add_argument('-i', '--input', required=True, help='Input CSV file')
    parser.add_argument('-o', '--output', help='Output file (if not specified, displays table)')
    parser.add_argument('-c', '--columns', required=True, help='Comma-separated list of columns to extract')
    parser.add_argument('-r', '--rename', help='Comma-separated rename pairs: old:new,old:new')
    parser.add_argument('-f', '--filter', help='Filter rows: column=value')
    parser.add_argument('-fmt', '--format', choices=['csv', 'json'], default='csv', help='Output format (default: csv)')
    parser.add_argument('-d', '--delimiter', default=',', help='CSV delimiter (default: ,)')
    parser.add_argument('-v', '--verbose', action='store_true', help='Verbose output')

    args = parser.parse_args()

    # Parse arguments
    columns = [col.strip() for col in args.columns.split(',')]
    renames = parse_rename(args.rename)
    filter_col, filter_val = parse_filter(args.filter)

    try:
        # Read CSV
        with open(args.input, 'r', newline='', encoding='utf-8') as f:
            reader = csv.DictReader(f, delimiter=args.delimiter)
            if not reader.fieldnames:
                raise ValueError("CSV file has no headers")

            # Check if all columns exist
            missing_cols = [col for col in columns if col not in reader.fieldnames]
            if missing_cols:
                raise ValueError(f"Columns not found: {', '.join(missing_cols)}")

            rows = list(reader)

        # Filter rows
        if filter_col:
            if filter_col not in reader.fieldnames:
                raise ValueError(f"Filter column '{filter_col}' not found")
            original_count = len(rows)
            rows = [row for row in rows if row.get(filter_col) == filter_val]
            filtered_count = len(rows)
            if args.verbose:
                console.print(f"[yellow]Filtered {original_count - filtered_count} rows[/yellow]")

        # Extract columns and rename
        extracted_data = []
        for row in rows:
            extracted_row = {col: row[col] for col in columns}
            # Rename
            for old, new in renames.items():
                if old in extracted_row:
                    extracted_row[new] = extracted_row.pop(old)
            extracted_data.append(extracted_row)

        if not extracted_data:
            console.print("[yellow]No data to output[/yellow]")
            return

        # Output
        if args.output:
            with Progress(SpinnerColumn(), TextColumn("[cyan]Writing output...")) as progress:
                task = progress.add_task("", total=1)
                if args.format == 'csv':
                    with open(args.output, 'w', newline='', encoding='utf-8') as f:
                        writer = csv.DictWriter(f, fieldnames=list(extracted_data[0].keys()), delimiter=args.delimiter)
                        writer.writeheader()
                        writer.writerows(extracted_data)
                elif args.format == 'json':
                    with open(args.output, 'w', encoding='utf-8') as f:
                        json.dump(extracted_data, f, indent=2)
                progress.update(task, advance=1)
            console.print(f"[bold green]Output saved to {args.output}[/bold green]")
        else:
            # Display as table
            table = Table(title="Extracted Data")
            for col in extracted_data[0].keys():
                table.add_column(col, style="cyan")
            for row in extracted_data:
                table.add_row(*[str(row[col]) for col in extracted_data[0].keys()])
            console.print(table)

        console.print("[bold green]✓ Complete![/bold green]")

    except FileNotFoundError:
        console.print(f"[bold red]Error: Input file '{args.input}' not found[/bold red]")
    except ValueError as e:
        console.print(f"[bold red]Error: {e}[/bold red]")
    except Exception as e:
        console.print(f"[bold red]Unexpected error: {e}[/bold red]")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user[/yellow]")