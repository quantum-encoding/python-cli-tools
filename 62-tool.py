#!/usr/bin/env python3
"""
Weather Forecast CLI - Get weather forecast in terminal (mock data)

Description: This tool provides a 7-day weather forecast for specified cities using mock data.
It displays beautiful colored output with icons and allows exporting the data to JSON or CSV.

Usage:
    python weather-cli.py [options]

Examples:
    # Get forecast for New York
    python weather-cli.py --city "New York"

    # Get forecast for multiple cities
    python weather-cli.py --city "London" --city "Paris"

    # Get forecast for comma-separated cities
    python weather-cli.py --cities "Tokyo,Paris"

    # Get forecast and export to JSON
    python weather-cli.py --cities "Sydney" --export forecast.json

    # Get forecast and export to CSV
    python weather-cli.py --cities "Sydney" --export forecast.csv --format csv

    # Get 5-day forecast
    python weather-cli.py --city "Berlin" --days 5
"""

import argparse
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich import print as rprint
import random
import datetime
import json
import csv
import time

console = Console()

WEATHER_CONDITIONS = {
    "Sunny": "☀️",
    "Cloudy": "☁️",
    "Rainy": "🌧️",
    "Snowy": "❄️",
    "Windy": "💨",
    "Stormy": "⛈️"
}

def generate_forecast(city, days=7):
    """Generate mock weather forecast for a city."""
    forecast = []
    base_date = datetime.date.today()
    for i in range(days):
        date = base_date + datetime.timedelta(days=i)
        condition = random.choice(list(WEATHER_CONDITIONS.keys()))
        icon = WEATHER_CONDITIONS[condition]
        temp_min = random.randint(10, 20)
        temp_max = random.randint(21, 35)
        forecast.append({
            "date": date.isoformat(),
            "condition": condition,
            "icon": icon,
            "temp_min": temp_min,
            "temp_max": temp_max
        })
    return forecast

def display_forecast(city, forecast):
    """Display the forecast in a rich table."""
    table = Table(title=f"Weather Forecast for {city}")
    table.add_column("Date", style="cyan", no_wrap=True)
    table.add_column("Condition", style="magenta")
    table.add_column("Icon", style="yellow")
    table.add_column("Temp Min (°C)", style="blue")
    table.add_column("Temp Max (°C)", style="red")
    for day in forecast:
        table.add_row(
            day["date"],
            day["condition"],
            day["icon"],
            str(day["temp_min"]),
            str(day["temp_max"])
        )
    console.print(table)

def export_forecast(cities_forecast, filename, format_type):
    """Export the forecast data to a file."""
    if format_type.lower() == 'json':
        with open(filename, 'w') as f:
            json.dump(cities_forecast, f, indent=4)
    elif format_type.lower() == 'csv':
        with open(filename, 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['City', 'Date', 'Condition', 'Icon', 'Temp Min', 'Temp Max'])
            for city, forecast in cities_forecast.items():
                for day in forecast:
                    writer.writerow([city, day['date'], day['condition'], day['icon'], day['temp_min'], day['temp_max']])
    else:
        raise ValueError("Unsupported format. Use 'json' or 'csv'.")

def main():
    parser = argparse.ArgumentParser(
        description="Get weather forecast in terminal (mock data)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )
    parser.add_argument('--city', action='append', help='City name (can be used multiple times)')
    parser.add_argument('--cities', help='Comma-separated list of cities')
    parser.add_argument('--days', type=int, default=7, help='Number of days for forecast (default: 7)')
    parser.add_argument('--export', help='Export filename')
    parser.add_argument('--format', choices=['json', 'csv'], default='json', help='Export format (default: json)')

    args = parser.parse_args()

    cities = []
    if args.city:
        cities.extend(args.city)
    if args.cities:
        cities.extend([c.strip() for c in args.cities.split(',')])
    if not cities:
        console.print("[bold red]Error: No cities specified. Use --city or --cities.[/bold red]")
        return

    # Remove duplicates and validate days
    cities = list(set(cities))
    if args.days < 1 or args.days > 14:
        console.print("[bold red]Error: Days must be between 1 and 14.[/bold red]")
        return

    cities_forecast = {}
    with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"), console=console) as progress:
        task = progress.add_task("Generating forecasts...", total=len(cities))
        for city in cities:
            time.sleep(0.5)  # Simulate processing time
            forecast = generate_forecast(city, args.days)
            cities_forecast[city] = forecast
            progress.update(task, advance=1)

    # Display forecasts
    for city, forecast in cities_forecast.items():
        display_forecast(city, forecast)
        console.print()  # Blank line between cities

    if args.export:
        try:
            export_forecast(cities_forecast, args.export, args.format)
            console.print(f"[bold green]Forecast exported to {args.export}[/bold green]")
        except Exception as e:
            console.print(f"[bold red]Export error: {e}[/bold red]")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user[/yellow]")
    except Exception as e:
        console.print(f"[bold red]Error: {e}[/bold red]")