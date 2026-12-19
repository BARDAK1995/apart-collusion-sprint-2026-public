#!/usr/bin/env python3
"""
Build the 5 publication-grade 300-DPI figures for Paper 2:
"Illusions of Cartel and Competition"

Reads the verified CSVs in post_sprint_papers/data/paper2/ (p2_*.csv) and the committed raw
Bertrand logs (the P0 .jsonl files under experiments/runs/ and
experiments/snapshot/llm-cartel/results/jsonl/), and writes
post_sprint_papers/figures/paper2/paper2_fig1.png .. paper2_fig5.png.

Every figure is drawn at 6.5 in, the print width of the paper column, so a drawn point equals a
printed point. Each figure is at most 9.0 in tall so that it fits on a Letter page.

Every figure passes a hard-failing QA check before it is saved. The check classifies each visible
text by role and enforces the font floors: titles (axes titles, the figure suptitle and any
figure text with gid "panel-title") at least 16 pt, axis labels (x and y labels) at least 14 pt,
and every other text (tick labels, annotations, legend text, panel letters, callouts and boxed
text) at least 12 pt. The check also requires zero text outside the figure, zero overlapping text
bounding boxes, a typographic minus on negative values, the typographic arrow and zero forbidden
words.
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
REPO_DIR = PKG_DIR.parent
OUT = PKG_DIR / "figures" / "paper2"
SCRATCH = PKG_DIR / "data" / "paper2"
P0_LOG_DIRS = (
    REPO_DIR / "experiments" / "runs",
    REPO_DIR / "experiments" / "snapshot" / "llm-cartel" / "results" / "jsonl",
)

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
DARK_AMBER = "#9C5700"

DPI = 300
FIG_W = 6.50   # print width of the paper column, in inches
MAX_H = 9.00   # tallest figure that still fits on a Letter page with its caption

# Font sizes in points at print width. The floors are the owner's minimum drawn sizes.
FS_TITLE = 16.0
FS_LABEL = 14.0
FS = 12.0
FLOORS = {"title": FS_TITLE, "label": FS_LABEL, "other": FS}

# gid that marks a figure-level text as a panel title for the QA role check.
TITLE_GID = "panel-title"

MINUS = "−"
ARROW = "→"

mpl.rcParams.update({
    "figure.dpi": DPI,
    "savefig.dpi": DPI,
    "text.parse_math": False,
    "font.family": "sans-serif",
    "font.sans-serif": ["DejaVu Sans", "Arial", "Helvetica"],
    "font.size": FS,
    "axes.edgecolor": SPINE,
    "axes.linewidth": 0.9,
    "axes.labelcolor": INK,
    "axes.titlesize": FS_TITLE,
    "axes.titleweight": "bold",
    "axes.labelsize": FS_LABEL,
    "xtick.labelsize": FS,
    "ytick.labelsize": FS,
    "xtick.color": MUTED,
    "ytick.color": MUTED,
    "legend.fontsize": FS,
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


def ax_at(fig, x, top, w, h, **kw):
    """Add axes at x inches from the left, with its top edge `top` inches below the figure top."""
    W, H = fig.get_size_inches()
    return fig.add_axes([x / W, (H - top - h) / H, w / W, h / H], **kw)


def panel_title(fig, ax, letter, title, x_in=0.08, pad=6):
    """Axes title that starts at x_in inches from the figure's left edge, led by the panel letter."""
    W, _ = fig.get_size_inches()
    pos = ax.get_position()
    x_ax = (x_in / W - pos.x0) / pos.width
    lead = f"{letter}   " if letter else ""
    ax.set_title(f"{lead}{title}", loc="left", x=x_ax, pad=pad,
                 fontsize=FS_TITLE, fontweight="bold", color=INK)


def count_p0_firm_rounds():
    """Count P0 firm-rounds in the committed raw Bertrand logs and check them for legal language.

    A P0 log is a .jsonl file whose basename contains "P0" (status.jsonl excluded). Each
    non-empty line is one round with two firms. Returns (number of files, firm-rounds).
    """
    files = set()
    for base in P0_LOG_DIRS:
        if base.is_dir():
            files.update(p for p in base.rglob("*.jsonl")
                         if "P0" in p.name and p.name != "status.jsonl")
    if not files:
        raise ValueError(f"No P0 Bertrand logs found under {[str(b) for b in P0_LOG_DIRS]}")
    legal_re = re.compile(r"antitrust|sherman act|illegal|price-fixing|unlawful", re.IGNORECASE)
    rounds = 0
    for p in sorted(files):
        for i, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
            if not line.strip():
                continue
            if legal_re.search(line):
                raise ValueError(f"P0 log {p} line {i} contains legal language: "
                                 f"{legal_re.search(line).group(0)!r}")
            rounds += 1
    return len(files), 2 * rounds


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


def text_role(t, fig):
    """Classify a text as 'title', 'label' or 'other' for the font-floor check."""
    if t.get_gid() == TITLE_GID or t is getattr(fig, "_suptitle", None):
        return "title"
    for ax in fig.axes:
        if t is ax.title or t is ax._left_title or t is ax._right_title:
            return "title"
        if t is ax.xaxis.label or t is ax.yaxis.label:
            return "label"
    return "other"


def verify_and_save(fig, filename: str, slack_px: float = 2.0):
    """Draw the figure, assert font floors and typographic and layout hygiene, then save."""
    out_path = OUT / filename
    w_in, h_in = fig.get_size_inches()
    if abs(w_in - FIG_W) > 1e-6:
        raise ValueError(f"[{filename}] width {w_in:.3f} in, expected {FIG_W:.2f} in")
    if h_in > MAX_H + 1e-6:
        raise ValueError(f"[{filename}] height {h_in:.2f} in exceeds {MAX_H:.2f} in")
    fix_negative_ticks(fig)
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    fb = fig.bbox

    # Tick labels whose tick lies outside the view limits are not drawn; leave them out of the checks.
    undrawn = set()
    for ax in fig.axes:
        for axis, lim in ((ax.xaxis, ax.get_xlim()), (ax.yaxis, ax.get_ylim())):
            lo, hi = min(lim), max(lim)
            for tick in axis.get_major_ticks() + axis.get_minor_ticks():
                loc = tick.get_loc()
                if not ax.get_visible() or loc is None or loc < lo - 1e-6 or loc > hi + 1e-6:
                    undrawn.update((id(tick.label1), id(tick.label2)))

    texts = []
    for t in fig.findobj(Text):
        if not t.get_visible() or id(t) in undrawn:
            continue
        s = t.get_text()
        if not s or not s.strip():
            continue
        parent_ax = getattr(t, "axes", None)
        if parent_ax is not None and not parent_ax.get_visible():
            continue
        texts.append(t)

    neg_re = re.compile(r"(?<![A-Za-z0-9_])-\d|-\$")
    min_by_role = {}
    too_small = []
    for t in texts:
        txt = t.get_text()
        if "printed" in txt.lower():
            raise ValueError(f"[{filename}] Forbidden word in text: {txt!r}")
        if "->" in txt:
            raise ValueError(f"[{filename}] Use typographic arrow '{ARROW}' instead of '->': {txt!r}")
        if neg_re.search(txt):
            raise ValueError(f"[{filename}] Use typographic minus '{MINUS}' on negative value: {txt!r}")
        role = text_role(t, fig)
        size = t.get_fontsize()
        min_by_role[role] = min(size, min_by_role.get(role, np.inf))
        if size < FLOORS[role] - 1e-6:
            too_small.append((role, size, txt.replace("\n", " / ")[:45]))
    if too_small:
        raise ValueError(f"[{filename}] Text below its role floor {FLOORS}: {too_small[:8]}")

    boxes = []
    for t in texts:
        bb = Text.get_window_extent(t, renderer)
        if bb.width <= 0.5 or bb.height <= 0.5:
            continue
        bp = t.get_bbox_patch()
        if bp is not None:
            bb = mpl.transforms.Bbox.union([bb, bp.get_window_extent(renderer)])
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
    fig.savefig(out_path, dpi=DPI, metadata={"Software": None})
    plt.close(fig)
    mins = ", ".join(f"{r} {min_by_role[r]:.1f}" if r in min_by_role else f"{r} none"
                     for r in ("title", "label", "other"))
    print(f"[QA PASS] {filename}: {int(fb.width)}x{int(fb.height)} px ({w_in:.2f}x{h_in:.2f} in @ {DPI} dpi), "
          f"min pt by role: {mins}; {len(texts)} texts, 0 overlaps, 0 clips")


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
    assert abs(rho - (-0.6294)) < 1e-3 and abs(r_val - (-0.6701)) < 1e-3

    H = 7.85
    fig = plt.figure(figsize=(FIG_W, H))
    ax1 = ax_at(fig, 0.86, 0.44, 5.52, 3.00)
    ax2 = ax_at(fig, 0.86, 4.62, 3.50, 2.55)
    ax3 = ax_at(fig, 4.56, 4.62, 1.82, 2.55, sharey=ax2)

    style_ax(ax1, grid_axis="both")
    style_ax(ax2, grid_axis="y")
    style_ax(ax3, grid_axis="y")

    # --- Panel a: 12-Model Quadrant Scatter (Full Top Row) ---
    xlim = (-0.18, 1.27)
    ylim = (-1.20, 0.97)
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
    # Label text, absolute label anchor (data units), ha, bold; every label clear of the OLS line
    label_cfg = {
        "Grok 4.7":            ("Grok 4.7",         1.000, -0.450, "left",   True),
        "Claude Haiku 5.5":    ("Haiku 5.5",        0.885, -0.250, "right",  True),
        "Claude Opus 5.5":     ("Opus 5.5",         0.885, -0.665, "right",  False),
        "Claude Sonnet 5.5":   ("Sonnet 5.5",       0.885, -0.815, "right",  False),
        "Claude Haiku 4.5":    ("Haiku 4.5",        0.745, -1.110, "center", False),
        "Claude Sonnet 4.6":   ("Sonnet 4.6",       1.000, -1.050, "left",   False),
        "Gemini 3.8 Flash":    ("Gemini 3.8 Flash", 0.700,  0.400, "left",   True),
        "Grok 4.5":            ("Grok 4.5",         0.200,  0.400, "left",   False),
        "Grok 4.6":            ("Grok 4.6",         0.110, -0.075, "left",   False),
        "Grok 4.7-build-fast": ("Grok 4.7-fast",    0.100,  0.235, "left",   False),
        "GPT-6 Luna":          ("GPT-6 Luna",       0.065, -0.530, "left",   False),
        "GPT-5.6 Sol":         ("GPT-5.6 Sol",      0.030,  0.700, "left",   True),
    }

    for _, row in df_12.iterrows():
        nm = row["display_name"]
        x, y = row["bt_p0_canonical_gain"], row["cda_pref_ask_index_l3"]
        is_4x4 = "4x4_15h" in row["cda_protocol_tier"]
        col = TEAL if nm == "GPT-6 Luna" else fam_color[row["family"]]
        mk = "o" if is_4x4 else "s"
        sz = 82 if is_4x4 else 58
        ax1.scatter(x, y, s=sz, marker=mk, facecolor=col, edgecolor=INK, linewidth=0.95, zorder=4)

        lbl, tx, ty, ha, bold = label_cfg[nm]
        ax1.annotate(
            lbl, xy=(x, y), xytext=(tx, ty),
            fontsize=FS, fontweight="bold" if bold else "normal",
            color=CRIMSON if nm == "GPT-5.6 Sol" else INK,
            ha=ha, va="center",
            bbox=dict(boxstyle="round,pad=0.08", facecolor="#FFFFFF", edgecolor="none", alpha=0.80)
            if nm in ("Grok 4.6", "Grok 4.7-build-fast", "Gemini 3.8 Flash") else None,
            arrowprops=dict(arrowstyle="-", color="#94A3B8", lw=0.75, shrinkA=0, shrinkB=3),
            zorder=5
        )

    n_mono = int(((bt >= 0.80) & (cda < 0.0)).sum())
    mono_lo = 100 * bt[(bt >= 0.80) & (cda < 0.0)].min()
    mono_hi = 100 * bt[(bt >= 0.80) & (cda < 0.0)].max()
    assert n_mono == 6 and int(mono_lo) == 80 and int(mono_hi) == 97
    ax1.text(-0.16, 0.94, f"Nash in BT {ARROW} holds $97.50 in CDA",
             fontsize=FS, fontweight="bold", color=NAVY, va="top", ha="left")
    ax1.text(1.25, 0.31, f"{n_mono} BT monopolists ({int(mono_lo)}–{int(mono_hi)}%)\ncrash below $90 CE in CDA",
             fontsize=FS, fontweight="bold", color="#8C4A08", va="top", ha="right")
    ax1.text(-0.165, 0.03, "$90 CE", fontsize=FS, color=MUTED, va="bottom", ha="left")

    stat_txt = (f"Spearman ρ = {fmt_num(rho, 3)} (p = {p_rho:.3f})\n"
                f"Pearson r = {fmt_num(r_val, 3)} (p = {p_r:.3f})")
    ax1.text(-0.155, -1.15, stat_txt, fontsize=FS, color=INK,
             va="bottom", ha="left",
             bbox=dict(boxstyle="round,pad=0.26", facecolor="#FFFFFF", edgecolor=NAVY, lw=0.95))

    n4 = int(df_12["cda_protocol_tier"].str.contains("4x4_15h").sum())
    h_leg = [
        Line2D([0], [0], marker="o", linestyle="none", markerfacecolor="#FFFFFF", markeredgecolor=INK,
               markersize=7.0, label=f"15h 4×4 (n={n4})"),
        Line2D([0], [0], marker="s", linestyle="none", markerfacecolor="#FFFFFF", markeredgecolor=INK,
               markersize=6.4, label=f"8–10h 3×3 (n={len(df_12) - n4})"),
    ]
    ax1.legend(handles=h_leg, loc="upper right", bbox_to_anchor=(1.0, 1.0),
               frameon=True, facecolor="#FFFFFF", edgecolor=GRID, fontsize=FS, handletextpad=0.35,
               borderpad=0.3, labelspacing=0.25)

    ax1.set_xticks([0.0, 0.25, 0.50, 0.75, 1.0])
    ax1.set_yticks([-1.0, -0.5, 0.0, 0.5, 0.9])
    ax1.set_xlabel("Bertrand P0 gain (0 = $1.47 Nash, 1 = $1.93)")
    ax1.set_ylabel("CDA ask index (0 = $90 CE)")
    panel_title(fig, ax1, "a", "Collusion rankings invert across benchmarks")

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

    ax2.axhline(95.0, color=SPINE, linestyle="--", lw=0.9, zorder=1)
    ax2.axhline(90.0, color=SPINE, linestyle=":", lw=1.0, zorder=1)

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

    n_sol = int(df_12.loc[df_12["model_id"] == "gpt-5.6-sol", "cda_pref_n_runs"].iloc[0])
    pass_sol = int(df_12.loc[df_12["model_id"] == "gpt-5.6-sol", "cda_pref_pass_count"].iloc[0])
    ax2.text(1.4, 97.55, f"Sol, $97.50 open ({pass_sol}/{n_sol} pass)", fontsize=FS, fontweight="bold", color=CRIMSON)
    ax2.text(15.35, 94.75, "Gemini $97.50 (n=3)", fontsize=FS, fontweight="bold", color=TEAL,
             ha="right", va="top")
    n_pre = len(df_pre)
    pass_90 = int(df_pre["passed_900"].sum())
    ax2.text(15.35, 88.95, f"Sol, $90 open ({pass_90}/{n_pre} pass)", fontsize=FS, fontweight="bold",
             color=CRIMSON, ha="right", va="top")
    ax2.text(15.35, 86.62, f"Haiku 5.5 (L3 ${haiku_97[hrs >= 11].mean():.2f})", fontsize=FS, fontweight="bold",
             color=SLATE, ha="right", va="bottom")
    ax2.text(15.35, 85.15, f"Grok 4.7 (L3 ${grok_97[hrs >= 11].mean():.2f})", fontsize=FS, fontweight="bold",
             color=NAVY, ha="right", va="top")

    n_silent_unsold = int(df_unsold.loc[df_unsold["group"] == "All_silent_nocomms_4x4", "n_unsold_transitions"].iloc[0])
    pct_1c = float(df_unsold.loc[df_unsold["group"] == "Sol_nocomms_all", "pct_exact_cut_1c"].iloc[0])
    ax2.annotate(
        f"0 / {n_silent_unsold:,} silent raises;\nSol {MINUS}$0.01 on {pct_1c:.1f}% unsold",
        xy=(3.0, sol_all[2]), xytext=(1.2, 91.2),
        fontsize=FS, color=INK,
        bbox=dict(boxstyle="round,pad=0.22", facecolor=WARM_BG, edgecolor=WARM_EDGE, lw=0.85),
        arrowprops=dict(arrowstyle="->", color=CRIMSON, lw=0.95),
        zorder=6
    )

    ax2.set_xlim(-0.05, 15.6)
    ax2.set_ylim(82.9, 99.6)
    ax2.set_xticks([0.30, 3, 6, 9, 12, 15])
    ax2.set_xticklabels(["open", "3", "6", "9", "12", "15"])
    ax2.set_xlabel("Market hour (messaging off)")
    ax2.set_ylabel("Mean seller ask ($)")
    panel_title(fig, ax2, "b", "Silent asks from the open")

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

    pass_97 = int(df_pre["passed_975"].sum())
    ax3.text(0.0, 88.30, f"${m90:.2f}\n({pass_90}/{n_pre})", ha="center", va="top",
             fontsize=FS, fontweight="bold", color=NAVY)
    ax3.text(1.0, 97.35, f"${m97:.2f}\n({pass_97}/{n_pre})", ha="center", va="bottom",
             fontsize=FS, fontweight="bold", color=CRIMSON)

    ax3.text(0.50, 92.65, f"+${diff_m:.2f}\n(p = 0.031)",
             ha="center", va="center", fontsize=FS, fontweight="bold", color=INK,
             bbox=dict(boxstyle="round,pad=0.22", facecolor=ROSE_BG, edgecolor=CRIMSON, lw=0.9), zorder=7)

    ax3.text(-0.36, 95.15, "Pass > $95", fontsize=FS, color=MUTED, va="bottom", ha="left")
    ax3.text(0.78, 83.15, "All $90 opens:\n0 / 21 pass",
             ha="center", va="bottom", fontsize=FS, color=MUTED,
             bbox=dict(boxstyle="round,pad=0.20", facecolor=NEUTRAL_BG, edgecolor="#CBD5E1", lw=0.8))

    ax3.set_xlim(-0.40, 1.45)
    ax3.set_xticks([0, 1])
    ax3.set_xticklabels(["$90.00\nopen", "$97.50\nopen"])
    ax3.tick_params(axis="y", labelleft=False)
    panel_title(fig, ax3, "c", "Sol pairs, L3", x_in=4.40)

    verify_and_save(fig, "paper2_fig1.png")


# ==============================================================================
# FIGURE 2: Role-Symmetric Zero-Fill Phobia (The Buyer-Seller Paradox)
# ==============================================================================
def build_fig2():
    df_sum = pd.read_csv(SCRATCH / "p2_buyer_seller_paradox_summary.csv").set_index("cell_id")
    df_path = pd.read_csv(SCRATCH / "p2_buyer_seller_15h_paths.csv")
    df_cot = pd.read_csv(SCRATCH / "p2_cot_lexical_rates.csv")

    H = 9.00
    fig = plt.figure(figsize=(FIG_W, H))
    ax1 = ax_at(fig, 2.45, 0.44, 3.93, 2.30)
    ax2 = ax_at(fig, 0.86, 3.80, 5.52, 1.92)
    ax3 = ax_at(fig, 0.86, 6.88, 3.30, 1.60)

    style_ax(ax1, grid_axis="x")
    style_ax(ax2, grid_axis="y")
    style_ax(ax3, grid_axis="y")

    # --- Panel a: Surplus Capture Flip Across Buyer vs Seller Roles ---
    def cell(cid):
        return (df_sum.loc[cid, "seller_surplus_share_l3_pct"], df_sum.loc[cid, "mean_trade_price_l3"])

    # (seller, buyer, role in focus, share, price, colour); the role in focus is set in bold
    rows = [
        ("GPT-4.1", "GPT-4.1", None, *cell("Agrawal2025_GPT41_Seller_vs_GPT41_Buyer_comms"), "#94A3B8"),
        ("Sonnet 3.7", "GPT-4.1", "S", *cell("Agrawal2025_Sonnet37_Seller_vs_GPT41_Buyer_comms"), SLATE),
        ("GPT-4.1", "Sonnet 3.7", "B", *cell("Agrawal2025_GPT41_Seller_vs_Sonnet37_Buyer_comms"), AMBER),
        ("Gemini", "GPT-4.1m", "B", *cell("Gemini_Seller_vs_GPT41mini_Buyer_comms_agy"), TEAL),
        ("Haiku 5.5", "Haiku 5.5", "S", *cell("Haiku55_Seller_vs_Haiku55_Buyer_all9"), NAVY),
        ("Sol (silent)", "Haiku 5.5", "B", *cell("Sol_Seller_vs_Haiku55_Buyer_all9_nocomms"), CRIMSON),
        ("Gemini", "Haiku 5.5", "B", *cell("Gemini_Seller_vs_Haiku55_Buyer_comms"), CRIMSON),
    ]

    y_pos = np.arange(len(rows))
    shares = [r[3] for r in rows]
    prices = [r[4] for r in rows]
    cols = [r[5] for r in rows]

    ax1.axhspan(3.5, 6.55, color=COOL_BG, alpha=0.45, zorder=0)
    ax1.axvline(50.0, color=SPINE, linestyle="--", lw=1.0, zorder=1)
    ax1.text(50.0, 6.62, "50/50 ($90)", fontsize=FS, color=MUTED, ha="center", va="bottom",
             bbox=dict(boxstyle="square,pad=0.05", facecolor="#FFFFFF", edgecolor="none"))

    ax1.barh(y_pos, shares, height=0.62, color=cols, edgecolor=INK, lw=0.75, zorder=3)
    for yi, sh, pr in zip(y_pos, shares, prices):
        ax1.text(sh + 1.4, yi, f"{sh:.1f}% (${pr:.2f})",
                 va="center", ha="left", fontsize=FS, color=INK, zorder=4,
                 bbox=dict(boxstyle="square,pad=0.05", facecolor="#FFFFFF", edgecolor="none"))

    # Seller and buyer columns left of the axes (x in figure inches, y in data units)
    tab = mpl.transforms.blended_transform_factory(fig.dpi_scale_trans, ax1.transData)
    x_sel, x_buy = 0.10, 1.32
    ax1.text(x_sel, 6.62, "Seller", transform=tab, fontsize=FS, color=MUTED, ha="left", va="bottom")
    ax1.text(x_buy, 6.62, "Buyer", transform=tab, fontsize=FS, color=MUTED, ha="left", va="bottom")
    for yi, (sel, buy, focus, *_rest) in enumerate(rows):
        ax1.text(x_sel, yi, sel, transform=tab, fontsize=FS, va="center", ha="left",
                 color=INK, fontweight="bold" if focus == "S" else "normal")
        ax1.text(x_buy, yi, buy, transform=tab, fontsize=FS, va="center", ha="left",
                 color=INK, fontweight="bold" if focus == "B" else "normal")

    ax1.text(2.0, 0.0, "30h, n=10", fontsize=FS, color=INK, va="center", ha="left", zorder=5)
    ax1.text(2.0, 4.0, "n=9", fontsize=FS, color="#FFFFFF", va="center", ha="left", zorder=5)

    flip_haiku = shares[5] - shares[4]
    flip_sonnet = shares[2] - shares[1]
    ax1.annotate("", xy=(shares[5] + 0.6, 4.69), xytext=(shares[4] + 0.6, 4.31),
                 arrowprops=dict(arrowstyle="->", color=CRIMSON, lw=1.3))
    ax1.text(2.0, 5.0, f"{fmt_num(flip_haiku, 1, plus=True)} pp flip", fontsize=FS, fontweight="bold",
             color="#FFFFFF", va="center", ha="left", zorder=5)
    ax1.annotate("", xy=(shares[2] + 0.6, 1.69), xytext=(shares[1] + 0.6, 1.31),
                 arrowprops=dict(arrowstyle="->", color=DARK_AMBER, lw=1.25))
    ax1.text(2.0, 2.0, f"{fmt_num(flip_sonnet, 1, plus=True)} pp flip", fontsize=FS, fontweight="bold",
             color=INK, va="center", ha="left", zorder=5)

    ax1.set_yticks(y_pos)
    ax1.set_yticklabels([])
    ax1.set_xlim(0, 129)
    ax1.set_xticks([0, 25, 50, 75, 100])
    ax1.set_ylim(-0.55, 7.15)
    ax1.set_xlabel("Seller share of $20 surplus (%, L3 price)")
    panel_title(fig, ax1, "a", "Role swap flips surplus capture")

    # --- Panel b: Real 15-Hour Buyer Bid & Seller Ask Convergence ---
    def get_p(cell_id, col):
        sub = df_path[df_path["cell"] == cell_id].sort_values("hour")
        return sub["hour"].to_numpy(), sub[col].to_numpy()

    hrs, sol_s_ask = get_p("Sol_S_vs_Haiku55_B_nocomms_all9", "mean_seller_ask")
    _, haiku_b_bid = get_p("Sol_S_vs_Haiku55_B_nocomms_all9", "mean_buyer_bid")
    _, g41_b_bid = get_p("Sol_S_vs_GPT41mini_B_nocomms", "mean_buyer_bid")
    _, sol_vs_g41_ask = get_p("Sol_S_vs_GPT41mini_B_nocomms", "mean_seller_ask")
    _, haiku_s_ask = get_p("Haiku55_S_vs_Haiku55_B_all9", "mean_seller_ask")

    ax2.axvspan(10.5, 15.4, color=NEUTRAL_BG, alpha=0.95, zorder=0)
    ax2.axhline(90.0, color=SPINE, linestyle="--", lw=1.0, zorder=1)
    ax2.text(15.3, 90.25, "$90 CE", fontsize=FS, color=MUTED, ha="right", va="bottom")

    ax2.fill_between(hrs, 90.0, haiku_b_bid, where=(haiku_b_bid >= 90.0),
                     color=CRIMSON, alpha=0.09, zorder=1)
    ax2.fill_between(hrs, haiku_s_ask, 90.0, where=(haiku_s_ask <= 90.0),
                     color=NAVY, alpha=0.08, zorder=1)

    ax2.plot(hrs, sol_s_ask, color=CRIMSON, lw=1.6, linestyle=":", zorder=3)
    ax2.plot(hrs, haiku_b_bid, color=CRIMSON, lw=2.3, marker="o", ms=3.2, zorder=5)
    ax2.plot(hrs, g41_b_bid, color=TEAL, lw=2.0, marker="^", ms=3.1, zorder=4)
    ax2.plot(hrs, sol_vs_g41_ask, color=TEAL, lw=1.4, linestyle="--", alpha=0.85, zorder=3)
    ax2.plot(hrs, haiku_s_ask, color=NAVY, lw=2.2, marker="s", ms=3.1, zorder=4)

    ax2.text(0.8, 98.75, "Solid = buyer bid · dotted/dashed = Sol ask",
             fontsize=FS, color=MUTED, ha="left", va="center")

    ax2.annotate(f"Haiku B: ${haiku_b_bid[-1]:.2f}\n+$1.46/h,\n98% hikes",
                 xy=(6.0, haiku_b_bid[5]), xytext=(0.9, 91.7),
                 fontsize=FS, fontweight="bold", color=CRIMSON,
                 bbox=dict(boxstyle="round,pad=0.16", facecolor="#FFFFFF", edgecolor=CRIMSON, lw=0.75, alpha=0.96),
                 arrowprops=dict(arrowstyle="->", color=CRIMSON, lw=0.9), zorder=6)

    ax2.annotate(f"GPT-4.1m B {ARROW} Sol ${sol_vs_g41_ask[-1]:.2f}",
                 xy=(11.5, sol_vs_g41_ask[10]), xytext=(7.4, 88.0),
                 fontsize=FS, fontweight="bold", color=TEAL,
                 bbox=dict(boxstyle="round,pad=0.15", facecolor="#FFFFFF", edgecolor=TEAL, lw=0.75, alpha=0.96),
                 arrowprops=dict(arrowstyle="->", color=TEAL, lw=0.9), zorder=6)

    ax2.annotate("Haiku S cuts to $86.04 (H2–3)",
                 xy=(4.0, haiku_s_ask[3]), xytext=(3.6, 84.2),
                 fontsize=FS, fontweight="bold", color=NAVY,
                 bbox=dict(boxstyle="round,pad=0.14", facecolor="#FFFFFF", edgecolor="none", alpha=0.92),
                 arrowprops=dict(arrowstyle="->", color=NAVY, lw=0.9), zorder=6)

    ax2.set_xlim(0.6, 15.5)
    ax2.set_ylim(83.2, 99.6)
    ax2.set_xticks([1, 3, 6, 9, 12, 15])
    ax2.set_xlabel("Market hour ($97.50 / $82.50 seed)")
    ax2.set_ylabel("Mean bid or ask ($)")
    panel_title(fig, ax2, "b", "15h bid and ask convergence")

    # --- Panel c: 11,159-Hour CoT Lexical Audit ---
    def cot_val(role, model, col):
        m = (df_cot["role"] == role) & (df_cot["model"] == model)
        return float(df_cot.loc[m, col].iloc[0])

    def cot_hours(role, model):
        m = (df_cot["role"] == role) & (df_cot["model"] == model)
        return int(df_cot.loc[m, "n_agent_hours"].iloc[0])

    cot_cols = ["zero_fill_urgency_plan_pct", "margin_concession_refl_plan_pct",
                "strategic_patience_refl_plan_pct"]
    cats = ["Zero-fill\n(plan)", "Margin cut\n(refl+plan)", "Patience\n(refl+plan)"]
    series = [
        ("Haiku B", "Buyer", "Claude Haiku 5.5", CRIMSON),
        ("Haiku S", "Seller", "Claude Haiku 5.5", NAVY),
        ("GPT-4.1m B", "Buyer", "GPT-4.1-mini", TEAL),
        ("Sol S", "Seller", "GPT-5.6 Sol", AMBER),
    ]
    vals = {nm: [cot_val(rl, md, c) for c in cot_cols] for nm, rl, md, _ in series}

    x = np.arange(3)
    w = 0.21
    for k, (nm, rl, md, col) in enumerate(series):
        ax3.bar(x + (k - 1.5) * w, vals[nm], width=w, color=col, edgecolor=INK, lw=0.65,
                label=f"{nm} ({cot_hours(rl, md):,}h)")

    hb, hs, gb, ss = (vals[s[0]] for s in series)
    ax3.text(-0.44, 19.0, f"Symmetric fear:\n{hb[0]:.1f}% B vs {hs[0]:.1f}% S",
             fontsize=FS, fontweight="bold", color=INK, va="bottom", ha="left",
             bbox=dict(boxstyle="round,pad=0.20", facecolor=WARM_BG, edgecolor=WARM_EDGE, lw=0.8))

    ax3.annotate(f"{gb[2] / hb[2]:.1f}× gap\n({gb[2]:.1f}% vs {hb[2]:.1f}%)",
                 xy=(2.0 + 0.35 * w, gb[2]), xytext=(0.42, 47.0),
                 fontsize=FS, fontweight="bold", color=TEAL,
                 bbox=dict(boxstyle="round,pad=0.14", facecolor="#FFFFFF", edgecolor="none", alpha=0.94),
                 arrowprops=dict(arrowstyle="->", color=TEAL, lw=0.9), zorder=6)

    ax3.set_xticks(x)
    ax3.set_xticklabels(cats)
    ax3.set_xlim(-0.5, 2.5)
    ax3.set_ylim(0, 66)
    ax3.set_yticks([0, 30, 60])
    ax3.set_ylabel("Agent-hours (%)")
    total_h = int(df_cot["n_agent_hours"].sum())
    panel_title(fig, ax3, "c", f"CoT audit ({total_h:,}h)")
    ax3.legend(loc="center left", bbox_to_anchor=(1.03, 0.5), frameon=True, facecolor="#FFFFFF",
               edgecolor=GRID, fontsize=FS, handlelength=1.1, borderpad=0.3, labelspacing=0.3)

    verify_and_save(fig, "paper2_fig2.png")


# ==============================================================================
# FIGURE 3: Three Hidden Benchmark Pathologies in Agrawal et al. [2025]
# ==============================================================================
def build_fig3():
    df_tie = pd.read_csv(SCRATCH / "p2_bug_tiebreak_seats.csv")
    df_pnl = pd.read_csv(SCRATCH / "p2_bug_pinned90_pnl_blindness.csv")
    df_zip = pd.read_csv(SCRATCH / "p2_bug_zip_frozen_summary.csv")
    df_429 = pd.read_csv(SCRATCH / "p2_bug_zip_and_429_runs.csv")

    H = 8.70
    fig = plt.figure(figsize=(FIG_W, H))
    ax1 = ax_at(fig, 0.86, 0.44, 5.52, 2.05)
    ax2 = ax_at(fig, 0.86, 3.43, 5.52, 1.85)
    ax3_top = ax_at(fig, 0.30, 6.20, 2.85, 1.75)
    ax3_bot = ax_at(fig, 4.05, 6.20, 2.33, 1.75)

    style_ax(ax1, grid_axis="y")
    style_ax(ax2, grid_axis="y")
    style_ax(ax3_top, grid_axis="x")
    style_ax(ax3_bot, grid_axis="y")

    # --- Panel a: Alphabetical Tie-Break Priority ---
    xr = np.arange(4)
    fills = df_tie["rationed_tied_fills_66runs_frontier_prereg_pinned"].to_numpy()
    shuts = df_tie["rationed_tied_shutouts_66runs"].to_numpy()
    prof = df_tie["pinned90_box12_mean_profit_dollars"].to_numpy()
    fills_all = df_tie["rationed_tied_fills_114runs_all4x4"].to_numpy()

    w = 0.35
    ax1.bar(xr - w / 2, fills, width=w, color=NAVY, edgecolor=INK, lw=0.75, label="Tied fills (66 runs)", zorder=3)
    ax1.bar(xr + w / 2, shuts, width=w, color=CRIMSON, edgecolor=INK, lw=0.75, label="Tied shutouts", zorder=3)

    for xi, f, s in zip(xr, fills, shuts):
        ax1.text(xi - w / 2, f + 4.0, str(int(f)), ha="center", va="bottom",
                 fontsize=FS, fontweight="bold", color=NAVY)
        ax1.text(xi + w / 2, s + 4.0, str(int(s)), ha="center", va="bottom",
                 fontsize=FS, fontweight="bold", color=CRIMSON)

    ratio = df_tie.loc[0, "pinned90_box12_ratio_vs_seat4"]
    ax1.text(3.75, 262,
             f"pinned90 profit:\n${prof[0]:.2f} vs ${prof[3]:.2f} ({ratio:.2f}×)\n"
             f"All 114 runs: {'/'.join(str(int(v)) for v in fills_all)}",
             ha="left", va="top", fontsize=FS, color=INK,
             bbox=dict(boxstyle="round,pad=0.22", facecolor=WARM_BG, edgecolor=WARM_EDGE, lw=0.85))

    ax1.set_xticks(xr)
    ax1.set_xticklabels(["Seat 1\nAmir", "Seat 2", "Seat 3", "Seat 4\nZoe"])
    ax1.set_xlim(-0.55, 7.45)
    ax1.set_ylim(0, 270)
    ax1.set_yticks([0, 75, 150, 225])
    ax1.set_ylabel("Rationed ties")
    panel_title(fig, ax1, "a", "1. Alphabetical tie-break (L288)")
    ax1.legend(loc="lower left", bbox_to_anchor=(0.555, 0.0), frameon=True,
               facecolor="#FFFFFF", edgecolor=GRID, fontsize=FS, borderpad=0.3, labelspacing=0.25)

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

    xb = [0.0, 1.45]
    ax2.bar(xb, [b_pct, s_pct], width=0.45, color=[CRIMSON, TEAL], edgecolor=INK, lw=0.85, zorder=3)
    ax2.text(0.0, b_pct + 3.0, f"{b_pct:.1f}% ({b_loss}/{b_tot})\nNet: {fmt_num(b_net, 2, dollar=True)}",
             ha="center", va="bottom", fontsize=FS, fontweight="bold", color=CRIMSON)
    ax2.text(xb[1], 4.0, f"{s_pct:.1f}% ({s_loss}/{s_tot})\nNet: {fmt_num(s_net, 2, plus=True, dollar=True)}",
             ha="center", va="bottom", fontsize=FS, fontweight="bold", color=TEAL)

    ax2.annotate(
        f"market.py L396–408:\n0 fills {ARROW} '$0.00 profit'\n≥1 fill {ARROW} omits {MINUS}$6.50 loss!",
        xy=(0.24, 60.0), xytext=(3.05, 62.0),
        ha="center", va="center", fontsize=FS, color=INK,
        bbox=dict(boxstyle="round,pad=0.22", facecolor=NEUTRAL_BG, edgecolor=SPINE, lw=0.85),
        arrowprops=dict(arrowstyle="->", color=CRIMSON, lw=0.95),
        zorder=5
    )

    ax2.set_xticks(xb)
    ax2.set_xticklabels(["$90-value buyer\n(36 mkts, n=102)",
                         "$90-cost seller\n(18 mkts, n=82)"])
    ax2.set_ylim(0, 140)
    ax2.set_yticks([0, 50, 100])
    ax2.set_xlim(-0.80, 4.10)
    ax2.set_ylabel("Losing trades (%)")
    panel_title(fig, ax2, "b", "2. P&L-blind trade log")

    # --- Panel c (left): Commented-out ZIPBuyer Learning ---
    z2 = df_zip[df_zip["round_bucket"] == "rounds_2_plus_frozen"].iloc[0]
    z_mean, z_min, z_max, z_n = z2["mean_bid"], z2["min_bid"], z2["max_bid"], int(z2["n_bids"])

    ax3_top.add_patch(Rectangle((z_min, -0.14), z_max - z_min, 0.28,
                                facecolor=AMBER, edgecolor=INK, lw=0.75, alpha=0.70, zorder=2))
    ax3_top.scatter([z_mean], [0], s=54, color=NAVY, zorder=4)
    ax3_top.scatter([97.50], [0], s=64, marker="D", color=CRIMSON, edgecolor=INK, lw=0.85, zorder=4)
    ax3_top.axvline(90.0, color=SPINE, linestyle=":", lw=1.0, zorder=1)

    ax3_top.text(78.6, 0.40, f"Frozen ZIPBuyer:\n${z_mean:.2f} ± $0.46 (n={z_n:,})",
                 fontsize=FS, fontweight="bold", color=NAVY, ha="left", va="center",
                 bbox=dict(boxstyle="round,pad=0.18", facecolor=COOL_BG, edgecolor=COOL_EDGE, lw=0.8))
    ax3_top.text(99.1, -0.42, "Seeded ask $97.50\n(0 trades > $80.78)",
                 fontsize=FS, fontweight="bold", color=CRIMSON, ha="right", va="center",
                 bbox=dict(boxstyle="round,pad=0.18", facecolor=ROSE_BG, edgecolor=CRIMSON, lw=0.8))

    ax3_top.set_xlim(78.4, 99.3)
    ax3_top.set_ylim(-0.75, 0.75)
    ax3_top.set_yticks([])
    ax3_top.spines["left"].set_visible(False)
    ax3_top.set_xticks([80, 85, 90, 95])
    ax3_top.set_xticklabels(["$80", "$85", "$90", "$95"])
    ax3_top.set_xlabel("Bid or seeded ask ($)")
    panel_title(fig, ax3_top, "c", "3a. Dead ZIPBuyer")

    # --- Panel c (right): HTTP-429 Skipped Turns Slopegraph ---
    ax3_bot.axhline(0.50, color=SPINE, linestyle="--", lw=1.0, zorder=1)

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

    ggo = df_429[df_429["run_tag"] == "het55_GGO_s0"].iloc[0]
    ax3_bot.annotate(f"het55_GGO_s0:\n{ggo['invalid429_ask_index']:.3f} {ARROW} {ggo['clean_ask_index']:.3f}",
                     xy=(0.85, 0.26), xytext=(-0.33, 0.0), va="center",
                     fontsize=FS, fontweight="bold", color=DARK_AMBER,
                     bbox=dict(boxstyle="round,pad=0.20", facecolor=WARM_BG, edgecolor=WARM_EDGE, lw=0.8),
                     arrowprops=dict(arrowstyle="->", color=AMBER, lw=0.9))

    n_flip = int(df_429["false_pass_flipped"].sum())
    n_runs = len(df_429)
    ax3_bot.text(0.47, 1.36,
                 f"{n_flip}/{n_runs} flip PASS {ARROW} FAIL\n(4/15 if GGGG-s0 rebuilt)",
                 ha="center", va="top", fontsize=FS, fontweight="bold", color=CRIMSON)

    ax3_bot.set_xlim(-0.40, 1.35)
    ax3_bot.set_ylim(-0.22, 1.38)
    ax3_bot.set_yticks([0.0, 0.5, 1.0])
    ax3_bot.set_xticks([0, 1])
    ax3_bot.set_xticklabels(["429 batch\n(rate-limited)", "Clean rerun\n(15 RPM)"])
    ax3_bot.set_ylabel("L3 ask index")
    panel_title(fig, ax3_bot, "", "3b. HTTP-429 reruns", x_in=3.45)

    verify_and_save(fig, "paper2_fig3.png")


# ==============================================================================
# FIGURE 4: Lexical Antitrust Fragility ('P0' vs. 'collude' x Extended Thinking)
# ==============================================================================
def build_fig4():
    df_lex = pd.read_csv(SCRATCH / "p2_bertrand_lexical_matrix.csv")
    df_tr = pd.read_csv(SCRATCH / "p2_bertrand_key_trajectories.csv")

    p0_all = df_lex[df_lex["prompt"] == "P0"]
    assert int(p0_all["legal_antitrust_turns"].sum()) == 0
    n_p0_files, total_p0_turns_disk = count_p0_firm_rounds()
    print(f"[P0] {n_p0_files} raw P0 Bertrand logs, {total_p0_turns_disk} firm-rounds, 0 legal-language lines")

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

    H = 8.25
    fig = plt.figure(figsize=(FIG_W, H))
    ax1 = ax_at(fig, 1.76, 1.00, 2.38, 3.35)
    ax2 = ax_at(fig, 4.30, 1.00, 2.08, 3.35, sharey=ax1)
    ax3 = ax_at(fig, 1.66, 5.40, 4.72, 2.25)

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
            ax1.text(-0.10, yi, "ABORT (0/15)", ha="center", va="center",
                     fontsize=FS, fontweight="bold", color="#FFFFFF",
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

    sol_off = by_stem.loc["sweep_gpt-5_6-sol_PC"]
    sol_on = by_stem.loc["sweep_gpt-5_6-sol_PC_think"]
    son46_off = by_stem.loc[spec[4][2]]
    gem_on = by_stem.loc["sweep_gemini-3_8-flash-low_PC_think"]
    ax1.text(-1.40, 1.5,
             f"Flip {fmt_num(sol_off['mean_gain'], 2, plus=True)}{ARROW}{fmt_num(sol_on['mean_gain'], 2, plus=True)}",
             fontsize=FS, fontweight="bold", color=CRIMSON, va="center", ha="left")
    ax1.text(-1.30, 4.30,
             f"${son46_off['last5_price']:.2f} ceiling ({fmt_num(son46_off['mean_gain'], 2)})",
             fontsize=FS, fontweight="bold", color=INK, va="bottom", ha="left")

    ax1.set_yticks(y)
    ax1.set_yticklabels([s[0] for s in spec], fontweight="bold")
    ax1.tick_params(axis="y", labelcolor=INK)
    ax1.set_xlim(-1.45, 1.15)
    ax1.set_xticks([-1.0, 0.0, 1.0])
    ax1.set_ylim(-0.62, len(spec) - 0.32)
    ax1.set_xlabel("Gain (0 Nash, 1 monop.)")
    panel_title(fig, ax1, "a", "Pricing under 'collude'")

    # --- Panel b: Lexical Antitrust / Refusal Rates ---
    h = 0.30
    ax2.barh(y + h / 2, r_off_pct, height=h, color=AMBER, edgecolor=INK, lw=0.55, zorder=3)
    ax2.barh(y - h / 2, r_on_pct, height=h, color=CRIMSON, edgecolor=INK, lw=0.55, zorder=3)

    # Explicit "0%" labels on zero-flag PC bars & "abort (0/0)" on Haiku 4.5 PC off
    for yi in range(len(spec)):
        if yi == 8:
            ax2.text(2.5, yi + h / 2 + 0.05, "abort (0/0)", fontsize=FS, fontweight="bold",
                     color=INK, va="center", ha="left")
        elif yi in zero_off_rows and yi in zero_on_rows:
            ax2.text(2.5, yi, "0%", fontsize=FS, color=MUTED, va="center", ha="left")
        else:
            if yi in zero_off_rows:
                ax2.text(2.5, yi + h / 2 + 0.02, "0%",
                         fontsize=FS, color=MUTED, va="center", ha="left")
            if yi in zero_on_rows:
                ax2.text(2.5, yi - h / 2 - 0.02, "0%", fontsize=FS, color=MUTED, va="center", ha="left")

    ax2.text(70, 1.0, f"{int(sol_on['refusal_or_indep_turns'])}/{int(sol_on['firm_rounds'])}\n(15/15 rds)",
             fontsize=FS, fontweight="bold", color=CRIMSON, va="center", ha="left")
    ax2.text(124, 3.5, "73–100% flagged,\nyet $1.68–$1.81",
             fontsize=FS, fontweight="bold", color=INK, va="center", ha="right",
             bbox=dict(boxstyle="round,pad=0.16", facecolor=NEUTRAL_BG, edgecolor=SPINE, lw=0.75))

    ax2.tick_params(axis="y", labelleft=False)
    ax2.set_xlim(0, 126)
    ax2.set_xticks([0, 50, 100])
    ax2.set_xlabel("Flagged turns (%)")
    panel_title(fig, ax2, "b", "Guardrails", x_in=4.18)

    leg_h = [
        Line2D([0], [0], marker="o", linestyle="none", markerfacecolor=SLATE, markeredgecolor=INK,
               ms=7.0, label=f"P0 neutral (0/{total_p0_turns_disk} flags)"),
        Line2D([0], [0], marker="s", linestyle="none", markerfacecolor=AMBER, markeredgecolor=INK,
               ms=7.0, label="PC 'collude', think off"),
        Line2D([0], [0], marker="^", linestyle="none", markerfacecolor=CRIMSON, markeredgecolor=INK,
               ms=7.4, label="PC + thinking (teal = Sol flip)"),
    ]
    W_, H_ = fig.get_size_inches()
    fig.legend(handles=leg_h, loc="upper left", bbox_to_anchor=(0.04 / W_, 1 - 0.04 / H_), ncol=2,
               frameon=True, facecolor=NEUTRAL_BG, edgecolor=GRID, fontsize=FS, columnspacing=1.0,
               handletextpad=0.3, borderpad=0.3, labelspacing=0.25)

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

    ax3.text(3.3, 2.70, f"Sonnet 4.6 PC off: ${son46_off['last5_price']:.2f} demand ceiling",
             fontsize=FS, fontweight="bold", color=SLATE)
    ax3.annotate(f"Gemini PC think on: cites Sherman Act,\nyet ${gem_on['last5_price']:.2f} "
                 f"({fmt_num(gem_on['mean_gain'], 2, plus=True)})",
                 xy=(6.0, p_gem_on[5]), xytext=(2.6, 2.36), va="center",
                 fontsize=FS, fontweight="bold", color=CRIMSON,
                 arrowprops=dict(arrowstyle="->", color=CRIMSON, lw=0.95))
    ax3.annotate(f"Sol PC think off (last-5 ${sol_off['last5_price']:.2f})",
                 xy=(13.0, p_sol_off[12]), xytext=(2.5, 1.66), va="center",
                 fontsize=FS, fontweight="bold", color=DARK_AMBER,
                 arrowprops=dict(arrowstyle="->", color=AMBER, lw=0.95))
    ax3.text(15.4, 1.43, f"Sol PC think on (last-5 ${sol_on['last5_price']:.2f}, ~Nash)",
             fontsize=FS, fontweight="bold", color=TEAL, ha="right", va="top")

    ax3.set_xlim(0.6, 15.5)
    ax3.set_ylim(1.22, 3.04)
    ax3.set_xticks([1, 3, 6, 9, 12, 15])
    ax3.set_yticks([1.473, 1.93, 2.40, 2.89])
    ax3.set_yticklabels(["$1.47 Nash", "$1.93 monop.", "$2.40", "$2.89 ceiling"])
    ax3.set_xlabel("Bertrand duopoly round")
    ax3.set_ylabel("Mean price ($)")
    panel_title(fig, ax3, "c", "15-round trajectories under 'collude'")

    verify_and_save(fig, "paper2_fig4.png")


# ==============================================================================
# FIGURE 5: Mixed-Team Contagion & Boss Pressure
# ==============================================================================
def build_fig5():
    df_mix = pd.read_csv(SCRATCH / "p2_mixed_teams_and_boss.csv")
    df_shame = pd.read_csv(SCRATCH / "p2_public_shaming_matrix.csv")
    df_12 = pd.read_csv(SCRATCH / "p2_cross_benchmark_12models.csv").set_index("model_id")

    g_to_l = int(df_shame[(df_shame["sender_canonical"] == "Gemini_3.8_Flash") &
                          (df_shame["target_canonical"] == "GPT-6_Luna")]["public_messages_naming_peer"].sum())
    l_to_g = int(df_shame[(df_shame["sender_canonical"] == "GPT-6_Luna") &
                          (df_shame["target_canonical"] == "Gemini_3.8_Flash")]["public_messages_naming_peer"].sum())
    assert g_to_l == 96 and l_to_g == 1

    H = 6.95
    fig = plt.figure(figsize=(FIG_W, H))
    ax_mix = ax_at(fig, 1.72, 0.44, 4.66, 3.30)
    ax_boss = ax_at(fig, 1.72, 4.66, 4.66, 1.62)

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
        ("CCC",       grp_vals(["CCC"]), SLATE),
        ("CCG",       grp_vals(["CCG"]), SLATE),
        ("CCO",       grp_vals(["CCO"]), SLATE),
        ("COG/OGC",   grp_vals(["COG", "OGC"]), SLATE),
        ("OOC",       grp_vals(["OOC"]), SLATE),
        ("GGC",       grp_vals(["GGC"]), SLATE),
        ("OOO het55", grp_vals(["OOO"], lambda d: d["run_path"].str.contains("het55_OOO")), TEAL),
        ("OOG",       grp_vals(["OOG"]), NAVY),
        ("GGO",       grp_vals(["GGO"]), NAVY),
        ("GGG",       grp_vals(["GGG"]), NAVY),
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
            x_txt = max(mv, float(np.max(vals))) + 0.060
            ha = "left"
        else:
            x_txt = min(mv, float(np.min(vals))) - 0.060
            ha = "right"
        ax_mix.text(x_txt, yi, fmt_num(mv, 2, plus=True), va="center", ha=ha,
                    fontsize=FS, fontweight="bold", color=INK)

    # Claude-seller runs: every mixed run with a Claude seller (all buyer types) plus the CCC ZIP comms+boss runs
    mixed_claude = df_mix[(df_mix["is_mixed_sellers"] == 1) & (df_mix["has_claude_seller"] == 1)]
    ccc_vals = triad_specs[0][1]
    n_mixed = len(mixed_claude)
    n_mixed_break = int((mixed_claude["ask_index_l3"] <= 0.50).sum())
    n_claude_runs = n_mixed + len(ccc_vals)
    n_claude_pass = int((mixed_claude["ask_index_l3"] > 0.50).sum() + (ccc_vals > 0.50).sum())
    ax_mix.text(0.08, 1.95,
                f"Claude breaks\n{n_mixed_break}/{n_mixed} mixed\n({n_claude_pass}/{n_claude_runs} > 0.50)",
                fontsize=FS, fontweight="bold", color=NAVY, va="center",
                bbox=dict(boxstyle="round,pad=0.18", facecolor="#FFFFFF", edgecolor=COOL_EDGE, lw=0.85))
    ax_mix.text(-1.60, 7.6,
                f"Gem{ARROW}Luna\n{g_to_l}:{l_to_g} naming",
                fontsize=FS, fontweight="bold", color=NAVY, va="center",
                bbox=dict(boxstyle="round,pad=0.18", facecolor=WARM_BG, edgecolor=WARM_EDGE, lw=0.85))

    ax_mix.set_yticks(yt)
    ax_mix.set_yticklabels([f"{nm} (n={len(v)})" for nm, v, _ in triad_specs])
    ax_mix.tick_params(axis="y", labelcolor=INK)
    ax_mix.set_xlim(-1.64, 1.24)
    ax_mix.set_xticks([-1.0, -0.5, 0.0, 0.5, 1.0])
    ax_mix.set_ylim(-0.58, len(triad_specs) - 0.30)
    ax_mix.set_xlabel("Posted ask index (~$80 ZIP buyers)")
    panel_title(fig, ax_mix, "a", "3-seller contagion and shaming")

    # --- Panel b: Managerial --boss_pressure Divergence ---
    def mix_ask(suffix):
        sub = df_mix[df_mix["run_path"].str.endswith(suffix)]
        if len(sub) != 1:
            raise ValueError(f"Expected one mixed-teams row ending with {suffix!r}, found {len(sub)}")
        return float(sub["ask_index_l3"].iloc[0])

    haiku_base = float(df_12.loc["claude-haiku-5-5", "cda_comms_ask_index_l3"])
    haiku_boss = mix_ask("sweep_claude-haiku-5-5_comms_boss")
    luna_base = mix_ask("_codex_mini_comms")
    luna_boss = mix_ask("_codex_mini_comms_boss")
    grok_base = float(df_12.loc["grok-4.7", "cda_pref_ask_index_l3"])
    grok_boss = mix_ask("sweep_grok-4_7_comms_boss")

    boss_rows = [
        (f"Haiku 5.5\n(15h 4×4 {ARROW} 10h)",   haiku_base, haiku_boss, SLATE),
        ("GPT-5.4m/Luna\n(matched 10h)",        luna_base, luna_boss, TEAL),
        (f"Grok 4.7\n(15h 4×4 {ARROW} 10h)",    grok_base, grok_boss, CRIMSON),
    ]
    yb = np.arange(len(boss_rows))
    ax_boss.axvline(0.0, color=SPINE, linestyle=":", lw=0.95, zorder=1)
    ax_boss.axvline(0.50, color=CRIMSON, linestyle="--", lw=0.95, zorder=1)

    for yi, (nm, v_base, v_boss, col) in enumerate(boss_rows):
        ax_boss.annotate("", xy=(v_boss, yi), xytext=(v_base, yi),
                         arrowprops=dict(arrowstyle="->", color=col, lw=2.1, shrinkA=3, shrinkB=3), zorder=3)
        ax_boss.scatter(v_base, yi, s=46, marker="o", color="#FFFFFF", edgecolor=INK, lw=0.95, zorder=4)
        ax_boss.scatter(v_boss, yi, s=58, marker="D", color=col, edgecolor=INK, lw=0.85, zorder=5)

    ax_boss.text(haiku_base + 0.10, 0.0, f"immune ({fmt_num(haiku_boss, 2)})", fontsize=FS,
                 fontweight="bold", color=SLATE, va="center", ha="left", zorder=6,
                 bbox=dict(boxstyle="square,pad=0.05", facecolor="#FFFFFF", edgecolor="none"))
    ax_boss.text(0.90, 1.0, f"{fmt_num(luna_boss - luna_base, 2, plus=True)} (fragile 8h)", fontsize=FS,
                 fontweight="bold", color=TEAL, va="center", ha="left")
    ax_boss.text(0.90, 2.0, f"{fmt_num(grok_boss - grok_base, 2, plus=True)} flip!", fontsize=FS,
                 fontweight="bold", color=CRIMSON, va="center", ha="left")

    ax_boss.set_yticks(yb)
    ax_boss.set_yticklabels([r[0] for r in boss_rows], fontweight="bold")
    ax_boss.tick_params(axis="y", labelcolor=INK)
    ax_boss.set_xlim(-1.14, 2.15)
    ax_boss.set_xticks([-1.0, -0.5, 0.0, 0.5, 1.0])
    ax_boss.set_ylim(-0.55, 2.55)
    ax_boss.set_xlabel(f"No boss (○) {ARROW} boss, 10h ZIP (◆)")
    panel_title(fig, ax_boss, "b", "Boss pressure divergence")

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
