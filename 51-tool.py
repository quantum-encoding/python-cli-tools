#!/usr/bin/env python3
"""
Video Information Extractor - Extract video metadata and properties

This tool extracts key metadata from video files including duration, resolution,
codec information, and supports batch analysis of multiple files.

Usage:
    python video-info.py [options] file1.mp4 [file2.avi ...]

Examples:
    # Analyze a single video
    python video-info.py sample.mp4

    # Batch analyze multiple videos
    python video-info.py video1.mp4 video2.avi video3.mkv

    # Save results to JSON file
    python video-info.py --output results.json video1.mp4 video2.mp4

    # Verbose output with progress details
    python video-info.py --verbose video1.mp4 video2.mp4
"""

import argparse
import json
import subprocess
import sys
from pathlib import Path
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn, TaskProgressColumn
from rich.table import Table
from rich.panel import Panel
from rich import print as rprint

console = Console()

def check_ffprobe():
    """Check if ffprobe is available in PATH."""
    try:
        subprocess.run(["ffprobe", "-version"], capture_output=True, check=True)
        return True
    except (subprocess.CalledProcessError, FileNotFoundError):
        return False

def extract_video_info(file_path):
    """
    Extract metadata from a video file using ffprobe.

    Returns a dict with video info or None if failed.
    """
    try:
        cmd = [
            "ffprobe",
            "-v", "quiet",
            "-print_format", "json",
            "-show_format",
            "-show_streams",
            str(file_path)
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        data = json.loads(result.stdout)

        # Extract relevant info
        format_info = data.get("format", {})
        streams = data.get("streams", [])

        # Find video stream
        video_stream = None
        for stream in streams:
            if stream.get("codec_type") == "video":
                video_stream = stream
                break

        if not video_stream:
            return None

        info = {
            "filename": file_path.name,
            "duration": float(format_info.get("duration", 0)),
            "resolution": f"{video_stream.get('width', 'N/A')}x{video_stream.get('height', 'N/A')}",
            "video_codec": video_stream.get("codec_name", "N/A"),
            "audio_codec": "N/A",
            "bitrate": format_info.get("bit_rate", "N/A"),
            "size": format_info.get("size", "N/A"),
            "format": format_info.get("format_name", "N/A")
        }

        # Find audio stream
        for stream in streams:
            if stream.get("codec_type") == "audio":
                info["audio_codec"] = stream.get("codec_name", "N/A")
                break

        return info

    except (subprocess.CalledProcessError, json.JSONDecodeError, ValueError, KeyError):
        return None

def format_duration(seconds):
    """Format duration in HH:MM:SS."""
    hours, remainder = divmod(int(seconds), 3600)
    minutes, seconds = divmod(remainder, 60)
    return f"{hours:02d}:{minutes:02d}:{seconds:02d}"

def main():
    parser = argparse.ArgumentParser(
        description="Extract video metadata and properties",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python video-info.py sample.mp4
  python video-info.py --output results.json video1.mp4 video2.mp4
  python video-info.py --verbose *.mp4
        """
    )

    parser.add_argument(
        'files', nargs='+', type=Path,
        help='Video file(s) to analyze'
    )
    parser.add_argument(
        '--output', '-o', type=Path,
        help='Output file to save results as JSON'
    )
    parser.add_argument(
        '--verbose', '-v', action='store_true',
        help='Show detailed progress and information'
    )

    args = parser.parse_args()

    if not check_ffprobe():
        console.print("[bold red]Error: ffprobe not found. Please install FFmpeg.[/bold red]")
        sys.exit(1)

    # Validate files exist
    valid_files = []
    for file in args.files:
        if not file.exists():
            console.print(f"[yellow]Warning: File not found: {file}[/yellow]")
        else:
            valid_files.append(file)

    if not valid_files:
        console.print("[bold red]Error: No valid files to process.[/bold red]")
        sys.exit(1)

    results = []

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TaskProgressColumn(),
        console=console,
        disable=not args.verbose
    ) as progress:
        task = progress.add_task(
            f"[cyan]Analyzing {len(valid_files)} video(s)...",
            total=len(valid_files)
        )

        for file_path in valid_files:
            if args.verbose:
                progress.update(task, description=f"[cyan]Processing {file_path.name}...")

            info = extract_video_info(file_path)
            if info:
                results.append(info)
            else:
                console.print(f"[red]Failed to extract info from: {file_path}[/red]")

            progress.update(task, advance=1)

    if not results:
        console.print("[bold red]No video information extracted.[/bold red]")
        sys.exit(1)

    # Display results
    table = Table(title="Video Information")
    table.add_column("Filename", style="cyan", no_wrap=True)
    table.add_column("Duration", style="green")
    table.add_column("Resolution", style="yellow")
    table.add_column("Video Codec", style="magenta")
    table.add_column("Audio Codec", style="blue")
    table.add_column("Bitrate (bps)", style="red")
    table.add_column("Size (bytes)", style="white")

    for info in results:
        table.add_row(
            info["filename"],
            format_duration(info["duration"]),
            info["resolution"],
            info["video_codec"],
            info["audio_codec"],
            info["bitrate"],
            info["size"]
        )

    console.print(table)

    # Summary
    total_duration = sum(r["duration"] for r in results)
    console.print(Panel(
        f"Processed {len(results)} video(s)\nTotal duration: {format_duration(total_duration)}",
        title="Summary",
        border_style="green"
    ))

    # Save to file if requested
    if args.output:
        with open(args.output, 'w') as f:
            json.dump(results, f, indent=2)
        console.print(f"[bold green]Results saved to {args.output}[/bold green]")

    console.print("[bold green]✓ Analysis complete![/bold green]")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user[/yellow]")
        sys.exit(1)
    except Exception as e:
        console.print(f"[bold red]Unexpected error: {e}[/bold red]")
        sys.exit(1)