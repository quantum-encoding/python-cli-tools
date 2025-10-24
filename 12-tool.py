#!/usr/bin/env python3
"""
YAML Validator & Formatter - Validate and format YAML files

This tool provides comprehensive YAML processing capabilities including syntax validation,
formatting/prettification, schema validation, and support for multiple files. It uses the
pyyaml library for YAML operations and rich for beautiful, colored output.

Features:
- Syntax Check: Validates YAML syntax without errors
- Format/Prettify: Reformats YAML with consistent indentation and sorting
- Schema Validation: Validates YAML against a provided schema file
- Multi-file Support: Process single files, directories, or glob patterns

Usage:
    python yaml-validator.py --input file1.yaml file2.yaml --check
    python yaml-validator.py --input "*.yaml" --format --output /path/to/output/
    python yaml-validator.py --input data.yaml --schema schema.yaml --validate
    python yaml-validator.py --input /path/to/dir --recursive --format

Examples:
    # Syntax check a single file
    python yaml-validator.py -i config.yaml --check

    # Format and overwrite a file
    python yaml-validator.py -i config.yaml --format

    # Validate against schema
    python yaml-validator.py -i data.yaml -s schema.yaml --validate

    # Process all YAML files in a directory recursively
    python yaml-validator.py -i /path/to/dir --recursive --format -o /output/dir

    # Multi-file with progress
    python yaml-validator.py -i *.yaml --check --verbose
"""

import argparse
import glob
import os
import sys
from pathlib import Path
from typing import List, Optional

import yaml
from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn, TaskID
from rich.table import Table
from rich import print as rprint

console = Console()

def load_yaml(file_path: str) -> dict:
    """Load YAML file and return data."""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            return yaml.safe_load(f)
    except yaml.YAMLError as e:
        raise ValueError(f"YAML syntax error in {file_path}: {e}")
    except FileNotFoundError:
        raise FileNotFoundError(f"File not found: {file_path}")
    except Exception as e:
        raise ValueError(f"Error loading {file_path}: {e}")

def save_yaml(data: dict, file_path: str, sort_keys: bool = True):
    """Save data to YAML file with pretty formatting."""
    try:
        with open(file_path, 'w', encoding='utf-8') as f:
            yaml.dump(data, f, default_flow_style=False, indent=2, sort_keys=sort_keys, allow_unicode=True)
    except Exception as e:
        raise ValueError(f"Error saving to {file_path}: {e}")

def validate_syntax(file_path: str) -> bool:
    """Check YAML syntax."""
    try:
        load_yaml(file_path)
        return True
    except Exception:
        return False

def format_yaml(file_path: str, output_path: Optional[str] = None, sort_keys: bool = True):
    """Format/prettify YAML file."""
    data = load_yaml(file_path)
    output = output_path or file_path
    save_yaml(data, output, sort_keys)

def validate_against_schema(data: dict, schema: dict) -> List[str]:
    """Basic schema validation (custom implementation)."""
    errors = []
    
    def validate_recursive(data, schema, path=""):
        if isinstance(schema, dict):
            if not isinstance(data, dict):
                errors.append(f"{path}: Expected dict, got {type(data).__name__}")
                return
            for key, sub_schema in schema.items():
                if key not in data:
                    if isinstance(sub_schema, dict) and sub_schema.get("required", False):
                        errors.append(f"{path}.{key}: Required field missing")
                    continue
                validate_recursive(data[key], sub_schema, f"{path}.{key}")
        elif isinstance(schema, list) and schema:
            if not isinstance(data, list):
                errors.append(f"{path}: Expected list, got {type(data).__name__}")
                return
            for i, item in enumerate(data):
                validate_recursive(item, schema[0], f"{path}[{i}]")
        else:
            # Type check
            expected_type = schema if isinstance(schema, str) else None
            if expected_type:
                if expected_type == "str" and not isinstance(data, str):
                    errors.append(f"{path}: Expected string, got {type(data).__name__}")
                elif expected_type == "int" and not isinstance(data, int):
                    errors.append(f"{path}: Expected int, got {type(data).__name__}")
                elif expected_type == "float" and not isinstance(data, (int, float)):
                    errors.append(f"{path}: Expected float, got {type(data).__name__}")
                elif expected_type == "bool" and not isinstance(data, bool):
                    errors.append(f"{path}: Expected bool, got {type(data).__name__}")
    
    validate_recursive(data, schema)
    return errors

def process_files(file_paths: List[str], args, progress: Progress, task: TaskID):
    """Process multiple files with progress."""
    results = []
    for file_path in file_paths:
        progress.update(task, description=f"Processing {os.path.basename(file_path)}")
        
        try:
            if args.check:
                valid = validate_syntax(file_path)
                results.append((file_path, "Syntax Check", "✓ Valid" if valid else "✗ Invalid", None))
            elif args.format:
                output_path = None
                if args.output:
                    if os.path.isdir(args.output):
                        output_path = os.path.join(args.output, os.path.basename(file_path))
                    else:
                        output_path = args.output
                format_yaml(file_path, output_path, args.sort_keys)
                results.append((file_path, "Format", "✓ Formatted", output_path))
            elif args.validate:
                if not args.schema:
                    results.append((file_path, "Schema Validation", "✗ No schema provided", None))
                    continue
                schema = load_yaml(args.schema)
                data = load_yaml(file_path)
                errors = validate_against_schema(data, schema)
                status = "✓ Valid" if not errors else f"✗ {len(errors)} errors"
                results.append((file_path, "Schema Validation", status, errors))
            else:
                results.append((file_path, "No operation", "Skipped", None))
        except Exception as e:
            results.append((file_path, "Error", f"✗ {str(e)}", None))
        
        progress.advance(task)
    
    return results

def get_file_list(inputs: List[str], recursive: bool = False) -> List[str]:
    """Get list of files from inputs (files, globs, dirs)."""
    files = []
    for inp in inputs:
        if os.path.isfile(inp):
            files.append(inp)
        elif os.path.isdir(inp):
            pattern = os.path.join(inp, "**", "*.yaml") if recursive else os.path.join(inp, "*.yaml")
            files.extend(glob.glob(pattern, recursive=recursive))
            files.extend(glob.glob(pattern.replace("*.yaml", "*.yml"), recursive=recursive))
        else:
            # Assume glob pattern
            files.extend(glob.glob(inp, recursive=recursive))
    return sorted(set(files))  # Remove duplicates and sort

def main():
    parser = argparse.ArgumentParser(
        description="YAML Validator & Formatter",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__.split("Examples:")[1]  # Use examples from docstring
    )
    
    parser.add_argument(
        '-i', '--input', nargs='+', required=True,
        help='Input YAML file(s), directory(ies), or glob pattern(s) (e.g., *.yaml)'
    )
    parser.add_argument(
        '-o', '--output', 
        help='Output file or directory (for format operation). If directory, preserves filenames.'
    )
    parser.add_argument(
        '--check', action='store_true',
        help='Perform syntax check on input files'
    )
    parser.add_argument(
        '--format', action='store_true',
        help='Format/prettify YAML files'
    )
    parser.add_argument(
        '--validate', action='store_true',
        help='Validate YAML against schema'
    )
    parser.add_argument(
        '-s', '--schema',
        help='Schema file for validation'
    )
    parser.add_argument(
        '--recursive', '-r', action='store_true',
        help='Process directories recursively'
    )
    parser.add_argument(
        '--sort-keys', action='store_true', default=True,
        help='Sort keys when formatting (default: True)'
    )
    parser.add_argument(
        '--no-sort-keys', action='store_false', dest='sort_keys',
        help='Do not sort keys when formatting'
    )
    parser.add_argument(
        '-v', '--verbose', action='store_true',
        help='Verbose output'
    )
    
    args = parser.parse_args()
    
    # Validate arguments
    operations = [args.check, args.format, args.validate]
    if sum(operations) != 1:
        console.print("[bold red]Error: Exactly one operation must be specified: --check, --format, or --validate[/bold red]")
        sys.exit(1)
    
    if args.validate and not args.schema:
        console.print("[bold red]Error: --validate requires --schema[/bold red]")
        sys.exit(1)
    
    # Get file list
    file_paths = get_file_list(args.input, args.recursive)
    if not file_paths:
        console.print("[bold yellow]Warning: No YAML files found[/bold yellow]")
        return
    
    # Start processing
    console.print(Panel(f"Processing {len(file_paths)} file(s)", title="YAML Validator & Formatter", border_style="cyan"))
    
    with Progress(
        SpinnerColumn(),
        BarColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        task = progress.add_task("Starting...", total=len(file_paths))
        results = process_files(file_paths, args, progress, task)
    
    # Display results
    if results:
        table = Table(title="Results")
        table.add_column("File", style="cyan", no_wrap=True)
        table.add_column("Operation", style="magenta")
        table.add_column("Status", style="green")
        table.add_column("Details", style="yellow")
        
        for file_path, op, status, details in results:
            detail_str = ""
            if details and isinstance(details, list):
                detail_str = "\n".join(details[:5])  # Limit to 5 errors
                if len(details) > 5:
                    detail_str += f"\n... and {len(details)-5} more"
            elif details:
                detail_str = str(details)
            table.add_row(os.path.basename(file_path), op, status, detail_str)
        
        console.print(table)
    
    success_count = sum(1 for _, _, status, _ in results if "✓" in status)
    console.print(f"[bold green]✓ Completed: {success_count}/{len(results)} successful[/bold green]")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user[/yellow]")
        sys.exit(1)
    except Exception as e:
        console.print(f"[bold red]Unexpected error: {e}[/bold red]")
        if console.is_terminal:
            import traceback
            console.print("[dim]" + traceback.format_exc() + "[/dim]")
        sys.exit(1)