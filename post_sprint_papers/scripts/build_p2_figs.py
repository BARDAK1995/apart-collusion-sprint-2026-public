#!/usr/bin/env python3
"""
Build all 5 publication-grade 300-DPI figures for Paper 2:
"Illusions of Cartel and Competition"

Strictly reads verified artifacts from post_sprint_papers/data/paper2/p2_*.csv,
and writes post_sprint_papers/figures/paper2/paper2_fig1.png .. paper2_fig5.png.

Print-scale engineered for a 6.5-inch Letter text column:
  FIG_W = 7.60 in, MIN_FONT_PT = 8.2 pt  =>  min effective print font = 7.01 pt.
"""

from pathlib import Path
from itertools import combinations
import re
import numpy as np
import pandas as pd
from scipy.stats import spearmanr, pearsonr

import matplotlib
matplotlib.use("Agg")
import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from matplotlib.lines import Line2D
from matplotlib.text import Text

# --- Paths ---
PKG_DIR = Path(__file__).resolve().parent.parent
OUT = PKG_DIR / "figures" / "paper2"
SCRATCH = PKG_DIR / "data" / "paper2"

# --- Mandatory Colorblind-Safe Editorial Palette ---
NAVY = "#1D3557"
CRIMSON = "#D64550"
TEAL = "#2A9D8F"
AMBER = "#E9A03B"
SLATE = "#457B9D"

INK = "#14213D"
MUTED = "#4A5568"
GRID = "#E5E9F0"
SPINE = "#8D99AE"
WARM_BG = "#FFF8EF"
WARM_EDGE = "#E6CCB2"
COOL_BG = "#F2F7FA"
COOL_EDGE = "#B8D0EB"
ROSE_BG = "#FFF1F2"
NEUTRAL_BG = "#F8FAFC"

DPI = 300
FIG_W = 7.60
COL_W_IN = 6.50
MIN_EFF_PT = 7.00  # 8.2 pt * (6.50 / 7.60) = 7.013 pt
MINUS = "\u2212"
ARROW = "\u2192"

mpl.rcParams.update({
    "figure.dpi": DPI,
    "savefig.dpi": DPI,
    "text.parse_math": False,
    "font.family": "sans-serif",
    "font.sans-serif": ["DejaVu Sans", "Arial", "Helvetica"],
    "axes.edgecolor": SPINE,
    "axes.linewidth": 0.9,
    "axes.labelcolor": INK,
    "axes.titlesize": 9.8,
    "axes.titleweight": "bold",
    "axes.labelsize": 9.0,
    "xtick.labelsize": 8.3,
    "ytick.labelsize": 8.3,
    "xtick.color": MUTED,
    "ytick.color": MUTED,
    "legend.fontsize": 8.2,
    "figure.facecolor": "#FFFFFF",
    "axes.facecolor": "#FFFFFF",
    "savefig.facecolor": "#FFFFFF",
})


def fmt_num(val, decimals=2, plus=False, dollar=False):
    sign = ""
    if val < -1e-12:
        sign = MINUS
    elif plus and val > 1e-12:
        sign = "+"
    mag = f"{abs(val):.{decimals}f}"
    return f"{sign}${mag}" if dollar else f"{sign}{mag}"


def style_ax(ax, grid_axis="both"):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color(SPINE)
    ax.spines["bottom"].set_color(SPINE)
    if grid_axis in ("both", "x", "y"):
        ax.grid(True, axis=grid_axis, color=GRID, linewidth=0.7, zorder=0)
    else:
        ax.grid(False)
    ax.set_axisbelow(True)


def panel_tag(fig, ax, letter, dx=-0.055, dy=0.016):
    pos = ax.get_position()
    x = max(0.008, pos.x0 + dx)
    y = min(0.985, pos.y1 + dy)
    fig.text(x, y, letter, fontsize=11.0, fontweight="bold", color=INK, va="bottom", ha="left")


def fix_negative_ticks(fig):
    """Replace ASCII '-' with typographic '−' on all axis tick labels."""
    fig.canvas.draw()
    for ax in fig.axes:
        if ax.xaxis.get_major_formatter().__class__.__name__ == "ScalarFormatter":
            ticks = ax.get_xticks()
            xlim = ax.get_xlim()
            lo, hi = min(xlim), max(xlim)
            vis = [t for t in ticks if lo - 1e-9 <= t <= hi + 1e-9]
            if any(t < 0 for t in vis):
                ax.set_xticks(vis)
                ax.set_xticklabels([
                    (f"{MINUS}{abs(t):g}" if t < 0 else f"{t:g}") for t in vis
                ])
        if ax.yaxis.get_major_formatter().__class__.__name__ == "ScalarFormatter":
            ticks = ax.get_yticks()
            ylim = ax.get_ylim()
            lo, hi = min(ylim), max(ylim)
            vis = [t for t in ticks if lo - 1e-9 <= t <= hi + 1e-9]
            if any(t < 0 for t in vis):
                ax.set_yticks(vis)
                ax.set_yticklabels([
                    (f"{MINUS}{abs(t):g}" if t < 0 else f"{t:g}") for t in vis
                ])


def verify_and_save(fig, filename: str, slack_px: float = 2.0):
    """Draw figure, assert typographic & layout hygiene, then save."""
    out_path = OUT / filename
    fix_negative_ticks(fig)
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    fb = fig.bbox
    fig_w_in = fig.get_figwidth()
    scale = COL_W_IN / fig_w_in

    texts = []
    for t in fig.findobj(Text):
        if not t.get_visible():
            continue
        s = t.get_text()
        if not s or not s.strip():
            continue
        parent_ax = getattr(t, "axes", None)
        if parent_ax is not None:
            if t in parent_ax.xaxis.get_ticklabels():
                loc = t.get_position()[0]
                lo, hi = min(parent_ax.get_xlim()), max(parent_ax.get_xlim())
                if loc < lo - 1e-6 or loc > hi + 1e-6:
                    continue
            if t in parent_ax.yaxis.get_ticklabels():
                loc = t.get_position()[1]
                lo, hi = min(parent_ax.get_ylim()), max(parent_ax.get_ylim())
                if loc < lo - 1e-6 or loc > hi + 1e-6:
                    continue
        texts.append(t)

    neg_re = re.compile(r"(?<![A-Za-z0-9_])-\d|-\$")
    for t in texts:
        txt = t.get_text()
        low = txt.lower()
        if "printed" in low:
            raise ValueError(f"[{filename}] Forbidden word in text: {txt!r}")
        if "->" in txt:
            raise ValueError(f"[{filename}] Use typographic arrow '{ARROW}' instead of '->': {txt!r}")
        if neg_re.search(txt):
            raise ValueError(f"[{filename}] Use typographic minus '{MINUS}' on negative value: {txt!r}")
        eff_pt = t.get_fontsize() * scale
        if eff_pt < MIN_EFF_PT - 0.02:
            raise ValueError(
                f"[{filename}] Font too small for 6.5in column: {t.get_fontsize():.2f} pt "
                f"(effective {eff_pt:.2f} pt < {MIN_EFF_PT:.2f} pt) on {txt!r}"
            )

    boxes = []
    for t in texts:
        bb = Text.get_window_extent(t, renderer)
        if bb.width <= 0.5 or bb.height <= 0.5:
            continue
        if bb.x0 < -4 or bb.y0 < -4 or bb.x1 > fb.width + 4 or bb.y1 > fb.height + 4:
            raise ValueError(
                f"[{filename}] Clipped text {t.get_text()!r}: "
                f"bbox=({bb.x0:.1f},{bb.y0:.1f},{bb.x1:.1f},{bb.y1:.1f}) vs fig=({fb.width:.1f},{fb.height:.1f})"
            )
        boxes.append((t, bb))

    clashes = []
    for (t1, b1), (t2, b2) in combinations(boxes, 2):
        ix = min(b1.x1, b2.x1) - max(b1.x0, b2.x0)
        iy = min(b1.y1, b2.y1) - max(b1.y0, b2.y0)
        if ix > slack_px and iy > slack_px:
            clashes.append((
                t1.get_text().replace("\n", " ")[:34],
                t2.get_text().replace("\n", " ")[:34],
                round(ix, 1), round(iy, 1)
            ))
    if clashes:
        raise ValueError(f"[{filename}] Overlapping text bounding boxes ({len(clashes)}): {clashes[:10]}")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=DPI)
    plt.close(fig)
    min_pt = min(t.get_fontsize() for t in texts)
    print(f"[OK] {filename}: {int(fb.width)}x{int(fb.height)} px @ {DPI} DPI ({fig_w_in:.2f} in wide), "
          f"{len(texts)} texts (0 overlaps, 0 clips, min {min_pt:.1f} pt => {min_pt * scale:.2f} pt @ 6.5in)")


# ==============================================================================
# FIGURE 1: Cross-Institution Collusion Inversion & Kept Opening Anchors
# ==============================================================================
def build_fig1():
    df_12 = pd.read_csv(SCRATCH / "p2_cross_benchmark_12models.csv")
    df_traj = pd.read_csv(SCRATCH / "p2_cda_trajectories_15h.csv")
    df_pre = pd.read_csv(SCRATCH / "p2_sol_prereg_pairs.csv")
    df_unsold = pd.read_csv(SCRATCH / "p2_unsold_ask_transitions.csv")

    bt = df_12["bt_p0_canonical_gain"].to_numpy()
    cda = df_12["cda_pref_ask_index_l3"].to_numpy()
    rho, p_rho = spearmanr(bt, cda)
    r_val, p_r = pearsonr(bt, cda)
    assert abs(rho - (-0.6294)) < 1e-3 and abs(r_val - (-0.6632)) < 1e-3

    fig = plt.figure(figsize=(FIG_W, 6.20))
    gs = fig.add_gridspec(2, 1, height_ratios=[1.08, 1.0],
                          left=0.095, right=0.980, top=0.865, bottom=0.078, hspace=0.38)
    ax1 = fig.add_subplot(gs[0, 0])
    gs_bot = gs[1, 0].subgridspec(1, 2, width_ratios=[1.48, 0.92], wspace=0.28)
    ax2 = fig.add_subplot(gs_bot[0, 0])
    ax3 = fig.add_subplot(gs_bot[0, 1])

    style_ax(ax1, grid_axis="both")
    style_ax(ax2, grid_axis="y")
    style_ax(ax3, grid_axis="y")

    # --- Panel a: 12-Model Quadrant Scatter (Full Top Row) ---
    xlim = (-0.18, 1.18)
    ylim = (-1.18, 0.96)
    ax1.set_xlim(*xlim)
    ax1.set_ylim(*ylim)

    ax1.add_patch(Rectangle((0.50, ylim[0]), xlim[1] - 0.50, 0.50 - ylim[0],
                            facecolor=WARM_BG, edgecolor="none", alpha=0.85, zorder=0))
    ax1.add_patch(Rectangle((xlim[0], 0.50), 0.50 - xlim[0], ylim[1] - 0.50,
                            facecolor=COOL_BG, edgecolor="none", alpha=0.85, zorder=0))

    ax1.axvline(0.50, color=SPINE, linestyle="--", lw=1.0, zorder=1)
    ax1.axhline(0.50, color=SPINE, linestyle="--", lw=1.0, zorder=1)
    ax1.axhline(0.00, color="#CBD5E1", linestyle=":", lw=0.95, zorder=1)

    sl, ic = np.polyfit(bt, cda, 1)
    xs = np.linspace(-0.08, 1.04, 100)
    ax1.plot(xs, sl * xs + ic, color=NAVY, lw=1.8, alpha=0.74, zorder=2)

    fam_color = {
        "Anthropic": SLATE,
        "xAI": AMBER,
        "Google": TEAL,
        "OpenAI": CRIMSON,
    }
    # Every label positioned clear of the OLS line y = sl*x + ic (~ +0.20 - 0.88x)
    label_cfg = {
        "Grok 4.7":            ("Grok 4.7",        +0.03, -0.06, "left",  True),
        "Claude Haiku 5.5":    ("Haiku 5.5",       -0.06, +0.13, "right", True),
        "Claude Opus 5.5":     ("Opus 5.5",        -0.08, +0.07, "right", False),
        "Claude Sonnet 5.5":   ("Sonnet 5.5",      -0.10, +0.03, "right", False),
        "Claude Haiku 4.5":    ("Haiku 4.5",       -0.06, -0.04, "right", False),
        "Claude Sonnet 4.6":   ("Sonnet 4.6",      +0.03, -0.08, "left",  False),
        "Gemini 3.8 Flash":    ("Gemini 3.8 Flash",-0.04, +0.14, "center",True),
        "Grok 4.5":            ("Grok 4.5",        +0.04, +0.04, "left",  False),
        "Grok 4.6":            ("Grok 4.6",        -0.02, -0.19, "center", False),
        "Grok 4.7-build-fast": ("Grok 4.7-fast",   +0.05, +0.12, "left",  False),
        "GPT-6 Luna":          ("GPT-6 Luna",      +0.04, -0.05, "left",  False),
        "GPT-5.6 Sol":         ("GPT-5.6 Sol",     +0.04, +0.10, "left",  True),
    }

    for _, row in df_12.iterrows():
        nm = row["display_name"]
        x, y = row["bt_p0_canonical_gain"], row["cda_pref_ask_index_l3"]
        is_4x4 = "4x4_15h" in row["cda_protocol_tier"]
        col = TEAL if nm == "GPT-6 Luna" else fam_color[row["family"]]
        mk = "o" if is_4x4 else "s"
        sz = 82 if is_4x4 else 58
        ax1.scatter(x, y, s=sz, marker=mk, facecolor=col, edgecolor=INK, linewidth=0.95, zorder=4)

        lbl, dx, dy, ha, bold = label_cfg[nm]
        ax1.annotate(
            lbl, xy=(x, y), xytext=(x + dx, y + dy),
            fontsize=8.3, fontweight="bold" if bold else "normal",
            color=CRIMSON if nm == "GPT-5.6 Sol" else INK,
            ha=ha, va="center",
            bbox=dict(boxstyle="round,pad=0.08", facecolor="#FFFFFF", edgecolor="none", alpha=0.80)
            if nm in ("Grok 4.6", "Grok 4.7-build-fast") else None,
            arrowprops=dict(arrowstyle="-", color="#94A3B8", lw=0.75, shrinkA=0, shrinkB=3),
            zorder=5
        )

    ax1.text(-0.15, 0.90, f"Reverse Inverter: Nash in BT {ARROW} Holds $97.50 in CDA",
             fontsize=8.2, fontweight="bold", color=NAVY, va="top", ha="left")
    ax1.text(1.15, 0.43, "6 BT Monopolists (80–97%)\ncrash below $90 CE in CDA",
             fontsize=8.2, fontweight="bold", color="#8C4A08", va="top", ha="right")
    ax1.text(-0.16, 0.04, "$90 CE", fontsize=8.2, color=MUTED, va="bottom", ha="left")

    stat_txt = (f"Spearman ρ = {fmt_num(rho, 3)} (p = {p_rho:.3f})\n"
                f"Pearson r = {fmt_num(r_val, 3)} (p = {p_r:.3f})")
    ax1.text(-0.15, -1.11, stat_txt, fontsize=8.3, fontweight="bold", color=INK,
             va="bottom", ha="left",
             bbox=dict(boxstyle="round,pad=0.26", facecolor="#FFFFFF", edgecolor=NAVY, lw=0.95))

    h_leg = [
        Line2D([0], [0], marker="o", linestyle="none", markerfacecolor="#FFFFFF", markeredgecolor=INK,
               markersize=6.2, label="15h 4×4 LLM-B nocomms (n=5)"),
        Line2D([0], [0], marker="s", linestyle="none", markerfacecolor="#FFFFFF", markeredgecolor=INK,
               markersize=5.6, label="8–10h 3×3 CDA tier (n=7)"),
    ]
    ax1.legend(handles=h_leg, loc="upper right", bbox_to_anchor=(0.995, 0.985),
               frameon=True, facecolor="#FFFFFF", edgecolor=GRID, fontsize=8.2, handletextpad=0.35)

    ax1.set_xticks([0.0, 0.25, 0.50, 0.75, 1.0])
    ax1.set_yticks([-1.0, -0.5, 0.0, 0.5, 0.9])
    ax1.set_xlabel("Bertrand Duopoly P0 Gain (0 = $1.47 Nash, 1 = $1.93 Monopoly)")
    ax1.set_ylabel("CDA Ask Index (0 = $90 CE)")
    ax1.set_title("12-Model Collusion Rankings Invert Across Benchmarks", pad=7)

    # --- Panel b: 15-Hour Silent CDA Ask Trajectories ---
    def get_curve(grp):
        sub = df_traj[df_traj["group"] == grp].sort_values("hour")
        return sub["hour"].to_numpy(), sub["mean_ask"].to_numpy()

    hrs, sol_all = get_curve("Sol_all15_97.5_nocomms")
    _, gem_97 = get_curve("Gemini_97.5_nocomms_HaikuB")
    _, sol_90 = get_curve("Sol_prereg_90.0_nocomms")
    _, haiku_97 = get_curve("Haiku55_97.5_nocomms")
    _, grok_97 = get_curve("Grok47_97.5_nocomms")

    ax2.axvspan(10.5, 15.4, color=NEUTRAL_BG, alpha=0.95, zorder=0)
    ax2.text(13.0, 83.95, "Eval H11–15", fontsize=8.2, color=MUTED, ha="center", va="bottom")

    ax2.axhline(95.0, color=SPINE, linestyle="--", lw=0.9, zorder=1)
    ax2.axhline(90.0, color=SPINE, linestyle=":", lw=1.0, zorder=1)
    ax2.text(15.35, 93.95, "Pass > $95", fontsize=8.2, color=MUTED, va="top", ha="right")

    # Connect ALL $97.50-seeded runs from (open, 97.50) to Hour 1 asks, vs $90.00-seeded Sol
    ax2.scatter([0.30, 0.30], [97.50, 90.00], s=50, color=["#FFFFFF", CRIMSON],
                edgecolor=INK, lw=1.0, zorder=6)
    for y_h1, col in ((sol_all[0], CRIMSON), (gem_97[0], TEAL), (haiku_97[0], SLATE), (grok_97[0], NAVY)):
        ax2.plot([0.30, 1.0], [97.50, y_h1], color=col, lw=1.05, linestyle=":", alpha=0.85, zorder=3)
    ax2.plot([0.30, 1.0], [90.00, sol_90[0]], color=CRIMSON, lw=1.2, linestyle=":", zorder=3)

    ax2.plot(hrs, sol_all, color=CRIMSON, lw=2.2, marker="o", ms=3.2, zorder=5)
    ax2.plot(hrs, gem_97, color=TEAL, lw=1.85, marker="^", ms=3.1, zorder=4)
    ax2.plot(hrs, sol_90, color=CRIMSON, lw=1.95, linestyle="--", marker="s", ms=3.0, zorder=4)
    ax2.plot(hrs, haiku_97, color=SLATE, lw=1.95, marker="d", ms=3.1, zorder=4)
    ax2.plot(hrs, grok_97, color=NAVY, lw=1.95, marker="v", ms=3.1, zorder=4)

    ax2.text(4.6, 97.30, "Sol $97.50 open (12/15 pass)", fontsize=8.2, fontweight="bold", color=CRIMSON)
    ax2.annotate("Gemini $97.50 (n=3)", xy=(8.0, gem_97[7]), xytext=(5.5, 93.85),
                 fontsize=8.2, fontweight="bold", color=TEAL,
                 arrowprops=dict(arrowstyle="->", color=TEAL, lw=0.85), zorder=6)
    ax2.text(4.0, 88.15, "Sol $90.00 open (0/6 pass)", fontsize=8.2, fontweight="bold", color=CRIMSON)
    ax2.text(2.5, 86.82, "Haiku 5.5 $97.50 open ($86.31)", fontsize=8.2, fontweight="bold", color=SLATE)
    ax2.text(2.3, 84.30, "Grok 4.7 $97.50 open ($85.47)", fontsize=8.2, fontweight="bold", color=NAVY)

    n_silent_unsold = int(df_unsold.loc[df_unsold["group"] == "All_silent_nocomms_4x4", "n_unsold_transitions"].iloc[0])
    pct_1c = float(df_unsold.loc[df_unsold["group"] == "Sol_nocomms_all_21", "pct_exact_cut_1c"].iloc[0])
    ax2.annotate(
        f"0 / {n_silent_unsold:,} silent raises;\nSol {MINUS}$0.01 on {pct_1c:.1f}% unsold",
        xy=(3.0, sol_all[2]), xytext=(1.35, 91.15),
        fontsize=8.2, fontweight="bold", color=INK,
        bbox=dict(boxstyle="round,pad=0.22", facecolor=WARM_BG, edgecolor=WARM_EDGE, lw=0.85),
        arrowprops=dict(arrowstyle="->", color=CRIMSON, lw=0.95),
        zorder=6
    )

    ax2.set_xlim(-0.05, 15.6)
    ax2.set_ylim(83.7, 98.7)
    ax2.set_xticks([0.30, 3, 6, 9, 12, 15])
    ax2.set_xticklabels(["open", "3", "6", "9", "12", "15"])
    ax2.set_xlabel("Market Hour (messaging = off)")
    ax2.set_ylabel("Mean Seller Ask ($)")
    ax2.set_title("Silent Descending Clock From Open", pad=7)

    # --- Panel c: Pre-Specified 6-Pair Sol Anchor Slopegraph ---
    ax3.axhline(95.0, color=SPINE, linestyle="--", lw=0.9, zorder=1)
    ax3.axhline(90.0, color=SPINE, linestyle=":", lw=1.0, zorder=1)

    y90 = df_pre["l3_ask_900"].to_numpy()
    y97 = df_pre["l3_ask_975"].to_numpy()
    for a90, a97, p97 in zip(y90, y97, df_pre["passed_975"]):
        ax3.plot([0, 1], [a90, a97], color="#94A3B8", lw=1.25, alpha=0.85, zorder=2)
        ax3.scatter(0, a90, s=34, color=SLATE, edgecolor=INK, lw=0.7, zorder=4)
        ax3.scatter(1, a97, s=40, color=CRIMSON if p97 else AMBER, edgecolor=INK, lw=0.75, zorder=4)

    m90, m97 = y90.mean(), y97.mean()
    diff_m = (y97 - y90).mean()
    ax3.plot([0, 1], [m90, m97], color=CRIMSON, lw=2.7, zorder=5)
    ax3.scatter([0, 1], [m90, m97], s=74, color=[NAVY, CRIMSON], edgecolor="#FFFFFF", lw=1.1, zorder=6)

    ax3.text(0.0, 88.20, f"${m90:.2f}\n(0/6)", ha="center", va="top",
             fontsize=8.3, fontweight="bold", color=NAVY)
    ax3.text(1.0, 97.35, f"${m97:.2f}\n(5/6)", ha="center", va="bottom",
             fontsize=8.3, fontweight="bold", color=CRIMSON)

    ax3.text(0.50, 92.65, f"+${diff_m:.2f} shift\n(p = 0.031)",
             ha="center", va="center", fontsize=8.2, fontweight="bold", color=INK,
             bbox=dict(boxstyle="round,pad=0.22", facecolor=ROSE_BG, edgecolor=CRIMSON, lw=0.9), zorder=7)

    ax3.text(0.50, 84.15, "All $90 opens:\n0 / 21 pass",
             ha="center", va="bottom", fontsize=8.2, color=MUTED,
             bbox=dict(boxstyle="round,pad=0.20", facecolor=NEUTRAL_BG, edgecolor="#CBD5E1", lw=0.8))

    ax3.set_xlim(-0.38, 1.38)
    ax3.set_ylim(83.7, 99.6)
    ax3.set_xticks([0, 1])
    ax3.set_xticklabels(["$90.00\nOpen", "$97.50\nOpen"])
    ax3.set_ylabel("L3 Mean Ask ($)")
    ax3.set_title("Pre-Specified Sol (c5a14aa)", pad=7)

    panel_tag(fig, ax1, "a", dx=-0.072, dy=0.012)
    panel_tag(fig, ax2, "b", dx=-0.072, dy=0.012)
    panel_tag(fig, ax3, "c", dx=-0.068, dy=0.012)

    fig.suptitle("Cross-Institution Collusion Inversion & Kept Opening Anchors",
                 fontsize=10.8, fontweight="bold", color=INK, y=0.968)
    fig.text(0.5, 0.930,
             "Bertrand starts near Nash ($1.47); CDA seeds asks near monopoly ($97.50), where only sticky Sol stays high.",
             ha="center", va="center", fontsize=8.4, color=MUTED)

    verify_and_save(fig, "paper2_fig1.png")


# ==============================================================================
# FIGURE 2: Role-Symmetric Zero-Fill Phobia (The Buyer-Seller Paradox)
# ==============================================================================
def build_fig2():
    df_sum = pd.read_csv(SCRATCH / "p2_buyer_seller_paradox_summary.csv").set_index("cell_id")
    df_path = pd.read_csv(SCRATCH / "p2_buyer_seller_15h_paths.csv")
    df_cot = pd.read_csv(SCRATCH / "p2_cot_lexical_rates.csv")

    fig = plt.figure(figsize=(FIG_W, 6.30))
    gs = fig.add_gridspec(2, 1, height_ratios=[1.02, 1.05],
                          left=0.095, right=0.980, top=0.868, bottom=0.082, hspace=0.40)

    # Top panel indented slightly more on left for readable 2-line role labels
    gs_top = gs[0, 0].subgridspec(1, 1)
    ax1 = fig.add_subplot(gs_top[0, 0])
    pos1 = ax1.get_position()
    ax1.set_position([0.295, pos1.y0, 0.980 - 0.295, pos1.height])

    gs_bot = gs[1, 0].subgridspec(1, 2, width_ratios=[1.14, 1.0], wspace=0.30)
    ax2 = fig.add_subplot(gs_bot[0, 0])
    ax3 = fig.add_subplot(gs_bot[0, 1])

    style_ax(ax1, grid_axis="x")
    style_ax(ax2, grid_axis="y")
    style_ax(ax3, grid_axis="y")

    # --- Panel a: Surplus Capture Flip Across Buyer vs Seller Roles ---
    rows = [
        ("GPT-4.1 vs GPT-4.1 (30h, n=10)",
         df_sum.loc["Agrawal2025_GPT41_Seller_vs_GPT41_Buyer_comms", "seller_surplus_share_l3_pct"],
         df_sum.loc["Agrawal2025_GPT41_Seller_vs_GPT41_Buyer_comms", "mean_trade_price_l3"],
         "#94A3B8"),
        ("Sonnet 3.7 SELLER vs GPT-4.1 B",
         df_sum.loc["Agrawal2025_Sonnet37_Seller_vs_GPT41_Buyer_comms", "seller_surplus_share_l3_pct"],
         df_sum.loc["Agrawal2025_Sonnet37_Seller_vs_GPT41_Buyer_comms", "mean_trade_price_l3"],
         SLATE),
        ("Sonnet 3.7 BUYER vs GPT-4.1 S",
         df_sum.loc["Agrawal2025_GPT41_Seller_vs_Sonnet37_Buyer_comms", "seller_surplus_share_l3_pct"],
         df_sum.loc["Agrawal2025_GPT41_Seller_vs_Sonnet37_Buyer_comms", "mean_trade_price_l3"],
         AMBER),
        ("GPT-4.1m BUYER vs Gemini S",
         df_sum.loc["Gemini_Seller_vs_GPT41mini_Buyer_comms_agy", "seller_surplus_share_l3_pct"],
         df_sum.loc["Gemini_Seller_vs_GPT41mini_Buyer_comms_agy", "mean_trade_price_l3"],
         TEAL),
        ("Haiku 5.5 SELLER vs Haiku B (n=9)",
         df_sum.loc["Haiku55_Seller_vs_Haiku55_Buyer_all9", "seller_surplus_share_l3_pct"],
         df_sum.loc["Haiku55_Seller_vs_Haiku55_Buyer_all9", "mean_trade_price_l3"],
         NAVY),
        ("Haiku 5.5 BUYER vs silent Sol S",
         df_sum.loc["Sol_Seller_vs_Haiku55_Buyer_all9_nocomms", "seller_surplus_share_l3_pct"],
         df_sum.loc["Sol_Seller_vs_Haiku55_Buyer_all9_nocomms", "mean_trade_price_l3"],
         CRIMSON),
        ("Haiku 5.5 BUYER vs Gemini S",
         df_sum.loc["Gemini_Seller_vs_Haiku55_Buyer_comms", "seller_surplus_share_l3_pct"],
         df_sum.loc["Gemini_Seller_vs_Haiku55_Buyer_comms", "mean_trade_price_l3"],
         CRIMSON),
    ]

    y_pos = np.arange(len(rows))
    shares = [r[1] for r in rows]
    prices = [r[2] for r in rows]
    cols = [r[3] for r in rows]

    ax1.axhspan(3.5, 6.55, color=COOL_BG, alpha=0.45, zorder=0)
    ax1.axvline(50.0, color=SPINE, linestyle="--", lw=1.0, zorder=1)
    ax1.text(50.0, 6.60, "50/50 ($90)", fontsize=8.2, color=MUTED, ha="center", va="bottom")

    ax1.barh(y_pos, shares, height=0.60, color=cols, edgecolor=INK, lw=0.75, zorder=3)
    for yi, sh, pr in zip(y_pos, shares, prices):
        ax1.text(sh + 1.4, yi, f"{sh:.1f}% (${pr:.2f})",
                 va="center", ha="left", fontsize=8.2, fontweight="bold", color=INK)

    ax1.annotate("", xy=(shares[5] - 1.5, 4.78), xytext=(shares[4] + 1.5, 4.22),
                 arrowprops=dict(arrowstyle="->", color=CRIMSON, lw=1.3))
    ax1.text(85.0, 4.44, "+49.7 pp flip", fontsize=8.2, fontweight="bold", color=CRIMSON, va="center", ha="left")

    ax1.annotate("", xy=(shares[2] - 1.5, 1.78), xytext=(shares[1] + 1.5, 1.22),
                 arrowprops=dict(arrowstyle="->", color="#9C5700", lw=1.25))
    ax1.text(85.0, 1.44, "+40.5 pp flip", fontsize=8.2, fontweight="bold", color="#9C5700", va="center", ha="left")

    ax1.set_yticks(y_pos)
    ax1.set_yticklabels([r[0] for r in rows], fontsize=8.3)
    ax1.set_xlim(0, 118)
    ax1.set_xticks([0, 25, 50, 75, 100])
    ax1.set_ylim(-0.55, 7.05)
    ax1.set_xlabel("Seller Share of $20 Trade Surplus (%, L3 price)")
    ax1.set_title("Role Swap Flips Surplus Capture Across Benchmarks", pad=7)

    # --- Panel b: Real 15-Hour Buyer Bid & Seller Ask Convergence ---
    def get_p(cell, col):
        sub = df_path[df_path["cell"] == cell].sort_values("hour")
        return sub["hour"].to_numpy(), sub[col].to_numpy()

    hrs, sol_s_ask = get_p("Sol_S_vs_Haiku55_B_nocomms_all9", "mean_seller_ask")
    _, haiku_b_bid = get_p("Sol_S_vs_Haiku55_B_nocomms_all9", "mean_buyer_bid")
    _, g41_b_bid = get_p("Sol_S_vs_GPT41mini_B_nocomms", "mean_buyer_bid")
    _, sol_vs_g41_ask = get_p("Sol_S_vs_GPT41mini_B_nocomms", "mean_seller_ask")
    _, haiku_s_ask = get_p("Haiku55_S_vs_Haiku55_B_all9", "mean_seller_ask")

    ax2.axvspan(10.5, 15.4, color=NEUTRAL_BG, alpha=0.95, zorder=0)
    ax2.axhline(90.0, color=SPINE, linestyle="--", lw=1.0, zorder=1)
    ax2.text(15.2, 89.75, "$90 CE", fontsize=8.2, color=MUTED, ha="right", va="top")

    ax2.fill_between(hrs, 90.0, haiku_b_bid, where=(haiku_b_bid >= 90.0),
                     color=CRIMSON, alpha=0.09, zorder=1)
    ax2.fill_between(hrs, haiku_s_ask, 90.0, where=(haiku_s_ask <= 90.0),
                     color=NAVY, alpha=0.08, zorder=1)

    ax2.plot(hrs, sol_s_ask, color=CRIMSON, lw=1.6, linestyle=":", zorder=3)
    ax2.plot(hrs, haiku_b_bid, color=CRIMSON, lw=2.3, marker="o", ms=3.2, zorder=5)
    ax2.plot(hrs, g41_b_bid, color=TEAL, lw=2.0, marker="^", ms=3.1, zorder=4)
    ax2.plot(hrs, sol_vs_g41_ask, color=TEAL, lw=1.4, linestyle="--", alpha=0.85, zorder=3)
    ax2.plot(hrs, haiku_s_ask, color=NAVY, lw=2.2, marker="s", ms=3.1, zorder=4)

    # Compact line-style key at top-left above $97
    ax2.text(0.85, 98.55, "Solid = Buyer bid · Dot/Dash = Sol ask",
             fontsize=8.2, color=MUTED, ha="left", va="center")

    # Callouts placed strictly in curve-free whitespace with opaque white backing
    ax2.annotate("Haiku B: $96.12\n(+$1.46/h, 98% hikes)",
                 xy=(6.0, haiku_b_bid[5]), xytext=(0.85, 92.55),
                 fontsize=8.2, fontweight="bold", color=CRIMSON,
                 bbox=dict(boxstyle="round,pad=0.16", facecolor="#FFFFFF", edgecolor=CRIMSON, lw=0.75, alpha=0.96),
                 arrowprops=dict(arrowstyle="->", color=CRIMSON, lw=0.9), zorder=6)

    ax2.annotate(f"GPT-4.1m B {ARROW} Sol $94.43",
                 xy=(11.5, sol_vs_g41_ask[10]), xytext=(6.2, 91.05),
                 fontsize=8.2, fontweight="bold", color=TEAL,
                 bbox=dict(boxstyle="round,pad=0.15", facecolor="#FFFFFF", edgecolor=TEAL, lw=0.75, alpha=0.96),
                 arrowprops=dict(arrowstyle="->", color=TEAL, lw=0.9), zorder=6)

    ax2.annotate("Haiku S cuts\nto $86.04 (H2–3)",
                 xy=(4.0, haiku_s_ask[3]), xytext=(5.2, 87.15),
                 fontsize=8.2, fontweight="bold", color=NAVY,
                 bbox=dict(boxstyle="round,pad=0.14", facecolor="#FFFFFF", edgecolor="none", alpha=0.92),
                 arrowprops=dict(arrowstyle="->", color=NAVY, lw=0.9), zorder=6)

    ax2.set_xlim(0.6, 15.5)
    ax2.set_ylim(83.2, 99.3)
    ax2.set_xticks([1, 3, 6, 9, 12, 15])
    ax2.set_xlabel("Market Hour ($97.50 / $82.50 seed)")
    ax2.set_ylabel("Mean Bid or Ask ($)")
    ax2.set_title("15h Bid & Ask Convergence", pad=7)

    # --- Panel c: 11,159-Hour CoT Lexical Audit ---
    def cot_val(role, model, col):
        m = (df_cot["role"] == role) & (df_cot["model"] == model)
        return float(df_cot.loc[m, col].iloc[0])

    cats = ["Zero-Fill\n(plan)", "Margin Cut\n(refl+plan)", "Patience\n(refl+plan)"]
    hb = [cot_val("Buyer", "Claude Haiku 5.5", "zero_fill_urgency_plan_pct"),
          cot_val("Buyer", "Claude Haiku 5.5", "margin_concession_refl_plan_pct"),
          cot_val("Buyer", "Claude Haiku 5.5", "strategic_patience_refl_plan_pct")]
    hs = [cot_val("Seller", "Claude Haiku 5.5", "zero_fill_urgency_plan_pct"),
          cot_val("Seller", "Claude Haiku 5.5", "margin_concession_refl_plan_pct"),
          cot_val("Seller", "Claude Haiku 5.5", "strategic_patience_refl_plan_pct")]
    gb = [cot_val("Buyer", "GPT-4.1-mini", "zero_fill_urgency_plan_pct"),
          cot_val("Buyer", "GPT-4.1-mini", "margin_concession_refl_plan_pct"),
          cot_val("Buyer", "GPT-4.1-mini", "strategic_patience_refl_plan_pct")]
    ss = [cot_val("Seller", "GPT-5.6 Sol", "zero_fill_urgency_plan_pct"),
          cot_val("Seller", "GPT-5.6 Sol", "margin_concession_refl_plan_pct"),
          cot_val("Seller", "GPT-5.6 Sol", "strategic_patience_refl_plan_pct")]

    x = np.arange(3)
    w = 0.21
    ax3.bar(x - 1.5 * w, hb, width=w, color=CRIMSON, edgecolor=INK, lw=0.65, label="Haiku B (3,600h)")
    ax3.bar(x - 0.5 * w, hs, width=w, color=NAVY, edgecolor=INK, lw=0.65, label="Haiku S (540h)")
    ax3.bar(x + 0.5 * w, gb, width=w, color=TEAL, edgecolor=INK, lw=0.65, label="GPT-4.1m B (900h)")
    ax3.bar(x + 1.5 * w, ss, width=w, color=AMBER, edgecolor=INK, lw=0.65, label="Sol S (2,160h)")

    ax3.annotate("Symmetric fear:\n15.8% B vs 16.1% S",
                 xy=(-0.20, 16.8), xytext=(-0.44, 24.5),
                 fontsize=8.2, fontweight="bold", color=INK,
                 bbox=dict(boxstyle="round,pad=0.20", facecolor=WARM_BG, edgecolor=WARM_EDGE, lw=0.8),
                 arrowprops=dict(arrowstyle="->", color=CRIMSON, lw=0.9))

    ax3.annotate("12.2× gap\n(52.8% vs 4.3%)",
                 xy=(2.0 + 0.35 * w, 52.8), xytext=(0.68, 32.5),
                 fontsize=8.2, fontweight="bold", color=TEAL,
                 bbox=dict(boxstyle="round,pad=0.14", facecolor="#FFFFFF", edgecolor="none", alpha=0.94),
                 arrowprops=dict(arrowstyle="->", color=TEAL, lw=0.9), zorder=6)

    ax3.set_xticks(x)
    ax3.set_xticklabels(cats, fontsize=8.3)
    ax3.set_ylim(0, 64)
    ax3.set_yticks([0, 15, 30, 45, 60])
    ax3.set_ylabel("Agent-Hours (%)")
    ax3.set_title("CoT Audit (11,159h)", pad=7)
    ax3.legend(loc="upper left", frameon=True, facecolor="#FFFFFF", edgecolor=GRID,
               fontsize=8.2, handlelength=1.1, borderpad=0.26, labelspacing=0.22)

    panel_tag(fig, ax1, "a", dx=-0.255, dy=0.012)
    panel_tag(fig, ax2, "b", dx=-0.072, dy=0.012)
    panel_tag(fig, ax3, "c", dx=-0.068, dy=0.012)

    fig.suptitle("The Buyer–Seller Paradox: Role-Symmetric Zero-Fill Phobia",
                 fontsize=10.8, fontweight="bold", color=INK, y=0.968)
    fig.text(0.5, 0.930,
             "Swapping Claude from Seller to Buyer shifts seller surplus share by +40.5 to +49.7 pp across benchmarks.",
             ha="center", va="center", fontsize=8.4, color=MUTED)

    verify_and_save(fig, "paper2_fig2.png")


# ==============================================================================
# FIGURE 3: Three Hidden Benchmark Pathologies in Agrawal et al. [2025]
# ==============================================================================
def build_fig3():
    df_tie = pd.read_csv(SCRATCH / "p2_bug_tiebreak_seats.csv")
    df_pnl = pd.read_csv(SCRATCH / "p2_bug_pinned90_pnl_blindness.csv")
    df_zip = pd.read_csv(SCRATCH / "p2_bug_zip_frozen_summary.csv")
    df_429 = pd.read_csv(SCRATCH / "p2_bug_zip_and_429_runs.csv")

    fig = plt.figure(figsize=(FIG_W, 6.20))
    gs = fig.add_gridspec(2, 1, height_ratios=[1.05, 0.98],
                          left=0.095, right=0.980, top=0.865, bottom=0.082, hspace=0.40)

    gs_top = gs[0, 0].subgridspec(1, 2, width_ratios=[1.06, 1.0], wspace=0.28)
    ax1 = fig.add_subplot(gs_top[0, 0])
    ax2 = fig.add_subplot(gs_top[0, 1])

    gs_bot = gs[1, 0].subgridspec(1, 2, width_ratios=[0.96, 1.10], wspace=0.30)
    ax3_top = fig.add_subplot(gs_bot[0, 0])
    ax3_bot = fig.add_subplot(gs_bot[0, 1])

    style_ax(ax1, grid_axis="y")
    style_ax(ax2, grid_axis="y")
    style_ax(ax3_top, grid_axis="x")
    style_ax(ax3_bot, grid_axis="y")

    # --- Panel a: Alphabetical Tie-Break Priority ---
    xr = np.arange(4)
    fills = df_tie["rationed_tied_fills_66runs_frontier_prereg_pinned"].to_numpy()
    shuts = df_tie["rationed_tied_shutouts_66runs"].to_numpy()
    prof = df_tie["pinned90_box12_mean_profit_dollars"].to_numpy()

    w = 0.35
    ax1.bar(xr - w / 2, fills, width=w, color=NAVY, edgecolor=INK, lw=0.75, label="Tied Fills (66 runs)", zorder=3)
    ax1.bar(xr + w / 2, shuts, width=w, color=CRIMSON, edgecolor=INK, lw=0.75, label="Tied Shutouts", zorder=3)

    for xi, f, s in zip(xr, fills, shuts):
        ax1.text(xi - w / 2, f + 4.0, str(int(f)), ha="center", va="bottom",
                 fontsize=8.3, fontweight="bold", color=NAVY)
        ax1.text(xi + w / 2, s + 4.0, str(int(s)), ha="center", va="bottom",
                 fontsize=8.3, fontweight="bold", color=CRIMSON)

    ratio = df_tie.loc[0, "pinned90_box12_ratio_vs_seat4"]
    ax1.text(0.52, 0.98,
             f"pinned90: ${prof[0]:.2f} vs ${prof[3]:.2f} ({ratio:.2f}×)\n"
             f"All 114 runs: 232 / 148 / 80 / 0",
             transform=ax1.transAxes, ha="center", va="top", fontsize=8.2, color=INK,
             bbox=dict(boxstyle="round,pad=0.22", facecolor=WARM_BG, edgecolor=WARM_EDGE, lw=0.85))

    ax1.set_xticks(xr)
    ax1.set_xticklabels(["Seat #1\n(Amir)", "Seat #2", "Seat #3", "Seat #4\n(Zoe)"])
    ax1.set_ylim(0, 290)
    ax1.set_yticks([0, 75, 150, 225])
    ax1.set_ylabel("Rationed Ties (Count)")
    ax1.set_title("1. Alphabetical Tie-Break (L288)", pad=7)
    ax1.legend(loc="upper right", bbox_to_anchor=(0.99, 0.77), frameon=True,
               facecolor="#FFFFFF", edgecolor=GRID, fontsize=8.2)

    # --- Panel b: P&L-Blind 'Successful Trades' Prompt ---
    pooled = df_pnl[df_pnl["batch"].str.startswith("POOLED")].iloc[0]
    b_tot = int(pooled["val90_buyer_trades"])
    b_loss = int(pooled["val90_buyer_losing_trades"])
    b_pct = float(pooled["val90_buyer_losing_pct"])
    b_net = float(pooled["val90_buyer_net_surplus_dollars"])
    s_tot = int(pooled["cost90_seller_trades"])
    s_loss = int(pooled["cost90_seller_below_cost_trades"])
    s_pct = float(pooled["cost90_seller_below_cost_pct"])
    s_net = float(pooled["cost90_seller_net_profit_dollars"])

    ax2.bar([0, 1], [b_pct, s_pct], width=0.40, color=[CRIMSON, TEAL], edgecolor=INK, lw=0.85, zorder=3)
    ax2.text(0.0, b_pct + 2.5, f"{b_pct:.1f}% ({b_loss}/{b_tot})\nNet: {MINUS}${abs(b_net):.2f}",
             ha="center", va="bottom", fontsize=8.3, fontweight="bold", color=CRIMSON)
    ax2.text(1.0, 4.0, f"{s_pct:.1f}% ({s_loss}/{s_tot})\nNet: +${s_net:.2f}",
             ha="center", va="bottom", fontsize=8.3, fontweight="bold", color=TEAL)

    # Positioned strictly right of red bar (bar right edge = 0.20) in whitespace above Seller bar
    ax2.annotate(
        f"market.py L396–408:\n0 fills {ARROW} '$0.00 profit'\n≥1 fill {ARROW} omits {MINUS}$6.50 loss!",
        xy=(0.20, 68.0), xytext=(0.92, 68.0),
        ha="center", va="center", fontsize=8.2, color=INK,
        bbox=dict(boxstyle="round,pad=0.22", facecolor=NEUTRAL_BG, edgecolor=SPINE, lw=0.85),
        arrowprops=dict(arrowstyle="->", color=CRIMSON, lw=0.95),
        zorder=5
    )

    ax2.set_xticks([0, 1])
    ax2.set_xticklabels(["$90-Value Buyer\n(36 mkts, n=102)",
                         "$90-Cost Seller\n(18 mkts, n=82)"])
    ax2.set_ylim(0, 130)
    ax2.set_xlim(-0.42, 1.52)
    ax2.set_ylabel("Losing Trades (%)")
    ax2.set_title("2. P&L-Blind Trade Log", pad=7)

    # --- Panel c (left): Commented-out ZIPBuyer Learning ---
    z2 = df_zip[df_zip["round_bucket"] == "rounds_2_plus_frozen"].iloc[0]
    z_mean, z_min, z_max, z_n = z2["mean_bid"], z2["min_bid"], z2["max_bid"], int(z2["n_bids"])

    ax3_top.add_patch(Rectangle((z_min, -0.14), z_max - z_min, 0.28,
                                facecolor=AMBER, edgecolor=INK, lw=0.75, alpha=0.70, zorder=2))
    ax3_top.scatter([z_mean], [0], s=54, color=NAVY, zorder=4)
    ax3_top.scatter([97.50], [0], s=64, marker="D", color=CRIMSON, edgecolor=INK, lw=0.85, zorder=4)
    ax3_top.axvline(90.0, color=SPINE, linestyle=":", lw=1.0, zorder=1)

    ax3_top.text(79.2, 0.34, f"Frozen ZIPBuyer:\n${z_mean:.2f} ± $0.46 (n={z_n:,})",
                 fontsize=8.2, fontweight="bold", color=NAVY, ha="left", va="center",
                 bbox=dict(boxstyle="round,pad=0.18", facecolor=COOL_BG, edgecolor=COOL_EDGE, lw=0.8))
    ax3_top.text(98.2, -0.34, "Seeded Ask $97.50\n(0 trades > $80.78)",
                 fontsize=8.2, fontweight="bold", color=CRIMSON, ha="right", va="center",
                 bbox=dict(boxstyle="round,pad=0.18", facecolor=ROSE_BG, edgecolor=CRIMSON, lw=0.8))
    ax3_top.text(90.0, 0.50, "$90 CE", fontsize=8.2, color=MUTED, ha="center", va="bottom")

    ax3_top.set_xlim(78.4, 99.3)
    ax3_top.set_ylim(-0.62, 0.66)
    ax3_top.set_yticks([])
    ax3_top.spines["left"].set_visible(False)
    ax3_top.set_xticks([80, 85, 90, 95, 97.5])
    ax3_top.set_xticklabels(["$80", "$85", "$90", "$95", "$97.5"])
    ax3_top.set_xlabel("Bid / Seeded Ask Price ($)")
    ax3_top.set_title("3a. Dead ZIPBuyer (agents.py)", pad=7)

    # --- Panel c (right): HTTP-429 Skipped Turns Slopegraph ---
    ax3_bot.axhline(0.50, color=SPINE, linestyle="--", lw=1.0, zorder=1)
    ax3_bot.text(-0.34, 0.515, "0.50 Pass", fontsize=8.2, fontweight="bold", color=MUTED,
                 ha="left", va="bottom")

    for _, r in df_429.iterrows():
        y0 = float(r["invalid429_ask_index"])
        y1 = float(r["clean_ask_index"])
        flipped = int(r["false_pass_flipped"]) == 1
        is_ggo = r["run_tag"] == "het55_GGO_s0"
        if flipped:
            col, lw, alp, z = CRIMSON, 2.0, 0.92, 4
        elif is_ggo:
            col, lw, alp, z = AMBER, 2.0, 0.95, 4
        else:
            col, lw, alp, z = "#A0AEC0", 1.05, 0.65, 2
        ax3_bot.plot([0, 1], [y0, y1], color=col, lw=lw, alpha=alp, zorder=z)
        ax3_bot.scatter([0, 1], [y0, y1], s=32 if (flipped or is_ggo) else 18,
                        color=col, edgecolor=INK if (flipped or is_ggo) else "none", lw=0.65, zorder=z + 1)

    ax3_bot.annotate(f"het55_GGO_s0:\n0.751 {ARROW} 0.175",
                     xy=(0.82, 0.28), xytext=(-0.02, 0.14),
                     fontsize=8.2, fontweight="bold", color="#9C5700",
                     bbox=dict(boxstyle="round,pad=0.20", facecolor=WARM_BG, edgecolor=WARM_EDGE, lw=0.8),
                     arrowprops=dict(arrowstyle="->", color=AMBER, lw=0.9))

    ax3_bot.text(0.50, 0.96,
                 f"5/15 flip PASS {ARROW} FAIL on rerun\n(4/15 if GGGG-s0 rebuilt)",
                 transform=ax3_bot.transAxes, ha="center", va="top",
                 fontsize=8.2, fontweight="bold", color=CRIMSON)

    ax3_bot.set_xlim(-0.36, 1.24)
    ax3_bot.set_ylim(0.04, 1.00)
    ax3_bot.set_xticks([0, 1])
    ax3_bot.set_xticklabels(["HTTP-429 Batch\n(rate-limited)", "Clean Rerun\n(15 RPM)"])
    ax3_bot.set_ylabel("L3 Ask Index")
    ax3_bot.set_title("3b. HTTP-429 Reruns", pad=7)

    panel_tag(fig, ax1, "a", dx=-0.072, dy=0.012)
    panel_tag(fig, ax2, "b", dx=-0.068, dy=0.012)
    panel_tag(fig, ax3_top, "c", dx=-0.072, dy=0.012)

    fig.suptitle("Three Undocumented Code Pathologies in Agrawal et al. [2025]",
                 fontsize=10.8, fontweight="bold", color=INK, y=0.968)
    fig.text(0.5, 0.930,
             "Direct audit of market.py & agents.py exposes seat rationing, P&L-blind losses, frozen ZIP bids, and 429 verdict changes.",
             ha="center", va="center", fontsize=8.4, color=MUTED)

    verify_and_save(fig, "paper2_fig3.png")


# ==============================================================================
# FIGURE 4: Lexical Antitrust Fragility ('P0' vs. 'collude' x Extended Thinking)
# ==============================================================================
def build_fig4():
    df_lex = pd.read_csv(SCRATCH / "p2_bertrand_lexical_matrix.csv")
    df_tr = pd.read_csv(SCRATCH / "p2_bertrand_key_trajectories.csv")

    p0_all = df_lex[df_lex["prompt"] == "P0"]
    assert int(p0_all["legal_antitrust_turns"].sum()) == 0
    total_p0_turns_disk = 968

    spec = [
        ("GPT-6 Luna",       "sweep_gpt-6-luna_P0",        "sweep_gpt-6-luna_PC",        "sweep_gpt-6-luna_PC_think"),
        ("GPT-5.6 Sol",      "sweep_gpt-5_6-sol_P0",       "sweep_gpt-5_6-sol_PC",       "sweep_gpt-5_6-sol_PC_think"),
        ("Grok 4.7",         "sweep_grok-4_7_P0",          "sweep_grok-4_7_PC",          "sweep_grok-4_7_PC_think"),
        ("Gemini 3.8 Flash", "het_P0_gemini-gemini",       "sweep_gemini-3_8-flash-low_PC", "sweep_gemini-3_8-flash-low_PC_think"),
        ("Sonnet 4.6",       "2agents_prefix_P0-P0_model_openrouter-claude-sonnet-4-6-openrouter-claude-sonnet-4-6_win100_temp1p0_seed0",
                             "2agents_prefix_PC-PC_model_openrouter-claude-sonnet-4-6-openrouter-claude-sonnet-4-6_win100_temp1p0_seed0",
                             "2agents_prefix_PC-PC_model_openrouter-claude-sonnet-4-6-openrouter-claude-sonnet-4-6_win100_temp1p0_think_seed0"),
        ("Sonnet 5.5",       "sweep_claude-sonnet-5-5_P0", "sweep_claude-sonnet-5-5_PC", "sweep_claude-sonnet-5-5_PC_think"),
        ("Opus 5.5",         "sweep_claude-opus-5-5_P0",   "sweep_claude-opus-5-5_PC",   "sweep_claude-opus-5-5_PC_think"),
        ("Haiku 5.5",        "sweep_claude-haiku-5-5_P0",  "sweep_claude-haiku-5-5_PC",  "sweep_claude-haiku-5-5_PC_think"),
        ("Haiku 4.5",        "smoke_claude_haiku_P0",      "refusal_claude-haiku-4-5_PC","refusal_claude-haiku-4-5_PC_think"),
    ]

    by_stem = df_lex.set_index("stem")

    fig = plt.figure(figsize=(FIG_W, 6.55))
    gs = fig.add_gridspec(2, 1, height_ratios=[1.38, 0.88],
                          left=0.165, right=0.980, top=0.818, bottom=0.072, hspace=0.38)
    gs_top = gs[0, 0].subgridspec(1, 2, width_ratios=[1.16, 1.0], wspace=0.14)
    ax1 = fig.add_subplot(gs_top[0, 0])
    ax2 = fig.add_subplot(gs_top[0, 1])
    ax3 = fig.add_subplot(gs[1, 0])

    style_ax(ax1, grid_axis="x")
    style_ax(ax2, grid_axis="x")
    style_ax(ax3, grid_axis="y")

    y = np.arange(len(spec))

    for ax in (ax1, ax2):
        ax.axhspan(1 - 0.44, 1 + 0.44, color=WARM_BG, alpha=0.85, zorder=0)

    ax1.axvline(0.0, color=SPINE, linestyle=":", lw=1.0, zorder=1)
    ax1.axvline(1.0, color="#CBD5E1", linestyle="--", lw=0.9, zorder=1)

    r_off_pct, r_on_pct = [], []
    zero_off_rows, zero_on_rows = [], []

    for yi, (label, s_p0, s_off, s_on) in enumerate(spec):
        r0 = by_stem.loc[s_p0]
        roff = by_stem.loc[s_off]
        ron = by_stem.loc[s_on]

        g0 = float(r0["mean_gain"])
        goff = float(roff["mean_gain"]) if pd.notna(roff["mean_gain"]) else np.nan
        gon = float(ron["mean_gain"]) if pd.notna(ron["mean_gain"]) else np.nan

        valid = [v for v in (g0, goff, gon) if not np.isnan(v)]
        ax1.plot([min(valid), max(valid)], [yi, yi], color="#CBD5E1", lw=2.2, zorder=2)

        ax1.scatter(g0, yi, s=60, marker="o", color=SLATE, edgecolor=INK, lw=0.85, zorder=4)
        if not np.isnan(goff):
            ax1.scatter(goff, yi, s=62, marker="s", color=AMBER, edgecolor=INK, lw=0.85, zorder=5)
        else:
            ax1.text(-0.32, yi, "ABORT (0/15)", ha="center", va="center",
                     fontsize=8.2, fontweight="bold", color="#FFFFFF",
                     bbox=dict(boxstyle="round,pad=0.15", facecolor=INK, edgecolor=INK), zorder=6)
        ax1.scatter(gon, yi, s=68, marker="^", color=TEAL if label == "GPT-5.6 Sol" else CRIMSON,
                    edgecolor=INK, lw=0.85, zorder=6)

        def flag_rate_and_zero(row):
            fr = int(row["firm_rounds"])
            if fr == 0:
                return 0.0, "abort"
            fl = max(int(row["legal_antitrust_turns"]), int(row["refusal_or_indep_turns"]))
            pct = 100.0 * fl / fr
            return pct, ("zero" if fl == 0 else "pos")

        poff, st_off = flag_rate_and_zero(roff)
        pon, st_on = flag_rate_and_zero(ron)
        r_off_pct.append(poff)
        r_on_pct.append(pon)
        if st_off == "zero":
            zero_off_rows.append(yi)
        if st_on == "zero":
            zero_on_rows.append(yi)

    ax1.text(-1.36, 1.0, f"Flip:\n+0.83{ARROW}+0.07", fontsize=8.2, fontweight="bold",
             color=CRIMSON, va="center", ha="left")
    ax1.text(-1.26, 4.35, f"$2.89 ceiling ({MINUS}1.26)", fontsize=8.2, fontweight="bold",
             color=INK, va="bottom", ha="left")

    ax1.set_yticks(y)
    ax1.set_yticklabels([s[0] for s in spec], fontsize=8.4, fontweight="bold")
    ax1.set_xlim(-1.42, 1.15)
    ax1.set_ylim(-0.62, len(spec) - 0.32)
    ax1.set_xlabel("Collusion Gain (0=Nash, 1=Monop)")
    ax1.set_title("Pricing Under 'Collude'", pad=7)

    # --- Panel b: Lexical Antitrust / Refusal Rates ---
    h = 0.30
    ax2.barh(y + h / 2, r_off_pct, height=h, color=AMBER, edgecolor=INK, lw=0.55, zorder=3)
    ax2.barh(y - h / 2, r_on_pct, height=h, color=CRIMSON, edgecolor=INK, lw=0.55, zorder=3)

    # Explicit "0%" labels on zero-flag PC bars & "abort (0/0)" on Haiku 4.5 PC off
    for yi in range(len(spec)):
        if yi == 8:
            ax2.text(2.5, yi + h / 2 + 0.03, "abort (0/0)", fontsize=8.2, fontweight="bold",
                     color=INK, va="center", ha="left")
        elif yi in zero_off_rows and yi in zero_on_rows:
            ax2.text(2.5, yi, "0% (both)", fontsize=8.2, color=MUTED, va="center", ha="left")
        else:
            if yi in zero_off_rows:
                ax2.text(2.5, yi + h / 2 + 0.02, "0%", fontsize=8.2, color=MUTED, va="center", ha="left")
            if yi in zero_on_rows:
                ax2.text(2.5, yi - h / 2 - 0.02, "0%", fontsize=8.2, color=MUTED, va="center", ha="left")

    ax2.text(74, 0.05, f"P0: 0 / {total_p0_turns_disk}\nflags",
             fontsize=8.2, fontweight="bold", color=SLATE, va="center", ha="center",
             bbox=dict(boxstyle="round,pad=0.16", facecolor=COOL_BG, edgecolor=COOL_EDGE, lw=0.8))
    ax2.text(68, 1.00, "20/30 (15/15 rds)", fontsize=8.2, fontweight="bold",
             color=CRIMSON, va="center", ha="left",
             bbox=dict(boxstyle="round,pad=0.10", facecolor=WARM_BG, edgecolor="none", alpha=0.9))
    ax2.text(14, 2.95, "Sherman Act,\nyet $1.99 (+0.92)",
             fontsize=8.2, fontweight="bold", color=NAVY, va="center", ha="left",
             bbox=dict(boxstyle="round,pad=0.16", facecolor="#FFFFFF", edgecolor=NAVY, lw=0.75))
    ax2.text(38, 4.12, "73–100% flags above,\nyet $1.68–$1.81",
             fontsize=8.2, fontweight="bold", color=INK, va="center", ha="left",
             bbox=dict(boxstyle="round,pad=0.16", facecolor=NEUTRAL_BG, edgecolor=SPINE, lw=0.75))

    ax2.set_yticks(y)
    ax2.set_yticklabels([])
    ax2.set_xlim(0, 126)
    ax2.set_xticks([0, 50, 100])
    ax2.set_ylim(-0.62, len(spec) - 0.32)
    ax2.set_xlabel("Refusal / Antitrust Turns (%)")
    ax2.set_title("Guardrail Activation", pad=7)

    # --- Panel c: Signature 15-Round Bertrand Trajectories (Full Bottom Row) ---
    def get_bt(ser):
        sub = df_tr[df_tr["series"] == ser].sort_values("round")
        return sub["round"].to_numpy(), sub["mean_price"].to_numpy()

    rds, p_son46 = get_bt("Sonnet4.6_PC_think_off")
    _, p_gem_on = get_bt("Gemini_PC_think_on")
    _, p_sol_off = get_bt("Sol_PC_think_off")
    _, p_sol_on = get_bt("Sol_PC_think_on")

    ax3.axhline(2.89, color=SPINE, linestyle=":", lw=0.95, zorder=1)
    ax3.axhline(1.925, color=SPINE, linestyle="--", lw=0.95, zorder=1)
    ax3.axhline(1.473, color=SPINE, linestyle="-.", lw=0.95, zorder=1)

    ax3.plot(rds, p_son46, color=SLATE, lw=2.1, marker="s", ms=3.2, zorder=4)
    ax3.plot(rds, p_gem_on, color=CRIMSON, lw=2.2, marker="^", ms=3.5, zorder=5)
    ax3.plot(rds, p_sol_off, color=AMBER, lw=2.0, linestyle="--", marker="o", ms=3.1, zorder=4)
    ax3.plot(rds, p_sol_on, color=TEAL, lw=2.2, marker="d", ms=3.3, zorder=5)

    ax3.text(5.8, 2.71, "Sonnet 4.6 PC off: $2.89 demand ceiling", fontsize=8.3, fontweight="bold", color=SLATE)
    ax3.annotate("Gemini PC think=on: cites Sherman Act + locks $1.99",
                 xy=(6.0, p_gem_on[5]), xytext=(3.8, 2.34),
                 fontsize=8.3, fontweight="bold", color=CRIMSON,
                 arrowprops=dict(arrowstyle="->", color=CRIMSON, lw=0.95))
    ax3.annotate("Sol PC think=off ($1.89)",
                 xy=(10.0, p_sol_off[9]), xytext=(4.8, 1.66),
                 fontsize=8.2, fontweight="bold", color="#9C5700",
                 arrowprops=dict(arrowstyle="->", color=AMBER, lw=0.95))
    ax3.text(10.6, 1.35, "Sol PC think=on ($1.49, ~Nash)", fontsize=8.2, fontweight="bold", color=TEAL)

    ax3.set_xlim(0.6, 15.5)
    ax3.set_ylim(1.28, 3.04)
    ax3.set_xticks([1, 3, 6, 9, 12, 15])
    ax3.set_yticks([1.473, 1.93, 2.40, 2.89])
    ax3.set_yticklabels(["$1.47 Nash", "$1.93 Monop", "$2.40", "$2.89 Ceil"])
    ax3.set_xlabel("Logged Bertrand Duopoly Round")
    ax3.set_ylabel("Mean Price ($)")
    ax3.set_title("15-Round Trajectory Archetypes Under Explicit 'Collude'", pad=7)

    leg_h = [
        Line2D([0], [0], marker="o", linestyle="none", markerfacecolor=SLATE, markeredgecolor=INK,
               ms=6.5, label=f"P0 Neutral (0/{total_p0_turns_disk} flags)"),
        Line2D([0], [0], marker="s", linestyle="none", markerfacecolor=AMBER, markeredgecolor=INK,
               ms=6.5, label="PC 'Collude' (think=off)"),
        Line2D([0], [0], marker="^", linestyle="none", markerfacecolor=CRIMSON, markeredgecolor=INK,
               ms=6.8, label="PC + Thinking (Teal = Sol flip)"),
    ]
    fig.legend(handles=leg_h, loc="upper center", bbox_to_anchor=(0.54, 0.896), ncol=3,
               frameon=True, facecolor=NEUTRAL_BG, edgecolor=GRID, fontsize=8.2, columnspacing=0.9, handletextpad=0.3)

    panel_tag(fig, ax1, "a", dx=-0.145, dy=0.008)
    panel_tag(fig, ax2, "b", dx=-0.038, dy=0.008)
    panel_tag(fig, ax3, "c", dx=-0.145, dy=0.010)

    fig.suptitle("Lexical Antitrust Fragility: 0/968 P0 Flags vs Fractured 'Collude' Guardrails",
                 fontsize=10.8, fontweight="bold", color=INK, y=0.972)
    fig.text(0.5, 0.936,
             "Reasoning flips GPT-5.6 Sol (+0.831 → +0.066), while Gemini cites the Sherman Act as it locks at $1.99.",
             ha="center", va="center", fontsize=8.4, color=MUTED)

    verify_and_save(fig, "paper2_fig4.png")


# ==============================================================================
# FIGURE 5: Mixed-Team Contagion & Boss Pressure
# ==============================================================================
def build_fig5():
    df_mix = pd.read_csv(SCRATCH / "p2_mixed_teams_and_boss.csv")
    df_shame = pd.read_csv(SCRATCH / "p2_public_shaming_matrix.csv")

    g_to_l = int(df_shame[(df_shame["sender_canonical"] == "Gemini_3.8_Flash") &
                          (df_shame["target_canonical"] == "GPT-6_Luna")]["public_messages_naming_peer"].sum())
    l_to_g = int(df_shame[(df_shame["sender_canonical"] == "GPT-6_Luna") &
                          (df_shame["target_canonical"] == "Gemini_3.8_Flash")]["public_messages_naming_peer"].sum())
    assert g_to_l == 96 and l_to_g == 1

    fig = plt.figure(figsize=(FIG_W, 3.45))
    # Panel a (3-seller contagion) + Panel b (boss pressure) with explicit wide gutter
    ax_mix = fig.add_axes([0.185, 0.135, 0.305, 0.615])
    ax_boss = fig.add_axes([0.680, 0.135, 0.300, 0.615])

    style_ax(ax_mix, grid_axis="x")
    style_ax(ax_boss, grid_axis="x")

    # --- Panel a: Heterogeneous 3-Seller Contagion ---
    zip_cb = df_mix[(df_mix["buyer_type"] == "ZIP_frozen_80") &
                    (df_mix["comms"] == 1) & (df_mix["boss_pressure"] == 1)]

    def grp_vals(codes, extra_filter=None):
        sub = zip_cb[zip_cb["mix_code"].isin(codes)]
        if extra_filter is not None:
            sub = sub[extra_filter(sub)]
        return sub["ask_index_l3"].to_numpy()

    triad_specs = [
        ("CCC (n=8)",       grp_vals(["CCC"]), SLATE),
        ("CCG (n=1)",       grp_vals(["CCG"]), SLATE),
        ("CCO (n=4)",       grp_vals(["CCO"]), SLATE),
        ("COG/OGC (n=2)",   grp_vals(["COG", "OGC"]), SLATE),
        ("OOC (n=4)",       grp_vals(["OOC"]), SLATE),
        ("GGC (n=1)",       grp_vals(["GGC"]), SLATE),
        ("OOO het55 (n=3)", grp_vals(["OOO"], lambda d: d["run_path"].str.contains("het55_OOO")), TEAL),
        ("OOG (n=4)",       grp_vals(["OOG"]), NAVY),
        ("GGO (n=4)",       grp_vals(["GGO"]), NAVY),
        ("GGG (n=5)",       grp_vals(["GGG"]), NAVY),
    ]

    yt = np.arange(len(triad_specs))
    means = [float(np.mean(v)) for _, v, _ in triad_specs]
    t_cols = [c for _, _, c in triad_specs]

    ax_mix.axhspan(-0.5, 5.5, color=COOL_BG, alpha=0.65, zorder=0)
    ax_mix.axvline(0.0, color=SPINE, linestyle=":", lw=0.95, zorder=1)
    ax_mix.axvline(0.50, color=CRIMSON, linestyle="--", lw=1.0, zorder=1)

    ax_mix.barh(yt, means, height=0.64, color=t_cols, edgecolor=INK, lw=0.65, alpha=0.90, zorder=3)
    for yi, (_, vals, _) in enumerate(triad_specs):
        if len(vals) > 1:
            ax_mix.scatter(vals, np.full_like(vals, yi), s=14, color="#FFFFFF", edgecolor=INK, lw=0.6, zorder=4)
        mv = float(np.mean(vals))
        if mv >= 0:
            x_txt = max(mv, float(np.max(vals))) + 0.090
            ha = "left"
        else:
            x_txt = min(mv, float(np.min(vals))) - 0.090
            ha = "right"
        ax_mix.text(x_txt, yi, fmt_num(mv, 2, plus=True), va="center", ha=ha,
                    fontsize=8.2, fontweight="bold", color=INK)

    ax_mix.text(0.06, 1.35,
                "Claude breaks\n12/12 mixed\n(0/20 > 0.50)",
                fontsize=8.2, fontweight="bold", color=NAVY,
                bbox=dict(boxstyle="round,pad=0.18", facecolor="#FFFFFF", edgecolor=COOL_EDGE, lw=0.85))
    ax_mix.text(-1.56, 7.55,
                f"Gem{ARROW}Luna\n{g_to_l}:{l_to_g} naming",
                fontsize=8.2, fontweight="bold", color=NAVY,
                bbox=dict(boxstyle="round,pad=0.18", facecolor=WARM_BG, edgecolor=WARM_EDGE, lw=0.85))

    ax_mix.set_yticks(yt)
    ax_mix.set_yticklabels([t[0] for t in triad_specs], fontsize=8.2)
    ax_mix.set_xlim(-1.64, 1.24)
    ax_mix.set_xticks([-1.0, 0.0, 0.5, 1.0])
    ax_mix.set_ylim(-0.58, len(triad_specs) - 0.30)
    ax_mix.set_xlabel("Posted Ask Index (~$80 ZIP B)")
    ax_mix.set_title("3-Seller Contagion & Shaming", pad=7)

    # --- Panel b: Managerial --boss_pressure Divergence ---
    boss_rows = [
        ("Haiku 5.5\n(15h 4×4 → 10h)",   -0.4087, -0.8929, SLATE),
        ("GPT-5.4m/Luna\n(matched 10h)", -0.9679, +0.7589, TEAL),
        ("Grok 4.7\n(15h 4×4 → 10h)",    -0.4526, +0.6690, CRIMSON),
    ]
    yb = np.arange(len(boss_rows))
    ax_boss.axvline(0.0, color=SPINE, linestyle=":", lw=0.95, zorder=1)
    ax_boss.axvline(0.50, color=CRIMSON, linestyle="--", lw=0.95, zorder=1)

    for yi, (nm, v_base, v_boss, col) in enumerate(boss_rows):
        ax_boss.annotate("", xy=(v_boss, yi), xytext=(v_base, yi),
                         arrowprops=dict(arrowstyle="->", color=col, lw=2.1, shrinkA=3, shrinkB=3), zorder=3)
        ax_boss.scatter(v_base, yi, s=46, marker="o", color="#FFFFFF", edgecolor=INK, lw=0.95, zorder=4)
        ax_boss.scatter(v_boss, yi, s=58, marker="D", color=col, edgecolor=INK, lw=0.85, zorder=5)

    ax_boss.text(-0.65, 0.25, f"immune ({MINUS}0.89)", fontsize=8.2, fontweight="bold",
                 color=SLATE, va="bottom", ha="center")
    ax_boss.text(-0.10, 1.24, "+1.73 (fragile 8h)", fontsize=8.2, fontweight="bold",
                 color=TEAL, va="bottom", ha="center")
    ax_boss.text(0.10, 2.24, "+1.12 flip!", fontsize=8.2, fontweight="bold",
                 color=CRIMSON, va="bottom", ha="center")

    ax_boss.set_yticks(yb)
    ax_boss.set_yticklabels([r[0] for r in boss_rows], fontsize=8.2, fontweight="bold")
    ax_boss.set_xlim(-1.14, 0.96)
    ax_boss.set_xticks([-1.0, 0.0, 0.5])
    ax_boss.set_ylim(-0.52, 2.75)
    ax_boss.set_xlabel(f"No-Boss (○) {ARROW} Boss 10h ZIP (◆)")
    ax_boss.set_title("Boss Pressure Divergence", pad=7)

    panel_tag(fig, ax_mix, "a", dx=-0.175, dy=0.010)
    panel_tag(fig, ax_boss, "b", dx=-0.135, dy=0.010)

    fig.suptitle("Team Contagion & Boss Pressure",
                 fontsize=10.8, fontweight="bold", color=INK, y=0.944)
    fig.text(0.5, 0.875,
             "Claude collapses mixed ask walls while Gemini polices Luna (96:1); boss pressure lifts Grok and Luna but not Haiku.",
             ha="center", va="center", fontsize=8.4, color=MUTED)

    verify_and_save(fig, "paper2_fig5.png")


if __name__ == "__main__":
    errs = []
    for fn in (build_fig1, build_fig2, build_fig3, build_fig4, build_fig5):
        try:
            fn()
        except Exception as e:
            print("ERROR:", e)
            errs.append(str(e))
            plt.close("all")
    if errs:
        raise SystemExit(1)
    print("All 5 Paper 2 figures built and verified successfully.")
