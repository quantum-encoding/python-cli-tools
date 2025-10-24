#!/usr/bin/env python3
"""
PDF Merger - Merge multiple PDF files into one

This tool allows you to merge multiple PDF files into a single output PDF.
You can specify which pages to include from each input file and add bookmarks
for better navigation in the merged document.

Features:
- Merge multiple PDF files
- Selective page inclusion (e.g., 1-5,7 or 'all')
- Add bookmarks to the output PDF
- Progress bar for long operations
- Beautiful colored output using Rich library

Examples:
    # Merge all pages from two PDFs
    python pdf-merger.py input1.pdf input2.pdf -o merged.pdf

    # Merge specific pages with bookmarks
    python pdf-merger.py input1.pdf input2.pdf -o merged.pdf --pages "1-3" "all" --bookmarks "Chapter 1" "Chapter 2"

    # Merge without bookmarks, using default all pages
    python pdf-merger.py input1.pdf input2.pdf input3.pdf -o merged.pdf --pages "1,3-5"

Note: Page numbers are 1-based. If --pages has fewer entries than input files,
remaining files will use all pages. Same for --bookmarks.
"""

import argparse
import os
from typing import List, Optional

import PyPDF2
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn

console = Console()


def parse_pages(pages_str: str) -> Optional[List[int]]:
    """Parse a page specification string into a list of page numbers (0-based)."""
    if pages_str.lower() == 'all':
        return None
    pages = []
    for part in pages_str.split(','):
        part = part.strip()
        if '-' in part:
            try:
                start, end = map(int, part.split('-'))
                if start > end or start < 1:
                    raise ValueError("Invalid range")
                pages.extend(range(start - 1, end))  # 0-based
            except ValueError:
                raise ValueError(f"Invalid page range: {part}")
        else:
            try:
                page = int(part)
                if page < 1:
                    raise ValueError("Page number must be positive")
                pages.append(page - 1)  # 0-based
            except ValueError:
                raise ValueError(f"Invalid page number: {part}")
    return sorted(set(pages))  # Remove duplicates and sort


def main():
    parser = argparse.ArgumentParser(
        description="Merge multiple PDF files into one with page selection and bookmarks",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )

    parser.add_argument(
        'inputs',
        nargs='+',
        help='Input PDF files to merge'
    )
    parser.add_argument(
        '--output', '-o',
        required=True,
        help='Output PDF file path'
    )
    parser.add_argument(
        '--pages',
        action='append',
        help='Pages to include for each input PDF (e.g., "1-5,7" or "all"). '
             'If fewer than inputs, remaining use "all".'
    )
    parser.add_argument(
        '--bookmarks',
        action='append',
        help='Bookmark name for each input PDF. If fewer than inputs, no bookmark added.'
    )

    args = parser.parse_args()

    # Validate arguments
    if args.pages and len(args.pages) > len(args.inputs):
        console.print("[bold red]Error: More --pages specifications than input files[/bold red]")
        return
    if args.bookmarks and len(args.bookmarks) > len(args.inputs):
        console.print("[bold red]Error: More --bookmarks than input files[/bold red]")
        return

    # Pad pages and bookmarks to match inputs length
    pages_specs = args.pages or []
    bookmarks_specs = args.bookmarks or []
    pages_specs += ['all'] * (len(args.inputs) - len(pages_specs))
    bookmarks_specs += [None] * (len(args.inputs) - len(bookmarks_specs))

    # Display summary table
    table = Table(title="Merge Summary", show_header=True, header_style="bold magenta")
    table.add_column("Input File", style="cyan")
    table.add_column("Pages", style="green")
    table.add_column("Bookmark", style="yellow")
    for inp, pages, bm in zip(args.inputs, pages_specs, bookmarks_specs):
        table.add_row(inp, pages, bm or "None")
    console.print(table)
    console.print()

    # Initialize merger
    merger = PyPDF2.PdfMerger()

    # Progress bar for merging
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
    ) as progress:
        task = progress.add_task("Merging PDFs...", total=len(args.inputs))

        for i, (input_file, pages_spec, bookmark) in enumerate(zip(args.inputs, pages_specs, bookmarks_specs)):
            if not os.path.isfile(input_file):
                console.print(f"[bold red]Error: Input file '{input_file}' does not exist[/bold red]")
                return

            try:
                reader = PyPDF2.PdfReader(input_file)
                pages = parse_pages(pages_spec)

                # Get starting page number before appending
                pages_start = len(merger.pages)

                # Append the pages
                merger.append(reader, pages=pages)

                # Add bookmark if specified
                if bookmark:
                    merger.add_bookmark(bookmark, pages_start)

                progress.update(task, advance=1)

            except Exception as e:
                console.print(f"[bold red]Error processing '{input_file}': {e}[/bold red]")
                return

    # Write output
    try:
        with open(args.output, 'wb') as f:
            merger.write(f)
        console.print(Panel(f"[bold green]✓ Successfully merged {len(args.inputs)} PDFs into '{args.output}'[/bold green]",
                            title="Success", border_style="green"))
    except Exception as e:
        console.print(f"[bold red]Error writing output file '{args.output}': {e}[/bold red]")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]Operation interrupted by user[/yellow]")
    except Exception as e:
        console.print(f"[bold red]Unexpected error: {e}[/bold red]")