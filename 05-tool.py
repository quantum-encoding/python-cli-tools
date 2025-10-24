#!/usr/bin/env python3
"""
File Diff Tool - Compare two files or directories with visual diff

This tool provides side-by-side diffs for files, compares directories recursively,
supports ignore patterns, and can generate HTML reports.

Examples:
    python file-comparer.py file1.txt file2.txt
    python file-comparer.py dir1 dir2 --ignore "*.log" "*.tmp"
    python file-comparer.py file1.txt file2.txt --output diff.html
    python file-comparer.py dir1 dir2 --recursive --output report.html
"""

import argparse
import difflib
import os
import re
from pathlib import Path
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn, TaskID
from rich.table import Table
from rich.panel import Panel
from rich.columns import Columns
from rich.text import Text

console = Console()


def is_binary(file_path: Path) -> bool:
    """Check if a file is binary by reading first 1024 bytes."""
    try:
        with open(file_path, 'rb') as f:
            chunk = f.read(1024)
            return b'\0' in chunk
    except:
        return True


def should_ignore(path: Path, ignore_patterns: list) -> bool:
    """Check if path matches any ignore pattern."""
    for pattern in ignore_patterns:
        if re.match(pattern.replace('*', '.*'), str(path.name)):
            return True
    return False


def get_files_recursive(dir_path: Path, ignore_patterns: list) -> set:
    """Get all files in directory recursively, respecting ignore patterns."""
    files = set()
    for root, dirs, filenames in os.walk(dir_path):
        root_path = Path(root)
        # Filter dirs
        dirs[:] = [d for d in dirs if not should_ignore(root_path / d, ignore_patterns)]
        for filename in filenames:
            file_path = root_path / filename
            if not should_ignore(file_path, ignore_patterns):
                files.add(file_path.relative_to(dir_path))
    return files


def compare_files(file1: Path, file2: Path) -> tuple:
    """Compare two files and return diff lines."""
    try:
        with open(file1, 'r', encoding='utf-8', errors='ignore') as f1, \
             open(file2, 'r', encoding='utf-8', errors='ignore') as f2:
            lines1 = f1.readlines()
            lines2 = f2.readlines()
        
        diff = list(difflib.unified_diff(lines1, lines2, fromfile=str(file1), tofile=str(file2)))
        return lines1, lines2, diff
    except Exception as e:
        console.print(f"[red]Error reading files: {e}[/red]")
        return [], [], []


def side_by_side_diff(lines1: list, lines2: list) -> str:
    """Generate side-by-side diff."""
    differ = difflib.Differ()
    diff_lines = list(differ.compare(lines1, lines2))
    
    left_lines = []
    right_lines = []
    for line in diff_lines:
        if line.startswith(' '):
            left_lines.append(line[2:].rstrip())
            right_lines.append(line[2:].rstrip())
        elif line.startswith('-'):
            left_lines.append(f"[red]{line[2:].rstrip()}[/red]")
            right_lines.append('')
        elif line.startswith('+'):
            left_lines.append('')
            right_lines.append(f"[green]{line[2:].rstrip()}[/green]")
    
    max_len = max(len(left_lines), len(right_lines))
    left_lines.extend([''] * (max_len - len(left_lines)))
    right_lines.extend([''] * (max_len - len(right_lines)))
    
    output = []
    for l, r in zip(left_lines, right_lines):
        output.append(f"{l:<50} | {r}")
    return '\n'.join(output)


def compare_directories(dir1: Path, dir2: Path, ignore_patterns: list, recursive: bool) -> dict:
    """Compare two directories and return differences."""
    if recursive:
        files1 = get_files_recursive(dir1, ignore_patterns)
        files2 = get_files_recursive(dir2, ignore_patterns)
    else:
        files1 = {f for f in dir1.iterdir() if f.is_file() and not should_ignore(f, ignore_patterns)}
        files2 = {f for f in dir2.iterdir() if f.is_file() and not should_ignore(f, ignore_patterns)}
        files1 = {f.name for f in files1}
        files2 = {f.name for f in files2}
    
    added = files2 - files1
    removed = files1 - files2
    common = files1 & files2
    
    modified = []
    for file in common:
        if recursive:
            path1 = dir1 / file
            path2 = dir2 / file
        else:
            path1 = dir1 / file
            path2 = dir2 / file
        if path1.is_file() and path2.is_file():
            try:
                if not is_binary(path1) and not is_binary(path2):
                    with open(path1, 'rb') as f1, open(path2, 'rb') as f2:
                        if f1.read() != f2.read():
                            modified.append(file)
            except:
                modified.append(file)  # Assume modified if can't read
    
    return {'added': added, 'removed': removed, 'modified': modified}


def generate_html_report(file1: Path, file2: Path, output_path: Path):
    """Generate HTML diff report."""
    try:
        with open(file1, 'r', encoding='utf-8', errors='ignore') as f1, \
             open(file2, 'r', encoding='utf-8', errors='ignore') as f2:
            lines1 = f1.readlines()
            lines2 = f2.readlines()
        
        html_diff = difflib.HtmlDiff()
        html_content = html_diff.make_file(lines1, lines2, fromdesc=str(file1), todesc=str(file2))
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(html_content)
        console.print(f"[green]HTML report saved to {output_path}[/green]")
    except Exception as e:
        console.print(f"[red]Error generating HTML report: {e}[/red]")


def main():
    parser = argparse.ArgumentParser(
        description="Compare two files or directories with visual diff",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python file-comparer.py file1.txt file2.txt
  python file-comparer.py dir1 dir2 --ignore "*.log" --recursive
  python file-comparer.py file1.txt file2.txt --output diff.html
        """
    )
    parser.add_argument('left', help='Left file or directory to compare')
    parser.add_argument('right', help='Right file or directory to compare')
    parser.add_argument('--ignore', action='append', default=[], help='Ignore patterns (can be used multiple times)')
    parser.add_argument('--recursive', '-r', action='store_true', help='Recursively compare directories')
    parser.add_argument('--output', '-o', help='Output HTML report file')
    
    args = parser.parse_args()
    
    left_path = Path(args.left)
    right_path = Path(args.right)
    
    if not left_path.exists():
        console.print(f"[red]Error: Left path '{left_path}' does not exist[/red]")
        return
    if not right_path.exists():
        console.print(f"[red]Error: Right path '{right_path}' does not exist[/red]")
        return
    
    both_dirs = left_path.is_dir() and right_path.is_dir()
    both_files = left_path.is_file() and right_path.is_file()
    
    if not (both_dirs or both_files):
        console.print("[red]Error: Both paths must be either files or directories[/red]")
        return
    
    console.print(Panel("[bold cyan]File Diff Tool[/bold cyan]", border_style="blue"))
    
    if both_files:
        console.print(f"[yellow]Comparing files: {left_path} vs {right_path}[/yellow]")
        if is_binary(left_path) or is_binary(right_path):
            console.print("[red]Binary files detected. Cannot diff.[/red]")
            return
        
        with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}")) as progress:
            task = progress.add_task("Reading and comparing files...", total=1)
            lines1, lines2, diff = compare_files(left_path, right_path)
            progress.update(task, advance=1)
        
        if not diff:
            console.print("[green]Files are identical![/green]")
        else:
            console.print("[yellow]Differences found:[/yellow]")
            side_diff = side_by_side_diff(lines1, lines2)
            console.print(Panel(side_diff, title="Side-by-Side Diff", border_style="magenta"))
        
        if args.output:
            generate_html_report(left_path, right_path, Path(args.output))
    
    elif both_dirs:
        console.print(f"[yellow]Comparing directories: {left_path} vs {right_path}[/yellow]")
        with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}")) as progress:
            task = progress.add_task("Scanning directories...", total=1)
            diff_result = compare_directories(left_path, right_path, args.ignore, args.recursive)
            progress.update(task, advance=1)
        
        table = Table(title="Directory Comparison Results")
        table.add_column("Type", style="cyan", no_wrap=True)
        table.add_column("Files", style="magenta")
        
        if diff_result['added']:
            table.add_row("Added", "\n".join(sorted(diff_result['added'])))
        if diff_result['removed']:
            table.add_row("Removed", "\n".join(sorted(diff_result['removed'])))
        if diff_result['modified']:
            table.add_row("Modified", "\n".join(sorted(diff_result['modified'])))
        
        if not any(diff_result.values()):
            console.print("[green]Directories are identical![/green]")
        else:
            console.print(table)
        
        if args.output:
            # For directories, maybe generate a summary HTML, but for simplicity, just note it's not implemented for dirs
            console.print("[yellow]HTML report for directories not implemented yet.[/yellow]")
    
    console.print("[bold green]✓ Comparison complete![/bold green]")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user[/yellow]")
    except Exception as e:
        console.print(f"[bold red]Error: {e}[/bold red]")