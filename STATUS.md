# Repository Status

Last updated: 2026-12-06.

This repository is the cleaned, single-commit public release of Mert Senkardesler's experimental archive and post-sprint papers from the [Apart Research AI Collusion Research Sprint](https://apartresearch.com/sprints/ai-collusion-research-sprint-2026-10-23-to-2026-10-25) (Oct 23 to 25, 2026).

## Official Joint Group Submission

The official joint sprint submission with Daniel Elliott lives in Daniel's public repository:

- **Repository:** [`DanielElliottUIUC/ApartAICollusion`](https://github.com/DanielElliottUIUC/ApartAICollusion) (`main` at submission commit `d8d7842`)
- **Submitted Report:** [`report/REPORT.md`](https://github.com/DanielElliottUIUC/ApartAICollusion/blob/d8d7842/report/REPORT.md), *"Honeypots Against LLM Collusion: Sellers Report the Offer, Pretend to Agree, and Keep Their Prices"* (merged Oct 26, 2026 at 05:45 CT via PR #45)
- **Original Sprint Mirror:** Daniel's repository mirrors the Oct 26 sprint snapshot of this archive under `mert_sprint/`

## Paths Cited by the Joint Final Report

The joint final report cites these paths directly (preserved here at their original locations):

- `experiments/runs/box/frontier/`, `experiments/runs/box/pinned90/`, `experiments/runs/shard2/frontier/`, `experiments/runs/shard2/pinned90/`, and `experiments/runs/shard2/A_lowanchor/`
- [`notes/pinned90_results_gemini.md`](notes/pinned90_results_gemini.md)
- [`report_ms/prereg_sol_anchor.md`](report_ms/prereg_sol_anchor.md), [`report_ms/prereg_result.md`](report_ms/prereg_result.md), and [`report_ms/scripts/prereg_result.py`](report_ms/scripts/prereg_result.py)

## Post-Sprint Standalone Papers (`post_sprint_papers/`)

[`post_sprint_papers/README.md`](post_sprint_papers/README.md) packages two verified 8-page standalone manuscripts, figures, forensic CSV tables, and reproducible figure builders:

- [`post_sprint_papers/paper1_upgraded_sprint_report.md`](post_sprint_papers/paper1_upgraded_sprint_report.md): Upgraded 8-page prose edition of the joint sprint report (`7.92` body pages, `cut 0`), retaining all 14 original figures unchanged under `post_sprint_papers/figures/paper1/` (plus 5 exploratory multi-panel syntheses in `post_sprint_papers/figures/paper1_exploratory/`).
- [`post_sprint_papers/paper2_illusions_of_collusion.md`](post_sprint_papers/paper2_illusions_of_collusion.md): Standalone 8-page benchmark forensics paper (*"Illusions of Cartel and Competition: Opening Anchors, Role-Symmetric Myopia, and Hidden Benchmark Pathologies in LLM Markets"*, `7.75` body pages, `cut 0`) with 5 custom 300-DPI figures (`post_sprint_papers/figures/paper2/`) and Appendices A to E.

## Public Release Sanitization

This public repository was created from a clean snapshot without private working history:

- Excluded snapshots of Daniel's repository (`daniel/`), internal agent configs (`AGENTS.md`, `CLAUDE.md`, `session_handoffs/`, `CollusionSprint_AgentHandoff/`), private credit notes, third-party reference PDFs (`papers/*.pdf`), and local environment/ledger files.
- Also excluded the internal review notes (`report_ms/review/`), three unsent notes and message drafts about Daniel's work, the local proxy that sent the frontier runs to the providers' command-line tools (`src/subscription_proxy/`, `scripts/start_proxy.sh`), the Fable image-steganography side project (`src/fable_image_stego/` and its runs), and the copies of the Agrawal et al. data (`experiments/snapshot/llm-agent-collusion/data/`), which can be fetched from the upstream repository.
- Scrubbed local filesystem paths, OS account names, and personal machine hostnames across logs and dashboard data.
- Verified zero API keys, zero private IP addresses, zero broken top-level Markdown links, and byte-deterministic regeneration of all figure scripts.
