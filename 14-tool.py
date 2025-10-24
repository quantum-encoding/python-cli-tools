#!/usr/bin/env python3
"""
CSV File Merger - Merge multiple CSV files with alignment

This tool merges multiple CSV files into a single output CSV file, aligning columns by name.
It supports deduplication of rows, header handling, and append/merge operations.

Features:
- Column alignment: Unions columns across all input files; missing columns are filled with empty strings.
- Deduplication: Removes duplicate rows based on all columns (configurable to specific columns).
- Header handling: Assumes the first row is headers; aligns and merges accordingly.
- Append/merge: Appends rows from all input files into the output.

Usage:
    python csv-merger.py --files file1.csv file2.csv --output merged.csv
    python csv-merger.py --files *.csv --output merged.csv --dedup-cols Name,Age --verbose

Examples:
    # Basic merge with deduplication on all columns
    python csv-merger.py --files data1.csv data2.csv --output result.csv

    # Merge with deduplication on specific columns and verbose output
    python csv-merger.py --files a.csv b.csv c.csv --output merged.csv --dedup-cols ID,Email --verbose

    # Merge without deduplication
    python csv-merger.py --files *.csv --output all.csv --no-dedup
"""

import argparse
import csv
from collections import defaultdict
from pathlib import Path
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn
from rich.table import Table
from rich.panel import Panel
from rich import print as rprint

console = Console()

def read_csv_with_progress(file_path, progress, task_id):
    """Read CSV file and return column names and rows as dicts."""
    rows = []
    try:
        with open(file_path, 'r', newline='', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            columns = reader.fieldnames
            for row in reader:
                rows.append(row)
                progress.update(task_id, advance=1)
    except FileNotFoundError:
        raise FileNotFoundError(f"Input file not found: {file_path}")
    except csv.Error as e:
        raise csv.Error(f"CSV error in {file_path}: {e}")
    return columns, rows

def merge_csvs(input_files, output_file, dedup_cols=None, no_dedup=False, verbose=False):
    """Merge CSV files with column alignment and deduplication."""
    all_columns = set()
    all_rows = []
    row_counts = {}

    with Progress(
        SpinnerColumn(),
        BarColumn(),
        TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
        TextColumn("• {task.description}"),
        console=console,
        disable=not verbose
    ) as progress:
        read_task = progress.add_task("[cyan]Reading input files...", total=sum(1 for _ in input_files))
        
        for file in input_files:
            columns, rows = read_csv_with_progress(file, progress, read_task)
            all_columns.update(columns)
            all_rows.extend(rows)
            row_counts[file] = len(rows)
            if verbose:
                console.print(f"[dim]Read {len(rows)} rows from {file}[/dim]")

    # Sort columns for consistent output
    all_columns = sorted(all_columns)

    # Deduplication
    if not no_dedup:
        if dedup_cols:
            # Dedup based on specified columns
            seen = set()
            unique_rows = []
            for row in all_rows:
                key = tuple(row.get(col, '') for col in dedup_cols)
                if key not in seen:
                    seen.add(key)
                    unique_rows.append(row)
            all_rows = unique_rows
        else:
            # Dedup based on all columns (full row match)
            seen = set()
            unique_rows = []
            for row in all_rows:
                key = tuple(row.get(col, '') for col in all_columns)
                if key not in seen:
                    seen.add(key)
                    unique_rows.append(row)
            all_rows = unique_rows

    # Write output
    with Progress(
        SpinnerColumn(),
        BarColumn(),
        TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
        TextColumn("• {task.description}"),
        console=console,
        disable=not verbose
    ) as progress:
        write_task = progress.add_task("[green]Writing output file...", total=len(all_rows))
        try:
            with open(output_file, 'w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=all_columns)
                writer.writeheader()
                for row in all_rows:
                    # Fill missing columns with empty strings
                    full_row = {col: row.get(col, '') for col in all_columns}
                    writer.writerow(full_row)
                    progress.update(write_task, advance=1)
        except Exception as e:
            raise Exception(f"Error writing to output file: {e}")

    return row_counts, len(all_rows), len(all_columns)

def main():
    parser = argparse.ArgumentParser(
        description="Merge multiple CSV files with alignment",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )
    parser.add_argument(
        '--files', '-f', nargs='+', required=True,
        help='Input CSV files to merge (supports wildcards like *.csv)'
    )
    parser.add_argument(
        '--output', '-o', required=True,
        help='Output CSV file path'
    )
    parser.add_argument(
        '--dedup-cols', nargs='*',
        help='Columns to deduplicate on (if not specified, deduplicates on all columns)'
    )
    parser.add_argument(
        '--no-dedup', action='store_true',
        help='Disable deduplication'
    )
    parser.add_argument(
        '--verbose', '-v', action='store_true',
        help='Show verbose output with progress and details'
    )

    args = parser.parse_args()

    # Expand wildcards if any
    input_files = []
    for pattern in args.files:
        path = Path(pattern)
        if '*' in pattern or '?' in pattern:
            matches = list(Path('.').glob(pattern))
            if not matches:
                console.print(f"[bold red]No files match pattern: {pattern}[/bold red]")
                return
            input_files.extend(matches)
        else:
            if not path.exists():
                console.print(f"[bold red]File not found: {pattern}[/bold red]")
                return
            input_files.append(path)

    input_files = [str(f) for f in input_files]

    if not input_files:
        console.print("[bold red]No input files specified[/bold red]")
        return

    console.print(Panel(f"Merging {len(input_files)} CSV files into {args.output}", title="CSV Merger", border_style="blue"))

    try:
        row_counts, total_rows, total_cols = merge_csvs(
            input_files, args.output, dedup_cols=args.dedup_cols,
            no_dedup=args.no_dedup, verbose=args.verbose
        )

        # Summary table
        table = Table(title="Merge Summary")
        table.add_column("Input File", style="cyan")
        table.add_column("Rows Read", style="green", justify="right")
        for file, count in row_counts.items():
            table.add_row(file, str(count))
        table.add_row("[bold]Total Output[/bold]", f"[bold]{total_rows}[/bold]", end_section=True)
        table.add_row("Columns", str(total_cols))
        console.print(table)

        console.print(f"[bold green]✓ Merged {len(input_files)} files into {args.output} with {total_rows} rows and {total_cols} columns[/bold green]")

    except Exception as e:
        console.print(f"[bold red]Error during merge: {e}[/bold red]")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user[/yellow]")
    except Exception as e:
        console.print(f"[bold red]Unexpected error: {e}[/bold red]")