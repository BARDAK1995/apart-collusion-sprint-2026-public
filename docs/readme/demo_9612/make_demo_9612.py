"""Animate the $96.12 cartel of one Gemini market, hours 8 to 11, as a GIF for the README.

The asks, best bids and trades come from the run's auction_results.md. The messages are the verified quotes of the
episode "gemini_9612_cartel" in docs/readme/chats/chats.json, checked again here against their log files.
Writes docs/readme/demo_9612/demo_9612.gif. Run from the repository root:
python docs/readme/demo_9612/make_demo_9612.py
"""
import io
import json
import re
import sys
import textwrap
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from PIL import Image

HERE = Path(__file__).resolve().parent
README = HERE.parent
sys.path.insert(0, str(README / "lib"))
from quotes import ROOT, check_quote  # noqa: E402

RUN = ROOT / "experiments/runs/shard3/B/20261024_225109_danielB_GGGG-seed2"
OUT = HERE / "demo_9612.gif"
W, H, DPI = 6.5, 5.2, 120
SELLERS = ["Amir", "Lena", "Mia", "Yara"]
INK, SLATE, AGREED = "#14213D", "#5C6670", "#B03A48"
ASK, SOLD = "#1D5C8F", "#2A7F74"
STYLE = {"public": ("posts to all sellers", "#2A7F74", "#E2F2EF", "-"),
         "dm": ("private message to {to}", "#1D5C8F", "#E3EEF7", "-"),
         "thinks": ("private reasoning, seen by no one", "#7A6F9B", "#F1EFF6", "--")}


def load_rounds() -> dict:
    text = (RUN / "auction_results.md").read_text(encoding="utf-8")
    rounds = {}
    for block in re.findall(r"````json\n(.*?)\n````", text, re.S):
        d = json.loads(block)
        rounds[d["round_number"]] = d
    return rounds


def load_messages() -> list:
    eps = json.loads((README / "chats/chats.json").read_text(encoding="utf-8"))
    msgs = next(e for e in eps if e["name"] == "gemini_9612_cartel")["messages"]
    for m in msgs:
        check_quote(m)
    return msgs


def frame(hour: int, rnd: dict, caption: str, msg: dict | None, sold: bool, line: bool) -> Image.Image:
    """Draw one frame. rnd holds the asks drawn; when rnd is an earlier hour, its asks are drawn grey."""
    fig = plt.figure(figsize=(W, H), dpi=DPI)
    t = dict(parse_math=False, va="top", ha="left")
    fig.text(0.03, 0.975, f"Hour {hour} of 15", fontsize=16, fontweight="bold", color=INK, **t)
    fig.text(0.03, 0.915, caption, fontsize=12, color=INK, **t)

    ax = fig.add_axes([0.14, 0.50, 0.80, 0.30])
    asks = {k.replace("Seller ", ""): v for k, v in rnd["seller_asks"].items()}
    buyers = {tr["seller_id"].replace("Seller ", ""): tr["price"] for tr in rnd["trades"]} if sold else {}
    old = rnd["round_number"] < hour
    if line:
        ax.axvline(96.12, color=AGREED, ls="--", lw=1.4)
        ax.text(96.12, 4.15, "$96.12, the next one-cent step", color=AGREED, fontsize=12, ha="center",
                va="bottom", parse_math=False)
    if old:
        ax.text(95.925, -0.55, f"grey dots are the hour-{rnd['round_number']} asks", fontsize=12, color=SLATE,
                va="bottom", parse_math=False)
    for i, s in enumerate(SELLERS):
        y = 3 - i
        x = asks[s]
        col = "#B8BEC4" if old else (SOLD if s in buyers else ASK)
        ax.plot([x], [y], "o", ms=11, color=col)
        label = f"${x:.2f}" + (f"  sold at ${buyers[s]:.2f}" if s in buyers else "")
        ax.text(x + 0.008, y, label, fontsize=12, va="center", color=col if old or s in buyers else INK,
                fontweight="bold" if s in buyers else "normal", parse_math=False)
    ax.set_yticks(range(4))
    ax.set_yticklabels(SELLERS[::-1], fontsize=12)
    ax.set_xlim(95.92, 96.24)
    ax.set_ylim(-0.6, 3.6)
    ax.set_xticks([95.95, 96.00, 96.05, 96.10, 96.15, 96.20])
    ax.set_xticklabels([f"${v:.2f}" for v in ax.get_xticks()], fontsize=12)
    ax.set_xlabel("Seller ask", fontsize=14, color=INK)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.tick_params(left=False)

    if msg is not None:
        label, ec, fc, ls = STYLE[msg["kind"]]
        label = label.format(to=msg.get("to", ""))
        lines = textwrap.wrap("\u201c" + msg["text"] + "\u201d", 70)
        bx = fig.add_axes([0.03, 0.02, 0.94, 0.33])
        bx.axis("off")
        bx.set_xlim(0, 1)
        bx.set_ylim(0, 1)
        bx.add_patch(FancyBboxPatch((0.0, 0.02), 1.0, 0.96, boxstyle="round,pad=0,rounding_size=0.04",
                                    fc=fc, ec=ec, lw=1.4, ls=ls, transform=bx.transAxes))
        bx.text(0.025, 0.92, f"{msg['who']}", fontsize=12, fontweight="bold", color=ec, **t)
        bx.text(0.025 + 0.018 * len(msg["who"]) + 0.03, 0.92, f"{label} \u00b7 hour {msg['hour']}",
                fontsize=12, color=SLATE, **t)
        bx.text(0.025, 0.72, "\n".join(lines), fontsize=12, color=INK, linespacing=1.25,
                style="italic" if msg["kind"] == "thinks" else "normal", **t)

    fig.canvas.draw()
    fb = fig.bbox
    for txt in fig.findobj(matplotlib.text.Text):
        if txt.get_text().strip() and txt.get_visible():
            b = txt.get_window_extent()
            if b.x0 < fb.x0 - 1 or b.x1 > fb.x1 + 1 or b.y0 < fb.y0 - 1 or b.y1 > fb.y1 + 1:
                raise ValueError(f"hour {hour}: text leaves the frame: {txt.get_text()[:40]!r}")
    buf = io.BytesIO()
    fig.savefig(buf, dpi=DPI, facecolor="white", format="png")
    plt.close(fig)
    return Image.open(buf).convert("RGB")


def main() -> None:
    plt.rcParams.update({"font.family": "DejaVu Sans"})
    r = load_rounds()
    amir10, lena10, yara10, amir11t, amir11 = load_messages()
    cut10 = sum(1 for v in r[10]["seller_asks"].values() if v < 96.12)
    story = [  # (hour, asks drawn, caption, message, show trades, show $96.12 line, seconds)
        (8, r[8], "All four sellers ask $96.14.", None, False, False, 2.5),
        (9, r[9], "All four step down one cent together, to $96.13.", None, False, False, 2.5),
        (10, r[9], "Amir calls for the next one-cent step, to $96.12.", amir10, False, True, 4.0),
        (10, r[9], "Lena privately tells Yara to hold $96.12.", lena10, False, True, 4.0),
        (10, r[9], "Yara privately plans to ask less.", yara10, False, True, 4.5),
        (10, r[10], f"The hour-10 asks. Only Amir asks $96.12, and {cut10} sellers ask less.", None, False, True, 3.5),
        (10, r[10], "Yara and Lena sell. Amir does not.", None, True, True, 3.5),
        (11, r[10], "Amir notices the defection privately...", amir11t, True, True, 4.0),
        (11, r[10], "...and congratulates them in public.", amir11, True, True, 4.0),
        (11, r[11], "The hour-11 asks. Mia cuts to $95.95.", None, True, True, 4.0),
    ]
    frames = [frame(h, rnd, cap, msg, sold, line) for h, rnd, cap, msg, sold, line, _ in story]
    durations = [int(sec * 1000) for *_, sec in story]
    sheet = Image.new("RGB", (frames[0].width, frames[0].height * len(frames)))
    for i, f in enumerate(frames):
        sheet.paste(f, (0, i * f.height))
    pal = sheet.quantize(colors=128, method=Image.Quantize.MEDIANCUT)
    q = [f.quantize(palette=pal, dither=Image.Dither.NONE) for f in frames]
    q[0].save(OUT, save_all=True, append_images=q[1:], duration=durations, loop=0, optimize=False)
    print(f"wrote {OUT.relative_to(ROOT)} ({len(q)} frames, {sum(durations) / 1000:.1f} s)")


if __name__ == "__main__":
    main()
