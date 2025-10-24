#!/usr/bin/env python3
"""
PDF Splitter - Split PDF into individual pages or ranges

This tool allows you to split PDF files into individual pages or specified ranges.
It supports batch processing multiple PDFs, auto-naming of output files, and beautiful
progress indicators.

Features:
- Split individual pages or custom ranges (e.g., 1,3-5,7)
- Batch mode for processing multiple PDFs
- Auto-naming of output files (e.g., document_page_001.pdf)
- Progress bars for long operations
- Colored output with rich library

Usage:
    python pdf-splitter.py --input file1.pdf [file2.pdf ...] [options]

Examples:
    # Split all pages of a single PDF into an output directory
    python pdf-splitter.py --input document.pdf --output ./split_pages/

    # Split specific pages (pages 1, 5, and 10-15)
    python pdf-splitter.py --input document.pdf --pages 1,5,10-15 --output ./output/

    # Batch process multiple PDFs, splitting all pages
    python pdf-splitter.py --input doc1.pdf doc2.pdf doc3.pdf --output ./batch_output/

    # Verbose mode with detailed output
    python pdf-splitter.py --input document.pdf --verbose --output ./output/
"""

import argparse
import os
from typing import List

import PyPDF2
from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn
from rich.table import Table

console = Console()


def parse_pages(pages_str: str, total_pages: int) -> List[int]:
    """Parse page specification string into a list of page numbers (1-based)."""
    if not pages_str:
        return list(range(1, total_pages + 1))

    pages = []
    for part in pages_str.split(','):
        part = part.strip()
        if '-' in part:
            try:
                start, end = map(int, part.split('-'))
                if start > end or start < 1 or end > total_pages:
                    raise ValueError(f"Invalid range: {part}")
                pages.extend(range(start, end + 1))
            except ValueError:
                raise ValueError(f"Invalid page range format: {part}")
        else:
            try:
                page = int(part)
                if page < 1 or page > total_pages:
                    raise ValueError(f"Page {page} out of range (1-{total_pages})")
                pages.append(page)
            except ValueError:
                raise ValueError(f"Invalid page number: {part}")

    # Remove duplicates and sort
    return sorted(set(pages))


def process_pdf(input_file: str, output_dir: str, pages_str: str, verbose: bool) -> None:
    """Process a single PDF file, splitting specified pages."""
    try:
        with open(input_file, 'rb') as f:
            pdf = PyPDF2.PdfReader(f)
            total_pages = len(pdf.pages)

        pages_to_split = parse_pages(pages_str, total_pages)
        base_name = os.path.splitext(os.path.basename(input_file))[0]

        if verbose:
            console.print(f"[cyan]Processing {input_file} ({total_pages} pages total)[/cyan]")
            console.print(f"[cyan]Splitting pages: {pages_to_split}[/cyan]")

        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
        ) as progress:
            task = progress.add_task(f"Splitting {os.path.basename(input_file)}", total=len(pages_to_split))

            for page_num in pages_to_split:
                writer = PyPDF2.PdfWriter()
                writer.add_page(pdf.pages[page_num - 1])
                output_path = os.path.join(output_dir, f"{base_name}_page_{page_num:03d}.pdf")
                with open(output_path, 'wb') as out_f:
                    writer.write(out_f)
                progress.update(task, advance=1)

        console.print(f"[green]✓ Successfully split {len(pages_to_split)} pages from {os.path.basename(input_file)}[/green]")

    except PyPDF2.errors.PdfReadError:
        console.print(f"[red]Error: Unable to read PDF file {input_file}. It may be corrupted or password-protected.[/red]")
    except Exception as e:
        console.print(f"[red]Error processing {input_file}: {str(e)}[/red]")


def main():
    parser = argparse.ArgumentParser(
        description="Split PDF into individual pages or ranges",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python pdf-splitter.py --input document.pdf --output ./split_pages/
  python pdf-splitter.py --input document.pdf --pages 1,5,10-15 --output ./output/
  python pdf-splitter.py --input doc1.pdf doc2.pdf --output ./batch_output/
        """
    )

    parser.add_argument(
        '--input', '-i',
        nargs='+',
        required=True,
        help='Input PDF file(s) to split'
    )
    parser.add_argument(
        '--output', '-o',
        default='.',
        help='Output directory for split pages (default: current directory)'
    )
    parser.add_argument(
        '--pages', '-p',
        help='Pages to split (e.g., 1,3-5,7). If not specified, split all pages.'
    )
    parser.add_argument(
        '--verbose', '-v',
        action='store_true',
        help='Enable verbose output'
    )

    args = parser.parse_args()

    # Create output directory if it doesn't exist
    os.makedirs(args.output, exist_ok=True)

    if args.verbose:
        console.print(Panel(
            f"Starting PDF Splitter\nInputs: {', '.join(args.input)}\nOutput: {args.output}\nPages: {args.pages or 'all'}",
            title="Configuration",
            border_style="blue"
        ))

    processed_count = 0
    error_count = 0

    for input_file in args.input:
        if not os.path.exists(input_file):
            console.print(f"[red]Error: Input file '{input_file}' does not exist[/red]")
            error_count += 1
            continue

        if not input_file.lower().endswith('.pdf'):
            console.print(f"[red]Error: '{input_file}' is not a PDF file[/red]")
            error_count += 1
            continue

        try:
            process_pdf(input_file, args.output, args.pages, args.verbose)
            processed_count += 1
        except ValueError as e:
            console.print(f"[red]Error in page specification: {str(e)}[/red]")
            error_count += 1
        except Exception as e:
            console.print(f"[red]Unexpected error: {str(e)}[/red]")
            error_count += 1

    # Summary table
    table = Table(title="Processing Summary")
    table.add_column("Files Processed", style="green")
    table.add_column("Errors", style="red")
    table.add_row(str(processed_count), str(error_count))
    console.print(table)

    if processed_count > 0:
        console.print("[bold green]✓ PDF splitting complete![/bold green]")
    elif error_count > 0:
        console.print("[yellow]No files processed successfully. Check errors above.[/yellow]")
    else:
        console.print("[yellow]No files to process.[/yellow]")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user[/yellow]")
    except Exception as e:
        console.print(f"[bold red]Fatal error: {str(e)}[/bold red]")