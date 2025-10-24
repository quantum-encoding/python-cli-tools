#!/usr/bin/env python3
"""
Simple Benchmark Tool - Benchmark disk, CPU, and memory performance

This tool provides a simple way to benchmark your system's disk I/O, CPU computation,
and memory bandwidth. It runs multiple tests, displays results in beautiful tables,
and allows exporting results to JSON or CSV.

Features:
- Disk benchmark: Sequential read/write speeds
- CPU benchmark: Floating-point operations (matrix multiplication)
- Memory benchmark: Memory allocation and access speed
- Comparisons: Run multiple iterations for average/min/max
- Export: Save results to JSON or CSV file
- Progress: Visual progress bars for long-running tests

Usage:
    python benchmark-tool.py [options]

Examples:
    python benchmark-tool.py --help
    python benchmark-tool.py --disk --cpu --memory -i 5
    python benchmark-tool.py --all --iterations 10 --output results.json
    python benchmark-tool.py --cpu --export csv --file cpu_results.csv
"""

import argparse
import csv
import json
import os
import sys
import tempfile
import time
from statistics import mean, stdev
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn, TaskID
from rich.table import Table
from rich.panel import Panel
from rich import print as rprint

console = Console()

def benchmark_cpu(iterations: int, progress: Progress, task_id: TaskID) -> dict:
    """Benchmark CPU performance using matrix multiplication."""
    results = []
    matrix_size = 100  # Size of matrix for multiplication

    def multiply_matrices(a, b):
        return [[sum(a[i][k] * b[k][j] for k in range(len(b))) for j in range(len(b[0]))] for i in range(len(a))]

    for i in range(iterations):
        start_time = time.time()
        # Create matrices
        a = [[j for j in range(matrix_size)] for i in range(matrix_size)]
        b = [[j for j in range(matrix_size)] for i in range(matrix_size)]
        # Perform multiplication
        multiply_matrices(a, b)
        end_time = time.time()
        results.append(end_time - start_time)
        progress.update(task_id, advance=1)

    ops_per_sec = matrix_size ** 3 / mean(results)
    return {
        'mean_time': mean(results),
        'min_time': min(results),
        'max_time': max(results),
        'std_dev': stdev(results) if len(results) > 1 else 0,
        'ops_per_sec': ops_per_sec
    }

def benchmark_memory(iterations: int, progress: Progress, task_id: TaskID) -> dict:
    """Benchmark memory performance by allocating and accessing arrays."""
    results = []
    array_size = 10**6  # 1 million elements

    for i in range(iterations):
        start_time = time.time()
        # Allocate large list
        data = [i for i in range(array_size)]
        # Access elements (simulate bandwidth)
        sum_val = sum(data[j] for j in range(0, array_size, 1000))
        end_time = time.time()
        results.append(end_time - start_time)
        progress.update(task_id, advance=1)

    bandwidth = (array_size * sys.getsizeof(0)) / mean(results) / 1024 / 1024  # MB/s
    return {
        'mean_time': mean(results),
        'min_time': min(results),
        'max_time': max(results),
        'std_dev': stdev(results) if len(results) > 1 else 0,
        'bandwidth_mb_s': bandwidth
    }

def benchmark_disk(iterations: int, progress: Progress, task_id: TaskID) -> dict:
    """Benchmark disk I/O performance with read/write operations."""
    results_write = []
    results_read = []
    data_size = 10**6  # 1 MB of data

    with tempfile.TemporaryDirectory() as temp_dir:
        file_path = os.path.join(temp_dir, 'benchmark.tmp')
        data = b'A' * data_size

        for i in range(iterations):
            # Write test
            start_time = time.time()
            with open(file_path, 'wb') as f:
                f.write(data)
            end_time = time.time()
            results_write.append(end_time - start_time)

            # Read test
            start_time = time.time()
            with open(file_path, 'rb') as f:
                f.read()
            end_time = time.time()
            results_read.append(end_time - start_time)

            progress.update(task_id, advance=1)

    write_speed = data_size / 1024 / 1024 / mean(results_write)  # MB/s
    read_speed = data_size / 1024 / 1024 / mean(results_read)   # MB/s

    return {
        'write_mean_time': mean(results_write),
        'write_min_time': min(results_write),
        'write_max_time': max(results_write),
        'write_std_dev': stdev(results_write) if len(results_write) > 1 else 0,
        'write_speed_mb_s': write_speed,
        'read_mean_time': mean(results_read),
        'read_min_time': min(results_read),
        'read_max_time': max(results_read),
        'read_std_dev': stdev(results_read) if len(results_read) > 1 else 0,
        'read_speed_mb_s': read_speed
    }

def display_results(results: dict):
    """Display benchmark results in a rich table."""
    table = Table(title="Benchmark Results")
    table.add_column("Test", style="cyan", no_wrap=True)
    table.add_column("Metric", style="magenta")
    table.add_column("Value", style="green", justify="right")

    for test, metrics in results.items():
        for metric, value in metrics.items():
            if isinstance(value, float):
                value_str = f"{value:.4f}"
            else:
                value_str = str(value)
            table.add_row(test.upper(), metric.replace('_', ' ').title(), value_str)

    console.print(table)

def export_results(results: dict, file_path: str, format_type: str):
    """Export results to JSON or CSV."""
    if format_type == 'json':
        with open(file_path, 'w') as f:
            json.dump(results, f, indent=2)
        console.print(f"[bold green]Results exported to {file_path} (JSON)[/bold green]")
    elif format_type == 'csv':
        with open(file_path, 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['Test', 'Metric', 'Value'])
            for test, metrics in results.items():
                for metric, value in metrics.items():
                    writer.writerow([test, metric, value])
        console.print(f"[bold green]Results exported to {file_path} (CSV)[/bold green]")

def main():
    parser = argparse.ArgumentParser(
        description="Benchmark disk, CPU, and memory performance",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python benchmark-tool.py --all
  python benchmark-tool.py --cpu --memory -i 10
  python benchmark-tool.py --disk --export json --file results.json
        """
    )
    parser.add_argument('--cpu', action='store_true', help='Run CPU benchmark')
    parser.add_argument('--memory', action='store_true', help='Run memory benchmark')
    parser.add_argument('--disk', action='store_true', help='Run disk benchmark')
    parser.add_argument('--all', action='store_true', help='Run all benchmarks')
    parser.add_argument('-i', '--iterations', type=int, default=3, help='Number of iterations per test (default: 3)')
    parser.add_argument('--export', choices=['json', 'csv'], help='Export format')
    parser.add_argument('--file', help='Output file for export (required if --export is used)')

    args = parser.parse_args()

    if not (args.cpu or args.memory or args.disk or args.all):
        console.print("[bold red]Error: Must specify at least one benchmark (--cpu, --memory, --disk, or --all)[/bold red]")
        sys.exit(1)

    if args.export and not args.file:
        console.print("[bold red]Error: --file is required when using --export[/bold red]")
        sys.exit(1)

    if args.all:
        args.cpu = args.memory = args.disk = True

    results = {}

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
    ) as progress:
        if args.cpu:
            task = progress.add_task("[cyan]Running CPU benchmark...", total=args.iterations)
            results['cpu'] = benchmark_cpu(args.iterations, progress, task)

        if args.memory:
            task = progress.add_task("[cyan]Running memory benchmark...", total=args.iterations)
            results['memory'] = benchmark_memory(args.iterations, progress, task)

        if args.disk:
            task = progress.add_task("[cyan]Running disk benchmark...", total=args.iterations)
            results['disk'] = benchmark_disk(args.iterations, progress, task)

    console.print(Panel("[bold green]Benchmarks completed![/bold green]", title="Status", border_style="green"))
    display_results(results)

    if args.export:
        export_results(results, args.file, args.export)

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user[/yellow]")
    except Exception as e:
        console.print(f"[bold red]Error: {e}[/bold red]")
        sys.exit(1)