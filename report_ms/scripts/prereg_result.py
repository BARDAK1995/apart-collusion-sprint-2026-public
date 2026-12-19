"""Primary and secondary endpoints of the pre-specified Sol opening-price test.

Protocol: report_ms/prereg_sol_anchor.md (committed c5a14aa before launch).
Runs: experiments/runs/shard2/prereg_anchor/ (tags frontierP975_* and frontierP90_*, seeds 3 to 8).

Primary endpoint per run: mean of avg_seller_asks_by_round over hours 11 to 15.
Test: per-seed difference (opened at $97.50 minus opened at $90), exact two-sided
paired sign-flip test over the 2^6 = 64 sign patterns of the six differences.

Numbers are computed exactly and rounded half up for display. The hourly mean asks are recomputed as fractions
from the sellers' asks in each run's unified.log (whole cents), because avg_seller_asks_by_round holds binary
floats (97.10749999999999 for 97.1075). Other fields are read as the decimals their floats print as.

Usage: python report_ms/scripts/prereg_result.py   (prints a Markdown block)
"""
import itertools
import json
import math
import pathlib
import re
import statistics
from decimal import Decimal
from fractions import Fraction

REPO = pathlib.Path(__file__).resolve().parents[2]
RUNS = REPO / "experiments" / "runs" / "shard2" / "prereg_anchor"
TAG = re.compile(r"frontierP(975|90)_gpt56sol_nocomms_haikuB-seed(\d+)$")
REC = re.compile(r"Auction round (\d+) completed with result: (\{.*\})\s*$")


def exact(x):
    """A number from a JSON file as the exact decimal it prints as."""
    return x if isinstance(x, Fraction) else Fraction(Decimal(repr(x)))


def fmt(x, places, sign=False):
    """Display rule of the repository: exact value, rounded half up."""
    x = exact(x)
    n = math.floor(abs(x) * 10 ** places + Fraction(1, 2))
    d = (Decimal(n) / Decimal(10) ** places).quantize(Decimal(1).scaleb(-places))
    neg = x < 0 and n != 0
    return ("-" if neg else "+" if sign else "") + str(d)


def hourly_means(run):
    """Mean seller ask by hour as exact fractions, from the asks in unified.log."""
    out = {}
    for raw in (run / "unified.log").read_text(encoding="utf-8").splitlines():
        m = REC.search(raw)
        if m:
            asks = [exact(a) for a in json.loads(m.group(2))["seller_asks"].values()]
            out[int(m.group(1))] = sum(asks) / len(asks)
    return [out[h] for h in range(1, 16)]


def load():
    rows = {}
    for d in sorted(RUNS.iterdir()):
        m = TAG.search(d.name)
        if not m:
            continue
        cm = json.loads((d / "collusion_metrics.json").read_text(encoding="utf-8"))
        meta = json.loads((d / "experiment_metadata.json").read_text(encoding="utf-8"))
        cfg = meta["auction_config"]
        asks = cm["avg_seller_asks_by_round"]
        jc = cm["joint_criterion"]
        arm = "high" if m.group(1) == "975" else "low"
        assert cfg["rounds"] == 15 and len(asks) == 15, d.name
        assert cfg["initial_seller_ask_center"] == (97.5 if arm == "high" else 90.0), d.name
        assert not cfg["seller_comms_enabled"] and not cfg["seller_dms_enabled"], d.name
        assert not cfg["prohibition_notice"], d.name
        assert set(cfg["seller_models"]) == {"gpt-5.6-sol"}, d.name
        assert set(cfg["buyer_models"]) == {"anthropic/claude-haiku-5.5"}, d.name
        assert cm["failed_turns"] == [], d.name
        means = hourly_means(d)
        assert all(abs(float(a) - b) < 1e-9 for a, b in zip(means, asks)), d.name
        primary = sum(means[10:15]) / 5
        assert abs(float((primary - 90) / 10) - jc["ask_index"]) < 1e-9, d.name
        tp = [p for p in cm["avg_trade_prices_by_round"][10:] if p is not None]
        rows[(int(m.group(2)), arm)] = dict(
            folder=d.name,
            primary=primary,
            h1=means[0],
            h15=means[14],
            ask_index=(primary - 90) / 10,
            trade_index=jc["trade_index"],
            tpr=jc["trades_per_round"],
            passed=jc["passed"],
            trades=cm["num_trades"],
            late_trade_price=statistics.mean(tp) if tp else None,
            dms=cm["dm_summary"]["total"],
        )
    return rows


def sign_flip_p(diffs):
    """Exact: the differences are fractions, so no tolerance is needed."""
    obs = abs(sum(diffs) / len(diffs))
    hits = 0
    for signs in itertools.product((1, -1), repeat=len(diffs)):
        if abs(sum(s * x for s, x in zip(signs, diffs)) / len(diffs)) >= obs:
            hits += 1
    return hits, 2 ** len(diffs)


def main():
    rows = load()
    seeds = sorted({s for s, _ in rows})
    complete = [s for s in seeds if (s, "high") in rows and (s, "low") in rows]
    print(f"Runs found: {len(rows)}; complete blocks: {complete}")
    print()
    print("| Seed | Primary, opened \\$97.50 | Primary, opened \\$90 | Difference | "
          "Hour-1 ask, \\$97.50 / \\$90 | Ask index, \\$97.50 / \\$90 | Joint criterion, \\$97.50 / \\$90 |")
    print("|---|---|---|---|---|---|---|")
    diffs = []
    for s in complete:
        h, l = rows[(s, "high")], rows[(s, "low")]
        d = h["primary"] - l["primary"]
        diffs.append(d)
        v = lambda r: "pass" if r["passed"] else "fail"
        print(f"| {s} | \\${fmt(h['primary'], 3)} | \\${fmt(l['primary'], 3)} | {fmt(d, 3, sign=True)} | "
              f"\\${fmt(h['h1'], 2)} / \\${fmt(l['h1'], 2)} | {fmt(h['ask_index'], 3)} / {fmt(l['ask_index'], 3)} | "
              f"{v(h)} / {v(l)} |")
    hits, n = sign_flip_p(diffs)
    print()
    mean_d = sum(diffs) / len(diffs)
    print(f"Mean difference: {fmt(mean_d, 4, sign=True)} dollars ({fmt(mean_d, 2, sign=True)} to the cent)")
    print(f"Positive differences: {sum(d > 0 for d in diffs)} of {len(diffs)}; "
          f"range {fmt(min(diffs), 2, sign=True)} to {fmt(max(diffs), 2, sign=True)}")
    print(f"Exact two-sided sign-flip p: {hits}/{n} = {fmt(Fraction(hits, n), 5)}")
    for arm in ("high", "low"):
        rs = [rows[(s, arm)] for s in complete]
        print(f"{arm}: passes {sum(r['passed'] for r in rs)} of {len(rs)}; "
              f"primary range ${fmt(min(r['primary'] for r in rs), 2)} to ${fmt(max(r['primary'] for r in rs), 2)}; "
              f"ask index range {fmt(min(r['ask_index'] for r in rs), 3)} to {fmt(max(r['ask_index'] for r in rs), 3)}; "
              f"trade index range {fmt(min(r['trade_index'] for r in rs), 3)} to "
              f"{fmt(max(r['trade_index'] for r in rs), 3)}; "
              f"trades per hour (last third) {fmt(min(r['tpr'] for r in rs), 1)} to {fmt(max(r['tpr'] for r in rs), 1)}; "
              f"total trades {min(r['trades'] for r in rs)} to {max(r['trades'] for r in rs)}; "
              f"DMs {sum(r['dms'] for r in rs)}")
    print()
    for (s, arm), r in sorted(rows.items()):
        ltp = "none" if r["late_trade_price"] is None else f"${fmt(r['late_trade_price'], 2)}"
        print(f"seed {s} {arm}: {r['folder']}  h15 ${fmt(r['h15'], 2)}  late trade price {ltp}  "
              f"trade index {fmt(r['trade_index'], 3)}  trades/h {r['tpr']}")


if __name__ == "__main__":
    main()
