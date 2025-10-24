#!/usr/bin/env python3
"""
String Hash Generator - Generate hashes for strings quickly

This tool allows you to generate cryptographic hashes for strings using various algorithms,
with support for salting, HMAC, and hash comparison. It provides a beautiful CLI interface
using the Rich library for colored output, tables, and progress bars.

Features:
- Multiple hash algorithms (MD5, SHA1, SHA256, etc.)
- Salting for added security
- HMAC support with keys
- Hash comparison for verification
- Input from string or file
- Output to file
- Progress bars for batch processing

Examples:
    # Hash a string with default SHA256
    python string-hasher.py --string "hello world"

    # Hash with custom salt
    python string-hasher.py --string "hello" --salt "mysalt"

    # Generate and use random salt
    python string-hasher.py --string "hello" --generate-salt

    # Use HMAC with a key
    python string-hasher.py --string "hello" --hmac-key "mykey"

    # Compare against a known hash
    python string-hasher.py --string "hello" --compare "2cf24dba5fb0a30e26e83b2ac5b9e29e1b161e5c1fa7425e73043362938b9824"

    # Process strings from a file
    python string-hasher.py --file inputs.txt --algorithm sha512

    # List all available algorithms
    python string-hasher.py --list-algorithms

    # Save results to a file
    python string-hasher.py --string "test" --output results.txt
"""

import argparse
import hashlib
import hmac
import secrets
import sys
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.table import Table
from rich.panel import Panel

console = Console()

def main():
    parser = argparse.ArgumentParser(
        description="Generate hashes for strings quickly",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python string-hasher.py --string "hello world"
  python string-hasher.py --file inputs.txt --algorithm sha256 --generate-salt
  python string-hasher.py --string "hello" --hmac-key "key" --compare "expected_hash"
        """
    )

    parser.add_argument('--string', '-s', help='Input string to hash')
    parser.add_argument('--file', '-f', help='Input file with strings (one per line)')
    parser.add_argument('--algorithm', '-a', default='sha256', choices=sorted(hashlib.algorithms_available),
                        help='Hash algorithm (default: sha256)')
    parser.add_argument('--salt', help='Salt to prepend before hashing (ignored if --hmac-key is used)')
    parser.add_argument('--hmac-key', help='Key for HMAC (enables HMAC mode, takes precedence over salt)')
    parser.add_argument('--compare', '-c', help='Hash to compare against (shows match/no match)')
    parser.add_argument('--output', '-o', help='Output file to save results')
    parser.add_argument('--list-algorithms', action='store_true', help='List all available hash algorithms')
    parser.add_argument('--generate-salt', action='store_true',
                        help='Generate a random salt if no --salt is provided (ignored in HMAC mode)')
    parser.add_argument('--verbose', '-v', action='store_true', help='Enable verbose output')

    args = parser.parse_args()

    if args.list_algorithms:
        table = Table(title="[bold cyan]Available Hash Algorithms[/bold cyan]")
        table.add_column("Algorithm", style="cyan", justify="left")
        for algo in sorted(hashlib.algorithms_available):
            table.add_row(algo)
        console.print(table)
        return

    if not args.string and not args.file:
        console.print("[bold red]Error: Must provide --string or --file[/bold red]")
        return

    if args.string and args.file:
        console.print("[bold red]Error: Cannot provide both --string and --file[/bold red]")
        return

    inputs = []
    if args.string:
        inputs = [args.string]
    else:
        try:
            with open(args.file, 'r', encoding='utf-8') as f:
                inputs = [line.strip() for line in f if line.strip()]
            if not inputs:
                console.print("[yellow]Warning: Input file is empty[/yellow]")
                return
        except FileNotFoundError:
            console.print(f"[bold red]Error: File '{args.file}' not found[/bold red]")
            return
        except Exception as e:
            console.print(f"[bold red]Error reading file: {e}[/bold red]")
            return

    salt = args.salt
    if not salt and args.generate_salt and not args.hmac_key:
        salt = secrets.token_hex(16)
        if args.verbose:
            console.print(f"[dim]Generated salt: {salt}[/dim]")

    use_hmac = bool(args.hmac_key)
    if use_hmac and salt:
        console.print("[yellow]Warning: Both --salt and --hmac-key provided. Using HMAC with key, ignoring salt.[/yellow]")

    results = []
    with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"), console=console) as progress:
        task = progress.add_task(f"[cyan]Hashing {len(inputs)} input(s)...[/cyan]", total=len(inputs))
        for inp in inputs:
            try:
                if use_hmac:
                    h = hmac.new(args.hmac_key.encode('utf-8'), inp.encode('utf-8'), args.algorithm)
                    hash_value = h.hexdigest()
                else:
                    data = (salt + inp) if salt else inp
                    h = hashlib.new(args.algorithm, data.encode('utf-8'))
                    hash_value = h.hexdigest()
                results.append((inp, hash_value))
            except Exception as e:
                console.print(f"[bold red]Error hashing '{inp}': {e}[/bold red]")
                continue
            progress.update(task, advance=1)

    if not results:
        console.print("[yellow]No results to display[/yellow]")
        return

    if args.compare:
        matches = [h == args.compare for _, h in results]
        all_match = all(matches)
        table = Table(title="[bold magenta]Hash Comparison Results[/bold magenta]")
        table.add_column("Input", style="cyan")
        table.add_column("Generated Hash", style="green")
        table.add_column("Matches Expected", style="bold green" if all_match else "bold red")
        for (inp, h), match in zip(results, matches):
            table.add_row(inp, h, "✓ Yes" if match else "✗ No")
        console.print(table)
        if all_match:
            console.print("[bold green]All hashes match![/bold green]")
        else:
            console.print("[bold red]Some hashes do not match![/bold red]")
    else:
        table = Table(title="[bold blue]Hash Results[/bold blue]")
        table.add_column("Input", style="cyan")
        table.add_column("Hash", style="green")
        if salt and not use_hmac:
            table.add_column("Salt Used", style="yellow")
        for inp, h in results:
            if salt and not use_hmac:
                table.add_row(inp, h, salt)
            else:
                table.add_row(inp, h)
        console.print(table)
        if use_hmac:
            console.print(f"[dim]Used HMAC with key (length: {len(args.hmac_key)} chars)[/dim]")

    if args.output:
        try:
            with open(args.output, 'w', encoding='utf-8') as f:
                f.write(f"Algorithm: {args.algorithm}\n")
                if use_hmac:
                    f.write("Mode: HMAC\n")
                elif salt:
                    f.write(f"Salt: {salt}\n")
                f.write("\nResults:\n")
                for inp, h in results:
                    f.write(f"{inp}: {h}\n")
            console.print(f"[green]✓ Results saved to '{args.output}'[/green]")
        except Exception as e:
            console.print(f"[bold red]Error saving to file: {e}[/bold red]")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user[/yellow]")
    except Exception as e:
        console.print(f"[bold red]Unexpected error: {e}[/bold red]")
        sys.exit(1)