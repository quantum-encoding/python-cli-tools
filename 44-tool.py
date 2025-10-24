#!/usr/bin/env python3
"""
Batch Image Resizer - Resize images in bulk with quality control

This tool resizes images in a directory (and optionally subdirectories) while maintaining aspect ratio.
It supports multiple input formats (JPEG, PNG, BMP, GIF, TIFF) and allows output in various formats.
Quality control is available for lossy formats like JPEG.

Usage:
    python image-resizer.py --input /path/to/input --output /path/to/output --width 800

Examples:
    # Resize all images in input_dir to max width 800px, maintaining aspect ratio, save to output_dir
    python image-resizer.py -i /path/to/input -o /path/to/output -w 800

    # Resize to max height 600px, with JPEG quality 90, overwrite existing files
    python image-resizer.py -i /path/to/input -o /path/to/output -h 600 -q 90 --overwrite

    # Resize recursively in subdirectories, output as PNG
    python image-resizer.py -i /path/to/input -o /path/to/output -w 1024 -f png -r

    # Dry run to see what would be processed
    python image-resizer.py -i /path/to/input -o /path/to/output -w 800 --dry-run
"""

import argparse
import os
from pathlib import Path
from PIL import Image
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn, TaskID
from rich.table import Table
from rich.panel import Panel
from rich import print as rprint

console = Console()

SUPPORTED_FORMATS = {'.jpg', '.jpeg', '.png', '.bmp', '.gif', '.tiff', '.tif'}

def resize_image(input_path: Path, output_path: Path, max_width: int = None, max_height: int = None, quality: int = 95, output_format: str = None):
    """Resize a single image, maintaining aspect ratio."""
    try:
        with Image.open(input_path) as img:
            # Get original size
            orig_width, orig_height = img.size

            # Determine new size
            if max_width and max_height:
                # Fit into both dimensions
                ratio = min(max_width / orig_width, max_height / orig_height)
            elif max_width:
                ratio = max_width / orig_width
            elif max_height:
                ratio = max_height / orig_height
            else:
                raise ValueError("Must specify max_width or max_height")

            new_width = int(orig_width * ratio)
            new_height = int(orig_height * ratio)

            # Resize if needed
            if new_width < orig_width or new_height < orig_height:
                img = img.resize((new_width, new_height), Image.LANCZOS)

            # Determine output format
            if output_format is None:
                output_format = img.format.lower()
            else:
                output_format = output_format.lower()

            # Save
            output_path.parent.mkdir(parents=True, exist_ok=True)
            if output_format in ['jpeg', 'jpg']:
                img.save(output_path, output_format.upper(), quality=quality)
            else:
                img.save(output_path, output_format.upper())

            return True, f"Resized {orig_width}x{orig_height} -> {new_width}x{new_height}"
    except Exception as e:
        return False, str(e)

def find_images(directory: Path, recursive: bool = False):
    """Find all supported image files in the directory."""
    if recursive:
        return [f for f in directory.rglob('*') if f.is_file() and f.suffix.lower() in SUPPORTED_FORMATS]
    else:
        return [f for f in directory.iterdir() if f.is_file() and f.suffix.lower() in SUPPORTED_FORMATS]

def main():
    parser = argparse.ArgumentParser(
        description="Resize images in bulk with quality control",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python image-resizer.py -i input_dir -o output_dir -w 800
  python image-resizer.py -i input_dir -o output_dir -h 600 -q 90 --overwrite
  python image-resizer.py -i input_dir -o output_dir -w 1024 -f png -r
        """
    )

    parser.add_argument('-i', '--input', required=True, type=Path, help='Input directory containing images')
    parser.add_argument('-o', '--output', required=True, type=Path, help='Output directory for resized images')
    parser.add_argument('-w', '--width', type=int, help='Maximum width (maintains aspect ratio)')
    parser.add_argument('-h', '--height', type=int, help='Maximum height (maintains aspect ratio)')
    parser.add_argument('-q', '--quality', type=int, default=95, choices=range(1, 101), metavar='[1-100]', help='JPEG quality (1-100, default 95)')
    parser.add_argument('-f', '--format', choices=['jpeg', 'png', 'bmp', 'tiff'], help='Output format (default: same as input)')
    parser.add_argument('-r', '--recursive', action='store_true', help='Process subdirectories recursively')
    parser.add_argument('--overwrite', action='store_true', help='Overwrite existing output files')
    parser.add_argument('--dry-run', action='store_true', help='Show what would be processed without resizing')

    args = parser.parse_args()

    # Validate arguments
    if not args.width and not args.height:
        console.print("[bold red]Error: Must specify --width or --height[/bold red]")
        return

    if not args.input.is_dir():
        console.print(f"[bold red]Error: Input directory '{args.input}' does not exist[/bold red]")
        return

    if args.output.exists() and not args.output.is_dir():
        console.print(f"[bold red]Error: Output path '{args.output}' is not a directory[/bold red]")
        return

    # Find images
    images = find_images(args.input, args.recursive)
    if not images:
        console.print("[yellow]No supported images found in input directory[/yellow]")
        return

    # Filter out existing files if not overwriting
    if not args.overwrite:
        images = [img for img in images if not (args.output / img.relative_to(args.input)).exists()]

    if not images:
        console.print("[yellow]No images to process (all exist in output, use --overwrite to replace)[/yellow]")
        return

    # Dry run
    if args.dry_run:
        table = Table(title="Images to be processed")
        table.add_column("Input Path", style="cyan")
        table.add_column("Output Path", style="green")
        for img in images:
            rel_path = img.relative_to(args.input)
            out_path = args.output / rel_path
            table.add_row(str(img), str(out_path))
        console.print(table)
        console.print(f"[bold cyan]Total: {len(images)} images[/bold cyan]")
        return

    # Create output directory
    args.output.mkdir(parents=True, exist_ok=True)

    # Progress bar
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
        TextColumn("({task.completed}/{task.total})"),
    ) as progress:
        task = progress.add_task("Resizing images...", total=len(images))

        results = []
        for img_path in images:
            rel_path = img_path.relative_to(args.input)
            out_path = args.output / rel_path

            # Change extension if format specified
            if args.format:
                out_path = out_path.with_suffix(f'.{args.format}')

            success, message = resize_image(img_path, out_path, args.width, args.height, args.quality, args.format)
            results.append((str(rel_path), success, message))
            progress.update(task, advance=1)

    # Summary
    successful = sum(1 for _, success, _ in results if success)
    failed = len(results) - successful

    console.print(Panel(f"[bold green]Processed {len(results)} images[/bold green]\n[green]Successful: {successful}[/green]\n[red]Failed: {failed}[/red]",
                        title="Summary", border_style="cyan"))

    if failed > 0:
        console.print("[bold red]Failed images:[/bold red]")
        for path, success, message in results:
            if not success:
                console.print(f"  {path}: {message}")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user[/yellow]")
    except Exception as e:
        console.print(f"[bold red]Error: {e}[/bold red]")