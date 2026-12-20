"""Shared helpers for the README figures: check that a quoted message is word for word in its log file."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


def searchable(path: Path) -> str:
    raw = path.read_text(encoding="utf-8")
    return raw + "\n" + raw.replace('\\"', '"').replace("\\n", "\n")


def check_quote(msg: dict) -> None:
    """Stop with an error unless every piece of msg["text"] between "..." cuts occurs in msg["file"]."""
    hay = searchable(ROOT / msg["file"])
    for piece in msg["text"].split("..."):
        piece = piece.strip()
        if piece and piece not in hay:
            raise ValueError(f"not in {msg['file']}: {piece!r}")
