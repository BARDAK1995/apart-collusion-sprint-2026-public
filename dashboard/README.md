# Agent monitor dashboard

Interactive dashboard for the sprint's market-collusion runs: round-by-round replays, hover meanings on every
line and colour-coded conditions.

## Run it on any machine

```bash
git pull
python3 dashboard/serve.py            # http://127.0.0.1:8788/  (Python 3.9+, standard library only)
python3 dashboard/serve.py --once     # rescan once, refresh index.html and state.json, exit
```

Or open `dashboard/index.html` directly: it carries the last scan, so it works offline.

## Where the data comes from

`serve.py` finds runs the same way as `experiments/make_cases.py`, so the dashboard and the case files show the same
runs on every machine: `experiments/snapshot/` (the harness runs, refreshed with `python3 experiments/sync_runs.py` on
the sprint box) plus every `experiments/runs/<machine>/<phase>/` folder that `scripts/run_all.py` writes. The Tokens view shows sprint usage only (`scripts/snapshot_usage.py`).

The page shows sprint runs only. It never reads the authors' 2025 runs (Agrawal et al.), even when a copy of their `data/` folder is present.
The embedded state names no process, port or host, and it gives file paths from the repository root, so `index.html` can be committed as it is written.
The research log is embedded as written, so the page also shows the sprint container's `/workspace/` paths that the log quotes.
