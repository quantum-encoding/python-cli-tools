#!/usr/bin/env python3
"""
Dataset Sampler - Sample rows from large CSV/JSON files

This tool provides various sampling methods for large datasets in CSV or JSON format.
It supports random sampling, stratified sampling (based on a column), head/tail sampling,
and percentage-based sampling. Output is saved in the same format as the input.

Features:
- Random: Select N random rows.
- Stratified: Sample proportionally from groups defined by a column.
- Head/Tail: Select first/last N rows.
- Percentage: Select a percentage of total rows.

Usage Examples:
    # Random sample 100 rows
    python data-sampler.py -i data.csv -o sample.csv --random 100

    # Stratified sample by 'category' column, 50 per group
    python data-sampler.py -i data.json -o sample.json --stratified category 50

    # Head sample 10 rows
    python data-sampler.py -i data.csv -o sample.csv --head 10

    # Percentage sample 20%
    python data-sampler.py -i data.csv -o sample.csv --percentage 20

    # Tail sample 5 rows with verbose output
    python data-sampler.py -i data.json -o sample.json --tail 5 --verbose

Supported formats: CSV (with header) and JSON (array of objects).
For large files, progress bars indicate processing status.
"""

import argparse
import csv
import json
import random
import pathlib
from collections import defaultdict
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn
from rich.table import Table
from rich.panel import Panel
from rich import print as rprint

console = Console()

def load_csv(file_path):
    """Load CSV file into list of dicts."""
    with open(file_path, 'r', newline='', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        data = [row for row in reader]
    return data, list(reader.fieldnames) if reader.fieldnames else []

def load_json(file_path):
    """Load JSON file (array of objects)."""
    with open(file_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    if not isinstance(data, list) or not all(isinstance(item, dict) for item in data):
        raise ValueError("JSON must be an array of objects.")
    return data, list(data[0].keys()) if data else []

def save_csv(data, headers, file_path):
    """Save list of dicts to CSV."""
    with open(file_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=headers)
        writer.writeheader()
        writer.writerows(data)

def save_json(data, file_path):
    """Save list of dicts to JSON."""
    with open(file_path, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2)

def random_sample(data, n):
    """Randomly sample n rows."""
    if n > len(data):
        n = len(data)
    return random.sample(data, n)

def stratified_sample(data, column, samples_per_group):
    """Stratified sample by column, taking samples_per_group from each group."""
    groups = defaultdict(list)
    for row in data:
        if column not in row:
            raise ValueError(f"Column '{column}' not found in data.")
        groups[row[column]].append(row)
    
    sampled = []
    for group_data in groups.values():
        if len(group_data) <= samples_per_group:
            sampled.extend(group_data)
        else:
            sampled.extend(random.sample(group_data, samples_per_group))
    return sampled

def head_sample(data, n):
    """Sample first n rows."""
    return data[:n]

def tail_sample(data, n):
    """Sample last n rows."""
    return data[-n:]

def percentage_sample(data, percent):
    """Sample percentage of rows."""
    n = int(len(data) * percent / 100)
    return random.sample(data, n)

def main():
    parser = argparse.ArgumentParser(
        description="Sample rows from large CSV/JSON files",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  Random sample: python data-sampler.py -i data.csv -o sample.csv --random 100
  Stratified:    python data-sampler.py -i data.json -o sample.json --stratified category 50
  Head:          python data-sampler.py -i data.csv -o sample.csv --head 10
  Tail:          python data-sampler.py -i data.csv -o sample.csv --tail 5
  Percentage:    python data-sampler.py -i data.csv -o sample.csv --percentage 20
        """
    )
    parser.add_argument('-i', '--input', required=True, help='Input file (CSV or JSON)')
    parser.add_argument('-o', '--output', required=True, help='Output file (same format as input)')
    parser.add_argument('--random', type=int, help='Random sample N rows')
    parser.add_argument('--stratified', nargs=2, metavar=('COLUMN', 'SAMPLES'), help='Stratified sample by COLUMN, SAMPLES per group')
    parser.add_argument('--head', type=int, help='Sample first N rows')
    parser.add_argument('--tail', type=int, help='Sample last N rows')
    parser.add_argument('--percentage', type=float, help='Sample X percentage of rows')
    parser.add_argument('-v', '--verbose', action='store_true', help='Verbose output')

    args = parser.parse_args()

    input_path = pathlib.Path(args.input)
    output_path = pathlib.Path(args.output)

    if not input_path.exists():
        console.print(f"[bold red]Error: Input file '{args.input}' does not exist.[/bold red]")
        return

    # Determine file type
    if input_path.suffix.lower() == '.csv':
        loader = load_csv
        saver = save_csv
    elif input_path.suffix.lower() == '.json':
        loader = load_json
        saver = save_json
    else:
        console.print("[bold red]Error: Unsupported file format. Use CSV or JSON.[/bold red]")
        return

    # Check sampling method
    methods = [args.random, args.stratified, args.head, args.tail, args.percentage]
    method_count = sum(1 for m in methods if m is not None)
    if method_count != 1:
        console.print("[bold red]Error: Exactly one sampling method must be specified.[/bold red]")
        return

    console.print(Panel("Dataset Sampler", title="[bold cyan]Starting[/bold cyan]", border_style="green"))

    with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"), BarColumn(), TextColumn("[progress.percentage]{task.percentage:>3.0f}%")) as progress:
        task_load = progress.add_task("Loading data...", total=1)
        try:
            data, headers = loader(input_path)
        except Exception as e:
            console.print(f"[bold red]Error loading file: {e}[/bold red]")
            return
        progress.update(task_load, completed=1)

        if args.verbose:
            table = Table(title="Dataset Info")
            table.add_column("Rows", style="cyan")
            table.add_column("Columns", style="green")
            table.add_row(str(len(data)), str(len(headers)))
            console.print(table)

        task_sample = progress.add_task("Sampling data...", total=1)
        sampled_data = None
        method_desc = ""
        if args.random:
            sampled_data = random_sample(data, args.random)
            method_desc = f"Random ({args.random} rows)"
        elif args.stratified:
            column, samples = args.stratified[0], int(args.stratified[1])
            sampled_data = stratified_sample(data, column, samples)
            method_desc = f"Stratified by '{column}' ({samples} per group)"
        elif args.head:
            sampled_data = head_sample(data, args.head)
            method_desc = f"Head ({args.head} rows)"
        elif args.tail:
            sampled_data = tail_sample(data, args.tail)
            method_desc = f"Tail ({args.tail} rows)"
        elif args.percentage:
            sampled_data = percentage_sample(data, args.percentage)
            method_desc = f"Percentage ({args.percentage}%)"
        progress.update(task_sample, completed=1)

        task_save = progress.add_task("Saving sampled data...", total=1)
        try:
            if loader == load_csv:
                saver(sampled_data, headers, output_path)
            else:
                saver(sampled_data, output_path)
        except Exception as e:
            console.print(f"[bold red]Error saving file: {e}[/bold red]")
            return
        progress.update(task_save, completed=1)

    console.print(f"[bold green]✓ Sampling complete![/bold green] {method_desc}")
    console.print(f"Sampled {len(sampled_data)} rows from {len(data)} original rows.")
    console.print(f"Output saved to: {output_path}")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user[/yellow]")
    except Exception as e:
        console.print(f"[bold red]Unexpected error: {e}[/bold red]")