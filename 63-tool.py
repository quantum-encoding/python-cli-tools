#!/usr/bin/env python3
"""
Currency Converter - Convert currencies with mock exchange rates

This tool allows you to convert between multiple currencies using mock exchange rates.
Features include conversion, viewing conversion history, displaying a rates table, and managing favorite currencies.

Usage:
    python currency-converter.py convert --from USD --to EUR --amount 100
    python currency-converter.py history
    python currency-converter.py rates
    python currency-converter.py favorites --list
    python currency-converter.py favorites --add EUR
    python currency-converter.py favorites --remove EUR

Examples:
    Convert 100 USD to EUR:
        python currency-converter.py convert --from USD --to EUR --amount 100

    View conversion history:
        python currency-converter.py history

    Display exchange rates table:
        python currency-converter.py rates

    Add EUR to favorites:
        python currency-converter.py favorites --add EUR

    List favorite currencies:
        python currency-converter.py favorites --list
"""

import argparse
import json
import os
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich import print as rprint

console = Console()

# Mock exchange rates (relative to USD as base)
EXCHANGE_RATES = {
    'USD': {'EUR': 0.85, 'GBP': 0.73, 'JPY': 110.0, 'CAD': 1.25, 'AUD': 1.30},
    'EUR': {'USD': 1.18, 'GBP': 0.86, 'JPY': 129.41, 'CAD': 1.47, 'AUD': 1.53},
    'GBP': {'USD': 1.37, 'EUR': 1.16, 'JPY': 150.0, 'CAD': 1.71, 'AUD': 1.78},
    'JPY': {'USD': 0.0091, 'EUR': 0.0077, 'GBP': 0.0067, 'CAD': 0.0114, 'AUD': 0.0118},
    'CAD': {'USD': 0.80, 'EUR': 0.68, 'GBP': 0.58, 'JPY': 88.0, 'AUD': 1.04},
    'AUD': {'USD': 0.77, 'EUR': 0.65, 'GBP': 0.56, 'JPY': 84.6, 'CAD': 0.96},
}

HISTORY_FILE = 'history.json'
FAVORITES_FILE = 'favorites.json'

def load_history():
    if os.path.exists(HISTORY_FILE):
        with open(HISTORY_FILE, 'r') as f:
            return json.load(f)
    return []

def save_history(history):
    with open(HISTORY_FILE, 'w') as f:
        json.dump(history, f, indent=2)

def load_favorites():
    if os.path.exists(FAVORITES_FILE):
        with open(FAVORITES_FILE, 'r') as f:
            return json.load(f)
    return []

def save_favorites(favorites):
    with open(FAVORITES_FILE, 'w') as f:
        json.dump(favorites, f, indent=2)

def convert_currency(from_currency, to_currency, amount):
    if from_currency not in EXCHANGE_RATES or to_currency not in EXCHANGE_RATES[from_currency]:
        raise ValueError(f"Exchange rate for {from_currency} to {to_currency} not available.")
    rate = EXCHANGE_RATES[from_currency][to_currency]
    result = amount * rate
    history = load_history()
    history.append({
        'from': from_currency,
        'to': to_currency,
        'amount': amount,
        'result': round(result, 2),
        'rate': rate
    })
    save_history(history)
    return result, rate

def display_history():
    history = load_history()
    if not history:
        console.print(Panel("No conversion history found.", title="History", border_style="yellow"))
        return
    table = Table(title="Conversion History")
    table.add_column("From", style="cyan", no_wrap=True)
    table.add_column("To", style="cyan", no_wrap=True)
    table.add_column("Amount", style="green")
    table.add_column("Result", style="green")
    table.add_column("Rate", style="magenta")
    for entry in history[-10:]:  # Show last 10
        table.add_row(entry['from'], entry['to'], str(entry['amount']), str(entry['result']), str(entry['rate']))
    console.print(table)

def display_rates():
    with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}")) as progress:
        task = progress.add_task("Fetching rates...", total=1)
        # Simulate progress
        progress.update(task, advance=1)
    table = Table(title="Exchange Rates (Base: USD)")
    table.add_column("Currency", style="cyan", no_wrap=True)
    table.add_column("Rate to USD", style="green")
    for currency, rates in EXCHANGE_RATES.items():
        if 'USD' in rates:
            table.add_row(currency, str(rates['USD']))
    console.print(table)

def manage_favorites(args):
    favorites = load_favorites()
    if args.add:
        if args.add not in EXCHANGE_RATES:
            console.print(f"[bold red]Error: Currency {args.add} not supported.[/bold red]")
            return
        if args.add not in favorites:
            favorites.append(args.add)
            save_favorites(favorites)
            console.print(f"[bold green]Added {args.add} to favorites.[/bold green]")
        else:
            console.print(f"[yellow]{args.add} is already in favorites.[/yellow]")
    elif args.remove:
        if args.remove in favorites:
            favorites.remove(args.remove)
            save_favorites(favorites)
            console.print(f"[bold green]Removed {args.remove} from favorites.[/bold green]")
        else:
            console.print(f"[yellow]{args.remove} not in favorites.[/yellow]")
    elif args.list:
        if not favorites:
            console.print(Panel("No favorite currencies.", title="Favorites", border_style="yellow"))
        else:
            table = Table(title="Favorite Currencies")
            table.add_column("Currency", style="cyan")
            for fav in favorites:
                table.add_row(fav)
            console.print(table)

def main():
    parser = argparse.ArgumentParser(
        description="Convert currencies with mock exchange rates",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )

    subparsers = parser.add_subparsers(dest='command', help='Available commands')

    # Convert command
    convert_parser = subparsers.add_parser('convert', help='Convert currency')
    convert_parser.add_argument('--from', '-f', dest='from_currency', required=True, help='From currency')
    convert_parser.add_argument('--to', '-t', dest='to_currency', required=True, help='To currency')
    convert_parser.add_argument('--amount', '-a', type=float, required=True, help='Amount to convert')

    # History command
    history_parser = subparsers.add_parser('history', help='Show conversion history')

    # Rates command
    rates_parser = subparsers.add_parser('rates', help='Display exchange rates table')

    # Favorites command
    favorites_parser = subparsers.add_parser('favorites', help='Manage favorite currencies')
    favorites_parser.add_argument('--add', help='Add currency to favorites')
    favorites_parser.add_argument('--remove', help='Remove currency from favorites')
    favorites_parser.add_argument('--list', action='store_true', help='List favorite currencies')

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return

    try:
        if args.command == 'convert':
            with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}")) as progress:
                task = progress.add_task("Converting...", total=1)
                result, rate = convert_currency(args.from_currency.upper(), args.to_currency.upper(), args.amount)
                progress.update(task, advance=1)
            console.print(Panel(f"{args.amount} {args.from_currency.upper()} = {round(result, 2)} {args.to_currency.upper()} (Rate: {rate})",
                                title="Conversion Result", border_style="green"))
        elif args.command == 'history':
            display_history()
        elif args.command == 'rates':
            display_rates()
        elif args.command == 'favorites':
            manage_favorites(args)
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
        console.print(f"[bold red]Error: {e}[/bold red]")