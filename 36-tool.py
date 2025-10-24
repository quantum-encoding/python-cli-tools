#!/usr/bin/env python3
"""
Interactive Regex Tester - Test regular expressions with match highlighting

DESCRIPTION:
A powerful CLI tool for testing and experimenting with regular expressions.
Features live testing with colored match highlighting, group extraction display,
replace mode for substitutions, and a built-in pattern library for common regexes.

FEATURES:
- Live interactive testing: Enter regex patterns and test text to see matches highlighted
- Group extraction: Display captured groups with detailed information
- Replace mode: Perform and preview regex substitutions
- Pattern library: Save, load, and manage common regex patterns
- File input/output: Process text from files with progress bars
- Beautiful output: All output uses Rich library for colors, tables, and panels

USAGE:
    python regex-tester.py [options]

EXAMPLES:
    # Interactive mode (default)
    python regex-tester.py

    # Test regex on a file
    python regex-tester.py --input sample.txt --regex "\\d+"

    # Replace mode with file output
    python regex-tester.py --input sample.txt --regex "\\s+" --replace "_" --output result.txt

    # Show pattern library
    python regex-tester.py --library

    # Add pattern to library
    python regex-tester.py --add-pattern "email" "[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+"

    # Verbose output
    python regex-tester.py --verbose --input sample.txt --regex "\\w+"

OPTIONS:
    --help, -h          Show this help message and exit
    --input, -i FILE    Input file to test regex on
    --output, -o FILE   Output file for replace mode results
    --regex, -r PATTERN Specify regex pattern (overrides interactive mode)
    --replace, -s TEXT  Replacement text for replace mode
    --library, -l       Show pattern library
    --add-pattern NAME PATTERN  Add pattern to library
    --verbose, -v       Verbose output with detailed information
    --flags FLAGS       Regex flags (e.g., 're.IGNORECASE|re.MULTILINE')

LIBRARY PATTERNS:
    email: [a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+
    phone: \b\d{3}[-.]?\d{3}[-.]?\d{4}\b
    url: https?://[^\s]+
    date: \b\d{1,2}/\d{1,2}/\d{2,4}\b
"""

import argparse
import re
import json
import os
from pathlib import Path
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn
from rich.table import Table
from rich.panel import Panel
from rich.text import Text
from rich.prompt import Prompt, Confirm
from rich.columns import Columns
from rich import print as rprint

console = Console()

class RegexTester:
    def __init__(self):
        self.library_file = Path.home() / ".regex_tester_library.json"
        self.library = self.load_library()

    def load_library(self):
        """Load pattern library from file."""
        if self.library_file.exists():
            try:
                with open(self.library_file, 'r') as f:
                    return json.load(f)
            except json.JSONDecodeError:
                console.print("[yellow]Warning: Could not load library file. Starting fresh.[/yellow]")
        return {}

    def save_library(self):
        """Save pattern library to file."""
        with open(self.library_file, 'w') as f:
            json.dump(self.library, f, indent=2)

    def add_pattern(self, name, pattern):
        """Add a pattern to the library."""
        self.library[name] = pattern
        self.save_library()
        console.print(f"[green]✓ Pattern '{name}' added to library.[/green]")

    def show_library(self):
        """Display the pattern library."""
        if not self.library:
            console.print("[yellow]Library is empty. Use --add-pattern to add some patterns.[/yellow]")
            return

        table = Table(title="Regex Pattern Library", show_header=True, header_style="bold magenta")
        table.add_column("Name", style="cyan", no_wrap=True)
        table.add_column("Pattern", style="green")
        table.add_column("Description", style="yellow")

        descriptions = {
            "email": "Match email addresses",
            "phone": "Match US phone numbers",
            "url": "Match HTTP/HTTPS URLs",
            "date": "Match MM/DD/YYYY dates"
        }

        for name, pattern in self.library.items():
            desc = descriptions.get(name, "")
            table.add_row(name, pattern, desc)

        console.print(table)

    def compile_regex(self, pattern, flags_str=None):
        """Compile regex with optional flags."""
        flags = 0
        if flags_str:
            for flag in flags_str.split('|'):
                flag = flag.strip()
                if hasattr(re, flag):
                    flags |= getattr(re, flag)
                else:
                    raise ValueError(f"Invalid flag: {flag}")

        try:
            return re.compile(pattern, flags)
        except re.error as e:
            raise ValueError(f"Invalid regex pattern: {e}")

    def highlight_matches(self, text, regex):
        """Highlight regex matches in text using Rich."""
        matches = list(regex.finditer(text))
        if not matches:
            return Text(text, style="dim")

        highlighted = Text()
        last_end = 0

        for match in matches:
            # Add text before match
            highlighted.append(text[last_end:match.start()], style="white")

            # Add highlighted match
            highlighted.append(text[match.start():match.end()], style="bold red on yellow")

            last_end = match.end()

        # Add remaining text
        highlighted.append(text[last_end:], style="white")

        return highlighted

    def display_groups(self, match):
        """Display captured groups in a table."""
        if not match.groups():
            console.print("[dim]No capture groups found.[/dim]")
            return

        table = Table(title="Captured Groups", show_header=True, header_style="bold blue")
        table.add_column("Group #", style="cyan", justify="right")
        table.add_column("Content", style="green")
        table.add_column("Start-End", style="yellow")

        for i, group in enumerate(match.groups(), 1):
            if group is not None:
                start, end = match.span(i)
                table.add_row(str(i), repr(group), f"{start}-{end}")

        console.print(table)

    def test_regex(self, text, regex, verbose=False):
        """Test regex on text and display results."""
        matches = list(regex.finditer(text))

        # Summary panel
        summary = f"Pattern: {regex.pattern}\nFlags: {regex.flags}\nMatches found: {len(matches)}"
        if matches:
            summary += f"\nFirst match: {matches[0].group()!r}"
        console.print(Panel(summary, title="[bold]Regex Test Results[/bold]", border_style="blue"))

        # Highlighted text
        console.print("\n[bold]Highlighted Matches:[/bold]")
        highlighted = self.highlight_matches(text, regex)
        console.print(highlighted)

        if verbose and matches:
            console.print("\n[bold]Detailed Match Information:[/bold]")
            for i, match in enumerate(matches[:5], 1):  # Show first 5 matches
                console.print(f"\n[cyan]Match {i}:[/cyan] {match.group()!r} at position {match.start()}-{match.end()}")
                self.display_groups(match)

            if len(matches) > 5:
                console.print(f"[dim]... and {len(matches) - 5} more matches[/dim]")

    def replace_mode(self, text, regex, replacement):
        """Perform regex replacement and show before/after."""
        original = Text(text)
        result = regex.sub(replacement, text)
        replaced = Text(result)

        console.print(Panel("Replace Mode", title="[bold]Replace Operation[/bold]", border_style="green"))
        console.print("[bold]Original:[/bold]")
        console.print(original)

        console.print(f"\n[bold]Pattern:[/bold] {regex.pattern}")
        console.print(f"[bold]Replacement:[/bold] {replacement!r}")

        console.print("\n[bold]Result:[/bold]")
        console.print(replaced)

        return result

    def process_file(self, input_file, regex, replacement=None, output_file=None, verbose=False):
        """Process a file with regex, optionally performing replacement."""
        input_path = Path(input_file)
        if not input_path.exists():
            raise FileNotFoundError(f"Input file not found: {input_file}")

        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
        ) as progress:
            task = progress.add_task("Reading file...", total=100)
            with open(input_path, 'r', encoding='utf-8') as f:
                text = f.read()
            progress.update(task, completed=50)

            task = progress.add_task("Processing...", total=100)
            if replacement is not None:
                result = self.replace_mode(text, regex, replacement)
                progress.update(task, completed=100)

                if output_file:
                    with open(output_file, 'w', encoding='utf-8') as f:
                        f.write(result)
                    console.print(f"[green]✓ Results written to {output_file}[/green]")
                else:
                    console.print("[yellow]No output file specified. Results not saved.[/yellow]")
            else:
                self.test_regex(text, regex, verbose)
                progress.update(task, completed=100)

    def interactive_mode(self):
        """Run interactive regex testing mode."""
        console.print(Panel(
            "[bold green]Welcome to Interactive Regex Tester![/bold green]\n\n"
            "Enter regex patterns and test text. Type 'help' for commands, 'quit' to exit.",
            title="Interactive Mode",
            border_style="green"
        ))

        while True:
            try:
                console.print("\n[bold cyan]Regex Pattern:[/bold cyan] ", end="")
                pattern_input = input().strip()

                if pattern_input.lower() in ['quit', 'exit', 'q']:
                    break
                elif pattern_input.lower() == 'help':
                    self.show_help()
                    continue
                elif pattern_input.lower() == 'library':
                    self.show_library()
                    continue
                elif pattern_input.startswith('add '):
                    parts = pattern_input.split(' ', 2)
                    if len(parts) == 3:
                        name, pattern = parts[1], parts[2]
                        self.add_pattern(name, pattern)
                    else:
                        console.print("[red]Usage: add <name> <pattern>[/red]")
                    continue

                if not pattern_input:
                    console.print("[yellow]Please enter a regex pattern.[/yellow]")
                    continue

                # Get flags
                console.print("[bold cyan]Flags (optional, e.g., 're.IGNORECASE'):[/bold cyan] ", end="")
                flags_input = input().strip()

                try:
                    regex = self.compile_regex(pattern_input, flags_input or None)
                except ValueError as e:
                    console.print(f"[red]{e}[/red]")
                    continue

                console.print("[bold cyan]Test Text:[/bold cyan]")
                text = self.get_multiline_input()

                if not text.strip():
                    console.print("[yellow]Please enter some test text.[/yellow]")
                    continue

                # Ask for mode
                mode = Prompt.ask("Choose mode", choices=["test", "replace"], default="test")

                if mode == "replace":
                    replacement = Prompt.ask("Replacement text")
                    self.replace_mode(text, regex, replacement)
                else:
                    verbose = Confirm.ask("Show verbose output?", default=False)
                    self.test_regex(text, regex, verbose)

            except KeyboardInterrupt:
                console.print("\n[yellow]Operation cancelled.[/yellow]")
                break
            except Exception as e:
                console.print(f"[red]Error: {e}[/red]")

    def get_multiline_input(self):
        """Get multiline input until empty line."""
        lines = []
        while True:
            line = input()
            if line.strip() == "":
                break
            lines.append(line)
        return "\n".join(lines)

    def show_help(self):
        """Show interactive help."""
        help_text = """
[bold]Interactive Commands:[/bold]

• Enter a regex pattern to test
• 'library' - Show pattern library
• 'add <name> <pattern>' - Add pattern to library
• 'help' - Show this help
• 'quit' - Exit interactive mode

[bold]Examples:[/bold]

Pattern: \d+
Text: The year is 2023 and I have 5 apples.

Pattern: (\w+)@(\w+)\.(\w+)
Text: Contact me at user@example.com
        """
        console.print(Panel(help_text, title="Help", border_style="blue"))

def main():
    parser = argparse.ArgumentParser(
        description="Interactive Regex Tester - Test regular expressions with match highlighting",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__.split('USAGE:')[0].strip()
    )

    parser.add_argument('--input', '-i', help='Input file to test regex on')
    parser.add_argument('--output', '-o', help='Output file for replace mode results')
    parser.add_argument('--regex', '-r', help='Regex pattern to test')
    parser.add_argument('--replace', '-s', help='Replacement text for replace mode')
    parser.add_argument('--flags', help='Regex flags (e.g., "re.IGNORECASE|re.MULTILINE")')
    parser.add_argument('--library', '-l', action='store_true', help='Show pattern library')
    parser.add_argument('--add-pattern', nargs=2, metavar=('NAME', 'PATTERN'), help='Add pattern to library')
    parser.add_argument('--verbose', '-v', action='store_true', help='Verbose output')

    args = parser.parse_args()

    tester = RegexTester()

    try:
        if args.add_pattern:
            name, pattern = args.add_pattern
            tester.add_pattern(name, pattern)
            return

        if args.library:
            tester.show_library()
            return

        if args.input:
            if not args.regex:
                console.print("[red]Error: --regex is required when using --input[/red]")
                return

            regex = tester.compile_regex(args.regex, args.flags)
            tester.process_file(args.input, regex, args.replace, args.output, args.verbose)
        elif args.regex:
            # Test on stdin or prompt for text
            if args.replace:
                console.print("[red]Error: --replace requires --input file[/red]")
                return

            regex = tester.compile_regex(args.regex, args.flags)
            console.print("Enter test text (Ctrl+D to finish):")
            try:
                import sys
                text = sys.stdin.read()
                tester.test_regex(text, regex, args.verbose)
            except KeyboardInterrupt:
                console.print("\n[yellow]Cancelled.[/yellow]")
        else:
            # Interactive mode
            tester.interactive_mode()

    except Exception as e:
        console.print(f"[bold red]Error: {e}[/bold red]")
        return 1

    return 0

if __name__ == "__main__":
    try:
        exit(main())
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user[/yellow]")
    except Exception as e:
        console.print(f"[bold red]Unexpected error: {e}[/bold red]")