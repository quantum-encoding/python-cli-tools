#!/usr/bin/env python3
"""
Advanced Grep Tool - Search text in files with regex and context

This tool allows you to search for text patterns in files using regular expressions,
with options for context lines, recursive searching, and colored output using the rich library.

Examples:
    # Search for 'hello' in current directory recursively
    python grep-tool.py hello

    # Search case insensitive with 2 lines context
    python grep-tool.py -i -C 2 hello .

    # Search in Python files only, recursive
    python grep-tool.py --include '*.py' -r pattern /path/to/dir

    # Show help
    python grep-tool.py --help
"""

import argparse
import re
import os
from fnmatch import fnmatch
from rich.console import Console
from rich.text import Text
from rich.progress import Progress, BarColumn, TextColumn

console = Console()


def collect_files(path, recursive, includes):
    files = []
    if os.path.isfile(path):
        files.append(path)
    elif os.path.isdir(path):
        if recursive:
            for root, dirs, filenames in os.walk(path):
                for filename in filenames:
                    if not includes or any(fnmatch(filename, pat) for pat in includes):
                        files.append(os.path.join(root, filename))
        else:
            for filename in os.listdir(path):
                filepath = os.path.join(path, filename)
                if os.path.isfile(filepath) and (not includes or any(fnmatch(filename, pat) for pat in includes)):
                    files.append(filepath)
    return files


def process_file(file, pattern, before_context, after_context, flags, console):
    try:
        with open(file, 'r', encoding='utf-8', errors='ignore') as f:
            lines = f.readlines()
    except Exception as e:
        console.print(f"[bold red]Error reading {file}: {e}[/bold red]")
        return

    first = True
    for i, line in enumerate(lines, 1):
        matches = list(re.finditer(pattern, line, flags))
        if matches:
            if first:
                console.print(f"\n[bold cyan]{file}[/bold cyan]")
                first = False
            start_line = max(1, i - before_context)
            end_line = min(len(lines), i + after_context)
            for j in range(start_line - 1, end_line):
                line_text = lines[j].rstrip()
                display_line = f"{j+1:>4}: {line_text}"
                if j + 1 == i:
                    text = Text(display_line)
                    for match in matches:
                        text.stylize("bold red", 6 + match.start(), 6 + match.end())
                    console.print(text)
                else:
                    console.print(display_line)
            console.print()


def main():
    parser = argparse.ArgumentParser(
        description="Search text in files with regex and context",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
    python grep-tool.py hello
    python grep-tool.py -i -C 2 hello .
    python grep-tool.py --include '*.py' -r pattern /path/to/dir
        """
    )
    parser.add_argument('pattern', help='Regex pattern to search for')
    parser.add_argument('path', nargs='?', default='.', help='Path to search in (default: current directory)')
    parser.add_argument('-r', '--recursive', action='store_true', help='Search recursively in subdirectories')
    parser.add_argument('-A', '--after-context', type=int, default=0, help='Number of lines to show after each match')
    parser.add_argument('-B', '--before-context', type=int, default=0, help='Number of lines to show before each match')
    parser.add_argument('-C', '--context', type=int, default=0, help='Number of lines to show around each match (sets both -A and -B)')
    parser.add_argument('-i', '--ignore-case', action='store_true', help='Perform case-insensitive matching')
    parser.add_argument('--include', action='append', help='File patterns to include (e.g., *.py); can be used multiple times')

    args = parser.parse_args()

    if args.context > 0:
        args.before_context = args.after_context = args.context

    flags = re.IGNORECASE if args.ignore_case else 0
    try:
        compiled_pattern = re.compile(args.pattern, flags)
    except re.error as e:
        console.print(f"[bold red]Invalid regex pattern: {e}[/bold red]")
        return

    if not os.path.exists(args.path):
        console.print(f"[bold red]Path does not exist: {args.path}[/bold red]")
        return

    files = collect_files(args.path, args.recursive, args.include)
    if not files:
        console.print("[yellow]No files to search.[/yellow]")
        return

    console.print("[bold green]Starting search...[/bold green]")
    with Progress(
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
    ) as progress:
        task = progress.add_task("Searching files...", total=len(files))
        for file in files:
            process_file(file, compiled_pattern, args.before_context, args.after_context, flags, console)
            progress.update(task, advance=1)

    console.print("[bold green]Search complete![/bold green]")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user[/yellow]")
    except Exception as e:
        console.print(f"[bold red]Unexpected error: {e}[/bold red]")