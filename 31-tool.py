#!/usr/bin/env python3
"""
Git Statistics - Analyze git repository with commit statistics

This tool provides comprehensive analysis of a git repository, including commit history,
author contributions, file change statistics, and visual charts. It uses the rich library
for beautiful, colored output with tables and progress bars.

Usage:
    python git-stats.py [repo_path]

Examples:
    python git-stats.py                    # Analyze current directory
    python git-stats.py /path/to/repo      # Analyze specific repository
    python git-stats.py --help             # Show help

Features:
- Commit History: List of recent commits with dates and messages
- Author Stats: Contribution statistics per author (commits, lines added/removed)
- File Changes: Top files by changes, additions, deletions
- Charts: Visual bar charts for author contributions and file changes

Note: Requires git to be installed and accessible in PATH.
"""

import argparse
import os
import subprocess
from collections import defaultdict, Counter
from datetime import datetime
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.table import Table
from rich.panel import Panel
from rich.columns import Columns
from rich.text import Text

console = Console()

def run_git_command(cmd, repo_path):
    """Run a git command and return decoded output."""
    try:
        result = subprocess.run(cmd, cwd=repo_path, capture_output=True, text=True, check=True)
        return result.stdout
    except subprocess.CalledProcessError as e:
        raise RuntimeError(f"Git command failed: {e.stderr.strip()}")

def get_commits(repo_path, limit=50):
    """Get recent commits with details."""
    cmd = ['git', 'log', '--pretty=format:%H|%an|%ae|%ad|%s', '--date=short', '-n', str(limit)]
    output = run_git_command(cmd, repo_path)
    commits = []
    for line in output.strip().split('\n'):
        if line:
            parts = line.split('|', 4)
            if len(parts) == 5:
                hash_, author, email, date, msg = parts
                commits.append({
                    'hash': hash_,
                    'author': author,
                    'email': email,
                    'date': date,
                    'message': msg
                })
    return commits

def get_author_stats(repo_path):
    """Get author statistics including commits and line changes."""
    # Get commit counts per author
    cmd_commits = ['git', 'shortlog', '-sn', '--no-merges']
    output_commits = run_git_command(cmd_commits, repo_path)
    author_commits = {}
    for line in output_commits.strip().split('\n'):
        if line:
            parts = line.strip().split('\t')
            if len(parts) == 2:
                count, author = parts
                author_commits[author] = int(count)

    # Get line changes per author
    cmd_lines = ['git', 'log', '--pretty=format:%an', '--numstat', '--no-merges']
    output_lines = run_git_command(cmd_lines, repo_path)
    author_lines = defaultdict(lambda: {'added': 0, 'deleted': 0})
    current_author = None
    for line in output_lines.strip().split('\n'):
        line = line.strip()
        if line and '\t' not in line:
            current_author = line
        elif line and '\t' in line:
            parts = line.split('\t')
            if len(parts) == 3 and current_author:
                added, deleted, _ = parts
                if added.isdigit():
                    author_lines[current_author]['added'] += int(added)
                if deleted.isdigit():
                    author_lines[current_author]['deleted'] += int(deleted)

    # Combine
    authors = {}
    for author in set(list(author_commits.keys()) + list(author_lines.keys())):
        authors[author] = {
            'commits': author_commits.get(author, 0),
            'added': author_lines[author]['added'],
            'deleted': author_lines[author]['deleted'],
            'net': author_lines[author]['added'] - author_lines[author]['deleted']
        }
    return authors

def get_file_changes(repo_path, limit=20):
    """Get top files by changes."""
    cmd = ['git', 'log', '--pretty=format:', '--numstat']
    output = run_git_command(cmd, repo_path)
    file_stats = Counter()
    added_stats = Counter()
    deleted_stats = Counter()
    for line in output.strip().split('\n'):
        if line and '\t' in line:
            parts = line.split('\t')
            if len(parts) == 3:
                added, deleted, filename = parts
                if added.isdigit() and deleted.isdigit():
                    changes = int(added) + int(deleted)
                    file_stats[filename] += changes
                    added_stats[filename] += int(added)
                    deleted_stats[filename] += int(deleted)
    # Get top files
    top_files = file_stats.most_common(limit)
    files = []
    for filename, changes in top_files:
        files.append({
            'filename': filename,
            'changes': changes,
            'added': added_stats[filename],
            'deleted': deleted_stats[filename]
        })
    return files

def create_bar_chart(data, max_width=40):
    """Create a simple bar chart string."""
    if not data:
        return ""
    max_val = max(data.values())
    bars = {}
    for key, val in data.items():
        width = int((val / max_val) * max_width) if max_val > 0 else 0
        bars[key] = '█' * width
    return bars

def print_commit_history(commits):
    """Print commit history table."""
    table = Table(title="Commit History", show_header=True, header_style="bold magenta")
    table.add_column("Date", style="cyan", no_wrap=True)
    table.add_column("Author", style="green")
    table.add_column("Message", style="yellow")
    table.add_column("Hash", style="dim", no_wrap=True)

    for commit in commits[:20]:  # Limit to 20 for display
        table.add_row(commit['date'], commit['author'], commit['message'][:50] + "..." if len(commit['message']) > 50 else commit['message'], commit['hash'][:8])

    console.print(table)

def print_author_stats(authors):
    """Print author statistics table."""
    table = Table(title="Author Statistics", show_header=True, header_style="bold magenta")
    table.add_column("Author", style="cyan")
    table.add_column("Commits", style="green", justify="right")
    table.add_column("Lines Added", style="blue", justify="right")
    table.add_column("Lines Deleted", style="red", justify="right")
    table.add_column("Net Change", style="yellow", justify="right")

    for author, stats in sorted(authors.items(), key=lambda x: x[1]['commits'], reverse=True):
        table.add_row(
            author,
            str(stats['commits']),
            f"{stats['added']:,}",
            f"{stats['deleted']:,}",
            f"{stats['net']:+,}"
        )

    console.print(table)

def print_file_changes(files):
    """Print file changes table."""
    table = Table(title="Top Files by Changes", show_header=True, header_style="bold magenta")
    table.add_column("Filename", style="cyan")
    table.add_column("Total Changes", style="green", justify="right")
    table.add_column("Added", style="blue", justify="right")
    table.add_column("Deleted", style="red", justify="right")

    for file in files:
        table.add_row(
            file['filename'],
            f"{file['changes']:,}",
            f"{file['added']:,}",
            f"{file['deleted']:,}"
        )

    console.print(table)

def print_charts(authors):
    """Print visual charts."""
    # Author commits chart
    commit_data = {author: stats['commits'] for author, stats in authors.items() if stats['commits'] > 0}
    bars = create_bar_chart(commit_data)
    if bars:
        console.print(Panel("Author Commits Chart", title="Charts", border_style="cyan"))
        for author, bar in sorted(bars.items(), key=lambda x: len(x[1]), reverse=True)[:10]:
            console.print(f"[bold cyan]{author:<20}[/bold cyan] {bar} ({commit_data[author]})")

    # Net change chart (top positive and negative)
    net_data = {author: stats['net'] for author, stats in authors.items()}
    top_net = sorted(net_data.items(), key=lambda x: x[1], reverse=True)[:5]
    bottom_net = sorted(net_data.items(), key=lambda x: x[1])[:5]
    all_net = dict(top_net + bottom_net)
    bars = create_bar_chart({k: abs(v) for k, v in all_net.items()})
    if bars:
        console.print(Panel("Net Change Chart (Top/Bottom)", border_style="cyan"))
        for author, bar in sorted(all_net.items(), key=lambda x: x[1], reverse=True):
            color = "green" if all_net[author] >= 0 else "red"
            sign = "+" if all_net[author] >= 0 else ""
            console.print(f"[bold {color}]{author:<20}[/bold {color}] {bars[author]} ({sign}{all_net[author]:,})")

def main():
    parser = argparse.ArgumentParser(
        description="Analyze git repository with commit statistics",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )
    parser.add_argument('repo', nargs='?', default='.', help='Path to git repository (default: current directory)')

    args = parser.parse_args()

    repo_path = os.path.abspath(args.repo)
    if not os.path.isdir(repo_path):
        console.print(f"[bold red]Error: Directory does not exist: {repo_path}[/bold red]")
        return
    if not os.path.isdir(os.path.join(repo_path, '.git')):
        console.print(f"[bold red]Error: Not a git repository: {repo_path}[/bold red]")
        return

    console.print(Panel(f"Analyzing repository: {repo_path}", title="Git Statistics", border_style="blue"))

    with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"), console=console) as progress:
        task = progress.add_task("Fetching commit history...", total=4)
        commits = get_commits(repo_path)
        progress.update(task, advance=1, description="Analyzing author stats...")

        authors = get_author_stats(repo_path)
        progress.update(task, advance=1, description="Processing file changes...")

        files = get_file_changes(repo_path)
        progress.update(task, advance=1, description="Generating charts...")

        progress.update(task, advance=1, description="Rendering output...")

    if not commits:
        console.print("[yellow]No commits found in this repository.[/yellow]")
        return

    print_commit_history(commits)
    print_author_stats(authors)
    print_file_changes(files)
    print_charts(authors)

    console.print("[bold green]✓ Analysis complete![/bold green]")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user[/yellow]")
    except Exception as e:
        console.print(f"[bold red]Error: {str(e)}[/bold red]")