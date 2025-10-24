#!/usr/bin/env python3
"""
Scientific Calculator - Terminal-based scientific calculator

This tool provides a terminal-based scientific calculator with support for scientific functions,
expression evaluation, variables, and history. It features a beautiful interface using the Rich library.

Usage:
    python calculator-cli.py [options]

Examples:
    python calculator-cli.py --expr "sin(1) + 2 * log(10)"
    python calculator-cli.py --interactive
    python calculator-cli.py --history
    python calculator-cli.py --variables
    python calculator-cli.py --clear
"""

import argparse
from rich.console import Console
from rich.prompt import Prompt
from rich.table import Table
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
import math

console = Console()

def safe_eval(expr, variables):
    """
    Safely evaluate a mathematical expression with access to math functions and variables.
    """
    try:
        allowed_names = {
            **math.__dict__,
            **variables
        }
        result = eval(expr, {"__builtins__": {}}, allowed_names)
        return result
    except Exception as e:
        raise ValueError(f"Error evaluating expression: {e}")

def main():
    parser = argparse.ArgumentParser(
        description="Terminal-based scientific calculator",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python calculator-cli.py --expr "sin(1) + 2"
  python calculator-cli.py --interactive
  python calculator-cli.py --history
  python calculator-cli.py --variables
  python calculator-cli.py --clear

In interactive mode:
  calc> 2 + 3
  calc> x = 5
  calc> x * 2
  calc> history
  calc> exit
        """
    )
    parser.add_argument('--expr', help='Evaluate a single expression and exit')
    parser.add_argument('--interactive', '-i', action='store_true', help='Start interactive mode')
    parser.add_argument('--history', action='store_true', help='Show calculation history and exit')
    parser.add_argument('--variables', action='store_true', help='Show variables and exit')
    parser.add_argument('--clear', action='store_true', help='Clear history and variables')

    args = parser.parse_args()

    # Persistent state (would be saved to file in a real app, but kept in memory here)
    variables = {}
    history = []

    if args.clear:
        history = []
        variables = {}
        console.print("[green]History and variables cleared.[/green]")
        return

    if args.history:
        table = Table(title="Calculation History")
        table.add_column("Expression", style="cyan", no_wrap=True)
        table.add_column("Result", style="green")
        for expr, result in history:
            table.add_row(expr, str(result))
        console.print(table)
        return

    if args.variables:
        table = Table(title="Variables")
        table.add_column("Name", style="cyan")
        table.add_column("Value", style="green")
        for name, value in variables.items():
            table.add_row(name, str(value))
        console.print(table)
        return

    if args.expr:
        with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}")) as progress:
            task = progress.add_task("Evaluating expression...", total=1)
            try:
                result = safe_eval(args.expr, variables)
                progress.update(task, advance=1)
                console.print(Panel(f"[bold]{args.expr} = {result}[/bold]", title="Result", border_style="green"))
                history.append((args.expr, result))
            except ValueError as e:
                progress.update(task, advance=1)
                console.print(Panel(str(e), title="Error", border_style="red"))
        return

    # Interactive mode (default if no specific action)
    if not args.interactive and not any([args.expr, args.history, args.variables, args.clear]):
        args.interactive = True

    if args.interactive:
        console.print(Panel("Welcome to Scientific Calculator!\nType 'help' for commands, 'exit' to quit.\nAvailable functions: sin, cos, tan, log, exp, sqrt, etc.", title="Welcome", border_style="blue"))
        while True:
            try:
                expr = Prompt.ask("[bold cyan]calc> [/bold cyan]")
                if expr.lower() == 'exit':
                    break
                elif expr.lower() == 'help':
                    help_text = """
Commands:
- help: Show this help
- history: Show calculation history
- vars: Show variables
- clear: Clear history and variables
- var name = expr: Assign a variable (e.g., var x = 5)
- exit: Quit the calculator
- Any mathematical expression: Evaluate it (e.g., sin(1) + 2, x * 3)

Scientific functions: sin, cos, tan, asin, acos, atan, log, log10, exp, sqrt, pi, e, etc.
                    """
                    console.print(Panel(help_text.strip(), title="Help", border_style="yellow"))
                elif expr.lower() == 'history':
                    table = Table(title="History")
                    table.add_column("Expr", style="cyan", no_wrap=True)
                    table.add_column("Result", style="green")
                    for e, r in history:
                        table.add_row(e, str(r))
                    console.print(table)
                elif expr.lower() == 'vars':
                    table = Table(title="Variables")
                    table.add_column("Name", style="cyan")
                    table.add_column("Value", style="green")
                    for n, v in variables.items():
                        table.add_row(n, str(v))
                    console.print(table)
                elif expr.lower() == 'clear':
                    history = []
                    variables = {}
                    console.print("[green]Cleared history and variables.[/green]")
                elif expr.startswith('var '):
                    # Handle variable assignment
                    try:
                        _, assignment = expr.split('var ', 1)
                        name, val_expr = assignment.split('=', 1)
                        name = name.strip()
                        val_expr = val_expr.strip()
                        val = safe_eval(val_expr, variables)
                        variables[name] = val
                        console.print(f"[green]Set {name} = {val}[/green]")
                    except ValueError as e:
                        console.print(f"[red]{e}[/red]")
                    except Exception:
                        console.print("[red]Invalid variable assignment. Use: var name = expression[/red]")
                else:
                    # Evaluate expression
                    try:
                        result = safe_eval(expr, variables)
                        console.print(f"[bold]{expr} = {result}[/bold]")
                        history.append((expr, result))
                    except ValueError as e:
                        console.print(f"[red]{e}[/red]")
            except KeyboardInterrupt:
                break
        console.print("[yellow]Goodbye![/yellow]")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user[/yellow]")
    except Exception as e:
        console.print(f"[bold red]Error: {e}[/bold red]")