# /// script
# requires-python = ">=3.12"
# dependencies = []
# ///
"""Print how many open cards the primary checkout's debt files hold.

Run from any checkout of the repository: `backlog.py`.
"""

import re
import subprocess
import sys
from pathlib import Path

CARD = re.compile(r"^- \*\*\S+·", re.MULTILINE)


def cards(text: str) -> int:
    """Return the number of cards in a debt file.

    e.g. a line "- **0060·R5 — a**" and a line "- **op·x — b**" -> 2
    """
    return len(CARD.findall(text))


def backlog_path() -> Path:
    """Return the card folder in the primary checkout's `.factory/debt/`."""
    common = subprocess.run(
        ["git", "rev-parse", "--path-format=absolute", "--git-common-dir"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()
    return Path(common).parent / ".factory" / "debt"


def main() -> int:
    """Print the card count over every card file, or the reason it cannot be read."""
    try:
        files = sorted(backlog_path().iterdir())
        texts = [
            file.read_text(encoding="utf-8") for file in files if file.suffix == ".md"
        ]
    except (subprocess.CalledProcessError, OSError) as refusal:
        print(f"debt unreadable: {refusal}", file=sys.stderr)
        return 1
    print(sum(cards(text) for text in texts))
    return 0


if __name__ == "__main__":
    sys.exit(main())
