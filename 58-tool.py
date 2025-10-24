#!/usr/bin/env python3
"""
Personal Expense Tracker

A command-line tool to track personal expenses with categories, date ranges, reports, and CSV export.
All data is stored in a local JSON file (expenses.json) for persistence.

Usage:
    python expense-tracker.py [command] [options]

Commands:
    add      Add a new expense
    list     List expenses with optional filters
    report   Generate a summary report
    export   Export expenses to CSV

Examples:
    # Add an expense
    python expense-tracker.py add --amount 50.00 --category food --description "Lunch at cafe" --date 2023-10-01

    # List all expenses
    python expense-tracker.py list

    # List expenses in a date range
    python expense-tracker.py list --start-date 2023-09-01 --end-date 2023-09-30

    # List expenses by category
    python expense-tracker.py list --category food

    # Generate a report
    python expense-tracker.py report

    # Export to CSV
    python expense-tracker.py export --output expenses.csv
"""

import argparse
import json
import os
import csv
from datetime import datetime, date
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn
from rich.table import Table
from rich.panel import Panel
from rich import print as rprint
from collections import defaultdict

console = Console()
DATA_FILE = "expenses.json"

def load_expenses():
    """Load expenses from JSON file."""
    if not os.path.exists(DATA_FILE):
        return []
    try:
        with open(DATA_FILE, 'r') as f:
            return json.load(f)
    except json.JSONDecodeError:
        console.print("[bold red]Error: Invalid JSON in data file. Starting fresh.[/bold red]")
        return []

def save_expenses(expenses):
    """Save expenses to JSON file."""
    with open(DATA_FILE, 'w') as f:
        json.dump(expenses, f, indent=4, default=str)

def add_expense(amount, category, description, expense_date):
    """Add a new expense."""
    expenses = load_expenses()
    expense = {
        "id": len(expenses) + 1,
        "amount": amount,
        "category": category.lower(),
        "description": description,
        "date": expense_date.isoformat()
    }
    expenses.append(expense)
    save_expenses(expenses)
    console.print(Panel(f"Expense added: {description} - ${amount:.2f} on {expense_date}", title="Success", border_style="green"))

def list_expenses(category=None, start_date=None, end_date=None):
    """List expenses with optional filters."""
    expenses = load_expenses()
    filtered = expenses

    if category:
        filtered = [e for e in filtered if e['category'] == category.lower()]

    if start_date:
        filtered = [e for e in filtered if datetime.fromisoformat(e['date']).date() >= start_date]

    if end_date:
        filtered = [e for e in filtered if datetime.fromisoformat(e['date']).date() <= end_date]

    if not filtered:
        console.print("[yellow]No expenses found matching the criteria.[/yellow]")
        return

    table = Table(title="Expenses")
    table.add_column("ID", style="cyan", justify="right")
    table.add_column("Date", style="magenta")
    table.add_column("Category", style="blue")
    table.add_column("Description", style="white")
    table.add_column("Amount", style="green", justify="right")

    for exp in sorted(filtered, key=lambda x: x['date'], reverse=True):
        table.add_row(
            str(exp['id']),
            exp['date'],
            exp['category'].capitalize(),
            exp['description'],
            f"${exp['amount']:.2f}"
        )

    console.print(table)

def generate_report():
    """Generate a summary report."""
    expenses = load_expenses()
    if not expenses:
        console.print("[yellow]No expenses to report.[/yellow]")
        return

    total = sum(e['amount'] for e in expenses)
    by_category = defaultdict(float)
    for e in expenses:
        by_category[e['category']] += e['amount']

    table = Table(title="Expense Report")
    table.add_column("Category", style="blue")
    table.add_column("Total", style="green", justify="right")
    table.add_column("Percentage", style="yellow", justify="right")

    for cat, amt in sorted(by_category.items()):
        pct = (amt / total) * 100
        table.add_row(cat.capitalize(), f"${amt:.2f}", f"{pct:.1f}%")

    table.add_row("Total", f"${total:.2f}", "100.0%")

    console.print(table)

def export_csv(output_file):
    """Export expenses to CSV."""
    expenses = load_expenses()
    if not expenses:
        console.print("[yellow]No expenses to export.[/yellow]")
        return

    with Progress(SpinnerColumn(), BarColumn(), TextColumn("[progress.description]{task.description}")) as progress:
        task = progress.add_task("Exporting to CSV...", total=len(expenses))
        with open(output_file, 'w', newline='') as csvfile:
            fieldnames = ['id', 'date', 'category', 'description', 'amount']
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()
            for exp in expenses:
                writer.writerow(exp)
                progress.update(task, advance=1)

    console.print(Panel(f"Exported {len(expenses)} expenses to {output_file}", title="Success", border_style="green"))

def main():
    parser = argparse.ArgumentParser(
        description="Personal Expense Tracker - Track expenses with categories and reports",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )

    subparsers = parser.add_subparsers(dest='command', help='Available commands')

    # Add command
    add_parser = subparsers.add_parser('add', help='Add a new expense')
    add_parser.add_argument('--amount', type=float, required=True, help='Expense amount')
    add_parser.add_argument('--category', required=True, help='Expense category')
    add_parser.add_argument('--description', required=True, help='Expense description')
    add_parser.add_argument('--date', type=lambda d: datetime.strptime(d, '%Y-%m-%d').date(), default=date.today(), help='Expense date (YYYY-MM-DD, default: today)')

    # List command
    list_parser = subparsers.add_parser('list', help='List expenses')
    list_parser.add_argument('--category', help='Filter by category')
    list_parser.add_argument('--start-date', type=lambda d: datetime.strptime(d, '%Y-%m-%d').date(), help='Start date (YYYY-MM-DD)')
    list_parser.add_argument('--end-date', type=lambda d: datetime.strptime(d, '%Y-%m-%d').date(), help='End date (YYYY-MM-DD)')

    # Report command
    report_parser = subparsers.add_parser('report', help='Generate a summary report')

    # Export command
    export_parser = subparsers.add_parser('export', help='Export expenses to CSV')
    export_parser.add_argument('--output', '-o', default='expenses.csv', help='Output CSV file (default: expenses.csv)')

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return

    if args.command == 'add':
        add_expense(args.amount, args.category, args.description, args.date)
    elif args.command == 'list':
        list_expenses(args.category, args.start_date, args.end_date)
    elif args.command == 'report':
        generate_report()
    elif args.command == 'export':
        export_csv(args.output)

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user[/yellow]")
    except Exception as e:
        console.print(f"[bold red]Error: {e}[/bold red]")