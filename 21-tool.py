#!/usr/bin/env python3
"""
URL Shortener - Create and manage shortened URLs locally

This tool allows you to shorten URLs with custom aliases, track clicks, and generate QR codes.
All data is stored locally in a SQLite database.

Features:
- Shorten URLs with optional custom aliases
- Resolve shortened URLs (with click tracking)
- List all shortened URLs
- Generate QR codes for shortened URLs
- Delete shortened URLs

Usage:
    python url-shortener.py shorten <url> [--alias <alias>]
    python url-shortener.py resolve <short>
    python url-shortener.py list
    python url-shortener.py qr <short>
    python url-shortener.py delete <short>

Examples:
    python url-shortener.py shorten https://example.com --alias example
    python url-shortener.py resolve example
    python url-shortener.py list
    python url-shortener.py qr example
    python url-shortener.py delete example
"""

import argparse
import sqlite3
import string
import random
import datetime
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich import print as rprint

try:
    import qrcode
    QR_AVAILABLE = True
except ImportError:
    QR_AVAILABLE = False

console = Console()

DB_PATH = 'url_shortener.db'

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS urls (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            original_url TEXT NOT NULL,
            alias TEXT UNIQUE NOT NULL,
            clicks INTEGER DEFAULT 0,
            created_at TEXT NOT NULL
        )
    ''')
    conn.commit()
    conn.close()

def generate_alias(length=6):
    chars = string.ascii_letters + string.digits
    return ''.join(random.choice(chars) for _ in range(length))

def shorten_url(url, alias=None):
    if not alias:
        alias = generate_alias()
        while get_url_by_alias(alias):
            alias = generate_alias()
    if get_url_by_alias(alias):
        raise ValueError(f"Alias '{alias}' already exists.")
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('INSERT INTO urls (original_url, alias, created_at) VALUES (?, ?, ?)',
                   (url, alias, datetime.datetime.now().isoformat()))
    conn.commit()
    conn.close()
    return alias

def get_url_by_alias(alias):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('SELECT original_url, clicks FROM urls WHERE alias = ?', (alias,))
    result = cursor.fetchone()
    conn.close()
    return result

def resolve_url(alias):
    result = get_url_by_alias(alias)
    if not result:
        raise ValueError(f"Alias '{alias}' not found.")
    original_url, clicks = result
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('UPDATE urls SET clicks = clicks + 1 WHERE alias = ?', (alias,))
    conn.commit()
    conn.close()
    return original_url, clicks + 1

def list_urls():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('SELECT alias, original_url, clicks, created_at FROM urls ORDER BY created_at DESC')
    results = cursor.fetchall()
    conn.close()
    return results

def delete_url(alias):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('DELETE FROM urls WHERE alias = ?', (alias,))
    if cursor.rowcount == 0:
        conn.close()
        raise ValueError(f"Alias '{alias}' not found.")
    conn.commit()
    conn.close()

def generate_qr(alias):
    if not QR_AVAILABLE:
        raise ValueError("qrcode library not installed. Install with: pip install qrcode")
    result = get_url_by_alias(alias)
    if not result:
        raise ValueError(f"Alias '{alias}' not found.")
    qr = qrcode.QRCode(version=1, box_size=1, border=1)
    qr.add_data(f"http://localhost:8000/{alias}")  # Assuming a local server, but since it's CLI, just placeholder
    qr.make(fit=True)
    qr.print_ascii()

def main():
    parser = argparse.ArgumentParser(
        description="URL Shortener - Create and manage shortened URLs locally",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python url-shortener.py shorten https://example.com --alias example
  python url-shortener.py resolve example
  python url-shortener.py list
  python url-shortener.py qr example
  python url-shortener.py delete example
        """
    )
    subparsers = parser.add_subparsers(dest='command', help='Available commands')

    # Shorten command
    shorten_parser = subparsers.add_parser('shorten', help='Shorten a URL')
    shorten_parser.add_argument('url', help='The URL to shorten')
    shorten_parser.add_argument('--alias', help='Custom alias (optional)')

    # Resolve command
    resolve_parser = subparsers.add_parser('resolve', help='Resolve a shortened URL')
    resolve_parser.add_argument('short', help='The short alias')

    # List command
    subparsers.add_parser('list', help='List all shortened URLs')

    # QR command
    qr_parser = subparsers.add_parser('qr', help='Generate QR code for a shortened URL')
    qr_parser.add_argument('short', help='The short alias')

    # Delete command
    delete_parser = subparsers.add_parser('delete', help='Delete a shortened URL')
    delete_parser.add_argument('short', help='The short alias')

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return

    init_db()

    try:
        if args.command == 'shorten':
            with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"), transient=True) as progress:
                task = progress.add_task("Shortening URL...", total=None)
                alias = shorten_url(args.url, args.alias)
                progress.update(task, completed=True)
            console.print(Panel(f"[bold green]URL shortened![/bold green]\nShort URL: {alias}\nOriginal: {args.url}", title="Success", border_style="green"))

        elif args.command == 'resolve':
            with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"), transient=True) as progress:
                task = progress.add_task("Resolving URL...", total=None)
                original_url, clicks = resolve_url(args.short)
                progress.update(task, completed=True)
            console.print(Panel(f"[bold blue]Resolved:[/bold blue] {original_url}\n[cyan]Clicks: {clicks}[/cyan]", title=f"Alias: {args.short}", border_style="blue"))

        elif args.command == 'list':
            urls = list_urls()
            if not urls:
                console.print("[yellow]No URLs found.[/yellow]")
                return
            table = Table(title="Shortened URLs")
            table.add_column("Alias", style="cyan", no_wrap=True)
            table.add_column("Original URL", style="green")
            table.add_column("Clicks", style="magenta", justify="right")
            table.add_column("Created At", style="yellow")
            for alias, url, clicks, created in urls:
                table.add_row(alias, url, str(clicks), created)
            console.print(table)

        elif args.command == 'qr':
            generate_qr(args.short)
            console.print(f"[bold green]QR code for '{args.short}' generated above.[/bold green]")

        elif args.command == 'delete':
            with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"), transient=True) as progress:
                task = progress.add_task("Deleting URL...", total=None)
                delete_url(args.short)
                progress.update(task, completed=True)
            console.print(Panel(f"[bold red]Deleted alias: {args.short}[/bold red]", title="Deleted", border_style="red"))

    except ValueError as e:
        console.print(f"[bold red]Error: {e}[/bold red]")
    except Exception as e:
        console.print(f"[bold red]Unexpected error: {e}[/bold red]")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user[/yellow]")
    except Exception as e:
        console.print(f"[bold red]Fatal error: {e}[/bold red]")