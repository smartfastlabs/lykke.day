"""Asking questions and printing answers."""

from datetime import UTC, datetime


class CliError(Exception):
    """Something the person running the command needs to know or fix."""


def ask(question: str, default: str | None = None) -> str:
    """Ask for a line of text."""
    suffix = f" [{default}]" if default else ""
    try:
        answer = input(f"{question}{suffix}: ").strip()
    except EOFError:
        answer = ""
    return answer or default or ""


def confirm(question: str) -> bool:
    """Ask a yes or no question. Anything unclear is a no."""
    return ask(f"{question} (y/N)").lower() in {"y", "yes"}


def choose(options: list[str], question: str) -> int | None:
    """Show a numbered list and return the index that was picked."""
    for number, option in enumerate(options, start=1):
        print(f"  {number}. {option}")
    answer = ask(f"\n{question}")
    if not answer.isdigit() or not 1 <= int(answer) <= len(options):
        return None
    return int(answer) - 1


def time_ago(moment: datetime) -> str:
    """Describe how long ago something was."""
    seconds = int((datetime.now(UTC) - moment).total_seconds())
    for size, unit in ((86400, "day"), (3600, "hour"), (60, "minute")):
        if seconds >= size:
            count = seconds // size
            return f"{count} {unit}{'' if count == 1 else 's'} ago"
    return "just now"
