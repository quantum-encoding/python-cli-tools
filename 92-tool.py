#!/usr/bin/env python3
"""
ASCII Table Generator - Display ASCII character table

This tool generates and displays an ASCII character table with options for full display,
searching specific characters, and viewing ranges. Each entry shows the decimal value,
hexadecimal value, the character itself, and the ASCII name (if available).

Usage:
    python ascii-table.py full
    python ascii-table.py search "A"
    python ascii-table.py range 32 126
    python ascii-table.py --help

Examples:
    # Display the full ASCII table (0-127)
    python ascii-table.py full

    # Search for characters containing "space"
    python ascii-table.py search space

    # Display characters from 65 to 90 (A-Z)
    python ascii-table.py range 65 90

    # Get help
    python ascii-table.py --help
"""

import argparse
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.table import Table
from rich.panel import Panel
from rich import print as rprint
import sys

console = Console()

# ASCII names dictionary (partial, for common characters)
ASCII_NAMES = {
    0: "NUL (Null)",
    1: "SOH (Start of Heading)",
    2: "STX (Start of Text)",
    3: "ETX (End of Text)",
    4: "EOT (End of Transmission)",
    5: "ENQ (Enquiry)",
    6: "ACK (Acknowledge)",
    7: "BEL (Bell)",
    8: "BS (Backspace)",
    9: "HT (Horizontal Tab)",
    10: "LF (Line Feed)",
    11: "VT (Vertical Tab)",
    12: "FF (Form Feed)",
    13: "CR (Carriage Return)",
    14: "SO (Shift Out)",
    15: "SI (Shift In)",
    16: "DLE (Data Link Escape)",
    17: "DC1 (Device Control 1)",
    18: "DC2 (Device Control 2)",
    19: "DC3 (Device Control 3)",
    20: "DC4 (Device Control 4)",
    21: "NAK (Negative Acknowledge)",
    22: "SYN (Synchronous Idle)",
    23: "ETB (End of Transmission Block)",
    24: "CAN (Cancel)",
    25: "EM (End of Medium)",
    26: "SUB (Substitute)",
    27: "ESC (Escape)",
    28: "FS (File Separator)",
    29: "GS (Group Separator)",
    30: "RS (Record Separator)",
    31: "US (Unit Separator)",
    32: "SP (Space)",
    33: "!",
    34: '"',
    35: "#",
    36: "$",
    37: "%",
    38: "&",
    39: "'",
    40: "(",
    41: ")",
    42: "*",
    43: "+",
    44: ",",
    45: "-",
    46: ".",
    47: "/",
    48: "0",
    49: "1",
    50: "2",
    51: "3",
    52: "4",
    53: "5",
    54: "6",
    55: "7",
    56: "8",
    57: "9",
    58: ":",
    59: ";",
    60: "<",
    61: "=",
    62: ">",
    63: "?",
    64: "@",
    65: "A",
    66: "B",
    67: "C",
    68: "D",
    69: "E",
    70: "F",
    71: "G",
    72: "H",
    73: "I",
    74: "J",
    75: "K",
    76: "L",
    77: "M",
    78: "N",
    79: "O",
    80: "P",
    81: "Q",
    82: "R",
    83: "S",
    84: "T",
    85: "U",
    86: "V",
    87: "W",
    88: "X",
    89: "Y",
    90: "Z",
    91: "[",
    92: "\\",
    93: "]",
    94: "^",
    95: "_",
    96: "`",
    97: "a",
    98: "b",
    99: "c",
    100: "d",
    101: "e",
    102: "f",
    103: "g",
    104: "h",
    105: "i",
    106: "j",
    107: "k",
    108: "l",
    109: "m",
    110: "n",
    111: "o",
    112: "p",
    113: "q",
    114: "r",
    115: "s",
    116: "t",
    117: "u",
    118: "v",
    119: "w",
    120: "x",
    121: "y",
    122: "z",
    123: "{",
    124: "|",
    125: "}",
    126: "~",
    127: "DEL (Delete)",
}

def get_ascii_name(code):
    """Get the ASCII name for a given code, or the character if printable."""
    if code in ASCII_NAMES:
        return ASCII_NAMES[code]
    elif 32 <= code <= 126:
        return chr(code)
    else:
        return f"({chr(code)})" if chr(code).isprintable() else "Non-printable"

def display_table(characters, title):
    """Display a table of ASCII characters using Rich."""
    table = Table(title=title, show_header=True, header_style="bold magenta")
    table.add_column("Dec", style="cyan", justify="right")
    table.add_column("Hex", style="green", justify="center")
    table.add_column("Char", style="yellow", justify="center")
    table.add_column("Name", style="white")

    for code in characters:
        char = chr(code)
        display_char = char if char.isprintable() else " "
        table.add_row(str(code), f"0x{code:02X}", display_char, get_ascii_name(code))

    console.print(table)

def cmd_full():
    """Display the full ASCII table (0-127)."""
    with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"), transient=True) as progress:
        task = progress.add_task("Generating full ASCII table...", total=128)
        characters = []
        for i in range(128):
            characters.append(i)
            progress.update(task, advance=1)
    display_table(characters, "Full ASCII Table (0-127)")

def cmd_search(query):
    """Search for ASCII characters matching the query (case-insensitive)."""
    query_lower = query.lower()
    matches = []
    for code in range(128):
        name = get_ascii_name(code).lower()
        if query_lower in name or query_lower in str(code) or query_lower in f"0x{code:02X}".lower():
            matches.append(code)
    if not matches:
        console.print(Panel(f"No matches found for '{query}'", title="Search Results", border_style="red"))
        return
    display_table(matches, f"Search Results for '{query}' ({len(matches)} matches)")

def cmd_range(start, end):
    """Display ASCII characters in the specified range."""
    try:
        start = int(start)
        end = int(end)
        if start < 0 or end > 127 or start > end:
            raise ValueError("Invalid range")
    except ValueError:
        console.print(Panel("Invalid range. Start and end must be integers between 0 and 127, with start <= end.", title="Error", border_style="red"))
        return
    characters = list(range(start, end + 1))
    display_table(characters, f"ASCII Table Range ({start}-{end})")

def main():
    parser = argparse.ArgumentParser(
        description="ASCII Table Generator - Display ASCII character table",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python ascii-table.py full
  python ascii-table.py search "space"
  python ascii-table.py range 65 90
        """
    )

    subparsers = parser.add_subparsers(dest="command", help="Available commands", required=True)

    # Full table command
    subparsers.add_parser("full", help="Display the full ASCII table (0-127)")

    # Search command
    search_parser = subparsers.add_parser("search", help="Search for ASCII characters")
    search_parser.add_argument("query", help="Search query (e.g., 'space', '65', '0x41')")

    # Range command
    range_parser = subparsers.add_parser("range", help="Display ASCII characters in a range")
    range_parser.add_argument("start", help="Starting ASCII code (0-127)")
    range_parser.add_argument("end", help="Ending ASCII code (0-127)")

    args = parser.parse_args()

    if args.command == "full":
        cmd_full()
    elif args.command == "search":
        cmd_search(args.query)
    elif args.command == "range":
        cmd_range(args.start, args.end)

    console.print("[bold green]✓ Operation complete![/bold green]")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user[/yellow]")
    except Exception as e:
        console.print(f"[bold red]Error: {e}[/bold red]")
        sys.exit(1)