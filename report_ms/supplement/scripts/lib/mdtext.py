"""Markdown helpers shared by the section builders.

GitHub reads text between two dollar signs as mathematics, so "$90 ... $97.50" renders as a formula. Every
currency dollar sign in the prose of a generated page is therefore written as "\\$". Code spans and fenced code
blocks are left as they are, because a backslash there would be shown.
"""
import re

_SPAN = re.compile(r"(`+)(.*?)\1", re.S)


def _escape_prose(text):
    return re.sub(r"(?<!\\)\$", r"\\$", text)


def escape_dollars(text):
    """Escape every unescaped dollar sign outside code spans and fenced code blocks."""
    out, fenced = [], False
    for line in text.split("\n"):
        if line.lstrip().startswith("```"):
            fenced = not fenced
            out.append(line)
            continue
        if fenced:
            out.append(line)
            continue
        parts, last = [], 0
        for m in _SPAN.finditer(line):
            parts.append(_escape_prose(line[last:m.start()]))
            parts.append(m.group(0))
            last = m.end()
        parts.append(_escape_prose(line[last:]))
        out.append("".join(parts))
    return "\n".join(out)
