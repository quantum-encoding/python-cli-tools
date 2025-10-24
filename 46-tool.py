#!/usr/bin/env python3
"""
Image Compressor - Compress images with size optimization

This tool compresses images using lossy (JPEG) or lossless (PNG) compression.
It supports single file or batch directory processing, target size optimization,
and provides detailed before/after statistics.

Features:
- Lossy/lossless compression modes
- Target file size specification (for lossy compression)
- Batch mode for directories
- Before/after compression statistics
- Beautiful colored output with progress bars

Usage:
    python image-compressor.py [options] <input_path>

Examples:
    # Compress single image with lossy compression (default)
    python image-compressor.py image.png --quality 80

    # Compress to target size (lossy, reduces quality iteratively)
    python image-compressor.py photo.jpg --target-size 500

    # Lossless compression for single file
    python image-compressor.py image.bmp --lossless

    # Batch compress directory lossy
    python image-compressor.py /path/to/images --output-dir /compressed --quality 75

    # Batch compress lossless
    python image-compressor.py /path/to/images --output-dir /compressed --lossless
"""

import argparse
from pathlib import Path
from PIL import Image
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn
from rich.table import Table
from rich.panel import Panel

console = Console()

def compress_image(input_file: Path, output_file: Path, compression: str, quality: int, target_size: float, format_: str):
    """Compress a single image file."""
    try:
        img = Image.open(input_file)
        original_size = input_file.stat().st_size

        if compression == 'lossy' and format_ == 'jpeg':
            if target_size:
                # Iteratively reduce quality to meet target size
                for q in range(95, 0, -5):
                    img.save(output_file, 'JPEG', quality=q, optimize=True)
                    comp_size = output_file.stat().st_size
                    if comp_size <= target_size * 1024:
                        console.print(f"[green]Achieved target size at quality {q}[/green]")
                        break
                else:
                    console.print(f"[yellow]Warning: Could not reach target size for {input_file.name}[/yellow]")
            else:
                img.save(output_file, 'JPEG', quality=quality, optimize=True)
        elif compression == 'lossless' or format_ == 'png':
            img.save(output_file, 'PNG', optimize=True)
        else:
            # Fallback, but shouldn't reach here
            img.save(output_file, format_.upper(), optimize=True)

        comp_size = output_file.stat().st_size
        if target_size and comp_size > target_size * 1024:
            console.print(f"[yellow]Warning: Compressed size {comp_size} bytes > target {int(target_size * 1024)} bytes for {input_file.name}[/yellow]")

    except Exception as e:
        console.print(f"[bold red]Error compressing {input_file}: {e}[/bold red]")
        raise

def show_stats(original_file: Path, compressed_file: Path):
    """Display compression statistics for a single file."""
    try:
        orig_size = original_file.stat().st_size
        comp_size = compressed_file.stat().st_size
        savings = orig_size - comp_size
        percent = (savings / orig_size * 100) if orig_size > 0 else 0

        table = Table(title="Compression Stats")
        table.add_column("File", style="cyan")
        table.add_column("Original Size", style="yellow", justify="right")
        table.add_column("Compressed Size", style="green", justify="right")
        table.add_column("Savings", style="magenta", justify="right")
        table.add_column("Reduction %", style="red", justify="right")

        table.add_row(original_file.name, f"{orig_size:,} bytes", f"{comp_size:,} bytes", f"{savings:,} bytes", f"{percent:.1f}%")
        console.print(table)
    except Exception as e:
        console.print(f"[bold red]Error showing stats: {e}[/bold red]")

def show_batch_stats(stats_list):
    """Display summary statistics for batch processing."""
    table = Table(title="Batch Compression Summary")
    table.add_column("Original File", style="cyan")
    table.add_column("Compressed File", style="green")
    table.add_column("Original Size", style="yellow", justify="right")
    table.add_column("Compressed Size", style="magenta", justify="right")
    table.add_column("Savings %", style="red", justify="right")

    total_orig = 0
    total_comp = 0

    for orig, comp in stats_list:
        try:
            orig_size = orig.stat().st_size
            comp_size = comp.stat().st_size
            savings_pct = ((orig_size - comp_size) / orig_size * 100) if orig_size > 0 else 0
            table.add_row(orig.name, comp.name, f"{orig_size:,}", f"{comp_size:,}", f"{savings_pct:.1f}%")
            total_orig += orig_size
            total_comp += comp_size
        except Exception as e:
            console.print(f"[bold red]Error processing stats for {orig}: {e}[/bold red]")

    total_savings = total_orig - total_comp
    total_pct = (total_savings / total_orig * 100) if total_orig > 0 else 0
    table.add_row("[bold]TOTAL[/bold]", "", f"[bold]{total_orig:,}[/bold]", f"[bold]{total_comp:,}[/bold]", f"[bold]{total_pct:.1f}%[/bold]")
    console.print(table)

def main():
    parser = argparse.ArgumentParser(
        description="Compress images with size optimization",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )

    parser.add_argument('input_path', help='Path to image file or directory containing images')
    parser.add_argument('--output-dir', '-o', help='Output directory for compressed images (required for batch mode)')
    parser.add_argument('--lossy', action='store_true', default=True, help='Use lossy compression (JPEG, default)')
    parser.add_argument('--lossless', action='store_true', help='Use lossless compression (PNG)')
    parser.add_argument('--quality', type=int, default=85, choices=range(1, 101), metavar='1-100', help='Quality for lossy compression (default: 85)')
    parser.add_argument('--target-size', type=float, help='Target file size in KB (for lossy compression only)')
    parser.add_argument('--format', choices=['jpeg', 'png'], help='Output format (default: jpeg for lossy, png for lossless)')

    args = parser.parse_args()

    # Determine compression mode and format
    if args.lossless:
        compression = 'lossless'
        format_ = 'png'
        if args.target_size:
            console.print("[yellow]Warning: Target size ignored for lossless compression[/yellow]")
    else:
        compression = 'lossy'
        format_ = 'jpeg'

    if args.format:
        format_ = args.format

    input_path = Path(args.input_path)

    if not input_path.exists():
        console.print("[bold red]Error: Input path does not exist[/bold red]")
        return

    if input_path.is_file():
        # Single file mode
        if args.output_dir:
            output_dir = Path(args.output_dir)
            output_dir.mkdir(parents=True, exist_ok=True)
            output_file = output_dir / (input_path.stem + f'_compressed.{format_}')
        else:
            output_file = input_path.with_suffix(f'.{format_}')

        console.print(Panel(f"Compressing [cyan]{input_path}[/cyan] to [green]{output_file}[/green]", title="Single File Mode", border_style="blue"))
        compress_image(input_path, output_file, compression, args.quality, args.target_size, format_)
        show_stats(input_path, output_file)

    elif input_path.is_dir():
        # Batch mode
        if not args.output_dir:
            console.print("[bold red]Error: --output-dir is required for batch mode[/bold red]")
            return

        output_dir = Path(args.output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)

        # Find image files
        image_extensions = {'.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.gif', '.webp'}
        image_files = [f for f in input_path.iterdir() if f.is_file() and f.suffix.lower() in image_extensions]

        if not image_files:
            console.print("[yellow]No supported image files found in directory[/yellow]")
            return

        console.print(Panel(f"Batch compressing {len(image_files)} images from [cyan]{input_path}[/cyan] to [green]{output_dir}[/green]", title="Batch Mode", border_style="blue"))

        stats_list = []
        with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"), BarColumn(), TextColumn("[progress.percentage]{task.percentage:>3.0f}%")) as progress:
            task = progress.add_task("Compressing images...", total=len(image_files))
            for img_file in image_files:
                output_file = output_dir / (img_file.stem + f'_compressed.{format_}')
                compress_image(img_file, output_file, compression, args.quality, args.target_size, format_)
                stats_list.append((img_file, output_file))
                progress.update(task, advance=1)

        show_batch_stats(stats_list)

    else:
        console.print("[bold red]Error: Input path is neither a file nor a directory[/bold red]")

    console.print("[bold green]✓ Compression complete![/bold green]")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user[/yellow]")
    except Exception as e:
        console.print(f"[bold red]Unexpected error: {e}[/bold red]")