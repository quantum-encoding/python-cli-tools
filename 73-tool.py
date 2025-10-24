#!/usr/bin/env python3
"""
Bulk URL Downloader - Download files from URLs with progress, resume support, and retry logic.

This tool allows batch downloading of files from a list of URLs provided in a text file.
It features progress bars for each download, automatic retries on failures, and resume
capability for interrupted downloads. Output is beautifully formatted using the Rich library.

Usage:
    python url-downloader.py --input urls.txt --output ./downloads
    python url-downloader.py -i urls.txt -o ./downloads --retries 5

Arguments:
    -i, --input: Path to a text file containing one URL per line.
    -o, --output: Directory to save downloaded files (created if it doesn't exist).
    --retries: Number of retry attempts for failed downloads (default: 3).
    --timeout: Timeout in seconds for each download attempt (default: 30).
    -v, --verbose: Enable verbose output for detailed logging.

Examples:
    # Basic usage
    python url-downloader.py --input my_urls.txt --output ./files

    # With retries and verbose mode
    python url-downloader.py -i urls.txt -o downloads --retries 5 --verbose

    # Get help
    python url-downloader.py --help

Features:
    - Batch download from a list of URLs.
    - Resume interrupted downloads if the server supports range requests.
    - Progress bars for each file download.
    - Retry logic with exponential backoff.
    - Colored, rich output for status updates and summaries.
    - Error handling with clear messages.
"""

import argparse
import os
import time
from pathlib import Path
from urllib.parse import urlparse

import requests
from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn, DownloadColumn
from rich.table import Table
from rich import print as rprint

console = Console()


def download_file(url, output_path, retries=3, timeout=30, verbose=False):
    """Download a single file with resume support, progress bar, and retries."""
    headers = {}
    downloaded_size = 0

    if output_path.exists():
        downloaded_size = output_path.stat().st_size
        headers['Range'] = f'bytes={downloaded_size}-'

    with Progress(
        SpinnerColumn(),
        TextColumn("[bold blue]{task.description}"),
        BarColumn(),
        DownloadColumn(),
        TextColumn("[progress.percentage]{task.percentage:>3.1f}%"),
        console=console,
        transient=True,
    ) as progress:
        task = progress.add_task(f"Downloading {urlparse(url).path.split('/')[-1]}", total=100)

        for attempt in range(retries + 1):
            try:
                response = requests.get(url, headers=headers, stream=True, timeout=timeout)
                response.raise_for_status()

                total_size = int(response.headers.get('content-length', 0)) + downloaded_size

                if 'content-range' in response.headers:
                    total_size = int(response.headers['content-range'].split('/')[-1])

                progress.update(task, total=total_size, completed=downloaded_size)

                mode = 'ab' if downloaded_size > 0 else 'wb'
                with open(output_path, mode) as f:
                    for chunk in response.iter_content(chunk_size=8192):
                        if chunk:
                            f.write(chunk)
                            downloaded_size += len(chunk)
                            progress.update(task, completed=downloaded_size)

                progress.update(task, completed=total_size)
                return True

            except requests.exceptions.RequestException as e:
                if attempt < retries:
                    wait_time = 2 ** attempt
                    if verbose:
                        console.print(f"[yellow]Attempt {attempt + 1} failed for {url}: {e}. Retrying in {wait_time}s...[/yellow]")
                    time.sleep(wait_time)
                else:
                    console.print(f"[bold red]Failed to download {url} after {retries + 1} attempts: {e}[/bold red]")
                    return False

    return False


def main():
    parser = argparse.ArgumentParser(
        description="Bulk URL Downloader - Download files from URLs with progress",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )

    parser.add_argument(
        '--input', '-i', required=True,
        help='Path to a text file containing one URL per line'
    )
    parser.add_argument(
        '--output', '-o', required=True,
        help='Directory to save downloaded files'
    )
    parser.add_argument(
        '--retries', type=int, default=3,
        help='Number of retry attempts for failed downloads (default: 3)'
    )
    parser.add_argument(
        '--timeout', type=int, default=30,
        help='Timeout in seconds for each download attempt (default: 30)'
    )
    parser.add_argument(
        '--verbose', '-v', action='store_true',
        help='Enable verbose output for detailed logging'
    )

    args = parser.parse_args()

    input_file = Path(args.input)
    output_dir = Path(args.output)

    if not input_file.exists():
        console.print(f"[bold red]Error: Input file '{input_file}' does not exist.[/bold red]")
        return

    output_dir.mkdir(parents=True, exist_ok=True)

    try:
        with open(input_file, 'r') as f:
            urls = [line.strip() for line in f if line.strip()]
    except Exception as e:
        console.print(f"[bold red]Error reading input file: {e}[/bold red]")
        return

    if not urls:
        console.print("[yellow]No URLs found in the input file.[/yellow]")
        return

    console.print(Panel(f"Starting download of {len(urls)} files to {output_dir}", title="Bulk URL Downloader", border_style="cyan"))

    results = []
    successful = 0
    failed = 0

    for url in urls:
        filename = urlparse(url).path.split('/')[-1] or 'downloaded_file'
        output_path = output_dir / filename

        if verbose:
            console.print(f"[blue]Processing: {url}[/blue]")

        success = download_file(url, output_path, args.retries, args.timeout, args.verbose)
        if success:
            successful += 1
            results.append((filename, "[green]Success[/green]"))
        else:
            failed += 1
            results.append((filename, "[red]Failed[/red]"))

    # Summary table
    table = Table(title="Download Summary")
    table.add_column("Filename", style="cyan")
    table.add_column("Status", style="green")
    for filename, status in results:
        table.add_row(filename, status)

    console.print(table)
    console.print(f"[bold green]✓ Completed: {successful} successful, {failed} failed.[/bold green]")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user[/yellow]")
    except Exception as e:
        console.print(f"[bold red]Unexpected error: {e}[/bold red]")