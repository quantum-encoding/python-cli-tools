#!/usr/bin/env python3
"""
Universal Unit Converter - Convert between various units of length, weight, and temperature.

This tool allows you to convert between units in the categories of length, weight, and temperature.
It supports multiple units, displays conversion formulas, and maintains a history of conversions.

Features:
- Convert between units in length (e.g., meters, feet), weight (e.g., kilograms, pounds), and temperature (e.g., Celsius, Fahrenheit).
- Display conversion formulas.
- View and manage conversion history.

Usage:
    python unit-converter.py <value> <from_unit> <to_unit> [--formula] [--history]
    python unit-converter.py --list-units
    python unit-converter.py --clear-history
    python unit-converter.py --help

Examples:
    python unit-converter.py 100 meters feet
    python unit-converter.py 32 celsius fahrenheit --formula
    python unit-converter.py --list-units
    python unit-converter.py --clear-history
"""

import argparse
import json
import os
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.table import Table
from rich.panel import Panel
from rich import print as rprint

console = Console()

# Unit conversion data
LENGTH_UNITS = {
    'meters': 1.0,
    'feet': 3.28084,
    'inches': 39.3701,
    'kilometers': 0.001,
    'miles': 0.000621371,
    'centimeters': 100.0,
    'millimeters': 1000.0,
    'yards': 1.09361
}

WEIGHT_UNITS = {
    'kilograms': 1.0,
    'grams': 1000.0,
    'pounds': 2.20462,
    'ounces': 35.274,
    'tons': 0.00110231,
    'milligrams': 1000000.0
}

TEMP_UNITS = ['celsius', 'fahrenheit', 'kelvin']

HISTORY_FILE = 'conversion_history.json'

def load_history():
    if os.path.exists(HISTORY_FILE):
        with open(HISTORY_FILE, 'r') as f:
            return json.load(f)
    return []

def save_history(history):
    with open(HISTORY_FILE, 'w') as f:
        json.dump(history, f, indent=4)

def convert_length(value, from_unit, to_unit):
    if from_unit not in LENGTH_UNITS or to_unit not in LENGTH_UNITS:
        raise ValueError(f"Invalid length units: {from_unit} or {to_unit}")
    base_value = value / LENGTH_UNITS[from_unit]
    converted = base_value * LENGTH_UNITS[to_unit]
    formula = f"{value} {from_unit} = {value} / {LENGTH_UNITS[from_unit]} * {LENGTH_UNITS[to_unit]} = {converted:.4f} {to_unit}"
    return converted, formula

def convert_weight(value, from_unit, to_unit):
    if from_unit not in WEIGHT_UNITS or to_unit not in WEIGHT_UNITS:
        raise ValueError(f"Invalid weight units: {from_unit} or {to_unit}")
    base_value = value / WEIGHT_UNITS[from_unit]
    converted = base_value * WEIGHT_UNITS[to_unit]
    formula = f"{value} {from_unit} = {value} / {WEIGHT_UNITS[from_unit]} * {WEIGHT_UNITS[to_unit]} = {converted:.4f} {to_unit}"
    return converted, formula

def convert_temperature(value, from_unit, to_unit):
    if from_unit not in TEMP_UNITS or to_unit not in TEMP_UNITS:
        raise ValueError(f"Invalid temperature units: {from_unit} or {to_unit}")
    if from_unit == to_unit:
        return value, f"{value} {from_unit} = {value} {to_unit}"
    
    # Convert to Celsius first
    if from_unit == 'celsius':
        celsius = value
    elif from_unit == 'fahrenheit':
        celsius = (value - 32) * 5/9
    elif from_unit == 'kelvin':
        celsius = value - 273.15
    
    # Convert to target unit
    if to_unit == 'celsius':
        converted = celsius
        formula = f"{value} {from_unit} -> Celsius = {celsius:.2f} -> {converted:.2f} {to_unit}"
    elif to_unit == 'fahrenheit':
        converted = (celsius * 9/5) + 32
        formula = f"{value} {from_unit} -> Celsius = {celsius:.2f} -> {converted:.2f} {to_unit}"
    elif to_unit == 'kelvin':
        converted = celsius + 273.15
        formula = f"{value} {from_unit} -> Celsius = {celsius:.2f} -> {converted:.2f} {to_unit}"
    
    return converted, formula

def convert(value, from_unit, to_unit):
    from_unit_lower = from_unit.lower()
    to_unit_lower = to_unit.lower()
    
    if from_unit_lower in LENGTH_UNITS and to_unit_lower in LENGTH_UNITS:
        return convert_length(value, from_unit_lower, to_unit_lower)
    elif from_unit_lower in WEIGHT_UNITS and to_unit_lower in WEIGHT_UNITS:
        return convert_weight(value, from_unit_lower, to_unit_lower)
    elif from_unit_lower in TEMP_UNITS and to_unit_lower in TEMP_UNITS:
        return convert_temperature(value, from_unit_lower, to_unit_lower)
    else:
        raise ValueError("Units are not in the same category or not supported.")

def list_units():
    table = Table(title="Available Units")
    table.add_column("Category", style="cyan", no_wrap=True)
    table.add_column("Units", style="green")
    
    length_str = ", ".join(LENGTH_UNITS.keys())
    weight_str = ", ".join(WEIGHT_UNITS.keys())
    temp_str = ", ".join(TEMP_UNITS)
    
    table.add_row("Length", length_str)
    table.add_row("Weight", weight_str)
    table.add_row("Temperature", temp_str)
    
    console.print(table)

def show_history():
    with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"), transient=True) as progress:
        task = progress.add_task("Loading history...", total=1)
        history = load_history()
        progress.update(task, advance=1)
    
    if not history:
        console.print(Panel("No conversion history found.", title="History", border_style="yellow"))
        return
    
    table = Table(title="Conversion History")
    table.add_column("From", style="cyan")
    table.add_column("To", style="green")
    table.add_column("Result", style="magenta")
    
    for entry in history[-10:]:  # Show last 10
        table.add_row(f"{entry['value']} {entry['from_unit']}", f"{entry['to_unit']}", f"{entry['result']:.4f}")
    
    console.print(table)

def clear_history():
    if os.path.exists(HISTORY_FILE):
        os.remove(HISTORY_FILE)
        console.print("[bold green]History cleared![/bold green]")
    else:
        console.print("[yellow]No history file to clear.[/yellow]")

def main():
    parser = argparse.ArgumentParser(
        description="Universal Unit Converter - Convert between various units",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python unit-converter.py 100 meters feet
  python unit-converter.py 32 celsius fahrenheit --formula
  python unit-converter.py --list-units
  python unit-converter.py --clear-history
        """
    )
    
    parser.add_argument('value', nargs='?', type=float, help='Value to convert')
    parser.add_argument('from_unit', nargs='?', help='Unit to convert from')
    parser.add_argument('to_unit', nargs='?', help='Unit to convert to')
    parser.add_argument('--formula', action='store_true', help='Show conversion formula')
    parser.add_argument('--list-units', action='store_true', help='List all available units')
    parser.add_argument('--history', action='store_true', help='Show conversion history')
    parser.add_argument('--clear-history', action='store_true', help='Clear conversion history')
    
    args = parser.parse_args()
    
    if args.list_units:
        list_units()
        return
    
    if args.history:
        show_history()
        return
    
    if args.clear_history:
        clear_history()
        return
    
    if not all([args.value, args.from_unit, args.to_unit]):
        parser.error("Value, from_unit, and to_unit are required for conversion.")
    
    try:
        with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"), transient=True) as progress:
            task = progress.add_task("Converting...", total=1)
            result, formula = convert(args.value, args.from_unit, args.to_unit)
            progress.update(task, advance=1)
        
        console.print(Panel(f"[bold green]{args.value} {args.from_unit} = {result:.4f} {args.to_unit}[/bold green]", title="Conversion Result", border_style="green"))
        
        if args.formula:
            console.print(Panel(formula, title="Formula", border_style="blue"))
        
        # Save to history
        history = load_history()
        history.append({
            'value': args.value,
            'from_unit': args.from_unit,
            'to_unit': args.to_unit,
            'result': result,
            'formula': formula
        })
        save_history(history)
        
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