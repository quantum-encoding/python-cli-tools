#!/usr/bin/env python3
"""
Terminal Color Picker - Display color codes and conversions

A CLI tool for exploring colors with RGB, HEX, and HSL conversions,
color previews, palette generation, and export capabilities.

Usage:
    python color-picker.py [OPTIONS]

Examples:
    python color-picker.py --color "#FF5733" --format hex --preview
    python color-picker.py --color "255,87,51" --format rgb --palette 5 --export palette.json
    python color-picker.py --random --preview --palette 10

Options:
    --color, -c     Input color (e.g., "#FF5733" for hex, "255,87,51" for rgb, "12,85,65" for hsl)
    --format, -f    Input format: hex, rgb, hsl (default: auto-detect)
    --preview, -p   Show color preview
    --palette, -l   Generate palette with N colors (default: 0, no palette)
    --export, -e    Export palette to file (JSON format)
    --random, -r    Generate random color
    --help, -h      Show this help message
"""

import argparse
import colorsys
import json
import random
import re
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich import print as rprint

console = Console()

def hex_to_rgb(hex_str):
    """Convert HEX to RGB tuple."""
    hex_str = hex_str.lstrip('#')
    return tuple(int(hex_str[i:i+2], 16) for i in (0, 2, 4))

def rgb_to_hex(r, g, b):
    """Convert RGB to HEX string."""
    return f"#{r:02x}{g:02x}{b:02x}"

def rgb_to_hsl(r, g, b):
    """Convert RGB to HSL tuple."""
    r, g, b = r/255.0, g/255.0, b/255.0
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    return (round(h*360), round(s*100), round(l*100))

def hsl_to_rgb(h, s, l):
    """Convert HSL to RGB tuple."""
    h, s, l = h/360.0, s/100.0, l/100.0
    r, g, b = colorsys.hls_to_rgb(h, l, s)
    return (round(r*255), round(g*255), round(b*255))

def parse_color(color_str, format_type):
    """Parse color string into RGB tuple based on format."""
    try:
        if format_type == 'hex' or (format_type == 'auto' and color_str.startswith('#')):
            return hex_to_rgb(color_str)
        elif format_type == 'rgb' or (format_type == 'auto' and ',' in color_str):
            parts = [int(x.strip()) for x in color_str.split(',')]
            if len(parts) != 3:
                raise ValueError
            return tuple(parts)
        elif format_type == 'hsl':
            parts = [float(x.strip()) for x in color_str.split(',')]
            if len(parts) != 3:
                raise ValueError
            return hsl_to_rgb(*parts)
        else:
            raise ValueError("Invalid format or color string")
    except:
        raise ValueError("Invalid color format")

def generate_random_color():
    """Generate a random RGB color."""
    return (random.randint(0, 255), random.randint(0, 255), random.randint(0, 255))

def generate_palette(base_rgb, size):
    """Generate a palette of colors around the base color."""
    h, s, l = rgb_to_hsl(*base_rgb)
    palette = [base_rgb]
    for i in range(1, size):
        # Vary hue, saturation, and lightness slightly
        new_h = (h + random.randint(-30, 30)) % 360
        new_s = max(0, min(100, s + random.randint(-20, 20)))
        new_l = max(0, min(100, l + random.randint(-20, 20)))
        palette.append(hsl_to_rgb(new_h, new_s, new_l))
    return palette

def show_conversions(rgb):
    """Display color conversions in a table."""
    table = Table(title="Color Conversions")
    table.add_column("Format", style="cyan", no_wrap=True)
    table.add_column("Value", style="green")
    
    table.add_row("RGB", f"{rgb[0]}, {rgb[1]}, {rgb[2]}")
    table.add_row("HEX", rgb_to_hex(*rgb).upper())
    hsl = rgb_to_hsl(*rgb)
    table.add_row("HSL", f"{hsl[0]}, {hsl[1]}, {hsl[2]}")
    
    console.print(table)

def show_preview(rgb):
    """Show color preview."""
    hex_color = rgb_to_hex(*rgb)
    panel = Panel(f"[bold white on {hex_color}]Color Preview[/bold white on {hex_color}]", 
                  title=f"RGB{rgb} / {hex_color.upper()}", border_style="blue")
    console.print(panel)

def show_palette(palette):
    """Display color palette."""
    table = Table(title="Color Palette")
    table.add_column("Index", style="cyan", no_wrap=True)
    table.add_column("RGB", style="green")
    table.add_column("HEX", style="yellow")
    table.add_column("Preview", style="magenta")
    
    for i, rgb in enumerate(palette):
        hex_color = rgb_to_hex(*rgb)
        table.add_row(str(i+1), f"{rgb[0]}, {rgb[1]}, {rgb[2]}", hex_color.upper(), 
                      f"[bold white on {hex_color}]   [/bold white on {hex_color}]")
    
    console.print(table)

def export_palette(palette, filename):
    """Export palette to JSON file."""
    data = [{"rgb": rgb, "hex": rgb_to_hex(*rgb).upper(), "hsl": rgb_to_hsl(*rgb)} for rgb in palette]
    with open(filename, 'w') as f:
        json.dump(data, f, indent=2)
    console.print(f"[bold green]Palette exported to {filename}[/bold green]")

def main():
    parser = argparse.ArgumentParser(
        description="Terminal Color Picker - Display color codes and conversions",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )
    
    parser.add_argument('--color', '-c', help='Input color (format depends on --format)')
    parser.add_argument('--format', '-f', choices=['hex', 'rgb', 'hsl', 'auto'], default='auto',
                        help='Input format (default: auto-detect)')
    parser.add_argument('--preview', '-p', action='store_true', help='Show color preview')
    parser.add_argument('--palette', '-l', type=int, default=0, metavar='N',
                        help='Generate palette with N colors')
    parser.add_argument('--export', '-e', metavar='FILE', help='Export palette to JSON file')
    parser.add_argument('--random', '-r', action='store_true', help='Generate random color')
    
    args = parser.parse_args()
    
    if not args.color and not args.random:
        console.print("[bold red]Error: Must specify --color or --random[/bold red]")
        return
    
    try:
        if args.random:
            rgb = generate_random_color()
            console.print("[bold cyan]Generated random color[/bold cyan]")
        else:
            rgb = parse_color(args.color, args.format)
        
        show_conversions(rgb)
        
        if args.preview:
            show_preview(rgb)
        
        if args.palette > 0:
            with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"), 
                          console=console) as progress:
                task = progress.add_task("Generating palette...", total=args.palette)
                palette = generate_palette(rgb, args.palette)
                progress.update(task, completed=args.palette)
            
            show_palette(palette)
            
            if args.export:
                export_palette(palette, args.export)
        elif args.export:
            console.print("[bold yellow]Warning: Export requires --palette[/bold yellow]")
        
    except ValueError as e:
        console.print(f"[bold red]Error: {e}[/bold red]")
    except Exception as e:
        console.print(f"[bold red]Unexpected error: {e}[/bold red]")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user[/yellow]")
    except Exception as e:
        console.print(f"[bold red]Fatal error: {e}[/bold red]")