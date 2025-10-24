#!/usr/bin/env python3
"""
Cron Expression Parser - Parse and explain cron expressions

This tool allows you to parse, validate, and calculate next run times for cron expressions.
Cron expressions are strings consisting of five fields: minute, hour, day of month, month, and day of week.
Each field can contain specific values, ranges, lists, or wildcards (*).

Supported cron syntax:
- * : Any value
- , : Value list separator (e.g., 1,3,5)
- - : Range of values (e.g., 1-5)
- / : Step values (e.g., */5 or 1-10/2)
- ? : No specific value (not used here, as we support standard cron)

Examples:
    # Validate a cron expression
    python cron-parser.py validate "0 12 * * 1-5"

    # Parse a cron expression
    python cron-parser.py parse "*/15 9-17 * * 1-5"

    # Get next 5 run times
    python cron-parser.py next "0 9 * * 1" --count 5

    # Show examples
    python cron-parser.py examples

Usage:
    python cron-parser.py <command> [options]

Commands:
    validate <expression>  Validate if the cron expression is syntactically correct
    parse <expression>     Parse and explain the cron expression components
    next <expression>      Calculate and display next run times
    examples               Show example cron expressions with explanations

Options:
    --count N              Number of next runs to display (default: 10)
    --start DATETIME       Start datetime for next runs (default: now, format: YYYY-MM-DD HH:MM:SS)
    -h, --help             Show this help message
"""

import argparse
import sys
from datetime import datetime, timedelta
from typing import List, Optional, Tuple
import re
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich import print as rprint

console = Console()

# Cron field ranges
FIELD_RANGES = {
    'minute': (0, 59),
    'hour': (0, 23),
    'day': (1, 31),
    'month': (1, 12),
    'weekday': (0, 6),  # 0=Sunday, 6=Saturday
}

# Month and weekday names
MONTH_NAMES = ['', 'Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
WEEKDAY_NAMES = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat']

def parse_cron_field(field: str, field_type: str) -> List[int]:
    """
    Parse a single cron field into a list of valid values.
    Supports *, ranges (1-5), lists (1,3,5), steps (*/2, 1-10/2).
    """
    min_val, max_val = FIELD_RANGES[field_type]
    values = set()

    if field == '*':
        return list(range(min_val, max_val + 1))

    parts = field.split('/')
    if len(parts) == 2:
        base, step = parts
        step = int(step)
    else:
        base = field
        step = 1

    if base == '*':
        base_values = list(range(min_val, max_val + 1))
    else:
        base_values = []
        subparts = base.split(',')
        for subpart in subparts:
            if '-' in subpart:
                start, end = map(int, subpart.split('-'))
                if start > end:
                    raise ValueError(f"Invalid range {start}-{end} in {field_type}")
                base_values.extend(range(start, end + 1))
            else:
                base_values.append(int(subpart))

    for val in base_values:
        if val < min_val or val > max_val:
            raise ValueError(f"Value {val} out of range for {field_type} ({min_val}-{max_val})")
        if (val - min_val) % step == 0:
            values.add(val)

    return sorted(list(values))

def parse_cron_expression(expression: str) -> dict:
    """
    Parse the full cron expression into its components.
    Returns a dict with 'minute', 'hour', 'day', 'month', 'weekday' as keys.
    """
    parts = expression.strip().split()
    if len(parts) != 5:
        raise ValueError("Cron expression must have exactly 5 fields: minute hour day month weekday")

    field_names = ['minute', 'hour', 'day', 'month', 'weekday']
    parsed = {}
    for name, part in zip(field_names, parts):
        parsed[name] = parse_cron_field(part, name)

    return parsed

def validate_cron_expression(expression: str) -> bool:
    """
    Validate if the cron expression is syntactically correct.
    Returns True if valid, raises ValueError if not.
    """
    try:
        parse_cron_expression(expression)
        return True
    except ValueError as e:
        raise ValueError(f"Invalid cron expression: {e}")

def explain_cron(parsed: dict) -> str:
    """
    Generate a human-readable explanation of the parsed cron expression.
    """
    explanations = []
    if parsed['minute'] == list(range(0, 60)):
        explanations.append("every minute")
    else:
        explanations.append(f"at minutes {', '.join(map(str, parsed['minute']))}")

    if parsed['hour'] == list(range(0, 24)):
        explanations.append("every hour")
    else:
        explanations.append(f"at hours {', '.join(map(str, parsed['hour']))}")

    if parsed['day'] == list(range(1, 32)):
        explanations.append("every day")
    else:
        explanations.append(f"on days {', '.join(map(str, parsed['day']))}")

    if parsed['month'] == list(range(1, 13)):
        explanations.append("every month")
    else:
        month_str = ', '.join([MONTH_NAMES[m] for m in parsed['month']])
        explanations.append(f"in months {month_str}")

    if parsed['weekday'] == list(range(0, 7)):
        explanations.append("every weekday")
    else:
        weekday_str = ', '.join([WEEKDAY_NAMES[w] for w in parsed['weekday']])
        explanations.append(f"on weekdays {weekday_str}")

    return "Runs " + ", ".join(explanations) + "."

def get_next_runs(expression: str, start: datetime, count: int) -> List[datetime]:
    """
    Calculate the next 'count' run times starting from 'start'.
    """
    parsed = parse_cron_expression(expression)
    runs = []
    current = start.replace(second=0, microsecond=0)

    with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"), console=console) as progress:
        task = progress.add_task("Calculating next runs...", total=count)

        while len(runs) < count:
            # Check if current time matches the cron
            if (current.minute in parsed['minute'] and
                current.hour in parsed['hour'] and
                current.day in parsed['day'] and
                current.month in parsed['month'] and
                current.weekday() in parsed['weekday']):
                runs.append(current)
                progress.update(task, advance=1)

            # Increment minute
            current += timedelta(minutes=1)

    return runs

def show_examples():
    """
    Display example cron expressions with explanations.
    """
    examples = [
        ("* * * * *", "Every minute"),
        ("0 * * * *", "Every hour at minute 0"),
        ("0 9 * * *", "Every day at 9:00 AM"),
        ("0 9 * * 1-5", "Every weekday (Mon-Fri) at 9:00 AM"),
        ("*/15 * * * *", "Every 15 minutes"),
        ("0 12 1 * *", "First day of every month at noon"),
        ("0 0 1 1 *", "January 1st at midnight"),
    ]

    table = Table(title="Cron Expression Examples", show_header=True, header_style="bold magenta")
    table.add_column("Expression", style="cyan", no_wrap=True)
    table.add_column("Description", style="green")

    for expr, desc in examples:
        table.add_row(expr, desc)

    console.print(table)

def main():
    parser = argparse.ArgumentParser(
        description="Cron Expression Parser - Parse and explain cron expressions",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )

    subparsers = parser.add_subparsers(dest='command', help='Available commands')

    # Validate command
    validate_parser = subparsers.add_parser('validate', help='Validate a cron expression')
    validate_parser.add_argument('expression', help='Cron expression to validate')

    # Parse command
    parse_parser = subparsers.add_parser('parse', help='Parse and explain a cron expression')
    parse_parser.add_argument('expression', help='Cron expression to parse')

    # Next command
    next_parser = subparsers.add_parser('next', help='Calculate next run times')
    next_parser.add_argument('expression', help='Cron expression')
    next_parser.add_argument('--count', type=int, default=10, help='Number of next runs to display (default: 10)')
    next_parser.add_argument('--start', help='Start datetime (YYYY-MM-DD HH:MM:SS), default: now')

    # Examples command
    subparsers.add_parser('examples', help='Show example cron expressions')

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return

    try:
        if args.command == 'validate':
            validate_cron_expression(args.expression)
            console.print(Panel("[bold green]✓ Valid cron expression![/bold green]", title="Validation Result", border_style="green"))

        elif args.command == 'parse':
            parsed = parse_cron_expression(args.expression)
            explanation = explain_cron(parsed)

            table = Table(title="Parsed Cron Expression", show_header=True, header_style="bold blue")
            table.add_column("Field", style="cyan")
            table.add_column("Values", style="yellow")

            for field in ['minute', 'hour', 'day', 'month', 'weekday']:
                values = parsed[field]
                if len(values) > 10:
                    val_str = f"{values[:5]} ... {values[-5:]} (total: {len(values)})"
                else:
                    val_str = ', '.join(map(str, values))
                table.add_column(field.capitalize(), style="yellow")
                table.add_row(field.capitalize(), val_str)

            console.print(table)
            console.print(Panel(explanation, title="Explanation", border_style="blue"))

        elif args.command == 'next':
            start = datetime.now()
            if args.start:
                try:
                    start = datetime.strptime(args.start, '%Y-%m-%d %H:%M:%S')
                except ValueError:
                    raise ValueError("Invalid start datetime format. Use YYYY-MM-DD HH:MM:SS")

            runs = get_next_runs(args.expression, start, args.count)

            table = Table(title=f"Next {args.count} Run Times", show_header=True, header_style="bold green")
            table.add_column("Run #", style="cyan")
            table.add_column("DateTime", style="green")

            for i, run in enumerate(runs, 1):
                table.add_row(str(i), run.strftime('%Y-%m-%d %H:%M:%S'))

            console.print(table)

        elif args.command == 'examples':
            show_examples()

    except ValueError as e:
        console.print(Panel(f"[bold red]Error: {e}[/bold red]", title="Validation Error", border_style="red"))
        sys.exit(1)

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user[/yellow]")
    except Exception as e:
        console.print(f"[bold red]Unexpected error: {e}[/bold red]")
        sys.exit(1)