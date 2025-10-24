#!/usr/bin/env python3
"""
Template Renderer - Render Jinja2 templates with data

This tool renders Jinja2 templates using data from a JSON file. It supports rendering
single or multiple templates, provides variable preview, and handles batch rendering
with progress bars for efficiency.

Features:
- Render templates with JSON data
- Support for multiple template files
- Variable preview before rendering
- Batch rendering with progress tracking
- Beautiful colored output using Rich library

Usage:
    python template-renderer.py --data data.json --templates template1.jinja2 template2.jinja2 --output-dir ./output
    python template-renderer.py --data data.json --template single.jinja2 --output rendered.txt
    python template-renderer.py --data data.json --preview --template template.jinja2
    python template-renderer.py --help

Examples:
    1. Render a single template:
       python template-renderer.py --data example.json --template hello.jinja2 --output hello.txt

    2. Batch render multiple templates:
       python template-renderer.py --data data.json --templates *.jinja2 --output-dir ./rendered

    3. Preview variables:
       python template-renderer.py --data data.json --preview --template template.jinja2

    4. Verbose output:
       python template-renderer.py --data data.json --templates template.jinja2 --output-dir ./out --verbose

Notes:
- JSON data should be a flat or nested dictionary.
- Templates use Jinja2 syntax (e.g., {{ variable }}).
- For multiple templates, output must be a directory.
- Progress bars appear for operations with more than 1 template.
"""

import argparse
import json
import os
from pathlib import Path
from jinja2 import Environment, FileSystemLoader, TemplateError
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn
from rich.table import Table
from rich.panel import Panel
from rich import print as rprint

console = Console()

def load_json_data(data_file):
    """Load and return JSON data from file."""
    try:
        with open(data_file, 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        raise FileNotFoundError(f"Data file '{data_file}' not found.")
    except json.JSONDecodeError as e:
        raise ValueError(f"Invalid JSON in '{data_file}': {e}")

def preview_variables(data):
    """Display a preview of variables in the data."""
    table = Table(title="Available Variables", show_header=True, header_style="bold magenta")
    table.add_column("Key", style="cyan", no_wrap=True)
    table.add_column("Value", style="green")

    def add_to_table(d, prefix=""):
        for key, value in d.items():
            full_key = f"{prefix}.{key}" if prefix else key
            if isinstance(value, dict):
                add_to_table(value, full_key)
            else:
                table.add_row(full_key, str(value))

    add_to_table(data)
    console.print(Panel(table, title="Variable Preview", border_style="blue"))

def render_template(template_path, data, output_path, verbose=False):
    """Render a single template and write to output."""
    try:
        env = Environment(loader=FileSystemLoader(os.path.dirname(template_path)))
        template = env.get_template(os.path.basename(template_path))
        rendered = template.render(**data)
        with open(output_path, 'w') as f:
            f.write(rendered)
        if verbose:
            console.print(f"[green]✓ Rendered {template_path} -> {output_path}[/green]")
    except TemplateError as e:
        raise RuntimeError(f"Template error in '{template_path}': {e}")
    except Exception as e:
        raise RuntimeError(f"Error rendering '{template_path}': {e}")

def batch_render(templates, data, output_dir, verbose=False):
    """Render multiple templates with progress bar."""
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    
    with Progress(
        SpinnerColumn(),
        BarColumn(),
        TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
        TextColumn("• {task.description}"),
        console=console,
    ) as progress:
        task = progress.add_task("Rendering templates", total=len(templates))
        for template in templates:
            template_path = Path(template)
            if not template_path.exists():
                console.print(f"[red]Warning: Template '{template}' not found, skipping.[/red]")
                continue
            output_file = Path(output_dir) / template_path.with_suffix('').name
            render_template(str(template_path), data, str(output_file), verbose)
            progress.update(task, advance=1, description=f"Rendered {template_path.name}")

def main():
    parser = argparse.ArgumentParser(
        description="Render Jinja2 templates with JSON data",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )
    parser.add_argument(
        '--data', '-d', required=True,
        help='Path to JSON data file'
    )
    parser.add_argument(
        '--template', '-t',
        help='Single template file to render'
    )
    parser.add_argument(
        '--templates', nargs='+',
        help='Multiple template files to render (requires --output-dir)'
    )
    parser.add_argument(
        '--output', '-o',
        help='Output file (for single template) or directory (for multiple)'
    )
    parser.add_argument(
        '--output-dir',
        help='Output directory for batch rendering'
    )
    parser.add_argument(
        '--preview', '-p', action='store_true',
        help='Preview available variables and exit'
    )
    parser.add_argument(
        '--verbose', '-v', action='store_true',
        help='Enable verbose output'
    )

    args = parser.parse_args()

    # Validation
    if not args.template and not args.templates:
        parser.error("At least one of --template or --templates must be specified.")
    if args.template and args.templates:
        parser.error("Cannot specify both --template and --templates.")
    if args.templates and not (args.output or args.output_dir):
        parser.error("--templates requires --output or --output-dir.")
    if args.template and args.templates:
        parser.error("Use --template for single file or --templates for multiple.")
    if args.templates and len(args.templates) > 1 and not args.output_dir:
        parser.error("Multiple templates require --output-dir.")

    try:
        # Load data
        data = load_json_data(args.data)
        console.print(f"[bold blue]Loaded data from '{args.data}'[/bold blue]")

        # Preview if requested
        if args.preview:
            preview_variables(data)
            return

        # Determine templates and output
        if args.template:
            templates = [args.template]
            if not args.output:
                parser.error("--template requires --output.")
            output_dir = None
            output_file = args.output
        else:
            templates = args.templates
            if args.output_dir:
                output_dir = args.output_dir
            elif args.output:
                output_dir = args.output
            else:
                parser.error("Multiple templates require output directory.")

        # Render
        if len(templates) == 1:
            render_template(templates[0], data, output_file, args.verbose)
            console.print(f"[bold green]✓ Rendered to '{output_file}'[/bold green]")
        else:
            batch_render(templates, data, output_dir, args.verbose)
            console.print(f"[bold green]✓ Batch rendering complete to '{output_dir}'[/bold green]")

    except Exception as e:
        console.print(f"[bold red]Error: {e}[/bold red]")
        raise

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user[/yellow]")
    except Exception as e:
        console.print(f"[bold red]Unexpected error: {e}[/bold red]")