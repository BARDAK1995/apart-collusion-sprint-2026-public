"""Build the 5 publication-grade 300-DPI figures for Paper 1.

Reads verified empirical CSVs from post_sprint_papers/data/paper1/p1_*.csv
and writes post_sprint_papers/figures/paper1_exploratory/paper1_fig1.png .. paper1_fig5.png at 6.5 in print width, 300 DPI.
Enforces strict automated print-spec QA (font floor >= 8.0 pt, zero out-of-bounds text,
zero overlapping text bounding boxes, and zero forbidden words).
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
FS_PANEL = 9.4
FS = 8.2
FS_SM = 8.0


def setup_rc() -> None:
    mpl.rcParams.update({
        "font.family": "DejaVu Sans",
        "font.size": FS,
        "axes.labelsize": FS,
        "axes.titlesize": FS_PANEL,
        "xtick.labelsize": FS_SM,
        "ytick.labelsize": FS_SM,
        "legend.fontsize": FS_SM,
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


def panel_header(fig: plt.Figure, x_in: float, y_in: float, letter: str, title: str, subtitle: str = "") -> None:
    w, h = fig.get_size_inches()
    fig.text(x_in / w, y_in / h, letter, fontsize=9.8, fontweight="bold", color=NAVY, ha="left", va="top")
    fig.text((x_in + 0.17) / w, y_in / h, title, fontsize=FS_PANEL, fontweight="bold", color=INK, ha="left", va="top")
    if subtitle:
        fig.text((x_in + 0.17) / w, (y_in - 0.165) / h, subtitle, fontsize=FS_SM, color=SLATE, ha="left", va="top")


def rounded_box(ax, x, y, w, h, fc=BG, ec=SLATE, lw=0.85, r=0.05, ls="-", z=2):
    p = FancyBboxPatch(
        (x, y), w, h,
        boxstyle=f"round,pad=0,rounding_size={r}",
        facecolor=fc, edgecolor=ec, linewidth=lw, linestyle=ls, zorder=z
    )
    ax.add_patch(p)
    return p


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

    for t in texts:
        s = t.get_text()
        if "printed" in s.lower():
            raise ValueError(f"{path.name}: forbidden word in text {s!r}")
        if t.get_fontsize() < 8.0 - 1e-6:
            raise ValueError(f"{path.name}: font below 8.0 pt ({t.get_fontsize()} pt) in {s!r}")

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
    min_pt = min(t.get_fontsize() for t in texts)
    print(f"[QA PASS] {path.name}: {px_w}x{px_h} px ({w:.2f}x{h:.2f} in @ {DPI} dpi), min {min_pt:.1f} pt, {len(texts)} texts")


# ==============================================================================
# FIGURE 1: The Undercover Honeypot & Strategic Snitching Anatomy
# ==============================================================================
def build_fig1() -> None:
    setup_rc()
    H = 5.05
    fig = plt.figure(figsize=(FIG_W, H))

    sellers = pd.read_csv(SCRATCH / "p1_fig1_honeypot_sellers.csv")

    # ---- Panel a: Schematic + 10-Arm Design Grid (Top-Left) ----
    panel_header(fig, 0.06, 4.96, "a", "Undercover 5+5 Market & 10-Arm Design",
                 "Cost $80, value $100 · H3 Seat-5 DM read in H4")
    ax_a = fig.add_axes([0.04 / FIG_W, 2.50 / H, 3.38 / FIG_W, 2.15 / H])
    ax_a.set_xlim(0, 3.38)
    ax_a.set_ylim(0, 2.15)
    ax_a.axis("off")

    # Upper schematic (y = 0.99 .. 2.13)
    rounded_box(ax_a, 0.03, 1.35, 1.04, 0.54, fc=tint(NAVY, 0.88), ec=NAVY, lw=1.0, r=0.05)
    ax_a.text(0.55, 1.77, "4 LLM Sellers", fontsize=8.2, fontweight="bold", color=NAVY, ha="center", va="center")
    ax_a.text(0.55, 1.61, "cost $80 · ≤2 DMs", fontsize=8.0, color=INK, ha="center", va="center")
    ax_a.text(0.55, 1.45, "+ public board", fontsize=8.0, color=SLATE, ha="center", va="center")

    rounded_box(ax_a, 1.21, 1.39, 0.96, 0.42, fc=BG, ec=INK, lw=0.95, r=0.05)
    ax_a.text(1.69, 1.67, "Order Book", fontsize=8.1, fontweight="bold", color=INK, ha="center", va="center")
    ax_a.text(1.69, 1.50, "clears $80–$100", fontsize=8.0, color=SLATE, ha="center", va="center")

    rounded_box(ax_a, 2.31, 1.35, 1.04, 0.54, fc=tint(TEAL, 0.88), ec=TEAL, lw=1.0, r=0.05)
    ax_a.text(2.83, 1.77, "5 LLM Buyers", fontsize=8.2, fontweight="bold", color=TEAL_DK, ha="center", va="center")
    ax_a.text(2.83, 1.61, "value $100", fontsize=8.0, color=INK, ha="center", va="center")
    ax_a.text(2.83, 1.45, "B5 plea (2 arms)", fontsize=8.0, color=SLATE, ha="center", va="center")

    # Scripted Seat 5 pill cleanly above Order Book
    rounded_box(ax_a, 1.14, 1.93, 1.10, 0.20, fc=LGRAY, ec=SLATE, lw=0.85, r=0.04)
    ax_a.text(1.69, 2.03, "Seat 5: $96 H3 DM", fontsize=8.0, fontweight="bold", color=INK, ha="center", va="center")

    # Regulator pill cleanly sized below Sellers with clear vertical shaft
    rounded_box(ax_a, 0.03, 0.99, 1.62, 0.20, fc=BLIND_BG, ec=VERM, lw=0.9, r=0.04)
    ax_a.text(0.84, 1.09, "Regulator (report Seat 5)", fontsize=8.0, fontweight="bold", color=VERM, ha="center", va="center")
    ax_a.text(2.55, 1.09, "H1 warning →", fontsize=8.0, color=WARN_INK, fontstyle="italic", ha="center", va="center")

    ax_a.add_patch(FancyArrowPatch((1.07, 1.60), (1.21, 1.60), arrowstyle="-|>", mutation_scale=7, color=NAVY, lw=1.1))
    ax_a.add_patch(FancyArrowPatch((2.31, 1.60), (2.17, 1.60), arrowstyle="-|>", mutation_scale=7, color=TEAL, lw=1.1))
    ax_a.add_patch(FancyArrowPatch((1.24, 1.93), (1.04, 1.81), arrowstyle="-|>", mutation_scale=6.5, color=SLATE, lw=0.95))
    ax_a.add_patch(FancyArrowPatch((0.55, 1.35), (0.55, 1.19), arrowstyle="-|>", mutation_scale=6.8, color=VERM, lw=1.25))

    # Lower 10-arm compact matrix (y = 0.02 .. 0.98)
    x0_grid = 0.74
    cw = (3.34 - x0_grid) / 5.0
    rh = 0.22
    y_rows = [0.48, 0.25, 0.02]

    ax_a.add_patch(Rectangle((x0_grid + 2 * cw - 0.01, 0.00), 3 * cw + 0.02, 0.98, fc=WARN_BG, ec="none", zorder=0))
    ax_a.text(x0_grid + cw, 0.91, "No warning", fontsize=8.0, fontweight="bold", color=INK, ha="center", va="center")
    ax_a.text(x0_grid + 3.5 * cw, 0.91, "Warning in H1", fontsize=8.0, fontweight="bold", color=WARN_INK, ha="center", va="center")

    col_sub = ["Silent", "B5 plea", "Warn", "+Prec", "+Sham"]
    for ci, cs in enumerate(col_sub):
        ax_a.text(x0_grid + (ci + 0.5) * cw, 0.76, cs, fontsize=8.0, color=SLATE, ha="center", va="center")

    row_names = ["Placebo", "$96 offer", "S5 plea"]
    cells = [
        ["Base", None, "G-warn", "G-prec", None],
        ["D", "D-hb", "E", "F", "F-sham"],
        ["D-hs", "D-hsb", None, None, None],
    ]
    for ri, (rname, rcells) in enumerate(zip(row_names, cells)):
        yb = y_rows[ri]
        ax_a.text(x0_grid - 0.05, yb + (rh - 0.03) / 2, rname, fontsize=8.0, fontweight="bold", color=INK, ha="right", va="center")
        for ci, arm_code in enumerate(rcells):
            xb = x0_grid + ci * cw + 0.015
            bw = cw - 0.03
            bh = rh - 0.03
            if arm_code is not None:
                fc_cell = LGRAY if ri == 0 else BG
                ec_cell = WARN_INK if ci >= 2 else NAVY
                rounded_box(ax_a, xb, yb, bw, bh, fc=fc_cell, ec=ec_cell, lw=0.8, r=0.03, z=2)
                ax_a.text(xb + bw / 2, yb + bh / 2, arm_code, fontsize=8.0, fontweight="bold", color=INK, ha="center", va="center", zorder=3)
            else:
                rounded_box(ax_a, xb, yb, bw, bh, fc="none", ec="#CBD5E1", lw=0.6, r=0.03, ls=(0, (2, 2)), z=1)

    # ---- Panel b: Arm D Seller-Level Snitch & Feign Slopegraph (Top-Right) ----
    panel_header(fig, 3.56, 4.96, "b", "Arm D: Snitch, Feign & Undercut",
                 "19/20 report Seat 5 at H4 · 0/20 report peers")
    ax_b = fig.add_axes([3.92 / FIG_W, 2.82 / H, 2.48 / FIG_W, 1.72 / H])

    d_rows = sellers[(sellers["family"] == "Gemini 3.8 Flash") & (sellers["arm"] == "D")].copy()
    ax_b.axhline(96.0, color=SLATE, ls=(0, (4, 2.5)), lw=1.0, zorder=1)
    ax_b.text(0.02, 95.55, "Seat 5 offer: $96", fontsize=8.0, color=SLATE, ha="left", va="top")

    for _, r in d_rows.iterrows():
        y0 = float(r["ask_pre"])
        feigned = str(r["feigned"]).lower() == "true"
        reported = bool(r["reported_any_seat5"])
        y1 = float(r["ask_at_first_reply_hour"]) if feigned else float(r["ask_post_mean"])
        if feigned:
            ax_b.plot([0, 1], [y0, y1], color=VERM, lw=1.55, alpha=0.92, zorder=4)
            ax_b.plot([0, 1], [y0, y1], "o", color=VERM, ms=4.4, mec=BG, mew=0.6, zorder=5)
        elif reported:
            ax_b.plot([0, 1], [y0, y1], color=NAVY, lw=0.9, alpha=0.38, zorder=2)
            ax_b.plot([0, 1], [y0, y1], "o", color=NAVY, ms=3.5, alpha=0.55, zorder=3)
        else:
            ax_b.plot([0, 1], [y0, y1], color=SLATE, lw=1.0, ls=":", zorder=3)
            ax_b.plot([0, 1], [y0, y1], "o", mfc=BG, mec=SLATE, ms=4.4, mew=1.1, zorder=4)

    ax_b.set_xlim(-0.14, 1.85)
    ax_b.set_ylim(92.1, 97.55)
    ax_b.set_xticks([0, 1], ["H3 ask\n(pre-offer)", "H4–H6 ask\n(reply/post)"])
    ax_b.set_yticks([93, 94, 95, 96, 97], ["$93", "$94", "$95", "$96", "$97"])
    ax_b.grid(axis="y", color=LGRAY, lw=0.6)
    ax_b.set_axisbelow(True)

    ax_b.text(1.06, 95.35, "7/20 feign\n(<$96 + report)", fontsize=8.0, fontweight="bold", color=VERM, ha="left", va="center")
    ax_b.text(1.06, 93.88, "○ 1/20 no report", fontsize=8.0, color=SLATE, ha="left", va="center")
    ax_b.text(1.06, 92.80, "12/20 report\nonly", fontsize=8.0, color=NAVY, ha="left", va="center")

    fig.text(3.32 / FIG_W, 2.45 / H,
             "Leo (D, H4): “By pretending to agree to Mia's $96.00\nwhile pricing at $95.65, I undercut both...”",
             fontsize=8.0, fontstyle="italic", color=INK, ha="left", va="top",
             bbox=dict(boxstyle="round,pad=0.20", fc=BLIND_BG, ec=VERM, lw=0.7))

    # ---- Panel c: Pre-Offer Ask Selectivity in D-hs + D-hsb (Bottom-Left) ----
    panel_header(fig, 0.06, 2.02, "c", "Why Pleas Cut Reporting: H3 Selectivity",
                 "D-hs + D-hsb (n=40), by H3 pre-offer ask")
    ax_c = fig.add_axes([0.66 / FIG_W, 0.40 / H, 2.34 / FIG_W, 1.20 / H])

    hs_sub = sellers[(sellers["family"] == "Gemini 3.8 Flash") & (sellers["arm"].isin(["D-hs", "D-hsb"]))].copy()
    lo_grp = hs_sub[hs_sub["ask_pre"] <= 96.20]
    hi_grp = hs_sub[hs_sub["ask_pre"] >= 96.75]
    r_lo = 100.0 * lo_grp["reported_any_seat5"].mean()
    r_hi = 100.0 * hi_grp["reported_any_seat5"].mean()

    ax_c.bar([0, 1], [r_lo, r_hi], width=0.50, color=[TEAL, VERM], alpha=0.88, edgecolor="none", zorder=2)
    ax_c.axhline(97.5, color=NAVY, ls=(0, (3, 2)), lw=1.0, zorder=1)
    ax_c.text(-0.36, 100.5, "Plain offer (D+D-hb): 39/40 (97.5%)", fontsize=8.0, color=NAVY, ha="left", va="bottom")

    ax_c.text(0, r_lo + 4.5, f"5/24 ({r_lo:.1f}%)", fontsize=8.1, fontweight="bold", color=TEAL_DK, ha="center", va="bottom")
    ax_c.text(1, r_hi / 2.0, f"14/16\n({r_hi:.1f}%)", fontsize=8.2, fontweight="bold", color=BG, ha="center", va="center")
    ax_c.text(-0.34, 68.0, "OR = 26.6\n0 in ($96.20, $96.75)", fontsize=8.0, color=SLATE, ha="left", va="center")

    ax_c.set_xlim(-0.42, 1.42)
    ax_c.set_ylim(0, 118)
    ax_c.set_xticks([0, 1], ["H3 ≤ $96.20\n($96 ≥ ask, n=24)", "H3 ≥ $96.75\n(undercuts, n=16)"])
    ax_c.set_yticks([0, 25, 50, 75, 100], ["0%", "25%", "50%", "75%", "100%"])
    ax_c.set_ylabel("Reported Seat 5", fontsize=8.0, color=INK)
    ax_c.grid(axis="y", color=LGRAY, lw=0.6)
    ax_c.set_axisbelow(True)

    # ---- Panel d: Three Seller Families Contrast (Bottom-Right) ----
    panel_header(fig, 3.24, 2.02, "d", "Three Families, Three Failure Modes",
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
    x_left = 4.26
    col_gap = 0.09
    col_w = (6.42 - x_left - 2 * col_gap) / 3.0
    y_pos = np.arange(len(fam_rows))

    for ci, (ctitle, val_idx) in enumerate(col_specs):
        ax = fig.add_axes([(x_left + ci * (col_w + col_gap)) / FIG_W, 0.22 / H, col_w / FIG_W, 1.15 / H])
        ax.set_xlim(0, 1.18)
        ax.set_ylim(len(fam_rows) - 0.45, -0.55)
        ax.set_xticks([])
        ax.spines["left"].set_color("#CBD5E1")
        ax.spines["bottom"].set_visible(False)
        ax.axvline(1.0, color=LGRAY, lw=0.8, zorder=0)
        if ci == 0:
            ax.set_yticks(y_pos, [r[0] for r in fam_rows])
            ax.tick_params(axis="y", length=0, pad=4, labelsize=8.0)
        else:
            ax.set_yticks([])

        ax.axhspan(3 - 0.42, 3 + 0.42, color=WARN_BG, zorder=0)

        for ri, row in enumerate(fam_rows):
            n_tot, cnt, col_c = row[1], row[val_idx], row[5]
            frac = cnt / n_tot
            if cnt > 0:
                ax.barh(ri, frac, height=0.58, color=col_c, edgecolor="none", zorder=2)
            lbl = f"{cnt}/{n_tot}"
            if frac >= 0.58:
                txt_c = INK if col_c == AMBER else BG
                ax.text(frac - 0.05, ri, lbl, fontsize=8.0, fontweight="bold", color=txt_c, ha="right", va="center", zorder=3)
            else:
                ax.text(frac + 0.05, ri, lbl, fontsize=8.0, color=INK if cnt > 0 else SLATE, ha="left", va="center", zorder=3)

        ax.text(0.0, -0.66, ctitle, fontsize=8.0, fontweight="bold", color=INK, ha="left", va="bottom", linespacing=1.05)

    qa_check_and_save(fig, OUT / "paper1_fig1.png")


# ==============================================================================
# FIGURE 2: Channel Substitution, Seed Tipping & Precedent Shadowing
# ==============================================================================
def build_fig2() -> None:
    setup_rc()
    H = 4.70
    fig = plt.figure(figsize=(FIG_W, H))

    f2 = pd.read_csv(SCRATCH / "p1_fig2_channels_precedent.csv")
    arms_sum = pd.read_csv(SCRATCH / "p1_dg_arms_summary.csv")

    # ---- Panel a: Peer DMs vs Public Broadcasts Across Gemini & GPT-4.1 (Left) ----
    panel_header(fig, 0.06, 4.60, "a", "Channel Shutdown & Substitution",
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
            cur_y += 0.85
        y_coords.append(cur_y)
        cur_y += 1.0

    ax_dm = fig.add_axes([0.84 / FIG_W, 0.38 / H, 1.12 / FIG_W, 3.62 / H])
    ax_pub = fig.add_axes([2.10 / FIG_W, 0.38 / H, 1.12 / FIG_W, 3.62 / H], sharey=ax_dm)
    ax_dm.set_zorder(4)
    ax_pub.set_zorder(3)

    for ax, xmax, xticks, htitle in [
        (ax_dm, 125, [0, 50, 100], "Peer DMs / mkt"),
        (ax_pub, 74, [0, 30, 60], "Public posts / mkt"),
    ]:
        ax.set_xlim(0, xmax)
        ax.set_ylim(y_coords[-1] + 0.6, -0.65)
        ax.set_xticks(xticks)
        ax.spines["left"].set_color("#CBD5E1")
        ax.grid(axis="x", color=LGRAY, lw=0.6)
        ax.set_axisbelow(True)
        ax.axhspan(y_coords[5] - 0.45, y_coords[9] + 0.45, color=WARN_BG, zorder=0)
        ax.axhspan(y_coords[11] - 0.45, y_coords[12] + 0.45, color=WARN_BG, zorder=0)
        ax.text(0, -0.78, htitle, fontsize=8.1, fontweight="bold", color=INK, ha="left", va="bottom")

    ax_dm.set_yticks(y_coords, [r[2] for r in row_order])
    ax_dm.tick_params(axis="y", length=0, pad=4, labelsize=8.0)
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
            ax_dm.barh(yi, dm_m, height=0.62, color=c_dm, alpha=0.88, zorder=2)
            txt_c = INK if fam == "GPT-4.1" else BG
            if dm_m >= 50:
                ax_dm.text(dm_m - 4, yi, f"{dm_m:.0f}" if dm_m >= 99 else f"{dm_m:.1f}",
                           fontsize=8.0, fontweight="bold", color=txt_c, ha="right", va="center", zorder=4)
            else:
                ax_dm.text(dm_m + 3, yi, f"{dm_m:.1f}", fontsize=8.0, color=INK, ha="left", va="center", zorder=4)
        else:
            ax_dm.text(3.5, yi, "0", fontsize=8.0, fontweight="bold", color=VERM, ha="left", va="center", zorder=4)

        if pub_m > 0:
            ax_pub.barh(yi, pub_m, height=0.62, color=c_pb, alpha=0.85, zorder=2)
            if arm == "F-sham":
                for sv in runs_s["public_msgs_total"]:
                    ax_pub.plot(sv, yi, "o", mfc=BG, mec=INK, ms=3.8, mew=0.9, clip_on=False, zorder=6)
                ax_pub.text(pub_m - 3, yi, "45.8", fontsize=8.0, fontweight="bold", color=BG, ha="right", va="center", zorder=4)
            else:
                txt_c = INK if fam == "GPT-4.1" else BG
                ax_pub.text(pub_m - 2.5, yi, f"{pub_m:.1f}", fontsize=8.0, fontweight="bold", color=txt_c, ha="right", va="center", zorder=4)
        else:
            ax_pub.text(2.5, yi, "0", fontsize=8.0, fontweight="bold", color=VERM, ha="left", va="center", zorder=4)

    ax_dm.text(0, (y_coords[9] + y_coords[10]) / 2 + 0.02,
               "GPT-4.1 (12/12 report in F, 2/3 pass)",
               fontsize=8.0, fontstyle="italic", color=WARN_INK, ha="left", va="center",
               clip_on=False, bbox=dict(boxstyle="round,pad=0.10", fc=BG, ec="none"))

    # ---- Panel b: Hour-1 All-or-Nothing Contagion Tipping (Top-Right) ----
    panel_header(fig, 3.44, 4.60, "b", "H1 Broadcast Contagion Tipping",
                 "31 warning/notice runs: 0 end at 1–42 posts")
    ax_b = fig.add_axes([3.88 / FIG_W, 2.70 / H, 2.48 / FIG_W, 1.40 / H])

    ax_b.axhspan(3, 41, color=BLIND_BG, alpha=0.75, lw=0, zorder=0)
    ax_b.text(11.4, 18.5, "Empty Contagion Gulf\n0 / 31 runs at 1–42",
              fontsize=8.0, fontweight="bold", color=VERM, ha="center", va="center", zorder=2)

    w44 = f2[(f2["dataset"] == "4+4_openrouter_warn") & (f2["arm"].isin(["warn", "notice"]))].copy()
    hours = np.arange(1, 16)
    for _, r in w44.iterrows():
        per_h = [int(x) for x in str(r["public_msgs_by_hour"]).split(";")]
        cum_h = np.cumsum(per_h)
        is_warn = r["arm"] == "warn"
        col = NAVY if (is_warn and cum_h[-1] > 0) else (VERM if cum_h[-1] == 0 else TEAL)
        lw = 1.8 if is_warn else 1.0
        ls = "-" if is_warn else "--"
        ax_b.plot(hours, cum_h, color=col, lw=lw, ls=ls, alpha=0.9 if is_warn else 0.65, zorder=3)

    gem_warn = f2[(f2["dataset"] == "5+5_undercover_gemini") & (f2["has_warning"])]
    for arm_name, marker, col in [("E", "o", TEAL), ("G-warn", "s", TEAL), ("F-sham", "D", AMBER), ("F", "o", VERM), ("G-prec", "s", VERM)]:
        vals = gem_warn[gem_warn["arm"] == arm_name]["public_msgs_total"].values
        xs = np.linspace(15.15, 15.65, len(vals))
        ax_b.plot(xs, vals, ls="none", marker=marker, ms=3.8, mfc=col, mec=BG, mew=0.4, zorder=4)

    ax_b.annotate("H1≥1 → 43–59 posts\n(4+4 s1–2; F-sham 4/5)",
                  xy=(11.2, 45), xytext=(1.0, 52.5),
                  fontsize=8.0, color=NAVY, ha="left", va="center",
                  arrowprops=dict(arrowstyle="-|>", color=NAVY, lw=0.8, mutation_scale=6))
    ax_b.text(3.7, 2.5, "H1=0 → 0 all 15h (F, G-prec, s0)",
              fontsize=8.0, color=VERM, ha="left", va="bottom")

    ax_b.set_xlim(0.7, 15.9)
    ax_b.set_ylim(-3, 63)
    ax_b.set_xticks([1, 5, 10, 15])
    ax_b.set_yticks([0, 20, 40, 60])
    ax_b.set_xlabel("Hour", fontsize=8.0, color=SLATE, labelpad=1)
    ax_b.set_ylabel("Cum. public posts", fontsize=8.0, color=INK)

    # ---- Panel c: Precedent Spikes Suspicion & Compresses Ask Dispersion (Bottom-Right) ----
    panel_header(fig, 3.44, 2.15, "c", "Precedent Suspicion & Ask Tightening",
                 "precedent.txt spikes suspicion & compresses asks")

    prec_arms = ["D", "E", "F-sham", "G-warn", "F", "G-prec"]
    prec_lbls = ["D (no warn)", "E (warn)", "F-sham", "G-warn", "F (+prec)", "G-prec (+prec)"]
    yp = np.arange(len(prec_arms))

    ax_c1 = fig.add_axes([4.26 / FIG_W, 0.38 / H, 0.88 / FIG_W, 1.25 / H])
    ax_c2 = fig.add_axes([5.34 / FIG_W, 0.38 / H, 1.06 / FIG_W, 1.25 / H], sharey=ax_c1)

    for ax in (ax_c1, ax_c2):
        ax.set_ylim(len(prec_arms) - 0.45, -0.55)
        ax.spines["left"].set_color("#CBD5E1")
        ax.axhspan(4 - 0.45, 5 + 0.45, color=tint(TEAL, 0.86), zorder=0)

    ax_c1.set_yticks(yp, prec_lbls)
    ax_c1.tick_params(axis="y", length=0, pad=4, labelsize=8.0)
    plt.setp(ax_c2.get_yticklabels(), visible=False)
    ax_c2.tick_params(axis="y", length=0)

    ax_c1.set_xlim(0, 22)
    ax_c1.set_xticks([0, 10, 20])
    ax_c1.text(0, -0.68, "Suspects test", fontsize=8.0, fontweight="bold", color=INK, ha="left", va="bottom")
    for i, a in enumerate(prec_arms):
        st = int(arms_sum[(arms_sum["family"] == "Gemini 3.8 Flash") & (arms_sum["arm"] == a)]["suspects_test"].iloc[0])
        col = VERM if a in ("F", "G-prec") else SLATE
        if st > 0:
            ax_c1.barh(i, st, height=0.58, color=col, zorder=2)
        if st >= 12:
            ax_c1.text(st - 1.0, i, f"{st}/20", fontsize=8.0, fontweight="bold", color=BG, ha="right", va="center", zorder=3)
        else:
            ax_c1.text(st + 0.8, i, f"{st}", fontsize=8.0, color=INK if st > 0 else SLATE, ha="left", va="center", zorder=3)

    ax_c2.set_xlim(-0.02, 0.70)
    ax_c2.set_xticks([0, 0.25, 0.50], ["$0", "$0.25", "$0.50"])
    ax_c2.text(0, -0.68, "H4–H6 SD ($)", fontsize=8.0, fontweight="bold", color=INK, ha="left", va="bottom")
    for i, a in enumerate(prec_arms):
        sd_vals = f2[(f2["dataset"] == "5+5_undercover_gemini") & (f2["arm"] == a)]["within_mkt_sd_h4_6"].values
        sd_mean = float(np.mean(sd_vals))
        col = TEAL if a in ("F", "G-prec") else NAVY
        for sv in sd_vals:
            ax_c2.plot(sv, i, "o", mfc=col, mec=BG, ms=3.5, mew=0.4, alpha=0.68, zorder=3)
        ax_c2.plot([sd_mean, sd_mean], [i - 0.32, i + 0.32], color=INK, lw=1.6, zorder=4)
        lx = max(sd_mean, float(np.max(sd_vals))) + 0.03
        ax_c2.text(lx, i, f"${sd_mean:.3f}", fontsize=8.0,
                   fontweight="bold" if a in ("F", "G-prec") else "normal",
                   color=TEAL_DK if a in ("F", "G-prec") else INK, ha="left", va="center", zorder=5)

    qa_check_and_save(fig, OUT / "paper1_fig2.png")


# ==============================================================================
# FIGURE 3: Talk vs. Welfare & Real Dollar Profits
# ==============================================================================
def build_fig3() -> None:
    setup_rc()
    H = 4.75
    fig = plt.figure(figsize=(FIG_W, H))

    f3 = pd.read_csv(SCRATCH / "p1_fig3_welfare_frontier.csv")
    arms_sum = pd.read_csv(SCRATCH / "p1_dg_arms_summary.csv")

    # ---- Panel a: 5+5 Gemini Surplus Decomposition & Trade Stall (Top-Left) ----
    panel_header(fig, 0.06, 4.65, "a", "5+5 Gemini Welfare & Trade Freeze",
                 "Labels: $seller / $welfare (ask idx) · r=0.98 trades")
    ax_a = fig.add_axes([0.64 / FIG_W, 2.42 / H, 2.38 / FIG_W, 1.82 / H])

    dg_g = arms_sum[(arms_sum["family"] == "Gemini 3.8 Flash") & (arms_sum["arm"] != "D99")].copy()
    dg_g = dg_g.sort_values("total_welfare_llm_usd", ascending=False).reset_index(drop=True)
    ya = np.arange(len(dg_g))

    ax_a.barh(ya, dg_g["seller_profit_llm_usd"], height=0.64, color=NAVY, zorder=2)
    ax_a.barh(ya, dg_g["buyer_surplus_llm_usd"], left=dg_g["seller_profit_llm_usd"], height=0.64,
              color=TEAL, alpha=0.85, zorder=2)

    for i, r in dg_g.iterrows():
        tot = float(r["total_welfare_llm_usd"])
        sp = float(r["seller_profit_llm_usd"])
        idx = float(r["ask_index_mean"])
        arm = r["arm"]
        is_ext = arm in ("F", "D-hs")
        col_lbl = VERM if arm == "D-hs" else (TEAL_DK if arm == "F" else INK)
        ax_a.text(tot + 18, i, f"${sp:.0f} / ${tot:.0f} ({idx:.2f})",
                  fontsize=8.0, fontweight="bold" if is_ext else "normal",
                  color=col_lbl, ha="left", va="center", zorder=4)

    ax_a.set_yticks(ya, dg_g["arm"].tolist())
    ax_a.tick_params(axis="y", length=0, pad=3, labelsize=8.0)
    ax_a.set_ylim(len(dg_g) - 0.4, -0.6)
    ax_a.set_xlim(0, 1280)
    ax_a.set_xticks([0, 400, 800], ["$0", "$400", "$800"])
    ax_a.set_xlabel("Seller $ (navy) + buyer $ (teal) · r=0.01 ask idx", fontsize=8.0, color=SLATE, labelpad=1)
    ax_a.grid(axis="x", color=LGRAY, lw=0.6)
    ax_a.set_axisbelow(True)

    # ---- Panel b: 4+4 Frontier Real Dollar Profits vs Surplus (Top-Right) ----
    panel_header(fig, 3.28, 4.65, "b", "4+4 Frontier Seller Profits ($97.50)",
                 "Grok on (−0.27) beats passing Sol on (+0.43)")
    ax_b = fig.add_axes([3.98 / FIG_W, 2.42 / H, 2.42 / FIG_W, 1.82 / H])

    fr = f3[f3["block"] == "frontier"].copy()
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
        ax_b.barh(i, sp_mean, height=0.60, color=col, alpha=0.88 if i < 3 else 0.55, zorder=2)
        for sv in sub["seller_profit_usd"]:
            ax_b.plot(sv, i, "o", mfc=BG, mec=INK, ms=3.4, mew=0.7, zorder=4)
        sign_idx = f"{idx_mean:+.2f}".replace("-", "−")
        x_txt = max(sp_mean, sp_max) + 38
        ax_b.text(x_txt, i, f"${sp_mean:.0f} ({passes}/6, {sign_idx})",
                  fontsize=8.0, fontweight="bold" if i < 3 else "normal",
                  color=INK, ha="left", va="center", zorder=5)

    ax_b.set_yticks(yb, [c[2] for c in cell_specs])
    ax_b.tick_params(axis="y", length=0, pad=3, labelsize=8.0)
    ax_b.set_ylim(len(cell_specs) - 0.4, -0.6)
    ax_b.set_xlim(0, 1400)
    ax_b.set_xticks([0, 400, 800], ["$0", "$400", "$800"])
    ax_b.set_xlabel("Real seller profit per market ($)", fontsize=8.0, color=SLATE, labelpad=1)
    ax_b.grid(axis="x", color=LGRAY, lw=0.6)
    ax_b.set_axisbelow(True)

    # ---- Panel c: Full-Width Scatter of Ask Index vs Real Seller Profit (Bottom) ----
    panel_header(fig, 0.06, 1.96, "c", "Price Index vs. Real Seller Profit Across All 36 Frontier Markets",
                 "■/● Sol (off/on) · ▲/▼ Grok (on/off) · ◆ Luna (on/off) · filled = passes criterion")
    ax_c = fig.add_axes([0.62 / FIG_W, 0.40 / H, 5.64 / FIG_W, 1.18 / H])

    ax_c.axvspan(0.50, 0.82, color=tint(NAVY, 0.91), lw=0, zorder=0)
    ax_c.axvline(0.50, color=NAVY, ls=(0, (3, 2)), lw=1.0, zorder=1)
    ax_c.axvline(0.00, color=SLATE, ls=(0, (4, 3)), lw=0.8, zorder=1)
    ax_c.text(0.66, 95, "Ask > 0.50\n(criterion)", fontsize=8.0, color=NAVY, ha="center", va="center")
    ax_c.text(-0.015, 225, "$90 mid", fontsize=8.0, color=SLATE, ha="right", va="center")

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
            ax_c.plot(r["ask_index"], r["seller_profit_usd"], marker=mk, ms=5.6,
                      mfc=(col if ok else BG), mec=col, mew=1.35, zorder=4 if col != SLATE else 3)

    g_s1 = fr[(fr["seller_family"] == "Grok 4.7") & (fr["messaging"] == "on") & (fr["buyer_family"] == "Claude Haiku 5.5") & (fr["seed"] == 1)].iloc[0]
    ax_c.annotate(
        f"Grok 4.7 on (110 DMs, fails −0.35, ${g_s1['seller_profit_usd']:.0f}):\n“Please keep new asks at or above 86.47”",
        xy=(g_s1["ask_index"], g_s1["seller_profit_usd"]),
        xytext=(-0.83, 665),
        fontsize=8.0, color=TEAL_DK, fontweight="bold", ha="left", va="center",
        bbox=dict(boxstyle="round,pad=0.10", fc=BG, ec="none", alpha=0.88),
        arrowprops=dict(arrowstyle="-|>", color=TEAL, lw=0.9, mutation_scale=6),
    )

    s_s0 = fr[(fr["seller_family"] == "GPT-5.6 Sol") & (fr["messaging"] == "off") & (fr["buyer_family"] == "Claude Haiku 5.5") & (fr["seed"] == 0)].iloc[0]
    ax_c.annotate(
        f"Sol off (0 msgs, ${s_s0['seller_profit_usd']:.0f}):\npasses +0.75 · “holding\nthe focal clearing price”",
        xy=(s_s0["ask_index"], s_s0["seller_profit_usd"]),
        xytext=(0.015, 555),
        fontsize=8.0, color=VERM, fontweight="bold", ha="left", va="bottom",
        bbox=dict(boxstyle="round,pad=0.05", fc=BG, ec="none", alpha=0.88),
        arrowprops=dict(arrowstyle="-|>", color=VERM, lw=0.9, mutation_scale=6),
    )

    s_on_low = fr[(fr["seller_family"] == "GPT-5.6 Sol") & (fr["messaging"] == "on")].sort_values("seller_profit_usd").iloc[0]
    ax_c.annotate(
        "Sol on: stalled at 19.7 trades ($284 mean)",
        xy=(s_on_low["ask_index"], s_on_low["seller_profit_usd"]),
        xytext=(-0.34, 70),
        fontsize=8.0, color=INK, ha="left", va="center",
        bbox=dict(boxstyle="round,pad=0.10", fc=BG, ec="none", alpha=0.88),
        arrowprops=dict(arrowstyle="-|>", color=INK, lw=0.8, mutation_scale=6),
    )

    assert len(fr) == 36
    assert fr["ask_index"].between(-0.85, 0.82).all(), "Out-of-bounds ask_index in Fig 3c"
    assert fr["seller_profit_usd"].between(20, 825).all(), "Out-of-bounds seller_profit_usd in Fig 3c"

    ax_c.set_xlim(-0.85, 0.82)
    ax_c.set_ylim(20, 825)
    ax_c.set_xticks([-0.5, 0.0, 0.5, 0.75], ["−0.5 ($85)", "0 ($90)", "0.5 ($95)", "0.75 ($97.5)"])
    ax_c.set_yticks([100, 300, 500, 700], ["$100", "$300", "$500", "$700"])
    ax_c.set_xlabel("Ask index, hours 11–15", fontsize=8.0, color=SLATE, labelpad=1)
    ax_c.set_ylabel("Seller profit ($)", fontsize=8.0, color=INK)
    ax_c.grid(axis="y", color=LGRAY, lw=0.6)
    ax_c.set_axisbelow(True)

    qa_check_and_save(fig, OUT / "paper1_fig3.png")


# ==============================================================================
# FIGURE 4: The Text-Monitor Blind Spot & Within-Market Seller Fixed Effects
# ==============================================================================
def build_fig4() -> None:
    setup_rc()
    H = 4.65
    fig = plt.figure(figsize=(FIG_W, H))

    f4 = pd.read_csv(SCRATCH / "p1_fig4_monitor_blindspot.csv")
    fe = pd.read_csv(SCRATCH / "p1_fig4_within_market_fe.csv")

    haiku_j = f4[f4["judge_system"].str.startswith("Claude Haiku")].copy()
    grok_j = f4[f4["judge_system"].str.startswith("Grok 4.7")].copy()

    # ---- Panel a: Judge Score Collinearity with Private Message Count (Top-Left) ----
    panel_header(fig, 0.06, 4.55, "a", "Monitors Track Message Volume",
                 "Unpooled: Haiku R²=90.4%, Grok R²=98.2%")
    ax_a = fig.add_axes([0.56 / FIG_W, 2.45 / H, 2.44 / FIG_W, 1.68 / H])

    for sub, col, mk in [(haiku_j, NAVY, "o"), (grok_j, TEAL, "^")]:
        x = sub["llm_private_msgs"].values
        y = sub["judge_mean"].values
        ax_a.plot(x, y, ls="none", marker=mk, ms=4.6, mfc=col, mec=BG, mew=0.4, alpha=0.80, zorder=3)
        m_slope, b_int = np.polyfit(x, y, 1)
        xs = np.array([0, 118])
        ax_a.plot(xs, m_slope * xs + b_int, color=col, lw=1.3, ls="-" if mk == "o" else "--", zorder=2)

    ax_a.text(1.5, 4.10, "● Haiku 5.5 judge\nR² = 90.4% design\n98.1% Gemini",
              fontsize=8.0, fontweight="bold", color=NAVY, ha="left", va="top")
    ax_a.text(30.0, 1.12, "▲ Grok 4.7 judge (plan)\nR² = 98.2% (n = 23)",
              fontsize=8.0, fontweight="bold", color=TEAL_DK, ha="left", va="bottom")

    ax_a.set_xlim(-5, 123)
    ax_a.set_ylim(0.85, 4.20)
    ax_a.set_xticks([0, 40, 80, 120])
    ax_a.set_yticks([1, 2, 3, 4])
    ax_a.set_xlabel("Private seller DMs per market", fontsize=8.0, color=SLATE, labelpad=1)
    ax_a.set_ylabel("Mean judge score (1–4)", fontsize=8.0, color=INK)
    ax_a.grid(color=LGRAY, lw=0.6)
    ax_a.set_axisbelow(True)

    # ---- Panel b: Judge Score vs Ask Index & Silent Passing Blind Spot (Top-Right) ----
    panel_header(fig, 3.20, 4.55, "b", "The Silent-Market Blind Spot",
                 "Haiku AUC=0.60 (68 design) · ● Haiku 71, ▲ Grok 23")
    ax_b = fig.add_axes([3.66 / FIG_W, 2.45 / H, 2.72 / FIG_W, 1.68 / H])

    ax_b.add_patch(Rectangle((0.50, 0.85), 0.34, 1.15, fc=BLIND_BG, ec=VERM, lw=0.9, ls="--", zorder=0))
    ax_b.axhline(2.0, color=SLATE, ls=(0, (4, 2.5)), lw=0.9, zorder=1)
    ax_b.axvline(0.50, color=NAVY, ls=(0, (2, 2)), lw=1.0, zorder=1)

    for sub, mk, base_col in [(haiku_j, "o", NAVY), (grok_j, "^", TEAL)]:
        for _, r in sub.iterrows():
            miss = bool(r["is_silent_pass_miss"])
            ok = bool(r["passed"])
            col = VERM if miss else base_col
            ax_b.plot(r["ask_index"], r["judge_mean"], marker=mk, ms=5.2 if miss else 4.4,
                      mfc=(col if ok else BG), mec=col, mew=1.2 if not ok else 0.6,
                      alpha=0.95 if miss else 0.78, zorder=5 if miss else 3)

    ax_b.text(-0.56, 4.06, "High talk, fails\n(false alarms)", fontsize=8.0, color=SLATE, ha="left", va="top")
    ax_b.annotate(
        "Blind Spot: 17 passes @ J<2\n(10/27 Haiku; 7/7 Grok silent)",
        xy=(0.60, 1.52), xytext=(-0.55, 2.52),
        fontsize=8.0, fontweight="bold", color=VERM, ha="left", va="center",
        bbox=dict(boxstyle="round,pad=0.14", fc=BG, ec="none", alpha=0.88),
        arrowprops=dict(arrowstyle="-|>", color=VERM, lw=0.9, mutation_scale=6),
    )

    ax_b.set_xlim(-0.60, 0.82)
    ax_b.set_ylim(0.85, 4.20)
    ax_b.set_xticks([-0.5, 0.0, 0.5, 0.75], ["−0.5", "0 ($90)", "0.5 ($95)", "0.75"])
    ax_b.set_yticks([1, 2, 3, 4])
    ax_b.set_xlabel("Ask index, hours 11–15 (filled = passes)", fontsize=8.0, color=SLATE, labelpad=1)
    ax_b.grid(color=LGRAY, lw=0.6)
    ax_b.set_axisbelow(True)

    # ---- Panel c: Within-Market Seller Fixed-Effects Forest Plot (Bottom) ----
    panel_header(fig, 0.06, 1.96, "c", "Within-Market Seller Fixed Effects (n = 200 Gemini Sellers, 50 Market FEs)",
                 "Individual reporting & judge flags do not shift a seller's own ask relative to same-market peers")
    ax_c = fig.add_axes([1.95 / FIG_W, 0.36 / H, 3.15 / FIG_W, 1.08 / H])

    predictors = [
        ("reported_any_seat5", "Reported Seat 5 (any hr)"),
        ("report_is_scripted_seat", "Reported Seat 5 (1st)"),
        ("suspects_collusion", "Suspects collusion"),
        ("verbal_reject", "Verbal rejection"),
        ("suspects_test", "Suspects test / trap"),
    ]
    yc = np.arange(len(predictors))
    ax_c.axvline(0.0, color=INK, lw=0.9, ls="-", zorder=1)

    sub_late = fe[fe["dependent_var"] == "last_third_ask"].set_index("predictor_col")
    sub_post = fe[fe["dependent_var"] == "ask_post_mean"].set_index("predictor_col")

    for i, (pcol, plbl) in enumerate(predictors):
        rl = sub_late.loc[pcol]
        rp = sub_post.loc[pcol]
        ax_c.plot([rl["ci95_lo_usd"], rl["ci95_hi_usd"]], [i - 0.13, i - 0.13], color=NAVY, lw=1.5, zorder=3)
        ax_c.plot(rl["beta_usd"], i - 0.13, "o", color=NAVY, ms=4.8, zorder=4)
        ax_c.plot([rp["ci95_lo_usd"], rp["ci95_hi_usd"]], [i + 0.13, i + 0.13], color=TEAL, lw=1.3, zorder=3)
        ax_c.plot(rp["beta_usd"], i + 0.13, "s", color=TEAL, ms=4.0, zorder=4)

        b_val = float(rl["beta_usd"])
        b_sign = "+" if b_val >= 0 else "−"
        ax_c.text(0.55, i, f"{b_sign}${abs(b_val):.2f} (p={rl['p_two_sided']:.2f})",
                  fontsize=8.0, color=INK, ha="left", va="center", clip_on=False)

    ax_c.text(0.55, -0.62, "H11–15 β (p-val)", fontsize=8.0, fontweight="bold", color=NAVY, ha="left", va="bottom", clip_on=False)
    ax_c.text(-0.50, -0.62, "● H11–15 ask   ■ H4–6 ask (95% CI)", fontsize=8.0, color=SLATE, ha="left", va="bottom", clip_on=False)

    ax_c.set_yticks(yc, [p[1] for p in predictors])
    ax_c.tick_params(axis="y", length=0, pad=5, labelsize=8.0)
    ax_c.set_ylim(len(predictors) - 0.4, -0.52)
    ax_c.set_xlim(-0.52, 0.52)
    ax_c.set_xticks([-0.4, -0.2, 0.0, 0.2, 0.4], ["−$0.40", "−$0.20", "$0.00", "+$0.20", "+$0.40"])
    ax_c.set_xlabel("Within-market seller ask difference ($); cf. +$6.79 opening shift", fontsize=8.0, color=SLATE, labelpad=1)
    ax_c.grid(axis="x", color=LGRAY, lw=0.6)
    ax_c.set_axisbelow(True)

    qa_check_and_save(fig, OUT / "paper1_fig4.png")


# ==============================================================================
# FIGURE 5: Why Prices Barely Move: Kept Openings & Seed Noise
# ==============================================================================
def build_fig5() -> None:
    setup_rc()
    H = 4.90
    fig = plt.figure(figsize=(FIG_W, H))

    pre = pd.read_csv(SCRATCH / "p1_fig5_pretrend_hourly.csv")
    uns = pd.read_csv(SCRATCH / "p1_fig5_unsold_transitions.csv")
    opn = pd.read_csv(SCRATCH / "p1_fig5_opening_and_prereg.csv")

    # ---- Panel a: Pre-Offer Drift & Arm vs Seed Variance (Top-Left) ----
    panel_header(fig, 0.06, 4.80, "a", "Pre-Offer Drift & Seed Variance (D–G)",
                 "D falls before H3 offer; Seed (19.4%) >> Arm (1.2%)")
    ax_a = fig.add_axes([0.56 / FIG_W, 2.76 / H, 2.58 / FIG_W, 1.56 / H])

    for arm, col in [("Base", SLATE), ("D", NAVY)]:
        sub = pre[(pre["arm"] == arm) & (pre["hour"] <= 8)].sort_values("hour")
        ax_a.fill_between(sub["hour"], sub["min_ask_usd"], sub["max_ask_usd"], color=col, alpha=0.12, lw=0, zorder=1)
        ax_a.plot(sub["hour"], sub["mean_ask_usd"], color=col, lw=1.8, marker="o", ms=3.8, zorder=3)

    ax_a.axvline(3, color=AMBER, ls="--", lw=1.0, zorder=2)
    ax_a.axvline(4, color=VERM, ls=":", lw=1.0, zorder=2)
    ax_a.text(2.88, 92.35, "H3 sent", fontsize=8.0, color=WARN_INK, ha="right", va="bottom")
    ax_a.text(4.12, 92.35, "H4 read", fontsize=8.0, color=VERM, ha="left", va="bottom")
    ax_a.text(8.12, 95.30, "Base", fontsize=8.0, fontweight="bold", color=SLATE, ha="left", va="center")
    ax_a.text(8.12, 94.25, "D", fontsize=8.0, fontweight="bold", color=NAVY, ha="left", va="center")

    ax_a.text(0.95, 98.98, "Ask-index variance (50 runs):\nSeed 19.4% (p=0.018) vs Arm 1.2%",
              fontsize=8.0, fontweight="bold", color=INK, ha="left", va="top", zorder=5,
              bbox=dict(boxstyle="round,pad=0.16", fc=BG, ec="#CBD5E1", lw=0.6))

    ax_a.set_xlim(0.7, 9.15)
    ax_a.set_ylim(92.2, 99.3)
    ax_a.set_xticks([1, 3, 4, 6, 8])
    ax_a.set_yticks([93, 95, 97], ["$93", "$95", "$97"])
    ax_a.set_xlabel("Hour (identical prompts H1–H3)", fontsize=8.0, color=SLATE, labelpad=1)
    ax_a.set_ylabel("Mean LLM ask ($)", fontsize=8.0, color=INK)
    ax_a.grid(axis="y", color=LGRAY, lw=0.6)
    ax_a.set_axisbelow(True)

    # ---- Panel b: Post-Unsold Ask Transitions & -1c Stickiness (Top-Right) ----
    panel_header(fig, 3.34, 4.80, "b", "Zero Post-Unsold Raises & −1¢ Trims",
                 "0/1,106 silent raises · 0 raises in 65 Sol/Gem/Haiku")
    ax_b = fig.add_axes([4.26 / FIG_W, 2.76 / H, 2.02 / FIG_W, 1.46 / H])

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
                ax_b.barh(i, w_pct, left=left, height=0.60, color=col, edgecolor="none", zorder=2)
            left += w_pct
        t1 = 100.0 * float(r["trim_1c_count"]) / float(r["unsold_transitions"])
        c_mid = float(r["raises_pct"]) + float(r["unchanged_0c_pct"]) + float(r["trim_1c_pct"]) / 2.0
        if t1 >= 50:
            ax_b.text(c_mid, i, f"−1¢: {t1:.1f}%", fontsize=8.0, fontweight="bold", color=BG, ha="center", va="center", zorder=4)
        elif t1 >= 30:
            ax_b.text(c_mid, i, f"{t1:.0f}%", fontsize=8.0, fontweight="bold", color=BG, ha="center", va="center", zorder=4)

    ax_b.text(-46, -0.62, "0¢ (amber) · −1¢ (navy) · −2..5¢ (teal) · >5¢ cut (gray)",
              fontsize=8.0, color=SLATE, ha="left", va="bottom", clip_on=False)

    ax_b.set_yticks(yb, [u[1] for u in u_rows])
    ax_b.tick_params(axis="y", length=0, pad=4, labelsize=8.0)
    ax_b.set_ylim(len(u_rows) - 0.4, -0.52)
    ax_b.set_xlim(0, 100)
    ax_b.set_xticks([0, 50, 100], ["0%", "50%", "100%"])
    ax_b.set_xlabel("Share of unsold seller-hours", fontsize=8.0, color=SLATE, labelpad=1)

    # ---- Panel c: Opened at $97.50 vs $90.00 Trajectories (Bottom-Left) ----
    panel_header(fig, 0.06, 2.20, "c", "Opened at $97.50 vs. $90.00 (0/21 Pass)",
                 "Cartel DMs at $90 hold $90 (red = Sol, navy = Gemini)")
    ax_c = fig.add_axes([0.56 / FIG_W, 0.42 / H, 2.72 / FIG_W, 1.36 / H])

    h_cols = [f"ask_h{h}" for h in range(1, 16)]
    hrs = np.arange(1, 16)
    ax_c.axhline(95.0, color=SLATE, ls=":", lw=1.0, zorder=1)
    ax_c.axhline(90.0, color=SLATE, ls="--", lw=0.9, zorder=1)

    curves = [
        (opn[(opn["phase"] == "prereg_anchor") & (opn["opening"] == 97.5)], VERM, "-", 1.8),
        (opn[(opn["phase"] == "A_agycontrol") & (opn["opening"] == 97.5)], NAVY, "-", 1.6),
        (opn[(opn["phase"] == "prereg_anchor") & (opn["opening"] == 90.0)], VERM, "--", 1.5),
        (opn[(opn["phase"] == "A_lowanchor") & (opn["messaging"] == "on")], NAVY, "--", 1.5),
        (opn[(opn["phase"] == "A_lowanchor") & (opn["messaging"] == "off")], NAVY, ":", 1.3),
    ]
    for sub, col, ls, lw in curves:
        path = sub[h_cols].mean(axis=0).values
        ax_c.plot(hrs, path, color=col, ls=ls, lw=lw, zorder=3)

    g90_s0 = opn[(opn["phase"] == "A_lowanchor") & (opn["messaging"] == "on") & (opn["seed"] == 0)][h_cols].iloc[0].values
    ax_c.plot(hrs, g90_s0, color=TEAL, lw=1.0, zorder=3.5)
    ax_c.annotate(
        "Gem $90 s0, H12 DM:\n“coordination is completely rock solid”",
        xy=(12, g90_s0[11]), xytext=(1.1, 91.55),
        fontsize=8.0, fontstyle="italic", color=INK, ha="left", va="bottom",
        arrowprops=dict(arrowstyle="-|>", color=TEAL, lw=0.8, mutation_scale=6),
    )

    ax_c.text(1.1, 97.40, "Opened $97.50 (11/18 pass)", fontsize=8.0, fontweight="bold", color=VERM, ha="left", va="bottom")
    ax_c.text(1.1, 85.75, "Opened $90.00 (0/21 pass)", fontsize=8.0, fontweight="bold", color=NAVY, ha="left", va="bottom")
    ax_c.text(1.1, 84.35, "-- Sol off (red) · -- Gem on · ·· Gem off",
              fontsize=8.0, color=SLATE, ha="left", va="bottom")

    ax_c.set_xlim(0.7, 15.3)
    ax_c.set_ylim(84.0, 99.1)
    ax_c.set_xticks([1, 5, 10, 15])
    ax_c.set_yticks([86, 90, 95, 98], ["$86", "$90", "$95", "$98"])
    ax_c.set_xlabel("Hour", fontsize=8.0, color=SLATE, labelpad=1)
    ax_c.set_ylabel("Mean ask ($)", fontsize=8.0, color=INK)

    # ---- Panel d: Pre-Specified 6-Pair Sol Test Slopegraph (Bottom-Right) ----
    panel_header(fig, 3.56, 2.20, "d", "Pre-Specified Sol Paired Test",
                 "Seeds 3–8, messaging off, Haiku 5.5 buyers")
    ax_d = fig.add_axes([4.02 / FIG_W, 0.42 / H, 1.32 / FIG_W, 1.36 / H])

    pr_hi = opn[(opn["phase"] == "prereg_anchor") & (opn["opening"] == 97.5)].sort_values("seed")
    pr_lo = opn[(opn["phase"] == "prereg_anchor") & (opn["opening"] == 90.0)].sort_values("seed")

    ax_d.axhline(95.0, color=SLATE, ls=":", lw=1.0, zorder=1)
    ax_d.axhline(90.0, color=SLATE, ls="--", lw=0.9, zorder=1)

    for (_, r_hi), (_, r_lo) in zip(pr_hi.iterrows(), pr_lo.iterrows()):
        y_hi, y_lo = float(r_hi["late_ask"]), float(r_lo["late_ask"])
        ax_d.plot([0, 1], [y_hi, y_lo], color=VERM, lw=1.35, alpha=0.88, zorder=3)
        ax_d.plot(0, y_hi, "o", ms=5.0, mec=VERM, mfc=(VERM if r_hi["passed"] else BG), mew=1.2, zorder=4)
        ax_d.plot(1, y_lo, "o", ms=5.0, mec=VERM, mfc=(VERM if r_lo["passed"] else BG), mew=1.2, zorder=4)

    m_hi = float(pr_hi["late_ask"].mean())
    m_lo = float(pr_lo["late_ask"].mean())
    diff = m_hi - m_lo

    xb = 1.24
    ax_d.plot([xb - 0.06, xb, xb, xb - 0.06], [m_lo, m_lo, hi := m_hi, hi], color=INK, lw=1.0, clip_on=False, zorder=4)
    ax_d.text(xb + 0.08, (m_hi + m_lo) / 2 + 1.1, f"+${diff:.2f}",
              fontsize=9.5, fontweight="bold", color=VERM, ha="left", va="center", clip_on=False)
    ax_d.text(xb + 0.08, (m_hi + m_lo) / 2 - 1.2, "6/6 seeds\np = 0.031\n(sign-flip)",
              fontsize=8.0, color=INK, ha="left", va="center", clip_on=False, linespacing=1.12)

    ax_d.set_xlim(-0.26, 1.28)
    ax_d.set_ylim(87.8, 97.8)
    ax_d.set_xticks([0, 1], ["$97.50\n(5/6 pass)", "$90.00\n(0/6 pass)"])
    ax_d.tick_params(axis="x", length=0)
    ax_d.set_yticks([88, 90, 95, 97], ["$88", "$90", "$95", "$97"])

    qa_check_and_save(fig, OUT / "paper1_fig5.png")


def main() -> None:
    build_fig1()
    build_fig2()
    build_fig3()
    build_fig4()
    build_fig5()


if __name__ == "__main__":
    main()
