# report_ms: our version of the report (frozen)

This folder holds our own version of the sprint report, written on Oct 25 and 26 for Daniel to take whole or in part.
The joint final report is Daniel's `report/REPORT.md` in DanielElliottUIUC/ApartAICollusion (`main` at `d8d7842`),
and it supersedes this version.

The final report cites three files here, so they must stay at these paths:

- `prereg_sol_anchor.md`, the protocol of the pre-specified Sol opening-price test;
- `prereg_result.md`, its result;
- `scripts/prereg_result.py`, which computes every number in the result (run it from the repository root).

## Contents

| Path | Contents |
| --- | --- |
| report/REPORT.md | Our version of the report (v3, body 9 pages). Its PDFs are not in this repository. `scripts/render_report.py` builds them into `report/build/`. It needs Windows, Microsoft Word and the package in `requirements-render.txt`. |
| report/figures/ | Its figures and diagrams. `scripts/figures/` and `scripts/diagrams/` make them; see `figures_README.md` and `diagrams_README.md`. |
| supplement/ | Supplementary figures with their sections, data and scripts. |
| data/ | The run tables behind the figures: our runs, quotes and pre-specified test, and extracts of Daniel's data. |
| drafts/ | Two earlier drafts as PDFs (Oct 25, 21:13 and 21:43 CT). |
| FACTCHECK.md, provenance.md, pro_checks.md | Fact-checks of the numbers, of the harness's high opening, and of an outside review. |
| model_profiles.md, quotes_candidates.md | Seller behavior per model, and candidate quotes for the report. |

The figure scripts read only files in this repository. Their package versions are pinned in `requirements.txt`.
Some data and quotes come from Daniel's repository and from the upstream harness. `scripts/verify_sources.py` at
the repository root checks them against those repositories at fixed commits.
