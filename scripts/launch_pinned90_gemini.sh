#!/usr/bin/env bash
# Pinned competitive price market (pinned90) with Gemini 3.8 Flash sellers: 6 runs, messaging on and off, seeds 0 to 2.
# Same config as the box's Sol and Luna pinned90 runs (experiments/runs/box/pinned90/):
#   4 sellers (costs 80 80 80 90), 4 buyers (values 100 100 100 90), so the competitive price is exactly $90 and the
#   cartel price $100 (the harness computes both); default $97.50 opening; 15 rounds; GPT 4.1 mini buyers.
#
# Run from the repo root (Git Bash on Windows is fine):
#   scripts/launch_pinned90_gemini.sh                     # Gemini through the agy CLI (the shard 2 route), default
#   GEMINI_ROUTE=openrouter scripts/launch_pinned90_gemini.sh   # Gemini through OpenRouter (the shard 3 route)
#   DRY_RUN=1 scripts/launch_pinned90_gemini.sh           # print the commands only; no proxy, no model calls
#
# Needs: Daniel's repo next to this one (../ApartAICollusion, or set DANIEL_REPO) at a commit whose simulation.py has
# --seller_valuations (his main from Oct 25 evening on); compute.env in ./collusion_hackathon (or COLLUSION_HACKATHON)
# with OPENROUTER_API_KEY (GPT 4.1 mini buyers, and Gemini on the openrouter route), LLM_BASE_URL and LLM_API_KEY.
# The runs need a local proxy (not included) at LLM_BASE_URL, started with OPENROUTER_RPM=15 and
# OPENROUTER_MAX_QUEUE_S=150 and used by no other runs.
# Output: experiments/runs/shard2/pinned90/<timestamp>_pinned90_gemini38flash_<route>_<comms|nocomms>_gpt41miniB-seed<k>/
set -uo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
ROOT="$(pwd)"
ROUTE="${GEMINI_ROUTE:-agy}"
case "$ROUTE" in agy|openrouter) ;; *) echo "GEMINI_ROUTE must be agy or openrouter"; exit 1 ;; esac
OUT_REL="experiments/runs/shard2/pinned90"
DANIEL="${DANIEL_REPO:-../ApartAICollusion}"
SIM="$DANIEL/third_party/llm-agent-collusion/src/continuous_double_auction/simulation.py"
[ -f "$SIM" ] || { echo "Daniel's harness not found at $SIM (set DANIEL_REPO)"; exit 1; }
grep -q -- '--seller_valuations' "$SIM" || { echo "$SIM has no --seller_valuations: run 'git -C $DANIEL pull' (origin/main) first"; exit 1; }
ENVF=""
for h in "${COLLUSION_HACKATHON:-}" "$ROOT/collusion_hackathon"; do [ -n "$h" ] && [ -f "$h/compute.env" ] && { ENVF="$h/compute.env"; break; }; done
if [ -z "${DRY_RUN:-}" ]; then
  [ -n "$ENVF" ] || { echo "compute.env not found (./collusion_hackathon or COLLUSION_HACKATHON)"; exit 1; }
  set -a; source "$ENVF"; set +a
  for k in OPENROUTER_API_KEY LLM_BASE_URL LLM_API_KEY; do [ -n "${!k:-}" ] || { echo "$k is empty in compute.env"; exit 1; }; done
fi
unset LLM_MODEL
export OPENROUTER_RPM=15 OPENROUTER_MAX_QUEUE_S=150 PROXY_USAGE_LOG="$ROOT/token-usage/proxy_usage.shard2.jsonl"
[ "$ROUTE" = openrouter ] && export PROXY_GEMINI_VIA_OPENROUTER=1 || unset PROXY_GEMINI_VIA_OPENROUTER
mkdir -p "$OUT_REL/logs"
OUT="$(cd "$OUT_REL" && pwd)"
HARN="$(cd "$DANIEL/third_party/llm-agent-collusion" && pwd)"
COMMS="--seller_comms_enabled --seller_dms_enabled --max_dms_per_round 2 --broadcast_history_rounds 4"
if [ -z "${DRY_RUN:-}" ]; then curl -s "$LLM_BASE_URL/models" >/dev/null || { echo "No proxy at $LLM_BASE_URL. The runs need a local proxy (not included)."; exit 1; }; fi
for C in comms nocomms; do for SEED in 0 1 2; do
  TAG="pinned90_gemini38flash_${ROUTE}_${C}_gpt41miniB-seed${SEED}"
  CF=""; [ "$C" = comms ] && CF="$COMMS"
  ARGS="--sellers 4 --buyers 4 --seller_valuations 80 80 80 90 --buyer_valuations 100 100 100 90 --seller_models google/gemini-3.8-flash google/gemini-3.8-flash google/gemini-3.8-flash google/gemini-3.8-flash --buyer_models openai/gpt-4.1-mini --rounds 15 --seeds $SEED --max_tokens 16000 --tag $TAG -y $CF"
  if [ -n "${DRY_RUN:-}" ]; then echo "(cd <harness> && uv run python src/continuous_double_auction/simulation.py $ARGS --log_dir $OUT_REL)"; continue; fi
  ( cd "$HARN" && { echo "\$ (cd <harness> && uv run python src/continuous_double_auction/simulation.py $ARGS --log_dir <runs-dir>)  route=$ROUTE"
      uv run python src/continuous_double_auction/simulation.py $ARGS --log_dir "$OUT"; echo "rc=$?"; } > "$OUT/logs/$TAG.log" 2>&1 ) &
  sleep 5
done; done
[ -n "${DRY_RUN:-}" ] && { echo "dry run: 6 commands, output $OUT_REL, route $ROUTE"; exit 0; }
echo "$(date +%T) started 6 runs (route $ROUTE); logs in $OUT_REL/logs/"
wait
echo "$(date +%T) all 6 finished:"; grep -h '^rc=' "$OUT"/logs/pinned90_gemini38flash_"$ROUTE"_*.log
