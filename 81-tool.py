#!/usr/bin/env python3
"""
Git Branch Cleaner - Clean up merged and stale git branches

This tool helps developers maintain clean git repositories by identifying and safely
deleting merged or stale branches. It supports listing branches, dry-run mode, age-based
filtering, and safe deletion to avoid removing branches in use.

Features:
- List stale branches (older than specified days)
- Safe delete merged branches or branches older than age threshold
- Dry-run mode to preview actions without executing
- Age filtering with customizable days
- Beautiful colored output using Rich library
- Progress bars for long operations
- Comprehensive error handling

Usage:
    python git-branch-cleaner.py --help

Examples:
    # List stale branches older than 30 days
    python git-branch-cleaner.py --list-stale --age 30

    # Dry run delete merged branches older than 7 days
    python git-branch-cleaner.py --delete --merged --age 7 --dry-run

    # Safe delete all stale branches (not merged) older than 90 days
    python git-branch-cleaner.py --delete --age 90

    # List all branches with their status
    python git-branch-cleaner.py --list-stale --age 0
"""

import argparse
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path

from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.table import Table
from rich.panel import Panel
from rich import print as rprint

console = Console()


def run_git_command(command, cwd=None):
    """Run a git command and return output or raise error."""
    try:
        result = subprocess.run(
            command,
            shell=True,
            capture_output=True,
            text=True,
            cwd=cwd or ".",
            check=True,
        )
        return result.stdout.strip()
    except subprocess.CalledProcessError as e:
        raise RuntimeError(f"Git command failed: {e.stderr.strip()}")


def is_git_repo():
    """Check if current directory is a git repository."""
    try:
        run_git_command("git rev-parse --git-dir")
        return True
    except RuntimeError:
        return False


def get_current_branch():
    """Get the current branch name."""
    return run_git_command("git rev-parse --abbrev-ref HEAD")


def get_branches(merged=False, all_branches=False):
    """Get list of branches. If merged=True, only merged branches. If all_branches=True, include all."""
    if all_branches:
        cmd = "git branch -a --format='%(refname:short)'"
    else:
        cmd = "git branch --format='%(refname:short)'"
    branches = run_git_command(cmd).splitlines()
    current = get_current_branch()
    branches = [b for b in branches if b != current]  # Exclude current branch

    if merged:
        merged_branches = run_git_command("git branch --merged").splitlines()
        merged_branches = [b.strip() for b in merged_branches if b.strip() != current]
        branches = [b for b in branches if b in merged_branches]

    return branches


def get_branch_last_commit_date(branch):
    """Get the last commit date of a branch in days ago."""
    try:
        date_str = run_git_command(f"git log -1 --format=%ct {branch}")
        if not date_str:
            return float('inf')  # No commits, treat as very old
        commit_timestamp = int(date_str)
        commit_date = datetime.fromtimestamp(commit_timestamp)
        days_ago = (datetime.now() - commit_date).days
        return days_ago
    except RuntimeError:
        return float('inf')


def list_stale_branches(age_days, merged=False, all_branches=False):
    """List stale branches older than age_days."""
    branches = get_branches(merged=merged, all_branches=all_branches)

    table = Table(title=f"Stale Branches (older than {age_days} days)")
    table.add_column("Branch", style="cyan", no_wrap=True)
    table.add_column("Days Old", style="yellow", justify="right")
    table.add_column("Status", style="green")

    stale_count = 0
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        task = progress.add_task("Checking branches...", total=len(branches))
        for branch in branches:
            days_old = get_branch_last_commit_date(branch)
            progress.update(task, advance=1)
            if days_old >= age_days:
                status = "Merged" if merged else "Stale"
                table.add_row(branch, str(days_old), status)
                stale_count += 1

    if stale_count > 0:
        console.print(table)
        console.print(f"[bold green]Found {stale_count} stale branches.[/bold green]")
    else:
        console.print("[bold yellow]No stale branches found.[/bold yellow]")


def delete_branches(branches, dry_run=False):
    """Delete list of branches, with dry run support."""
    if not branches:
        console.print("[bold yellow]No branches to delete.[/bold yellow]")
        return

    action = "Would delete" if dry_run else "Deleting"
    console.print(Panel(f"{action} {len(branches)} branches", title="Action", border_style="red"))

    with Progress(
        SpinnerColumn(),
        BarColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        task = progress.add_task(f"{action} branches...", total=len(branches))
        for branch in branches:
            if not dry_run:
                try:
                    run_git_command(f"git branch -d {branch}")
                    console.print(f"[green]Deleted: {branch}[/green]")
                except RuntimeError as e:
                    console.print(f"[red]Failed to delete {branch}: {e}[/red]")
            else:
                console.print(f"[yellow](Dry run) Would delete: {branch}[/yellow]")
            progress.update(task, advance=1)

    if not dry_run:
        console.print("[bold green]Deletion complete![/bold green]")


def main():
    parser = argparse.ArgumentParser(
        description="Clean up merged and stale git branches",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python git-branch-cleaner.py --list-stale --age 30
  python git-branch-cleaner.py --delete --merged --age 7 --dry-run
  python git-branch-cleaner.py --delete --age 90
        """,
    )

    parser.add_argument(
        "--list-stale",
        action="store_true",
        help="List stale branches older than --age days",
    )
    parser.add_argument(
        "--delete",
        action="store_true",
        help="Delete stale or merged branches older than --age days",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview actions without executing (use with --delete)",
    )
    parser.add_argument(
        "--age",
        type=int,
        default=30,
        help="Age threshold in days (default: 30)",
    )
    parser.add_argument(
        "--merged",
        action="store_true",
        help="Only consider merged branches (use with --list-stale or --delete)",
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="Include all branches (remote, etc.) - use cautiously",
    )

    args = parser.parse_args()

    if not is_git_repo():
        console.print("[bold red]Error: Not a git repository. Please run in a git repo.[/bold red]")
        sys.exit(1)

    if args.list_stale:
        list_stale_branches(args.age, merged=args.merged, all_branches=args.all)
    elif args.delete:
        if args.age < 0:
            console.print("[bold red]Error: Age must be non-negative.[/bold red]")
            sys.exit(1)
        branches = get_branches(merged=args.merged, all_branches=args.all)
        stale_branches = [
            b for b in branches if get_branch_last_commit_date(b) >= args.age
        ]
        delete_branches(stale_branches, dry_run=args.dry_run)
    else:
        console.print("[bold yellow]Use --list-stale or --delete. See --help for examples.[/bold yellow]")

    console.print("[bold green]✓ Operation complete![/bold green]")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user[/yellow]")
    except Exception as e:
        console.print(f"[bold red]Unexpected error: {e}[/bold red]")