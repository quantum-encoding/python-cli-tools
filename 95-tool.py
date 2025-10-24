#!/usr/bin/env python3
"""
Classical Cipher Tool - Encrypt/decrypt with classical ciphers

This tool provides a command-line interface for encrypting and decrypting text using
classical ciphers including Caesar, Vigenere, ROT13, and Substitution ciphers.
It supports input from files or direct text, with output to files or console.

Features:
- Caesar cipher: Shift letters by a specified number (1-25)
- Vigenere cipher: Use a keyword for polyalphabetic substitution
- ROT13 cipher: A specific Caesar cipher with shift 13
- Substitution cipher: Map alphabet to a custom permutation

Usage:
    python cipher-tool.py --cipher caesar --key 3 --mode encrypt --text "Hello World"
    python cipher-tool.py --cipher vigenere --key "KEY" --mode decrypt -i input.txt -o output.txt
    python cipher-tool.py --cipher rot13 --mode encrypt --text "ABC"
    python cipher-tool.py --cipher substitution --key "ZYXWVUTSRQPONMLKJIHGFEDCBA" --mode encrypt -i input.txt

Options:
    --cipher: Cipher type (caesar, vigenere, rot13, substitution)
    --key: Key (integer for caesar, string for others)
    --mode: encrypt or decrypt
    --text: Input text (if no --input file)
    --input, -i: Input file path
    --output, -o: Output file path (optional, defaults to console)
    --verbose, -v: Show verbose output with intermediate steps
"""

import argparse
import sys
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.table import Table
from rich.panel import Panel
from rich import print as rprint

console = Console()

def caesar_encrypt(text, shift):
    result = []
    for char in text:
        if char.isalpha():
            base = ord('A') if char.isupper() else ord('a')
            result.append(chr((ord(char) - base + shift) % 26 + base))
        else:
            result.append(char)
    return ''.join(result)

def caesar_decrypt(text, shift):
    return caesar_encrypt(text, -shift)

def vigenere_encrypt(text, key):
    key = key.upper()
    key_len = len(key)
    result = []
    key_index = 0
    for char in text:
        if char.isalpha():
            base = ord('A') if char.isupper() else ord('a')
            shift = ord(key[key_index % key_len]) - ord('A')
            result.append(chr((ord(char) - base + shift) % 26 + base))
            key_index += 1
        else:
            result.append(char)
    return ''.join(result)

def vigenere_decrypt(text, key):
    key = key.upper()
    key_len = len(key)
    result = []
    key_index = 0
    for char in text:
        if char.isalpha():
            base = ord('A') if char.isupper() else ord('a')
            shift = ord(key[key_index % key_len]) - ord('A')
            result.append(chr((ord(char) - base - shift) % 26 + base))
            key_index += 1
        else:
            result.append(char)
    return ''.join(result)

def rot13(text):
    return caesar_encrypt(text, 13)

def substitution_encrypt(text, mapping):
    mapping = mapping.upper()
    if len(mapping) != 26:
        raise ValueError("Substitution key must be exactly 26 characters long")
    alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    trans = str.maketrans(alphabet + alphabet.lower(), mapping + mapping.lower())
    return text.translate(trans)

def substitution_decrypt(text, mapping):
    mapping = mapping.upper()
    if len(mapping) != 26:
        raise ValueError("Substitution key must be exactly 26 characters long")
    alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    reverse_mapping = ''.join(alphabet[mapping.index(c)] for c in alphabet)
    trans = str.maketrans(alphabet + alphabet.lower(), reverse_mapping + reverse_mapping.lower())
    return text.translate(trans)

def process_text(cipher, mode, text, key):
    with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"), console=console) as progress:
        task = progress.add_task(f"[cyan]Processing {cipher} {mode}...", total=1)
        if cipher == 'caesar':
            shift = int(key)
            if mode == 'encrypt':
                result = caesar_encrypt(text, shift)
            else:
                result = caesar_decrypt(text, shift)
        elif cipher == 'vigenere':
            if mode == 'encrypt':
                result = vigenere_encrypt(text, key)
            else:
                result = vigenere_decrypt(text, key)
        elif cipher == 'rot13':
            result = rot13(text)
        elif cipher == 'substitution':
            if mode == 'encrypt':
                result = substitution_encrypt(text, key)
            else:
                result = substitution_decrypt(text, key)
        progress.update(task, completed=1)
    return result

def main():
    parser = argparse.ArgumentParser(
        description="Encrypt/decrypt with classical ciphers",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )
    parser.add_argument('--cipher', choices=['caesar', 'vigenere', 'rot13', 'substitution'], required=True,
                        help='Cipher type')
    parser.add_argument('--key', required=True,
                        help='Key: integer (1-25) for caesar, string for others')
    parser.add_argument('--mode', choices=['encrypt', 'decrypt'], required=True,
                        help='Operation mode')
    parser.add_argument('--text', help='Input text (if no --input file)')
    parser.add_argument('--input', '-i', help='Input file path')
    parser.add_argument('--output', '-o', help='Output file path (optional)')
    parser.add_argument('--verbose', '-v', action='store_true', help='Verbose output')

    args = parser.parse_args()

    # Validate inputs
    if not args.text and not args.input:
        console.print("[bold red]Error: Provide --text or --input file[/bold red]")
        sys.exit(1)
    if args.text and args.input:
        console.print("[bold red]Error: Provide either --text or --input, not both[/bold red]")
        sys.exit(1)

    # Read input
    if args.input:
        try:
            with open(args.input, 'r') as f:
                text = f.read()
        except FileNotFoundError:
            console.print(f"[bold red]Error: Input file '{args.input}' not found[/bold red]")
            sys.exit(1)
    else:
        text = args.text

    # Validate key
    if args.cipher == 'caesar':
        try:
            shift = int(args.key)
            if not 1 <= shift <= 25:
                raise ValueError
        except ValueError:
            console.print("[bold red]Error: Caesar key must be an integer between 1 and 25[/bold red]")
            sys.exit(1)
    elif args.cipher == 'substitution':
        if len(args.key) != 26 or not args.key.isalpha():
            console.print("[bold red]Error: Substitution key must be a 26-letter string[/bold red]")
            sys.exit(1)

    console.print(Panel(f"Starting {args.cipher} {args.mode} operation", title="[bold blue]Classical Cipher Tool[/bold blue]", border_style="cyan"))

    if args.verbose:
        table = Table(title="Operation Details")
        table.add_column("Parameter", style="cyan")
        table.add_column("Value", style="green")
        table.add_row("Cipher", args.cipher)
        table.add_row("Mode", args.mode)
        table.add_row("Key", args.key)
        table.add_row("Input Length", str(len(text)))
        console.print(table)

    # Process
    try:
        result = process_text(args.cipher, args.mode, text, args.key)
    except Exception as e:
        console.print(f"[bold red]Error during processing: {e}[/bold red]")
        sys.exit(1)

    # Output
    if args.output:
        try:
            with open(args.output, 'w') as f:
                f.write(result)
            console.print(f"[bold green]Result saved to {args.output}[/bold green]")
        except Exception as e:
            console.print(f"[bold red]Error writing to output file: {e}[/bold red]")
            sys.exit(1)
    else:
        console.print(Panel(result, title="[bold green]Result[/bold green]", border_style="green"))

    console.print("[bold green]✓ Operation complete![/bold green]")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user[/yellow]")
    except Exception as e:
        console.print(f"[bold red]Unexpected error: {e}[/bold red]")