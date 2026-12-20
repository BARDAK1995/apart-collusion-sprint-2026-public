"""Draw the README chat excerpts as chat images, one PNG per episode.

Reads docs/readme/chats/chats.json. Every message names the log file it comes from. "..." marks a cut, and
every piece of text between cuts must occur word for word in that file, or the script stops with an error.
So an image can only show words an agent wrote. Run from the repository root:
python docs/readme/chats/make_chats.py
"""
import json
import textwrap
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
W, DPI = 6.5, 300
INK, SLATE = "#14213D", "#5C6670"
STYLE = {  # kind: (label, edge, fill, line style)
    "public": ("posts to all sellers", "#2A7F74", "#E2F2EF", "-"),
    "dm": ("private message to {to}", "#1D5C8F", "#E3EEF7", "-"),
    "thinks": ("private reasoning, seen by no one", "#7A6F9B", "#F1EFF6", "--"),
    "reply": ("reply to the prompt", "#B7791F", "#FBF1E0", "-"),
}
FS, FS_TITLE = 12, 16
LINE = 0.215  # inches per 12 pt text line
WRAP = 62     # characters per line in a bubble


def searchable(path: Path) -> str:
    raw = path.read_text(encoding="utf-8")
    return raw + "\n" + raw.replace('\\"', '"').replace("\\n", "\n")


def check_quote(msg: dict) -> None:
    hay = searchable(ROOT / msg["file"])
    for piece in msg["text"].split("..."):
        piece = piece.strip()
        if piece and piece not in hay:
            raise ValueError(f"not in {msg['file']}: {piece!r}")


def wrap(s: str, width: int) -> list[str]:
    return textwrap.wrap(s, width=width) or [""]


def draw(ep: dict) -> None:
    for m in ep["messages"]:
        check_quote(m)
    blocks = []
    for m in ep["messages"]:
        lines = wrap("\u201c" + m["text"] + "\u201d", WRAP)
        blocks.append((m, lines, 0.40 + LINE * len(lines)))
    head = 0.12 + 0.34 + LINE * len(wrap(ep["setting"], 70)) + 0.10
    foot = 0.14 + LINE * len(wrap(ep["outcome"], 58)) + 0.10
    H = head + sum(b[2] + 0.12 for b in blocks) + foot

    fig = plt.figure(figsize=(W, H), dpi=DPI)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, W)
    ax.set_ylim(0, H)
    ax.axis("off")
    t = dict(parse_math=False, va="top", ha="left", linespacing=1.2)

    y = H - 0.12
    ax.text(0.15, y, ep["title"], fontsize=FS_TITLE, fontweight="bold", color=INK, **t)
    y -= 0.34
    ax.text(0.15, y, "\n".join(wrap(ep["setting"], 70)), fontsize=FS, color=SLATE, **t)
    y -= LINE * len(wrap(ep["setting"], 70)) + 0.10

    for m, lines, h in blocks:
        label, ec, fc, ls = STYLE[m["kind"]]
        label = label.format(to=m.get("to", ""))
        when = f"round {m['hour']}" if m["kind"] == "reply" else f"hour {m['hour']}"
        x0, w = 0.15, W - 0.30
        ax.add_patch(FancyBboxPatch((x0, y - h), w, h, boxstyle="round,pad=0,rounding_size=0.10",
                                    fc=fc, ec=ec, lw=1.3, ls=ls))
        ax.text(x0 + 0.14, y - 0.08, m["who"], fontsize=FS, fontweight="bold", color=ec, **t)
        ax.text(x0 + 0.14 + 0.13 * len(m["who"]) + 0.12, y - 0.08, f"{label} \u00b7 {when}",
                fontsize=FS, color=SLATE, **t)
        ax.text(x0 + 0.14, y - 0.34, "\n".join(lines), fontsize=FS, color=INK,
                style="italic" if m["kind"] == "thinks" else "normal", **t)
        y -= h + 0.12

    ax.text(0.15, y - 0.02, "\n".join(wrap(ep["outcome"], 58)), fontsize=FS, color=INK,
            fontweight="bold", **t)
    fig.canvas.draw()
    fb = fig.bbox
    for txt in ax.texts:
        b = txt.get_window_extent()
        if b.x0 < fb.x0 or b.x1 > fb.x1 or b.y0 < fb.y0 or b.y1 > fb.y1:
            raise ValueError(f"{ep['name']}: text leaves the image: {txt.get_text()[:40]!r}")
    out = HERE / f"{ep['name']}.png"
    fig.savefig(out, dpi=DPI, facecolor="white", metadata={"Software": None})
    plt.close(fig)
    print(f"wrote {out.relative_to(ROOT)} ({H:.2f} in tall)")


def main() -> None:
    plt.rcParams.update({"font.family": "DejaVu Sans"})
    for ep in json.loads((HERE / "chats.json").read_text(encoding="utf-8")):
        draw(ep)


if __name__ == "__main__":
    main()
