#!/usr/bin/env python3
"""
Base64 Encoder/Decoder - Encode/decode text and files to Base64

This tool provides a command-line interface for encoding and decoding data using Base64.
It supports text input, file input, batch processing of multiple files, clipboard operations,
and URL-safe Base64 encoding/decoding. Output can be directed to stdout, files, or clipboard.

Features:
- Encode/decode text strings
- Encode/decode files (binary or text)
- Batch processing for multiple files
- Clipboard input/output support
- URL-safe Base64 option
- Beautiful colored output with progress bars for operations

Usage:
    python base64-tool.py encode --text "Hello World"
    python base64-tool.py decode --text "SGVsbG8gV29ybGQ="
    python base64-tool.py encode --file input.txt --output output.b64
    python base64-tool.py decode --file input.b64 --output output.txt
    python base64-tool.py encode --files file1.txt file2.txt --output /tmp/
    python base64-tool.py encode --from-clipboard --to-clipboard --url-safe
    python base64-tool.py decode --from-clipboard --url-safe

Examples:
    # Encode a text string to Base64
    python base64-tool.py encode --text "Hello, World!"

    # Decode a Base64 string back to text
    python base64-tool.py decode --text "SGVsbG8sIFdvcmxkIQ=="

    # Encode a file to Base64 and save to another file
    python base64-tool.py encode --file document.pdf --output document.b64

    # Decode a Base64 file back to original binary
    python base64-tool.py decode --file document.b64 --output document.pdf

    # Batch encode multiple files to a directory
    python base64-tool.py encode --files file1.txt file2.jpg --output ./encoded/

    # Use clipboard for input and output with URL-safe encoding
    python base64-tool.py encode --from-clipboard --to-clipboard --url-safe

    # Decode from clipboard and print to stdout
    python base64-tool.py decode --from-clipboard
"""

import argparse
import base64
import os
import subprocess
import sys
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.table import Table
from rich.panel import Panel

console = Console()

def get_clipboard():
    """Retrieve text from the system clipboard."""
    try:
        if sys.platform == 'darwin':
            return subprocess.check_output(['pbpaste']).decode('utf-8').strip()
        elif sys.platform.startswith('linux'):
            return subprocess.check_output(['xclip', '-o', '-selection', 'clipboard']).decode('utf-8').strip()
        elif sys.platform == 'win32':
            return subprocess.check_output(['powershell', 'Get-Clipboard']).decode('utf-8').strip()
        else:
            raise OSError("Clipboard not supported on this platform")
    except subprocess.CalledProcessError:
        raise ValueError("Failed to read from clipboard")

def set_clipboard(text):
    """Set text to the system clipboard."""
    try:
        if sys.platform == 'darwin':
            subprocess.run(['pbcopy'], input=text.encode('utf-8'), check=True)
        elif sys.platform.startswith('linux'):
            subprocess.run(['xclip', '-i', '-selection', 'clipboard'], input=text.encode('utf-8'), check=True)
        elif sys.platform == 'win32':
            subprocess.run(['clip'], input=text.encode('utf-8'), check=True)
        else:
            raise OSError("Clipboard not supported on this platform")
    except subprocess.CalledProcessError:
        raise ValueError("Failed to write to clipboard")

def encode_text(text, url_safe=False):
    """Encode a text string to Base64."""
    data = text.encode('utf-8')
    if url_safe:
        return base64.urlsafe_b64encode(data).decode('ascii')
    else:
        return base64.b64encode(data).decode('ascii')

def encode_file(file_path, url_safe=False):
    """Encode a file to Base64 string."""
    try:
        with open(file_path, 'rb') as f:
            data = f.read()
        if url_safe:
            return base64.urlsafe_b64encode(data).decode('ascii')
        else:
            return base64.b64encode(data).decode('ascii')
    except FileNotFoundError:
        raise FileNotFoundError(f"Input file '{file_path}' not found")
    except Exception as e:
        raise ValueError(f"Error reading file '{file_path}': {e}")

def decode_text(b64_text, url_safe=False):
    """Decode a Base64 string to text."""
    try:
        if url_safe:
            data = base64.urlsafe_b64decode(b64_text)
        else:
            data = base64.b64decode(b64_text)
        return data.decode('utf-8')
    except Exception as e:
        raise ValueError(f"Invalid Base64 input: {e}")

def decode_file(b64_text, url_safe=False):
    """Decode a Base64 string to bytes."""
    try:
        if url_safe:
            return base64.urlsafe_b64decode(b64_text)
        else:
            return base64.b64decode(b64_text)
    except Exception as e:
        raise ValueError(f"Invalid Base64 input: {e}")

def main():
    parser = argparse.ArgumentParser(
        description="Base64 Encoder/Decoder - Encode/decode text and files to Base64",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )
    subparsers = parser.add_subparsers(dest='command', help='Available commands')

    # Encode subcommand
    encode_parser = subparsers.add_parser('encode', help='Encode data to Base64')
    encode_parser.add_argument('--text', help='Input text to encode')
    encode_parser.add_argument('--file', help='Input file to encode')
    encode_parser.add_argument('--files', nargs='+', help='Input files for batch encoding')
    encode_parser.add_argument('--from-clipboard', action='store_true', help='Read input from clipboard')
    encode_parser.add_argument('--to-clipboard', action='store_true', help='Write output to clipboard')
    encode_parser.add_argument('--output', help='Output file or directory for batch')
    encode_parser.add_argument('--url-safe', action='store_true', help='Use URL-safe Base64 encoding')

    # Decode subcommand
    decode_parser = subparsers.add_parser('decode', help='Decode data from Base64')
    decode_parser.add_argument('--text', help='Input Base64 text to decode')
    decode_parser.add_argument('--file', help='Input Base64 file to decode')
    decode_parser.add_argument('--files', nargs='+', help='Input Base64 files for batch decoding')
    decode_parser.add_argument('--from-clipboard', action='store_true', help='Read input from clipboard')
    decode_parser.add_argument('--to-clipboard', action='store_true', help='Write output to clipboard')
    decode_parser.add_argument('--output', help='Output file or directory for batch')
    decode_parser.add_argument('--url-safe', action='store_true', help='Use URL-safe Base64 decoding')

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return

    # Collect inputs
    inputs = []
    try:
        if args.from_clipboard:
            inputs.append(('clipboard', get_clipboard()))
        elif getattr(args, 'text', None):
            inputs.append(('text', args.text))
        elif getattr(args, 'file', None):
            inputs.append(('file', args.file))
        elif getattr(args, 'files', None):
            for f in args.files:
                inputs.append(('file', f))
        else:
            console.print("[bold red]Error: No input specified. Use --text, --file, --files, or --from-clipboard.[/bold red]")
            return
    except Exception as e:
        console.print(f"[bold red]Error reading input: {e}[/bold red]")
        return

    # Determine output method
    if args.to_clipboard:
        output_to = 'clipboard'
    elif args.output:
        output_to = 'file'
    else:
        output_to = 'stdout'

    # Check for batch
    batch = len(inputs) > 1

    # Validate batch output
    if batch and output_to == 'file' and not os.path.isdir(args.output):
        console.print("[bold red]Error: For batch processing, --output must specify a directory.[/bold red]")
        return

    # Process inputs
    results = []
    with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}")) as progress:
        if batch:
            task = progress.add_task("[cyan]Processing batch...", total=len(inputs))
        for input_type, input_val in inputs:
            try:
                if args.command == 'encode':
                    if input_type == 'text':
                        result = encode_text(input_val, args.url_safe)
                        results.append((input_val, result))
                    elif input_type == 'file':
                        result = encode_file(input_val, args.url_safe)
                        results.append((os.path.basename(input_val), result))
                else:  # decode
                    if input_type == 'text':
                        result = decode_text(input_val, args.url_safe)
                        results.append((input_val, result))
                    elif input_type == 'file':
                        with open(input_val, 'r') as f:
                            b64_data = f.read()
                        result = decode_file(b64_data, args.url_safe)
                        results.append((os.path.basename(input_val), result))
            except Exception as e:
                console.print(f"[bold red]Error processing '{input_val}': {e}[/bold red]")
                return
            if batch:
                progress.update(task, advance=1)

    # Output results
    try:
        if batch:
            if output_to == 'file':
                out_dir = args.output
                os.makedirs(out_dir, exist_ok=True)
                for name, res in results:
                    if isinstance(res, str):
                        out_name = name + '.b64' if args.command == 'encode' else name.replace('.b64', '') if name.endswith('.b64') else name
                        out_path = os.path.join(out_dir, out_name)
                        with open(out_path, 'w') as f:
                            f.write(res)
                    else:
                        out_name = name.replace('.b64', '') if name.endswith('.b64') else name
                        out_path = os.path.join(out_dir, out_name)
                        with open(out_path, 'wb') as f:
                            f.write(res)
                console.print(Panel(f"[green]Batch processing complete. Outputs saved in {out_dir}[/green]", title="Success"))
            else:
                table = Table(title="Batch Results")
                table.add_column("Input", style="cyan", no_wrap=True)
                table.add_column("Output", style="green")
                for inp, out in results:
                    display_out = out if isinstance(out, str) else "[binary data - use --output to save]"
                    table.add_row(inp, display_out)
                console.print(table)
        else:
            res = results[0][1]
            if isinstance(res, str):
                if output_to == 'clipboard':
                    set_clipboard(res)
                    console.print(Panel("[green]Output copied to clipboard[/green]", title="Success"))
                elif output_to == 'file':
                    with open(args.output, 'w') as f:
                        f.write(res)
                    console.print(Panel(f"[green]Output written to {args.output}[/green]", title="Success"))
                else:
                    console.print(Panel(res, title="Output"))
            else:
                if output_to == 'file':
                    with open(args.output, 'wb') as f:
                        f.write(res)
                    console.print(Panel(f"[green]Output written to {args.output}[/green]", title="Success"))
                else:
                    console.print("[bold red]Error: Binary output must be written to a file. Use --output.[/bold red]")
    except Exception as e:
        console.print(f"[bold red]Error writing output: {e}[/bold red]")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]Operation interrupted by user[/yellow]")
    except Exception as e:
        console.print(f"[bold red]Unexpected error: {e}[/bold red]")