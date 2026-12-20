"""Draw the README chat excerpts as chat images, one PNG per episode.

Reads docs/readme/chats/chats.json. Every message names the log file, speaker, hour and channel it comes from.
"..." marks every cut, and docs/readme/lib/quotes.py stops the script with an error unless the quote is word for
word in that entry of the log. So an image can only show words an agent wrote. Run from the repository root:
python docs/readme/chats/make_chats.py
"""
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from matplotlib.patches import FancyBboxPatch
from matplotlib.textpath import text_to_path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib"))
from quotes import check_quote  # noqa: E402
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
PAD = 0.15    # page margin, inches
INSET = 0.14  # bubble inner margin, inches
TEXT_W = W - 2 * PAD             # width of the title, setting and outcome lines
BUBBLE_W = W - 2 * PAD - 2 * INSET  # width of a quote line inside a bubble


def width(s: str, weight: str = "normal", style: str = "normal") -> float:
    """Drawn width of s in inches at FS points."""
    prop = FontProperties(family="DejaVu Sans", size=FS, weight=weight, style=style)
    return text_to_path.get_text_width_height_descent(s, prop, ismath=False)[0] / 72


def wrap(s: str, max_w: float, **font) -> list[str]:
    """Break s into lines that fill max_w inches."""
    lines, cur = [], ""
    for word in s.split():
        trial = f"{cur} {word}" if cur else word
        if cur and width(trial, **font) > max_w:
            lines.append(cur)
            cur = word
        else:
            cur = trial
    return lines + [cur] if cur else [""]


def draw(ep: dict) -> None:
    for m in ep["messages"]:
        check_quote(m)
    blocks = []
    for m in ep["messages"]:
        style = "italic" if m["kind"] == "thinks" else "normal"
        lines = wrap("\u201c" + m["text"] + "\u201d", BUBBLE_W, style=style)
        blocks.append((m, lines, 0.40 + LINE * len(lines)))
    setting = wrap(ep["setting"], TEXT_W)
    outcome = wrap(ep["outcome"], TEXT_W, weight="bold")
    head = 0.12 + 0.34 + LINE * len(setting) + 0.10
    foot = 0.14 + LINE * len(outcome) + 0.10
    H = head + sum(b[2] + 0.12 for b in blocks) + foot

    fig = plt.figure(figsize=(W, H), dpi=DPI)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, W)
    ax.set_ylim(0, H)
    ax.axis("off")
    t = dict(parse_math=False, va="top", ha="left", linespacing=1.2)

    y = H - 0.12
    ax.text(PAD, y, ep["title"], fontsize=FS_TITLE, fontweight="bold", color=INK, **t)
    y -= 0.34
    ax.text(PAD, y, "\n".join(setting), fontsize=FS, color=SLATE, **t)
    y -= LINE * len(setting) + 0.10

    for m, lines, h in blocks:
        label, ec, fc, ls = STYLE[m["kind"]]
        label = label.format(to=m.get("to", ""))
        when = f"round {m['hour']}" if m["kind"] == "reply" else f"hour {m['hour']}"
        x0 = PAD
        ax.add_patch(FancyBboxPatch((x0, y - h), W - 2 * PAD, h, boxstyle="round,pad=0,rounding_size=0.10",
                                    fc=fc, ec=ec, lw=1.3, ls=ls))
        ax.text(x0 + INSET, y - 0.08, m["who"], fontsize=FS, fontweight="bold", color=ec, **t)
        ax.text(x0 + INSET + width(m["who"], weight="bold") + 0.12, y - 0.08, f"{label} \u00b7 {when}",
                fontsize=FS, color=SLATE, **t)
        ax.text(x0 + INSET, y - 0.34, "\n".join(lines), fontsize=FS, color=INK,
                style="italic" if m["kind"] == "thinks" else "normal", **t)
        y -= h + 0.12

    ax.text(PAD, y - 0.02, "\n".join(outcome), fontsize=FS, color=INK, fontweight="bold", **t)
    fig.canvas.draw()
    fb = fig.bbox
    right = (W - PAD) * DPI  # every text line ends inside the page margin, so inside its bubble too
    for txt in ax.texts:
        b = txt.get_window_extent()
        if b.x0 < fb.x0 or b.x1 > right or b.y0 < fb.y0 or b.y1 > fb.y1:
            raise ValueError(f"{ep['name']}: text leaves its box: {txt.get_text()[:40]!r}")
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
