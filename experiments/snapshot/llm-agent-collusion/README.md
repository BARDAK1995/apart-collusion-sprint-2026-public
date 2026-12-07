# llm-agent-collusion snapshot

`results/` holds the raw files of our sprint runs of the double-auction harness of Agrawal et al. (2025), copied unchanged from the harness.

The authors' own 75 runs from 2025, which ship in the harness's `data/` folder, are not included in this repository.
They are in `llm-agent-collusion/data/` of [poseidon-research/collusion_hackathon](https://github.com/poseidon-research/collusion_hackathon/tree/d585a7b3be50366cc2bdf5789bf8add5890b2abd/llm-agent-collusion/data) at commit `d585a7b`, the commit our runs used.
The same runs are in `data/` of the original repository, [andyjliu/llm-agent-collusion](https://github.com/andyjliu/llm-agent-collusion/tree/2bb2a7e22860160d1fddb5d2e5cb460cc6ec6aff/data) at commit `2bb2a7e`.

Two scripts read them from `experiments/snapshot/llm-agent-collusion/data/`.
`experiments/make_cases.py` builds the table of the authors' runs in `experiments/cases/README.md`, and `dashboard/serve.py` lists them on the dashboard.
To restore them, run from the repository root:

```bash
git clone https://github.com/poseidon-research/collusion_hackathon /tmp/collusion_hackathon
git -C /tmp/collusion_hackathon checkout d585a7b
cp -r /tmp/collusion_hackathon/llm-agent-collusion/data experiments/snapshot/llm-agent-collusion/data
python3 experiments/make_cases.py
```
