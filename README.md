<div align="center">

<img src="docs/media/banner.png" alt="Campaign Budget Agent. A real request: 155 dollars to spend on three ads. The cheapest is rejected because 13.4% of its results are invalid and the limit is 8%. The other two get 57 and 88 dollars, and 10 dollars stay unspent. Five steps alternate between Python and the model: evidence, decide, allocate, explain, verify." width="900">

<h1>Campaign Budget Agent</h1>

**An LLM agent that decides which ads to fund, where, and with how much. The model reads and explains; Python does every sum and enforces every rule.**

[![tests](https://github.com/esammostafa9-cloud/campaign-budget-agent/actions/workflows/ci.yml/badge.svg)](https://github.com/esammostafa9-cloud/campaign-budget-agent/actions/workflows/ci.yml) [![security](https://github.com/esammostafa9-cloud/campaign-budget-agent/actions/workflows/security.yml/badge.svg)](https://github.com/esammostafa9-cloud/campaign-budget-agent/actions/workflows/security.yml) ![Python 3.11](https://img.shields.io/badge/python-3.11-blue) ![License: MIT](https://img.shields.io/badge/license-MIT-green)

[Demo](#see-it-work) · [Example](#a-real-example) · [How it works](#how-it-works) · [Results](#what-the-contest-taught-me) · [Quick start](#quick-start) · [Architecture](docs/ARCHITECTURE.md) · [Decisions](docs/DECISIONS.md)

</div>

I built the first version alone in 24 hours for [HackerRank Orchestrate, December 2026](https://www.hackerrank.com/contests/hackerrank-orchestrate-december26/challenges/are-the-campaigns-working) and finished **707th of 4,459**. Then I read every plan the judge had marked down and rebuilt the agent around what I learned. This repository holds that second version.

## See it work

<div align="center">
<img src="docs/media/demo.gif" alt="Terminal recording: the agent rejects the cheapest ad because it breaks the client's limit, funds two others, and leaves 10 dollars unspent. Then the evaluator accepts all 37 worked plans." width="900">
</div>

With [Docker](https://docs.docker.com/get-docker/), you can run this without an API key:

```bash
git clone https://github.com/esammostafa9-cloud/campaign-budget-agent.git && cd campaign-budget-agent &&
git clone --depth 1 https://github.com/interviewstreet/hackerrank-orchestrate-december26.git .official &&
mv .official/dataset dataset &&
docker compose run --rm agent show case_465
```

This is the Python half of the agent: evidence, limits and arithmetic. The model half reads the client's wording and writes the explanation, and needs a free key ([quick start](#quick-start)).

## At a glance

| What to look for | Where to find it |
|---|---|
| **Reliable use of an LLM:** a client's term counts only if the model quotes it word for word | [`planning/terms.py`](src/campaign_agent/planning/terms.py) |
| **Safe money handling:** whole dollars, every cap enforced, and a plan that breaks a rule is never written | [`planning/allocation.py`](src/campaign_agent/planning/allocation.py), [`verification.py`](src/campaign_agent/planning/verification.py) |
| **Honest evaluation:** a second reading of the rules that found 29 bad plans in my own submission | [`evaluation/`](src/campaign_agent/evaluation) |
| **Running on a free tier:** pacing, retries, caching and runs that resume | [`llm/`](src/campaign_agent/llm), [`runs.py`](src/campaign_agent/runs.py) |
| **Engineering:** 191 offline tests, type checks, a locked-down container, security scans in CI | [`tests/`](tests), [workflows](.github/workflows) |

| | Version 1, submitted | Version 2, this code |
|---|---|---|
| Where | its [reports](reports); the code is not published, because its history contains HackerRank's dataset | [`src/campaign_agent/`](src/campaign_agent) |
| Tested with | the live models, all 500 requests | 191 offline tests, including all 500 requests, without a live model |

All live results on this page come from version 1. Version 2 has not been run against the live models, so I claim no live score for it.

## The problem

An agency runs 30 client campaigns and has 500 budget requests to answer. Each client has a fixed budget, one result to improve (such as cheaper orders) and one number to protect (such as returns at or below 8%). For every request the agent must:

- split the budget over eligible ads and placements, in whole dollars, without breaking any cap;
- show the numbers behind the plan, and say what is still pending;
- suggest creative changes that point to a video timestamp, an image detail or a line of copy;
- use finished A/B tests fairly, or design a new one with its cost and timing;
- cite its sources, all dated on or before the decision date.

The data is spread over several SQLite databases, 88 images and videos, and free text. The hard part is the free text: a client's question or an ad's limit can hold a signed term that changes the answer.

## A real example

Request `case_465` from the submitted run. A client has $155 for two approved markets. They want the cheapest completed trade-in estimates, with invalid estimates at or below 8%.

| Ad | Market | Cost per estimate | Invalid estimates | Decision |
|---|---|---|---|---|
| ad_154 | California | **$4.95** | **13.4%** | Not funded: breaks the 8% limit |
| ad_37 | California | $7.04 | 6.25% | **$57**, its full limit |
| ad_38 | New York | $11.14 | 5.59% | **$88**, its full limit |

The cheapest ad is the wrong one to buy, and the last $10 stays unspent because no qualifying ad has room for it. The agent still learned from the ad it rejected: it proposed testing ad_154's opening line, which asks people to check that their phone model qualifies, on ad_37, and said that the test should not change today's spend.

## How it works

```mermaid
flowchart LR
    E["<b>Evidence</b><br/>Python<br/>nothing after<br/>the cutoff"] --> D["<b>1. Decide</b><br/>model<br/>quotes the<br/>client's terms"]
    D --> A["<b>2. Allocate</b><br/>Python<br/>checks quotes,<br/>splits the budget"]
    A --> X["<b>3. Explain</b><br/>model<br/>writes up the<br/>final amounts"]
    X --> V["<b>Verify</b><br/>Python<br/>refuses any<br/>broken rule"]
```

1. **Decide.** The model reads the question, the limits and the creative notes, and reports the terms that Python cannot see: a cap shared by several ads, a signed value per order, "one booking only", or a creative that breaks an approval condition. Each term must come with an exact quote. Python looks the quote up in the source and ignores any term it cannot find.
2. **Allocate.** Python ranks the qualifying ads and fills the budget in whole dollars.
3. **Explain.** Only now does the model write the rationale, creative advice and tests, starting from the final amounts. Figures and source ids that are not in the evidence are sent back once for correction.

A row that breaks a hard rule is never written, whatever the model says. The full design is in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

| Role | Model (Google AI Studio, free tier) | Job |
|---|---|---|
| Planner | Gemma 4 31B | decide and explain |
| Vision | Gemini 3.8 Flash | describe each image or video once |
| Judge | Gemini 3.5 Flash-Lite | review finished plans; not the planner's model |

## What the contest taught me

| Submitted run, 500 requests | Result |
|---|---|
| Passed its own rule checks | 500 of 500 |
| LLM judge | 463 PASS, 11 PARTIAL, 26 FAIL |
| Worked samples matched exactly | 36 of 37 |
| Model calls and tokens | 633 calls, 2.35M tokens |
| Cost | $0 (free tier) |

Those numbers looked good, so I read the failures one by one. They fell into a few families:

| What went wrong in version 1 | What version 2 does |
|---|---|
| The model wrote the rationale **before** Python set the amounts, so some texts contradicted the plan | Writes the explanation last, from the final amounts |
| A shared cap written in the client's question was missed in 9 of 18 cases | The model quotes the cap; Python enforces it |
| "One whole booking only" was split into parts or left unfunded | Python compares whole bookings by projected result |
| A signed value per order was left out, so profitable ads were not funded | The signed value goes into the metrics |
| Ads that break a creative approval condition were funded | The model checks the condition against the notes; the row is excluded |
| The model did a division itself and ranked the wrong ad first | Python ranks, including per dollar |
| When a client asked about a rival's ad (19 requests), its results were never loaded | Peer results are shown as context, and can never be funded |
| The judge could not see the spend, so it passed that mistake | The judge now sees spend, limits, terms and rule notes |

The uncomfortable part: version 1's evaluator shared version 1's blind spots. Version 2's evaluator reads the signed terms on its own, with separate code. Pointed at the submitted output, it passes **471 of 500** and fails 29. The old judge had passed 18 of those 29. **The first score was too kind.**

### How version 2 was checked

| Check | Result |
|---|---|
| Evidence tables compared with version 1, all 537 requests | identical |
| Worked sample metrics and hard rules | all 37 samples reproduced |
| Requests that get a valid plan when the terms are read correctly | 500 of 500 |
| Automated tests, no network and no key | 191 passing, over 90% of the code covered |
| How well the live model reads the terms | not measured |

The third row uses the evaluator's own reading in place of the model. It proves the Python half, not the model half.

## Quick start

Start with the command under [See it work](#see-it-work). The dataset belongs to HackerRank, so it is not stored here; the command fetches it from their public starter repository. Then check the setup:

```bash
docker compose run --rm agent check
```

```text
dataset   /data
requests  500, with 1574 evidence rows computed
creatives 88 files
provider  gemini: key MISSING (GEMINI_API_KEY); planner=gemma-4-31b-it, vision=gemini-3.8-flash, judge=gemini-3.5-flash-lite
```

Still without a key, look at any other request with `show`, or let the evaluator check HackerRank's 37 worked plans. It must accept them all:

```bash
docker compose run --rm agent evaluate --samples --no-judge --output ../data/sample_output.csv --out samples.md
```

To plan with the live models, copy `.env.example` to `.env` and add a free key from [Google AI Studio](https://aistudio.google.com):

```bash
docker compose run --rm agent describe                # reads each image and video once, then cached
docker compose run --rm agent run --cases case_54     # one request
docker compose run --rm agent run                     # all 500, resumable; writes results/output.csv
docker compose run --rm agent evaluate                # one verdict per request
```

The free tier allows a limited number of tokens per minute, so a full run takes hours. It paces itself, saves every finished request, and continues where it stopped if you run the same command again.

<details>
<summary>Without Docker</summary>

Install [uv](https://docs.astral.sh/uv/), then:

```bash
uv sync
uv run campaign-agent check
uv run pytest
```

</details>

## Repository layout

| Path | What it holds |
|---|---|
| `src/campaign_agent/` | The agent: `data`, `creatives`, `llm`, `planning`, `evaluation`, `prompts` |
| `tests/` | Offline tests; model replies are scripted |
| `reports/v1.0.0/` | The submitted run: a verdict for every request, tokens and cost |
| `docs/` | [Architecture](docs/ARCHITECTURE.md) and [decision log](docs/DECISIONS.md) |
| `results/` | Where your own runs are written (ignored by git) |

## Security

- The key lives only in `.env`, which git and the Docker image both ignore. Error messages are scrubbed of anything that looks like a key.
- Databases are opened read-only, and media paths cannot leave the dataset folder.
- Client questions and ad copy are treated as data. Even if a model followed an instruction hidden in them, Python would still refuse a plan that breaks a rule.
- The container runs as a normal user with a read-only filesystem and no extra privileges.
- CI scans the full git history for secrets, the code for unsafe patterns, and the dependencies for known vulnerabilities.

See the [security policy](.github/SECURITY.md) to report a problem.

## Limits

- Version 2 has no live results. `campaign-agent run` and `evaluate` would produce them with a Google AI Studio key.
- Videos are read from sampled frames. Sound is not used.
- Planning now takes two model calls per request instead of one, so a run uses more tokens than version 1.
- The evaluator recognises the wordings of signed terms found in this dataset. A new wording needs a new pattern.

## Credits

The challenge and its dataset belong to HackerRank ([starter repository](https://github.com/interviewstreet/hackerrank-orchestrate-december26)). They are not included here and not covered by this licence. I designed and built this with [Claude Code](https://claude.com/claude-code) as my coding assistant.

Code licence: [MIT](LICENSE). See also the [changelog](CHANGELOG.md) and the [contributing guide](CONTRIBUTING.md).
