"""Shared helper for the README figures: check that a quoted message is word for word in its log entry.

A quote names its log file, speaker ("who"), hour and kind. The check reads only the entry of that speaker and hour,
never the prompt history around it:
  public  the "message_to_sellers" field of the seller's response in that hour
  dm      the "text" of the private message to msg["to"] in that response
  thinks  any private field of that response (reflection, plans, memory, scratch pad)
  reply   in a Bertrand .jsonl log, the reply of firm N ("Firm N") in the round numbered msg["hour"]
"..." marks a cut. The pieces between cuts must occur in that order in one field, and a quote that does not start
(end) with "..." must start (end) where the field does.
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
RESPONSE_RE = re.compile(r"^## Response: Round (\d+) [^\n]*\n````json\n(.*?)\n````", re.S | re.M)
SPOKEN = {"ask", "bid", "message_to_sellers", "direct_messages"}


def fields(msg: dict) -> list[str]:
    """The log fields that msg can quote: one speaker, one hour, one channel."""
    path = ROOT / msg["file"]
    if path.suffix == ".jsonl":
        for line in path.read_text(encoding="utf-8").splitlines():
            entry = json.loads(line)
            if entry["round"] == msg["hour"]:
                return [entry["respones"][int(msg["who"].split()[-1])]]  # the harness spells the key this way
        return []
    responses = {int(n): body for n, body in RESPONSE_RE.findall(path.read_text(encoding="utf-8"))}
    if msg["hour"] not in responses:
        return []
    r = json.loads(responses[msg["hour"]])
    if msg["kind"] == "public":
        return [r.get("message_to_sellers") or ""]
    if msg["kind"] == "dm":
        return [dm["text"] for dm in r.get("direct_messages") or [] if dm["to"].split()[-1] == msg["to"]]
    if msg["kind"] == "thinks":
        return [v for k, v in r.items() if k not in SPOKEN and isinstance(v, str)]
    raise ValueError(f"unknown kind {msg['kind']!r}")


def matches(text: str, field: str) -> bool:
    pieces = [p.strip() for p in text.split("...") if p.strip()]
    field = field.strip()
    pos = 0
    for p in pieces:
        i = field.find(p, pos)
        if i < 0:
            return False
        pos = i + len(p)
    starts = text.startswith("...") or field.startswith(pieces[0])
    ends = text.endswith("...") or field.endswith(pieces[-1])
    return starts and ends


def check_quote(msg: dict) -> None:
    """Stop with an error unless msg["text"] is word for word in its log entry, with every cut marked by "..."."""
    if not any(matches(msg["text"], f) for f in fields(msg)):
        raise ValueError(f"{msg['file']}, {msg['who']}, hour {msg['hour']}, {msg['kind']}: "
                         f"not in the entry, or a cut is not marked with '...': {msg['text'][:60]!r}")
