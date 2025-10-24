#!/usr/bin/env python3
"""
JWT Token Decoder - Decode and validate JWT tokens

This tool decodes JWT tokens, validates their signatures (if a secret key is provided),
checks for expiry, and pretty-prints the header and payload using rich library for
beautiful colored output.

Usage:
    python jwt-decoder.py <token> [options]

Examples:
    # Decode a token without validation
    python jwt-decoder.py eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxMjM0NTY3ODkwIiwibmFtZSI6IkpvaG4gRG9lIiwiaWF0IjoxNTE2MjM5MDIyfQ.SflKxwRJSMeKKF2QT4fwpMeJf36POk6yJV_adQssw5c

    # Decode and validate with secret key
    python jwt-decoder.py eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxMjM0NTY3ODkwIiwibmFtZSI6IkpvaG4gRG9lIiwiaWF0IjoxNTE2MjM5MDIyfQ.SflKxwRJSMeKKF2QT4fwpMeJf36POk6yJV_adQssw5c --key your-secret-key

    # Decode from file and check expiry
    python jwt-decoder.py --file token.txt --key your-secret-key --check-expiry

    # Get help
    python jwt-decoder.py --help
"""

import argparse
import sys
from datetime import datetime, timezone
import jwt
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.table import Table
from rich.panel import Panel
from rich import print as rprint

console = Console()

def decode_jwt_header(token):
    """Decode the header of a JWT token."""
    try:
        header = jwt.get_unverified_header(token)
        return header
    except jwt.InvalidTokenError as e:
        raise ValueError(f"Invalid token header: {e}")

def decode_jwt_payload(token, key=None, verify_signature=False, check_expiry=False):
    """Decode the payload of a JWT token with optional validation."""
    options = {
        'verify_signature': verify_signature,
        'verify_exp': check_expiry,
        'verify_iat': False,
        'verify_nbf': False,
        'verify_aud': False,
        'require': []
    }
    try:
        if verify_signature and key:
            payload = jwt.decode(token, key, algorithms=['HS256'], options=options)
        else:
            payload = jwt.decode(token, options=options, verify_signature=False)
        return payload
    except jwt.ExpiredSignatureError:
        raise ValueError("Token has expired")
    except jwt.InvalidSignatureError:
        raise ValueError("Invalid signature")
    except jwt.InvalidTokenError as e:
        raise ValueError(f"Invalid token: {e}")

def is_expired(payload):
    """Check if the token is expired based on 'exp' claim."""
    exp = payload.get('exp')
    if exp is None:
        return False  # No expiry set
    now = datetime.now(timezone.utc).timestamp()
    return exp < now

def pretty_print_header(header):
    """Pretty print the JWT header using Rich."""
    table = Table(title="JWT Header", title_style="bold cyan", border_style="cyan")
    table.add_column("Field", style="yellow", justify="right")
    table.add_column("Value", style="green")
    for key, value in header.items():
        table.add_row(key, str(value))
    console.print(table)

def pretty_print_payload(payload):
    """Pretty print the JWT payload using Rich."""
    table = Table(title="JWT Payload", title_style="bold cyan", border_style="cyan")
    table.add_column("Field", style="yellow", justify="right")
    table.add_column("Value", style="green")
    for key, value in payload.items():
        if key == 'exp' and isinstance(value, int):
            # Convert exp to human-readable date
            dt = datetime.fromtimestamp(value, tz=timezone.utc)
            value_str = f"{value} ({dt.strftime('%Y-%m-%d %H:%M:%S UTC')})"
        elif key == 'iat' and isinstance(value, int):
            dt = datetime.fromtimestamp(value, tz=timezone.utc)
            value_str = f"{value} ({dt.strftime('%Y-%m-%d %H:%M:%S UTC')})"
        else:
            value_str = str(value)
        table.add_row(key, value_str)
    console.print(table)

def main():
    parser = argparse.ArgumentParser(
        description="Decode and validate JWT tokens",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python jwt-decoder.py <token> [--key SECRET] [--no-validate] [--no-expiry-check]
  python jwt-decoder.py --file token.txt --key SECRET
        """
    )

    parser.add_argument('token', nargs='?', help='JWT token to decode')
    parser.add_argument('--file', '-f', help='Read JWT token from file')
    parser.add_argument('--key', '-k', help='Secret key for signature validation')
    parser.add_argument('--no-validate', action='store_true', help='Skip signature validation')
    parser.add_argument('--no-expiry-check', action='store_true', help='Skip expiry check')

    args = parser.parse_args()

    if not args.token and not args.file:
        console.print("[bold red]Error: Either provide a token as argument or use --file to read from file[/bold red]")
        sys.exit(1)

    if args.file:
        try:
            with open(args.file, 'r') as f:
                token = f.read().strip()
        except FileNotFoundError:
            console.print(f"[bold red]Error: File '{args.file}' not found[/bold red]")
            sys.exit(1)
    else:
        token = args.token

    console.print(Panel("JWT Token Decoder", title="Starting", border_style="blue"))

    with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"), transient=True) as progress:
        # Step 1: Decode header
        task1 = progress.add_task("[cyan]Decoding header...", total=1)
        try:
            header = decode_jwt_header(token)
            progress.update(task1, completed=1)
        except ValueError as e:
            console.print(f"[bold red]Header Error: {e}[/bold red]")
            sys.exit(1)

        # Step 2: Decode payload (without validation yet)
        task2 = progress.add_task("[cyan]Decoding payload...", total=1)
        try:
            payload = decode_jwt_payload(token, verify_signature=False, check_expiry=False)
            progress.update(task2, completed=1)
        except ValueError as e:
            console.print(f"[bold red]Payload Error: {e}[/bold red]")
            sys.exit(1)

    # Pretty print header and payload
    pretty_print_header(header)
    pretty_print_payload(payload)

    # Validation steps
    signature_valid = None
    expiry_valid = None

    with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"), transient=True) as progress:
        # Step 3: Validate signature if key provided and not skipped
        if args.key and not args.no_validate:
            task3 = progress.add_task("[cyan]Validating signature...", total=1)
            try:
                decode_jwt_payload(token, key=args.key, verify_signature=True, check_expiry=False)
                signature_valid = True
                progress.update(task3, completed=1)
            except ValueError as e:
                signature_valid = False
                console.print(f"[bold red]Signature Validation Failed: {e}[/bold red]")
                progress.update(task3, completed=1)
        else:
            if not args.key:
                console.print("[yellow]Warning: No key provided, skipping signature validation[/yellow]")
            signature_valid = None  # Not attempted

        # Step 4: Check expiry if not skipped
        if not args.no_expiry_check:
            task4 = progress.add_task("[cyan]Checking expiry...", total=1)
            if is_expired(payload):
                expiry_valid = False
                console.print("[bold red]Expiry Check Failed: Token has expired[/bold red]")
            else:
                expiry_valid = True
            progress.update(task4, completed=1)
        else:
            expiry_valid = None  # Not attempted

    # Summary
    console.print("\n[bold cyan]Validation Summary:[/bold cyan]")
    if signature_valid is True:
        console.print("[green]✓ Signature is valid[/green]")
    elif signature_valid is False:
        console.print("[red]✗ Signature is invalid[/red]")
    else:
        console.print("[yellow]- Signature validation skipped[/yellow]")

    if expiry_valid is True:
        console.print("[green]✓ Token is not expired[/green]")
    elif expiry_valid is False:
        console.print("[red]✗ Token has expired[/red]")
    else:
        console.print("[yellow]- Expiry check skipped[/yellow]")

    console.print("\n[bold green]✓ Decoding complete![/bold green]")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user[/yellow]")
    except Exception as e:
        console.print(f"[bold red]Unexpected error: {e}[/bold red]")