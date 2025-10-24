#!/usr/bin/env python3
"""
Log File Analyzer - Parse and analyze log files with pattern matching

This tool allows you to analyze log files by searching for patterns, extracting errors,
generating statistics, and filtering by time ranges. It uses regular expressions for pattern
matching and assumes a standard log format: 'YYYY-MM-DD HH:MM:SS LEVEL: message'.

Features:
- Pattern search: Use regex to find matching log entries.
- Error extraction: Automatically detect and extract lines containing 'ERROR'.
- Statistics: Display counts of total lines, errors, matches, and unique levels.
- Time range filter: Filter entries within a specified start and end time (ISO format).

Usage:
    python log-analyzer.py -i logfile.log --pattern "INFO.*error" --errors --stats --start-time "2023-01-01T00:00:00" --end-time "2023-12-31T23:59:59"
    python log-analyzer.py -i logfile.log --stats  # Show basic statistics
    python log-analyzer.py -i logfile.log --errors --output results.txt  # Extract errors and save to file

Examples:
    python log-analyzer.py --help
    python log-analyzer.py -i /var/log/app.log --pattern "WARNING" --stats
    python log-analyzer.py -i logfile.log --errors --start-time "2023-10-01T00:00:00" --end-time "2023-10-02T00:00:00" -v
"""

import argparse
import re
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn
from rich.table import Table
from rich.panel import Panel
from rich import print as rprint

console = Console()

def parse_timestamp(line: str) -> Optional[datetime]:
    """Parse timestamp from log line assuming format: YYYY-MM-DD HH:MM:SS LEVEL: message"""
    match = re.match(r'(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})', line)
    if match:
        try:
            return datetime.strptime(match.group(1), '%Y-%m-%d %H:%M:%S')
        except ValueError:
            pass
    return None

def filter_by_time(lines: List[str], start_time: Optional[datetime], end_time: Optional[datetime]) -> List[str]:
    """Filter log lines by time range."""
    filtered = []
    for line in lines:
        ts = parse_timestamp(line)
        if ts:
            if start_time and ts < start_time:
                continue
            if end_time and ts > end_time:
                continue
        filtered.append(line)
    return filtered

def search_pattern(lines: List[str], pattern: str) -> List[str]:
    """Search for regex pattern in lines."""
    try:
        regex = re.compile(pattern, re.IGNORECASE)
        return [line for line in lines if regex.search(line)]
    except re.error as e:
        raise ValueError(f"Invalid regex pattern: {e}")

def extract_errors(lines: List[str]) -> List[str]:
    """Extract lines containing 'ERROR'."""
    return [line for line in lines if 'ERROR' in line.upper()]

def compute_stats(lines: List[str]) -> Dict[str, int]:
    """Compute basic statistics: total lines, error count, unique levels."""
    total = len(lines)
    errors = len(extract_errors(lines))
    levels = {}
    for line in lines:
        match = re.search(r'\b(DEBUG|INFO|WARNING|ERROR|FATAL)\b', line, re.IGNORECASE)
        if match:
            level = match.group(1).upper()
            levels[level] = levels.get(level, 0) + 1
    return {
        'total_lines': total,
        'error_count': errors,
        'unique_levels': len(levels),
        'levels': levels
    }

def display_results(matches: List[str], errors: List[str], stats: Dict[str, int], output_file: Optional[str], verbose: bool):
    """Display results using rich tables and panels."""
    if matches:
        table = Table(title="[bold cyan]Pattern Matches[/bold cyan]")
        table.add_column("Line", style="dim")
        for i, line in enumerate(matches[:100] if not verbose else matches, 1):  # Limit for display
            table.add_row(f"{i}", line.strip())
        console.print(table)
        if len(matches) > 100 and not verbose:
            console.print("[yellow]Showing first 100 matches. Use --verbose for all.[/yellow]")

    if errors:
        error_table = Table(title="[bold red]Extracted Errors[/bold red]")
        error_table.add_column("Line", style="dim")
        for i, error in enumerate(errors[:50] if not verbose else errors, 1):  # Limit
            error_table.add_row(f"{i}", error.strip())
        console.print(error_table)
        if len(errors) > 50 and not verbose:
            console.print("[yellow]Showing first 50 errors. Use --verbose for all.[/yellow]")

    stats_table = Table(title="[bold green]Statistics[/bold green]")
    stats_table.add_column("Metric", style="cyan")
    stats_table.add_column("Value", style="green")
    stats_table.add_row("Total Lines", str(stats['total_lines']))
    stats_table.add_row("Error Count", str(stats['error_count']))
    stats_table.add_row("Unique Levels", str(stats['unique_levels']))
    for level, count in stats['levels'].items():
        stats_table.add_row(f"Level '{level}'", str(count))
    console.print(stats_table)

    if output_file:
        with open(output_file, 'w') as f:
            f.write("Pattern Matches:\n")
            f.writelines(matches)
            f.write("\nExtracted Errors:\n")
            f.writelines(errors)
            f.write(f"\nStatistics:\n{stats}\n")
        console.print(f"[bold green]Results saved to {output_file}[/bold green]")

def main():
    parser = argparse.ArgumentParser(
        description="Parse and analyze log files with pattern matching",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )
    parser.add_argument('--input', '-i', required=True, help='Path to the log file')
    parser.add_argument('--pattern', '-p', help='Regex pattern to search for (case-insensitive)')
    parser.add_argument('--errors', '-e', action='store_true', help='Extract error lines')
    parser.add_argument('--stats', '-s', action='store_true', help='Show statistics')
    parser.add_argument('--start-time', help='Start time filter in ISO format (e.g., 2023-01-01T00:00:00)')
    parser.add_argument('--end-time', help='End time filter in ISO format (e.g., 2023-12-31T23:59:59)')
    parser.add_argument('--output', '-o', help='Output file to save results')
    parser.add_argument('--verbose', '-v', action='store_true', help='Verbose output (show all matches/errors)')

    args = parser.parse_args()

    log_path = Path(args.input)
    if not log_path.exists():
        console.print(f"[bold red]Error: Log file '{args.input}' does not exist.[/bold red]")
        return

    start_time = None
    if args.start_time:
        try:
            start_time = datetime.fromisoformat(args.start_time.replace('T', ' '))
        except ValueError:
            console.print("[bold red]Error: Invalid start-time format. Use ISO format like 2023-01-01T00:00:00.[/bold red]")
            return

    end_time = None
    if args.end_time:
        try:
            end_time = datetime.fromisoformat(args.end_time.replace('T', ' '))
        except ValueError:
            console.print("[bold red]Error: Invalid end-time format. Use ISO format like 2023-12-31T23:59:59.[/bold red]")
            return

    console.print(Panel("[bold blue]Log File Analyzer Started[/bold blue]", border_style="blue"))

    try:
        with Progress(
            SpinnerColumn(),
            BarColumn(),
            TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
            TextColumn("Reading log file..."),
            console=console
        ) as progress:
            task = progress.add_task("Reading", total=log_path.stat().st_size)
            lines = []
            with open(log_path, 'r', encoding='utf-8', errors='ignore') as f:
                for line in f:
                    lines.append(line)
                    progress.update(task, advance=len(line.encode('utf-8')))

        if start_time or end_time:
            console.print("[cyan]Filtering by time range...[/cyan]")
            lines = filter_by_time(lines, start_time, end_time)

        matches = []
        if args.pattern:
            console.print(f"[cyan]Searching for pattern: {args.pattern}[/cyan]")
            matches = search_pattern(lines, args.pattern)

        errors = []
        if args.errors:
            console.print("[cyan]Extracting errors...[/cyan]")
            errors = extract_errors(lines)

        stats = {}
        if args.stats or not (args.pattern or args.errors):
            console.print("[cyan]Computing statistics...[/cyan]")
            stats = compute_stats(lines)

        display_results(matches, errors, stats, args.output, args.verbose)

        console.print("[bold green]✓ Analysis Complete![/bold green]")

    except Exception as e:
        console.print(f"[bold red]Error during analysis: {e}[/bold red]")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user[/yellow]")
    except Exception as e:
        console.print(f"[bold red]Unexpected error: {e}[/bold red]")