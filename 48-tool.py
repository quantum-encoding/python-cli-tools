#!/usr/bin/env python3
"""
EXIF Data Reader - Extract and display EXIF metadata from images

This tool extracts and displays EXIF metadata from image files, including GPS data if available.
It supports single file processing or batch processing of directories, and can export data to CSV.

Usage:
    python exif-reader.py --input <file_or_directory> [--output <csv_file>] [--batch]

Examples:
    # Process a single image and display EXIF data
    python exif-reader.py --input photo.jpg

    # Batch process all images in a directory with progress bar
    python exif-reader.py --input /path/to/images --batch

    # Process single image and export EXIF to CSV
    python exif-reader.py --input photo.jpg --output exif_data.csv

    # Batch process and export to CSV
    python exif-reader.py --input /path/to/images --batch --output batch_exif.csv

Supported image formats: JPEG, PNG, TIFF, etc. (via Pillow library)
"""

import argparse
import csv
from pathlib import Path
from PIL import Image, ExifTags
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn
import sys

console = Console()

def extract_exif(file_path):
    """
    Extract EXIF data and GPS data from an image file.
    
    Returns:
        tuple: (exif_dict, gps_dict) where gps_dict contains 'latitude' and 'longitude' if available.
    """
    try:
        img = Image.open(file_path)
        exif_data = img._getexif()
        if exif_data is None:
            return {}, {}

        # Map tag IDs to human-readable names
        exif = {}
        for tag_id, value in exif_data.items():
            tag = ExifTags.TAGS.get(tag_id, f"Tag_{tag_id}")
            exif[tag] = value

        # Extract and decode GPS data
        gps = {}
        if 'GPSInfo' in exif:
            gps_ifd = exif['GPSInfo']
            
            # Latitude
            if 1 in gps_ifd and 2 in gps_ifd:  # GPSLatitudeRef and GPSLatitude
                lat_ref = gps_ifd[1]
                lat_vals = gps_ifd[2]
                lat_deg = lat_vals[0][0] / lat_vals[0][1]
                lat_min = lat_vals[1][0] / lat_vals[1][1]
                lat_sec = lat_vals[2][0] / lat_vals[2][1]
                latitude = lat_deg + lat_min / 60 + lat_sec / 3600
                if lat_ref == 'S':
                    latitude = -latitude
                gps['latitude'] = latitude
            
            # Longitude
            if 3 in gps_ifd and 4 in gps_ifd:  # GPSLongitudeRef and GPSLongitude
                lon_ref = gps_ifd[3]
                lon_vals = gps_ifd[4]
                lon_deg = lon_vals[0][0] / lon_vals[0][1]
                lon_min = lon_vals[1][0] / lon_vals[1][1]
                lon_sec = lon_vals[2][0] / lon_vals[2][1]
                longitude = lon_deg + lon_min / 60 + lon_sec / 3600
                if lon_ref == 'W':
                    longitude = -longitude
                gps['longitude'] = longitude
        
        return exif, gps
    except Exception as e:
        console.print(f"[bold red]Error processing {file_path}: {e}[/bold red]")
        return {}, {}

def display_exif(exif, gps, filename):
    """
    Display EXIF data using Rich tables and panels.
    """
    console.print(Panel(f"EXIF Data for [cyan]{filename}[/cyan]", border_style="blue"))
    
    if gps:
        gps_table = Table(title="GPS Data")
        gps_table.add_column("Property", style="cyan")
        gps_table.add_column("Value", style="green")
        if 'latitude' in gps:
            gps_table.add_row("Latitude", f"{gps['latitude']:.6f}")
        if 'longitude' in gps:
            gps_table.add_row("Longitude", f"{gps['longitude']:.6f}")
        console.print(gps_table)
    
    if exif:
        exif_table = Table(title="EXIF Metadata")
        exif_table.add_column("Tag", style="cyan", no_wrap=True)
        exif_table.add_column("Value", style="green")
        for tag, value in exif.items():
            exif_table.add_row(tag, str(value))
        console.print(exif_table)
    else:
        console.print("[yellow]No EXIF data found.[/yellow]")

def export_csv(data, output_file):
    """
    Export EXIF data to CSV.
    Data is a list of dicts: [{'filename': str, 'tag': str, 'value': str}, ...]
    """
    with open(output_file, 'w', newline='', encoding='utf-8') as csvfile:
        fieldnames = ['filename', 'tag', 'value']
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        writer.writeheader()
        for row in data:
            writer.writerow(row)
    console.print(f"[bold green]✓ EXIF data exported to {output_file}[/bold green]")

def main():
    parser = argparse.ArgumentParser(
        description="Extract and display EXIF metadata from images",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python exif-reader.py --input photo.jpg
  python exif-reader.py --input /path/to/images --batch --output data.csv
        """
    )
    parser.add_argument('--input', '-i', required=True, help='Path to image file or directory for batch processing')
    parser.add_argument('--output', '-o', help='Optional CSV file to export EXIF data')
    parser.add_argument('--batch', action='store_true', help='Process all images in directory (auto-detected if --input is a directory)')

    args = parser.parse_args()

    input_path = Path(args.input)
    if not input_path.exists():
        console.print(f"[bold red]Error: Input path '{input_path}' does not exist.[/bold red]")
        sys.exit(1)

    batch_mode = args.batch or input_path.is_dir()
    
    if batch_mode and not input_path.is_dir():
        console.print(f"[bold red]Error: Batch mode requires a directory, but '{input_path}' is a file.[/bold red]")
        sys.exit(1)
    
    if not batch_mode and input_path.is_dir():
        console.print(f"[bold red]Error: Single file mode requires a file, but '{input_path}' is a directory. Use --batch for directories.[/bold red]")
        sys.exit(1)

    csv_data = []

    if batch_mode:
        # Find image files (common formats)
        image_extensions = {'.jpg', '.jpeg', '.png', '.tiff', '.tif', '.bmp'}
        image_files = [f for f in input_path.rglob('*') if f.is_file() and f.suffix.lower() in image_extensions]
        
        if not image_files:
            console.print(f"[yellow]No image files found in '{input_path}'.[/yellow]")
            return
        
        console.print(f"[bold blue]Processing {len(image_files)} images in batch mode...[/bold blue]")
        
        with Progress(SpinnerColumn(), BarColumn(), TextColumn("[progress.percentage]{task.percentage:>3.0f}%")) as progress:
            task = progress.add_task("Processing images...", total=len(image_files))
            for img_file in image_files:
                exif, gps = extract_exif(img_file)
                if args.output:
                    for tag, value in exif.items():
                        csv_data.append({'filename': str(img_file), 'tag': tag, 'value': str(value)})
                    if gps:
                        for key, val in gps.items():
                            csv_data.append({'filename': str(img_file), 'tag': f"GPS_{key}", 'value': str(val)})
                else:
                    display_exif(exif, gps, img_file.name)
                progress.update(task, advance=1)
        
        if args.output:
            export_csv(csv_data, args.output)
    else:
        # Single file
        exif, gps = extract_exif(input_path)
        display_exif(exif, gps, input_path.name)
        
        if args.output:
            for tag, value in exif.items():
                csv_data.append({'filename': str(input_path), 'tag': tag, 'value': str(value)})
            if gps:
                for key, val in gps.items():
                    csv_data.append({'filename': str(input_path), 'tag': f"GPS_{key}", 'value': str(val)})
            export_csv(csv_data, args.output)

    console.print("[bold green]✓ Processing complete![/bold green]")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user.[/yellow]")
    except Exception as e:
        console.print(f"[bold red]Unexpected error: {e}[/bold red]")
        sys.exit(1)