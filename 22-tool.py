#!/usr/bin/env python3
"""
HTTP Request Tester - Test HTTP endpoints with various methods

This tool allows you to send HTTP requests to endpoints with various methods,
custom headers, authentication, and formatted response output.

Usage:
    python http-tester.py [options] URL

Examples:
    # Simple GET request
    python http-tester.py https://httpbin.org/get

    # POST with JSON data
    python http-tester.py --method POST --json '{"key": "value"}' https://httpbin.org/post

    # With headers and basic auth
    python http-tester.py --method GET --header "Accept: application/json" --auth user:pass https://api.example.com/data

    # With bearer token and custom timeout
    python http-tester.py --method GET --token abc123 --timeout 10 https://api.example.com/data

    # Output only headers
    python http-tester.py --output headers https://httpbin.org/get

    # Verbose output with all details
    python http-tester.py --verbose https://httpbin.org/get
"""

import argparse
import json
from typing import Optional

import requests
from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.table import Table
from rich import print as rprint


console = Console()


def main():
    parser = argparse.ArgumentParser(
        description="Test HTTP endpoints with various methods",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )

    parser.add_argument("url", help="The URL to test")
    parser.add_argument(
        "--method",
        choices=["GET", "POST", "PUT", "DELETE", "PATCH", "HEAD", "OPTIONS"],
        default="GET",
        help="HTTP method to use (default: GET)",
    )
    parser.add_argument(
        "--header",
        action="append",
        help="Header in 'Key: Value' format. Can be used multiple times.",
    )
    parser.add_argument("--auth", help="Basic auth in 'user:pass' format")
    parser.add_argument("--token", help="Bearer token for Authorization header")
    parser.add_argument("--data", help="Request body data")
    parser.add_argument("--json", help="Request body as JSON string")
    parser.add_argument(
        "--output",
        choices=["pretty", "json", "headers"],
        default="pretty",
        help="Output format (default: pretty)",
    )
    parser.add_argument(
        "--timeout", type=int, default=30, help="Request timeout in seconds (default: 30)"
    )
    parser.add_argument(
        "--verbose", "-v", action="store_true", help="Show detailed request information"
    )

    args = parser.parse_args()

    # Build headers
    headers = {}
    if args.header:
        for h in args.header:
            if ":" not in h:
                console.print(f"[bold red]Error: Invalid header format: {h}[/bold red]")
                return
            key, value = h.split(":", 1)
            headers[key.strip()] = value.strip()
    if args.token:
        headers["Authorization"] = f"Bearer {args.token}"

    # Build auth
    auth = None
    if args.auth:
        if ":" not in args.auth:
            console.print(f"[bold red]Error: Invalid auth format: {args.auth}[/bold red]")
            return
        user, passwd = args.auth.split(":", 1)
        auth = requests.auth.HTTPBasicAuth(user, passwd)

    # Build data
    data = None
    if args.data:
        data = args.data
    elif args.json:
        try:
            data = json.loads(args.json)
        except json.JSONDecodeError as e:
            console.print(f"[bold red]Error: Invalid JSON: {e}[/bold red]")
            return

    # Verbose output
    if args.verbose:
        console.print(Panel.fit(f"[bold cyan]Request Details[/bold cyan]\n"
                                f"URL: {args.url}\n"
                                f"Method: {args.method}\n"
                                f"Headers: {headers}\n"
                                f"Auth: {'Yes' if auth else 'No'}\n"
                                f"Data: {data}\n"
                                f"Timeout: {args.timeout}s", title="Verbose"))

    # Send request with progress
    with Progress(
        SpinnerColumn(),
        TextColumn("[bold cyan]Sending {task.fields[method]} request to {task.fields[url]}...[/bold cyan]"),
        console=console,
    ) as progress:
        task = progress.add_task("", total=None, method=args.method, url=args.url)
        try:
            response = requests.request(
                args.method,
                args.url,
                headers=headers,
                auth=auth,
                data=data,
                timeout=args.timeout,
            )
            progress.update(task, completed=True)
        except requests.exceptions.RequestException as e:
            progress.update(task, completed=True)
            console.print(f"[bold red]Request failed: {e}[/bold red]")
            return

    # Output response
    if args.output == "pretty":
        # Status
        status_color = "green" if response.status_code < 400 else "red"
        console.print(f"[bold {status_color}]Status: {response.status_code} {response.reason}[/bold {status_color}]")

        # Headers table
        if response.headers:
            table = Table(title="Response Headers")
            table.add_column("Header", style="cyan", no_wrap=True)
            table.add_column("Value", style="green")
            for k, v in response.headers.items():
                table.add_row(k, v)
            console.print(table)

        # Body
        if response.text:
            try:
                body_json = response.json()
                body_str = json.dumps(body_json, indent=2)
                console.print(Panel.fit(body_str, title="Response Body (JSON)", border_style="blue"))
            except json.JSONDecodeError:
                console.print(Panel.fit(response.text, title="Response Body", border_style="blue"))
        else:
            console.print("[dim]No response body[/dim]")

    elif args.output == "json":
        try:
            rprint(json.dumps(response.json(), indent=2))
        except json.JSONDecodeError:
            rprint(response.text)

    elif args.output == "headers":
        for k, v in response.headers.items():
            console.print(f"{k}: {v}")

    console.print("[bold green]✓ Request completed![/bold green]")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user[/yellow]")
    except Exception as e:
        console.print(f"[bold red]Unexpected error: {e}[/bold red]")