#!/usr/bin/env python3
"""
Lorem Ipsum Generator - Generate placeholder text in various formats

This CLI tool generates Lorem Ipsum placeholder text in multiple languages,
supporting custom lengths in paragraphs or words, with optional HTML formatting.

Features:
- Generate text by paragraphs or words
- Support for multiple languages: latin, english, french, spanish
- Custom length specification
- HTML output format
- Beautiful rich library output with colors and progress bars
- Save output to file or display in console

Usage:
    python lorem-generator.py --help
    python lorem-generator.py --paragraphs 3 --language english
    python lorem-generator.py --words 100 --language latin --html
    python lorem-generator.py --paragraphs 5 --language french --output sample.txt

Examples:
    Generate 3 paragraphs in English:
    lorem-generator.py --paragraphs 3 --language english

    Generate 100 words in Latin with HTML formatting:
    lorem-generator.py --words 100 --language latin --html

    Save 2 paragraphs in Spanish to a file:
    lorem-generator.py --paragraphs 2 --language spanish --output output.html --html
"""

import argparse
import random
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.panel import Panel
from rich import print as rprint

console = Console()

# Word lists for different languages (simplified Lorem Ipsum style)
WORD_LISTS = {
    "latin": [
        "lorem", "ipsum", "dolor", "sit", "amet", "consectetur", "adipiscing", "elit",
        "sed", "do", "eiusmod", "tempor", "incididunt", "ut", "labore", "et", "dolore",
        "magna", "aliqua", "ut", "enim", "ad", "minim", "veniam", "quis", "nostrud",
        "exercitation", "ullamco", "laboris", "nisi", "ut", "aliquip", "ex", "ea",
        "commodo", "consequat", "duis", "aute", "irure", "dolor", "in", "reprehenderit",
        "in", "voluptate", "velit", "esse", "cillum", "dolore", "eu", "fugiat", "nulla",
        "pariatur", "excepteur", "sint", "occaecat", "cupidatat", "non", "proident",
        "sunt", "in", "culpa", "qui", "officia", "deserunt", "mollit", "anim", "id",
        "est", "laborum"
    ],
    "english": [
        "the", "quick", "brown", "fox", "jumps", "over", "lazy", "dog", "a", "an",
        "and", "but", "or", "yet", "so", "for", "nor", "because", "although", "since",
        "while", "if", "then", "than", "that", "which", "who", "whom", "whose",
        "where", "when", "why", "how", "what", "all", "some", "many", "much", "few",
        "little", "one", "two", "three", "first", "last", "next", "good", "bad",
        "big", "small", "long", "short", "hot", "cold", "new", "old", "high",
        "low", "right", "wrong", "yes", "no", "here", "there", "now", "then",
        "before", "after", "up", "down", "in", "out", "on", "off", "over", "under"
    ],
    "french": [
        "le", "la", "les", "de", "du", "des", "et", "à", "un", "une", "il", "elle",
        "nous", "vous", "ils", "elles", "je", "tu", "ce", "cette", "ces", "mon",
        "ma", "mes", "ton", "ta", "tes", "son", "sa", "ses", "notre", "nos",
        "votre", "vos", "leur", "leurs", "qui", "que", "quoi", "dont", "où",
        "quand", "comment", "pourquoi", "si", "mais", "ou", "et", "donc", "or",
        "ni", "car", "comme", "lorsque", "puisque", "quoique", "bien", "mal",
        "beaucoup", "peu", "tout", "rien", "autre", "même", "ici", "là", "maintenant",
        "alors", "avant", "après", "dessus", "dessous", "dedans", "dehors"
    ],
    "spanish": [
        "el", "la", "los", "las", "de", "del", "a", "al", "un", "una", "y", "o",
        "pero", "que", "como", "si", "porque", "aunque", "cuando", "donde", "quien",
        "cual", "cuanto", "como", "cuando", "donde", "por", "para", "con", "sin",
        "sobre", "bajo", "ante", "tras", "durante", "desde", "hasta", "entre",
        "contra", "según", "sin", "sobre", "tras", "durante", "desde", "hasta",
        "muy", "poco", "todo", "nada", "otro", "mismo", "aquí", "allí", "ahora",
        "entonces", "antes", "después", "arriba", "abajo", "dentro", "fuera"
    ]
}

def get_words(language):
    if language not in WORD_LISTS:
        raise ValueError(f"Unsupported language: {language}. Supported: {', '.join(WORD_LISTS.keys())}")
    return WORD_LISTS[language]

def generate_text(language, mode, count):
    words = get_words(language)
    if count <= 0:
        raise ValueError("Count must be a positive integer.")

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console
    ) as progress:
        task = progress.add_task(f"Generating {mode} in {language}...", total=count)

        if mode == "words":
            if count > len(words):
                # Repeat words if count exceeds list
                full_cycles = count // len(words)
                remainder = count % len(words)
                selected = words * full_cycles + random.sample(words, remainder)
            else:
                selected = random.sample(words, count)
            text = " ".join(selected)
            progress.update(task, completed=count)
        elif mode == "paragraphs":
            paragraphs = []
            words_per_para = 80  # Approximate words per paragraph
            for i in range(count):
                para_length = random.randint(60, 100)
                para_words = random.sample(words, para_length)
                sentences = [" ".join(para_words[j:j+10]) + "." for j in range(0, len(para_words), 10)]
                paragraph = " ".join(sentences)
                paragraphs.append(paragraph)
                progress.update(task, advance=1)
            text = "\n\n".join(paragraphs)
        else:
            raise ValueError("Invalid mode. Choose 'paragraphs' or 'words'.")
    return text

def format_html(text, mode):
    if mode == "paragraphs":
        paragraphs = text.split("\n\n")
        html_parts = [f"<p>{p}</p>" for p in paragraphs]
        return "\n".join(html_parts)
    else:
        return f"<p>{text}</p>"

def main():
    parser = argparse.ArgumentParser(
        description="Generate placeholder text in various formats",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s --paragraphs 3 --language english
  %(prog)s --words 100 --language latin --html
  %(prog)s --paragraphs 2 --language spanish --output sample.html --html
        """
    )

    parser.add_argument(
        "--paragraphs", "-p",
        type=int,
        help="Number of paragraphs to generate (mutually exclusive with --words)"
    )
    parser.add_argument(
        "--words", "-w",
        type=int,
        help="Number of words to generate (mutually exclusive with --paragraphs)"
    )
    parser.add_argument(
        "--language", "-l",
        choices=WORD_LISTS.keys(),
        default="latin",
        help="Language for the text (default: latin)"
    )
    parser.add_argument(
        "--html",
        action="store_true",
        help="Output in HTML format"
    )
    parser.add_argument(
        "--output", "-o",
        help="Output file to save the text (default: print to console)"
    )

    args = parser.parse_args()

    # Validate arguments
    if not (args.paragraphs or args.words):
        parser.error("You must specify either --paragraphs or --words.")
    if args.paragraphs and args.words:
        parser.error("Cannot specify both --paragraphs and --words.")
    if args.paragraphs and args.paragraphs <= 0:
        parser.error("--paragraphs must be a positive integer.")
    if args.words and args.words <= 0:
        parser.error("--words must be a positive integer.")

    mode = "paragraphs" if args.paragraphs else "words"
    count = args.paragraphs if args.paragraphs else args.words

    try:
        console.print(Panel(f"Generating {count} {mode} in {args.language}...", title="[bold cyan]Lorem Ipsum Generator[/bold cyan]", border_style="blue"))

        text = generate_text(args.language, mode, count)

        if args.html:
            text = format_html(text, mode)

        if args.output:
            with open(args.output, "w") as f:
                f.write(text)
            console.print(f"[bold green]✓ Text saved to {args.output}[/bold green]")
        else:
            console.print(Panel(text, title="[bold green]Generated Text[/bold green]", border_style="green"))

        console.print("[bold green]✓ Generation complete![/bold green]")

    except ValueError as e:
        console.print(f"[bold red]Error: {e}[/bold red]")
    except Exception as e:
        console.print(f"[bold red]Unexpected error: {e}[/bold red]")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user[/yellow]")