#!/usr/bin/env python3
"""
Image Format Converter - Convert images between formats (PNG, JPG, WebP)

This tool allows batch conversion of images with quality settings, metadata preservation,
and a preview of files to be processed. It supports PNG, JPG, and WebP formats.

Usage:
    python image-converter.py [options]

Examples:
    # Convert single file with default settings
    python image-converter.py --input image.png --output converted.jpg --format jpg

    # Batch convert all images in a directory to WebP with quality 90
    python image-converter.py --input /path/to/images --output /output/dir --format webp --quality 90

    # Preview conversion without processing (shows table of files)
    python image-converter.py --input /path/to/images --preview
"""

import argparse
import os
import sys
from PIL import Image
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn
from rich.table import Table
from rich.panel import Panel

console = Console()

def get_image_files(path):
    """Get list of image files from path (file or directory)."""
    supported_exts = ('.png', '.jpg', '.jpeg', '.webp')
    if os.path.isfile(path):
        if path.lower().endswith(supported_exts):
            return [os.path.abspath(path)]
        else:
            return []
    elif os.path.isdir(path):
        files = []
        for root, dirs, files_ in os.walk(path):
            for f in files_:
                if f.lower().endswith(supported_exts):
                    files.append(os.path.join(root, f))
        return files
    else:
        raise ValueError(f"Invalid input path: {path}")

def main():
    parser = argparse.ArgumentParser(
        description="Convert images between formats (PNG, JPG, WebP)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
    python image-converter.py --input image.png --output converted.jpg --format jpg
    python image-converter.py --input /path/to/images --output /output --format webp --quality 90
    python image-converter.py --input /path/to/images --preview
        """
    )

    parser.add_argument('--input', '-i', required=True, help='Input file or directory containing images')
    parser.add_argument('--output', '-o', help='Output file or directory (default: current directory)')
    parser.add_argument('--format', '-f', choices=['png', 'jpg', 'webp'], default='png', help='Output format (default: png)')
    parser.add_argument('--quality', '-q', type=int, default=85, help='Quality for JPG/WebP (0-100, default: 85)')
    parser.add_argument('--preview', '-p', action='store_true', help='Preview conversion (show table without processing)')

    args = parser.parse_args()

    try:
        # Validate quality
        if not (0 <= args.quality <= 100):
            raise ValueError("Quality must be between 0 and 100")

        # Get input files
        input_files = get_image_files(args.input)
        if not input_files:
            console.print("[red]No supported image files found in input path.[/red]")
            return

        # Determine output handling
        if len(input_files) == 1 and args.output and not os.path.isdir(args.output):
            # Single file to specific output file
            output_dir = os.path.dirname(args.output) or '.'
            os.makedirs(output_dir, exist_ok=True)
            output_files = [os.path.abspath(args.output)]
        else:
            # Batch or directory output
            output_dir = args.output if args.output else '.'
            os.makedirs(output_dir, exist_ok=True)
            output_files = []
            for f in input_files:
                base = os.path.basename(f)
                name, _ = os.path.splitext(base)
                out_name = f"{name}.{args.format}"
                output_files.append(os.path.join(output_dir, out_name))

        # Create preview table
        table = Table(title="Image Conversion Preview")
        table.add_column("Input File", style="cyan", no_wrap=True)
        table.add_column("Output File", style="green", no_wrap=True)
        table.add_column("Input Format", style="yellow")
        table.add_column("Output Format", style="magenta")
        table.add_column("Quality", style="blue")

        for inp, out in zip(input_files, output_files):
            try:
                with Image.open(inp) as img:
                    in_format = img.format or 'Unknown'
                    quality_str = str(args.quality) if args.format in ['jpg', 'webp'] else 'N/A'
                    table.add_row(inp, out, in_format, args.format.upper(), quality_str)
            except Exception as e:
                table.add_row(inp, out, 'Error', args.format.upper(), 'N/A')
                console.print(f"[red]Warning: Could not read {inp} - {e}[/red]")

        console.print(table)

        if args.preview:
            console.print("[bold cyan]Preview mode: No files converted.[/bold cyan]")
            return

        # Proceed with conversion
        console.print(Panel("Starting conversion...", title="Progress", border_style="green"))

        with Progress(SpinnerColumn(), BarColumn(), TextColumn("[progress.percentage]{task.percentage:>3.0f}%")) as progress:
            task = progress.add_task("Converting images...", total=len(input_files))
            success_count = 0
            error_count = 0

            for inp, out in zip(input_files, output_files):
                try:
                    with Image.open(inp) as img:
                        # Preserve metadata
                        exif = img.info.get('exif')
                        save_kwargs = {}
                        if args.format == 'jpg':
                            save_kwargs = {'format': 'JPEG', 'quality': args.quality, 'exif': exif}
                        elif args.format == 'webp':
                            save_kwargs = {'format': 'WEBP', 'quality': args.quality, 'exif': exif}
                        elif args.format == 'png':
                            save_kwargs = {'format': 'PNG', 'exif': exif}
                        img.save(out, **save_kwargs)
                    success_count += 1
                except Exception as e:
                    console.print(f"[red]Error converting {inp}: {e}[/red]")
                    error_count += 1
                progress.update(task, advance=1)

        # Summary
        summary_table = Table(title="Conversion Summary")
        summary_table.add_column("Total Files", style="cyan")
        summary_table.add_column("Successful", style="green")
        summary_table.add_column("Errors", style="red")
        summary_table.add_row(str(len(input_files)), str(success_count), str(error_count))
        console.print(summary_table)

        if error_count == 0:
            console.print("[bold green]✓ All conversions completed successfully![/bold green]")
        else:
            console.print(f"[bold yellow]⚠ Conversion completed with {error_count} errors.[/bold yellow]")

    except Exception as e:
        console.print(f"[bold red]Error: {e}[/bold red]")
        sys.exit(1)

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user[/yellow]")
    except Exception as e:
        console.print(f"[bold red]Unexpected error: {e}[/bold red]")
        sys.exit(1)