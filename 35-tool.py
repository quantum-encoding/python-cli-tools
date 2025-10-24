#!/usr/bin/env python3
"""
Environment Variable Manager - Manage .env files with validation and templates

This tool allows you to load, save, validate, create templates for, and compare .env files.
It uses python-dotenv for file handling and rich for beautiful CLI output.

Features:
- Load: Read a .env file into a dictionary.
- Save: Write a dictionary to a .env file.
- Validate: Check if required keys are present, with optional type and value checks.
- Templates: Generate predefined .env templates for common use cases.
- Diff: Compare two .env files and show differences.

Usage:
    python env-manager.py [command] [options]

Examples:
    # Load and display a .env file
    python env-manager.py load --file .env

    # Save variables to a .env file
    python env-manager.py save --file .env --vars '{"KEY": "value"}'

    # Validate a .env file against required keys
    python env-manager.py validate --file .env --required '["API_KEY", "DATABASE_URL"]'

    # Create a template .env file
    python env-manager.py template --name web --output .env.example

    # Compare two .env files
    python env-manager.py diff --file1 .env --file2 .env.backup

    # Get help for a specific command
    python env-manager.py load --help
"""

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Dict, List, Optional, Any
from dotenv import dotenv_values, set_key
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn
from rich.table import Table
from rich.panel import Panel
from rich import print as rprint
import difflib

console = Console()

# Templates as dictionaries
TEMPLATES = {
    "web": {
        "DEBUG": "False",
        "SECRET_KEY": "your-secret-key-here",
        "DATABASE_URL": "postgresql://user:pass@localhost/db",
        "ALLOWED_HOSTS": "localhost,127.0.0.1",
        "PORT": "8000"
    },
    "db": {
        "DB_HOST": "localhost",
        "DB_PORT": "5432",
        "DB_NAME": "mydb",
        "DB_USER": "user",
        "DB_PASS": "password"
    },
    "api": {
        "API_KEY": "your-api-key",
        "API_BASE_URL": "https://api.example.com",
        "TIMEOUT": "30"
    }
}

def load_env(file_path: str) -> Dict[str, str]:
    """Load environment variables from a .env file."""
    if not Path(file_path).exists():
        raise FileNotFoundError(f"File {file_path} does not exist.")
    with Progress(SpinnerColumn(), TextColumn("[cyan]Loading .env file...")) as progress:
        progress.add_task("load", total=1)
        env_vars = dotenv_values(file_path)
        progress.update(progress.tasks[0], advance=1)
    return env_vars

def save_env(file_path: str, env_vars: Dict[str, str]) -> None:
    """Save environment variables to a .env file."""
    path = Path(file_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with Progress(SpinnerColumn(), TextColumn("[cyan]Saving .env file...")) as progress:
        task = progress.add_task("save", total=len(env_vars))
        for key, value in env_vars.items():
            set_key(path, key, value)
            progress.update(task, advance=1)

def validate_env(env_vars: Dict[str, str], required_keys: List[str], schema: Optional[Dict[str, Any]] = None) -> List[str]:
    """Validate environment variables against required keys and optional schema."""
    errors = []
    for key in required_keys:
        if key not in env_vars or not env_vars[key]:
            errors.append(f"Missing or empty required key: {key}")
    if schema:
        for key, expected_type in schema.items():
            if key in env_vars:
                try:
                    if expected_type == "int":
                        int(env_vars[key])
                    elif expected_type == "float":
                        float(env_vars[key])
                    elif expected_type == "bool":
                        if env_vars[key].lower() not in ["true", "false", "1", "0"]:
                            raise ValueError
                except ValueError:
                    errors.append(f"Invalid type for {key}: expected {expected_type}")
    return errors

def create_template(name: str, output: str) -> None:
    """Create a template .env file."""
    if name not in TEMPLATES:
        raise ValueError(f"Template '{name}' not found. Available: {list(TEMPLATES.keys())}")
    template_vars = TEMPLATES[name]
    save_env(output, template_vars)

def diff_env(file1: str, file2: str) -> Dict[str, List[str]]:
    """Compare two .env files and return differences."""
    env1 = load_env(file1)
    env2 = load_env(file2)
    added = [k for k in env2 if k not in env1]
    removed = [k for k in env1 if k not in env2]
    changed = [k for k in env1 if k in env2 and env1[k] != env2[k]]
    return {"added": added, "removed": removed, "changed": changed}

def display_env(env_vars: Dict[str, str]) -> None:
    """Display environment variables in a table."""
    if not env_vars:
        console.print(Panel("No variables found.", title="Environment Variables", border_style="yellow"))
        return
    table = Table(title="Environment Variables")
    table.add_column("Key", style="cyan", no_wrap=True)
    table.add_column("Value", style="green")
    for key, value in env_vars.items():
        table.add_column(key, value)
    console.print(table)

def main():
    parser = argparse.ArgumentParser(
        description="Manage .env files with validation and templates",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # Load command
    load_parser = subparsers.add_parser("load", help="Load and display a .env file")
    load_parser.add_argument("--file", "-f", required=True, help="Path to .env file")

    # Save command
    save_parser = subparsers.add_parser("save", help="Save variables to a .env file")
    save_parser.add_argument("--file", "-f", required=True, help="Path to .env file")
    save_parser.add_argument("--vars", required=True, help="JSON string of variables, e.g., '{\"KEY\": \"value\"}'")

    # Validate command
    validate_parser = subparsers.add_parser("validate", help="Validate a .env file")
    validate_parser.add_argument("--file", "-f", required=True, help="Path to .env file")
    validate_parser.add_argument("--required", required=True, help="JSON list of required keys, e.g., '[\"API_KEY\"]'")
    validate_parser.add_argument("--schema", help="Optional JSON schema for types, e.g., '{\"PORT\": \"int\"}'")

    # Template command
    template_parser = subparsers.add_parser("template", help="Create a template .env file")
    template_parser.add_argument("--name", "-n", required=True, choices=list(TEMPLATES.keys()), help="Template name")
    template_parser.add_argument("--output", "-o", required=True, help="Output file path")

    # Diff command
    diff_parser = subparsers.add_parser("diff", help="Compare two .env files")
    diff_parser.add_argument("--file1", required=True, help="First .env file")
    diff_parser.add_argument("--file2", required=True, help="Second .env file")

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return

    try:
        if args.command == "load":
            env_vars = load_env(args.file)
            display_env(env_vars)
            console.print("[bold green]✓ Loaded successfully![/bold green]")

        elif args.command == "save":
            env_vars = json.loads(args.vars)
            save_env(args.file, env_vars)
            console.print("[bold green]✓ Saved successfully![/bold green]")

        elif args.command == "validate":
            env_vars = load_env(args.file)
            required = json.loads(args.required)
            schema = json.loads(args.schema) if args.schema else None
            errors = validate_env(env_vars, required, schema)
            if errors:
                console.print(Panel("\n".join(errors), title="[bold red]Validation Errors[/bold red]", border_style="red"))
            else:
                console.print("[bold green]✓ Validation passed![/bold green]")

        elif args.command == "template":
            create_template(args.name, args.output)
            console.print(f"[bold green]✓ Template '{args.name}' created at {args.output}![/bold green]")

        elif args.command == "diff":
            differences = diff_env(args.file1, args.file2)
            table = Table(title="Differences")
            table.add_column("Type", style="cyan")
            table.add_column("Keys", style="yellow")
            for diff_type, keys in differences.items():
                table.add_row(diff_type.capitalize(), ", ".join(keys) if keys else "None")
            console.print(table)
            console.print("[bold green]✓ Diff completed![/bold green]")

    except Exception as e:
        console.print(f"[bold red]Error: {e}[/bold red]")
        sys.exit(1)

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user[/yellow]")
    except Exception as e:
        console.print(f"[bold red]Unexpected error: {e}[/bold red]")
        sys.exit(1)