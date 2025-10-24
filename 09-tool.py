#!/usr/bin/env python3
"""
CSV to JSON Converter - Convert CSV files to JSON with schema detection

This tool converts CSV files to JSON format, automatically detecting the schema
by inferring data types for each column. It supports batch conversion of multiple
files or directories, pretty-printing JSON output, and provides beautiful
colored output with progress bars using the Rich library.

Features:
- Auto schema detection with type inference (int, float, bool, str)
- Pretty-printed JSON output
- Batch conversion for multiple files or directories
- Progress bars for long operations
- Error handling with clear messages
- Rich library for visually appealing output

Usage:
    python csv-to-json.py [options] input [input ...]

Examples:
    # Convert a single CSV to JSON
    python csv-to-json.py data.csv -o output.json

    # Batch convert multiple CSVs to a directory
    python csv-to-json.py *.csv -o json_outputs/ --batch

    # Convert all CSVs in a directory recursively
    python csv-to-json.py mydata/ -o json_outputs/ --recursive

    # Pretty-print with type inference and verbose output
    python csv-to-json.py data.csv -o output.json --pretty --infer-types --verbose

    # Only output schema without data
    python csv-to-json.py data.csv --schema-only
"""

import argparse
import csv
import json
import os
from pathlib import Path
from typing import Dict, List, Any, Optional
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn
from rich.table import Table
from rich.panel import Panel
from rich import print as rprint

console = Console()


def infer_type(value: str) -> Any:
    """Infer the data type of a string value."""
    value = value.strip()
    if not value:
        return None
    # Try int
    try:
        return int(value)
    except ValueError:
        pass
    # Try float
    try:
        return float(value)
    except ValueError:
        pass
    # Try bool
    if value.lower() in ('true', 'false'):
        return value.lower() == 'true'
    # Default to str
    return value


def detect_schema(rows: List[Dict[str, str]], infer_types: bool = True) -> Dict[str, str]:
    """Detect the schema of the CSV by analyzing column types."""
    if not rows:
        return {}
    schema = {}
    columns = list(rows[0].keys())
    for col in columns:
        sample_values = [row[col] for row in rows if row[col].strip()]
        if not sample_values:
            schema[col] = 'str'
            continue
        if infer_types:
            inferred_types = [type(infer_type(val)).__name__ for val in sample_values]
            # If all same type, use that; else str
            if len(set(inferred_types)) == 1:
                schema[col] = inferred_types[0]
            else:
                schema[col] = 'str'
        else:
            schema[col] = 'str'
    return schema


def convert_csv_to_json(
    input_path: Path,
    output_path: Optional[Path] = None,
    pretty: bool = True,
    infer_types: bool = True,
    schema_only: bool = False
) -> Dict[str, Any]:
    """Convert a single CSV file to JSON data."""
    try:
        with open(input_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            rows = list(reader)
    except FileNotFoundError:
        raise FileNotFoundError(f"Input file not found: {input_path}")
    except csv.Error as e:
        raise ValueError(f"CSV parsing error in {input_path}: {e}")

    if not rows:
        return {"data": [], "schema": {}}

    schema = detect_schema(rows, infer_types)

    if schema_only:
        return {"schema": schema}

    # Convert rows with type inference
    converted_rows = []
    for row in rows:
        converted_row = {}
        for key, value in row.items():
            if infer_types:
                converted_row[key] = infer_type(value)
            else:
                converted_row[key] = value
        converted_rows.append(converted_row)

    data = {"data": converted_rows, "schema": schema}
    if output_path:
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2 if pretty else None, default=str)
    return data


def batch_convert(
    input_paths: List[Path],
    output_dir: Path,
    pretty: bool = True,
    infer_types: bool = True,
    schema_only: bool = False,
    verbose: bool = False
) -> None:
    """Batch convert multiple CSV files."""
    output_dir.mkdir(parents=True, exist_ok=True)
    total_files = len(input_paths)

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
    ) as progress:
        task = progress.add_task("[cyan]Converting CSVs...", total=total_files)
        for input_path in input_paths:
            output_path = output_dir / f"{input_path.stem}.json"
            try:
                data = convert_csv_to_json(
                    input_path, output_path, pretty, infer_types, schema_only
                )
                if verbose:
                    console.print(f"[green]Converted:[/green] {input_path} -> {output_path}")
                    if schema_only:
                        console.print(f"[blue]Schema:[/blue] {data['schema']}")
            except Exception as e:
                console.print(f"[bold red]Error converting {input_path}: {e}[/bold red]")
            progress.update(task, advance=1)


def collect_csv_files(inputs: List[str], recursive: bool = False) -> List[Path]:
    """Collect all CSV files from inputs (files or directories)."""
    csv_files = []
    for inp in inputs:
        path = Path(inp)
        if path.is_file() and path.suffix.lower() == '.csv':
            csv_files.append(path)
        elif path.is_dir():
            pattern = '**/*.csv' if recursive else '*.csv'
            csv_files.extend(path.glob(pattern))
        else:
            # Assume glob pattern
            import glob
            matches = glob.glob(inp)
            for match in matches:
                p = Path(match)
                if p.is_file() and p.suffix.lower() == '.csv':
                    csv_files.append(p)
    return sorted(set(csv_files))  # Remove duplicates and sort


def main():
    parser = argparse.ArgumentParser(
        description="Convert CSV files to JSON with schema detection",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python csv-to-json.py data.csv -o output.json
  python csv-to-json.py *.csv -o json_outputs/ --batch
  python csv-to-json.py mydata/ -o json_outputs/ --recursive --verbose
        """
    )

    parser.add_argument(
        'input',
        nargs='+',
        help='Input CSV file(s), directory(ies), or glob pattern(s)'
    )
    parser.add_argument(
        '--output', '-o',
        type=Path,
        help='Output file (single input) or directory (batch)'
    )
    parser.add_argument(
        '--batch',
        action='store_true',
        help='Force batch mode (output to directory)'
    )
    parser.add_argument(
        '--recursive', '-r',
        action='store_true',
        help='Recurse into directories'
    )
    parser.add_argument(
        '--pretty',
        action='store_true',
        default=True,
        help='Pretty-print JSON output (default: True)'
    )
    parser.add_argument(
        '--infer-types',
        action='store_true',
        default=True,
        help='Infer data types for columns (default: True)'
    )
    parser.add_argument(
        '--schema-only',
        action='store_true',
        help='Output only the detected schema, not the data'
    )
    parser.add_argument(
        '--verbose', '-v',
        action='store_true',
        help='Verbose output'
    )

    args = parser.parse_args()

    console.print(Panel("[bold blue]CSV to JSON Converter[/bold blue]", border_style="cyan"))

    # Collect input files
    csv_files = collect_csv_files(args.input, args.recursive)
    if not csv_files:
        console.print("[bold red]No CSV files found in input.[/bold red]")
        return

    num_files = len(csv_files)
    console.print(f"[green]Found {num_files} CSV file(s) to process.[/green]")

    if num_files == 1 and not args.batch:
        # Single file mode
        input_path = csv_files[0]
        output_path = args.output or input_path.with_suffix('.json')
        try:
            data = convert_csv_to_json(
                input_path, output_path, args.pretty, args.infer_types, args.schema_only
            )
            console.print(f"[bold green]✓ Converted:[/bold green] {input_path} -> {output_path}")
            if args.schema_only:
                table = Table(title="Detected Schema")
                table.add_column("Column", style="cyan")
                table.add_column("Type", style="green")
                for col, typ in data['schema'].items():
                    table.add_row(col, typ)
                console.print(table)
            elif args.verbose:
                console.print(f"[blue]Rows:[/blue] {len(data['data'])}")
                console.print(f"[blue]Schema:[/blue] {data['schema']}")
        except Exception as e:
            console.print(f"[bold red]Error: {e}[/bold red]")
    else:
        # Batch mode
        if not args.output:
            console.print("[bold red]Output directory required for batch mode.[/bold red]")
            return
        output_dir = args.output
        batch_convert(
            csv_files, output_dir, args.pretty, args.infer_types, args.schema_only, args.verbose
        )
        console.print(f"[bold green]✓ Batch conversion complete![/bold green] {num_files} files processed.")

    console.print("[bold green]All done![/bold green]")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user[/yellow]")
    except Exception as e:
        console.print(f"[bold red]Unexpected error: {e}[/bold red]")