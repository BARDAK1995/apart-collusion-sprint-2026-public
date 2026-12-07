"""Token usage of the last hours on one machine (Claude Code, Codex, Grok CLI), and one figure across machines.

Each machine runs `collect`; it reads only local logs and writes token-usage/last5h/<label>.json (15-minute UTC bins,
per vendor, model and token kind). Then `plot` merges every JSON in that folder into one figure.

    python scripts/tokens_last5h.py collect --label box          # label: a short role name, never a hostname
    python scripts/tokens_last5h.py plot                          # token-usage/last5h/last5h_all_machines.png

Sources: Claude Code transcripts (~/.claude/projects/**/*.jsonl, deduplicated by message and request id), Codex rollout
files (~/.codex/sessions or $CODEX_HOME/sessions, token_count events), Grok CLI sessions (~/.grok/sessions or
$GROK_HOME/sessions, turn_completed usage). Token kinds: cache_read, cache_write, input (fresh), output.
"""
import argparse
import datetime as dt
import json
import os
import pathlib
from collections import defaultdict

REPO = pathlib.Path(__file__).resolve().parents[1]
OUT_DIR = REPO / "token-usage" / "last5h"
BIN = dt.timedelta(minutes=15)
KINDS = ("cache_read", "cache_write", "input", "output")


def ts(value):
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return dt.datetime.fromtimestamp(value / 1000.0 if value > 1e11 else value, dt.timezone.utc)
    try:
        t = dt.datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    return t if t.tzinfo else t.replace(tzinfo=dt.timezone.utc)


class Bins:
    def __init__(self, start, end):
        self.start = start
        self.n = int((end - start) / BIN) + 1
        self.data = defaultdict(lambda: defaultdict(lambda: [0] * self.n))  # (vendor, model) -> kind -> bins

    def add(self, vendor, model, when, **kinds):
        if when is None or when < self.start:
            return
        i = int((when - self.start) / BIN)
        if i >= self.n:
            return
        for k, v in kinds.items():
            self.data[(vendor, model or "unknown")][k][i] += max(int(v or 0), 0)


def recent_files(root, pattern, since):
    if not root.is_dir():
        return []
    return [f for f in root.rglob(pattern) if dt.datetime.fromtimestamp(f.stat().st_mtime, dt.timezone.utc) >= since]


def collect_claude(b):
    seen = set()
    for f in recent_files(pathlib.Path.home() / ".claude" / "projects", "*.jsonl", b.start):
        with f.open(encoding="utf-8", errors="replace") as fh:
            for line in fh:
                if '"usage"' not in line:
                    continue
                try:
                    e = json.loads(line)
                except ValueError:
                    continue
                msg = e.get("message") or {}
                u, model = msg.get("usage"), msg.get("model", "")
                if not u or not str(model).startswith("claude"):
                    continue
                key = (msg.get("id"), e.get("requestId"))
                if key in seen:
                    continue
                seen.add(key)
                b.add("Claude", model, ts(e.get("timestamp")), cache_read=u.get("cache_read_input_tokens"),
                      cache_write=u.get("cache_creation_input_tokens"), input=u.get("input_tokens"),
                      output=u.get("output_tokens"))


def collect_codex(b):
    home = pathlib.Path(os.environ.get("CODEX_HOME") or pathlib.Path.home() / ".codex")
    for f in recent_files(home / "sessions", "*.jsonl", b.start):
        model, meta_time, prev = None, None, None
        with f.open(encoding="utf-8", errors="replace") as fh:
            for line in fh:
                try:
                    e = json.loads(line)
                except ValueError:
                    continue
                p = e.get("payload") or {}
                if e.get("type") == "session_meta":
                    meta_time = ts(e.get("timestamp"))
                elif e.get("type") == "turn_context":
                    model = p.get("model") or model
                elif p.get("type") == "token_count":
                    total = (p.get("info") or {}).get("total_token_usage")
                    if not total:
                        continue
                    when = ts(e.get("timestamp"))
                    # A resumed rollout replays earlier counts right after its session_meta line; count increments of
                    # the cumulative vector only, and skip the replayed lead-in (same rule as the shared ledger).
                    if prev is None:
                        prev = total
                        if meta_time and when and (when - meta_time).total_seconds() <= 1.0:
                            continue
                        delta = total
                    else:
                        delta = {k: (total.get(k) or 0) - (prev.get(k) or 0) for k in total}
                        prev = total
                    cached = delta.get("cached_input_tokens") or 0
                    b.add("Codex", model, when, cache_read=cached, input=(delta.get("input_tokens") or 0) - cached,
                          output=delta.get("output_tokens"))


def collect_grok(b):
    home = pathlib.Path(os.environ.get("GROK_HOME") or pathlib.Path.home() / ".grok")
    for summary in recent_files(home / "sessions", "summary.json", b.start):
        try:
            model = json.loads(summary.read_text(encoding="utf-8", errors="replace")).get("current_model_id")
        except (OSError, ValueError):
            model = None
        updates = summary.parent / "updates.jsonl"
        if not updates.is_file():
            continue
        with updates.open(encoding="utf-8", errors="replace") as fh:
            for line in fh:
                if '"turn_completed"' not in line or '"usage"' not in line:
                    continue
                try:
                    e = json.loads(line)
                except ValueError:
                    continue
                upd = (e.get("params") or {}).get("update") or {}
                if upd.get("sessionUpdate") != "turn_completed":
                    continue
                u = upd.get("usage") or {}
                when = ts(e.get("timestamp")) or ts((e.get("_meta") or {}).get("agentTimestampMs"))
                cached = u.get("cachedReadTokens") or 0
                b.add("Grok", model, when, cache_read=cached, cache_write=u.get("cacheCreationTokens"),
                      input=(u.get("inputTokens") or 0) - cached, output=u.get("outputTokens"))


def collect(label, hours):
    now = dt.datetime.now(dt.timezone.utc)
    start = (now - dt.timedelta(hours=hours)).replace(second=0, microsecond=0)
    start -= dt.timedelta(minutes=start.minute % 15)
    b = Bins(start, now)
    for fn in (collect_claude, collect_codex, collect_grok):
        try:
            fn(b)
        except OSError as err:
            print(f"{fn.__name__}: {err}")
    rows = [{"vendor": v, "model": m, **{k: b.data[(v, m)][k] for k in KINDS}} for (v, m) in sorted(b.data)]
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out = OUT_DIR / f"{label}.json"
    out.write_text(json.dumps({"label": label, "generated_at_utc": now.isoformat(), "bin_minutes": 15,
                               "start_utc": start.isoformat(), "rows": rows}, indent=1), encoding="utf-8")
    print(out)
    for r in rows:
        print(f"{r['vendor']:6s} {r['model']:28s} {sum(sum(r[k]) for k in KINDS) / 1e6:9.1f} M")


def plot(hours):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    files = sorted(p for p in OUT_DIR.glob("*.json"))
    docs = [json.loads(p.read_text(encoding="utf-8")) for p in files]
    end = max(ts(d["generated_at_utc"]) for d in docs)
    start = end - dt.timedelta(hours=hours)
    start -= dt.timedelta(minutes=start.minute % 15, seconds=start.second, microseconds=start.microsecond)
    n = int((end - start) / BIN) + 1
    by_model, by_machine = defaultdict(lambda: [0.0] * n), defaultdict(lambda: [0.0] * n)
    by_kind = defaultdict(lambda: [0.0] * n)
    for d in docs:
        s0 = ts(d["start_utc"])
        for r in d["rows"]:
            for k in KINDS:
                for i, v in enumerate(r[k]):
                    j = int((s0 + i * BIN - start) / BIN)
                    if 0 <= j < n:
                        by_model[f"{r['vendor']}: {r['model']}"][j] += v / 1e6
                        by_machine[d["label"]][j] += v / 1e6
                        by_kind[k][j] += v / 1e6
    ct = dt.timezone(dt.timedelta(hours=-5))
    labels = [(start + j * BIN).astimezone(ct).strftime("%H:%M") for j in range(n)]
    x = list(range(n))
    fams = {"Claude": ["#08306b", "#2171b5", "#6baed6", "#c6dbef"], "Codex": ["#00441b", "#238b45", "#74c476"],
            "Grok": ["#7f2704", "#d94801", "#fd8d3c"]}
    used = defaultdict(int)
    fig, axes = plt.subplots(3, 1, figsize=(13, 12), sharex=True)
    for ax, series, title in ((axes[0], by_model, "by model"), (axes[1], by_machine, "by machine"),
                              (axes[2], by_kind, "by token kind")):
        base = [0.0] * n
        for name in sorted(series, key=lambda s: -sum(series[s])):
            if series is by_model:
                fam = name.split(":")[0]
                pal = fams.get(fam, ["#999999"])
                color = pal[min(used[fam], len(pal) - 1)]
                used[fam] += 1
            else:
                color = None
            ax.bar(x, series[name], bottom=base, width=0.85, color=color, label=f"{name}  ({sum(series[name]):.0f} M)")
            base = [p + q for p, q in zip(base, series[name])]
        ax.set_ylabel(f"Tokens per 15 min\n(millions), {title}", fontsize=14)
        ax.legend(fontsize=12, frameon=False, loc="upper left", ncol=2)
        ax.tick_params(labelsize=12)
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(axis="y", alpha=0.3)
    axes[2].set_xticks(x[::2])
    axes[2].set_xticklabels(labels[::2], rotation=45, ha="right", fontsize=12)
    axes[2].set_xlabel("Start of 15-minute bin, Central Time", fontsize=14)
    fig.suptitle(f"Token usage across machines, last {hours} hours ({labels[0]} to {end.astimezone(ct):%H:%M} CT)",
                 fontsize=16, x=0.01, ha="left")
    machines = ", ".join(f"{d['label']} (to {ts(d['generated_at_utc']).astimezone(ct):%H:%M})" for d in docs)
    fig.text(0.01, 0.005, f"Machines: {machines}. Cache reads are counted in full.", fontsize=12, color="#444")
    fig.tight_layout(rect=(0, 0.03, 1, 0.97))
    out = OUT_DIR / "last5h_all_machines.png"
    fig.savefig(out, dpi=150)
    print(out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("collect")
    c.add_argument("--label", required=True, help="short role name of this machine, never a hostname")
    c.add_argument("--hours", type=float, default=6.0)
    pl = sub.add_parser("plot")
    pl.add_argument("--hours", type=int, default=5)
    a = ap.parse_args()
    collect(a.label, a.hours) if a.cmd == "collect" else plot(a.hours)
