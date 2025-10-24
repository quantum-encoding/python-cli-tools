#!/usr/bin/env python3
"""
Simple HTTP Server - Quick HTTP server for file sharing with directory listing

DESCRIPTION:
A lightweight HTTP server for sharing files with built-in directory listing,
auto-indexing, CORS support, and customizable port selection. Uses the built-in
Python HTTP server with enhancements for cross-origin requests.

FEATURES:
- Directory listing with clickable links
- Auto-index (serves index.html if present)
- CORS support for web applications
- Port selection
- Beautiful console output with Rich

USAGE:
    python http-server.py [options]

EXAMPLES:
    # Start server on default port 8000 in current directory
    python http-server.py

    # Start on specific port
    python http-server.py --port 8080

    # Serve specific directory
    python http-server.py --directory /path/to/files

    # Bind to all interfaces
    python http-server.py --host 0.0.0.0

    # Full command with all options
    python http-server.py --host 0.0.0.0 --port 3000 --directory ./public

OPTIONS:
    --help          Show this help message and exit
    --host HOST     Host to bind to (default: localhost)
    --port PORT     Port to serve on (default: 8000)
    --directory DIR Directory to serve (default: current directory)
"""

import argparse
import http.server
import os
import socketserver
import sys
from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn

console = Console()

class CORSHTTPRequestHandler(http.server.SimpleHTTPRequestHandler):
    """Custom HTTP request handler with CORS support."""

    def end_headers(self):
        """Add CORS headers to all responses."""
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'X-Requested-With')
        super().end_headers()

    def log_message(self, format, *args):
        """Override to use Rich for logging instead of plain print."""
        console.print(f"[dim cyan]LOG: {format % args}[/dim cyan]")

def main():
    """Main function to run the HTTP server."""
    parser = argparse.ArgumentParser(
        description="Quick HTTP server for file sharing with directory listing",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python http-server.py --port 8080
  python http-server.py --directory /path/to/files --host 0.0.0.0
        """
    )

    parser.add_argument(
        '--port', '-p',
        type=int,
        default=8000,
        help='Port to serve on (default: 8000)'
    )
    parser.add_argument(
        '--host', '-H',
        default='localhost',
        help='Host to bind to (default: localhost)'
    )
    parser.add_argument(
        '--directory', '-d',
        default='.',
        help='Directory to serve (default: current directory)'
    )

    args = parser.parse_args()

    # Validate and change to the specified directory
    try:
        abs_directory = os.path.abspath(args.directory)
        if not os.path.isdir(abs_directory):
            console.print(f"[bold red]Error: Directory '{abs_directory}' does not exist[/bold red]")
            return 1
        os.chdir(abs_directory)
        console.print(f"[green]Serving directory: {abs_directory}[/green]")
    except Exception as e:
        console.print(f"[bold red]Error changing directory: {e}[/bold red]")
        return 1

    # Attempt to start the server
    try:
        with socketserver.TCPServer((args.host, args.port), CORSHTTPRequestHandler) as httpd:
            url = f"http://{args.host}:{args.port}"
            console.print(Panel(
                f"🚀 Server started successfully!\n"
                f"📁 Serving: {abs_directory}\n"
                f"🌐 URL: {url}\n\n"
                "Press Ctrl+C to stop the server",
                title="[bold green]Simple HTTP Server[/bold green]",
                border_style="green"
            ))

            # Show a progress spinner while starting (though it's instant)
            with Progress(
                SpinnerColumn(),
                TextColumn("[cyan]Starting server...[/cyan]"),
                transient=True
            ) as progress:
                task = progress.add_task("Starting...", total=1)
                progress.update(task, advance=1)

            console.print("[bold green]Server is running. Access it in your browser![/bold green]")

            # Serve forever until interrupted
            httpd.serve_forever()

    except OSError as e:
        if e.errno == 48:  # Address already in use
            console.print(f"[bold red]Error: Port {args.port} is already in use[/bold red]")
        else:
            console.print(f"[bold red]Error starting server: {e}[/bold red]")
        return 1
    except KeyboardInterrupt:
        console.print("\n[yellow]🛑 Server stopped by user[/yellow]")
    except Exception as e:
        console.print(f"[bold red]Unexpected error: {e}[/bold red]")
        return 1

    return 0

if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted[/yellow]")
        sys.exit(1)
    except Exception as e:
        console.print(f"[bold red]Fatal error: {e}[/bold red]")
        sys.exit(1)