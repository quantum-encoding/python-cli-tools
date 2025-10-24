#!/usr/bin/env python3
"""
Simple Web Scraper - Scrape web pages with CSS selectors

This tool allows you to scrape data from one or more web pages using CSS selectors.
It supports extracting text or attributes from selected elements, rate limiting to be respectful,
and exporting results to JSON or CSV format. All output is beautifully styled using the Rich library.

Features:
- Scrape multiple pages with CSS selectors
- Extract text or specific attributes (e.g., href, src)
- Rate limiting between requests
- Export to JSON or CSV
- Progress bars and colored output

Usage:
    python web-scraper.py --urls https://example.com --selector "a" --attribute href --output results.csv --format csv --rate-limit 1.0

Examples:
    # Scrape links from a single page and save to JSON
    python web-scraper.py --urls https://example.com --selector "a" --attribute href --output links.json --format json

    # Scrape text from multiple pages with rate limiting and save to CSV
    python web-scraper.py --urls https://site1.com https://site2.com --selector "h1" --output headings.csv --format csv --rate-limit 2.0

    # Scrape images from a page
    python web-scraper.py --urls https://example.com --selector "img" --attribute src --output images.json --format json
"""

import argparse
import csv
import json
import time
from typing import List, Dict, Any

import requests
from bs4 import BeautifulSoup
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn, TaskID
from rich.table import Table
from rich.panel import Panel
from rich import print as rprint

console = Console()

def scrape_page(url: str, selector: str, attribute: str) -> List[str]:
    """
    Scrape a single page for elements matching the CSS selector and extract the specified attribute.
    """
    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        soup = BeautifulSoup(response.content, 'html.parser')
        elements = soup.select(selector)
        data = []
        for elem in elements:
            if attribute == 'text':
                value = elem.get_text(strip=True)
            else:
                value = elem.get(attribute, '')
            if value:
                data.append(value)
        return data
    except requests.RequestException as e:
        console.print(f"[bold red]Error fetching {url}: {e}[/bold red]")
        return []
    except Exception as e:
        console.print(f"[bold red]Error parsing {url}: {e}[/bold red]")
        return []

def export_data(data: List[Dict[str, Any]], output_path: str, format_type: str) -> None:
    """
    Export the scraped data to JSON or CSV.
    """
    if format_type.lower() == 'json':
        with open(output_path, 'w') as f:
            json.dump(data, f, indent=4)
    elif format_type.lower() == 'csv':
        if not data:
            console.print("[yellow]No data to export.[/yellow]")
            return
        fieldnames = data[0].keys()
        with open(output_path, 'w', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(data)
    else:
        raise ValueError("Unsupported format. Use 'json' or 'csv'.")

def main():
    parser = argparse.ArgumentParser(
        description="Scrape web pages with CSS selectors",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python web-scraper.py --urls https://example.com --selector "a" --attribute href --output links.json --format json
  python web-scraper.py --urls https://site1.com https://site2.com --selector "h1" --output headings.csv --format csv --rate-limit 2.0
        """
    )

    parser.add_argument(
        '--urls', '-u',
        nargs='+',
        required=True,
        help='One or more URLs to scrape'
    )
    parser.add_argument(
        '--selector', '-s',
        required=True,
        help='CSS selector to find elements (e.g., "a", ".class", "#id")'
    )
    parser.add_argument(
        '--attribute', '-a',
        default='text',
        help='Attribute to extract (default: text). Use "href", "src", etc. for links/images'
    )
    parser.add_argument(
        '--output', '-o',
        required=True,
        help='Output file path (e.g., results.json or data.csv)'
    )
    parser.add_argument(
        '--format', '-f',
        choices=['json', 'csv'],
        default='json',
        help='Output format (default: json)'
    )
    parser.add_argument(
        '--rate-limit', '-r',
        type=float,
        default=0.0,
        help='Delay in seconds between requests (default: 0.0)'
    )

    args = parser.parse_args()

    console.print(Panel("Simple Web Scraper", title="Starting", border_style="green"))

    urls = args.urls
    selector = args.selector
    attribute = args.attribute
    output_path = args.output
    format_type = args.format
    rate_limit = args.rate_limit

    scraped_data = []

    with Progress(
        SpinnerColumn(),
        BarColumn(),
        TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
        TextColumn("[cyan]{task.description}"),
        console=console,
    ) as progress:
        task = progress.add_task("Scraping pages...", total=len(urls))

        for url in urls:
            progress.update(task, description=f"Scraping {url}")
            data = scrape_page(url, selector, attribute)
            scraped_data.append({"url": url, "data": data})
            progress.update(task, advance=1)
            if rate_limit > 0 and url != urls[-1]:
                time.sleep(rate_limit)

    # Display summary table
    table = Table(title="Scraping Summary")
    table.add_column("URL", style="cyan")
    table.add_column("Items Found", style="green")
    for item in scraped_data:
        table.add_row(item["url"], str(len(item["data"])))
    console.print(table)

    # Export data
    try:
        export_data(scraped_data, output_path, format_type)
        console.print(f"[bold green]✓ Data exported to {output_path}[/bold green]")
    except Exception as e:
        console.print(f"[bold red]Error exporting data: {e}[/bold red]")
        return

    console.print("[bold green]Scraping complete![/bold green]")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user[/yellow]")
    except Exception as e:
        console.print(f"[bold red]Unexpected error: {e}[/bold red]")