#!/usr/bin/env python3
"""
File Hash Calculator - Calculate MD5, SHA1, SHA256 hashes for files

This tool computes cryptographic hashes (MD5, SHA1, SHA256) for one or more files.
It supports batch processing, hash verification against known values, and displays
progress for large files using beautiful, colored output.

Usage:
    python hash-calculator.py [OPTIONS] FILES...

    FILES can be one or more file paths, or a directory for batch processing.

Examples:
    # Calculate hashes for a single file
    python hash-calculator.py file.txt

    # Calculate only SHA256 for multiple files
    python hash-calculator.py --algorithms sha256 file1.txt file2.txt

    # Batch process a directory recursively
    python hash-calculator.py --batch directory/

    # Verify a file against a known hash
    python hash-calculator.py --verify d41d8cd98f00b204e9800998ecf8427e file.txt

    # Output results to a file
    python hash-calculator.py --output results.txt file.txt

Options:
    --algorithms, -a: Comma-separated list of algorithms (md5,sha1,sha256). Default: all
    --batch, -b: Process directory recursively (batch mode)
    --verify, -v: Verify against provided hash (format: <hash> <file>)
    --output, -o: Save results to file instead of printing
    --help: Show this help message
"""

import argparse
import hashlib
import os
import sys
from pathlib import Path
from typing import List, Optional

from rich.console import Console
from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn, TaskID
from rich.table import Table
from rich.panel import Panel
from rich import print as rprint

console = Console()


def calculate_hash(file_path: Path, algorithm: str, progress: Optional[Progress] = None, task_id: Optional[TaskID] = None) -> str:
    """Calculate hash for a file using the specified algorithm with progress tracking."""
    hash_func = hashlib.new(algorithm.lower())
    file_size = file_path.stat().st_size
    chunk_size = 8192

    with open(file_path, 'rb') as f:
        if progress and task_id and file_size > 1024 * 1024:  # Show progress for files > 1MB
            progress.update(task_id, total=file_size)
            for chunk in iter(lambda: f.read(chunk_size), b""):
                hash_func.update(chunk)
                progress.update(task_id, advance=len(chunk))
        else:
            for chunk in iter(lambda: f.read(chunk_size), b""):
                hash_func.update(chunk)

    return hash_func.hexdigest()


def get_files(paths: List[str], batch: bool) -> List[Path]:
    """Get list of files from input paths, handling directories if batch mode."""
    files = []
    for path_str in paths:
        path = Path(path_str)
        if path.is_file():
            files.append(path)
        elif path.is_dir() and batch:
            files.extend(path.rglob('*'))
        else:
            console.print(f"[bold red]Error: {path_str} is not a file or batch mode not enabled for directory[/bold red]")
            sys.exit(1)
    return [f for f in files if f.is_file()]


def verify_hash(expected_hash: str, file_path: Path, algorithm: str) -> bool:
    """Verify if file matches the expected hash."""
    calculated = calculate_hash(file_path, algorithm)
    return calculated.lower() == expected_hash.lower()


def format_results(results: dict) -> Table:
    """Format results into a rich table."""
    table = Table(title="Hash Results", show_header=True, header_style="bold magenta")
    table.add_column("File", style="cyan", no_wrap=True)
    table.add_column("Algorithm", style="yellow")
    table.add_column("Hash", style="green", overflow="fold")
    for file_path, hashes in results.items():
        for algo, hash_val in hashes.items():
            table.add_row(str(file_path), algo.upper(), hash_val)
    return table


def main():
    parser = argparse.ArgumentParser(
        description="Calculate MD5, SHA1, SHA256 hashes for files",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )
    parser.add_argument(
        'files', nargs='+', help='One or more file paths, or directory for batch mode'
    )
    parser.add_argument(
        '--algorithms', '-a', default='md5,sha1,sha256',
        help='Comma-separated list of algorithms (md5,sha1,sha256). Default: all'
    )
    parser.add_argument(
        '--batch', '-b', action='store_true',
        help='Process directories recursively (batch mode)'
    )
    parser.add_argument(
        '--verify', '-v', nargs=2, metavar=('HASH', 'FILE'),
        help='Verify file against known hash (e.g., --verify <hash> <file>)'
    )
    parser.add_argument(
        '--output', '-o', type=str,
        help='Save results to file instead of printing to console'
    )

    args = parser.parse_args()

    algorithms = [a.strip().lower() for a in args.algorithms.split(',')]
    valid_algos = {'md5', 'sha1', 'sha256'}
    invalid_algos = set(algorithms) - valid_algos
    if invalid_algos:
        console.print(f"[bold red]Error: Invalid algorithms: {', '.join(invalid_algos)}[/bold red]")
        console.print(f"[yellow]Valid options: {', '.join(valid_algos)}[/yellow]")
        sys.exit(1)

    if args.verify:
        expected_hash, file_path_str = args.verify
        file_path = Path(file_path_str)
        if not file_path.is_file():
            console.print(f"[bold red]Error: File {file_path} does not exist[/bold red]")
            sys.exit(1)
        algorithm = 'sha256'  # Assume SHA256 for verification unless specified
        with console.status("[bold green]Verifying hash...[/bold green]") as status:
            match = verify_hash(expected_hash, file_path, algorithm)
        if match:
            console.print(Panel(f"[bold green]✓ Verification successful![/bold green]\nFile: {file_path}\nAlgorithm: {algorithm.upper()}\nExpected: {expected_hash}\nCalculated: {calculate_hash(file_path, algorithm)}", title="Verification Result", border_style="green"))
        else:
            console.print(Panel(f"[bold red]✗ Verification failed![/bold red]\nFile: {file_path}\nAlgorithm: {algorithm.upper()}\nExpected: {expected_hash}\nCalculated: {calculate_hash(file_path, algorithm)}", title="Verification Result", border_style="red"))
        return

    files = get_files(args.files, args.batch)
    if not files:
        console.print("[bold red]Error: No valid files found[/bold red]")
        sys.exit(1)

    results = {}
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
    ) as progress:
        task = progress.add_task("[cyan]Calculating hashes...", total=len(files) * len(algorithms))
        for file_path in files:
            results[file_path] = {}
            for algo in algorithms:
                progress.update(task, description=f"[cyan]Hashing {file_path.name} with {algo.upper()}...")
                hash_val = calculate_hash(file_path, algo, progress, task)
                results[file_path][algo] = hash_val
                progress.update(task, advance=1)

    table = format_results(results)
    if args.output:
        with open(args.output, 'w') as f:
            f.write("File Hash Calculator Results\n\n")
            for file_path, hashes in results.items():
                f.write(f"File: {file_path}\n")
                for algo, hash_val in hashes.items():
                    f.write(f"  {algo.upper()}: {hash_val}\n")
                f.write("\n")
        console.print(f"[bold green]Results saved to {args.output}[/bold green]")
    else:
        console.print(table)
        console.print("[bold green]✓ Hash calculation complete![/bold green]")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user[/yellow]")
    except Exception as e:
        console.print(f"[bold red]Error: {e}[/bold red]")
        sys.exit(1)