#!/usr/bin/env python3
"""
File Encryptor - Encrypt/decrypt files using AES-256

A command-line tool for secure file encryption and decryption using AES-256 with password-based key derivation.
Supports single file and batch processing with progress bars and beautiful output.

Features:
- AES-256 encryption/decryption
- Password-based key derivation using PBKDF2
- Batch mode for processing multiple files
- Progress bars for long operations
- Beautiful colored output using Rich

Usage:
    python file-encryptor.py encrypt --input file.txt --output file.enc
    python file-encryptor.py decrypt --input file.enc --output file.txt
    python file-encryptor.py encrypt --batch --input /path/to/input/dir --output /path/to/output/dir
    python file-encryptor.py decrypt --batch --input /path/to/input/dir --output /path/to/output/dir

Examples:
    # Encrypt a single file
    python file-encryptor.py encrypt -i secret.txt -o secret.enc

    # Decrypt a single file (password will be prompted)
    python file-encryptor.py decrypt -i secret.enc -o secret.txt -p mypassword

    # Batch encrypt all files in a directory
    python file-encryptor.py encrypt --batch -i ./docs -o ./encrypted

    # Batch decrypt with verbose output
    python file-encryptor.py decrypt --batch -i ./encrypted -o ./docs -v

Notes:
- In batch mode, all files in the input directory (non-recursive) are processed.
- Output directory will be created if it doesn't exist.
- Encrypted files have .enc extension added; decrypted files have .enc removed.
- Password is required and will be prompted if not provided via -p.
- Use -v for verbose output showing file details.
"""

import argparse
import getpass
import os
from pathlib import Path
from cryptography.hazmat.primitives import hashes, padding
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.backends import default_backend
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn, TaskID
from rich.table import Table
from rich.panel import Panel
from rich import print as rprint

console = Console()

def derive_key(password: str, salt: bytes) -> bytes:
    """Derive AES-256 key from password using PBKDF2."""
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=100000,
        backend=default_backend()
    )
    return kdf.derive(password.encode())

def encrypt_file(input_path: Path, output_path: Path, password: str) -> bool:
    """Encrypt a single file using AES-256."""
    try:
        salt = os.urandom(16)
        key = derive_key(password, salt)
        iv = os.urandom(16)

        with open(input_path, 'rb') as f:
            plaintext = f.read()

        padder = padding.PKCS7(algorithms.AES.block_size).padder()
        padded_data = padder.update(plaintext) + padder.finalize()

        cipher = Cipher(algorithms.AES(key), modes.CBC(iv), backend=default_backend())
        encryptor = cipher.encryptor()
        ciphertext = encryptor.update(padded_data) + encryptor.finalize()

        with open(output_path, 'wb') as f:
            f.write(salt + iv + ciphertext)

        return True
    except Exception as e:
        console.print(f"[bold red]Error encrypting {input_path}: {e}[/bold red]")
        return False

def decrypt_file(input_path: Path, output_path: Path, password: str) -> bool:
    """Decrypt a single file using AES-256."""
    try:
        with open(input_path, 'rb') as f:
            data = f.read()

        if len(data) < 32:
            raise ValueError("Invalid encrypted file format")

        salt = data[:16]
        iv = data[16:32]
        ciphertext = data[32:]

        key = derive_key(password, salt)

        cipher = Cipher(algorithms.AES(key), modes.CBC(iv), backend=default_backend())
        decryptor = cipher.decryptor()
        padded_plaintext = decryptor.update(ciphertext) + decryptor.finalize()

        unpadder = padding.PKCS7(algorithms.AES.block_size).unpadder()
        plaintext = unpadder.update(padded_plaintext) + unpadder.finalize()

        with open(output_path, 'wb') as f:
            f.write(plaintext)

        return True
    except Exception as e:
        console.print(f"[bold red]Error decrypting {input_path}: {e}[/bold red]")
        return False

def process_batch(mode: str, input_dir: Path, output_dir: Path, password: str, verbose: bool) -> None:
    """Process batch encryption/decryption."""
    if not input_dir.is_dir():
        raise ValueError(f"Input path {input_dir} is not a directory")

    output_dir.mkdir(parents=True, exist_ok=True)

    files = [f for f in input_dir.iterdir() if f.is_file()]
    if not files:
        console.print("[yellow]No files found in input directory[/yellow]")
        return

    table = Table(title=f"{mode.capitalize()} Results")
    table.add_column("File", style="cyan")
    table.add_column("Status", style="green")

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
        console=console,
    ) as progress:
        task = progress.add_task(f"{mode.capitalize()}ing files...", total=len(files))

        for file_path in files:
            if mode == "encrypt":
                output_file = output_dir / f"{file_path.name}.enc"
                success = encrypt_file(file_path, output_file, password)
            else:
                if not file_path.name.endswith('.enc'):
                    table.add_row(str(file_path), "[yellow]Skipped (not .enc)[/yellow]")
                    progress.update(task, advance=1)
                    continue
                output_file = output_dir / file_path.name[:-4]  # Remove .enc
                success = decrypt_file(file_path, output_file, password)

            status = "[bold green]✓ Success[/bold green]" if success else "[bold red]✗ Failed[/bold red]"
            table.add_row(str(file_path), status)
            progress.update(task, advance=1)

            if verbose:
                console.print(f"Processed: {file_path} -> {output_file}")

    console.print(table)

def main():
    parser = argparse.ArgumentParser(
        description="Encrypt/decrypt files using AES-256",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python file-encryptor.py encrypt -i secret.txt -o secret.enc
  python file-encryptor.py decrypt -i secret.enc -o secret.txt -p mypassword
  python file-encryptor.py encrypt --batch -i ./docs -o ./encrypted
  python file-encryptor.py decrypt --batch -i ./encrypted -o ./docs -v
        """
    )

    subparsers = parser.add_subparsers(dest='mode', help='Operation mode')
    subparsers.required = True

    # Encrypt subcommand
    encrypt_parser = subparsers.add_parser('encrypt', help='Encrypt files')
    encrypt_parser.add_argument('--input', '-i', required=True, help='Input file or directory')
    encrypt_parser.add_argument('--output', '-o', required=True, help='Output file or directory')
    encrypt_parser.add_argument('--password', '-p', help='Encryption password')
    encrypt_parser.add_argument('--batch', action='store_true', help='Batch mode (input/output as directories)')
    encrypt_parser.add_argument('--verbose', '-v', action='store_true', help='Verbose output')

    # Decrypt subcommand
    decrypt_parser = subparsers.add_parser('decrypt', help='Decrypt files')
    decrypt_parser.add_argument('--input', '-i', required=True, help='Input file or directory')
    decrypt_parser.add_argument('--output', '-o', required=True, help='Output file or directory')
    decrypt_parser.add_argument('--password', '-p', help='Decryption password')
    decrypt_parser.add_argument('--batch', action='store_true', help='Batch mode (input/output as directories)')
    decrypt_parser.add_argument('--verbose', '-v', action='store_true', help='Verbose output')

    args = parser.parse_args()

    # Get password if not provided
    password = args.password
    if not password:
        password = getpass.getpass("Enter password: ")

    input_path = Path(args.input)
    output_path = Path(args.output)

    if args.batch:
        process_batch(args.mode, input_path, output_path, password, args.verbose)
    else:
        if not input_path.is_file():
            raise ValueError(f"Input file {input_path} does not exist or is not a file")

        if args.mode == "encrypt":
            success = encrypt_file(input_path, output_path, password)
        else:
            success = decrypt_file(input_path, output_path, password)

        if success:
            console.print(Panel(f"[bold green]{args.mode.capitalize()} successful![/bold green]\nInput: {input_path}\nOutput: {output_path}", title="Result", border_style="green"))
        else:
            console.print("[bold red]Operation failed[/bold red]")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user[/yellow]")
    except Exception as e:
        console.print(f"[bold red]Error: {e}[/bold red]")