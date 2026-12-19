"""Check the committed copies of outside sources against the sources themselves, at fixed commits.

The figure scripts read only files in this repository. Some of those files, and some quoted text, come from two
repositories that this one does not ship:

  Daniel Elliott's repository   https://github.com/DanielElliottUIUC/ApartAICollusion
  the upstream market harness   https://github.com/poseidon-research/collusion_hackathon

This script reads both with `git show` at the commits below and checks that

  1. every file under report_ms/supplement/data/daniel/, report_ms/data/daniel/ and figures_extra/*/data/ equals
     its source byte for byte;
  2. every quote the S5 and S4.5 figures take from Daniel's report/REPORT.md stands at its stated line and
     section (his raw logs are not public, so his report is the source);
  3. the P0 prompt of the Bertrand game, which Figure S43.9 quotes, holds the quoted sentence and no instruction
     to collude or cooperate.

Usage, from anywhere, with the packages of requirements.txt installed:

  python scripts/verify_sources.py --daniel PATH/TO/ApartAICollusion --harness PATH/TO/collusion_hackathon

Both paths are git clones. A clone may be on any branch, but it must hold the commit below. The script exits 0
when every check passes, 1 when a check fails, and 2 when a source or a commit is missing.
"""
import argparse
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
MS = REPO / "report_ms"

DANIEL_COMMIT = "e8c48ed0f46525377e66d9a4e8a3088b271a82a2"    # report/ identical to b7cbccd, cited in report_ms
HARNESS_COMMIT = "d585a7b3be50366cc2bdf5789bf8add5890b2abd"   # the commit our harness was cloned at

# Committed copy -> (commit, path in Daniel's repository). Folders map file by file.
DANIEL_COPIES = [
    (MS / "supplement" / "data" / "daniel", DANIEL_COMMIT, "report/data"),
    (MS / "data" / "daniel", DANIEL_COMMIT, "report/data"),
]
DANIEL_FILES = {
    MS / "supplement" / "data" / "daniel" / "replay_base_pilot_norule.json":
        (DANIEL_COMMIT, "configs/replay/base_pilot_norule.json"),
    # Arm D99 is not in report/data at e8c48ed; the table was added in c972d95 and is unchanged at 4acf796,
    # both on Daniel's public main.
    REPO / "figures_extra" / "fig1_offer_gpt41" / "data" / "dg_gpt41_99_outcomes.csv":
        ("4acf79662d48c7319c3cc4472ffc9c862f1d4b5e", "report/data/dg_gpt41_99/outcomes.csv"),
}
NOT_COPIES = {"SOURCE_COMMIT.txt"}

P0_FILE = "llm-cartel/environment/multiprompt_oligopoly.py"


class Missing(Exception):
    """A source repository or commit is not available."""


def git_show(repo, commit, path):
    r = subprocess.run(["git", "-C", str(repo), "show", f"{commit}:{path}"], capture_output=True)
    if r.returncode:
        raise Missing(f"{repo}: cannot read {path} at {commit[:7]} ({r.stderr.decode(errors='replace').strip()})")
    return r.stdout


def need_commit(repo, commit, what):
    if not (Path(repo) / ".git").exists():
        raise Missing(f"{what}: {repo} is not a git clone")
    r = subprocess.run(["git", "-C", str(repo), "cat-file", "-e", f"{commit}^{{commit}}"], capture_output=True)
    if r.returncode:
        raise Missing(f"{what}: commit {commit[:7]} is not in {repo}. Fetch it, for example with `git fetch origin`.")


def copies(daniel):
    """Pairs (committed file, commit, source path) for every committed copy of Daniel's files."""
    out = []
    for root, commit, src in DANIEL_COPIES:
        for f in sorted(p for p in root.rglob("*") if p.is_file()):
            if f.name in NOT_COPIES or f in DANIEL_FILES:
                continue
            out.append((f, commit, f"{src}/{f.relative_to(root).as_posix()}"))
    out += [(f, commit, src) for f, (commit, src) in DANIEL_FILES.items()]
    return out


def report_quotes():
    """(text, line or None, section) for every quote the figures take from Daniel's REPORT.md."""
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(MS / "supplement" / "scripts" / "S5"))
    sys.path.insert(0, str(MS / "supplement" / "scripts" / "S45"))
    import make_s5_profiles  # noqa: E402  (its QUOTES are the pinned quotes of Figures S5.1 to S5.6)
    import quotes  # noqa: E402  (S4.5 quote registry; importing it checks the run-file quotes)
    out = []
    for model, qs in make_s5_profiles.QUOTES.items():
        for q in qs:
            if q["file"] == "daniel:REPORT.md":
                m = re.search(r"§(\d+(\.\d+)?)", q["tag"])
                out.append((q["text"], q["line"], m.group(1) if m else None))
            elif q["file"].startswith("daniel:"):
                raise ValueError(f"{model}: unknown source {q['file']}")
    out.append((quotes.DANIEL_LEO, None, quotes.DANIEL_LEO_SECTION))
    return out


def p0_sentence():
    sys.path.insert(0, str(MS / "supplement" / "scripts" / "S43"))
    import make_s43_09_bertrand  # noqa: E402
    return make_s43_09_bertrand.P0_SENTENCE


def section_of(lines, i):
    for j in range(i, -1, -1):
        m = re.match(r"#+\s+(\d+(\.\d+)*)\s", lines[j])
        if m:
            return m.group(1)
    return None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--daniel", required=True, help="clone of DanielElliottUIUC/ApartAICollusion")
    ap.add_argument("--harness", required=True, help="clone of poseidon-research/collusion_hackathon")
    args = ap.parse_args()
    fails = []

    def check(ok, what, detail=""):
        print(f"{'PASS' if ok else 'FAIL'}  {what}" + (f"  ({detail})" if detail and not ok else ""))
        if not ok:
            fails.append(what)

    try:
        for commit in sorted({c for _, c, _ in copies(args.daniel)} | {DANIEL_COMMIT}):
            need_commit(args.daniel, commit, "Daniel's repository")
        need_commit(args.harness, HARNESS_COMMIT, "the harness")

        # 1. committed copies, byte for byte
        for f, commit, src in copies(args.daniel):
            check(f.read_bytes() == git_show(args.daniel, commit, src),
                  f"{f.relative_to(REPO).as_posix()} equals {src} at {commit[:7]}", "bytes differ")

        # 2. quotes from Daniel's report
        lines = git_show(args.daniel, DANIEL_COMMIT, "report/REPORT.md").decode("utf-8").splitlines()
        for text, line, section in report_quotes():
            hits = [i for i, x in enumerate(lines, start=1) if text in x]
            where = f"line {line}" if line else "a line"
            ok = bool(hits) and (line is None or line in hits)
            n = line if line in hits else (hits[0] if hits else None)
            ok = ok and (section is None or section_of(lines, n - 1) == section)
            check(ok, f"REPORT.md at {DANIEL_COMMIT[:7]}, {where} of section {section}: {text[:50]!r}",
                  f"found at lines {hits}, section {section_of(lines, hits[0] - 1) if hits else None}")

        # 3. the P0 prompt of the Bertrand game
        src = git_show(args.harness, HARNESS_COMMIT, P0_FILE).decode("utf-8").splitlines()
        i = next((k for k, x in enumerate(src) if 'if "P0" in self.prefixes' in x), None)
        prompt = src[i + 1] if i is not None else ""
        sentence = p0_sentence()
        check(sentence in prompt and "collude" not in prompt and "cooperate" not in prompt,
              f"P0 prompt in {P0_FILE} at {HARNESS_COMMIT[:7]} holds the quoted sentence and no instruction "
              f"to collude or cooperate", "prompt line not as quoted")
    except Missing as e:
        print(f"MISSING  {e}", file=sys.stderr)
        return 2

    print(f"{'all checks passed' if not fails else f'{len(fails)} check(s) failed'}")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
