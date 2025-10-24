#!/usr/bin/env python3
"""
QR Code Generator - Generate QR codes from text or URLs

This tool generates QR codes from provided text or URLs. Supports custom sizes,
error correction levels, batch processing from files, and multiple output formats.

Features:
- Custom size (version and box size)
- Error correction levels (L, M, Q, H)
- Batch mode for generating multiple QR codes from a text file
- Save in PNG or SVG formats
- Beautiful colored output with progress bars for batch operations

Usage:
    python qr-generator.py [options] input output

Arguments:
    input               Text or URL to encode, or path to input file for batch mode
    -o OUTPUT, --output OUTPUT
                        Output file (for single mode) or directory (for batch mode)
    -f FORMAT, --format FORMAT
                        Output format: PNG or SVG (default: PNG)
    -v VERSION, --version VERSION
                        QR code version (1-40), auto-fit if not specified
    -e ERROR_CORRECTION, --error-correction ERROR_CORRECTION
                        Error correction level: L, M, Q, H (default: M)
    -s BOX_SIZE, --box-size BOX_SIZE
                        Box size in pixels (default: 10)
    -b BORDER, --border BORDER
                        Border size (default: 4)
    --batch             Enable batch mode: input is a file with one item per line

Examples:
    # Generate a single QR code for a URL
    python qr-generator.py "https://www.example.com" -o example.png

    # Generate a QR code with custom size and high error correction
    python qr-generator.py "Hello World" -o hello.png -v 10 -e H -s 15

    # Batch generate QR codes from a file to a directory in SVG format
    python qr-generator.py --batch urls.txt -o ./qrcodes -f SVG -e Q

    # Show help
    python qr-generator.py --help
"""

import argparse
import os
import qrcode
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn
from rich.panel import Panel

console = Console()

# Error correction levels mapping
EC_LEVELS = {
    'L': qrcode.constants.ERROR_CORRECT_L,
    'M': qrcode.constants.ERROR_CORRECT_M,
    'Q': qrcode.constants.ERROR_CORRECT_Q,
    'H': qrcode.constants.ERROR_CORRECT_H
}

def save_qr(data, output_path, format='PNG', **kwargs):
    """Generate and save a QR code to file."""
    qr = qrcode.QRCode(**kwargs)
    qr.add_data(data)
    qr.make(fit=True)
    
    if format.upper() == 'PNG':
        img = qr.make_image()
        img.save(output_path)
    elif format.upper() == 'SVG':
        from qrcode.image.svg import SvgImage
        img = qr.make_image(image_factory=SvgImage)
        with open(output_path, 'w') as f:
            f.write(img.to_string(encoding='unicode'))
    else:
        raise ValueError(f"Unsupported format: {format}")

def main():
    parser = argparse.ArgumentParser(
        description="Generate QR codes from text or URLs",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python qr-generator.py "https://www.example.com" -o example.png
  python qr-generator.py --batch urls.txt -o ./qrcodes -f SVG -e Q
        """
    )
    
    parser.add_argument('input', help='Text or URL to encode, or path to input file for batch mode')
    parser.add_argument('-o', '--output', required=True, help='Output file (single) or directory (batch)')
    parser.add_argument('-f', '--format', choices=['PNG', 'SVG'], default='PNG', help='Output format (default: PNG)')
    parser.add_argument('-v', '--version', type=int, choices=range(1, 41), help='QR code version (1-40), auto-fit if not specified')
    parser.add_argument('-e', '--error-correction', choices=['L', 'M', 'Q', 'H'], default='M', help='Error correction level (default: M)')
    parser.add_argument('-s', '--box-size', type=int, default=10, help='Box size in pixels (default: 10)')
    parser.add_argument('-b', '--border', type=int, default=4, help='Border size (default: 4)')
    parser.add_argument('--batch', action='store_true', help='Batch mode: input is a file with one item per line')
    
    args = parser.parse_args()
    
    # Validate arguments
    ec_level = EC_LEVELS[args.error_correction]
    qr_params = {
        'version': args.version,
        'error_correction': ec_level,
        'box_size': args.box_size,
        'border': args.border
    }
    
    if args.batch:
        if not os.path.isfile(args.input):
            console.print(f"[bold red]Error: Input file '{args.input}' does not exist[/bold red]")
            return
        if not os.path.isdir(args.output):
            console.print(f"[bold red]Error: For batch mode, output '{args.output}' must be a directory[/bold red]")
            return
        
        # Read input file
        with open(args.input, 'r') as f:
            lines = [line.strip() for line in f if line.strip()]
        
        if not lines:
            console.print("[yellow]Warning: Input file is empty, no QR codes generated[/yellow]")
            return
        
        total = len(lines)
        console.print(Panel(f"Generating {total} QR codes in batch mode", title="Batch Generation", border_style="blue"))
        
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TextColumn("[progress.percentage]{task.percentage:>3.0f}%")
        ) as progress:
            task = progress.add_task("Generating QR codes...", total=total)
            generated = 0
            for i, data in enumerate(lines):
                output_file = os.path.join(args.output, f"qr_{i+1}.{args.format.lower()}")
                try:
                    save_qr(data, output_file, args.format, **qr_params)
                    generated += 1
                except Exception as e:
                    console.print(f"[red]Failed to generate QR for '{data}': {e}[/red]")
                progress.update(task, advance=1)
        
        console.print(f"[bold green]✓ Successfully generated {generated} QR codes in '{args.output}'[/bold green]")
    else:
        # Single mode
        data = args.input
        if not data:
            console.print("[bold red]Error: Input text cannot be empty[/bold red]")
            return
        
        # Ensure output has correct extension if not present
        if not args.output.lower().endswith(f".{args.format.lower()}"):
            args.output += f".{args.format.lower()}"
        
        try:
            save_qr(data, args.output, args.format, **qr_params)
            console.print(f"[bold green]✓ QR code saved to '{args.output}'[/bold green]")
        except Exception as e:
            console.print(f"[bold red]Error generating QR code: {e}[/bold red]")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user[/yellow]")
    except Exception as e:
        console.print(f"[bold red]Unexpected error: {e}[/bold red]")