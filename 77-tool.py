#!/usr/bin/env python3
"""
API Request Builder - Build and test API requests interactively

This tool allows you to build, send, and test API requests with support for multiple HTTP methods,
authentication (basic and bearer), request history, and saving/loading requests to/from files.
It features an interactive mode for easy request construction and uses rich for beautiful colored output.

Usage:
    python api-requester.py --help
    python api-requester.py --interactive

Examples:
    # Start interactive mode
    python api-requester.py -i

    # In interactive mode:
    > set method POST
    > set url https://httpbin.org/post
    > set header Content-Type:application/json
    > set data {"key": "value"}
    > set auth bearer mytoken
    > send
    > history
    > save my_request.json
    > load my_request.json
    > quit

Features:
    - Multiple HTTP methods: GET, POST, PUT, DELETE, etc.
    - Authentication: Basic (username:password) and Bearer token
    - Request history: Automatically saves sent requests
    - Save/Load: Persist requests to JSON files
    - Beautiful output with colors, tables, and progress bars
    - Error handling with clear messages
"""

import argparse
import json
import os
import sys
import time
from typing import Dict, List, Optional

import requests
from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.table import Table

console = Console()
HISTORY_FILE = os.path.expanduser("~/.api_builder_history.json")


def load_history() -> List[Dict]:
    """Load request history from file."""
    if os.path.exists(HISTORY_FILE):
        try:
            with open(HISTORY_FILE, 'r') as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError):
            console.print("[yellow]Warning: Could not load history file[/yellow]")
    return []


def save_history(history: List[Dict]) -> None:
    """Save request history to file."""
    try:
        with open(HISTORY_FILE, 'w') as f:
            json.dump(history, f, indent=2)
    except IOError:
        console.print("[yellow]Warning: Could not save history file[/yellow]")


def send_request(method: str, url: str, headers: Optional[Dict] = None,
                 data: Optional[str] = None, auth: Optional[Dict] = None) -> Optional[requests.Response]:
    """Send HTTP request with progress indication."""
    # Prepare auth
    auth_req = None
    if auth:
        if auth['type'] == 'basic':
            auth_req = (auth['username'], auth['password'])
        elif auth['type'] == 'bearer':
            headers = headers or {}
            headers['Authorization'] = f"Bearer {auth['token']}"

    # Prepare data
    request_data = None
    if data:
        if isinstance(data, str):
            try:
                # Try to parse as JSON
                request_data = json.loads(data)
                headers = headers or {}
                headers['Content-Type'] = 'application/json'
            except json.JSONDecodeError:
                # Treat as form data or raw string
                request_data = data
        else:
            request_data = data

    with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}")) as progress:
        task = progress.add_task("Sending request...", total=None)
        try:
            resp = requests.request(
                method.upper(), url,
                headers=headers,
                data=request_data,
                auth=auth_req,
                timeout=30
            )
            progress.update(task, description="[green]Request completed[/green]")
            return resp
        except requests.RequestException as e:
            progress.update(task, description=f"[red]Request failed: {e}[/red]")
            return None


def print_response(resp: Optional[requests.Response]) -> None:
    """Print response in a beautiful panel."""
    if resp is None:
        console.print("[bold red]No response received[/bold red]")
        return

    color = "green" if resp.status_code < 400 else "red"
    title = f"Response (Status: {resp.status_code})"
    content = f"Headers:\n{dict(resp.headers)}\n\nBody:\n{resp.text}"
    console.print(Panel(content, title=title, border_style=color))


def show_history(history: List[Dict]) -> None:
    """Display request history in a table."""
    if not history:
        console.print("[yellow]No history available[/yellow]")
        return

    table = Table(title="Request History (Last 10)")
    table.add_column("Index", style="cyan", justify="right")
    table.add_column("Method", style="green")
    table.add_column("URL", style="yellow")
    table.add_column("Status", style="magenta")
    table.add_column("Timestamp", style="blue")

    for i, entry in enumerate(history[-10:]):
        timestamp = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(entry.get('timestamp', 0)))
        table.add_row(
            str(len(history) - 10 + i if len(history) > 10 else i),
            entry.get('method', ''),
            entry.get('url', ''),
            str(entry.get('status', '')),
            timestamp
        )
    console.print(table)


def interactive_mode() -> None:
    """Run the interactive request builder."""
    current_request = {
        'method': 'GET',
        'url': '',
        'headers': {},
        'data': None,
        'auth': None
    }
    history = load_history()

    console.print(Panel(
        "Welcome to API Request Builder!\n\n"
        "Available commands:\n"
        "  set method <METHOD>          - Set HTTP method (GET, POST, etc.)\n"
        "  set url <URL>                - Set request URL\n"
        "  set header <KEY>:<VALUE>     - Add a header\n"
        "  set data <DATA>              - Set request body (JSON string or raw data)\n"
        "  set auth basic <USER>:<PASS> - Set basic authentication\n"
        "  set auth bearer <TOKEN>      - Set bearer token authentication\n"
        "  send                         - Send the current request\n"
        "  history                      - Show request history\n"
        "  save <FILE>                  - Save current request to JSON file\n"
        "  load <FILE>                  - Load request from JSON file\n"
        "  show                         - Show current request configuration\n"
        "  quit                         - Exit interactive mode",
        title="[bold cyan]API Request Builder Interactive Mode[/bold cyan]",
        border_style="cyan"
    ))

    while True:
        try:
            cmd_input = input("> ").strip()
            if not cmd_input:
                continue

            parts = cmd_input.split(maxsplit=2)
            cmd = parts[0].lower()

            if cmd == 'set':
                if len(parts) < 3:
                    console.print("[red]Usage: set <key> <value>[/red]")
                    continue
                key = parts[1].lower()
                value = parts[2]

                if key == 'method':
                    current_request['method'] = value.upper()
                    console.print(f"[green]Method set to {value.upper()}[/green]")
                elif key == 'url':
                    current_request['url'] = value
                    console.print(f"[green]URL set to {value}[/green]")
                elif key == 'header':
                    if ':' not in value:
                        console.print("[red]Header format: key:value[/red]")
                        continue
                    header_key, header_value = value.split(':', 1)
                    current_request['headers'][header_key.strip()] = header_value.strip()
                    console.print(f"[green]Header added: {header_key.strip()}: {header_value.strip()}[/green]")
                elif key == 'data':
                    current_request['data'] = value
                    console.print("[green]Data set[/green]")
                elif key == 'auth':
                    auth_parts = value.split(maxsplit=1)
                    if len(auth_parts) < 2:
                        console.print("[red]Usage: set auth <type> <credentials>[/red]")
                        continue
                    auth_type = auth_parts[0].lower()
                    auth_value = auth_parts[1]
                    if auth_type == 'basic':
                        if ':' not in auth_value:
                            console.print("[red]Basic auth format: username:password[/red]")
                            continue
                        username, password = auth_value.split(':', 1)
                        current_request['auth'] = {
                            'type': 'basic',
                            'username': username.strip(),
                            'password': password.strip()
                        }
                        console.print("[green]Basic auth set[/green]")
                    elif auth_type == 'bearer':
                        current_request['auth'] = {
                            'type': 'bearer',
                            'token': auth_value.strip()
                        }
                        console.print("[green]Bearer auth set[/green]")
                    else:
                        console.print("[red]Supported auth types: basic, bearer[/red]")
                else:
                    console.print(f"[red]Unknown key: {key}[/red]")

            elif cmd == 'send':
                if not current_request['url']:
                    console.print("[red]URL not set. Use 'set url <URL>'[/red]")
                    continue
                console.print(f"[cyan]Sending {current_request['method']} request to {current_request['url']}[/cyan]")
                resp = send_request(**current_request)
                print_response(resp)
                if resp:
                    history_entry = {
                        **current_request,
                        'timestamp': time.time(),
                        'status': resp.status_code
                    }
                    history.append(history_entry)
                    save_history(history)
                    console.print("[green]Request added to history[/green]")

            elif cmd == 'history':
                show_history(history)

            elif cmd == 'save':
                if len(parts) < 2:
                    console.print("[red]Usage: save <filename>[/red]")
                    continue
                filename = parts[1]
                try:
                    with open(filename, 'w') as f:
                        json.dump(current_request, f, indent=2)
                    console.print(f"[green]Request saved to {filename}[/green]")
                except IOError as e:
                    console.print(f"[red]Error saving file: {e}[/red]")

            elif cmd == 'load':
                if len(parts) < 2:
                    console.print("[red]Usage: load <filename>[/red]")
                    continue
                filename = parts[1]
                if not os.path.exists(filename):
                    console.print("[red]File not found[/red]")
                    continue
                try:
                    with open(filename, 'r') as f:
                        loaded = json.load(f)
                    current_request.update(loaded)
                    console.print(f"[green]Request loaded from {filename}[/green]")
                except (json.JSONDecodeError, IOError) as e:
                    console.print(f"[red]Error loading file: {e}[/red]")

            elif cmd == 'show':
                config = "\n".join([
                    f"Method: {current_request['method']}",
                    f"URL: {current_request['url']}",
                    f"Headers: {current_request['headers']}",
                    f"Data: {current_request['data']}",
                    f"Auth: {current_request['auth']}"
                ])
                console.print(Panel(config, title="Current Request Configuration", border_style="blue"))

            elif cmd == 'quit':
                console.print("[yellow]Goodbye![/yellow]")
                break

            else:
                console.print(f"[red]Unknown command: {cmd}. Type 'help' or see the panel above.[/red]")

        except KeyboardInterrupt:
            console.print("\n[yellow]Interrupted. Type 'quit' to exit.[/yellow]")
        except EOFError:
            console.print("\n[yellow]EOF received. Exiting.[/yellow]")
            break
        except Exception as e:
            console.print(f"[red]Unexpected error: {e}[/red]")


def main():
    parser = argparse.ArgumentParser(
        description="API Request Builder - Build and test API requests interactively",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__.split('Usage:')[1]  # Include examples from docstring
    )
    parser.add_argument(
        '--interactive', '-i',
        action='store_true',
        help='Run in interactive mode (default if no other arguments)'
    )

    args = parser.parse_args()

    # If no arguments or --interactive, enter interactive mode
    if args.interactive or len(sys.argv) == 1:
        interactive_mode()
    else:
        console.print("[yellow]Use --interactive to enter interactive mode[/yellow]")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user[/yellow]")
    except Exception as e:
        console.print(f"[bold red]Fatal error: {e}[/bold red]")
        sys.exit(1)