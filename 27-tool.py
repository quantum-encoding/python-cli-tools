#!/usr/bin/env python3
"""
Secure Password Generator

A cryptographically strong password generator with customizable rules, bulk generation,
strength meter, and passphrase mode. Uses the secrets module for secure randomness.

Features:
- Customizable password rules (length, character sets)
- Bulk password generation with progress bars
- Password strength meter (entropy calculation)
- Passphrase mode using random words
- Beautiful colored output with Rich library

Usage:
    python password-generator.py --length 16 --uppercase --digits --symbols
    python password-generator.py --passphrase --words 4
    python password-generator.py --bulk 10 --output passwords.txt
    python password-generator.py --help

Examples:
    # Generate a 12-character password with all character sets
    python password-generator.py -l 12 -u -d -s

    # Generate a passphrase with 5 words
    python password-generator.py --passphrase --words 5

    # Bulk generate 20 passwords and save to file
    python password-generator.py --bulk 20 --output mypasswords.txt

    # Generate with custom rules and show strength
    python password-generator.py --length 20 --lowercase --digits --strength
"""

import argparse
import secrets
import string
import math
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn
from rich.table import Table
from rich.panel import Panel
from rich import print as rprint
from rich.text import Text

# Console for rich output
console = Console()

# Built-in word list for passphrase mode (subset of common words)
WORD_LIST = [
    "apple", "banana", "cherry", "date", "elderberry", "fig", "grape", "honeydew",
    "kiwi", "lemon", "mango", "nectarine", "orange", "peach", "quince", "raspberry",
    "strawberry", "tangerine", "ugli", "vanilla", "watermelon", "xigua", "yam", "zucchini",
    "ant", "bee", "cat", "dog", "elephant", "fox", "giraffe", "hippo",
    "iguana", "jaguar", "kangaroo", "lion", "monkey", "newt", "octopus", "penguin",
    "quail", "rabbit", "snake", "tiger", "unicorn", "vulture", "whale", "yak",
    "zebra", "blue", "green", "red", "yellow", "purple", "orange", "pink",
    "black", "white", "gray", "brown", "gold", "silver", "bronze", "copper"
]

def generate_password(length=12, uppercase=False, lowercase=True, digits=False, symbols=False):
    """Generate a single cryptographically strong password."""
    chars = ""
    if lowercase:
        chars += string.ascii_lowercase
    if uppercase:
        chars += string.ascii_uppercase
    if digits:
        chars += string.digits
    if symbols:
        chars += string.punctuation
    
    if not chars:
        raise ValueError("At least one character set must be selected (lowercase, uppercase, digits, symbols)")
    
    password = ''.join(secrets.choice(chars) for _ in range(length))
    return password

def generate_passphrase(words=4, separator="-"):
    """Generate a passphrase from random words."""
    selected_words = [secrets.choice(WORD_LIST) for _ in range(words)]
    passphrase = separator.join(selected_words)
    return passphrase

def calculate_strength(password):
    """Calculate password strength based on entropy."""
    chars = 0
    if any(c.islower() for c in password):
        chars += 26
    if any(c.isupper() for c in password):
        chars += 26
    if any(c.isdigit() for c in password):
        chars += 10
    if any(c in string.punctuation for c in password):
        chars += len(string.punctuation)
    
    entropy = len(password) * math.log2(chars) if chars else 0
    
    if entropy < 28:
        strength = "Very Weak"
        color = "red"
    elif entropy < 36:
        strength = "Weak"
        color = "yellow"
    elif entropy < 60:
        strength = "Fair"
        color = "orange"
    elif entropy < 128:
        strength = "Strong"
        color = "green"
    else:
        strength = "Very Strong"
        color = "bold green"
    
    return strength, color, entropy

def display_strength(password):
    """Display password strength with rich styling."""
    strength, color, entropy = calculate_strength(password)
    console.print(f"Password: [bold cyan]{password}[/bold cyan]")
    console.print(f"Strength: [{color}]{strength}[/{color}] (Entropy: {entropy:.1f} bits)")

def main():
    parser = argparse.ArgumentParser(
        description="Generate cryptographically strong passwords",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )
    
    # Password generation options
    parser.add_argument('-l', '--length', type=int, default=12, help='Password length (default: 12)')
    parser.add_argument('-u', '--uppercase', action='store_true', help='Include uppercase letters')
    parser.add_argument('-d', '--digits', action='store_true', help='Include digits')
    parser.add_argument('-s', '--symbols', action='store_true', help='Include symbols')
    parser.add_argument('--lowercase', action='store_true', help='Include lowercase letters (default: enabled if no sets specified)')
    
    # Passphrase mode
    parser.add_argument('--passphrase', action='store_true', help='Generate passphrase mode instead of random password')
    parser.add_argument('--words', type=int, default=4, help='Number of words in passphrase (default: 4)')
    parser.add_argument('--separator', default='-', help='Separator for passphrase words (default: -)')
    
    # Bulk generation
    parser.add_argument('--bulk', type=int, help='Generate multiple passwords/passphrases')
    
    # Output options
    parser.add_argument('-o', '--output', help='Save to file instead of printing')
    parser.add_argument('--strength', action='store_true', help='Show strength meter for each password')
    
    # General options
    parser.add_argument('-v', '--verbose', action='store_true', help='Verbose output')
    
    args = parser.parse_args()
    
    # Set defaults for lowercase if no character sets specified
    if not (args.uppercase or args.digits or args.symbols or args.lowercase):
        args.lowercase = True
    
    try:
        if args.passphrase:
            if args.bulk:
                passwords = []
                with Progress(SpinnerColumn(), BarColumn(), TextColumn("[progress.percentage]{task.percentage:>3.0f}%"), console=console) as progress:
                    task = progress.add_task("Generating passphrases...", total=args.bulk)
                    for _ in range(args.bulk):
                        pwd = generate_passphrase(args.words, args.separator)
                        passwords.append(pwd)
                        progress.update(task, advance=1)
            else:
                passwords = [generate_passphrase(args.words, args.separator)]
        else:
            if args.bulk:
                passwords = []
                with Progress(SpinnerColumn(), BarColumn(), TextColumn("[progress.percentage]{task.percentage:>3.0f}%"), console=console) as progress:
                    task = progress.add_task("Generating passwords...", total=args.bulk)
                    for _ in range(args.bulk):
                        pwd = generate_password(args.length, args.uppercase, args.lowercase, args.digits, args.symbols)
                        passwords.append(pwd)
                        progress.update(task, advance=1)
            else:
                passwords = [generate_password(args.length, args.uppercase, args.lowercase, args.digits, args.symbols)]
        
        if args.output:
            with open(args.output, 'w') as f:
                for pwd in passwords:
                    f.write(pwd + '\n')
            console.print(f"[bold green]✓ Saved {len(passwords)} password(s) to {args.output}[/bold green]")
        else:
            table = Table(title="Generated Passwords" if not args.passphrase else "Generated Passphrases")
            table.add_column("ID", style="cyan", justify="right")
            table.add_column("Password", style="green")
            if args.strength:
                table.add_column("Strength", style="yellow")
            
            for i, pwd in enumerate(passwords, 1):
                row = [str(i), pwd]
                if args.strength:
                    strength, color, entropy = calculate_strength(pwd)
                    row.append(f"[{color}]{strength}[/{color}]")
                table.add_row(*row)
            
            console.print(table)
            
            if args.verbose and not args.output:
                console.print(Panel("All passwords generated securely using secrets module", title="Security Note", border_style="blue"))
    
    except ValueError as e:
        console.print(f"[bold red]Error: {e}[/bold red]")
        return 1
    except FileNotFoundError as e:
        console.print(f"[bold red]File error: {e}[/bold red]")
        return 1
    
    return 0

if __name__ == "__main__":
    try:
        exit_code = main()
        exit(exit_code)
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user[/yellow]")
    except Exception as e:
        console.print(f"[bold red]Unexpected error: {e}[/bold red]")
        exit(1)