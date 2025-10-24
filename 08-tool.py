#!/usr/bin/env python3
"""
Secure File Shredder - Securely delete files with multiple overwrites

This tool securely deletes files or all files in a directory by overwriting them
multiple times according to the DoD 5220.22-M standard (3 passes: zeros, ones, random)
or with additional random passes. It includes verification, progress bars, and
beautiful colored output.

Features:
- DoD 5220.22-M standard for 3 passes
- Configurable number of additional random passes
- Verification after each pass (for fixed patterns)
- Directory mode with recursive file shredding
- Dry-run mode for simulation
- Progress bars for long operations
- Rich colored output and tables

Usage:
    python file-shredder.py [options] <path>

Examples:
    python file-shredder.py --help
    python file-shredder.py myfile.txt
    python file-shredder.py /path/to/directory --passes 5 --verify
    python file-shredder.py largefile.dat --dry-run --verbose
"""

import argparse
import os
import sys
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn
from rich.table import Table
from rich.panel import Panel
from rich import print as rprint

console = Console()

def shred_file(path, passes, verify, dry_run, verbose, console):
    """Shred a single file with multiple overwrite passes."""
    if dry_run:
        console.print(f"[yellow]Dry run: Would shred {path} with {passes} passes[/yellow]")
        return True

    if not os.path.exists(path):
        console.print(f"[red]Error: File {path} does not exist[/red]")
        return False

    try:
        size = os.path.getsize(path)
        if size == 0:
            if verbose:
                console.print(f"[cyan]Skipping empty file: {path}[/cyan]")
            os.remove(path)
            return True

        with Progress(
            SpinnerColumn(),
            BarColumn(),
            TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
            TextColumn("• {task.description}"),
        ) as progress:
            task = progress.add_task(f"Shredding {os.path.basename(path)}", total=passes * size)
            
            with open(path, 'r+b') as f:
                for pass_num in range(passes):
                    if passes == 3 and pass_num < 3:  # DoD standard
                        if pass_num == 0:
                            pattern = b'\x00'  # All zeros
                            desc = "Pass 1/3: Overwriting with zeros"
                        elif pass_num == 1:
                            pattern = b'\xFF'  # All ones
                            desc = "Pass 2/3: Overwriting with ones"
                        else:
                            pattern = None  # Random
                            desc = "Pass 3/3: Overwriting with random data"
                    else:
                        pattern = None  # Random for additional passes
                        desc = f"Pass {pass_num + 1}/{passes}: Overwriting with random data"
                    
                    progress.update(task, description=desc)
                    
                    f.seek(0)
                    written = 0
                    chunk_size = 4096  # 4KB chunks
                    while written < size:
                        current_chunk = min(chunk_size, size - written)
                        if pattern is None:
                            chunk = os.urandom(current_chunk)
                        else:
                            chunk = pattern * current_chunk
                        f.write(chunk)
                        written += current_chunk
                        progress.update(task, advance=current_chunk)
                    
                    f.flush()
                    os.fsync(f.fileno())  # Force write to disk
                    
                    if verify and pattern is not None:
                        progress.update(task, description=f"Verifying pass {pass_num + 1}")
                        f.seek(0)
                        verified = 0
                        while verified < size:
                            current_chunk = min(chunk_size, size - verified)
                            actual = f.read(current_chunk)
                            expected = pattern * current_chunk
                            if actual != expected:
                                raise ValueError(f"Verification failed on pass {pass_num + 1}")
                            verified += current_chunk
        
        os.remove(path)
        if verbose:
            console.print(f"[green]✓ Shredded: {path}[/green]")
        return True
    
    except PermissionError:
        console.print(f"[red]Error: Permission denied for {path}[/red]")
        return False
    except Exception as e:
        console.print(f"[red]Error shredding {path}: {e}[/red]")
        return False

def main():
    parser = argparse.ArgumentParser(
        description="Securely delete files with multiple overwrites",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s myfile.txt
  %(prog)s /path/to/directory --passes 5 --verify
  %(prog)s largefile.dat --dry-run --verbose
        """
    )
    
    parser.add_argument('path', help='File or directory to shred')
    parser.add_argument('--passes', type=int, default=3, 
                       help='Number of overwrite passes (default: 3, follows DoD 5220.22-M for 3 passes)')
    parser.add_argument('--verify', action='store_true', 
                       help='Verify overwrites after each pass (only for fixed patterns)')
    parser.add_argument('--dry-run', action='store_true', 
                       help='Simulate shredding without actually modifying files')
    parser.add_argument('--verbose', '-v', action='store_true', 
                       help='Show detailed output')
    
    args = parser.parse_args()
    
    if args.passes < 1:
        console.print("[red]Error: Number of passes must be at least 1[/red]")
        sys.exit(1)
    
    path = args.path
    if not os.path.exists(path):
        console.print(f"[red]Error: Path '{path}' does not exist[/red]")
        sys.exit(1)
    
    console.print(Panel(f"Starting Secure File Shredder\nPath: {path}\nPasses: {args.passes}\nVerify: {args.verify}\nDry-run: {args.dry_run}", 
                       title="Configuration", border_style="blue"))
    
    shredded_count = 0
    failed_count = 0
    
    if os.path.isfile(path):
        if shred_file(path, args.passes, args.verify, args.dry_run, args.verbose, console):
            shredded_count += 1
        else:
            failed_count += 1
    elif os.path.isdir(path):
        console.print("[cyan]Directory mode: Shredding all files recursively...[/cyan]")
        for root, dirs, files in os.walk(path):
            for file in files:
                file_path = os.path.join(root, file)
                if shred_file(file_path, args.passes, args.verify, args.dry_run, args.verbose, console):
                    shredded_count += 1
                else:
                    failed_count += 1
    else:
        console.print("[red]Error: Path is neither a file nor a directory[/red]")
        sys.exit(1)
    
    # Summary table
    table = Table(title="Shredding Summary")
    table.add_column("Metric", style="cyan", no_wrap=True)
    table.add_column("Count", style="green")
    table.add_row("Files Shredded", str(shredded_count))
    table.add_row("Failures", str(failed_count))
    console.print(table)
    
    if args.dry_run:
        console.print("[yellow]Dry run completed - no files were actually modified[/yellow]")
    else:
        console.print("[bold green]✓ Secure shredding completed![/bold green]")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user[/yellow]")
    except Exception as e:
        console.print(f"[bold red]Unexpected error: {e}[/bold red]")
        sys.exit(1)