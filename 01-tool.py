#!/usr/bin/env python3
"""
File Splitter - Split large files into smaller chunks by size or line count

This CLI tool allows you to split large files into smaller parts based on size (in bytes) or number of lines.
It also supports merging split parts back into the original file. Features include automatic naming of parts,
progress bars for operations, and beautiful colored output using the Rich library.

Examples:
    # Split a file by size (1MB chunks)
    python file-splitter.py split -i large_file.txt -t size -v 1048576

    # Split a file by lines (1000 lines per part)
    python file-splitter.py split -i large_file.txt -t lines -v 1000

    # Split with custom output prefix
    python file-splitter.py split -i large_file.txt -t size -v 1048576 -o my_split

    # Merge split parts back
    python file-splitter.py merge -i my_split -o merged_file.txt
"""

import argparse
import glob
from pathlib import Path
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn
from rich.panel import Panel

console = Console()

def do_split(args):
    input_path = Path(args.input)
    if not input_path.exists():
        console.print("[bold red]Error: Input file does not exist[/bold red]")
        return
    if not input_path.is_file():
        console.print("[bold red]Error: Input path is not a file[/bold red]")
        return

    output_prefix = args.output or input_path.stem
    split_type = args.type
    value = args.value

    if value <= 0:
        console.print("[bold red]Error: Value must be positive[/bold red]")
        return

    if split_type == 'size':
        total_size = input_path.stat().st_size
        part_num = 1
        current_size = 0
        part_data = b''
        try:
            with open(input_path, 'rb') as f:
                with Progress(
                    SpinnerColumn(),
                    TextColumn("[progress.description]{task.description}"),
                    BarColumn(),
                    TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
                ) as progress:
                    task = progress.add_task("[cyan]Splitting by size...", total=total_size)
                    while True:
                        chunk = f.read(1024 * 1024)  # 1MB chunks
                        if not chunk:
                            if part_data:
                                write_part(output_prefix, part_num, part_data)
                                part_num += 1
                            break
                        part_data += chunk
                        current_size += len(chunk)
                        progress.update(task, advance=len(chunk))
                        if current_size >= value:
                            write_part(output_prefix, part_num, part_data)
                            part_num += 1
                            part_data = b''
                            current_size = 0
            console.print(Panel(f"[bold green]Successfully split into {part_num - 1} parts by size[/bold green]", title="Success", border_style="green"))
        except Exception as e:
            console.print(f"[bold red]Error during splitting: {e}[/bold red]")

    elif split_type == 'lines':
        # First pass: count total lines
        total_lines = 0
        try:
            with open(input_path, 'r', encoding='utf-8') as f:
                for _ in f:
                    total_lines += 1
        except Exception as e:
            console.print(f"[bold red]Error reading file for line count: {e}[/bold red]")
            return

        if total_lines == 0:
            console.print("[bold yellow]File is empty, nothing to split[/bold yellow]")
            return

        part_num = 1
        current_lines = 0
        part_lines = []
        try:
            with open(input_path, 'r', encoding='utf-8') as f:
                with Progress(
                    SpinnerColumn(),
                    TextColumn("[progress.description]{task.description}"),
                    BarColumn(),
                    TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
                ) as progress:
                    task = progress.add_task("[cyan]Splitting by lines...", total=total_lines)
                    for line in f:
                        part_lines.append(line)
                        current_lines += 1
                        progress.update(task, advance=1)
                        if current_lines >= value:
                            write_part_lines(output_prefix, part_num, part_lines)
                            part_num += 1
                            part_lines = []
                            current_lines = 0
                    if part_lines:
                        write_part_lines(output_prefix, part_num, part_lines)
                        part_num += 1
            console.print(Panel(f"[bold green]Successfully split into {part_num - 1} parts by lines[/bold green]", title="Success", border_style="green"))
        except Exception as e:
            console.print(f"[bold red]Error during splitting: {e}[/bold red]")

def write_part(prefix, num, data):
    filename = f"{prefix}.part{num:03d}"
    with open(filename, 'wb') as f:
        f.write(data)

def write_part_lines(prefix, num, lines):
    filename = f"{prefix}.part{num:03d}"
    with open(filename, 'w', encoding='utf-8') as f:
        f.writelines(lines)

def do_merge(args):
    input_prefix = args.input
    output_file = args.output
    parts = sorted(glob.glob(f"{input_prefix}.part*"))
    if not parts:
        console.print("[bold red]Error: No parts found matching the prefix[/bold red]")
        return

    total_size = sum(Path(p).stat().st_size for p in parts)
    try:
        with open(output_file, 'wb') as out_f:
            with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                BarColumn(),
                TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
            ) as progress:
                task = progress.add_task("[cyan]Merging parts...", total=total_size)
                for part in parts:
                    with open(part, 'rb') as in_f:
                        while True:
                            chunk = in_f.read(1024 * 1024)
                            if not chunk:
                                break
                            out_f.write(chunk)
                            progress.update(task, advance=len(chunk))
        console.print(Panel("[bold green]Merge complete![/bold green]", title="Success", border_style="green"))
    except Exception as e:
        console.print(f"[bold red]Error during merging: {e}[/bold red]")

def main():
    parser = argparse.ArgumentParser(
        description="File Splitter - Split large files into smaller chunks by size or line count",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python file-splitter.py split -i large_file.txt -t size -v 1048576
  python file-splitter.py split -i large_file.txt -t lines -v 1000 -o my_split
  python file-splitter.py merge -i my_split -o merged_file.txt
        """
    )

    subparsers = parser.add_subparsers(dest='command', required=True, help='Available commands')

    split_parser = subparsers.add_parser('split', help='Split a file into smaller parts')
    split_parser.add_argument('-i', '--input', required=True, help='Input file to split')
    split_parser.add_argument('-t', '--type', choices=['size', 'lines'], default='size', help='Split type: size (bytes) or lines (default: size)')
    split_parser.add_argument('-v', '--value', type=int, required=True, help='Value for splitting: size in bytes or number of lines per part')
    split_parser.add_argument('-o', '--output', help='Output prefix for parts (default: input filename without extension)')

    merge_parser = subparsers.add_parser('merge', help='Merge split parts back into a single file')
    merge_parser.add_argument('-i', '--input', required=True, help='Input prefix for parts (e.g., file.part)')
    merge_parser.add_argument('-o', '--output', required=True, help='Output merged file')

    args = parser.parse_args()

    console.print(Panel("[bold cyan]File Splitter[/bold cyan] - Starting operation...", border_style="cyan"))

    if args.command == 'split':
        do_split(args)
    elif args.command == 'merge':
        do_merge(args)

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]Operation interrupted by user[/yellow]")
    except Exception as e:
        console.print(f"[bold red]Unexpected error: {e}[/bold red]")