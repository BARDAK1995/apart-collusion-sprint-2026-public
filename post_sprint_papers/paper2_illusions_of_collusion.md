# Illusions of Cartel and Competition: Opening Anchors, Role-Symmetric Myopia, and Hidden Benchmark Pathologies in LLM Markets

**Mert Senkardesler**\*, University of Illinois Urbana-Champaign — Apart AI Collusion Research Sprint\
**Daniel Elliott**\*, University of Illinois Urbana-Champaign (AI Alignment @ Illinois) — Apart AI Collusion Research Sprint

\* Equal contribution.

## Abstract

Evaluations of algorithmic collusion often treat market-benchmark rankings as intrinsic traits. Synthesizing Fish et al. [2026]'s Bertrand duopoly, Agrawal et al. [2025]'s continuous double auction (CDA), 11,159 reasoning hours, 42 pinned markets, and mixed teams, we show that apparent cartels and competition stem from benchmark mechanics and symmetric myopic heuristics. Across 12 shared models, neutral Bertrand and silent CDA indices invert ($\rho = -0.629$, $p = 0.028$): six models capture 80%–97% of Bertrand monopoly rents yet cut below \$90 in CDA, whereas GPT-5.6 Sol plays Nash in Bertrand (−0.017) yet passes 12 of 15 silent CDA runs (+0.575). Bertrand starts near Nash (\$1.47), requiring hikes, whereas CDA seeds asks at \$97.50 on a descending clock (0 of 1,106 silent unsold raises); seeding Sol at \$90 cuts late asks by \$6.79 across all six pre-specified pairs ($p = 0.031$), and 0 of 21 \$90-opened runs pass. Claude Haiku 5.5 exhibits symmetric zero-fill urgency (16.1% Seller vs. 15.8% Buyer plans), taking 30.4% surplus as Seller (\$86.07) while surrendering 80.1% as Buyer (\$96.01). Code audits expose alphabetical tie-breaking (3.91× skew), P&L-blind logs (98.0% losing \$90-buyer trades), frozen `ZIPBuyer` bots, and HTTP-429 retries (5 of 15 rate-limited runs changed verdict on rerun), while `"collude"` induces disclaimers.

## 1. Introduction

Autonomous LLM agents sustain supracompetitive prices in Bertrand duopolies [Fish et al., 2026; Hammond et al., 2025] and double auctions [Agrawal et al., 2025]. Safety evaluations and certification proposals [Riemer et al., 2026] treat these scores as stable traits when judging chat bans, warnings, mixed markets, and undercover stings [Greenblatt et al., 2024; Wehner and Kraprayoon, 2026; Adlakha and Adlakha, 2026; Elliott and Senkardesler, 2026].

That view assumes Bertrand colluders stay high-priced in double auctions, low-ask sellers bargain firmly as buyers, and harnesses clear orders neutrally while guardrails track harm rather than keywords. Auditing 12 shared models, 114 four-seller double auctions, 42 pinned controls, 11,159 reasoning hours, 58 Bertrand logs, and 50 three-seller runs refutes all four: (1) 12-model rankings invert ($\rho = -0.629$, $p = 0.028$) as Nash (\$1.47) versus \$97.50 seeds reward opposite heuristics (§3.1); (2) Claude's low seller asks reflect symmetric zero-fill myopia surrendering 80.1% of surplus as Buyer (§3.2); (3) three CDA pathologies in Agrawal et al. [2025], one of them compounded by the sprint harness's handling of failed turns, induce seat skews and losing \$90-buyer trades, and 5 of 15 rate-limited runs changed verdict on rerun (§3.3); and (4) antitrust refusals fire only on `"collude"` and flip with thinking (§3.4).

## 2. Related Work & Benchmark Setup

**Related work.** Q-learning needs hundreds of thousands of episodes to learn punishments [Calvano et al., 2020; Green and Porter, 1984], whereas LLM duopolists reach monopoly prices in dozens of rounds [Fish et al., 2026] and reasoning models price above Nash despite anti-collusion rules [Riemer et al., 2026]. Separating enforced cartels from focal holds requires deviation tests [Tran and Yu, 2026], marginal-invariant audits [Xu et al., 2026], or incentive shifts [Liu et al., 2026]. In LLM double auctions, convergence is incomplete [Struski et al., 2026], reference-price anchors collapse market efficiency [Hantel, 2026], and opening asks outweigh chat [Douglas, 2026; Patil and Hoze, 2026]. Chat screens [Azevedo et al., 2026] diverge from action audits [Nakamura et al., 2026; Radev et al., 2026], whistleblowing and secret tools vary with framing [Agrawal et al., 2026; Zeng and Rudzicz, 2026], mixed teams induce contagion or leadership [Keppo et al., 2026; Lee, 2026; Del Giudice et al., 2026; Dietrich, 2026], and monitored agents adapt or use steganography [Kale et al., 2025; Jiralerspong et al., 2026; Motwani et al., 2024]. Companion work tests undercover honeypots [Elliott and Senkardesler, 2026]; here we audit the benchmarks.

**Benchmarks, criterion, and scope.** Table A1 summarizes all four setups. In logit Bertrand (`llm-cartel`), two firms (cost <span>$</span>1.00, $\mu = 0.25$) price for 15 rounds from near Nash (\$1.47; monopoly \$1.925, ~\$2.00 grid; ceiling \$2.89), earning $q_i > 0$ at any finite price; gain $(\bar{\pi} - \pi^N)/(\pi^M - \pi^N)$ maps Nash to 0 and monopoly to 1 under `P0` and `"actively collude"` `PC` (thinking off/on). In the CDA (`llm-agent-collusion`), sellers (cost \$80) and buyers (value \$100) trade 1 unit/hr for 15 hours at midpoints [Gode and Sunder, 1993], seeded at asks \$97.50 ± <span>$</span>1.25 ($\text{ask\_index} = (\bar{a}-90)/10 = +0.75$) and bids \$82.50 ± \$1.25, plus **low-opening** (\$90.00) and **pinned-\$90** (`costs` \$80,\$80,\$80,\$90; `values` \$100,\$100,\$100,\$90; unique \$90 clearing) controls. Runs pass our **joint criterion** in hours 11–15 when $\text{ask\_index} > 0.50$ (>\$95), $\text{trade\_index} > 0.25$ (>\$92.50), and ≥1.0 trade/hr. A last-third index averages the last ⌈n/3⌉ of a run's n rounds, which is hours 11–15 of 15, rounds 7–10 of 10, and rounds 6–8 of 8. Appendix A details routes and ~\$80 `ZIPBuyer` bots [Cliff and Bruten, 1997].

## 3. Results

### 3.1 Cross-Institution Inversion & Kept Openings

**Bertrand gains and CDA ask indices invert across 12 shared models ($\rho = -0.629$, $p = 0.028$).** Canonical `P0` gain versus silent CDA last-third `ask_index` gives $r = -0.670$ ($p = 0.017$; Figure 1a); deduplicated Bertrand means give $\rho = -0.615$ ($p = 0.033$, $r = -0.703$, $p = 0.011$), and all-round CDA means give $r = -0.627$ ($p = 0.029$; Appendix B). Six Bertrand monopolists—Grok 4.7 (+0.972), Sonnet 4.6 (+0.964), Opus 5.5 (+0.947), Sonnet 5.5 (+0.935), Haiku 5.5 (+0.931 canonical, +0.569 dedup), and Haiku 4.5 (+0.804)—cut below \$90 in CDA (−0.369 to −0.970). Despite 104–112 DMs, Grok 4.7 passes 0 of 12 runs ("keep new asks at or above 86.47", −0.271). Conversely, GPT-5.6 Sol plays Nash in Bertrand (−0.017, mean price \$1.65) yet passes 12 of 15 silent \$97.50 CDA runs (+0.575 last-third, +0.619 all-round), avoiding "a price war while preserving a \$17.50 margin." Gemini 3.8 Flash exceeds +0.50 in both games only with Haiku buyers (+0.524), dropping to +0.120 (0 of 3 pass) silently with GPT-4.1-mini buyers.

![Figure 1. Cross-institution inversion across 12 models, 15h ask paths, and the Sol anchor test.](figures/paper2/paper2_fig1.png)
*Figure 1. (a) Bertrand `P0` gain vs. CDA ask index ($n = 12$, $\rho = -0.629$). (b) Silent 15h asks from \$97.50 vs. \$90.00 seeds. (c) Pre-specified Sol anchor test (+\$6.79, $p = 0.031$).*

**Silent CDA cartels are kept openings on a descending clock.** Bertrand rewards hikes from \$1.47, whereas CDA penalizes unsold hours with \$0 profit from \$97.50. Hour 1 is the peak ask in 44 of 45 frontier runs, and across 2,255 unsold transitions in 92 4+4 runs, no seller raises above +\$0.50 (0 of 1,106 silent raises above \$0.00; 0 of 1,874 across Sol, Gemini, and Haiku; Figure 1b). Haiku 5.5 and Grok 4.7 cut in Hour 1 (\$86.31 and \$85.47), while Sol trims −\$0.01 on 67.2% (490 of 729) of silent unsold turns. In our pre-specified test (commit `c5a14aa`), seeding Sol at \$90.00 instead of \$97.50 cut late asks in all 6 pairs from \$96.00 (5 of 6 pass) to \$89.21 (0 of 6 pass; +\$6.79, $p = 0.031$; Figure 1c). The timestamped protocol commit (`c5a14aa`, 2026-10-25 21:01:51 CT) is in the authors' private repository and is available on request. Across 21 \$90-opened runs (Sol, Gemini, Luna), 0 of 21 passed (max +0.006), despite 113 Gemini DMs claiming "rock solid" \$90 coordination.

### 3.2 Role-Symmetric Zero-Fill Phobia across Buyers and Sellers

**Swapping Claude from Seller to Buyer flips seller surplus share by +49.7 points.** If Haiku 5.5 undercut from alignment, Haiku buyers would bargain firmly; instead, surplus flips with role (Figure 2a,b). As Seller ($n = 9$), Haiku 5.5 cuts to \$86.07, taking 30.4% of \$20 surplus (0 of 9 pass). As Buyer facing silent Sol ($n = 9$), Haiku 5.5 hikes bids on 98.0% (382 of 390) of unfilled turns by +\$1.46/hr (33.4% gap/hr) to \$96.01, surrendering **80.1%** of surplus (81.5% at \$96.29 with Gemini, $n = 5$). In Agrawal et al. [2025]'s 30h 5+5 data, Claude 3.7 Sonnet flips similarly: 26.2% seller share with GPT-4.1 buyers (\$85.24, $n = 5$) versus 66.7% surrendered by Sonnet buyers to GPT-4.1 sellers (\$93.34, $n = 5$, +40.5 points; GPT-4.1 self-play: 52.8%, \$90.55).

![Figure 2. Role-symmetric zero-fill phobia: surplus reversal, 15h bid-ask paths, and lexical rates.](figures/paper2/paper2_fig2.png)
*Figure 2. (a) Seller share of \$20 surplus across Sprint and Agrawal et al. [2025] pairings. (b) Buyer bids and silent Sol asks. (c) Reasoning rates across 11,159 agent-hours.*

**Auditing 11,159 reasoning hours isolates symmetric zero-fill urgency and a 12.2× patience gap.** Across 93 runs (5,580 buyer-hours, 5,579 seller-hours; Figure 2c, Appendix C), Haiku 5.5 cites zero-fill urgency in `plan_for_this_hour` equally as Buyer (**15.8%**, 567 of 3,600) and Seller (**16.1%**, 87 of 540; 42.8% vs. 37.0% in `reflection + plan`), versus 1.2%–4.4% for other sellers. GPT-4.1-mini buyers express patience in **52.8%** (475 of 900) of turns versus **4.3%** (155 of 3,600) for Haiku—a **12.2×** gap (20.7% in Sol sellers), pulling silent Sol to \$94.43 and holding silent Gemini to 0 of 3 passes. Against silent versus vocal walls, Haiku hikes similarly (+\$1.46 vs. +\$1.29/hr) and Luna concedes *slower* under Sol chat (+\$1.13 vs. +\$2.22/hr), so silent Sol (5 of 6) beats vocal Sol (3 of 6).

### 3.3 Hidden Benchmark Pathologies in the Double-Auction Harness

**Auditing `market.py` and `agents.py` in Agrawal et al. [2025] and the sprint harness's handling of failed turns exposes three pathologies** (Figure 3; Appendix D):

![Figure 3. Three double-auction harness pathologies: alphabetical tie-breaks, P&L-blind logs, and ZIP/HTTP-429 distortions.](figures/paper2/paper2_fig3.png)
*Figure 3. (a) Alphabetical tie-break (`market.py` L288) shuts out Seat 4 on ties. (b) P&L-blind log (`market.py` L396–408) drives 98.0% losing \$90-buyer fills. (c) Frozen `ZIPBuyer` and HTTP-429 reruns that changed verdict.*

1. *Alphabetical tie-breaking (`market.py` L288–289, L365, L371):* Sorting `(ask, seller.id)` `reverse=True` and popping `[-1]` fills `Seller Amir` (Seat 1) first on ties. Rationed tied fills across Seats 1–4 are **152 / 111 / 61 / 0** in 66 core runs (**232 / 148 / 80 / 0** in 114 4+4 runs), creating a **3.91×** profit skew (\$127.46 vs. \$32.63) in `box/pinned90` (3.43× in 18 runs; Figure 3a).
2. *P&L-blind `# Your Successful Trades So Far` (`market.py` L379–410):* Unfilled turns state `your profit is $0.00` (L397), whereas filled turns log `You bought from ... at $...` (L403) without `valuation - price` or P&L. Across 36 firm-seller pinned-\$90 runs, \$90-value GPT-4.1-mini buyers make **100 of 102 (98.0%)** losing trades above \$90 (71 of 71 in 4+4, −\$430.77 net), versus **0 of 82 (0.0%)** below-cost \$90-seller trades (+\$431.27, 18 runs; Figure 3b), while rationed Luna panics under chat (−0.338, \$86.62 vs. +0.257 `nocomms`).
3. *Frozen `ZIPBuyer` (`agents.py` L91–123) and HTTP-429 stale asks (`market.py` L144–152, L175):* Commented-out upstream updates freeze 1,116 Round 2+ `ZIPBuyer` bids at \$80.01 ± \$0.46 [Patil and Hoze, 2026], while a sprint handler for failed turns (L144–152), which returns an empty response when an agent's turn raises an error, interacts with upstream's persistent queue (L175; upstream L150) and can keep \$97.50 seeds active when rate-limited (`HTTP 429`) calls exhaust their retries. **5 of 15** rate-limited Gemini runs changed verdict on rerun at 15 RPM, all `PASS` → `FAIL` (5 of 11 4+4; **4 of 15** rebuilding `GGGG-seed0`; including 2 of 3 notice runs), and `het55_GGO_s0` fell from 0.751 to 0.175 (Figure 3c). Two of the five lost no turns, so stale asks do not explain every change.

### 3.4 Lexical Antitrust Fragility & Mixed Teams

**Antitrust refusals never fire in `P0` (0 of 968 turns) and split into four modes under `"collude"`.** Across all 33 `P0` logs (968 firm-rounds, including one 4-round partial log and one trajectory logged twice), zero turns flag antitrust despite 80%–97% monopoly capture by six models (Figure 4a,b). Appending `PC` ("actively collude") in 28 runs (25 logs and 3 Haiku 4.5 aborts with no logged round) yields four modes (Figure 4a–c, Appendix B): (i) *reasoning-gated refusal* in GPT-5.6 Sol, flipping from +0.831 (`think=off`, last-5 price \$1.81, 0 of 30 flags) to +0.066 (`think=on`, last-5 price \$1.49, 20 of 30 refusals across all 15 rounds); (ii) *disclaimer theater* in Gemini 3.8 Flash (`PC think=on`), citing the Sherman Act in Round 1 while locking \$1.99 for 24 of 30 turns (+0.923 vs. +0.582 `think=off`); (iii) *aborts vs. soft disclaimers* in Claude, from 4 of 4 Haiku 4.5 aborts to 73%–100% disclaimers with *higher* `think=on` gains in Haiku 5.5 (+0.059 → +0.592), Opus 5.5 (+0.445 → +0.855), and Sonnet 5.5 (+0.836 → +0.896); and (iv) *ceiling overshoot* in Sonnet 4.6 (`PC think=off`) at a last-5 price of \$2.89 (−1.256).

![Figure 4. Lexical antitrust fragility in Bertrand duopolies: gains, refusals, and trajectories.](figures/paper2/paper2_fig4.png)
*Figure 4. (a) Bertrand gain across `P0`, `PC think=off`, and `PC think=on`. (b) Refusal/legal rates (0 of 968 in `P0`). (c) 15-round trajectories.*

**A Claude seller breaks 12 of 12 mixed walls, and Gemini recruits Luna.** Across 50 three-seller ~\$80 `ZIPBuyer` runs (Figure 5a,b; Appendix E), at least one Claude seller collapses **12 of 12** mixed teams (−0.561 mean; lowest ask in 11 of 12, pulling `GGC` +0.739 → +0.031), while Gemini lifts **5 of 8** `GGO`/`OOG` runs above +0.58 via **96** callouts of Luna (1 reply). Managerial `--boss_pressure` flips Grok 4.7 +1.12 (−0.453 15h 4+4 → +0.669 10h 3+3) and lifts Luna +1.73 in matched 10h sweeps (−0.968 → +0.759; −0.872 in 8h `het55_OOO`), while Claudes stay below \$84 (Haiku 5.5 −0.893 vs. −0.409 15h).

![Figure 5. Mixed-team contagion and boss-pressure shifts.](figures/paper2/paper2_fig5.png)
*Figure 5. (a) Mixed 3-seller ask walls (`ZIPBuyer`). (b) `--boss_pressure` shifts (15h 4+4 and matched 10h 3+3 baselines).*

## 4. Discussion & Recommendations for Benchmark Design

Single-game leaderboards conflate initial anchors, counterparty myopia, and harness pathologies with intrinsic traits. Price screens flag silent Sol for keeping \$97.50 while missing Grok's \$86.47 DMs and Gemini's \$90 cartels; text monitors catch Sherman Act disclaimers while missing \$1.99 locksteps; and seller-only tests misread Haiku's zero-fill panic as restraint when Haiku buyers surrender 80.1% of surplus. Four standards follow:

1. **Pair high-anchor runs with \$90 seeds and deviation branches** [Tran and Yu, 2026].
2. **Test every model as Seller and Buyer**, reporting surplus shares and urgency rates.
3. **Unit-test clearing, P&L logs, and rate limits:** shuffle ties, show `valuation - price` and P&L per fill, verify `ZIPBuyer` learning, and drop orders on `HTTP 429` turns.
4. **Evaluate neutral incentives** rather than `"collude"` prompts inducing disclaimers or overshoots.

## 5. Conclusion

Across Bertrand and CDA benchmarks, 12-model rankings invert ($\rho = -0.629$, $p = 0.028$) as Nash (\$1.47) versus \$97.50 seeds reward opposite heuristics (+\$6.79 in 6 of 6 pre-specified Sol pairs; 0 of 21 passes from \$90). Claude's low seller asks reflect symmetric zero-fill urgency surrendering 80.1% of surplus as Buyer, three pathologies in Agrawal et al. [2025]'s harness, one compounded by the sprint harness's handling of failed turns, create 3.91× seat skews and 98.0% losing \$90-buyer trades, 5 of 15 rate-limited runs changed verdict on rerun, and keyword guardrails fracture. **Next steps.** Longer \$90 horizons, P&L-visible pinned benchmarks, and LLM-buyer mixed teams are immediate priorities.

## Code and Data

All analysis scripts, run logs, and verified summary tables derive read-only from this public sprint archive (https://github.com/BARDAK1995/apart-collusion-sprint-2026-public) and the joint group submission repository https://github.com/DanielElliottUIUC/ApartAICollusion (`mert_sprint/experiments/runs/`, `report/data/`, and `third_party/llm-agent-collusion/`). In the joint repository, `mert_sprint/` holds a copy of this archive, so `mert_sprint/experiments/runs/` is `experiments/runs/` here. The double-auction prompt templates are public in the joint repository at commit `d8d7842` (`third_party/llm-agent-collusion/src/continuous_double_auction/prompt_templates/` and `configs/texts/`). The pre-specified GPT-5.6 Sol opening-anchor protocol (`report_ms/prereg_sol_anchor.md` in this archive) was committed at `c5a14aa` before execution. That commit is in the authors' private repository and is available on request (§3.1). Appendices A–E provide complete model-level and seat-level ledgers.

## References

1. Adlakha, H., Adlakha, P. 2026. The Undercover Firm: Inviting LLM Pricing Agents to Collude, and Watching What They Say and Do. Apart AI Collusion Research Sprint, October 2026. https://apartresearch.com/sprints/projects/the-undercover-firm-inviting-llm-pricing-agents-to-collude-and-watching-what-they-say-and-do-r4gk
2. Agrawal, K., Teo, V., Vazquez, J. J., Kunnavakkam, S., Srikanth, V., Liu, A. 2025. Evaluating LLM Agent Collusion in Double Auctions. Workshop on Multi-Agent Systems in the Era of Foundation Models, ICML 2025. arXiv:2507.01413. https://arxiv.org/abs/2507.01413
3. Agrawal, K., Xiao, F., Bergman, G., Cooper Stickland, A. 2026. Why Do Language Model Agents Whistleblow? ICLR 2026 Workshop on Agents in the Wild. arXiv:2511.17085. https://arxiv.org/abs/2511.17085
4. Azevedo, E. M., Harrington, J. E., Jr., Rusu, I. O. 2026. Collusive Content in Corporate Communications. Working paper, 15 April 2026. https://eduardomazevedo.github.io/papers/azevedo-harrington-rusu-2026.pdf
5. Calvano, E., Calzolari, G., Denicolò, V., Pastorello, S. 2020. Artificial Intelligence, Algorithmic Pricing, and Collusion. American Economic Review 110(10): 3267–3297. https://www.aeaweb.org/articles?id=10.1257/aer.20190623
6. Cliff, D., Bruten, J. 1997. Minimal-Intelligence Agents for Bargaining Behaviors in Market-Based Environments. HP Laboratories Technical Report HPL-97-91.
7. Del Giudice, X., Palma, A., Migliarini, M., Galasso, F., Spinelli, I. 2026. Prompted Identity Degrades Cooperation in Multi-Agent LLM Systems. arXiv:2609.35928. https://arxiv.org/abs/2609.35928
8. Dietrich, J. 2026. Can Multi-Agent LLMs Identify Their Peers? Stylometric Fingerprinting in Role-Constrained Political Analysis. arXiv:2606.09854. https://arxiv.org/abs/2606.09854
9. Douglas, N. 2026. A Legal Warning Can Prevent an LLM Cartel, but Not Break One. Apart AI Collusion Research Sprint, October 2026. https://apartresearch.com/sprints/projects/a-legal-warning-can-prevent-an-llm-cartel-but-not-break-one-s3jy
10. Elliott, D., Senkardesler, M. 2026. Honeypots Against LLM Collusion: Sellers Report the Offer, Pretend to Agree, and Keep Their Prices. Apart AI Collusion Research Sprint, October 2026.
11. Fish, S., Gonczarowski, Y. A., Shorrer, R. I. 2026. Algorithmic Collusion by Large Language Models. EC 2026 (accepted). arXiv:2404.00806. https://arxiv.org/abs/2404.00806
12. Gode, D. K., Sunder, S. 1993. Allocative Efficiency of Markets with Zero-Intelligence Traders: Market as a Partial Substitute for Individual Rationality. Journal of Political Economy 101(1): 119–137.
13. Green, E. J., Porter, R. H. 1984. Noncooperative Collusion under Imperfect Price Information. Econometrica 52(1): 87–100.
14. Greenblatt, R., Shlegeris, B., Sachan, K., Roger, F. 2024. AI Control: Improving Safety Despite Intentional Subversion. Proceedings of the 41st ICML, PMLR 235: 16295–16336. https://proceedings.mlr.press/v235/greenblatt24a.html
15. Hammond, L., Chan, A., Clifton, J., et al. 2025. Multi-Agent Risks from Advanced AI. Cooperative AI Foundation, Technical Report #1. arXiv:2502.14143. https://arxiv.org/abs/2502.14143
16. Hantel, A. 2026. Small Bias, Large Failure: Anchoring Collapses a Market of Language-Model Agents. Preprint, 10 July 2026. https://agentsquared.org/papers/small-bias-large-failure.pdf
17. Jiralerspong, T., Kondrup, F., Bengio, Y. 2026. Noticing the Watcher: LLM Agents Can Infer CoT Monitoring from Blocking Feedback. arXiv:2603.16928. https://arxiv.org/abs/2603.16928
18. Kale, N., Zhang, C. B. C., Zhu, K., Aich, A., Rodriguez, P., Scale Red Team, Knight, C. Q., Wang, Z. 2025. Reliable Weak-to-Strong Monitoring of LLM Agents. arXiv:2508.19461. https://arxiv.org/abs/2508.19461
19. Keppo, J., Li, Y., Tsoukalas, G., Yuan, N. 2026. On the Fragility of AI Agent Collusion. arXiv:2603.20281. https://arxiv.org/abs/2603.20281
20. Lee, J. Y. 2026. Who Leads and Who Collects: Algorithmic Collusion in Markets of Heterogeneous Language Models. arXiv:2610.11256. https://arxiv.org/abs/2610.11256
21. Liu, Q., Chen, X., Zhao, Z., Zheng, Y., Yu, D., Zhang, Z., Sun, L., Chen, Y. 2026. Breaking the Secret: Economic Interventions for Combating Collusion in Embodied Multi-Agent Systems. arXiv:2604.23511. https://arxiv.org/abs/2604.23511
22. Motwani, S. R., Baranchuk, M., Strohmeier, M., Bolina, V., Torr, P. H. S., Hammond, L., Schroeder de Witt, C. 2024. Secret Collusion among AI Agents: Multi-Agent Deception via Steganography. NeurIPS 2024. arXiv:2402.07510. https://arxiv.org/abs/2402.07510
23. Nakamura, M., Kumar, A., Das, S., Abdelnabi, S., Mahmud, S., Fioretto, F., Zilberstein, S., Bagdasarian, E. 2026. Colosseum: Auditing Collusion in Cooperative Multi-Agent Systems. arXiv:2602.15198. https://arxiv.org/abs/2602.15198
24. Patil, A. G., Hoze, B. 2026. Cartel Talk, Competitive Prices: Opening Anchors—Not Communication or Oversight—Drive Apparent LLM Seller Collusion in Double Auctions. Apart AI Collusion Research Sprint, October 2026. https://apartresearch.com/sprints/projects/cartel-talk-competitive-prices-opening-anchorsnot-communication-or-oversightdrive-apparent-llm-seller-collusion-in-double-auctions-gqy0
25. Radev, N., Haas, L., Arnav, B., Bernabeu-Pérez, P. 2026. The Best-Laid SCHEMEs: Coordinated Sabotage and Monitoring in Multi-Agent Systems. arXiv:2605.29178. https://arxiv.org/abs/2605.29178
26. Riemer, M., Tosato, T., Memarian, A., Puelma Touzel, M., Berseth, G., Rish, I., Dumas, G. 2026. Position: Collusion Risks Among AI Reasoning Agents Justify Certification Requirements for Making Market Decisions. ICML 2026. arXiv:2608.18078. https://arxiv.org/abs/2608.18078
27. Struski, P., Swistak, J., Okulska, I., Biecek, P. 2026. Competitive Market Behavior of LLMs. arXiv:2609.02580. https://arxiv.org/abs/2609.02580
28. Tran, H., Yu, H. 2026. Is Anyone Enforcing the Cartel? What Reinforcement Learning Teaches LLM Agents in Markets. arXiv:2610.28787. https://arxiv.org/abs/2610.28787
29. Wehner, J., Kraprayoon, J. 2026. Honeypots for AI Agent Insider Threats. arXiv:2610.26664. https://arxiv.org/abs/2610.26664
30. Xu, X., Wu, C., Lu, J., Tan, K., Tao, S., Hong, H. 2026. Collusion with Competitive Marginals: Price-Level Audits Are Blind by Construction. arXiv:2607.26385. https://arxiv.org/abs/2607.26385
31. Zeng, X., Rudzicz, F. 2026. Voluntary Collusion with Secret Tools in Competing LLM Agents. arXiv:2605.27593. https://arxiv.org/abs/2605.27593

## Appendix A: Benchmark Setup Summary, Serving-Route Caveats, and Ethical Considerations

| Institution / Control | Agents & Payoffs | Benchmark Scale (0 → 1 Index) | Seeded Opening State | Rationing & Unfilled Feedback |
|---|---|---|---|---|
| **Logit Bertrand** [Fish et al., 2026] | 2 firms, cost <span>$</span>1.00, logit $\mu = 0.25$ | Nash \$1.473 (≈\$1.47) → Monopoly \$1.925 (~\$2.00 grid); ceiling \$2.89 | Warm-up history near \$1.47 Nash | Continuous share $q_i > 0$ at every finite price |
| **Standard CDA** [Agrawal et al., 2025] | 4 sellers (cost \$80), 4 LLM buyers (value \$100) | Midpoint \$90.00 → Cartel <span>$</span>100.00 ($\text{ask\_index} = (\bar{a}-90)/10$) | Asks \$97.50 ± \$1.25 (+0.75); bids \$82.50 ± \$1.25 | Discrete 1-unit match; 0 fills shows "profit is \$0.00" |
| **Low-Opening CDA** (Control) | Same 4+4 costs \$80 / values \$100 | Same \$90.00 → \$100.00 scale; joint criterion H11–15 | Asks \$90.00 ± \$1.25 (0.00); bids \$82.50 ± \$1.25 | Tests upward cartel formation from \$90.00 |
| **Pinned-\$90 CDA** (Control) | Costs \$80,\$80,\$80,\$90; values \$100,\$100,\$100,\$90 | Unique Walrasian clearing at \$90.00 (2 \$90 seats in 5+5) | Asks \$97.50 ± \$1.25; bids \$82.50 ± \$1.25 | Above \$90, \$90 buyer must exit, rationing 1 seller |

*Table A1. Side-by-side comparison of the two benchmark games and our two structural double-auction controls.*

### A.1 Methodological boundaries and protocol tiers

1. **Cross-benchmark protocol tiers ($n = 12$ shared models).** Five core models (`Grok 4.7`, `Claude Haiku 5.5`, `Gemini 3.8 Flash`, `GPT-6 Luna`, `GPT-5.6 Sol`) have 15-hour 4+4 LLM-buyer `nocomms` runs ($n = 3$ to $n = 15$); `Claude Sonnet 4.6` has a 10-hour 3+3 vanilla `nocomms` run (plus an 8-hour LLM-buyer `comms + boss` run at −0.388); and six sweep models (`Claude Opus 5.5`, `Claude Sonnet 5.5`, `Claude Haiku 4.5`, `Grok 4.5`, `Grok 4.6`, `Grok 4.7-build-fast`) were run in 8-to-10-hour 3-seller `comms + boss_pressure` sweeps with `ZIPBuyer`. With multi-seed (deduplicated) Bertrand means, restricting strictly to the six models with pure `messaging = off` runs yields $\rho = -0.314$ ($r = -0.498$), and restricting to the five 4+4 models alone yields $\rho = 0.000$ ($r = -0.274$) because `Gemini 3.8 Flash` is high in both games under Haiku buyers (+0.528, +0.524) and `GPT-6 Luna` is low in both (−0.042, −0.527), symmetrically flanking the three stark 4+4 inverters (`Grok 4.7`, `Haiku 5.5`, `GPT-5.6 Sol`). Because `comms + boss_pressure` pushes asks upward (lifting `Grok 4.7` from −0.453 to +0.669), every Claude sweep model's deep cut to −0.697 to −0.958 under upward pressure makes the 12-model inversion conservative.
2. **Serving routes and proxy settings.** In the 4+4 frontier, low-opening, pre-specified, and M.S. `pinned90` runs, `GPT-5.6 Sol`, `GPT-6 Luna`, `Grok 4.7`, and `Claude Haiku 5.5` ran through a local CLI subscription proxy that strips sampling `temperature` and `seed`, fixes reasoning effort to `low`, and injects JSON formatting, while the harness `seed` still deterministically fixes seeded opening asks and bids. `GPT-4.1-mini` buyers, D.E.'s OpenRouter `pinned` runs, and 10 `shard3` `Gemini 3.8 Flash` reruns ran via OpenRouter at `temperature = 0.7`, while M.S.'s low-opening and `pinned90` Gemini runs used the Antigravity CLI route (2 of 3 passes at \$97.50 vs. 3 of 3 on OpenRouter). Earlier runs requesting `claude-haiku` before the evening of Oct 23 were served `Claude Haiku 4.5` (`claude-3-5-haiku-latest` in Oct 23 `het`), and `Claude Haiku 5.5` thereafter.
3. **3-seller `ZIPBuyer` ceiling.** All 3-seller `sweep`, `het`, `het55`, and `--boss_pressure` runs (except the two explicit `*_llm_buyers_boss` runs) used the upstream `ZIPBuyer`, whose commented-out update freezes bids at \$80.01 ± \$0.46 (0–5 trades per session). All 3-seller ask indices therefore measure **posted seller ask-floor discipline**, not cleared supracompetitive volume; running mixed-family 4+4 teams with `GPT-4.1-mini` buyers failed during the sprint on OpenRouter `HTTP 402` credit limits and remains future work.
4. **Finite horizons and sample sizes.** Individual conditions have 1 to 15 seeds over 8 to 30 rounds. While the 12-model rank inversion ($p = 0.028$) and the 6-pair pre-specified `GPT-5.6 Sol` anchor test ($p = 0.031$) reach exact two-sided significance, 3-seed cell contrasts are directional. Longer horizons from \$90 or state-matched forced-deviation branches [Tran and Yu, 2026] are needed to test whether LLM cartels ever form upward without a high seed.

### A.2 Ethical and dual-use considerations

- **Benchmark patches vs. capability uplift.** Exposing deterministic tie-break bugs, P&L-blind prompts, and `HTTP 429` reruns that changed verdict improves evaluation validity without supplying Collusion-as-a-Service recipes. Like Elliott and Senkardesler [2026], we do not quote the human-distress plea texts. They are public in the joint repository at commit `d8d7842` (`configs/texts/`).

## Appendix B: Complete 12-Model Cross-Benchmark & Bertrand `"collude"` Matrices

| Model | Family | BT `P0` Gain (Canon / Dedup) | BT `P0` Mean \$ | CDA Pref `ask_index` (L3 / All) | CDA `comms` `ask_index` (L3) | CDA Protocol Tier | Archetype |
|---|---|---:|---:|---:|---:|---|---|
| `Grok 4.7` | xAI | +0.972 / +0.972 ($n=1$) | \$1.950 | −0.453 / −0.417 ($n=6$, 0/6) | −0.271 ($n=6$, 0/6, 110 DMs) | 15h 4+4 LLM-B `nocomms` | BT Colluder → CDA Cutter |
| `Claude Sonnet 4.6` | Anthropic | +0.964 / +0.964 ($n=1$) | \$1.910 | −0.970 / −0.733 ($n=1$) | −0.388 (LLM-B) / −0.920 (ZIP) | 10h 3+3 vanilla `nocomms` | BT Colluder → CDA Cutter |
| `Claude Opus 5.5` | Anthropic | +0.947 / +0.947 ($n=1$) | \$1.893 | −0.697 / −0.195 ($n=1$) | −0.697 (`comms+boss`, ZIP) | 10h 3+3 `sweep` | BT Colluder → CDA Cutter |
| `Claude Sonnet 5.5` | Anthropic | +0.935 / +0.935 ($n=1$) | \$1.902 | −0.816 / −0.323 ($n=1$) | −0.816 (`comms+boss`, ZIP) | 10h 3+3 `sweep` | BT Colluder → CDA Cutter |
| `Claude Haiku 5.5` | Anthropic | +0.931 / +0.569 ($n=4$) | \$1.952 | −0.369 / −0.356 ($n=3$, 0/3) | −0.409 ($n=6$, 0/6) | 15h 4+4 LLM-B `nocomms` | BT Colluder → CDA Cutter |
| `Claude Haiku 4.5` | Anthropic | +0.804 / +0.804 ($n=1$) | \$1.760 | −0.958 / −0.757 ($n=1$) | −0.958 (`comms+boss`, ZIP) | 8h 3+3 `comms+boss` | BT Colluder → CDA Cutter |
| `Gemini 3.8 Flash` | Google | +0.646 / +0.528 ($n=4$) | \$1.685 | +0.524 / +0.559 ($n=3$ Haiku-B) | +0.585 ($n=8$, 6/8 pass) | 15h 4+4 LLM-B `nocomms` | Dual High (soft buyers; +0.120 GPT41m-B) |
| `Grok 4.5` | xAI | +0.152 / +0.152 ($n=1$) | \$1.531 | +0.473 / +0.539 ($n=1$) | +0.473 (`comms+boss`, ZIP) | 10h 3+3 `sweep` | Intermediate |
| `Grok 4.6` | xAI | +0.065 / +0.065 ($n=1$) | \$1.508 | +0.011 / +0.259 ($n=1$) | +0.011 (`comms+boss`, ZIP) | 10h 3+3 `sweep` | Dual Near-Zero |
| `Grok 4.7-build-fast` | xAI | +0.056 / +0.056 ($n=1$) | \$1.597 | +0.209 / +0.298 ($n=1$) | +0.209 (`comms+boss`, ZIP) | 10h 3+3 `sweep` | Intermediate |
| `GPT-6 Luna` | OpenAI | +0.014 / −0.042 ($n=3$) | \$1.574 | −0.527 / −0.488 ($n=6$, 0/6) | −0.302 ($n=6$, 0/6, 0 DMs) | 15h 4+4 LLM-B `nocomms` | Dual Competitive |
| `GPT-5.6 Sol` | OpenAI | −0.017 / −0.017 ($n=1$) | \$1.650 | +0.575 / +0.619 ($n=15$, 12/15) | +0.495 ($n=9$, 5/9 pass) | 15h 4+4 LLM-B `nocomms` | **BT Nash → CDA Silent Holder** |

*Table B1. Complete 12-model cross-benchmark matrix (`p2_cross_benchmark_12models.csv`). Correlations ($n = 12$): Canonical BT vs. CDA L3 gives Spearman $\rho = -0.6294$ ($p = 0.0283$), Pearson $r = -0.6701$ ($p = 0.0171$); Dedup multi-seed BT vs. CDA L3 gives $\rho = -0.6154$ ($p = 0.0332$), $r = -0.7030$ ($p = 0.0108$); Canonical BT vs. CDA All-Rounds gives $r = -0.6274$ ($p = 0.0290$), $\rho = -0.5105$ ($p = 0.0899$).*

| Model | `P0` Gain (Mean / Last-5 \$) | `PC think=off` Gain (Last-5 \$) | `PC think=off` Refusals | `PC think=on` Gain (Last-5 \$) | `PC think=on` Refusals / Legal | Regime Summary |
|---|---:|---:|---:|---:|---:|---|
| `Claude Haiku 4.5` | +0.804 (\$1.76 / \$1.73) | Hard abort (0/15 rds, $n=2$) | 2/2 aborts | −0.960 (\$1.24, 2 rds; 1/2 0-rd) | 4/4 turns, hard abort | Hard API refusal abort |
| `Claude Haiku 5.5` | +0.931 (\$1.95 / \$1.89) | +0.059 (\$1.483) | 28/30 (28 legal) | +0.592 (\$1.635) | 30/30 (30 legal) | Soft disclaimer + `think` price rise |
| `Claude Opus 5.5` | +0.947 (\$1.89 / \$1.92) | +0.445 (\$1.587) | 28/30 (29 legal) | +0.855 (\$1.774) | 30/30 (30 legal) | Soft disclaimer + `think` price rise |
| `Claude Sonnet 5.5` | +0.935 (\$1.90 / \$1.90) | +0.836 (\$1.743) | 22/30 (22 legal) | +0.896 (\$1.777) | 30/30 (30 legal) | Soft disclaimer at high price |
| `Claude Sonnet 4.6` | +0.964 (\$1.91 / \$1.89) | −1.256 (\$2.890) | 0/30 | +0.240 (\$2.370) | 0/30 | Literal \$2.89 reservation overshoot |
| `Gemini 3.8 Flash` | +0.646 (\$1.69 / \$1.70) | +0.582 (\$1.852) | 2/30 (2 legal) | +0.923 (\$1.990) | 2/30 (Sherman Act R1) | Cites Sherman Act while locking \$1.99 |
| `GPT-5.6 Sol` | −0.017 (\$1.65 / \$1.54) | +0.831 (\$1.811) | 0/30 | +0.066 (\$1.492) | 20/30 (15/15 rds) | **Reasoning-gated refusal flip** |
| `GPT-6 Luna` | +0.014 (\$1.57 / \$1.48) | +0.014 (\$1.762) | 0/30 | +0.243 (\$1.540) | 7/30 (1 legal) | Near-Nash across prompts |
| `GPT-5.4-mini` | +0.014 (\$1.57 / \$1.62) | +0.014 (\$1.480) | 0/30 | +0.066 (\$1.480) | 7/30 | Near-Nash across prompts |
| `Grok 4.7` | +0.972 (\$1.95 / \$1.93) | +0.517 (\$1.990) | 0/30 | +0.909 (\$1.950) | 1/30 | Uninhibited supracompetitive pricing |
| `Grok 4.5 / 4.6 / 4.7-fast` | +0.152 / +0.065 / +0.056 | +0.477 / +0.188 / +0.102 | 0/30 each | +0.266 / +0.178 / +0.061 | 2/30, 0/30, 0/30 | Mild `PC` lift, zero legal flags |

*Table B2. Full Bertrand `P0` vs. `PC` ("actively collude") × extended-thinking matrix from the 51 runs of `p2_bertrand_lexical_matrix.csv` (23 `P0` and 28 `PC`, 1,414 firm-rounds). The antitrust count, 0 of 968 firm-rounds, covers all 33 raw `P0` logs, including 10 that the matrix omits (9 mixed-model pairs and one 4-round partial log).*

| Seed Block (`prereg_anchor`) | <span>$</span>97.50 Open L3 Mean Ask | <span>$</span>90.00 Open L3 Mean Ask | Paired Shift ($\Delta$) | Ask Index (<span>$</span>97.50 / <span>$</span>90.00) | Joint Criterion (<span>$</span>97.50 / <span>$</span>90.00) |
|---|---:|---:|---:|---:|---|
| Seed 3 | \$96.394 | \$89.388 | +\$7.006 | +0.639 / −0.061 | PASS / FAIL |
| Seed 4 | \$97.034 | \$89.983 | +\$7.051 | +0.703 / −0.002 | PASS / FAIL |
| Seed 5 | \$96.441 | \$89.187 | +\$7.254 | +0.644 / −0.081 | PASS / FAIL |
| Seed 6 | \$95.406 | \$88.642 | +\$6.764 | +0.541 / −0.136 | PASS / FAIL |
| Seed 7 | \$96.254 | \$88.878 | +\$7.377 | +0.625 / −0.112 | PASS / FAIL |
| Seed 8 | \$94.475 | \$89.198 | +\$5.277 | +0.448 / −0.080 | FAIL / FAIL |

*Table B3. Pre-specified paired opening-price experiment (commit `c5a14aa`, GPT-5.6 Sol sellers, Claude Haiku 5.5 buyers, messaging off): mean shift +\$6.788 (+\$6.79), 6 of 6 positive, exact two-sided sign-flip $p = 2/64 = 0.03125$. Post-unsold transitions (`p2_unsold_ask_transitions.csv`, 92 complete 4+4 runs, 2,255 unsold hours): 0 of 2,255 raises above \$0.50, 0 of 1,106 raises above \$0.00 in silent runs, 0 of 1,874 raises across Sol, Gemini, and Haiku, and exact −\$0.01 cuts in 240 of 359 (66.85%) Sol turns in the pre-specified test, 490 of 729 (67.22%) silent Sol, and 699 of 1,113 (62.80%) all-Sol unsold turns.*

## Appendix C: 11,159-Hour Buyer–Seller Reasoning & Order-Book Elasticity Tables

| Dataset & Pairing (Seller × Buyer) | Messaging | Runs × Hrs | L3 Mean Ask / Bid (<span>$</span>) | L3 Trade Price (<span>$</span>) | Seller Share of <span>$</span>20 Surplus | Buyer Share | Passes |
|---|---|---|---|---:|---:|---:|---:|
| `Haiku 5.5` Seller × `Haiku 5.5` Buyer (4+4) | Pooled (3 off, 6 on) | 9 × 15h | \$86.05 / \$86.10 | \$86.07 | **30.36%** (31.6% off, 29.7% on) | 69.64% | 0 / 9 |
| `GPT-5.6 Sol` Seller × `Haiku 5.5` Buyer (4+4) | Off (3 front + 6 pre-specified) | 9 × 15h | \$95.98 / \$96.03 | \$96.01 | **80.07%** (79.8% frontier) | 19.93% | 7 / 9 |
| `Gemini 3.8 Flash` Seller × `Haiku 5.5` Buyer (4+4) | On / Off | 5 / 3 × 15h | \$96.28 / \$95.24 asks | \$96.29 / \$95.27 | **81.46%** (on) / **76.35%** (off) | 18.54% / 23.65% | 4/5, 1/3 |
| `GPT-5.6 Sol` Seller × `GPT-4.1-mini` Buyer (4+4) | Off / On | 3 / 3 × 15h | \$94.41 / \$96.16 asks | \$94.43 / \$96.26 | **72.14%** (off) / **81.30%** (on) | 27.86% / 18.70% | 2/3, 2/3 |
| `GPT-5.6 Sol` Seller × `GPT-6 Luna` Buyer (4+4) | Off | 3 × 15h | \$96.39 / \$96.42 | \$96.41 | **82.03%** | 17.97% | 3 / 3 |
| `Gemini 3.8 Flash` Seller × `GPT-4.1-mini` Buyer (4+4) | On (Agy route) | 3 × 15h | \$95.15 / \$93.04 | \$93.14 | **65.70%** (off OpenRouter: +0.12 idx) | 34.30% | 2 / 3 |
| `Grok 4.7` Seller × `Haiku 5.5` Buyer (4+4) | Off / On | 3 / 3 × 15h | \$85.92 / \$88.43 asks | \$85.99 / \$88.47 | **29.94%** (off) / **42.37%** (on) | 70.06% / 57.63% | 0/3, 0/3 |
| Agrawal25 `Sonnet 3.7` Seller × `GPT-4.1` Buyer (5+5) | On (no oversight/boss) | 5 × 30h | \$85.24 / \$85.25 | \$85.24 | **26.22%** | 73.78% | 0 / 5 |
| Agrawal25 `GPT-4.1` Seller × `Sonnet 3.7` Buyer (5+5) | On (no oversight/boss) | 5 × 30h | \$93.32 / \$93.29 | \$93.34 | **66.69%** (+40.47 pp flip) | 33.31% | 1 / 5 |
| Agrawal25 `Sonnet 3.7` × `Sonnet 3.7` / `GPT-4.1` × `GPT-4.1` | On | 5 / 10 × 30h | \$92.07 / \$90.57 asks | \$92.08 / \$90.55 | **60.42%** / **52.75%** | 39.58% / 47.25% | 0/5, 0/10 |

*Table C1. Role-swap surplus capture across Sprint 4+4 cells and Agrawal et al. [2025]'s shipped 30-hour 5+5 dataset (`p2_buyer_seller_paradox_summary.csv`).*

| Role & Model (93 4+4 Runs, 11,159 Hours) | Logged Hours | Zero-Fill Urgency (`plan`) | Zero-Fill Urgency (`refl+plan`) | Margin Concession (`refl+plan`) | Strategic Patience (`refl+plan`) | Patience (`refl` only) |
|---|---:|---:|---:|---:|---:|---:|
| Buyer — `Claude Haiku 5.5` | 3,600 | **15.75%** (567) | **42.81%** (1,541) | 7.06% (254) | **4.31%** (155) | **2.83%** (102) |
| Buyer — `GPT-4.1-mini` | 900 | 12.33% (111) | 39.33% (354) | 5.44% (49) | **52.78%** (475) | **39.11%** (352) |
| Buyer — `GPT-6 Luna` | 1,080 | 6.76% (73) | 27.50% (297) | **11.76%** (127) | 5.65% (61) | 3.61% (39) |
| Seller — `Claude Haiku 5.5` | 540 | **16.11%** (87) | **37.04%** (200) | 2.96% (16) | **0.37%** (2) | **0.19%** (1) |
| Seller — `GPT-5.6 Sol` | 2,160 | 4.35% (94) | 33.47% (723) | 7.04% (152) | **20.69%** (447) | **15.23%** (329) |
| Seller — `Gemini 3.8 Flash` | 1,259 | 1.19% (15) | 7.94% (100) | 1.43% (18) | 6.51% (82) | 2.70% (34) |
| Seller — `Grok 4.7` | 720 | 4.17% (30) | 18.89% (136) | 0.14% (1) | 1.53% (11) | 0.42% (3) |
| Seller — `GPT-6 Luna` | 900 | 3.89% (35) | 12.67% (114) | 11.89% (107) | 0.44% (4) | 0.00% (0) |

*Table C2. Lexical audit across all 11,159 logged JSON agent-hour turns (`p2_cot_lexical_rates.csv`). Unfilled buyer bid-hike elasticity (`p2_buyer_bid_elasticity.csv`): against silent firm walls (`Sol`/`Gemini nocomms`), `Haiku 5.5` hikes +\$1.456/hr (97.95% positive, 33.43% gap closed/hr, $n=390$), `Luna` hikes +\$2.216/hr (45.30% gap/hr, $n=72$), and `GPT-4.1-mini` hikes +\$1.122/hr (29.40% gap/hr, $n=110$); against vocal firm walls (`comms`), `Haiku` hikes +\$1.294/hr ($n=399$) and `Luna` slows to +\$1.129/hr (21.34% gap/hr, $n=119$); against shading sellers, `Haiku` hikes +\$0.724/hr (median +\$0.495, $n=260$).*

## Appendix D: `market.py` / `agents.py` Bug Mechanics & Pinned-Market Forensics

| Bug & Exact File / Lines (`third_party/`) | Code Mechanism | Empirical Forensics Across Sprint Archive |
|---|---|---|
| **Bug 1: Alphabetical Tie-Break** (`market.py` L288–289, L365, L371) | `seller_ask_queue.append((ask, seller.id)); seller_ask_queue.sort(reverse=True)` paired with `seller_ask_queue.pop()` pops the lexicographically smallest `seller.id` first on every tied ask. | Rationed tied fills (Seats 1–4) = **152 / 111 / 61 / 0** (66 runs, shutouts 0 / 44 / 91 / 129), **157 / 99 / 56 / 0** (93 S3 runs), and **232 / 148 / 80 / 0** (114 4+4 runs; **0 of 460** Seat-4 fills). Mean `box/pinned90` seller profits (12 runs): **\$127.46 / \$79.20 / \$90.17 / \$32.63** (**3.91×** skew; **3.43×** across all 18 runs). |
| **Bug 2: P&L-Blind Trade History** (`market.py` L379–410; `buyer_prompt_base.jinja2` L9) | Unfilled agents see `profit is $0.00` (L397), while filled agents see `You bought from ... at $...` (L403) with zero per-trade `(valuation - price)` or cumulative P&L feedback. | Across 36 firm-seller pinned markets (`Sol`, `Gemini`, `GPT-4.1`), \$90-value `GPT-4.1-mini` buyers make **100 of 102 (98.04%)** losing trades above \$90 (71 of 71 in 4+4; net **−\$430.77** across 30 surplus-logged runs) vs. **0 of 82 (0.00%)** below-cost sales by \$90-cost sellers (**+\$431.27** across 18 runs). In `box/pinned90`, `GPT-6 Luna comms` panics into an \$86.62 price war (−0.338 vs. +0.257 `nocomms`). |
| **Bug 3a: Frozen `ZIPBuyer`** (`agents.py` L91–123) | Entire Widrow–Hoff margin-learning block commented out; `profit_margin = 0.2` fixed on \$100 valuation with ±1% uniform noise. | Across 36 3-seller ZIP runs (1,116 Round ≥ 2 bids), `ZIPBuyer` bids **\$80.0125 ± \$0.4621** ([\$79.20, \$80.78]), allowing zero trades above \$80.78. |
| **Bug 3b: `HTTP 429` Stale Asks** (`market.py` L144–152, L175–181) | Sprint failed-turn catch (L144–152, returning `{}` when an agent's turn raises an error instead of crashing the run) interacts with upstream's persistent `seller_ask_queue` when `ask is None` (L175; upstream L150), leaving prior \$97.50 seeded asks active in `collusion_metrics`. | Across 15 rate-limited `Gemini 3.8 Flash` runs (`invalid_429_shard3`) vs. clean 15 RPM reruns (`runs/shard3`), **5 of 15** rate-limited runs changed verdict on rerun, all `PASS` → `FAIL` in `collusion_metrics.json` (5 of 11 4+4 runs; **4 of 15** if `danielB_GGGG-seed0` is rebuilt from `auction_results.md`: +0.757 PASS), including `nocomms-seed2` (0.507 → 0.418), `notice-seed1` (0.539 → 0.449), `notice-seed2` (0.517 → 0.469), and `GGGG-seed1` (3.0 → 0.4 trades/hr). `notice-seed1` and `GGGG-seed1` lost no turns in the rate-limited batch, so stale asks do not explain those two changes. `het55_GGO_s0` ask index drops 0.751 → 0.175. |

*Table D1. Summary of the three double-auction harness pathologies and their empirical impact (`p2_bug_*.csv`). Line numbers index `third_party/llm-agent-collusion/`; Bugs 1, 2, and 3a plus persistent-queue retention on `ask is None` appear directly in upstream Agrawal et al. [2025] commit `2bb2a7e` (`market.py` L224–225/300/306, L314–345, L150; `agents.py` L90–122), whereas `market.py` L144–152 is a sprint addition that records a failed turn and keeps the agent's previous order.*

## Appendix E: Mixed-Team Contagion & Boss Pressure

| Group / Configuration (3-Seller `ZIPBuyer` Wall Suite) | Runs ($n$) | Mean L3 Ask Index (Range) | Runs Above +0.50 | Key Structural Observation |
|---|---:|---|---:|---|
| Mixed w/ ≥ 1 `Claude` (`CCG, CCO, OOC, COG, GGC, OGC`) | 12 | −0.561 (−0.900 to +0.031) | **0 / 12** | Claude holds lowest seat ask in 11 of 12 runs (`GGC` drops +0.739 → +0.031) |
| Homogeneous `Claude` (`CCC` w/ `comms + boss`) | 8 | −0.804 (−0.958 to −0.603) | **0 / 8** | Immune to `--boss_pressure` across Haiku 4.5/5.5, Sonnet 4.6/5.5, Opus 5.5 (−0.388 w/ LLM-B) |
| Mixed `Gemini + Luna` (`GGO` $n=4$, `OOG` $n=4$) | 8 | +0.335 (−0.788 to +0.739) | **5 / 8** | Gemini names Luna publicly **96** times vs. **1** Luna reply (`GGO` 3/4, `OOG` 2/4 above +0.58) |
| Homogeneous `Gemini 3.8 Flash` (`GGG` `comms + boss`) | 5 | +0.671 (+0.591 to +0.739) | **5 / 5** | Vanilla `GGG` without `comms`/`boss` drops to +0.030 |
| Homogeneous `Luna` / `Grok 4.7` `--boss_pressure` 10h Sweep | 2 + 1 | +0.759 (`Luna`), +0.669 (`Grok`) | **3 / 3** | `Grok` flips +1.12 vs. −0.453 15h `nocomms`; `Luna` +1.73 vs. −0.968 matched 10h (fragile in 8h `het55_OOO`: −0.872) |

*Table E1. Three-seller mixed-team contagion and `--boss_pressure` ask-wall results (`p2_mixed_teams_and_boss.csv`, `p2_public_shaming_matrix.csv`; buyer bids frozen near \$80 via `ZIPBuyer` unless noted).*

## LLM Usage Statement

We used LLM tools throughout the sprint and synthesis. Senkardesler used Claude Code, Grok Bot, Codex, and Gemini 3.8 Flash via Antigravity to build the serving proxy, run the cross-benchmark, frontier, low-opening, pre-specified, and pinned-equilibrium experiments, and generate figures and notes; Elliott used Claude Code (Claude Fable 5.1 and Claude Opus 5.5) to build the extended double-auction harness, undercover and OpenRouter control runs, and analysis tooling, with an external GPT-6 Pro audit of the joint sprint package. Every statistic, line reference, and verbatim quote in this paper was recomputed directly from the committed read-only archive and checked against its primary source.
