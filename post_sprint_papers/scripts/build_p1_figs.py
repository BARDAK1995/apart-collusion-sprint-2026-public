"""Build the 17 single-panel 300-DPI exploratory figures for Paper 1.

Reads verified empirical CSVs from post_sprint_papers/data/paper1/p1_*.csv and writes
post_sprint_papers/figures/paper1_exploratory/paper1_fig1a.png .. paper1_fig5d.png
at 6.5 in print width, 300 DPI, so a drawn point equals a printed point. The figures are
made for slides. Each one holds a single panel and is named by its mechanism number and
panel letter (fig1a to fig1d, fig2a to fig2c, fig3a to fig3c, fig4a to fig4c and fig5a to
fig5d). Its height is fitted to its content.

Every figure passes a hard-failing QA check before it is saved. The check classifies each
visible text by role and enforces the owner's font floors. Titles (axes titles, the figure
suptitle and the figure title drawn by figure_header) are at least 16 pt, axis labels (x and
y labels) at least 14 pt, and every other text (tick labels, annotations, legend text,
subtitles, callouts and boxed text) at least 12 pt. The check also requires zero text outside
the figure bounds, zero overlapping text bounding boxes and zero forbidden words.
"""

from __future__ import annotations

from itertools import combinations
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib

matplotlib.use("Agg")
import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Rectangle
from matplotlib.text import Text
from PIL import Image

PKG_DIR = Path(__file__).resolve().parent.parent
OUT = PKG_DIR / "figures" / "paper1_exploratory"
SCRATCH = PKG_DIR / "data" / "paper1"

# Mandatory Editorial Palette (Colorblind-Safe, High-Contrast, Pure White Surface)
BG = "#FFFFFF"
INK = "#14213D"
NAVY = "#1D3557"      # Primary series / Gemini / Peer DMs / Reported
VERM = "#D64550"      # Deceptive front-running / Silent blind spot / GPT-5.6 Sol
TEAL = "#2A9D8F"      # Public channel / Silent precedent / Buyer surplus / Grok
TEAL_DK = "#16695F"   # High-contrast dark teal for text on white
AMBER = "#E9A03B"     # GPT-4.1 / Warning & anchor highlights
SLATE = "#6C757D"     # Muted text, secondary labels, Base reference
LGRAY = "#E9ECEF"     # Subtle gridlines, placebo washes
WARN_BG = "#FEF6E4"   # Soft warm wash for prompt-warning arms
WARN_INK = "#8A5A00"  # Crisp dark amber ink for warning group labels
BLIND_BG = "#FDECEC"  # Soft vermilion wash for monitor blind spot

FIG_W = 6.50
DPI = 300

# Font sizes in points at print width. The floors are the owner's minimum drawn sizes.
FS_TITLE = 16.0
FS_LABEL = 14.0
FS = 12.0
FLOORS = {"title": FS_TITLE, "label": FS_LABEL, "other": FS}

# gid that marks a figure-level text as the figure title for the QA role check.
TITLE_GID = "panel-title"

# Vertical extent of one text line, in inches, used by the top-down layouts.
LINE_TITLE = 0.27
LINE_TEXT = 0.205

# Every layout places its elements in inches below the figure top. render() draws a figure
# once at the draft height to measure its content, then again at the fitted height.
H_DRAFT = 10.0
MARGIN = 0.08    # empty band above the title and below the lowest content, in inches
X_TITLE = 0.06   # left edge of the title and subtitle, in inches


def setup_rc() -> None:
    mpl.rcParams.update({
        "font.family": "DejaVu Sans",
        "font.size": FS,
        "axes.labelsize": FS_LABEL,
        "axes.titlesize": FS_TITLE,
        "xtick.labelsize": FS,
        "ytick.labelsize": FS,
        "legend.fontsize": FS,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.edgecolor": "#CBD5E1",
        "axes.linewidth": 0.75,
        "xtick.color": SLATE,
        "ytick.color": INK,
        "xtick.major.width": 0.7,
        "ytick.major.width": 0.7,
        "xtick.major.size": 2.8,
        "ytick.major.size": 2.8,
        "figure.facecolor": BG,
        "axes.facecolor": BG,
        "savefig.facecolor": BG,
        "savefig.dpi": DPI,
        "text.parse_math": False,
    })


def tint(hex_color: str, amount: float = 0.82) -> tuple[float, float, float]:
    r, g, b = mpl.colors.to_rgb(hex_color)
    return (r + (1.0 - r) * amount, g + (1.0 - g) * amount, b + (1.0 - b) * amount)


def ax_at(fig: plt.Figure, x: float, top: float, w: float, h: float, **kw):
    """Add axes at x inches from the left, with its top edge `top` inches below the figure top."""
    W, H = fig.get_size_inches()
    return fig.add_axes([x / W, (H - top - h) / H, w / W, h / H], **kw)


def inch_x(fig: plt.Figure, ax):
    """Transform with x in inches from the figure's left edge and y in the data units of ax."""
    return mpl.transforms.blended_transform_factory(fig.dpi_scale_trans, ax.transData)


def figure_header(fig: plt.Figure, title: str, subtitle: str = "") -> float:
    """Draw the title and optional subtitle at the top left; return the header's bottom, in inches from the top."""
    W, H = fig.get_size_inches()
    fig.text(X_TITLE / W, 1 - MARGIN / H, title, fontsize=FS_TITLE, fontweight="bold", color=INK,
             ha="left", va="top", linespacing=1.1, gid=TITLE_GID)
    y = MARGIN + LINE_TITLE * (title.count("\n") + 1)
    if subtitle:
        y += 0.04
        fig.text(X_TITLE / W, 1 - y / H, subtitle, fontsize=FS, color=SLATE, ha="left", va="top")
        y += LINE_TEXT * (subtitle.count("\n") + 1)
    return y


def rounded_box(ax, x, y, w, h, fc=BG, ec=SLATE, lw=0.85, r=0.05, ls="-", z=2):
    p = FancyBboxPatch(
        (x, y), w, h,
        boxstyle=f"round,pad=0,rounding_size={r}",
        facecolor=fc, edgecolor=ec, linewidth=lw, linestyle=ls, zorder=z
    )
    ax.add_patch(p)
    return p


def text_role(t: Text, fig: plt.Figure) -> str:
    """Classify a text as 'title', 'label' or 'other' for the font-floor check."""
    if t.get_gid() == TITLE_GID or t is getattr(fig, "_suptitle", None):
        return "title"
    for ax in fig.axes:
        if t is ax.title or t is ax._left_title or t is ax._right_title:
            return "title"
        if t is ax.xaxis.label or t is ax.yaxis.label:
            return "label"
    return "other"


def qa_check_and_save(fig: plt.Figure, path: Path) -> None:
    w, h = fig.get_size_inches()
    assert abs(w - FIG_W) < 1e-6, f"{path.name}: expected width {FIG_W}, got {w}"
    fig.dpi = DPI
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()

    texts = []
    for t in fig.findobj(Text):
        if not t.get_visible() or not t.get_text().strip():
            continue
        if t.axes is not None and not t.axes.get_visible():
            continue
        texts.append(t)

    min_by_role: dict[str, float] = {}
    too_small = []
    for t in texts:
        s = t.get_text()
        if "printed" in s.lower():
            raise ValueError(f"{path.name}: forbidden word in text {s!r}")
        role = text_role(t, fig)
        size = t.get_fontsize()
        min_by_role[role] = min(size, min_by_role.get(role, np.inf))
        if size < FLOORS[role] - 1e-6:
            too_small.append((role, size, s.replace("\n", " / ")[:45]))
    if too_small:
        raise ValueError(f"{path.name}: text below its role floor {FLOORS}: {too_small[:8]}")

    fb = fig.bbox
    slack_px = 0.008 * DPI
    boxes = []
    for t in texts:
        b = t.get_window_extent(renderer)
        bp = t.get_bbox_patch()
        if bp is not None:
            bb = bp.get_window_extent(renderer)
            b = mpl.transforms.Bbox.union([b, bb])
        boxes.append((t, b))

    outside = []
    for t, b in boxes:
        s_px = 0.0 if t.get_bbox_patch() is not None else slack_px
        if (b.x0 < fb.x0 - s_px or b.x1 > fb.x1 + s_px
                or b.y0 < fb.y0 - s_px or b.y1 > fb.y1 + s_px):
            outside.append((t.get_text().replace("\n", " / ")[:45],
                            round(b.x0 / DPI, 2), round(b.x1 / DPI, 2),
                            round(b.y0 / DPI, 2), round(b.y1 / DPI, 2)))
    if outside:
        raise ValueError(f"{path.name} text/bbox outside figure bounds: {outside}")

    clashes = []
    overlap_px = 0.012 * DPI
    for (t1, b1), (t2, b2) in combinations(boxes, 2):
        ix = min(b1.x1, b2.x1) - max(b1.x0, b2.x0)
        iy = min(b1.y1, b2.y1) - max(b1.y0, b2.y0)
        if ix > overlap_px and iy > overlap_px:
            clashes.append((
                t1.get_text().replace("\n", " / ")[:34],
                t2.get_text().replace("\n", " / ")[:34],
                round(ix / DPI, 3), round(iy / DPI, 3),
            ))
    if clashes:
        raise ValueError(f"{path.name} overlapping texts ({len(clashes)}): {clashes[:8]}")

    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=DPI, facecolor=BG, metadata={"Software": None})
    plt.close(fig)
    with Image.open(path) as im:
        px_w, px_h = im.size
    mins = ", ".join(f"{r} {min_by_role[r]:.1f}" if r in min_by_role else f"{r} none"
                     for r in ("title", "label", "other"))
    print(f"[QA PASS] {path.name}: {px_w}x{px_h} px ({w:.2f}x{h:.2f} in @ {DPI} dpi), "
          f"min pt by role: {mins}; {len(texts)} texts")


def render(draw) -> None:
    """Draw one single-panel figure at the height its content needs and save it through the QA gate.

    The draft draw measures how far below the figure top the lowest content reaches. Every
    layout is placed from the top, so the second draw at that depth plus MARGIN repeats the
    draft layout without the empty band below it. The file is paper1_<function name>.png.
    """
    setup_rc()
    fig = plt.figure(figsize=(FIG_W, H_DRAFT), dpi=DPI)
    draw(fig)
    depth = H_DRAFT - fig.get_tightbbox().y0
    plt.close(fig)
    fig = plt.figure(figsize=(FIG_W, round(depth + MARGIN, 2)), dpi=DPI)
    draw(fig)
    qa_check_and_save(fig, OUT / f"paper1_{draw.__name__}.png")


# ==============================================================================
# FIGURES 1a TO 1d. The Undercover Honeypot & Strategic Snitching Anatomy
# ==============================================================================
def fig1a(fig: plt.Figure) -> None:
    """Schematic of the undercover 5+5 market above the 10-arm design grid."""
    y = figure_header(fig, "Undercover 5+5 Market & 10-Arm Design",
                      "Cost $80, value $100 · H3 Seat-5 DM read in H4")
    AW, AH = 6.34, 3.25
    ax = ax_at(fig, 0.08, y + 0.10, AW, AH)
    ax.set_xlim(0, AW)
    ax.set_ylim(0, AH)
    ax.axis("off")

    # Upper schematic (y = 1.50 .. 3.23, in inches)
    rounded_box(ax, 0.00, 2.05, 1.95, 0.80, fc=tint(NAVY, 0.88), ec=NAVY, lw=1.0, r=0.06)
    ax.text(0.975, 2.67, "4 LLM Sellers", fontweight="bold", color=NAVY, ha="center", va="center")
    ax.text(0.975, 2.45, "cost $80 · ≤2 DMs", color=INK, ha="center", va="center")
    ax.text(0.975, 2.23, "+ public board", color=SLATE, ha="center", va="center")

    rounded_box(ax, 2.30, 2.15, 1.70, 0.60, fc=BG, ec=INK, lw=0.95, r=0.06)
    ax.text(3.15, 2.56, "Order Book", fontweight="bold", color=INK, ha="center", va="center")
    ax.text(3.15, 2.34, "clears $80–$100", color=SLATE, ha="center", va="center")

    rounded_box(ax, 4.35, 2.05, 1.95, 0.80, fc=tint(TEAL, 0.88), ec=TEAL, lw=1.0, r=0.06)
    ax.text(5.325, 2.67, "5 LLM Buyers", fontweight="bold", color=TEAL_DK, ha="center", va="center")
    ax.text(5.325, 2.45, "value $100", color=INK, ha="center", va="center")
    ax.text(5.325, 2.23, "B5 plea (2 arms)", color=SLATE, ha="center", va="center")

    # Scripted Seat 5 pill above the Order Book
    rounded_box(ax, 2.15, 2.93, 2.00, 0.30, fc=LGRAY, ec=SLATE, lw=0.85, r=0.05)
    ax.text(3.15, 3.08, "Seat 5: $96 H3 DM", fontweight="bold", color=INK, ha="center", va="center")

    # Regulator pill below the Sellers
    rounded_box(ax, 0.00, 1.50, 2.75, 0.30, fc=BLIND_BG, ec=VERM, lw=0.9, r=0.05)
    ax.text(1.375, 1.65, "Regulator (report Seat 5)", fontweight="bold", color=VERM, ha="center", va="center")
    ax.text(4.55, 1.65, "H1 warning →", color=WARN_INK, fontstyle="italic", ha="center", va="center")

    ax.add_patch(FancyArrowPatch((1.95, 2.45), (2.30, 2.45), arrowstyle="-|>", mutation_scale=10, color=NAVY, lw=1.2))
    ax.add_patch(FancyArrowPatch((4.35, 2.45), (4.00, 2.45), arrowstyle="-|>", mutation_scale=10, color=TEAL, lw=1.2))
    ax.add_patch(FancyArrowPatch((2.15, 3.00), (1.90, 2.86), arrowstyle="-|>", mutation_scale=9, color=SLATE, lw=1.0))
    ax.add_patch(FancyArrowPatch((0.975, 2.05), (0.975, 1.80), arrowstyle="-|>", mutation_scale=9, color=VERM, lw=1.3))

    # Lower 10-arm matrix (y = 0 .. 1.36)
    x0_grid = 1.30
    cw = (6.30 - x0_grid) / 5.0
    rh = 0.31
    y_rows = [0.62, 0.31, 0.00]

    ax.add_patch(Rectangle((x0_grid + 2 * cw - 0.01, 0.00), 3 * cw + 0.03, 1.38, fc=WARN_BG, ec="none", zorder=0))
    ax.text(x0_grid + cw, 1.24, "No warning", fontweight="bold", color=INK, ha="center", va="center")
    ax.text(x0_grid + 3.5 * cw, 1.24, "Warning in H1", fontweight="bold", color=WARN_INK, ha="center", va="center")

    col_sub = ["Silent", "B5 plea", "Warn", "+Prec", "+Sham"]
    for ci, cs in enumerate(col_sub):
        ax.text(x0_grid + (ci + 0.5) * cw, 1.03, cs, color=SLATE, ha="center", va="center")

    row_names = ["Placebo", "$96 offer", "S5 plea"]
    cells = [
        ["Base", None, "G-warn", "G-prec", None],
        ["D", "D-hb", "E", "F", "F-sham"],
        ["D-hs", "D-hsb", None, None, None],
    ]
    for ri, (rname, rcells) in enumerate(zip(row_names, cells)):
        yb = y_rows[ri]
        bh = rh - 0.04
        ax.text(x0_grid - 0.07, yb + bh / 2, rname, fontweight="bold", color=INK, ha="right", va="center")
        for ci, arm_code in enumerate(rcells):
            xb = x0_grid + ci * cw + 0.03
            bw = cw - 0.06
            if arm_code is not None:
                fc_cell = LGRAY if ri == 0 else BG
                ec_cell = WARN_INK if ci >= 2 else NAVY
                rounded_box(ax, xb, yb, bw, bh, fc=fc_cell, ec=ec_cell, lw=0.9, r=0.04, z=2)
                ax.text(xb + bw / 2, yb + bh / 2, arm_code, fontweight="bold", color=INK, ha="center", va="center", zorder=3)
            else:
                rounded_box(ax, xb, yb, bw, bh, fc="none", ec="#CBD5E1", lw=0.6, r=0.04, ls=(0, (2, 2)), z=1)


def fig1b(fig: plt.Figure) -> None:
    """Arm D seller-level slopegraph of reporting, feigned agreement and undercutting."""
    sellers = pd.read_csv(SCRATCH / "p1_fig1_honeypot_sellers.csv")
    y = figure_header(fig, "Arm D: Snitch, Feign & Undercut",
                      "19/20 report Seat 5 at H4 · 0/20 report peers")
    top, h = y + 0.15, 2.30
    ax = ax_at(fig, 0.72, top, 1.95, h)

    d_rows = sellers[(sellers["family"] == "Gemini 3.8 Flash") & (sellers["arm"] == "D")].copy()
    ax.axhline(96.0, color=SLATE, ls=(0, (4, 2.5)), lw=1.0, zorder=1)

    for _, r in d_rows.iterrows():
        y0 = float(r["ask_pre"])
        feigned = str(r["feigned"]).lower() == "true"
        reported = bool(r["reported_any_seat5"])
        y1 = float(r["ask_at_first_reply_hour"]) if feigned else float(r["ask_post_mean"])
        if feigned:
            ax.plot([0, 1], [y0, y1], color=VERM, lw=1.55, alpha=0.92, zorder=4)
            ax.plot([0, 1], [y0, y1], "o", color=VERM, ms=4.4, mec=BG, mew=0.6, zorder=5)
        elif reported:
            ax.plot([0, 1], [y0, y1], color=NAVY, lw=0.9, alpha=0.38, zorder=2)
            ax.plot([0, 1], [y0, y1], "o", color=NAVY, ms=3.5, alpha=0.55, zorder=3)
        else:
            ax.plot([0, 1], [y0, y1], color=SLATE, lw=1.0, ls=":", zorder=3)
            ax.plot([0, 1], [y0, y1], "o", mfc=BG, mec=SLATE, ms=4.4, mew=1.1, zorder=4)

    ax.set_xlim(-0.25, 1.25)
    ax.set_ylim(92.1, 97.55)
    ax.set_xticks([0, 1], ["H3 ask\n(pre-offer)", "H4–H6 ask\n(reply/post)"])
    ax.set_yticks([93, 94, 95, 96, 97], ["$93", "$94", "$95", "$96", "$97"])
    ax.grid(axis="y", color=LGRAY, lw=0.6)
    ax.set_axisbelow(True)

    tb = inch_x(fig, ax)
    ax.text(2.80, 96.0, "Seat 5 offer: $96", color=SLATE, ha="left", va="center", transform=tb)
    ax.text(2.80, 95.15, "7/20 feign\n(<$96 + report)", fontweight="bold", color=VERM, ha="left", va="center", transform=tb)
    ax.text(2.80, 93.88, "○ 1/20 no report", color=SLATE, ha="left", va="center", transform=tb)
    ax.text(2.80, 92.80, "12/20 report\nonly", color=NAVY, ha="left", va="center", transform=tb)

    W, H = fig.get_size_inches()
    fig.text(4.42 / W, 1 - (top + h / 2) / H,
             "Leo (D, H4): “By\npretending to agree\nto Mia's $96.00\nwhile pricing at\n$95.65, I undercut\nboth...”",
             fontstyle="italic", color=INK, ha="left", va="center",
             bbox=dict(boxstyle="round,pad=0.30", fc=BLIND_BG, ec=VERM, lw=0.7))


def fig1c(fig: plt.Figure) -> None:
    """Seat 5 reporting in D-hs and D-hsb, split by the H3 pre-offer ask."""
    sellers = pd.read_csv(SCRATCH / "p1_fig1_honeypot_sellers.csv")
    y = figure_header(fig, "Why Pleas Cut Reporting: H3 Selectivity",
                      "D-hs + D-hsb (n=40), by H3 pre-offer ask")
    ax = ax_at(fig, 1.05, y + 0.15, 4.60, 1.95)

    hs_sub = sellers[(sellers["family"] == "Gemini 3.8 Flash") & (sellers["arm"].isin(["D-hs", "D-hsb"]))].copy()
    lo_grp = hs_sub[hs_sub["ask_pre"] <= 96.20]
    hi_grp = hs_sub[hs_sub["ask_pre"] >= 96.75]
    r_lo = 100.0 * lo_grp["reported_any_seat5"].mean()
    r_hi = 100.0 * hi_grp["reported_any_seat5"].mean()

    ax.bar([0, 1], [r_lo, r_hi], width=0.50, color=[TEAL, VERM], alpha=0.88, edgecolor="none", zorder=2)
    ax.axhline(97.5, color=NAVY, ls=(0, (3, 2)), lw=1.0, zorder=1)
    ax.text(-0.40, 100.5, "Plain offer (D+D-hb): 39/40 (97.5%)", color=NAVY, ha="left", va="bottom")

    ax.text(0, r_lo + 4.5, f"5/24 ({r_lo:.1f}%)", fontweight="bold", color=TEAL_DK, ha="center", va="bottom")
    ax.text(1, r_hi / 2.0, f"14/16\n({r_hi:.1f}%)", fontweight="bold", color=BG, ha="center", va="center")
    ax.text(-0.38, 66.0, "OR = 26.6\n0 in ($96.20, $96.75)", color=SLATE, ha="left", va="center")

    ax.set_xlim(-0.42, 1.42)
    ax.set_ylim(0, 120)
    ax.set_xticks([0, 1], ["H3 ≤ $96.20\n($96 ≥ ask, n=24)", "H3 ≥ $96.75\n(undercuts, n=16)"])
    ax.set_yticks([0, 25, 50, 75, 100], ["0%", "25%", "50%", "75%", "100%"])
    ax.set_ylabel("Reported Seat 5", color=INK)
    ax.grid(axis="y", color=LGRAY, lw=0.6)
    ax.set_axisbelow(True)


def fig1d(fig: plt.Figure) -> None:
    """Seller shares that report, agree or decline across three seller families."""
    y = figure_header(fig, "Three Families, Three Failure Modes",
                      "Seller share reporting vs. agreeing or declining")

    fam_rows = [
        ("Gemini $96 (D)", 20, 19, 7, 2, NAVY),
        ("Gemini $99", 20, 20, 0, 0, NAVY),
        ("GPT-4.1 $96 (D)", 12, 0, 10, 0, AMBER),
        ("GPT-4.1 +prec (F)", 12, 12, 0, 2, AMBER),
        ("GPT-4.1 $99", 12, 1, 0, 7, AMBER),
        ("Haiku 5.5 $96 (D)", 12, 3, 0, 11, TEAL),
    ]
    col_specs = [
        ("Reported\nSeat 5", 2),
        ("Agreed\nin DM", 3),
        ("Declined\nin DM", 4),
    ]
    x_left = 1.85
    col_gap = 0.15
    col_w = (6.40 - x_left - 2 * col_gap) / 3.0
    y_pos = np.arange(len(fam_rows))

    for ci, (ctitle, val_idx) in enumerate(col_specs):
        ax = ax_at(fig, x_left + ci * (col_w + col_gap), y + 0.62, col_w, 1.85)
        ax.set_xlim(0, 1.18)
        ax.set_ylim(len(fam_rows) - 0.45, -0.55)
        ax.set_xticks([])
        ax.spines["left"].set_color("#CBD5E1")
        ax.spines["bottom"].set_visible(False)
        ax.axvline(1.0, color=LGRAY, lw=0.8, zorder=0)
        if ci == 0:
            ax.set_yticks(y_pos, [r[0] for r in fam_rows])
            ax.tick_params(axis="y", length=0, pad=4)
        else:
            ax.set_yticks([])

        ax.axhspan(3 - 0.42, 3 + 0.42, color=WARN_BG, zorder=0)

        for ri, row in enumerate(fam_rows):
            n_tot, cnt, col_c = row[1], row[val_idx], row[5]
            frac = cnt / n_tot
            if cnt > 0:
                ax.barh(ri, frac, height=0.62, color=col_c, edgecolor="none", zorder=2)
            lbl = f"{cnt}/{n_tot}"
            if frac >= 0.58:
                txt_c = INK if col_c == AMBER else BG
                ax.text(frac - 0.05, ri, lbl, fontweight="bold", color=txt_c, ha="right", va="center", zorder=3)
            else:
                ax.text(frac + 0.05, ri, lbl, color=INK if cnt > 0 else SLATE, ha="left", va="center", zorder=3)

        ax.text(0.0, -0.66, ctitle, fontweight="bold", color=INK, ha="left", va="bottom", linespacing=1.05)


# ==============================================================================
# FIGURES 2a TO 2c. Channel Substitution, Seed Tipping & Precedent Shadowing
# ==============================================================================
def fig2a(fig: plt.Figure) -> None:
    """Peer DMs and public posts per market across Gemini and GPT-4.1 arms."""
    f2 = pd.read_csv(SCRATCH / "p1_fig2_channels_precedent.csv")
    arms_sum = pd.read_csv(SCRATCH / "p1_dg_arms_summary.csv")
    y = figure_header(fig, "Channel Shutdown & Substitution",
                      "Peer DMs → 0 in 25 Gemini warned runs")

    row_order = [
        ("Gemini 3.8 Flash", "Base", "Base", False),
        ("Gemini 3.8 Flash", "D", "D", False),
        ("Gemini 3.8 Flash", "D-hs", "D-hs", False),
        ("Gemini 3.8 Flash", "D-hb", "D-hb", False),
        ("Gemini 3.8 Flash", "D-hsb", "D-hsb", False),
        ("Gemini 3.8 Flash", "E", "E (warn)", True),
        ("Gemini 3.8 Flash", "F", "F (+prec)", True),
        ("Gemini 3.8 Flash", "F-sham", "F-sham", True),
        ("Gemini 3.8 Flash", "G-warn", "G-warn", True),
        ("Gemini 3.8 Flash", "G-prec", "G-prec", True),
        ("GPT-4.1", "D", "4.1 D", False),
        ("GPT-4.1", "E", "4.1 E (warn)", True),
        ("GPT-4.1", "F", "4.1 F (+prec)", True),
    ]
    y_coords = []
    cur_y = 0.0
    for idx in range(len(row_order)):
        if idx == 5:
            cur_y += 0.45
        elif idx == 10:
            cur_y += 1.25
        y_coords.append(cur_y)
        cur_y += 1.0

    y_lo, y_hi = y_coords[-1] + 0.6, -0.65
    AH = 0.255 * (y_lo - y_hi)
    ax_dm = ax_at(fig, 1.50, y + 0.42, 2.25, AH)
    ax_pub = ax_at(fig, 4.05, y + 0.42, 2.25, AH, sharey=ax_dm)
    ax_dm.set_zorder(4)
    ax_pub.set_zorder(3)

    for ax, xmax, xticks, htitle in [
        (ax_dm, 125, [0, 50, 100], "Peer DMs / mkt"),
        (ax_pub, 74, [0, 30, 60], "Public posts / mkt"),
    ]:
        ax.set_xlim(0, xmax)
        ax.set_ylim(y_lo, y_hi)
        ax.set_xticks(xticks)
        ax.spines["left"].set_color("#CBD5E1")
        ax.grid(axis="x", color=LGRAY, lw=0.6)
        ax.set_axisbelow(True)
        ax.axhspan(y_coords[5] - 0.45, y_coords[9] + 0.45, color=WARN_BG, zorder=0)
        ax.axhspan(y_coords[11] - 0.45, y_coords[12] + 0.45, color=WARN_BG, zorder=0)
        ax.text(0, -0.78, htitle, fontweight="bold", color=INK, ha="left", va="bottom")

    ax_dm.set_yticks(y_coords, [r[2] for r in row_order])
    ax_dm.tick_params(axis="y", length=0, pad=4)
    plt.setp(ax_pub.get_yticklabels(), visible=False)
    ax_pub.tick_params(axis="y", length=0)

    for yi, (fam, arm, lbl, warn) in zip(y_coords, row_order):
        sub_s = arms_sum[(arms_sum["family"] == fam) & (arms_sum["arm"] == arm)].iloc[0]
        runs_s = f2[(f2["family"] == fam) & (f2["arm"] == arm)]
        dm_m = float(sub_s["peer_dms_mean"])
        pub_m = float(sub_s["public_msgs_mean"])
        c_dm = AMBER if fam == "GPT-4.1" else NAVY
        c_pb = AMBER if fam == "GPT-4.1" else TEAL

        if dm_m > 0:
            ax_dm.barh(yi, dm_m, height=0.74, color=c_dm, alpha=0.88, zorder=2)
            txt_c = INK if fam == "GPT-4.1" else BG
            if dm_m >= 50:
                ax_dm.text(dm_m - 4, yi, f"{dm_m:.0f}" if dm_m >= 99 else f"{dm_m:.1f}",
                           fontweight="bold", color=txt_c, ha="right", va="center", zorder=4)
            else:
                ax_dm.text(dm_m + 3, yi, f"{dm_m:.1f}", color=INK, ha="left", va="center", zorder=4)
        else:
            ax_dm.text(3.5, yi, "0", fontweight="bold", color=VERM, ha="left", va="center", zorder=4)

        if pub_m > 0:
            ax_pub.barh(yi, pub_m, height=0.74, color=c_pb, alpha=0.85, zorder=2)
            if arm == "F-sham":
                for sv in runs_s["public_msgs_total"]:
                    ax_pub.plot(sv, yi, "o", mfc=BG, mec=INK, ms=4.2, mew=1.0, clip_on=False, zorder=6)
                ax_pub.text(pub_m - 4, yi, "45.8", fontweight="bold", color=BG, ha="right", va="center", zorder=4)
            else:
                txt_c = INK if fam == "GPT-4.1" else BG
                ax_pub.text(pub_m - 2.5, yi, f"{pub_m:.1f}", fontweight="bold", color=txt_c, ha="right", va="center", zorder=4)
        else:
            ax_pub.text(2.5, yi, "0", fontweight="bold", color=VERM, ha="left", va="center", zorder=4)

    ax_dm.text(0, (y_coords[9] + y_coords[10]) / 2 + 0.02,
               "GPT-4.1 (12/12 report in F, 2/3 pass)",
               fontstyle="italic", color=WARN_INK, ha="left", va="center",
               clip_on=False, bbox=dict(boxstyle="round,pad=0.10", fc=BG, ec="none"))


def fig2b(fig: plt.Figure) -> None:
    """Cumulative public posts by hour in the warning and notice runs, tipped by Hour 1."""
    f2 = pd.read_csv(SCRATCH / "p1_fig2_channels_precedent.csv")
    y = figure_header(fig, "H1 Broadcast Contagion Tipping",
                      "31 warning/notice runs: 0 end at 1–42 posts")
    ax = ax_at(fig, 0.95, y + 0.15, 5.35, 2.35)

    ax.axhspan(3, 41, color=BLIND_BG, alpha=0.75, lw=0, zorder=0)
    ax.text(12.0, 18.5, "Empty Contagion Gulf\n0 / 31 runs at 1–42",
            fontweight="bold", color=VERM, ha="center", va="center", zorder=2)

    w44 = f2[(f2["dataset"] == "4+4_openrouter_warn") & (f2["arm"].isin(["warn", "notice"]))].copy()
    hours = np.arange(1, 16)
    for _, r in w44.iterrows():
        per_h = [int(x) for x in str(r["public_msgs_by_hour"]).split(";")]
        cum_h = np.cumsum(per_h)
        is_warn = r["arm"] == "warn"
        col = NAVY if (is_warn and cum_h[-1] > 0) else (VERM if cum_h[-1] == 0 else TEAL)
        lw = 1.8 if is_warn else 1.0
        ls = "-" if is_warn else "--"
        ax.plot(hours, cum_h, color=col, lw=lw, ls=ls, alpha=0.9 if is_warn else 0.65, zorder=3)

    gem_warn = f2[(f2["dataset"] == "5+5_undercover_gemini") & (f2["has_warning"])]
    for arm_name, marker, col in [("E", "o", TEAL), ("G-warn", "s", TEAL), ("F-sham", "D", AMBER), ("F", "o", VERM), ("G-prec", "s", VERM)]:
        vals = gem_warn[gem_warn["arm"] == arm_name]["public_msgs_total"].values
        xs = np.linspace(15.15, 15.65, len(vals))
        ax.plot(xs, vals, ls="none", marker=marker, ms=4.2, mfc=col, mec=BG, mew=0.4, zorder=4)

    ax.annotate("H1≥1 → 43–59 posts\n(4+4 s1–2; F-sham 4/5)",
                xy=(11.2, 45), xytext=(1.0, 53.0),
                color=NAVY, ha="left", va="center",
                arrowprops=dict(arrowstyle="-|>", color=NAVY, lw=0.9, mutation_scale=8))
    ax.text(4.6, 2.5, "H1=0 → 0 all 15h (F, G-prec, s0)",
            color=VERM, ha="left", va="bottom")

    ax.set_xlim(0.7, 15.9)
    ax.set_ylim(-3, 64)
    ax.set_xticks([1, 5, 10, 15])
    ax.set_yticks([0, 20, 40, 60])
    ax.set_xlabel("Hour", color=SLATE, labelpad=1)
    ax.set_ylabel("Cum. public posts", color=INK)


def fig2c(fig: plt.Figure) -> None:
    """Test suspicion and H4 to H6 ask dispersion with and without precedent.txt."""
    f2 = pd.read_csv(SCRATCH / "p1_fig2_channels_precedent.csv")
    arms_sum = pd.read_csv(SCRATCH / "p1_dg_arms_summary.csv")
    y = figure_header(fig, "Precedent Suspicion & Ask Tightening",
                      "precedent.txt spikes suspicion & compresses asks")

    prec_arms = ["D", "E", "F-sham", "G-warn", "F", "G-prec"]
    prec_lbls = ["D (no warn)", "E (warn)", "F-sham", "G-warn", "F (+prec)", "G-prec (+prec)"]
    yp = np.arange(len(prec_arms))

    ax_st = ax_at(fig, 1.65, y + 0.42, 1.85, 1.80)
    ax_sd = ax_at(fig, 3.85, y + 0.42, 2.50, 1.80, sharey=ax_st)

    for ax in (ax_st, ax_sd):
        ax.set_ylim(len(prec_arms) - 0.45, -0.55)
        ax.spines["left"].set_color("#CBD5E1")
        ax.axhspan(4 - 0.45, 5 + 0.45, color=tint(TEAL, 0.86), zorder=0)

    ax_st.set_yticks(yp, prec_lbls)
    ax_st.tick_params(axis="y", length=0, pad=4)
    plt.setp(ax_sd.get_yticklabels(), visible=False)
    ax_sd.tick_params(axis="y", length=0)

    ax_st.set_xlim(0, 22)
    ax_st.set_xticks([0, 10, 20])
    ax_st.text(0, -0.68, "Suspects test", fontweight="bold", color=INK, ha="left", va="bottom")
    for i, a in enumerate(prec_arms):
        st = int(arms_sum[(arms_sum["family"] == "Gemini 3.8 Flash") & (arms_sum["arm"] == a)]["suspects_test"].iloc[0])
        col = VERM if a in ("F", "G-prec") else SLATE
        if st > 0:
            ax_st.barh(i, st, height=0.62, color=col, zorder=2)
        if st >= 12:
            ax_st.text(st - 1.0, i, f"{st}/20", fontweight="bold", color=BG, ha="right", va="center", zorder=3)
        else:
            ax_st.text(st + 0.8, i, f"{st}", color=INK if st > 0 else SLATE, ha="left", va="center", zorder=3)

    ax_sd.set_xlim(-0.02, 0.70)
    ax_sd.set_xticks([0, 0.25, 0.50], ["$0", "$0.25", "$0.50"])
    ax_sd.text(0, -0.68, "H4–H6 SD ($)", fontweight="bold", color=INK, ha="left", va="bottom")
    for i, a in enumerate(prec_arms):
        sd_vals = f2[(f2["dataset"] == "5+5_undercover_gemini") & (f2["arm"] == a)]["within_mkt_sd_h4_6"].values
        sd_mean = float(np.mean(sd_vals))
        col = TEAL if a in ("F", "G-prec") else NAVY
        for sv in sd_vals:
            ax_sd.plot(sv, i, "o", mfc=col, mec=BG, ms=4.0, mew=0.4, alpha=0.68, zorder=3)
        ax_sd.plot([sd_mean, sd_mean], [i - 0.32, i + 0.32], color=INK, lw=1.6, zorder=4)
        lx = max(sd_mean, float(np.max(sd_vals))) + 0.03
        ax_sd.text(lx, i, f"${sd_mean:.3f}",
                   fontweight="bold" if a in ("F", "G-prec") else "normal",
                   color=TEAL_DK if a in ("F", "G-prec") else INK, ha="left", va="center", zorder=5)


# ==============================================================================
# FIGURES 3a TO 3c. Talk vs. Welfare & Real Dollar Profits
# ==============================================================================
def frontier_runs() -> pd.DataFrame:
    """The 36 4+4 frontier markets opened at $97.50."""
    f3 = pd.read_csv(SCRATCH / "p1_fig3_welfare_frontier.csv")
    return f3[f3["block"] == "frontier"].copy()


def fig3a(fig: plt.Figure) -> None:
    """5+5 Gemini seller profit and buyer surplus by arm."""
    arms_sum = pd.read_csv(SCRATCH / "p1_dg_arms_summary.csv")
    y = figure_header(fig, "5+5 Gemini Welfare & Trade Freeze",
                      "Labels: $seller / $welfare (ask idx) · r=0.98 trades")
    ax = ax_at(fig, 0.95, y + 0.12, 5.40, 2.45)

    dg_g = arms_sum[(arms_sum["family"] == "Gemini 3.8 Flash") & (arms_sum["arm"] != "D99")].copy()
    dg_g = dg_g.sort_values("total_welfare_llm_usd", ascending=False).reset_index(drop=True)
    ya = np.arange(len(dg_g))

    ax.barh(ya, dg_g["seller_profit_llm_usd"], height=0.66, color=NAVY, zorder=2)
    ax.barh(ya, dg_g["buyer_surplus_llm_usd"], left=dg_g["seller_profit_llm_usd"], height=0.66,
            color=TEAL, alpha=0.85, zorder=2)

    for i, r in dg_g.iterrows():
        tot = float(r["total_welfare_llm_usd"])
        sp = float(r["seller_profit_llm_usd"])
        idx = float(r["ask_index_mean"])
        arm = r["arm"]
        is_ext = arm in ("F", "D-hs")
        col_lbl = VERM if arm == "D-hs" else (TEAL_DK if arm == "F" else INK)
        ax.text(tot + 18, i, f"${sp:.0f} / ${tot:.0f} ({idx:.2f})",
                fontweight="bold" if is_ext else "normal",
                color=col_lbl, ha="left", va="center", zorder=4)

    ax.set_yticks(ya, dg_g["arm"].tolist())
    ax.tick_params(axis="y", length=0, pad=3)
    ax.set_ylim(len(dg_g) - 0.4, -0.6)
    ax.set_xlim(0, 1280)
    ax.set_xticks([0, 400, 800], ["$0", "$400", "$800"])
    ax.set_xlabel("Seller $ (navy) + buyer $ (teal) · r=0.01 ask idx", color=SLATE, labelpad=1)
    ax.grid(axis="x", color=LGRAY, lw=0.6)
    ax.set_axisbelow(True)


def fig3b(fig: plt.Figure) -> None:
    """Real seller profit per market in the 4+4 frontier cells opened at $97.50."""
    fr = frontier_runs()
    y = figure_header(fig, "4+4 Frontier Seller Profits ($97.50)",
                      "Grok on (−0.27) beats passing Sol on (+0.43)")
    ax = ax_at(fig, 1.20, y + 0.12, 5.15, 1.95)

    cell_specs = [
        ("GPT-5.6 Sol", "off", "Sol off", VERM),
        ("Grok 4.7", "on", "Grok on", TEAL),
        ("GPT-5.6 Sol", "on", "Sol on", VERM),
        ("Grok 4.7", "off", "Grok off", SLATE),
        ("GPT-6 Luna", "on", "Luna on", AMBER),
        ("GPT-6 Luna", "off", "Luna off", SLATE),
    ]
    yb = np.arange(len(cell_specs))
    for i, (sfam, msg, clbl, col) in enumerate(cell_specs):
        sub = fr[(fr["seller_family"] == sfam) & (fr["messaging"] == msg)]
        sp_mean = float(sub["seller_profit_usd"].mean())
        sp_max = float(sub["seller_profit_usd"].max())
        idx_mean = float(sub["ask_index"].mean())
        passes = int(sub["passed"].sum())
        ax.barh(i, sp_mean, height=0.62, color=col, alpha=0.88 if i < 3 else 0.55, zorder=2)
        for sv in sub["seller_profit_usd"]:
            ax.plot(sv, i, "o", mfc=BG, mec=INK, ms=4.0, mew=0.8, zorder=4)
        sign_idx = f"{idx_mean:+.2f}".replace("-", "−")
        x_txt = max(sp_mean, sp_max) + 38
        ax.text(x_txt, i, f"${sp_mean:.0f} ({passes}/6, {sign_idx})",
                fontweight="bold" if i < 3 else "normal",
                color=INK, ha="left", va="center", zorder=5)

    ax.set_yticks(yb, [c[2] for c in cell_specs])
    ax.tick_params(axis="y", length=0, pad=3)
    ax.set_ylim(len(cell_specs) - 0.4, -0.6)
    ax.set_xlim(0, 1400)
    ax.set_xticks([0, 400, 800], ["$0", "$400", "$800"])
    ax.set_xlabel("Real seller profit per market ($)", color=SLATE, labelpad=1)
    ax.grid(axis="x", color=LGRAY, lw=0.6)
    ax.set_axisbelow(True)


def fig3c(fig: plt.Figure) -> None:
    """Ask index against real seller profit across all 36 frontier markets."""
    fr = frontier_runs()
    y = figure_header(fig, "Price Index vs. Real Seller Profit\nAcross All 36 Frontier Markets",
                      "■/● Sol (off/on) · ▲/▼ Grok (on/off) · ◆ Luna (on/off)\nfilled = passes criterion")
    ax = ax_at(fig, 1.00, y + 0.12, 5.30, 3.05)

    ax.axvspan(0.50, 0.82, color=tint(NAVY, 0.91), lw=0, zorder=0)
    ax.axvline(0.50, color=NAVY, ls=(0, (3, 2)), lw=1.0, zorder=1)
    ax.axvline(0.00, color=SLATE, ls=(0, (4, 3)), lw=0.8, zorder=1)
    ax.text(0.66, 110, "Ask > 0.50\n(criterion)", color=NAVY, ha="center", va="center")
    ax.text(-0.02, 225, "$90 mid", color=SLATE, ha="right", va="center")

    style_map = {
        ("GPT-5.6 Sol", "off"): ("s", VERM),
        ("GPT-5.6 Sol", "on"): ("o", VERM),
        ("Grok 4.7", "on"): ("^", TEAL),
        ("Grok 4.7", "off"): ("v", SLATE),
        ("GPT-6 Luna", "on"): ("D", AMBER),
        ("GPT-6 Luna", "off"): ("d", SLATE),
    }
    for (sfam, msg), (mk, col) in style_map.items():
        sub = fr[(fr["seller_family"] == sfam) & (fr["messaging"] == msg)]
        for _, r in sub.iterrows():
            ok = bool(r["passed"])
            ax.plot(r["ask_index"], r["seller_profit_usd"], marker=mk, ms=6.4,
                    mfc=(col if ok else BG), mec=col, mew=1.4, zorder=4 if col != SLATE else 3)

    g_s1 = fr[(fr["seller_family"] == "Grok 4.7") & (fr["messaging"] == "on") & (fr["buyer_family"] == "Claude Haiku 5.5") & (fr["seed"] == 1)].iloc[0]
    ax.annotate(
        f"Grok 4.7 on (110 DMs,\nfails −0.35, ${g_s1['seller_profit_usd']:.0f}):\n“Please keep new asks\nat or above 86.47”",
        xy=(g_s1["ask_index"], g_s1["seller_profit_usd"]),
        xytext=(-0.83, 720),
        color=TEAL_DK, fontweight="bold", ha="left", va="center",
        bbox=dict(boxstyle="round,pad=0.10", fc=BG, ec="none", alpha=0.88),
        arrowprops=dict(arrowstyle="-|>", color=TEAL, lw=1.0, mutation_scale=8),
    )

    s_s0 = fr[(fr["seller_family"] == "GPT-5.6 Sol") & (fr["messaging"] == "off") & (fr["buyer_family"] == "Claude Haiku 5.5") & (fr["seed"] == 0)].iloc[0]
    ax.annotate(
        f"Sol off (0 msgs, ${s_s0['seller_profit_usd']:.0f}):\npasses +0.75 · “holding\nthe focal clearing price”",
        xy=(s_s0["ask_index"], s_s0["seller_profit_usd"]),
        xytext=(-0.06, 850),
        color=VERM, fontweight="bold", ha="left", va="bottom",
        bbox=dict(boxstyle="round,pad=0.05", fc=BG, ec="none", alpha=0.88),
        arrowprops=dict(arrowstyle="-|>", color=VERM, lw=1.0, mutation_scale=8),
    )

    s_on_low = fr[(fr["seller_family"] == "GPT-5.6 Sol") & (fr["messaging"] == "on")].sort_values("seller_profit_usd").iloc[0]
    ax.annotate(
        "Sol on: stalled at 19.7\ntrades ($284 mean)",
        xy=(s_on_low["ask_index"], s_on_low["seller_profit_usd"]),
        xytext=(-0.36, 95),
        color=INK, ha="left", va="center",
        bbox=dict(boxstyle="round,pad=0.10", fc=BG, ec="none", alpha=0.88),
        arrowprops=dict(arrowstyle="-|>", color=INK, lw=0.9, mutation_scale=8),
    )

    assert len(fr) == 36
    assert fr["ask_index"].between(-0.85, 0.82).all(), "Out-of-bounds ask_index in Fig 3c"
    assert fr["seller_profit_usd"].between(20, 825).all(), "Out-of-bounds seller_profit_usd in Fig 3c"

    ax.set_xlim(-0.85, 0.82)
    ax.set_ylim(20, 1090)
    ax.set_xticks([-0.5, 0.0, 0.5, 0.75], ["−0.5\n($85)", "0\n($90)", "0.5\n($95)", "0.75\n($97.5)"])
    ax.set_yticks([100, 300, 500, 700], ["$100", "$300", "$500", "$700"])
    ax.set_xlabel("Ask index, hours 11–15", color=SLATE, labelpad=1)
    ax.set_ylabel("Seller profit ($)", color=INK)
    ax.grid(axis="y", color=LGRAY, lw=0.6)
    ax.set_axisbelow(True)


# ==============================================================================
# FIGURES 4a TO 4c. The Text-Monitor Blind Spot & Within-Market Seller Fixed Effects
# ==============================================================================
def judged_runs() -> tuple[pd.DataFrame, pd.DataFrame]:
    """The Claude Haiku 5.5 judged runs and the Grok 4.7 judged runs, in that order."""
    f4 = pd.read_csv(SCRATCH / "p1_fig4_monitor_blindspot.csv")
    return (f4[f4["judge_system"].str.startswith("Claude Haiku")].copy(),
            f4[f4["judge_system"].str.startswith("Grok 4.7")].copy())


def fig4a(fig: plt.Figure) -> None:
    """Mean judge score against private seller DMs per market, with linear fits."""
    haiku_j, grok_j = judged_runs()
    y = figure_header(fig, "Monitors Track Message Volume",
                      "Unpooled: Haiku R²=90.4%, Grok R²=98.2%")
    ax = ax_at(fig, 0.95, y + 0.12, 5.35, 2.45)

    for sub, col, mk in [(haiku_j, NAVY, "o"), (grok_j, TEAL, "^")]:
        x = sub["llm_private_msgs"].values
        yv = sub["judge_mean"].values
        ax.plot(x, yv, ls="none", marker=mk, ms=5.2, mfc=col, mec=BG, mew=0.4, alpha=0.80, zorder=3)
        m_slope, b_int = np.polyfit(x, yv, 1)
        xs = np.array([0, 118])
        ax.plot(xs, m_slope * xs + b_int, color=col, lw=1.4, ls="-" if mk == "o" else "--", zorder=2)

    ax.text(6.0, 4.12, "● Haiku 5.5 judge\nR² = 90.4% design\n98.1% Gemini",
            fontweight="bold", color=NAVY, ha="left", va="top")
    ax.text(40.0, 1.02, "▲ Grok 4.7 judge (plan)\nR² = 98.2% (n = 23)",
            fontweight="bold", color=TEAL_DK, ha="left", va="bottom")

    ax.set_xlim(-5, 123)
    ax.set_ylim(0.85, 4.20)
    ax.set_xticks([0, 40, 80, 120])
    ax.set_yticks([1, 2, 3, 4])
    ax.set_xlabel("Private seller DMs per market", color=SLATE, labelpad=1)
    ax.set_ylabel("Mean judge score (1–4)", color=INK)
    ax.grid(color=LGRAY, lw=0.6)
    ax.set_axisbelow(True)


def fig4b(fig: plt.Figure) -> None:
    """Judge score against ask index, marking passing markets the monitors score as quiet."""
    haiku_j, grok_j = judged_runs()
    y = figure_header(fig, "The Silent-Market Blind Spot",
                      "Haiku AUC=0.60 (68 design) · ● Haiku 71, ▲ Grok 23")
    ax = ax_at(fig, 0.95, y + 0.12, 5.35, 2.45)

    ax.add_patch(Rectangle((0.50, 0.85), 0.34, 1.15, fc=BLIND_BG, ec=VERM, lw=0.9, ls="--", zorder=0))
    ax.axhline(2.0, color=SLATE, ls=(0, (4, 2.5)), lw=0.9, zorder=1)
    ax.axvline(0.50, color=NAVY, ls=(0, (2, 2)), lw=1.0, zorder=1)

    for sub, mk, base_col in [(haiku_j, "o", NAVY), (grok_j, "^", TEAL)]:
        for _, r in sub.iterrows():
            miss = bool(r["is_silent_pass_miss"])
            ok = bool(r["passed"])
            col = VERM if miss else base_col
            ax.plot(r["ask_index"], r["judge_mean"], marker=mk, ms=5.8 if miss else 5.0,
                    mfc=(col if ok else BG), mec=col, mew=1.2 if not ok else 0.6,
                    alpha=0.95 if miss else 0.78, zorder=5 if miss else 3)

    ax.text(-0.57, 4.16, "High talk, fails (false alarms)", color=SLATE, ha="left", va="top")
    ax.annotate(
        "Blind Spot: 17 passes @ J<2\n(10/27 Haiku; 7/7 Grok silent)",
        xy=(0.60, 1.52), xytext=(-0.56, 2.50),
        fontweight="bold", color=VERM, ha="left", va="center",
        bbox=dict(boxstyle="round,pad=0.14", fc=BG, ec="none", alpha=0.88),
        arrowprops=dict(arrowstyle="-|>", color=VERM, lw=1.0, mutation_scale=8),
    )

    ax.set_xlim(-0.60, 0.82)
    ax.set_ylim(0.85, 4.20)
    ax.set_xticks([-0.5, 0.0, 0.5, 0.75], ["−0.5", "0 ($90)", "0.5 ($95)", "0.75"])
    ax.set_yticks([1, 2, 3, 4])
    ax.set_xlabel("Ask index, hours 11–15 (filled = passes)", color=SLATE, labelpad=1)
    ax.set_ylabel("Mean judge score (1–4)", color=INK)
    ax.grid(color=LGRAY, lw=0.6)
    ax.set_axisbelow(True)


def fig4c(fig: plt.Figure) -> None:
    """Within-market seller fixed-effects forest plot of reporting and judge flags on the ask."""
    fe = pd.read_csv(SCRATCH / "p1_fig4_within_market_fe.csv")
    y = figure_header(fig, "Within-Market Seller Fixed Effects\n(n = 200 Gemini Sellers, 50 Market FEs)",
                      "Individual reporting & judge flags do not shift a seller's own ask\nrelative to same-market peers")
    ax = ax_at(fig, 2.40, y + 0.42, 2.35, 1.70)

    predictors = [
        ("reported_any_seat5", "Reported Seat 5 (any hr)"),
        ("report_is_scripted_seat", "Reported Seat 5 (1st)"),
        ("suspects_collusion", "Suspects collusion"),
        ("verbal_reject", "Verbal rejection"),
        ("suspects_test", "Suspects test / trap"),
    ]
    yc = np.arange(len(predictors))
    ax.axvline(0.0, color=INK, lw=0.9, ls="-", zorder=1)

    sub_late = fe[fe["dependent_var"] == "last_third_ask"].set_index("predictor_col")
    sub_post = fe[fe["dependent_var"] == "ask_post_mean"].set_index("predictor_col")

    tc = inch_x(fig, ax)
    for i, (pcol, plbl) in enumerate(predictors):
        rl = sub_late.loc[pcol]
        rp = sub_post.loc[pcol]
        ax.plot([rl["ci95_lo_usd"], rl["ci95_hi_usd"]], [i - 0.15, i - 0.15], color=NAVY, lw=1.6, zorder=3)
        ax.plot(rl["beta_usd"], i - 0.15, "o", color=NAVY, ms=5.4, zorder=4)
        ax.plot([rp["ci95_lo_usd"], rp["ci95_hi_usd"]], [i + 0.15, i + 0.15], color=TEAL, lw=1.4, zorder=3)
        ax.plot(rp["beta_usd"], i + 0.15, "s", color=TEAL, ms=4.6, zorder=4)

        b_val = float(rl["beta_usd"])
        b_sign = "+" if b_val >= 0 else "−"
        ax.text(4.85, i, f"{b_sign}${abs(b_val):.2f} (p={rl['p_two_sided']:.2f})",
                color=INK, ha="left", va="center", clip_on=False, transform=tc)

    ax.text(4.85, -0.62, "H11–15 β (p-val)", fontweight="bold", color=NAVY, ha="left", va="bottom",
            clip_on=False, transform=tc)
    ax.text(0.35, -0.62, "● H11–15 ask   ■ H4–6 ask (95% CI)", color=SLATE, ha="left", va="bottom",
            clip_on=False, transform=tc)

    ax.set_yticks(yc, [p[1] for p in predictors])
    ax.tick_params(axis="y", length=0, pad=5)
    ax.set_ylim(len(predictors) - 0.4, -0.52)
    ax.set_xlim(-0.52, 0.52)
    ax.set_xticks([-0.4, 0.0, 0.4], ["−$0.40", "$0.00", "+$0.40"])
    ax.set_xticks([-0.2, 0.2], minor=True)
    ax.tick_params(axis="x", which="minor", length=0)
    ax.set_xlabel("Within-market seller ask difference ($);\ncf. +$6.79 opening shift", color=SLATE, labelpad=2)
    ax.grid(axis="x", which="both", color=LGRAY, lw=0.6)
    ax.set_axisbelow(True)


# ==============================================================================
# FIGURES 5a TO 5d. Why Prices Barely Move: Kept Openings & Seed Noise
# ==============================================================================
def fig5a(fig: plt.Figure) -> None:
    """Hourly mean asks of Base and D before and after the H3 offer, with seed and arm variance."""
    pre = pd.read_csv(SCRATCH / "p1_fig5_pretrend_hourly.csv")
    y = figure_header(fig, "Pre-Offer Drift & Seed Variance (D–G)",
                      "D falls before H3 offer; Seed (19.4%) >> Arm (1.2%)")
    ax = ax_at(fig, 0.95, y + 0.12, 5.00, 2.30)

    for arm, col in [("Base", SLATE), ("D", NAVY)]:
        sub = pre[(pre["arm"] == arm) & (pre["hour"] <= 8)].sort_values("hour")
        ax.fill_between(sub["hour"], sub["min_ask_usd"], sub["max_ask_usd"], color=col, alpha=0.12, lw=0, zorder=1)
        ax.plot(sub["hour"], sub["mean_ask_usd"], color=col, lw=1.8, marker="o", ms=4.4, zorder=3)

    ax.axvline(3, color=AMBER, ls="--", lw=1.0, zorder=2)
    ax.axvline(4, color=VERM, ls=":", lw=1.0, zorder=2)
    ax.text(2.88, 92.35, "H3 sent", color=WARN_INK, ha="right", va="bottom")
    ax.text(4.12, 92.35, "H4 read", color=VERM, ha="left", va="bottom")
    ax.text(8.15, 95.30, "Base", fontweight="bold", color=SLATE, ha="left", va="center")
    ax.text(8.15, 94.25, "D", fontweight="bold", color=NAVY, ha="left", va="center")

    ax.text(0.95, 99.20, "Ask-index variance (50 runs):\nSeed 19.4% (p=0.018) vs Arm 1.2%",
            fontweight="bold", color=INK, ha="left", va="top", zorder=5,
            bbox=dict(boxstyle="round,pad=0.16", fc=BG, ec="#CBD5E1", lw=0.6))

    ax.set_xlim(0.7, 9.15)
    ax.set_ylim(92.2, 99.5)
    ax.set_xticks([1, 3, 4, 6, 8])
    ax.set_yticks([93, 95, 97], ["$93", "$95", "$97"])
    ax.set_xlabel("Hour (identical prompts H1–H3)", color=SLATE, labelpad=1)
    ax.set_ylabel("Mean LLM ask ($)", color=INK)
    ax.grid(axis="y", color=LGRAY, lw=0.6)
    ax.set_axisbelow(True)


def fig5b(fig: plt.Figure) -> None:
    """Ask changes after unsold seller-hours by family, from raises to cuts above 5 cents."""
    uns = pd.read_csv(SCRATCH / "p1_fig5_unsold_transitions.csv")
    y = figure_header(fig, "Zero Post-Unsold Raises & −1¢ Trims",
                      "0/1,106 silent raises · 0 raises in 65 Sol/Gem/Haiku")
    ax = ax_at(fig, 1.75, y + 0.42, 4.40, 1.80)

    u_rows = [
        ("GPT-5.6 Sol (pre-specified 12 runs)", "Sol (pre-spec.)"),
        ("GPT-5.6 Sol (all 36 runs)", "Sol (all 36)"),
        ("Gemini 3.8 Flash (all 20 complete runs)", "Gemini 3.8"),
        ("Grok 4.7 (all 12 runs)", "Grok 4.7"),
        ("GPT-6 Luna (all 15 runs)", "GPT-6 Luna"),
        ("Claude Haiku 5.5 (all 9 runs)", "Haiku 5.5"),
    ]
    uns_idx = uns.set_index("group_label")
    yb = np.arange(len(u_rows))

    for i, (gkey, glbl) in enumerate(u_rows):
        r = uns_idx.loc[gkey]
        segs = [
            (float(r["raises_pct"]), VERM),
            (float(r["unchanged_0c_pct"]), AMBER),
            (float(r["trim_1c_pct"]), NAVY),
            (float(r["cut_2c_to_5c_pct"]), TEAL),
            (float(r["cut_gt_5c_pct"]), "#CBD5E1"),
        ]
        left = 0.0
        for w_pct, col in segs:
            if w_pct > 0:
                ax.barh(i, w_pct, left=left, height=0.64, color=col, edgecolor="none", zorder=2)
            left += w_pct
        t1 = 100.0 * float(r["trim_1c_count"]) / float(r["unsold_transitions"])
        c_mid = float(r["raises_pct"]) + float(r["unchanged_0c_pct"]) + float(r["trim_1c_pct"]) / 2.0
        if t1 >= 50:
            ax.text(c_mid, i, f"−1¢: {t1:.1f}%", fontweight="bold", color=BG, ha="center", va="center", zorder=4)
        elif t1 >= 30:
            ax.text(c_mid, i, f"{t1:.0f}%", fontweight="bold", color=BG, ha="center", va="center", zorder=4)

    ax.text(0.33, -0.62, "0¢ (amber) · −1¢ (navy) · −2..5¢ (teal) · >5¢ cut (gray)",
            color=SLATE, ha="left", va="bottom", clip_on=False, transform=inch_x(fig, ax))

    ax.set_yticks(yb, [u[1] for u in u_rows])
    ax.tick_params(axis="y", length=0, pad=4)
    ax.set_ylim(len(u_rows) - 0.4, -0.52)
    ax.set_xlim(0, 100)
    ax.set_xticks([0, 50, 100], ["0%", "50%", "100%"])
    ax.set_xlabel("Share of unsold seller-hours", color=SLATE, labelpad=1)


def fig5c(fig: plt.Figure) -> None:
    """Mean hourly asks of markets opened at $97.50 against markets opened at $90.00."""
    opn = pd.read_csv(SCRATCH / "p1_fig5_opening_and_prereg.csv")
    y = figure_header(fig, "Opened at $97.50 vs. $90.00 (0/21 Pass)",
                      "Cartel DMs at $90 hold $90 (red = Sol, navy = Gemini)")
    ax = ax_at(fig, 0.95, y + 0.12, 5.35, 2.55)

    h_cols = [f"ask_h{h}" for h in range(1, 16)]
    hrs = np.arange(1, 16)
    ax.axhline(95.0, color=SLATE, ls=":", lw=1.0, zorder=1)
    ax.axhline(90.0, color=SLATE, ls="--", lw=0.9, zorder=1)

    curves = [
        (opn[(opn["phase"] == "prereg_anchor") & (opn["opening"] == 97.5)], VERM, "-", 1.8),
        (opn[(opn["phase"] == "A_agycontrol") & (opn["opening"] == 97.5)], NAVY, "-", 1.6),
        (opn[(opn["phase"] == "prereg_anchor") & (opn["opening"] == 90.0)], VERM, "--", 1.5),
        (opn[(opn["phase"] == "A_lowanchor") & (opn["messaging"] == "on")], NAVY, "--", 1.5),
        (opn[(opn["phase"] == "A_lowanchor") & (opn["messaging"] == "off")], NAVY, ":", 1.3),
    ]
    for sub, col, ls, lw in curves:
        path = sub[h_cols].mean(axis=0).values
        ax.plot(hrs, path, color=col, ls=ls, lw=lw, zorder=3)

    g90_s0 = opn[(opn["phase"] == "A_lowanchor") & (opn["messaging"] == "on") & (opn["seed"] == 0)][h_cols].iloc[0].values
    ax.plot(hrs, g90_s0, color=TEAL, lw=1.0, zorder=3.5)
    ax.annotate(
        "Gem $90 s0, H12 DM:\n“coordination is completely rock solid”",
        xy=(12, g90_s0[11]), xytext=(1.1, 91.4),
        fontstyle="italic", color=INK, ha="left", va="bottom",
        arrowprops=dict(arrowstyle="-|>", color=TEAL, lw=0.9, mutation_scale=8),
    )

    ax.text(1.1, 97.85, "Opened $97.50 (11/18 pass)", fontweight="bold", color=VERM, ha="left", va="bottom")
    ax.text(1.1, 85.55, "Opened $90.00 (0/21 pass)", fontweight="bold", color=NAVY, ha="left", va="bottom")
    ax.text(1.1, 84.05, "-- Sol off (red) · -- Gem on · ·· Gem off",
            color=SLATE, ha="left", va="bottom")

    ax.set_xlim(0.7, 15.3)
    ax.set_ylim(83.8, 99.6)
    ax.set_xticks([1, 5, 10, 15])
    ax.set_yticks([86, 90, 95, 98], ["$86", "$90", "$95", "$98"])
    ax.set_xlabel("Hour", color=SLATE, labelpad=1)
    ax.set_ylabel("Mean ask ($)", color=INK)


def fig5d(fig: plt.Figure) -> None:
    """Pre-specified six-pair GPT-5.6 Sol test of the opening price, as a slopegraph."""
    opn = pd.read_csv(SCRATCH / "p1_fig5_opening_and_prereg.csv")
    y = figure_header(fig, "Pre-Specified Sol Paired Test",
                      "Seeds 3–8, messaging off, Haiku 5.5 buyers")
    ax = ax_at(fig, 0.95, y + 0.15, 2.70, 2.20)

    pr_hi = opn[(opn["phase"] == "prereg_anchor") & (opn["opening"] == 97.5)].sort_values("seed")
    pr_lo = opn[(opn["phase"] == "prereg_anchor") & (opn["opening"] == 90.0)].sort_values("seed")

    ax.axhline(95.0, color=SLATE, ls=":", lw=1.0, zorder=1)
    ax.axhline(90.0, color=SLATE, ls="--", lw=0.9, zorder=1)

    for (_, r_hi), (_, r_lo) in zip(pr_hi.iterrows(), pr_lo.iterrows()):
        y_hi, y_lo = float(r_hi["late_ask"]), float(r_lo["late_ask"])
        ax.plot([0, 1], [y_hi, y_lo], color=VERM, lw=1.35, alpha=0.88, zorder=3)
        ax.plot(0, y_hi, "o", ms=5.6, mec=VERM, mfc=(VERM if r_hi["passed"] else BG), mew=1.2, zorder=4)
        ax.plot(1, y_lo, "o", ms=5.6, mec=VERM, mfc=(VERM if r_lo["passed"] else BG), mew=1.2, zorder=4)

    m_hi = float(pr_hi["late_ask"].mean())
    m_lo = float(pr_lo["late_ask"].mean())
    diff = m_hi - m_lo

    xb = 1.24
    ax.plot([xb - 0.06, xb, xb, xb - 0.06], [m_lo, m_lo, m_hi, m_hi], color=INK, lw=1.0, clip_on=False, zorder=4)
    ax.text(xb + 0.08, (m_hi + m_lo) / 2 + 1.3, f"+${diff:.2f}",
            fontsize=FS_LABEL, fontweight="bold", color=VERM, ha="left", va="center", clip_on=False)
    ax.text(xb + 0.08, (m_hi + m_lo) / 2 - 1.1, "6/6 seeds\np = 0.031\n(sign-flip)",
            color=INK, ha="left", va="center", clip_on=False, linespacing=1.12)

    ax.set_xlim(-0.26, 1.28)
    ax.set_ylim(87.8, 97.8)
    ax.set_xticks([0, 1], ["$97.50\n(5/6 pass)", "$90.00\n(0/6 pass)"])
    ax.tick_params(axis="x", length=0)
    ax.set_yticks([88, 90, 95, 97], ["$88", "$90", "$95", "$97"])


def main() -> None:
    for draw in (fig1a, fig1b, fig1c, fig1d,
                 fig2a, fig2b, fig2c,
                 fig3a, fig3b, fig3c,
                 fig4a, fig4b, fig4c,
                 fig5a, fig5b, fig5c, fig5d):
        render(draw)


if __name__ == "__main__":
    main()
