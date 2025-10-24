#!/usr/bin/env python3
"""
JSON Formatter & Minifier - Format, validate, and minify JSON files

This tool allows you to pretty print, minify, or validate JSON data.
It supports reading from files or stdin, writing to files or stdout,
and optional sorting of keys.

Usage:
    python json-formatter.py --action <action> [options]

Actions:
    pretty: Pretty print JSON with indentation
    minify: Minify JSON to compact form
    validate: Check if JSON is valid (no output file needed)

Options:
    --input, -i: Input file (use '-' for stdin)
    --output, -o: Output file (omit for stdout)
    --sort-keys, -s: Sort keys in output (for pretty/minify)

Examples:
    # Pretty print a file with sorted keys
    python json-formatter.py --action pretty --input data.json --output pretty.json --sort-keys

    # Minify JSON and output to stdout
    python json-formatter.py --action minify --input data.json

    # Validate JSON from stdin
    echo '{"key": "value"}' | python json-formatter.py --action validate --input -

    # Pretty print and save to file
    python json-formatter.py --action pretty --input data.json --output formatted.json
"""

import argparse
import json
import sys
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.panel import Panel

console = Console()

def main():
    parser = argparse.ArgumentParser(
        description="Format, validate, and minify JSON files",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Actions:
  pretty   Pretty print JSON with indentation
  minify   Minify JSON to compact form
  validate Check if JSON is valid (no output)

Examples:
  python json-formatter.py --action pretty --input data.json --output pretty.json --sort-keys
  python json-formatter.py --action minify --input data.json
  python json-formatter.py --action validate --input data.json
        """
    )

    parser.add_argument(
        '--action', '-a',
        choices=['pretty', 'minify', 'validate'],
        required=True,
        help='Action to perform on the JSON'
    )
    parser.add_argument(
        '--input', '-i',
        required=True,
        help='Input JSON file (use "-" for stdin)'
    )
    parser.add_argument(
        '--output', '-o',
        help='Output file (omit for stdout)'
    )
    parser.add_argument(
        '--sort-keys', '-s',
        action='store_true',
        help='Sort keys in the output JSON'
    )

    args = parser.parse_args()

    # Read input
    try:
        if args.input == '-':
            data = sys.stdin.read()
        else:
            with open(args.input, 'r', encoding='utf-8') as f:
                data = f.read()
    except FileNotFoundError:
        console.print(f"[bold red]Error: Input file '{args.input}' not found.[/bold red]")
        return
    except Exception as e:
        console.print(f"[bold red]Error reading input: {e}[/bold red]")
        return

    # Process JSON
    with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}")) as progress:
        task = progress.add_task("Processing JSON...", total=None)
        
        try:
            obj = json.loads(data)
            progress.update(task, completed=True)
            console.print("[green]✓ JSON is valid.[/green]")
        except json.JSONDecodeError as e:
            progress.update(task, completed=True)
            console.print(f"[bold red]✗ Invalid JSON: {e}[/bold red]")
            return

    if args.action == 'validate':
        console.print(Panel("[bold green]Validation successful![/bold green]", title="Result", border_style="green"))
        return

    # Generate output
    sort_keys = args.sort_keys
    if args.action == 'pretty':
        output = json.dumps(obj, indent=4, sort_keys=sort_keys)
    elif args.action == 'minify':
        output = json.dumps(obj, separators=(',', ':'), sort_keys=sort_keys)

    # Write output
    try:
        if args.output:
            with open(args.output, 'w', encoding='utf-8') as f:
                f.write(output)
            console.print(f"[green]✓ Output written to '{args.output}'[/green]")
        else:
            console.print(output)
    except Exception as e:
        console.print(f"[bold red]Error writing output: {e}[/bold red]")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user.[/yellow]")
    except Exception as e:
        console.print(f"[bold red]Unexpected error: {e}[/bold red]")