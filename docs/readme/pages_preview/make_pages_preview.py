"""Draw one preview card per interactive page, for a README link to the hosted page.

Each card is the top 1280 x 700 pixels of the page as headless Chrome renders it, with the page's name and one line
on what it does. Scripts run on a virtual clock of 8 s. Chrome still draws a running animation a little differently
from one render to the next, so the window stops above the animated market of daniel_experiment_explained.html, and
the script renders every page twice and stops with an error if the two renders differ.
Chrome is found from the CHROME environment variable, then at its usual Windows path, then on PATH. Its profile and
the raw screenshot go to a temporary folder that is removed afterwards.
Writes docs/readme/pages_preview/<page>.png. Run from the repository root:
python docs/readme/pages_preview/make_pages_preview.py
"""
import io
import os
import shutil
import subprocess
import sys
import tempfile
from itertools import combinations
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from matplotlib.text import Text
from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
PAGES = {
    "daniel_experiment_explained": ("dashboard_page/daniel_experiment_explained.html",
                                    "Daniel's experiment, explained visually",
                                    "An animated market, and five episodes replayed hour by hour"),
    "dashboard": ("dashboard/index.html", "Agent monitor dashboard",
                  "Replays of the double auction and Bertrand runs of the sprint"),
}
VIEW_W, VIEW_H = 1280, 700                       # browser window, pixels
W, DPI = 6.5, 160                                # card width in inches; 1040 pixels
PX_W = int(W * DPI)
SHOT_W = PX_W - 32                               # screenshot drawn 1008 pixels wide
SHOT_H = round(SHOT_W * VIEW_H / VIEW_W)
PX_H = 16 + SHOT_H + 104
TEXT, TITLE = 12, 16
INK, SLATE, FRAME = "#14213D", "#5C6670", "#B8BEC4"


def chrome() -> str:
    for c in (os.environ.get("CHROME"), r"C:\Program Files\Google\Chrome\Application\chrome.exe",
              shutil.which("chrome"), shutil.which("google-chrome"), shutil.which("chromium")):
        if c and Path(c).exists():
            return c
    sys.exit("Chrome not found; set the CHROME environment variable to its path")


def render(page: Path) -> Image.Image:
    with tempfile.TemporaryDirectory() as tmp:
        shot = Path(tmp) / "shot.png"
        subprocess.run([chrome(), "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run",
                        "--force-prefers-reduced-motion", "--run-all-compositor-stages-before-draw",
                        "--disable-threaded-animation", "--disable-threaded-scrolling", "--disable-checker-imaging",
                        f"--user-data-dir={Path(tmp) / 'profile'}", f"--window-size={VIEW_W},{VIEW_H}",
                        "--virtual-time-budget=8000", f"--screenshot={shot}", page.as_uri()],
                       check=True, capture_output=True)
        im = Image.open(shot).convert("RGB")
        im.load()
    if im.size != (VIEW_W, VIEW_H):
        raise ValueError(f"{page.name}: screenshot is {im.size}, expected {(VIEW_W, VIEW_H)}")
    return im


def screenshot(page: Path) -> Image.Image:
    """Render the page twice; stop with an error unless both renders are the same, so every build is the same."""
    first, second = render(page), render(page)
    if first.tobytes() != second.tobytes():
        raise ValueError(f"{page.name}: two renders differ, so the card would change from build to build")
    return first


def check_layout(fig) -> None:
    """Stop with an error if any text leaves the card or overlaps other text."""
    fig.canvas.draw()
    boxes = [(t, t.get_window_extent()) for t in fig.findobj(Text) if t.get_visible() and t.get_text().strip()]
    for t, b in boxes:
        if t.get_fontsize() < TEXT or b.x0 < 0 or b.y0 < 0 or b.x1 > PX_W or b.y1 > PX_H:
            raise ValueError(f"text too small or outside the card: {t.get_text()[:40]!r}")
    for (t1, b1), (t2, b2) in combinations(boxes, 2):
        if b1.x0 < b2.x1 - 1 and b2.x0 < b1.x1 - 1 and b1.y0 < b2.y1 - 1 and b2.y0 < b1.y1 - 1:
            raise ValueError(f"texts overlap: {t1.get_text()[:30]!r} and {t2.get_text()[:30]!r}")


def card(shot: Image.Image, title: str, line: str) -> Image.Image:
    fig = plt.figure(figsize=(W, PX_H / DPI), dpi=DPI)
    fig.figimage(shot.resize((SHOT_W, SHOT_H), Image.Resampling.LANCZOS), 16, PX_H - 16 - SHOT_H)
    fig.add_artist(Rectangle((16 / PX_W, 1 - (16 + SHOT_H) / PX_H), SHOT_W / PX_W, SHOT_H / PX_H,
                             transform=fig.transFigure, fc="none", ec=FRAME, lw=1))
    fig.text(16 / PX_W, 1 - (SHOT_H + 36) / PX_H, title, fontsize=TITLE, fontweight="bold", color=INK, va="top",
             parse_math=False)
    fig.text(16 / PX_W, 1 - (SHOT_H + 76) / PX_H, line, fontsize=TEXT, color=SLATE, va="top", parse_math=False)
    check_layout(fig)
    buf = io.BytesIO()
    fig.savefig(buf, dpi=DPI, facecolor="white", format="png")
    plt.close(fig)
    return Image.open(buf).convert("RGB")


def main() -> None:
    plt.rcParams.update({"font.family": "DejaVu Sans"})
    for name, (page, title, line) in PAGES.items():
        out = HERE / f"{name}.png"
        card(screenshot(ROOT / page), title, line).save(out, optimize=True)
        print(f"wrote {out.relative_to(ROOT).as_posix()}")


if __name__ == "__main__":
    main()
