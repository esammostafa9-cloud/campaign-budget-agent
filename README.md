<div align="center">

<img src="docs/media/banner.png" alt="Campaign Budget Agent. A request from the challenge: 155 dollars to spend on three ads. The cheapest is rejected because 13.4% of its results are invalid and the limit is 8%. The other two get 57 and 88 dollars, and 10 dollars stay unspent. Five steps alternate between Python and the model: evidence, decide, allocate, explain, verify." width="900">

<h1>Campaign Budget Agent</h1>

**An LLM agent that decides which ads to fund, where, and with how much. The model reads and explains; Python does every sum and enforces every rule.**

[![tests](https://github.com/esammostafa9-cloud/campaign-budget-agent/actions/workflows/ci.yml/badge.svg)](https://github.com/esammostafa9-cloud/campaign-budget-agent/actions/workflows/ci.yml) ![Python 3.11](https://img.shields.io/badge/python-3.11-blue) [![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

[Demo](#demo) · [How it works](#how-it-works) · [Results](#results) · [Quick start](#quick-start) · [Architecture](docs/ARCHITECTURE.md) · [Decisions](docs/DECISIONS.md)

</div>

A marketing agency has 500 budget requests from 30 client campaigns. Each client has a fixed budget, one result to improve and one limit to respect. The records sit in SQLite databases, images, videos and free text, and a single sentence in a client's question can change the answer. The figures are synthetic and come from the challenge.

I built the first version of this agent solo in 24 hours for [HackerRank Orchestrate, December 2026](https://www.hackerrank.com/contests/hackerrank-orchestrate-december26/challenges/are-the-campaigns-working) and finished **707th of 4,459 (top 16%)**. Then I studied every plan the judge had marked down and rebuilt it. This repository holds the rebuilt version.

## Demo

<div align="center">
<img src="docs/media/demo.gif" alt="Terminal recording: the agent rejects the cheapest ad because it breaks the client's limit, funds two others, and leaves 10 dollars unspent. Then the evaluator accepts all 37 worked plans." width="900">
</div>

The cheapest ad is the wrong one to buy: 13.4% of its results are invalid, and the client allows 8%. The agent funds the other two up to their limits and leaves $10 unspent, because no qualifying ad has room for it.

Try it with [Docker](https://docs.docker.com/get-docker/). No API key needed:

```bash
git clone https://github.com/esammostafa9-cloud/campaign-budget-agent.git && cd campaign-budget-agent &&
git clone --depth 1 https://github.com/interviewstreet/hackerrank-orchestrate-december26.git .official &&
mv .official/dataset dataset &&
docker compose run --rm agent show case_465
```

For scripts, `campaign-agent show case_465 --json` prints one object with the `request`,
the evidence `rows`, funded `amounts` keyed by `row_id`, and `unallocated_usd`.
Each unfunded row includes a `reason`. Like the table, this uses rules and arithmetic
only, without calling a model.

## How it works

```mermaid
flowchart LR
    E["<b>Evidence</b><br/>Python<br/>nothing after<br/>the cutoff"] --> D["<b>1. Decide</b><br/>model<br/>quotes the<br/>client's terms"]
    D --> A["<b>2. Allocate</b><br/>Python<br/>checks quotes,<br/>splits the budget"]
    A --> X["<b>3. Explain</b><br/>model<br/>writes up the<br/>final amounts"]
    X --> V["<b>Verify</b><br/>Python<br/>refuses any<br/>broken rule"]
```

1. **Decide.** The model finds the terms that are written in plain language, such as a cap shared by several ads or "one booking only". It must quote each one exactly. Python looks the quote up in the source and ignores any term it cannot find. The model also picks the ranking rule, or lists the order itself when a client asks for something unusual.
2. **Allocate.** Python applies that ranking to the ads that qualify and fills the budget in whole dollars.
3. **Explain.** Only now does the model write the reasoning, creative advice and A/B tests, starting from the final amounts.

A plan that breaks a rule is never saved, whatever the model says. Gemma 4 31B plans, Gemini 3.8 Flash describes the images and videos, and Gemini 3.5 Flash-Lite judges the finished plans.

| Where to look in the code | What it shows |
|---|---|
| [`planning/terms.py`](src/campaign_agent/planning/terms.py) | Checking a model's claims against the source |
| [`planning/allocation.py`](src/campaign_agent/planning/allocation.py) | Turning a ranking into exact amounts |
| [`evaluation/`](src/campaign_agent/evaluation) | Rule checks and an LLM judge that do not trust the planner |
| [`llm/`](src/campaign_agent/llm) | Rate limits, retries, caching and runs that resume |
| [`tests/`](tests) | 193 tests that need no network and no key |

## Results

The submitted version planned all 500 requests with 633 model calls, at no cost on the free tier. Its own rule checks passed every plan, and its LLM judge passed 463.

That looked good, so I read the failures one by one, and wrote a stricter evaluator that reads the client's terms with separate code. It passed **471 of the 500 plans and failed 29. The original judge had approved 18 of those 29.**

| What went wrong in version 1 | What version 2 does |
|---|---|
| The reasoning was written before the amounts were set, so some texts contradicted the plan | Writes the explanation last, from the final amounts |
| A shared cap in the client's question was missed in 9 of 18 cases | The model quotes the cap; Python enforces it |
| "One booking only" was split into parts or left unfunded | Python compares whole bookings |
| The model did a division itself and ranked the wrong ad first | The model names the ranking rule; Python does the division |
| The judge could not see what was spent, so it passed that mistake | The judge sees spend, limits and terms |

Version 2 is tested offline: when the terms are read correctly, all 500 requests get a valid plan. It has **not** been run with the live models, so I claim no live score for it.

The submitted run's reports are in [`reports/`](reports), and the reasons behind each design choice are in the [decision log](docs/DECISIONS.md).

## Quick start

The command under [Demo](#demo) downloads the code, and the dataset from HackerRank's own repository. After that, you can check the evaluator against HackerRank's 37 worked plans, still without a key:

```bash
docker compose run --rm agent evaluate --samples --no-judge --output ../data/sample_output.csv --out samples.md
```

On Linux, if this reports "no permission", add `--user "$(id -u):$(id -g)"` after `--rm`.

To plan with the live models, copy `.env.example` to `.env` and add a free key from [Google AI Studio](https://aistudio.google.com):

```bash
docker compose run --rm agent describe                # read each image and video once
docker compose run --rm agent run --cases case_54     # plan one request
docker compose run --rm agent run                     # plan all 500; takes hours on the free tier, and can resume
docker compose run --rm agent evaluate                # one verdict per request
```

To work on the code without Docker, see the [contributing guide](CONTRIBUTING.md). For help, see [support](.github/SUPPORT.md).

## License and credits

The code is under the [MIT License](LICENSE). The challenge and its dataset belong to HackerRank and are not included here. I designed and built this with [Claude Code](https://claude.com/claude-code) as my coding assistant.
