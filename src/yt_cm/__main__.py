"""CLI entry point for yt-cm."""

from yt_cm.cli import main


def main_entry() -> int:
    """Entry point for python -m yt_cm."""
    return main()


if __name__ == "__main__":
    raise SystemExit(main_entry())
