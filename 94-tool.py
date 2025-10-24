#!/usr/bin/env python3
"""
Secret Key Generator - Generate secure secret keys for apps

This tool generates cryptographically secure random keys in hexadecimal or Base64 format.
Supports various lengths (in bytes), bulk generation with progress bars, and clipboard copying.

Features:
- Secure key generation using Python's secrets module
- Hexadecimal and Base64 encoding options
- Customizable key lengths (in bytes)
- Bulk generation with visual progress
- Clipboard integration for single keys
- File output for bulk keys
- Beautiful colored output using Rich library

Usage:
    python secret-generator.py [options]

Examples:
    # Generate a single 32-byte hex key and copy to clipboard
    python secret-generator.py -l 32 -f hex -c

    # Generate 10 Base64 keys and save to file
    python secret-generator.py -n 10 -f base64 -o keys.txt

    # Bulk generate 100 hex keys with progress bar
    python secret-generator.py -n 100 -f hex

    # Get help
    python secret-generator.py --help
"""

import argparse
import secrets
import base64
import sys
from pathlib import Path

try:
    import pyperclip
    CLIPBOARD_AVAILABLE = True
except ImportError:
    CLIPBOARD_AVAILABLE = False

from rich.console import Console
from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn
from rich.table import Table
from rich.panel import Panel
from rich import print as rprint

console = Console()

def generate_key(length: int, format_: str) -> str:
    """Generate a single secure random key."""
    if format_ == 'hex':
        # Generate length bytes, return as hex (2 chars per byte)
        return secrets.token_hex(length)
    elif format_ == 'base64':
        # Generate length bytes, encode as URL-safe Base64
        return base64.urlsafe_b64encode(secrets.token_bytes(length)).decode()
    else:
        raise ValueError(f"Unsupported format: {format_}. Use 'hex' or 'base64'.")

def generate_bulk_keys(number: int, length: int, format_: str) -> list:
    """Generate multiple keys with progress bar."""
    keys = []
    with Progress(
        SpinnerColumn(),
        BarColumn(),
        TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
        TextColumn("• Generating keys..."),
        console=console,
        transient=True
    ) as progress:
        task = progress.add_task("Generating", total=number)
        for _ in range(number):
            keys.append(generate_key(length, format_))
            progress.update(task, advance=1)
    return keys

def save_keys_to_file(keys: list, filepath: str):
    """Save keys to a file."""
    try:
        with open(filepath, 'w') as f:
            for key in keys:
                f.write(key + '\n')
        console.print(f"[bold green]✓ Keys saved to {filepath}[/bold green]")
    except Exception as e:
        console.print(f"[bold red]Error saving to file: {e}[/bold red]")
        sys.exit(1)

def display_keys(keys: list, format_: str):
    """Display keys in a beautiful table."""
    table = Table(title=f"Generated {format_.upper()} Keys", show_header=True, header_style="bold magenta")
    table.add_column("Index", style="cyan", justify="right")
    table.add_column("Key", style="green", overflow="fold")
    
    for i, key in enumerate(keys, 1):
        table.add_row(str(i), key)
    
    console.print(table)

def copy_to_clipboard(key: str):
    """Copy key to clipboard if available."""
    if CLIPBOARD_AVAILABLE:
        try:
            pyperclip.copy(key)
            console.print("[bold blue]✓ Key copied to clipboard![/bold blue]")
        except Exception as e:
            console.print(f"[yellow]Warning: Could not copy to clipboard: {e}[/yellow]")
    else:
        console.print("[yellow]Clipboard not available (install pyperclip for clipboard support)[/yellow]")

def main():
    parser = argparse.ArgumentParser(
        description="Generate secure secret keys for apps",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python secret-generator.py -l 32 -f hex -c
  python secret-generator.py -n 10 -f base64 -o keys.txt
        """
    )
    
    parser.add_argument(
        '-l', '--length',
        type=int,
        default=32,
        help='Key length in bytes (default: 32)'
    )
    parser.add_argument(
        '-f', '--format',
        choices=['hex', 'base64'],
        default='hex',
        help='Output format (default: hex)'
    )
    parser.add_argument(
        '-n', '--number',
        type=int,
        default=1,
        help='Number of keys to generate (default: 1)'
    )
    parser.add_argument(
        '-o', '--output',
        type=str,
        help='Output file for bulk keys (required if number > 1)'
    )
    parser.add_argument(
        '-c', '--clipboard',
        action='store_true',
        help='Copy single key to clipboard'
    )
    
    args = parser.parse_args()
    
    # Validation
    if args.length <= 0:
        console.print("[bold red]Error: Length must be positive[/bold red]")
        sys.exit(1)
    
    if args.number <= 0:
        console.print("[bold red]Error: Number must be positive[/bold red]")
        sys.exit(1)
    
    if args.number > 1 and args.clipboard:
        console.print("[bold red]Error: Clipboard option only available for single key generation[/bold red]")
        sys.exit(1)
    
    if args.number > 1 and not args.output:
        console.print("[bold red]Error: Output file required for bulk generation[/bold red]")
        sys.exit(1)
    
    if args.clipboard and not CLIPBOARD_AVAILABLE:
        console.print("[yellow]Warning: Clipboard not available[/yellow]")
    
    console.print(Panel(f"Generating {args.number} {args.format.upper()} key(s) of {args.length} bytes each", 
                       title="Secret Key Generator", border_style="cyan"))
    
    if args.number == 1:
        # Single key
        key = generate_key(args.length, args.format)
        console.print(f"[bold green]Generated Key:[/bold green] {key}")
        if args.clipboard:
            copy_to_clipboard(key)
    else:
        # Bulk keys
        keys = generate_bulk_keys(args.number, args.length, args.format)
        display_keys(keys, args.format)
        if args.output:
            save_keys_to_file(keys, args.output)
    
    console.print("[bold green]✓ Operation complete![/bold green]")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user[/yellow]")
    except Exception as e:
        console.print(f"[bold red]Error: {e}[/bold red]")
        sys.exit(1)