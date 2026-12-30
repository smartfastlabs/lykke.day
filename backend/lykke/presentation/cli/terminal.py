"""Asking questions and printing answers."""

import io
import sys
from datetime import UTC, datetime

import segno

_WHITE_ON_BLACK = "\x1b[97;40m"
_RESET = "\x1b[0m"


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


def print_qr_code(qr_code: segno.QRCode) -> None:
    """Show a QR code, with its own colors so that light terminals don't invert it."""
    drawn = io.StringIO()
    qr_code.terminal(out=drawn, compact=True)
    has_colors = sys.stdout.isatty()
    for line in drawn.getvalue().splitlines():
        print(f"{_WHITE_ON_BLACK}{line}{_RESET}" if has_colors else line)


def time_ago(moment: datetime) -> str:
    """Describe how long ago something was."""
    seconds = int((datetime.now(UTC) - moment).total_seconds())
    for size, unit in ((86400, "day"), (3600, "hour"), (60, "minute")):
        if seconds >= size:
            count = seconds // size
            return f"{count} {unit}{'' if count == 1 else 's'} ago"
    return "just now"
