#!/usr/bin/env python3
"""
Thumbnail Generator - Generate thumbnails from images

This tool generates thumbnails from single images or batches of images using Pillow.
Supports custom sizes, various crop modes, and flexible naming patterns.
All operations are displayed with beautiful colored output using Rich.

Features:
- Custom thumbnail sizes (e.g., 200x200)
- Crop modes: fit (resize to fit), fill (crop to fill), center (center crop)
- Batch processing from directories (recursive optional)
- Custom naming patterns with placeholders {name}, {ext}, etc.
- Progress bars for long operations
- Error handling with clear messages

Usage:
    python thumbnail-generator.py [options]

Examples:
    # Generate thumbnail for a single image
    python thumbnail-generator.py -i input.jpg -o thumb.jpg -s 200x200 -c fill

    # Batch process all images in a directory
    python thumbnail-generator.py -i images/ -o thumbs/ -s 150x150 -c fit --recursive

    # Use custom naming pattern
    python thumbnail-generator.py -i images/ -o thumbs/ -s 100x100 --pattern '{name}_thumb.{ext}'

    # Show help
    python thumbnail-generator.py --help
"""

import argparse
import pathlib
import sys
from pathlib import Path
from typing import List, Optional

from PIL import Image
from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn
from rich.table import Table
from rich import print as rprint

console = Console()

def resize_image(image: Image.Image, size: tuple[int, int], crop_mode: str) -> Image.Image:
    """Resize and crop an image based on the specified mode."""
    width, height = size

    if crop_mode == 'fit':
        # Resize to fit within size, maintaining aspect ratio
        image.thumbnail((width, height), Image.LANCZOS)
    elif crop_mode == 'fill':
        # Resize to fill size, cropping if necessary
        image_ratio = image.width / image.height
        target_ratio = width / height

        if image_ratio > target_ratio:
            # Image is wider, crop width
            new_width = int(image.height * target_ratio)
            left = (image.width - new_width) // 2
            image = image.crop((left, 0, left + new_width, image.height))
        elif image_ratio < target_ratio:
            # Image is taller, crop height
            new_height = int(image.width / target_ratio)
            top = (image.height - new_height) // 2
            image = image.crop((0, top, image.width, top + new_height))

        image = image.resize((width, height), Image.LANCZOS)
    elif crop_mode == 'center':
        # Center crop to square, then resize
        min_side = min(image.width, image.height)
        left = (image.width - min_side) // 2
        top = (image.height - min_side) // 2
        image = image.crop((left, top, left + min_side, top + min_side))
        image = image.resize((width, height), Image.LANCZOS)
    else:
        raise ValueError(f"Unknown crop mode: {crop_mode}")

    return image

def generate_thumbnail(input_path: Path, output_path: Path, size: tuple[int, int], crop_mode: str) -> bool:
    """Generate a thumbnail for a single image."""
    try:
        with Image.open(input_path) as img:
            resized = resize_image(img, size, crop_mode)
            resized.save(output_path)
        return True
    except Exception as e:
        console.print(f"[bold red]Error processing {input_path}: {e}[/bold red]")
        return False

def get_output_path(input_path: Path, output_dir: Path, pattern: str, original_stem: str, original_suffix: str) -> Path:
    """Generate output path based on naming pattern."""
    name = pattern.format(name=original_stem, ext=original_suffix.lstrip('.'))
    return output_dir / name

def process_batch(input_paths: List[Path], output_dir: Path, size: tuple[int, int], crop_mode: str, pattern: str, overwrite: bool) -> int:
    """Process a batch of images with progress bar."""
    successful = 0
    total = len(input_paths)

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
        TextColumn("({task.completed}/{task.total})"),
        console=console,
        transient=True,
    ) as progress:
        task = progress.add_task(f"[cyan]Processing {total} images...", total=total)

        for input_path in input_paths:
            original_stem = input_path.stem
            original_suffix = input_path.suffix
            output_path = get_output_path(input_path, output_dir, pattern, original_stem, original_suffix)

            if output_path.exists() and not overwrite:
                console.print(f"[yellow]Skipping {output_path} (file exists)[/yellow]")
                progress.update(task, advance=1)
                continue

            if generate_thumbnail(input_path, output_path, size, crop_mode):
                successful += 1
            progress.update(task, advance=1)

    return successful

def collect_image_paths(input_path: Path, recursive: bool) -> List[Path]:
    """Collect all image file paths from input."""
    image_extensions = {'.jpg', '.jpeg', '.png', '.gif', '.bmp', '.tiff', '.webp'}
    if input_path.is_file():
        if input_path.suffix.lower() in image_extensions:
            return [input_path]
        else:
            raise ValueError(f"Input file {input_path} is not a supported image format.")
    elif input_path.is_dir():
        paths = []
        if recursive:
            for p in input_path.rglob('*'):
                if p.is_file() and p.suffix.lower() in image_extensions:
                    paths.append(p)
        else:
            for p in input_path.iterdir():
                if p.is_file() and p.suffix.lower() in image_extensions:
                    paths.append(p)
        if not paths:
            raise ValueError(f"No supported image files found in {input_path}")
        return paths
    else:
        raise ValueError(f"Input path {input_path} does not exist.")

def main():
    parser = argparse.ArgumentParser(
        description="Generate thumbnails from images",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python thumbnail-generator.py -i image.jpg -o thumb.jpg -s 200x200 -c fill
  python thumbnail-generator.py -i images/ -o thumbs/ -s 150x150 -c fit --recursive
  python thumbnail-generator.py -i images/ -o thumbs/ -s 100x100 --pattern '{name}_thumb.{ext}'
        """
    )

    parser.add_argument(
        '-i', '--input',
        required=True,
        help='Input image file or directory containing images'
    )
    parser.add_argument(
        '-o', '--output',
        required=True,
        help='Output file (for single image) or directory (for batch)'
    )
    parser.add_argument(
        '-s', '--size',
        required=True,
        help='Thumbnail size in WIDTHxHEIGHT format (e.g., 200x200)'
    )
    parser.add_argument(
        '-c', '--crop',
        choices=['fit', 'fill', 'center'],
        default='fit',
        help='Crop mode: fit (resize to fit), fill (crop to fill), center (center crop). Default: fit'
    )
    parser.add_argument(
        '--pattern',
        default='{name}_thumb.{ext}',
        help='Naming pattern for output files (use {name} and {ext}). Default: {name}_thumb.{ext}'
    )
    parser.add_argument(
        '--recursive',
        action='store_true',
        help='Process directories recursively'
    )
    parser.add_argument(
        '--overwrite',
        action='store_true',
        help='Overwrite existing output files'
    )

    args = parser.parse_args()

    # Parse size
    try:
        width, height = map(int, args.size.split('x'))
        size = (width, height)
    except ValueError:
        console.print("[bold red]Error: Size must be in WIDTHxHEIGHT format (e.g., 200x200)[/bold red]")
        sys.exit(1)

    input_path = Path(args.input)
    output_path = Path(args.output)

    # Determine if batch or single
    try:
        image_paths = collect_image_paths(input_path, args.recursive)
    except ValueError as e:
        console.print(f"[bold red]Error: {e}[/bold red]")
        sys.exit(1)

    is_batch = len(image_paths) > 1 or input_path.is_dir()

    if is_batch:
        if not output_path.is_dir():
            output_path.mkdir(parents=True, exist_ok=True)
        console.print(Panel(f"Batch processing {len(image_paths)} images to {output_path}", title="Starting Batch", border_style="blue"))
        successful = process_batch(image_paths, output_path, size, args.crop, args.pattern, args.overwrite)
        console.print(f"[bold green]✓ Batch complete! Successfully processed {successful}/{len(image_paths)} images.[/bold green]")
    else:
        single_input = image_paths[0]
        if output_path.is_dir():
            original_stem = single_input.stem
            original_suffix = single_input.suffix
            output_file = get_output_path(single_input, output_path, args.pattern, original_stem, original_suffix)
        else:
            output_file = output_path
            if output_file.exists() and not args.overwrite:
                console.print(f"[yellow]Output file {output_file} exists. Use --overwrite to replace.[/yellow]")
                sys.exit(1)

        console.print(Panel(f"Generating thumbnail from {single_input} to {output_file}", title="Processing Single Image", border_style="blue"))
        if generate_thumbnail(single_input, output_file, size, args.crop):
            console.print("[bold green]✓ Thumbnail generated successfully![/bold green]")
        else:
            console.print("[bold red]Failed to generate thumbnail.[/bold red]")
            sys.exit(1)

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user[/yellow]")
        sys.exit(1)
    except Exception as e:
        console.print(f"[bold red]Unexpected error: {e}[/bold red]")
        sys.exit(1)