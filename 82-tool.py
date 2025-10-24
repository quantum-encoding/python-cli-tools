#!/usr/bin/env python3
"""
Python Dependency Checker - Check for outdated Python packages

This tool checks for outdated Python packages in the current environment using pip,
provides version comparisons, update suggestions, and allows exporting results.

Features:
- List outdated packages with current and latest versions
- Version comparison highlighting
- Update suggestions with pip commands
- Export results to JSON or CSV

Usage:
    python dependency-checker.py [options]

Examples:
    python dependency-checker.py --list
    python dependency-checker.py --export results.json
    python dependency-checker.py --export results.csv --format csv
    python dependency-checker.py --verbose
    python dependency-checker.py --help
"""

import argparse
import json
import csv
import subprocess
import sys
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.table import Table
from rich.panel import Panel
from rich import print as rprint

console = Console()

def run_pip_outdated():
    """Run pip list --outdated and parse the output."""
    try:
        result = subprocess.run(
            [sys.executable, '-m', 'pip', 'list', '--outdated', '--format=json'],
            capture_output=True, text=True, check=True
        )
        return json.loads(result.stdout)
    except subprocess.CalledProcessError as e:
        raise RuntimeError(f"Failed to run pip list --outdated: {e.stderr}")
    except json.JSONDecodeError:
        raise RuntimeError("Failed to parse pip output as JSON")

def compare_versions(current, latest):
    """Simple version comparison (basic string comparison for now)."""
    if current == latest:
        return "up_to_date"
    else:
        return "outdated"

def generate_update_suggestion(package):
    """Generate pip update command."""
    return f"pip install --upgrade {package}"

def display_outdated_packages(packages, verbose=False):
    """Display outdated packages in a rich table."""
    if not packages:
        console.print(Panel("All packages are up to date! [bold green]✓[/bold green]", title="Status", border_style="green"))
        return

    table = Table(title="Outdated Python Packages")
    table.add_column("Package", style="cyan", no_wrap=True)
    table.add_column("Current Version", style="yellow")
    table.add_column("Latest Version", style="green")
    table.add_column("Status", style="red")
    if verbose:
        table.add_column("Update Suggestion", style="magenta")

    for pkg in packages:
        name = pkg['name']
        current = pkg['version']
        latest = pkg['latest_version']
        status = compare_versions(current, latest)
        status_text = "[bold red]Outdated[/bold red]" if status == "outdated" else "[bold green]Up to date[/bold green]"
        update_sug = generate_update_suggestion(name) if verbose else ""
        table.add_row(name, current, latest, status_text, update_sug)

    console.print(table)

def export_results(packages, filename, format_type="json"):
    """Export results to file."""
    if format_type == "json":
        data = {"outdated_packages": packages}
        with open(filename, 'w') as f:
            json.dump(data, f, indent=4)
    elif format_type == "csv":
        with open(filename, 'w', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=["name", "version", "latest_version"])
            writer.writeheader()
            writer.writerows(packages)
    console.print(f"[bold green]Results exported to {filename}[/bold green]")

def main():
    parser = argparse.ArgumentParser(
        description="Check for outdated Python packages",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python dependency-checker.py --list
  python dependency-checker.py --export results.json
  python dependency-checker.py --export results.csv --format csv
  python dependency-checker.py --verbose
        """
    )

    parser.add_argument('--list', '-l', action='store_true', help='List outdated packages')
    parser.add_argument('--export', '-e', metavar='FILE', help='Export results to file (JSON by default)')
    parser.add_argument('--format', '-f', choices=['json', 'csv'], default='json', help='Export format (default: json)')
    parser.add_argument('--verbose', '-v', action='store_true', help='Show verbose output with update suggestions')

    args = parser.parse_args()

    if not args.list and not args.export:
        parser.print_help()
        return

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console
    ) as progress:
        task = progress.add_task("[cyan]Checking for outdated packages...", total=1)
        try:
            packages = run_pip_outdated()
            progress.update(task, completed=1)
        except RuntimeError as e:
            console.print(f"[bold red]Error: {e}[/bold red]")
            return

    if args.list:
        display_outdated_packages(packages, args.verbose)

    if args.export:
        export_results(packages, args.export, args.format)

    console.print("[bold green]✓ Operation complete![/bold green]")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user[/yellow]")
    except Exception as e:
        console.print(f"[bold red]Unexpected error: {e}[/bold red]")