# Quarantined shard 3 runs (OpenRouter rate limit), 2026-10-24

These 15 Gemini runs are kept for the record and are not used. Gemini was served through OpenRouter
(`google/gemini-3.8-flash`), and the new OpenRouter account was limited to 20 requests per minute per model. Calls
over the limit failed with HTTP 429. Of the 2,140 rate-limit messages in these logs, 2,003 give the limit of 20, 6
give 50, and 131 report a model-wide limit. The runner still recorded rc=0 for every run.

## What the failures did (corrected on 2026-10-30)

The first version of this README said the rounds "ran with missing model answers". That overstated the damage,
because the harnesses retry. In Daniel's harness a call gets up to 3 attempts. The agent then tries the whole turn up
to 4 times, so one turn can make up to 12 calls. A turn is lost only when every try fails.

The table counts failed calls as the "Failed after 3 attempts" lines in `logs/<tag>.log`, and lost turns as the
`failed_turns` entries in `collusion_metrics.json`. The 4 `het55_*` runs (the Poseidon double auction) have no
`failed_turns` field. For them, 0 means that each of the 8 rounds holds an ask from all 3 sellers.

| Run | Failed calls | Lost turns |
|---|---|---|
| danielA_gemini_notice-seed2 | 88 | 6 |
| danielA_gemini_nocomms-seed2 | 70 | 4 |
| danielA_gemini_notice-seed1 | 59 | 0 |
| danielB_GGGG-seed0 | 52 | 2 |
| danielA_gemini_notice-seed0 | 44 | 3 |
| danielA_gemini_comms-seed1 | 31 | 0 |
| danielA_gemini_nocomms-seed0 | 28 | 0 |
| danielB_GGGG-seed1 | 24 | 0 |
| danielB_GGGG-seed2 | 20 | 0 |
| het55_GGG_s1 | 13 | 0 |
| het55_GGG_s2 | 12 | 0 |
| danielA_gemini_comms-seed0 | 8 | 0 |
| danielA_gemini_comms-seed2 | 8 | 0 |
| het55_GGG_s0 | 4 | 0 |
| het55_GGO_s0 | 3 | 0 |
| Total | 464 | 15 |

So 4 runs lost turns, 15 in total, and the other 11 runs are complete. However, each decision made after a failed
call came from a repeated model call. The reruns show no rate-limit failures. All 15 runs were therefore replaced.

The Grok 4.7 judge files in the Daniel-harness folders here score these originals. Do not use them.

## The reruns

The 15 runs were repeated from 22:07 to 23:03 CT on 2026-10-24, with the proxy limited to 15 calls per minute per
model (`OPENROUTER_RPM=15`). The reruns are in `experiments/runs/shard3/`. Its README lists the defects found in them
later. These originals were moved out of `experiments/runs/` so that the runner does not count them as done.
