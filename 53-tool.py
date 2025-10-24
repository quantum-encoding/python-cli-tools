#!/usr/bin/env python3
"""
QR Code Reader - Decode QR codes from image files

This tool decodes QR codes from single image files or batches of images in a directory.
It supports exporting decoded data to JSON or CSV formats, with built-in validation
to check if the decoded content is a valid URL, email, or text.

Usage:
    python qr-reader.py -i <input> [options]

Examples:
    # Decode a single image
    python qr-reader.py -i image.png

    # Batch decode all images in a directory
    python qr-reader.py -i /path/to/images/

    # Export results to JSON
    python qr-reader.py -i image.png -o results.json

    # Export to CSV with verbose output
    python qr-reader.py -i /path/to/images/ -o results.csv -v

    # Validate decoded data
    python qr-reader.py -i image.png --validate

Features:
- Batch decoding from directories
- Multiple export formats (JSON, CSV)
- Data validation (URL, email, text)
- Rich console output with colors, tables, and progress bars
- Comprehensive error handling
"""

import argparse
import json
import csv
import os
import re
from pathlib import Path
from pyzbar.pyzbar import decode
from PIL import Image
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn
from rich.table import Table
from rich.panel import Panel
from rich import print as rprint

console = Console()

def validate_data(data):
    """Validate decoded QR data."""
    data_str = data.decode('utf-8') if isinstance(data, bytes) else str(data)
    
    # Check if it's a URL
    url_pattern = re.compile(r'^https?://')
    if url_pattern.match(data_str):
        return "URL", data_str
    
    # Check if it's an email
    email_pattern = re.compile(r'^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$')
    if email_pattern.match(data_str):
        return "Email", data_str
    
    # Default to text
    return "Text", data_str

def decode_qr_from_image(image_path):
    """Decode QR codes from a single image."""
    try:
        image = Image.open(image_path)
        decoded_objects = decode(image)
        results = []
        for obj in decoded_objects:
            data_type, data = validate_data(obj.data)
            results.append({
                'filename': os.path.basename(image_path),
                'data': data,
                'type': data_type,
                'format': obj.type
            })
        return results
    except Exception as e:
        console.print(f"[bold red]Error decoding {image_path}: {e}[/bold red]")
        return []

def get_image_files(input_path):
    """Get list of image files from input path."""
    path = Path(input_path)
    if path.is_file():
        return [path]
    elif path.is_dir():
        return list(path.glob('*.png')) + list(path.glob('*.jpg')) + list(path.glob('*.jpeg')) + list(path.glob('*.bmp'))
    else:
        raise ValueError(f"Input path {input_path} is not a valid file or directory")

def export_results(results, output_path, format_type):
    """Export results to file."""
    if format_type.lower() == 'json':
        with open(output_path, 'w') as f:
            json.dump(results, f, indent=2)
    elif format_type.lower() == 'csv':
        if results:
            keys = results[0].keys()
            with open(output_path, 'w', newline='') as f:
                writer = csv.DictWriter(f, fieldnames=keys)
                writer.writeheader()
                writer.writerows(results)

def main():
    parser = argparse.ArgumentParser(
        description="Decode QR codes from image files",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python qr-reader.py -i image.png
  python qr-reader.py -i /path/to/images/ -o results.json
  python qr-reader.py -i image.png --validate -v
        """
    )
    
    parser.add_argument('-i', '--input', required=True, help='Input image file or directory containing images')
    parser.add_argument('-o', '--output', help='Output file for exported data (JSON or CSV)')
    parser.add_argument('-f', '--format', choices=['json', 'csv'], default='json', help='Export format (default: json)')
    parser.add_argument('-v', '--verbose', action='store_true', help='Enable verbose output')
    parser.add_argument('--validate', action='store_true', help='Validate decoded data (URL, email, text)')

    args = parser.parse_args()

    console.print(Panel("[bold cyan]QR Code Reader[/bold cyan]", title="Starting", border_style="blue"))

    try:
        image_files = get_image_files(args.input)
        if not image_files:
            console.print("[bold yellow]No image files found in the specified path.[/bold yellow]")
            return

        all_results = []
        
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
        ) as progress:
            task = progress.add_task(f"[cyan]Decoding {len(image_files)} images...", total=len(image_files))
            
            for img_file in image_files:
                results = decode_qr_from_image(str(img_file))
                all_results.extend(results)
                if args.verbose and results:
                    for res in results:
                        console.print(f"[green]Decoded from {res['filename']}: {res['data']} ({res['type']})[/green]")
                progress.update(task, advance=1)

        if not all_results:
            console.print("[bold yellow]No QR codes found in any images.[/bold yellow]")
            return

        # Display results in a table
        table = Table(title="Decoded QR Codes")
        table.add_column("Filename", style="cyan", no_wrap=True)
        table.add_column("Data", style="green")
        table.add_column("Type", style="magenta")
        table.add_column("Format", style="yellow")
        
        for res in all_results:
            table.add_row(res['filename'], res['data'], res['type'], res['format'])
        
        console.print(table)
        
        # Export if specified
        if args.output:
            export_results(all_results, args.output, args.format)
            console.print(f"[bold green]Results exported to {args.output}[/bold green]")

        console.print(f"[bold green]✓ Successfully decoded {len(all_results)} QR codes![/bold green]")

    except Exception as e:
        console.print(f"[bold red]Error: {e}[/bold red]")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user[/yellow]")
    except Exception as e:
        console.print(f"[bold red]Unexpected error: {e}[/bold red]")