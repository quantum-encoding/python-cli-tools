#!/usr/bin/env python3
"""
JSON to CSV Converter - Flatten and convert JSON to CSV

This tool flattens JSON structures (including nested objects) into flat CSV rows.
It supports custom delimiters, handles arrays by converting them to JSON strings,
and can process multiple input files, concatenating their data into a single CSV output.

Features:
- Auto-flattening of nested JSON objects using dot notation (e.g., "user.name")
- Custom CSV delimiters (comma, tab, etc.)
- Handles JSON arrays by treating top-level arrays as multiple rows
- Processes multiple input JSON files and combines them
- Beautiful rich-based output with colors, progress bars, and tables
- Comprehensive error handling and verbose mode

Usage:
    python json-to-csv.py --input file1.json --input file2.json --output output.csv --delimiter ','
    python json-to-csv.py -i data.json -o result.csv -d '\t' -v

Examples:
    # Convert a single JSON file to CSV with default comma delimiter
    python json-to-csv.py --input data.json --output data.csv

    # Convert multiple JSON files to a single CSV with tab delimiter, verbose output
    python json-to-csv.py --input file1.json --input file2.json --output combined.csv --delimiter '\t' --verbose

    # Show help
    python json-to-csv.py --help
"""

import argparse
import json
import csv
from pathlib import Path
from typing import List, Dict, Any, Union
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn, TaskID
from rich.table import Table
from rich.panel import Panel
from rich import print as rprint

console = Console()


def flatten_dict(d: Dict[str, Any], prefix: str = '') -> Dict[str, Any]:
    """Recursively flatten a dictionary, using dot notation for nested keys."""
    flattened = {}
    for key, value in d.items():
        new_key = f"{prefix}.{key}" if prefix else key
        if isinstance(value, dict):
            flattened.update(flatten_dict(value, new_key))
        elif isinstance(value, list):
            # Handle arrays by converting to JSON string
            flattened[new_key] = json.dumps(value)
        else:
            flattened[new_key] = value
    return flattened


def load_and_flatten_json(file_path: Path) -> List[Dict[str, Any]]:
    """Load JSON from file and flatten into a list of dictionaries."""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
    except json.JSONDecodeError as e:
        raise ValueError(f"Invalid JSON in {file_path}: {e}")
    except FileNotFoundError:
        raise FileNotFoundError(f"Input file not found: {file_path}")

    if isinstance(data, list):
        flattened = []
        for item in data:
            if isinstance(item, dict):
                flattened.append(flatten_dict(item))
            else:
                # If list contains non-dicts, treat as single row
                flattened.append({'value': json.dumps(item)})
        return flattened
    elif isinstance(data, dict):
        return [flatten_dict(data)]
    else:
        raise ValueError(f"Unsupported JSON root type in {file_path}. Must be dict or list.")


def write_csv(rows: List[Dict[str, Any]], output_path: Path, delimiter: str):
    """Write flattened rows to CSV file."""
    if not rows:
        console.print("[yellow]Warning: No data to write.[/yellow]")
        return

    # Get all unique keys for headers
    headers = set()
    for row in rows:
        headers.update(row.keys())
    headers = sorted(headers)

    try:
        with open(output_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=headers, delimiter=delimiter)
            writer.writeheader()
            writer.writerows(rows)
    except IOError as e:
        raise IOError(f"Failed to write to output file {output_path}: {e}")


def main():
    parser = argparse.ArgumentParser(
        description="Flatten and convert JSON to CSV",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python json-to-csv.py --input data.json --output data.csv
  python json-to-csv.py -i file1.json -i file2.json -o combined.csv -d '\t' -v
        """
    )
    parser.add_argument(
        '--input', '-i',
        action='append',
        required=True,
        help='Input JSON file(s) (use multiple -i for multiple files)'
    )
    parser.add_argument(
        '--output', '-o',
        required=True,
        help='Output CSV file'
    )
    parser.add_argument(
        '--delimiter', '-d',
        default=',',
        help='CSV delimiter (default: comma)'
    )
    parser.add_argument(
        '--verbose', '-v',
        action='store_true',
        help='Enable verbose output'
    )

    args = parser.parse_args()

    input_files = [Path(f) for f in args.input]
    output_file = Path(args.output)
    delimiter = args.delimiter

    console.print(Panel("[bold cyan]JSON to CSV Converter[/bold cyan]", title="Starting", border_style="blue"))

    all_rows: List[Dict[str, Any]] = []

    with Progress(
        SpinnerColumn(),
        BarColumn(),
        TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
        TextColumn("[cyan]{task.description}"),
        console=console,
        transient=True
    ) as progress:
        task = progress.add_task("Processing files...", total=len(input_files))

        for file_path in input_files:
            if args.verbose:
                console.print(f"[dim]Processing {file_path}...[/dim]")
            try:
                rows = load_and_flatten_json(file_path)
                all_rows.extend(rows)
                if args.verbose:
                    console.print(f"[green]Loaded {len(rows)} rows from {file_path}[/green]")
            except Exception as e:
                console.print(f"[bold red]Error processing {file_path}: {e}[/bold red]")
                raise
            progress.update(task, advance=1)

    # Write to CSV
    try:
        write_csv(all_rows, output_file, delimiter)
    except Exception as e:
        console.print(f"[bold red]Error writing CSV: {e}[/bold red]")
        raise

    # Summary table
    total_rows = len(all_rows)
    total_cols = len(set().union(*(row.keys() for row in all_rows))) if all_rows else 0

    table = Table(title="Conversion Summary")
    table.add_column("Metric", style="cyan", no_wrap=True)
    table.add_column("Value", style="green")
    table.add_row("Input Files", str(len(input_files)))
    table.add_row("Output Rows", str(total_rows))
    table.add_row("Output Columns", str(total_cols))
    table.add_row("Delimiter", repr(delimiter))
    table.add_row("Output File", str(output_file))

    console.print(table)
    console.print(f"[bold green]✓ Conversion complete! Output saved to {output_file}[/bold green]")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user[/yellow]")
    except Exception as e:
        console.print(f"[bold red]Error: {e}[/bold red]")
        exit(1)