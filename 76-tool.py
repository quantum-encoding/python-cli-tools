#!/usr/bin/env python3
"""
Batch Command Executor - Execute multiple shell commands from file

This tool reads a file containing shell commands (one per line), and executes them either sequentially or in parallel.
Features include dry run mode, comprehensive logging, rich colored output, progress bars, and error handling with continue options.

Examples:
    python batch-executor.py -i commands.txt
    python batch-executor.py -i commands.txt -m parallel -w 4 --dry-run
    python batch-executor.py -i commands.txt -l log.txt --continue-on-error -v
"""

import argparse
import subprocess
import os
from concurrent.futures import ThreadPoolExecutor, as_completed
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn
from rich.table import Table
from rich.panel import Panel
from rich import print as rprint

console = Console()

def read_commands(file_path):
    """Read commands from file, one per line, stripping whitespace."""
    try:
        with open(file_path, 'r') as f:
            commands = [line.strip() for line in f if line.strip()]
        return commands
    except FileNotFoundError:
        raise ValueError(f"Input file '{file_path}' not found.")
    except Exception as e:
        raise ValueError(f"Error reading input file: {e}")

def execute_command(cmd, dry_run=False, log_file=None):
    """Execute a single command and return result."""
    if dry_run:
        result = f"Would execute: {cmd}"
        success = True
    else:
        try:
            proc = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=300)  # 5 min timeout
            success = proc.returncode == 0
            result = proc.stdout.strip() if success else proc.stderr.strip()
        except subprocess.TimeoutExpired:
            success = False
            result = "Command timed out"
        except Exception as e:
            success = False
            result = str(e)
    
    if log_file:
        try:
            with open(log_file, 'a') as lf:
                lf.write(f"Command: {cmd}\nSuccess: {success}\nOutput: {result}\n\n")
        except Exception as e:
            console.print(f"[red]Error writing to log file: {e}[/red]")
    
    return cmd, result, success

def main():
    parser = argparse.ArgumentParser(
        description="Execute multiple shell commands from file",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
    python batch-executor.py -i commands.txt
    python batch-executor.py -i commands.txt -m parallel -w 4 --dry-run
    python batch-executor.py -i commands.txt -l log.txt --continue-on-error -v
        """
    )
    
    parser.add_argument('-i', '--input', required=True, help='File containing commands, one per line')
    parser.add_argument('-m', '--mode', choices=['sequential', 'parallel'], default='sequential', help='Execution mode (default: sequential)')
    parser.add_argument('-d', '--dry-run', action='store_true', help='Dry run mode: show commands without executing')
    parser.add_argument('-l', '--log-file', help='File to log execution results')
    parser.add_argument('-w', '--workers', type=int, default=os.cpu_count(), help=f'Number of workers for parallel mode (default: {os.cpu_count()})')
    parser.add_argument('-c', '--continue-on-error', action='store_true', default=True, help='Continue execution on command failure (default: True)')
    parser.add_argument('-v', '--verbose', action='store_true', help='Verbose output: show details for each command')
    
    args = parser.parse_args()
    
    try:
        commands = read_commands(args.input)
        if not commands:
            console.print("[red]No valid commands found in the input file.[/red]")
            return
        
        console.print(Panel(f"Loaded {len(commands)} commands from '{args.input}'", title="Info", border_style="cyan"))
        
        if args.dry_run:
            console.print("[yellow]Dry run mode enabled: commands will not be executed.[/yellow]")
        
        if args.log_file:
            try:
                with open(args.log_file, 'w') as f:
                    f.write("Batch Command Executor Log\n\n")
                console.print(f"[blue]Logging to '{args.log_file}'[/blue]")
            except Exception as e:
                console.print(f"[red]Error creating log file: {e}[/red]")
                args.log_file = None
        
        results = []
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
            console=console,
        ) as progress:
            task = progress.add_task("Executing commands...", total=len(commands))
            
            if args.mode == 'sequential':
                for cmd in commands:
                    cmd, result, success = execute_command(cmd, args.dry_run, args.log_file)
                    results.append((cmd, result, success))
                    if args.verbose or not success:
                        status = "[green]✓[/green]" if success else "[red]✗[/red]"
                        console.print(f"{status} {cmd}")
                        if not success:
                            console.print(f"[red]Error: {result}[/red]")
                    progress.update(task, advance=1)
                    if not success and not args.continue_on_error:
                        console.print("[red]Stopping execution due to error (continue-on-error is False).[/red]")
                        break
            else:  # parallel
                with ThreadPoolExecutor(max_workers=args.workers) as executor:
                    futures = {executor.submit(execute_command, cmd, args.dry_run, args.log_file): cmd for cmd in commands}
                    for future in as_completed(futures):
                        cmd, result, success = future.result()
                        results.append((cmd, result, success))
                        if args.verbose or not success:
                            status = "[green]✓[/green]" if success else "[red]✗[/red]"
                            console.print(f"{status} {cmd}")
                            if not success:
                                console.print(f"[red]Error: {result}[/red]")
                        progress.update(task, advance=1)
                        # In parallel mode, always continue for simplicity
        
        # Summary table
        table = Table(title="Execution Summary")
        table.add_column("Command", style="cyan", no_wrap=True)
        table.add_column("Success", style="green")
        table.add_column("Output", style="dim")
        for cmd, result, success in results:
            status = "[green]Yes[/green]" if success else "[red]No[/red]"
            truncated_result = result[:100] + "..." if len(result) > 100 else result
            table.add_row(cmd, status, truncated_result)
        console.print(table)
        
        successful = sum(1 for _, _, s in results if s)
        console.print(f"[bold green]{successful}/{len(commands)} commands succeeded.[/bold green]")
        
        if args.log_file:
            console.print(f"[blue]Full log saved to '{args.log_file}'[/blue]")
        
        console.print("[bold green]Execution complete![/bold green]")
    
    except ValueError as e:
        console.print(f"[red]Input error: {e}[/red]")
    except Exception as e:
        console.print(f"[bold red]Unexpected error: {e}[/bold red]")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user.[/yellow]")
    except Exception as e:
        console.print(f"[bold red]Fatal error: {e}[/bold red]")