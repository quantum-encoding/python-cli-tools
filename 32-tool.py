#!/usr/bin/env python3
"""
Lines of Code Counter - Count lines of code by language with statistics

This tool analyzes a directory (and subdirectories) to count lines of code by programming language.
It excludes blank lines and comment lines (single-line comments only), providing detailed statistics.
Supports multiple languages based on file extensions.

Features:
- Multi-language support (Python, JavaScript, Java, C++, C, Go, Rust, etc.)
- Excludes blank lines and single-line comments
- Traverses directory tree (with exclusion options)
- Exports report to JSON file
- Beautiful colored output with progress bars
- Error handling with clear messages

Usage:
    python code-counter.py [OPTIONS]

Examples:
    # Count lines in current directory
    python code-counter.py

    # Count lines in specific path
    python code-counter.py --path /path/to/project

    # Exclude certain directories (e.g., node_modules, .git)
    python code-counter.py --exclude "node_modules,.git,__pycache__"

    # Export report to file
    python code-counter.py --output report.json

    # Verbose output
    python code-counter.py --verbose
"""

import argparse
import json
import os
from pathlib import Path
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.table import Table
from rich.panel import Panel
from rich.tree import Tree
from rich import print as rprint

console = Console()

# Language definitions: extension -> (language_name, comment_prefixes)
LANGUAGES = {
    '.py': ('Python', ['#']),
    '.js': ('JavaScript', ['//']),
    '.ts': ('TypeScript', ['//']),
    '.java': ('Java', ['//']),
    '.cpp': ('C++', ['//']),
    '.c': ('C', ['//']),
    '.h': ('C Header', ['//']),
    '.hpp': ('C++ Header', ['//']),
    '.go': ('Go', ['//']),
    '.rs': ('Rust', ['//']),
    '.rb': ('Ruby', ['#']),
    '.php': ('PHP', ['//', '#']),
    '.cs': ('C#', ['//']),
    '.swift': ('Swift', ['//']),
    '.kt': ('Kotlin', ['//']),
    '.scala': ('Scala', ['//']),
    '.pl': ('Perl', ['#']),
    '.sh': ('Shell', ['#']),
    '.sql': ('SQL', ['--']),
    '.html': ('HTML', []),
    '.css': ('CSS', ['/*']),  # Note: only handles single-line /* for simplicity
    '.xml': ('XML', []),
    '.json': ('JSON', []),
    '.yaml': ('YAML', ['#']),
    '.yml': ('YAML', ['#']),
    '.md': ('Markdown', []),
}

DEFAULT_EXCLUDES = ['.git', '__pycache__', 'node_modules', '.venv', 'venv', 'env', 'build', 'dist']

def is_excluded(path, excludes):
    """Check if path should be excluded."""
    parts = Path(path).parts
    return any(excl in parts for excl in excludes)

def count_lines_in_file(filepath, comment_prefixes):
    """Count lines in a file, excluding blanks and comments."""
    total_lines = 0
    code_lines = 0
    comment_lines = 0
    blank_lines = 0
    
    try:
        with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
            for line in f:
                total_lines += 1
                stripped = line.strip()
                if not stripped:
                    blank_lines += 1
                elif any(stripped.startswith(prefix) for prefix in comment_prefixes):
                    comment_lines += 1
                else:
                    code_lines += 1
    except Exception as e:
        console.print(f"[yellow]Warning: Could not read {filepath}: {e}[/yellow]")
    
    return {
        'total': total_lines,
        'code': code_lines,
        'comment': comment_lines,
        'blank': blank_lines
    }

def collect_files(root_path, excludes, verbose=False):
    """Collect all relevant files from directory tree."""
    files = []
    directories = set()
    
    for dirpath, dirnames, filenames in os.walk(root_path):
        # Filter directories
        dirnames[:] = [d for d in dirnames if not is_excluded(os.path.join(dirpath, d), excludes)]
        
        if is_excluded(dirpath, excludes):
            continue
        
        directories.add(dirpath)
        
        for filename in filenames:
            filepath = os.path.join(dirpath, filename)
            ext = Path(filename).suffix.lower()
            if ext in LANGUAGES:
                files.append(filepath)
                if verbose:
                    console.print(f"[dim]Found file: {filepath}[/dim]")
    
    return files, directories

def analyze_codebase(files, verbose=False):
    """Analyze all collected files."""
    stats = {}
    
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
        transient=True
    ) as progress:
        task = progress.add_task("[cyan]Analyzing files...", total=len(files))
        
        for filepath in files:
            ext = Path(filepath).suffix.lower()
            lang, comment_prefixes = LANGUAGES[ext]
            
            if lang not in stats:
                stats[lang] = {'files': 0, 'total': 0, 'code': 0, 'comment': 0, 'blank': 0}
            
            counts = count_lines_in_file(filepath, comment_prefixes)
            
            stats[lang]['files'] += 1
            stats[lang]['total'] += counts['total']
            stats[lang]['code'] += counts['code']
            stats[lang]['comment'] += counts['comment']
            stats[lang]['blank'] += counts['blank']
            
            progress.update(task, advance=1)
    
    return stats

def display_tree(directories, root_path):
    """Display directory tree."""
    tree = Tree(f"[bold blue]{root_path}[/bold blue]")
    
    def add_dirs(node, path, dirs):
        subdirs = [d for d in dirs if os.path.join(path, d) in directories]
        for subdir in sorted(subdirs):
            sub_path = os.path.join(path, subdir)
            sub_node = node.add(f"[green]{subdir}[/green]")
            add_dirs(sub_node, sub_path, os.listdir(sub_path) if os.path.exists(sub_path) else [])
    
    add_dirs(tree, root_path, os.listdir(root_path) if os.path.exists(root_path) else [])
    
    console.print(Panel(tree, title="Directory Tree", border_style="blue"))

def display_stats(stats):
    """Display statistics in a beautiful table."""
    table = Table(title="Lines of Code Statistics")
    table.add_column("Language", style="cyan", no_wrap=True)
    table.add_column("Files", style="magenta", justify="right")
    table.add_column("Total Lines", style="yellow", justify="right")
    table.add_column("Code Lines", style="green", justify="right")
    table.add_column("Comment Lines", style="red", justify="right")
    table.add_column("Blank Lines", style="dim", justify="right")
    
    total_files = 0
    total_lines = 0
    total_code = 0
    total_comment = 0
    total_blank = 0
    
    for lang, data in sorted(stats.items(), key=lambda x: x[1]['code'], reverse=True):
        table.add_row(
            lang,
            str(data['files']),
            str(data['total']),
            str(data['code']),
            str(data['comment']),
            str(data['blank'])
        )
        total_files += data['files']
        total_lines += data['total']
        total_code += data['code']
        total_comment += data['comment']
        total_blank += data['blank']
    
    if total_files > 0:
        table.add_row(
            "[bold]TOTAL[/bold]",
            f"[bold]{total_files}[/bold]",
            f"[bold]{total_lines}[/bold]",
            f"[bold]{total_code}[/bold]",
            f"[bold]{total_comment}[/bold]",
            f"[bold]{total_blank}[/bold]"
        )
    
    console.print(table)

def export_report(stats, output_file):
    """Export statistics to JSON file."""
    try:
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(stats, f, indent=2)
        console.print(f"[green]Report exported to {output_file}[/green]")
    except Exception as e:
        console.print(f"[red]Error exporting report: {e}[/red]")

def main():
    parser = argparse.ArgumentParser(
        description="Count lines of code by language with statistics",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s
  %(prog)s --path /path/to/project
  %(prog)s --exclude "node_modules,.git" --output report.json --verbose
        """
    )
    
    parser.add_argument(
        '--path', '-p',
        default='.',
        help='Path to directory to analyze (default: current directory)'
    )
    parser.add_argument(
        '--exclude', '-e',
        help='Comma-separated list of directories to exclude (default: .git,__pycache__,node_modules,.venv,venv,env,build,dist)'
    )
    parser.add_argument(
        '--output', '-o',
        help='Export report to JSON file'
    )
    parser.add_argument(
        '--verbose', '-v',
        action='store_true',
        help='Verbose output'
    )
    parser.add_argument(
        '--tree',
        action='store_true',
        help='Display directory tree'
    )
    
    args = parser.parse_args()
    
    root_path = Path(args.path).resolve()
    if not root_path.exists():
        console.print(f"[red]Error: Path {root_path} does not exist[/red]")
        return
    
    if not root_path.is_dir():
        console.print(f"[red]Error: {root_path} is not a directory[/red]")
        return
    
    excludes = DEFAULT_EXCLUDES
    if args.exclude:
        excludes = args.exclude.split(',') + DEFAULT_EXCLUDES
    
    console.print(Panel(f"Analyzing [bold]{root_path}[/bold]", title="Lines of Code Counter", border_style="green"))
    
    with console.status("[bold green]Collecting files...") as status:
        files, directories = collect_files(str(root_path), excludes, args.verbose)
    
    if not files:
        console.print("[yellow]No code files found in the specified path[/yellow]")
        return
    
    console.print(f"[blue]Found {len(files)} files in {len(directories)} directories[/blue]")
    
    stats = analyze_codebase(files, args.verbose)
    
    display_stats(stats)
    
    if args.tree:
        display_tree(directories, str(root_path))
    
    if args.output:
        export_report(stats, args.output)
    
    console.print("[bold green]✓ Analysis complete![/bold green]")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user[/yellow]")
    except Exception as e:
        console.print(f"[bold red]Unexpected error: {e}[/bold red]")