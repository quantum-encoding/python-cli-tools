#!/usr/bin/env python3
"""
JSON API Mock Server - Create mock REST API from JSON files

This tool creates a mock REST API server from JSON files in a specified directory.
Each .json file (except custom_routes.json) represents a resource with auto-generated CRUD endpoints.
Custom routes can be defined in custom_routes.json.

Features:
- Auto CRUD: Automatically generates GET, POST, PUT, DELETE endpoints for each resource.
- Custom routes: Define additional routes in custom_routes.json (list of {"method": "GET", "path": "/custom", "response": {...}}).
- Delay simulation: Add configurable delay to all responses.
- CORS: Enable CORS headers for cross-origin requests.

Usage:
    python json-api-mocker.py --directory /path/to/json/files --port 5000 --delay 0.5 --cors

Examples:
    python json-api-mocker.py --directory ./data --help
    python json-api-mocker.py -d ./mocks -p 8080 -delay 1 --cors
    python json-api-mocker.py --directory /home/user/api_mocks --host 127.0.0.1 --verbose
"""

import argparse
import json
import os
import time
from flask import Flask, request, jsonify
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn
from rich.table import Table
from rich.panel import Panel
from rich import print as rprint

console = Console()

def load_data(directory):
    """Load JSON data from files in the directory, excluding custom_routes.json."""
    data = {}
    files = [f for f in os.listdir(directory) if f.endswith('.json') and f != 'custom_routes.json']
    if not files:
        raise ValueError("No JSON files found in directory (excluding custom_routes.json)")
    with Progress(SpinnerColumn(), BarColumn(), TextColumn("[progress.description]{task.description}")) as progress:
        task = progress.add_task("Loading JSON files...", total=len(files))
        for f in files:
            path = os.path.join(directory, f)
            with open(path, 'r') as file:
                resource = f[:-5]  # Remove .json extension
                try:
                    data[resource] = json.load(file)
                    if not isinstance(data[resource], list):
                        console.print(f"[yellow]Warning: {resource}.json is not a list, treating as single object[/yellow]")
                        data[resource] = [data[resource]]
                except json.JSONDecodeError as e:
                    raise ValueError(f"Invalid JSON in {f}: {e}")
            progress.update(task, advance=1)
    return data

def load_custom_routes(directory):
    """Load custom routes from custom_routes.json if it exists."""
    path = os.path.join(directory, 'custom_routes.json')
    if os.path.exists(path):
        try:
            with open(path, 'r') as f:
                routes = json.load(f)
                if not isinstance(routes, list):
                    raise ValueError("custom_routes.json must be a list of route objects")
                return routes
        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid JSON in custom_routes.json: {e}")
    return []

def setup_app(data, custom_routes, delay, cors):
    """Set up the Flask app with routes for data and custom routes."""
    app = Flask(__name__)

    @app.after_request
    def add_cors(response):
        if cors:
            response.headers['Access-Control-Allow-Origin'] = '*'
            response.headers['Access-Control-Allow-Headers'] = 'Content-Type, Authorization'
            response.headers['Access-Control-Allow-Methods'] = 'GET, POST, PUT, DELETE, OPTIONS'
        return response

    @app.route('/', methods=['GET'])
    def index():
        time.sleep(delay)
        resources = list(data.keys())
        return jsonify({"message": "JSON API Mock Server", "resources": resources})

    # Auto CRUD for each resource
    for resource, items in data.items():
        # Ensure items is a list of dicts
        if not isinstance(items, list):
            items = [items]

        def make_crud(res=resource, lst=items):
            @app.route(f'/{res}', methods=['GET'])
            def get_all():
                time.sleep(delay)
                return jsonify(lst)

            @app.route(f'/{res}', methods=['POST'])
            def create():
                time.sleep(delay)
                try:
                    item = request.get_json()
                    if not isinstance(item, dict):
                        return jsonify({"error": "Request body must be a JSON object"}), 400
                    # Assign ID if not present
                    if 'id' not in item:
                        ids = [i.get('id', 0) for i in lst if isinstance(i, dict)]
                        item['id'] = max(ids) + 1 if ids else 1
                    lst.append(item)
                    return jsonify(item), 201
                except Exception as e:
                    return jsonify({"error": str(e)}), 400

            @app.route(f'/{res}/<int:item_id>', methods=['GET'])
            def get_one(item_id):
                time.sleep(delay)
                for item in lst:
                    if isinstance(item, dict) and item.get('id') == item_id:
                        return jsonify(item)
                return jsonify({"error": "Not found"}), 404

            @app.route(f'/{res}/<int:item_id>', methods=['PUT'])
            def update(item_id):
                time.sleep(delay)
                try:
                    new_item = request.get_json()
                    if not isinstance(new_item, dict):
                        return jsonify({"error": "Request body must be a JSON object"}), 400
                    for i, item in enumerate(lst):
                        if isinstance(item, dict) and item.get('id') == item_id:
                            lst[i] = {**item, **new_item}
                            return jsonify(lst[i])
                    return jsonify({"error": "Not found"}), 404
                except Exception as e:
                    return jsonify({"error": str(e)}), 400

            @app.route(f'/{res}/<int:item_id>', methods=['DELETE'])
            def delete(item_id):
                time.sleep(delay)
                for i, item in enumerate(lst):
                    if isinstance(item, dict) and item.get('id') == item_id:
                        del lst[i]
                        return jsonify({"message": "Deleted"})
                return jsonify({"error": "Not found"}), 404

        make_crud()

    # Custom routes
    for route in custom_routes:
        if not all(k in route for k in ('method', 'path', 'response')):
            console.print(f"[yellow]Warning: Skipping invalid custom route: {route}[/yellow]")
            continue
        method = route['method'].upper()
        path = route['path']
        response_data = route['response']

        def make_custom(resp=response_data, del=delay):
            def handler():
                time.sleep(del)
                return jsonify(resp)
            handler.__name__ = f"custom_{method}_{path.replace('/', '_').replace('<', '').replace('>', '')}"
            app.add_url_rule(path, methods=[method], view_func=handler)

        make_custom()

    return app

def main():
    parser = argparse.ArgumentParser(
        description="Create mock REST API from JSON files",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python json-api-mocker.py --directory ./data --port 5000 --delay 0.5 --cors
  python json-api-mocker.py -d ./mocks -p 8080 --host 127.0.0.1
        """
    )
    parser.add_argument('--directory', '-d', required=True, help='Directory containing JSON files')
    parser.add_argument('--port', '-p', type=int, default=5000, help='Port to run server on (default: 5000)')
    parser.add_argument('--host', default='0.0.0.0', help='Host to bind to (default: 0.0.0.0)')
    parser.add_argument('--delay', type=float, default=0, help='Delay in seconds for responses (default: 0)')
    parser.add_argument('--cors', action='store_true', help='Enable CORS headers')

    args = parser.parse_args()

    if not os.path.isdir(args.directory):
        console.print("[bold red]Error: Specified directory does not exist[/bold red]")
        return

    try:
        console.print("[bold blue]Initializing Mock Server...[/bold blue]")
        data = load_data(args.directory)
        custom_routes = load_custom_routes(args.directory)
        app = setup_app(data, custom_routes, args.delay, args.cors)

        # Display summary
        table = Table(title="Auto-Generated Resources")
        table.add_column("Resource", style="cyan", no_wrap=True)
        table.add_column("Endpoints", style="green")
        for res in data:
            table.add_row(res, f"GET/POST /{res}, GET/PUT/DELETE /{res}/<id>")
        console.print(table)

        if custom_routes:
            panel_content = "\n".join([f"{r['method'].upper()} {r['path']}" for r in custom_routes])
            console.print(Panel(panel_content, title=f"Custom Routes ({len(custom_routes)})", border_style="yellow"))

        console.print(f"[bold green]✓ Server starting on http://{args.host}:{args.port}[/bold green]")
        console.print("[dim]Press Ctrl+C to stop[/dim]")
        app.run(host=args.host, port=args.port, debug=False)

    except Exception as e:
        console.print(f"[bold red]Error: {e}[/bold red]")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]Server stopped by user[/yellow]")
    except Exception as e:
        console.print(f"[bold red]Unexpected error: {e}[/bold red]")