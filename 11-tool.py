#!/usr/bin/env python3
"""
XML to JSON Converter

A powerful CLI tool to convert XML files to JSON format with flexible attribute handling,
pretty printing, validation, and batch processing capabilities. Built with rich for beautiful,
colored output and progress tracking.

Features:
- Convert single XML files or entire directories (batch mode)
- Control how XML attributes are handled in JSON output
- Pretty-print JSON output for readability
- Validate XML input before conversion
- Progress bars for long-running operations
- Comprehensive error handling with clear messages

Usage:
    python xml-to-json.py -i input.xml -o output.json --pretty
    python xml-to-json.py -i /path/to/xml/dir -o /path/to/json/dir --batch --attributes prefix

Attribute Handling Options:
- 'prefix': Prefix attribute names with '@' (e.g., {"@id": "123"})
- 'dict': Store attributes in an '@attributes' subdictionary
- 'merge': Merge attributes directly into the element's dictionary

Examples:
    # Convert single file with pretty printing
    python xml-to-json.py --input data.xml --output data.json --pretty

    # Batch convert directory with attribute prefixing
    python xml-to-json.py -i ./xml_files -o ./json_output --batch --attributes prefix --validate

    # Convert with merged attributes and overwrite existing files
    python xml-to-json.py -i input.xml -o output.json --attributes merge --overwrite

    # Show help
    python xml-to-json.py --help
"""

import argparse
import json
import os
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn, TimeElapsedColumn
from rich.table import Table
from rich.panel import Panel
from rich import print as rprint

console = Console()

def xml_to_json(element, attr_mode='prefix'):
    """Convert an XML element to a JSON-compatible dictionary."""
    result = {}
    
    # Handle attributes
    if element.attrib:
        if attr_mode == 'prefix':
            for key, value in element.attrib.items():
                result[f'@{key}'] = value
        elif attr_mode == 'dict':
            result['@attributes'] = dict(element.attrib)
        elif attr_mode == 'merge':
            result.update(element.attrib)
    
    # Handle text content
    if element.text and element.text.strip():
        result['#text'] = element.text.strip()
    
    # Handle children
    children = {}
    for child in element:
        child_json = xml_to_json(child, attr_mode)
        if child.tag in children:
            if not isinstance(children[child.tag], list):
                children[child.tag] = [children[child.tag]]
            children[child.tag].append(child_json)
        else:
            children[child.tag] = child_json
    
    result.update(children)
    return result

def validate_xml(file_path):
    """Validate if the file is a valid XML."""
    try:
        ET.parse(file_path)
        return True
    except ET.ParseError as e:
        console.print(f"[bold red]XML validation failed for {file_path}: {e}[/bold red]")
        return False

def convert_single_file(input_path, output_path, attr_mode, pretty, validate, overwrite):
    """Convert a single XML file to JSON."""
    if validate and not validate_xml(input_path):
        return False
    
    try:
        tree = ET.parse(input_path)
        root = tree.getroot()
        json_data = xml_to_json(root, attr_mode)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            if pretty:
                json.dump(json_data, f, indent=2, ensure_ascii=False)
            else:
                json.dump(json_data, f, ensure_ascii=False)
        
        return True
    except Exception as e:
        console.print(f"[bold red]Error converting {input_path}: {e}[/bold red]")
        return False

def batch_convert(input_dir, output_dir, attr_mode, pretty, validate, overwrite):
    """Batch convert all XML files in a directory."""
    input_path = Path(input_dir)
    output_path = Path(output_dir)
    
    if not input_path.is_dir():
        console.print(f"[bold red]Input {input_dir} is not a directory[/bold red]")
        return
    
    output_path.mkdir(parents=True, exist_ok=True)
    
    xml_files = list(input_path.glob('*.xml'))
    if not xml_files:
        console.print("[yellow]No XML files found in the input directory[/yellow]")
        return
    
    successful = 0
    failed = 0
    
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
        TimeElapsedColumn(),
    ) as progress:
        task = progress.add_task(f"Converting {len(xml_files)} files...", total=len(xml_files))
        
        for xml_file in xml_files:
            json_file = output_path / f"{xml_file.stem}.json"
            if json_file.exists() and not overwrite:
                console.print(f"[yellow]Skipping {json_file} (file exists, use --overwrite)[/yellow]")
                failed += 1
                progress.update(task, advance=1)
                continue
            
            if convert_single_file(xml_file, json_file, attr_mode, pretty, validate, overwrite):
                successful += 1
            else:
                failed += 1
            progress.update(task, advance=1)
    
    # Display results table
    table = Table(title="Batch Conversion Results")
    table.add_column("Status", style="cyan")
    table.add_column("Count", style="green", justify="right")
    table.add_row("Successful", str(successful))
    table.add_row("Failed", str(failed))
    console.print(table)

def main():
    parser = argparse.ArgumentParser(
        description="Convert XML to JSON with attribute handling",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )
    
    parser.add_argument('--input', '-i', required=True, help='Input XML file or directory (for batch mode)')
    parser.add_argument('--output', '-o', required=True, help='Output JSON file or directory (for batch mode)')
    parser.add_argument('--attributes', '-a', choices=['prefix', 'dict', 'merge'], default='prefix',
                        help='How to handle XML attributes: prefix (default), dict, or merge')
    parser.add_argument('--pretty', '-p', action='store_true', help='Pretty-print JSON output')
    parser.add_argument('--validate', '-v', action='store_true', help='Validate XML before conversion')
    parser.add_argument('--batch', '-b', action='store_true', help='Batch mode: input and output should be directories')
    parser.add_argument('--overwrite', action='store_true', help='Overwrite existing output files')
    
    args = parser.parse_args()
    
    console.print(Panel("[bold blue]XML to JSON Converter[/bold blue]\nStarting conversion...", title="Info", border_style="cyan"))
    
    if args.batch:
        batch_convert(args.input, args.output, args.attributes, args.pretty, args.validate, args.overwrite)
    else:
        input_path = Path(args.input)
        output_path = Path(args.output)
        
        if not input_path.is_file():
            console.print(f"[bold red]Input {args.input} is not a file (use --batch for directories)[/bold red]")
            return
        
        if output_path.exists() and not args.overwrite:
            console.print(f"[yellow]Output file {args.output} exists, use --overwrite to proceed[/yellow]")
            return
        
        if convert_single_file(input_path, output_path, args.attributes, args.pretty, args.validate, args.overwrite):
            console.print("[bold green]✓ Conversion completed successfully![/bold green]")
        else:
            console.print("[bold red]✗ Conversion failed[/bold red]")
    
    console.print("[bold green]Tool execution finished.[/bold green]")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user[/yellow]")
    except Exception as e:
        console.print(f"[bold red]Unexpected error: {e}[/bold red]")
        sys.exit(1)