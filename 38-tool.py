#!/usr/bin/env python3
"""
Markdown to HTML Converter

A command-line tool to convert Markdown files to styled HTML with GitHub-like appearance,
syntax highlighting, table of contents generation, and customizable templates.

Features:
- GitHub-style CSS for beautiful rendering
- Syntax highlighting for code blocks using Pygments
- Automatic table of contents generation
- HTML template with embedded CSS
- Rich CLI output with colors, progress bars, and tables

Usage:
    python markdown-to-html.py -i input.md -o output.html
    python markdown-to-html.py --input file.md --output file.html --title "My Document"
    python markdown-to-html.py -i *.md -o output_dir/  # For multiple files (output as directory)

Examples:
    # Basic conversion
    python markdown-to-html.py -i README.md -o README.html

    # With custom title
    python markdown-to-html.py -i doc.md -o doc.html --title "Project Documentation"

    # Batch conversion (output directory)
    python markdown-to-html.py -i *.md -o ./html_output/

    # Verbose output
    python markdown-to-html.py -i file.md -o file.html -v
"""

import argparse
import os
import glob
from pathlib import Path
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn
from rich.table import Table
from rich.panel import Panel
import markdown
from markdown.extensions.codehilite import CodeHiliteExtension
from markdown.extensions.toc import TocExtension

console = Console()

# GitHub-like CSS for styling
GITHUB_CSS = """
body {
    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif;
    line-height: 1.6;
    color: #24292e;
    background-color: #ffffff;
    margin: 0;
    padding: 20px;
    max-width: 800px;
    margin: 0 auto;
}
.container {
    max-width: 800px;
    margin: 0 auto;
    padding: 20px;
}
h1, h2, h3, h4, h5, h6 {
    margin-top: 24px;
    margin-bottom: 16px;
    font-weight: 600;
    line-height: 1.25;
    color: #24292e;
}
h1 {
    font-size: 2em;
    border-bottom: 1px solid #eaecef;
    padding-bottom: 0.3em;
}
h2 {
    font-size: 1.5em;
    border-bottom: 1px solid #eaecef;
    padding-bottom: 0.3em;
}
p {
    margin-bottom: 16px;
}
code {
    background-color: rgba(27,31,35,0.05);
    border-radius: 3px;
    padding: 0.2em 0.4em;
    font-family: 'SFMono-Regular', Consolas, 'Liberation Mono', Menlo, monospace;
    font-size: 85%;
}
pre {
    background-color: #f6f8fa;
    border-radius: 3px;
    padding: 16px;
    overflow: auto;
    font-family: 'SFMono-Regular', Consolas, 'Liberation Mono', Menlo, monospace;
    font-size: 85%;
    line-height: 1.45;
}
pre code {
    background: none;
    padding: 0;
}
blockquote {
    border-left: 4px solid #dfe2e5;
    color: #6a737d;
    padding: 0 1em;
    margin: 0 0 16px 0;
}
table {
    border-collapse: collapse;
    width: 100%;
    margin-bottom: 16px;
}
th, td {
    border: 1px solid #dfe2e5;
    padding: 6px 13px;
}
th {
    background-color: #f6f8fa;
    font-weight: 600;
}
ul, ol {
    padding-left: 2em;
}
.toc {
    border: 1px solid #dfe2e5;
    padding: 16px;
    margin-bottom: 16px;
    background-color: #f6f8fa;
    border-radius: 3px;
}
.toc ul {
    list-style: none;
    padding-left: 0;
}
.toc li {
    margin: 4px 0;
}
.toc a {
    color: #0366d6;
    text-decoration: none;
}
.toc a:hover {
    text-decoration: underline;
}
/* Basic syntax highlighting styles (Pygments default) */
.highlight {
    background: #f6f8fa;
    border-radius: 3px;
}
.highlight pre {
    background: none;
    padding: 0;
}
.hll { background-color: #ffffcc }
.c { color: #408080; font-style: italic } /* Comment */
.err { border: 1px solid #FF0000 } /* Error */
.k { color: #008000; font-weight: bold } /* Keyword */
.o { color: #666666 } /* Operator */
.cm { color: #408080; font-style: italic } /* Comment.Multiline */
.cp { color: #BC7A00 } /* Comment.Preproc */
.c1 { color: #408080; font-style: italic } /* Comment.Single */
.cs { color: #408080; font-style: italic } /* Comment.Special */
.gd { color: #A00000 } /* Generic.Deleted */
.ge { font-style: italic } /* Generic.Emph */
.gr { color: #FF0000 } /* Generic.Error */
.gh { color: #000080; font-weight: bold } /* Generic.Heading */
.gi { color: #00A000 } /* Generic.Inserted */
.go { color: #808080 } /* Generic.Output */
.gp { color: #000080; font-weight: bold } /* Generic.Prompt */
.gs { font-weight: bold } /* Generic.Strong */
.gu { color: #800080; font-weight: bold } /* Generic.Subheading */
.gt { color: #0040D0 } /* Generic.Traceback */
.kc { color: #008000; font-weight: bold } /* Keyword.Constant */
.kd { color: #008000; font-weight: bold } /* Keyword.Declaration */
.kp { color: #008000 } /* Keyword.Pseudo */
.kr { color: #008000; font-weight: bold } /* Keyword.Reserved */
.kt { color: #B00040 } /* Keyword.Type */
.m { color: #666666 } /* Literal.Number */
.s { color: #BA2121 } /* Literal.String */
.na { color: #7D9029 } /* Name.Attribute */
.nb { color: #008000 } /* Name.Builtin */
.nc { color: #0000FF; font-weight: bold } /* Name.Class */
.no { color: #880000 } /* Name.Constant */
.nd { color: #AA22FF } /* Name.Decorator */
.ni { color: #999999; font-weight: bold } /* Name.Entity */
.ne { color: #D2413A; font-weight: bold } /* Name.Exception */
.nf { color: #0000FF } /* Name.Function */
.nl { color: #A0A000 } /* Name.Label */
.nn { color: #0000FF; font-weight: bold } /* Name.Namespace */
.nt { color: #008000; font-weight: bold } /* Name.Tag */
.nv { color: #19177C } /* Name.Variable */
.ow { color: #AA22FF; font-weight: bold } /* Operator.Word */
.w { color: #bbbbbb } /* Text.Whitespace */
.mb { color: #666666 } /* Literal.Number.Bin */
.mf { color: #666666 } /* Literal.Number.Float */
.mh { color: #666666 } /* Literal.Number.Hex */
.mi { color: #666666 } /* Literal.Number.Integer */
.mo { color: #666666 } /* Literal.Number.Oct */
.sb { color: #BA2121 } /* Literal.String.Backtick */
.sc { color: #BA2121 } /* Literal.String.Char */
.sd { color: #BA2121; font-style: italic } /* Literal.String.Doc */
.s2 { color: #BA2121 } /* Literal.String.Double */
.se { color: #BB6622; font-weight: bold } /* Literal.String.Escape */
.sh { color: #BA2121 } /* Literal.String.Herald */
.si { color: #BB6688; font-weight: bold } /* Literal.String.Interpol */
.sx { color: #008000 } /* Literal.String.Other */
.sr { color: #BB6688 } /* Literal.String.Regex */
.s1 { color: #BA2121 } /* Literal.String.Single */
.ss { color: #19177C } /* Literal.String.Symbol */
.bp { color: #008000 } /* Name.Builtin.Pseudo */
.vc { color: #19177C } /* Name.Variable.Class */
.vg { color: #19177C } /* Name.Variable.Global */
.vi { color: #19177C } /* Name.Variable.Instance */
.il { color: #666666 } /* Literal.Number.Integer.Long */
"""

# HTML template
HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{title}</title>
    <style>
{css}
    </style>
</head>
<body>
    <div class="container">
        {toc}
        {content}
    </div>
</body>
</html>"""

def convert_markdown_to_html(markdown_text, title="Markdown Document"):
    """Convert markdown text to HTML with TOC and syntax highlighting."""
    # Prepend TOC marker
    full_md = "[TOC]\n\n" + markdown_text
    
    # Create markdown converter with extensions
    md = markdown.Markdown(extensions=[
        'fenced_code',
        'codehilite',
        TocExtension(baselevel=1, title='Table of Contents')
    ])
    
    # Convert to HTML
    content_html = md.convert(full_md)
    toc_html = md.toc
    
    # Generate final HTML
    html = HTML_TEMPLATE.format(
        title=title,
        css=GITHUB_CSS,
        toc=f'<div class="toc">{toc_html}</div>' if toc_html else '',
        content=content_html
    )
    
    return html

def process_file(input_path, output_path, title=None, verbose=False):
    """Process a single markdown file."""
    input_path = Path(input_path)
    output_path = Path(output_path)
    
    if not input_path.exists():
        raise FileNotFoundError(f"Input file does not exist: {input_path}")
    
    if verbose:
        console.print(f"[cyan]Processing:[/cyan] {input_path}")
    
    # Read markdown
    with open(input_path, 'r', encoding='utf-8') as f:
        markdown_text = f.read()
    
    # Determine title
    if not title:
        title = input_path.stem.replace('_', ' ').replace('-', ' ').title()
    
    # Convert
    html = convert_markdown_to_html(markdown_text, title)
    
    # Write output
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(html)
    
    if verbose:
        console.print(f"[green]✓ Converted:[/green] {input_path} → {output_path}")

def main():
    parser = argparse.ArgumentParser(
        description="Convert Markdown files to styled HTML with GitHub-like appearance",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python markdown-to-html.py -i README.md -o README.html
  python markdown-to-html.py -i doc.md -o doc.html --title "My Doc" -v
  python markdown-to-html.py -i *.md -o ./output/
        """
    )
    
    parser.add_argument(
        '-i', '--input',
        required=True,
        help='Input Markdown file(s). Use glob patterns for multiple files (e.g., *.md)'
    )
    parser.add_argument(
        '-o', '--output',
        required=True,
        help='Output HTML file or directory. For multiple inputs, specify a directory'
    )
    parser.add_argument(
        '-t', '--title',
        help='Document title (auto-generated from filename if not specified)'
    )
    parser.add_argument(
        '-v', '--verbose',
        action='store_true',
        help='Enable verbose output'
    )
    
    args = parser.parse_args()
    
    console.print(Panel("[bold blue]Markdown to HTML Converter[/bold blue]", border_style="blue"))
    
    try:
        # Expand input patterns
        input_files = []
        for pattern in args.input.split():
            input_files.extend(glob.glob(pattern))
        
        if not input_files:
            console.print("[red]No input files found matching the pattern.[/red]")
            return
        
        # Determine output
        output_path = Path(args.output)
        is_batch = len(input_files) > 1
        
        if is_batch:
            if not output_path.is_dir():
                console.print("[yellow]Multiple inputs detected. Creating output directory...[/yellow]")
                output_path.mkdir(parents=True, exist_ok=True)
        else:
            if output_path.is_dir():
                # Single file to directory
                output_path = output_path / (Path(input_files[0]).stem + '.html')
        
        # Process files
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
            console=console,
            disable=not args.verbose
        ) as progress:
            task = progress.add_task("Converting files...", total=len(input_files))
            
            results = []
            for input_file in input_files:
                input_path = Path(input_file)
                
                if is_batch:
                    out_path = output_path / (input_path.stem + '.html')
                else:
                    out_path = output_path
                
                try:
                    process_file(input_path, out_path, args.title, args.verbose)
                    results.append((str(input_path), str(out_path), "Success"))
                except Exception as e:
                    results.append((str(input_path), str(out_path), f"Error: {e}"))
                
                progress.update(task, advance=1)
        
        # Display results table
        table = Table(title="Conversion Results")
        table.add_column("Input", style="cyan")
        table.add_column("Output", style="green")
        table.add_column("Status", style="yellow")
        
        for inp, out, status in results:
            table.add_row(inp, out, status)
        
        console.print(table)
        
        success_count = sum(1 for _, _, s in results if s == "Success")
        console.print(f"\n[bold green]✓ Completed:[/bold green] {success_count}/{len(results)} files converted successfully")
        
    except Exception as e:
        console.print(f"[bold red]Error:[/bold red] {e}")
        return 1
    
    return 0

if __name__ == "__main__":
    try:
        exit(main())
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user[/yellow]")
    except Exception as e:
        console.print(f"[bold red]Unexpected error: {e}[/bold red]")
        exit(1)