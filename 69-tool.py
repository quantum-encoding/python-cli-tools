#!/usr/bin/env python3
"""
ASCII Art Generator - Convert text to ASCII art with fonts

This tool converts input text into ASCII art using various fonts, with support for colors,
width control, and exporting to files. It uses pyfiglet for ASCII art generation and rich
for beautiful colored output and user interface elements.

Features:
- Multiple fonts: Choose from available figlet fonts
- Color support: Apply colors to the ASCII art output
- Width control: Limit the width of the generated art
- Export: Save ASCII art to a file
- Progress bars: Visual feedback for operations
- Error handling: Clear messages for invalid inputs

Usage:
    python ascii-art.py [options]

Examples:
    # Generate ASCII art for text with default settings
    python ascii-art.py "Hello World"

    # Use a specific font and color
    python ascii-art.py --font big --color red "Hello World"

    # Read text from file and export to output file
    python ascii-art.py --input input.txt --output art.txt

    # List all available fonts in a table
    python ascii-art.py --list-fonts

    # Control width and use blue color
    python ascii-art.py --width 80 --color blue "Long text here"
"""

import argparse
import sys
from pathlib import Path
from pyfiglet import Figlet, FigletFont
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.table import Table
from rich.panel import Panel
from rich import print as rprint

console = Console()

def list_fonts():
    """List all available figlet fonts in a rich table."""
    try:
        fonts = FigletFont.getFonts()
    except Exception as e:
        console.print(f"[bold red]Error retrieving fonts: {e}[/bold red]")
        return

    if not fonts:
        console.print("[yellow]No fonts available.[/yellow]")
        return

    table = Table(title="Available Figlet Fonts", show_header=True, header_style="bold magenta")
    table.add_column("Font Name", style="cyan", no_wrap=True)
    table.add_column("Index", style="green")

    for idx, font in enumerate(sorted(fonts), 1):
        table.add_row(font, str(idx))

    console.print(table)

def generate_ascii_art(text, font="standard", width=None):
    """Generate ASCII art for the given text using specified font and width."""
    try:
        figlet = Figlet(font=font, width=width)
        art = figlet.renderText(text)
        return art
    except Exception as e:
        raise ValueError(f"Failed to generate ASCII art: {e}")

def apply_color(art, color):
    """Apply rich color style to the ASCII art."""
    if color:
        return f"[{color}]{art}[/{color}]"
    return art

def save_to_file(art, filepath):
    """Save ASCII art to a file."""
    try:
        with open(filepath, 'w') as f:
            f.write(art)
    except Exception as e:
        raise ValueError(f"Failed to save to file: {e}")

def main():
    parser = argparse.ArgumentParser(
        description="Convert text to ASCII art with fonts",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python ascii-art.py "Hello World"
  python ascii-art.py --font big --color red "Hello"
  python ascii-art.py --input input.txt --output art.txt
  python ascii-art.py --list-fonts
  python ascii-art.py --width 80 --color blue "Long text"
        """
    )

    parser.add_argument(
        'text',
        nargs='?',
        help='Text to convert to ASCII art (required if --input not provided)'
    )
    parser.add_argument(
        '--input', '-i',
        type=str,
        help='Input file containing text to convert'
    )
    parser.add_argument(
        '--output', '-o',
        type=str,
        help='Output file to save ASCII art (if not specified, prints to console)'
    )
    parser.add_argument(
        '--font', '-f',
        type=str,
        default='standard',
        help='Font to use for ASCII art (default: standard)'
    )
    parser.add_argument(
        '--color', '-c',
        type=str,
        choices=['red', 'green', 'blue', 'yellow', 'magenta', 'cyan', 'white'],
        help='Color for ASCII art output'
    )
    parser.add_argument(
        '--width', '-w',
        type=int,
        help='Maximum width for ASCII art'
    )
    parser.add_argument(
        '--list-fonts', '-l',
        action='store_true',
        help='List all available fonts and exit'
    )

    args = parser.parse_args()

    if args.list_fonts:
        list_fonts()
        return

    # Determine text source
    if args.input:
        try:
            with open(args.input, 'r') as f:
                text = f.read().strip()
        except FileNotFoundError:
            console.print(f"[bold red]Error: Input file '{args.input}' not found.[/bold red]")
            sys.exit(1)
        except Exception as e:
            console.print(f"[bold red]Error reading input file: {e}[/bold red]")
            sys.exit(1)
    elif args.text:
        text = args.text
    else:
        console.print("[bold red]Error: No text provided. Use --text or --input.[/bold red]")
        sys.exit(1)

    if not text:
        console.print("[bold red]Error: Empty text provided.[/bold red]")
        sys.exit(1)

    # Progress bar for generation
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console
    ) as progress:
        task = progress.add_task("Generating ASCII art...", total=1)

        try:
            art = generate_ascii_art(text, font=args.font, width=args.width)
        except ValueError as e:
            console.print(f"[bold red]{e}[/bold red]")
            sys.exit(1)

        progress.update(task, advance=1, description="ASCII art generated!")

    # Apply color
    colored_art = apply_color(art, args.color)

    if args.output:
        # Progress bar for saving
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console
        ) as progress:
            task = progress.add_task("Saving to file...", total=1)

            try:
                save_to_file(art, args.output)  # Save plain art without colors for file
            except ValueError as e:
                console.print(f"[bold red]{e}[/bold red]")
                sys.exit(1)

            progress.update(task, advance=1, description=f"Saved to {args.output}!")

        console.print(f"[bold green]✓ ASCII art saved to '{args.output}'![/bold green]")
    else:
        # Display in console
        console.print(Panel(colored_art, title="ASCII Art", border_style="bold blue"))

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user.[/yellow]")
    except Exception as e:
        console.print(f"[bold red]Unexpected error: {e}[/bold red]")
        sys.exit(1)