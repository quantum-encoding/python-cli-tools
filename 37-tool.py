#!/usr/bin/env python3
"""
Text Cleaner & Normalizer

A command-line tool to clean and normalize text files by trimming whitespace,
fixing encoding issues, normalizing line endings, and performing Unicode normalization.

Features:
- Trim leading/trailing whitespace from lines or the entire text
- Fix encoding by detecting and converting to UTF-8
- Normalize line endings to Unix (\n), Windows (\r\n), or macOS (\r)
- Unicode normalization (NFC, NFD, NFKC, NFKD)

Usage:
    python text-cleaner.py --input input.txt --output output.txt
    python text-cleaner.py -i input.txt -o output.txt --trim --encode --lines unix --unicode NFC
    python text-cleaner.py --help

Examples:
    # Basic cleaning with all features enabled
    python text-cleaner.py -i messy.txt -o clean.txt

    # Trim whitespace only
    python text-cleaner.py -i input.txt -o output.txt --trim

    # Normalize line endings to Windows style
    python text-cleaner.py -i input.txt -o output.txt --lines windows

    # Unicode normalize to NFKC
    python text-cleaner.py -i input.txt -o output.txt --unicode NFKC

    # Verbose output with progress
    python text-cleaner.py -i large.txt -o large_clean.txt -v

Options can be combined as needed. If no specific features are selected, all are applied by default.
"""

import argparse
import unicodedata
import chardet
from pathlib import Path
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn, TaskID
from rich.panel import Panel
from rich.table import Table
from rich import print as rprint

console = Console()


def detect_encoding(file_path: Path) -> str:
    """Detect the encoding of a file."""
    with open(file_path, 'rb') as f:
        raw_data = f.read()
        result = chardet.detect(raw_data)
        return result['encoding'] or 'utf-8'


def read_file_with_encoding(file_path: Path, encoding: str) -> str:
    """Read file with specified encoding."""
    with open(file_path, 'r', encoding=encoding, errors='replace') as f:
        return f.read()


def trim_whitespace(text: str, line_based: bool = True) -> str:
    """Trim whitespace."""
    if line_based:
        return '\n'.join(line.strip() for line in text.splitlines())
    else:
        return text.strip()


def normalize_line_endings(text: str, style: str) -> str:
    """Normalize line endings."""
    text = text.replace('\r\n', '\n').replace('\r', '\n')
    if style == 'windows':
        text = text.replace('\n', '\r\n')
    elif style == 'mac':
        text = text.replace('\n', '\r')
    # unix is default: \n
    return text


def unicode_normalize(text: str, form: str) -> str:
    """Unicode normalization."""
    return unicodedata.normalize(form, text)


def process_file(input_path: Path, output_path: Path, args, progress: Progress, task: TaskID) -> None:
    """Process the file with selected cleaning options."""
    # Detect encoding
    encoding = detect_encoding(input_path)
    progress.update(task, description=f"[cyan]Detected encoding: {encoding}")

    # Read file
    try:
        text = read_file_with_encoding(input_path, encoding)
    except Exception as e:
        raise ValueError(f"Failed to read file with detected encoding {encoding}: {e}")

    original_length = len(text)
    progress.update(task, advance=10)

    # Apply features
    if args.trim or args.all:
        text = trim_whitespace(text)
        progress.update(task, description="[cyan]Trimmed whitespace", advance=20)

    if args.encode or args.all:
        # Since we're already reading as UTF-8 effectively, this is mostly a pass
        # But if needed, we can re-encode
        text = text  # Placeholder
        progress.update(task, description="[cyan]Fixed encoding", advance=20)

    if args.lines or args.all:
        line_style = args.lines if args.lines else 'unix'
        text = normalize_line_endings(text, line_style)
        progress.update(task, description=f"[cyan]Normalized line endings to {line_style}", advance=20)

    if args.unicode or args.all:
        unicode_form = args.unicode if args.unicode else 'NFC'
        text = unicode_normalize(text, unicode_form)
        progress.update(task, description=f"[cyan]Applied Unicode normalization {unicode_form}", advance=20)

    # Write output
    try:
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(text)
    except Exception as e:
        raise ValueError(f"Failed to write output file: {e}")

    progress.update(task, description="[green]Processing complete", advance=10)

    # Summary
    console.print(Panel(f"Processed {original_length} characters -> {len(text)} characters\nInput: {input_path}\nOutput: {output_path}",
                        title="Summary", border_style="green"))


def main():
    parser = argparse.ArgumentParser(
        description="Clean and normalize text files",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python text-cleaner.py --input input.txt --output output.txt
  python text-cleaner.py -i input.txt -o output.txt --trim --encode --lines unix --unicode NFC
  python text-cleaner.py --help
        """
    )

    parser.add_argument('--input', '-i', type=Path, required=True, help='Input file path')
    parser.add_argument('--output', '-o', type=Path, required=True, help='Output file path')
    parser.add_argument('--all', action='store_true', help='Apply all cleaning features (default if none specified)')
    parser.add_argument('--trim', action='store_true', help='Trim leading/trailing whitespace from lines')
    parser.add_argument('--encode', action='store_true', help='Fix encoding issues (detect and convert to UTF-8)')
    parser.add_argument('--lines', choices=['unix', 'windows', 'mac'], help='Normalize line endings to specified style')
    parser.add_argument('--unicode', choices=['NFC', 'NFD', 'NFKC', 'NFKD'], help='Unicode normalization form')
    parser.add_argument('--verbose', '-v', action='store_true', help='Verbose output with progress')

    args = parser.parse_args()

    # If no specific features, apply all
    if not any([args.trim, args.encode, args.lines, args.unicode]):
        args.all = True

    # Check input file
    if not args.input.exists():
        console.print(f"[bold red]Error: Input file '{args.input}' does not exist.[/bold red]")
        return

    # Check output file
    if args.output.exists():
        console.print(f"[yellow]Warning: Output file '{args.output}' already exists and will be overwritten.[/yellow]")

    console.print(Panel("[bold blue]Text Cleaner & Normalizer[/bold blue]\nStarting processing...", title="Welcome", border_style="blue"))

    if args.verbose:
        with Progress(
            SpinnerColumn(),
            BarColumn(),
            TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
            TextColumn("[cyan]{task.description}"),
            console=console,
        ) as progress:
            task = progress.add_task("Initializing...", total=100)
            try:
                process_file(args.input, args.output, args, progress, task)
            except Exception as e:
                console.print(f"[bold red]Error during processing: {e}[/bold red]")
                return
    else:
        try:
            # Simple processing without progress
            encoding = detect_encoding(args.input)
            text = read_file_with_encoding(args.input, encoding)
            original_length = len(text)

            if args.trim or args.all:
                text = trim_whitespace(text)
            if args.encode or args.all:
                pass  # Encoding already handled
            if args.lines or args.all:
                line_style = args.lines if args.lines else 'unix'
                text = normalize_line_endings(text, line_style)
            if args.unicode or args.all:
                unicode_form = args.unicode if args.unicode else 'NFC'
                text = unicode_normalize(text, unicode_form)

            with open(args.output, 'w', encoding='utf-8') as f:
                f.write(text)

            console.print(Panel(f"Processed {original_length} characters -> {len(text)} characters\nInput: {args.input}\nOutput: {args.output}",
                                title="Summary", border_style="green"))
        except Exception as e:
            console.print(f"[bold red]Error: {e}[/bold red]")
            return

    console.print("[bold green]✓ Complete![/bold green]")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user[/yellow]")
    except Exception as e:
        console.print(f"[bold red]Unexpected error: {e}[/bold red]")