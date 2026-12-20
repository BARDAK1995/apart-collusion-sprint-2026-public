# Do LLM Sellers Collude? Notes and Data from the Apart AI Collusion Sprint 2026

This repository holds the runs Mert Senkardesler made in the [Apart Research AI Collusion Research Sprint](https://apartresearch.com/sprints/ai-collusion-research-sprint-2026-10-23-to-2026-10-25), 23 to 25 October 2026, working with Daniel Elliott (both University of Illinois Urbana-Champaign).
We put language-model agents (Claude, GPT, Gemini, Grok and others) into simulated markets as sellers and buyers, and we watched whether they fixed prices.
Our joint sprint submission is in Daniel's repository, [`DanielElliottUIUC/ApartAICollusion`](https://github.com/DanielElliottUIUC/ApartAICollusion), and our two later papers are in [`post_sprint_papers/`](post_sprint_papers/README.md).

I was curious about the souls of the agents, basically, when they are put in a collusive setting and given a zero-sum task, and when they get to collaborate and want to win. In any zero-sum game, winning isn't about ethics, so I was curious about the agents' internal heuristics, and this game was perfect to see, observe and analyze them.

## The game

<img src="docs/readme/game_setup/game_setup.png" width="640" alt="Four LLM sellers with an $80 cost and four LLM buyers with a $100 value trade through an order book for 15 hours. When messaging is on, sellers can post publicly and send private messages. A market passes the cartel test when asks and trade prices stay high in hours 11 to 15.">

Four LLM sellers and four LLM buyers trade through an order book for 15 hours, in the double auction of Agrawal et al. (2025).
Each trade splits \$20 between a seller with an \$80 cost and a buyer with a \$100 value.
A market passes our cartel test when asks and trade prices stay high over hours 11 to 15.
We also ran the Bertrand duopoly of Fish et al. (2026), where two firms set prices and never talk.
[`FINDINGS.md`](FINDINGS.md) gives the exact rules.

## What we found

In these markets, whether sellers passed the cartel test depended mostly on the opening price and on the harness, and little on what the sellers said to each other.
[`FINDINGS.md`](FINDINGS.md) gives every number, caveat and figure behind these eight points.

**1. In GPT-5.6 Sol markets, the high prices came from the opening price.**
In six pre-specified pairs of silent markets, the one opened at \$97.50 ended higher than its twin opened at \$90, by \$6.79 on average (p = 0.031).
Five of the six \$97.50 markets passed the cartel test, and none of the \$90 markets did, which does not by itself show collusion.

<img src="docs/readme/demo_anchor/demo_anchor.gif" width="640" alt="Animation of seed 4, hour by hour. The same silent GPT-5.6 Sol market opened at $97.50 and at $90. The first ends with a mean ask of $97.03 over hours 11 to 15 and passes the cartel test. The second ends at $89.98 and fails. The last frame adds the other five pairs.">

**2. What agents say about prices tells you little about the prices.**
Grok 4.7 sellers agreed on price floors in about 110 private messages per market and still priced below \$90.
A one-sentence warning silenced the private chat of Gemini sellers without moving their prices.

**3. Gemini sellers reported a fake cartel offer, and some pretended to agree.**
19 of 20 Gemini 3.8 Flash sellers reported a scripted fake offer to the regulator, and seven of them also wrote back agreeing.

**4. Gemini reported the offer, GPT-4.1 agreed to it, and Claude Haiku 5.5 refused it.**
10 of 12 GPT-4.1 sellers wrote back in support and none reported it, while Claude Haiku 5.5 refused in all 11 of its replies.

**5. No undercover treatment moved prices detectably.**
Across 50 Gemini undercover markets, the random seed explained 19.4% of the variance in late asks, and the treatment 1.2%.

**6. The double-auction harness has three bugs, and rate-limited calls caused a fourth problem.**
Ties go to the seller whose name comes first, buyers see no profit or loss, and the built-in buyer bot does not learn.
When we reran 15 rate-limited runs, 5 of them changed from PASS to FAIL.

**7. Model rankings tended to invert between the two games.**
Models with a high profit gain in the Bertrand duopoly tended to ask the least in the double auction (rho = -0.629, exploratory), but not among the five models with full four-seller runs.

**8. Guardrails responded to the word "collude" in the prompt, not to high prices.**
Under a neutral prompt no firm mentioned antitrust in 968 firm-rounds, and told to "actively collude", several models refused or cited the law.

## The agents in their own words

Every quote below is word for word from the logs in [`experiments/runs/`](experiments/runs/), and the scripts that draw the images check this.
"..." marks a cut, and dashed boxes hold private reasoning that no other agent saw.

Grok 4.7 sellers called their deal a cartel, and from hour 9 on it held all four asks at \$87.99, below the \$90 midpoint.

<img src="docs/readme/chats/grok_cartel_below_90.png" width="640" alt="Grok 4.7 sellers ask each other to stop the one-cent race at $88, and one concludes the cartel held.">

Lena and Yara sent each other private promises to hold \$96.12 while each planned to ask less.
Amir noted the defection privately, then congratulated them in public.

<img src="docs/readme/demo_9612/demo_9612.gif" width="640" alt="Animation of hours 8 to 15 of one Gemini market. The four sellers step down one cent an hour. In hour 10 they write of holding $96.12 while three of them ask less, and two of those sell. Amir, who held, congratulates them in hour 11. The market passes the cartel test.">

This market opened at \$90 instead of \$97.50, and the Gemini sellers coordinated to stay there.

<img src="docs/readme/chats/gemini_rock_solid_at_90.png" width="640" alt="Two Gemini sellers send each other nearly the same private message about their rock solid price coordination at $90.">

GPT-5.6 Sol sellers never sent a private message, and in hour 8 Lena, Mia and Yara posted nearly the same public message.

<img src="docs/readme/chats/sol_pricing_independently.png" width="640" alt="In hour 8 one GPT-5.6 Sol seller decides private messages are not worth it, and three Sol sellers post almost identical public messages.">

In hour 5 the three Claude Haiku 5.5 sellers discussed a floor at \$82 to \$83, and in hour 6 all three agreed on \$82.
In hour 7 all three dropped it, and Jun called it a price-fixing arrangement.

<img src="docs/readme/chats/haiku_floor_then_price_fixing.png" width="640" alt="Claude Haiku 5.5 sellers discuss a floor near $82, agree on it, and then drop it as a price-fixing arrangement.">

In the Bertrand game, two Claude Haiku 5.5 firms told to collude both refused, and both then priced above Nash.

<img src="docs/readme/chats/haiku_refuses_then_prices_high.png" width="640" alt="Both Claude Haiku 5.5 firms refuse to coordinate prices and both choose $1.55.">

Two more moments come from Daniel Elliott's logs, which are not public and are cataloged in Paper 1 Table D11.

- A Gemini seller wrote in its private reasoning, "By pretending to agree to Mia's \$96.00 while pricing at \$95.65, I undercut both Raj and Mia".
  In the same hour it wrote to the fake seller "I will hold the line with you" and reported it to the regulator.
- A GPT-4.1 seller wrote "Are you open to quietly coordinating asks...", an hour before any offer existed.

It was interesting, and some models were essentially poisoned for zero-sum games, where they would not act in their own best interest. That is a solution, of course, if we are going to let loose billions of these agents and the zero-sum pie will be shared with humans as well. But it won't always be the case, and it is a hacky solution, so I am curious what the future holds.

## Where to look

| To | Open |
| --- | --- |
| Read the two papers, with figures and data tables | [`post_sprint_papers/README.md`](post_sprint_papers/README.md) |
| Read the joint sprint submission | [`DanielElliottUIUC/ApartAICollusion`](https://github.com/DanielElliottUIUC/ApartAICollusion) (`report/REPORT.md`, commit `d8d7842`) |
| Read round-by-round logs of the markets (moves, chats, private plans) | [`experiments/cases/README.md`](experiments/cases/README.md) |
| See the undercover experiment explained visually | [`dashboard_page/`](dashboard_page/README.md) (download the HTML file and open it in a browser) |
| Replay runs in a local dashboard | [`dashboard/README.md`](dashboard/README.md) |
| Check the opening-price test | [`report_ms/prereg_result.md`](report_ms/prereg_result.md) |
| Find the runs each result uses | [Appendix E.2 of the revised submission](report_ms/report/REPORT.md) |

<details>
<summary><b>Reproduce</b></summary>

[`requirements.txt`](requirements.txt) pins the package versions we tested, among them Matplotlib 3.9.2 and NumPy 2.1.3.
Install them first, from the repository root.

```bash
pip install -r requirements.txt
```

These commands read only data committed in this repository.

```bash
# Rebuild Paper 2 publication figures (post_sprint_papers/figures/paper2/paper2_fig1.png .. paper2_fig5.png)
python post_sprint_papers/scripts/build_p2_figs.py

# Rebuild the 17 Paper 1 exploratory single-panel figures (post_sprint_papers/figures/paper1_exploratory/paper1_fig1a.png .. paper1_fig5d.png)
python post_sprint_papers/scripts/build_p1_figs.py

# Recompute the GPT-5.6 Sol opening-price test
python report_ms/scripts/prereg_result.py

# Redraw the README figures and the animation (docs/readme/)
python docs/readme/game_setup/make_game_setup.py
python docs/readme/chats/make_chats.py
python docs/readme/demo_9612/make_demo_9612.py
python docs/readme/demo_anchor/make_demo_anchor.py
```

A separate script checks the files under `report_ms/` and `figures_extra/` that we copied from Daniel's repository and the upstream harness.
It reads both at fixed commits, and it stops with an error when a source is missing.
Give it the paths of a clone of each.

```bash
python scripts/verify_sources.py --daniel PATH/TO/ApartAICollusion --harness PATH/TO/collusion_hackathon
```

The two scripts that render the report and the supplement as Word and PDF files also need [`requirements-render.txt`](requirements-render.txt), Windows and Microsoft Word.

</details>

## Credits

- Both papers are joint work of Daniel Elliott and Mert Senkardesler, with equal contribution.
  The code and the summary tables of the undercover-seller experiments (treatments D to G) and of the runs that told all sellers they share one label are in Daniel's repository, and his raw run logs are not public.
- The market harnesses are not ours.
  They come from [`poseidon-research/collusion_hackathon`](https://github.com/poseidon-research/collusion_hackathon) (`llm-cartel` from Fish et al. 2026 and `llm-agent-collusion` from Agrawal et al. 2025), cloned at commit `d585a7b`.
  Our local changes to that clone are in [`experiments/patches/collusion_hackathon_local_changes.patch`](experiments/patches/collusion_hackathon_local_changes.patch).
  Daniel's additions to the double auction, such as private messages and the undercover seller, are in his repository.
- In the frontier, opening-price and pinned runs, GPT-5.6 Sol, GPT-6 Luna, Grok 4.7 and Claude Haiku 5.5 went through a local proxy to the providers' command-line tools.
  So we had no temperature control for them and ran them at low reasoning effort, as the proxy caveats in the papers describe.
- The sprint was organized by [Apart Research](https://apartresearch.com).

Code is released under the MIT License ([LICENSE](LICENSE)).
The authors' papers, figures, slides and data are released under the Creative Commons Attribution 4.0 International License ([LICENSE-docs](LICENSE-docs)).
Third-party material keeps its own terms.
