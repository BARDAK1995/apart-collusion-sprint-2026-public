# Post-Sprint Two-Paper Package (`post_sprint_papers/`)

This directory packages our two standalone 8-page post-sprint manuscripts, publication figures, verified forensic CSV datasets, and figure generation scripts built from the Apart AI Collusion Research Sprint archive.

## Manuscripts & Verified Page Budgets

Both manuscripts pass the joint submission's budget checker (`scripts/report_budget.py <paper.md> --target 8` from [`DanielElliottUIUC/ApartAICollusion`](https://github.com/DanielElliottUIUC/ApartAICollusion) at commit `d8d7842`) with zero prose cuts required and zero `TODO` or HTML comment markers. The counts below were measured on 2026-12-19, after the corrections of that date. Paper 2 now sits at the 8-page limit.

| Manuscript | Focus | Body Pages (`--target 8`) | Body Words | Body Figures | Abstract Words | Appendix Figures / Tables |
|---|---|---:|---:|---:|---:|---|
| [`paper1_upgraded_sprint_report.md`](paper1_upgraded_sprint_report.md) | *Honeypots Against LLM Collusion: Sellers Report the Offer, Pretend to Agree, and Keep Their Prices* — upgraded prose edition of the joint sprint report retaining all 14 original figures unchanged | **7.95** (`cut 0`) | 2,396 | 5 (`figures/paper1/`) | 189 (`PASS`) | Appendices A–D (9 Appendix D figures) |
| [`paper2_illusions_of_collusion.md`](paper2_illusions_of_collusion.md) | *Illusions of Cartel and Competition: Opening Anchors, Role-Symmetric Myopia, and Hidden Benchmark Pathologies in LLM Markets* — cross-institution rank inversion ($n = 12$, $\rho = -0.629$), pre-specified Sol opening-anchor causation, 11,159-hour buyer–seller zero-fill phobia, 3 double-auction harness pathologies, lexical antitrust fragility, and mixed teams | **8.00** (`cut 0`) | 2,415 | 5 (`figures/paper2/`) | 202 (`PASS`) | Appendices A–E (8 forensic tables) |

## Directory Layout

- `paper1_upgraded_sprint_report.md` — Standalone 8-page Paper 1 manuscript with portable relative `figures/paper1/*.png` links.
- `paper2_illusions_of_collusion.md` — Standalone 8-page Paper 2 manuscript with portable relative `figures/paper2/*.png` links.
- `figures/paper1/` — All 14 original `REPORT.md` figures, copied from Daniel Elliott's repository [`DanielElliottUIUC/ApartAICollusion`](https://github.com/DanielElliottUIUC/ApartAICollusion). Their builders live in that repository; this archive has no builder for them (`fig1_market.png`..`fig5_warning.png` in the 8-page body; `figD1_seat5_path.png`, `figD_report_timing.png`, `fig_pretrend.png`, `figD3_aa_noise.png`, `figD_offer_position.png`, `figD_two_runs.png`, `figD_opening_price.png`, `figD_hour1_asks.png`, `ms_fig3_talk_vs_price.png` in Appendix D).
- `figures/paper1_exploratory/` — Seventeen 300-DPI single-panel exploratory figures for Paper 1 (`paper1_fig1a.png`..`paper1_fig5d.png`), made for slides and extended visual reference. The number names one of the five mechanisms, and the letter names the panel.
- `figures/paper2/` — Five 300-DPI multi-panel publication figures for Paper 2 (`paper2_fig1.png`..`paper2_fig5.png`).
- `data/paper1/` — Nine verified CSV tables (`p1_*.csv`) and the forensic audit dossier (`p1_dossier.md`) backing Paper 1.
- `data/paper2/` — Seventeen verified CSV tables (`p2_*.csv`) and the forensic audit dossier (`p2_dossier.md`) backing Paper 2.
- `scripts/` — Two 300-DPI figure builders (`build_p1_figs.py` for `figures/paper1_exploratory/`, `build_p2_figs.py` for `figures/paper2/`). They read only committed files of this repository: the CSVs under `data/`, and for Paper 2 also the raw Bertrand logs under `experiments/`. Each figure is drawn at its 6.50 in print width. The builders stop with an error if any title is below 16 pt, any axis label below 14 pt or any other text below 12 pt, or if text overlaps other text or leaves the figure. The PNGs carry no software or date metadata.

## Reproducing Figures & Budget Checks

From the repository root:

```bash
# Optional: verify the 8-page budget using scripts/report_budget.py from DanielElliottUIUC/ApartAICollusion (commit d8d7842)
# python path/to/ApartAICollusion/scripts/report_budget.py post_sprint_papers/paper1_upgraded_sprint_report.md --target 8
# python path/to/ApartAICollusion/scripts/report_budget.py post_sprint_papers/paper2_illusions_of_collusion.md --target 8

python post_sprint_papers/scripts/build_p1_figs.py
python post_sprint_papers/scripts/build_p2_figs.py
```

## License

The code in this directory is under the MIT License (`LICENSE` at the repository root). The authors' papers, figures and data are under CC BY 4.0 (`LICENSE-docs` at the repository root).
