#!/usr/bin/env python3
"""
Advanced Word Counter - Count words, characters, sentences with statistics

This tool analyzes text input and provides detailed metrics including word count,
character count, sentence count, estimated reading time, and frequency analysis of words.
Results can be exported to a file for further use.

Usage:
    python word-counter.py [options]

Examples:
    # Analyze text from a file
    python word-counter.py --input sample.txt

    # Analyze text from stdin
    echo "Hello world. This is a test." | python word-counter.py

    # Export results to a file
    python word-counter.py --input sample.txt --output results.json --export

    # Verbose output with frequency analysis
    python word-counter.py --input sample.txt --verbose --top 10
"""

import argparse
import sys
import json
import re
from collections import Counter
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.table import Table
from rich.panel import Panel
from rich import print as rprint

console = Console()

def count_words(text):
    """Count words in text."""
    words = re.findall(r'\b\w+\b', text)
    return len(words), words

def count_characters(text):
    """Count total and printable characters."""
    total = len(text)
    printable = len(re.sub(r'\s+', '', text))
    return total, printable

def count_sentences(text):
    """Count sentences in text."""
    sentences = re.split(r'[.!?]+', text)
    sentences = [s.strip() for s in sentences if s.strip()]
    return len(sentences)

def estimate_reading_time(word_count, wpm=200):
    """Estimate reading time in minutes."""
    return word_count / wpm

def frequency_analysis(words, top_n=10):
    """Get most common words."""
    counter = Counter(words)
    return counter.most_common(top_n)

def analyze_text(text, verbose=False, top_n=10):
    """Analyze the text and return metrics."""
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        transient=True,
    ) as progress:
        task = progress.add_task("Analyzing text...", total=4)

        word_count, words = count_words(text)
        progress.update(task, advance=1)

        char_total, char_printable = count_characters(text)
        progress.update(task, advance=1)

        sentence_count = count_sentences(text)
        progress.update(task, advance=1)

        reading_time = estimate_reading_time(word_count)
        progress.update(task, advance=1)

        freq = frequency_analysis(words, top_n) if verbose else None

    return {
        'word_count': word_count,
        'char_total': char_total,
        'char_printable': char_printable,
        'sentence_count': sentence_count,
        'reading_time': reading_time,
        'frequency': freq
    }

def display_results(results, verbose=False):
    """Display results using rich."""
    table = Table(title="Text Analysis Results")
    table.add_column("Metric", style="cyan", no_wrap=True)
    table.add_column("Value", style="green")

    table.add_row("Words", str(results['word_count']))
    table.add_row("Total Characters", str(results['char_total']))
    table.add_row("Printable Characters", str(results['char_printable']))
    table.add_row("Sentences", str(results['sentence_count']))
    table.add_row("Estimated Reading Time (min)", ".2f")

    console.print(table)

    if verbose and results['frequency']:
        freq_table = Table(title="Top Words")
        freq_table.add_column("Word", style="magenta")
        freq_table.add_column("Count", style="yellow")
        for word, count in results['frequency']:
            freq_table.add_row(word, str(count))
        console.print(freq_table)

def export_results(results, output_file):
    """Export results to a JSON file."""
    with open(output_file, 'w') as f:
        json.dump(results, f, indent=4)
    console.print(f"[bold green]Results exported to {output_file}[/bold green]")

def main():
    parser = argparse.ArgumentParser(
        description="Advanced Word Counter - Count words, characters, sentences with statistics",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python word-counter.py --input sample.txt
  python word-counter.py --input sample.txt --output results.json --export --verbose --top 10
        """
    )

    parser.add_argument('--input', '-i', type=str, help='Input file path (reads from stdin if not provided)')
    parser.add_argument('--output', '-o', type=str, help='Output file for export')
    parser.add_argument('--export', action='store_true', help='Export results to JSON file (requires --output)')
    parser.add_argument('--verbose', '-v', action='store_true', help='Show detailed output including word frequency')
    parser.add_argument('--top', type=int, default=10, help='Number of top words to show in frequency analysis (default: 10)')

    args = parser.parse_args()

    # Get input text
    if args.input:
        try:
            with open(args.input, 'r') as f:
                text = f.read()
        except FileNotFoundError:
            console.print(f"[bold red]Error: File '{args.input}' not found.[/bold red]")
            return
    else:
        console.print("[cyan]Reading from stdin... (Ctrl+D to end)[/cyan]")
        text = sys.stdin.read()

    if not text.strip():
        console.print("[bold yellow]Warning: No text provided.[/bold yellow]")
        return

    # Analyze
    results = analyze_text(text, verbose=args.verbose, top_n=args.top)

    # Display
    display_results(results, verbose=args.verbose)

    # Export if requested
    if args.export:
        if not args.output:
            console.print("[bold red]Error: --output required for export.[/bold red]")
            return
        export_results(results, args.output)

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user[/yellow]")
    except Exception as e:
        console.print(f"[bold red]Error: {e}[/bold red]")