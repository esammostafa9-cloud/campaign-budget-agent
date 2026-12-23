# Architecture

One rule shapes the design: **the model reads and reasons, Python counts and enforces.** A language model is good at
finding a signed term in a paragraph and at explaining a plan. It is not reliable at sums, and nobody should have to
trust it with a budget.

## One request, step by step

| Step | Module | What happens |
|---|---|---|
| Retrieve | `data/tools.py` | Fixed, read-only SQL. The `as_of` cutoff is part of every query, so later evidence is never loaded. |
| Compute | `data/evidence.py`, `data/metrics.py` | One row per ad and placement: spend, outcomes, primary metric, secondary metric, status, caps. |
| Look | `creatives/` | Images (every image of a carousel) and sampled video frames are described by the vision model, once per file, then cached. |
| Decide | `planning/planner.py`, `prompts/decide.md` | The model returns terms, exclusions and a ranking. It never returns an amount. |
| Ground | `planning/terms.py` | A term counts only if its exact quote, and its amount, are in the question or in that ad's limits. |
| Allocate | `planning/allocation.py` | Rank the qualifying rows and fund them in whole dollars, or book one whole block. |
| Explain | `prompts/explain.md`, `planning/grounding.py` | The model writes from the final amounts. Unknown figures and ids go back once. |
| Verify | `planning/verification.py` | Hard rules. A row that breaks one raises `UnsafePlan` and is not saved. |
| Save | `runs.py`, `output.py` | Every request is stored at once with its trace, then written to a validated CSV. |

## Why it is split this way

**Two model calls, not one.** Version 1 asked for the order and the rationale together, then Python set the amounts.
When a cap changed the plan, the text no longer matched it. Now the text is written last.

**Quotes instead of trust.** Asking the model for a cap invites it to invent one. Asking for the exact words lets Python
check. If a term fails the check, the model gets one chance to correct it, and then it is dropped and recorded in the
trace.

**Ranking keys instead of free ordering.** The model picks *how* to rank (`objective`, `per_dollar`, or `custom` when
the client asks for something else). For the first two, Python computes the order, so the model cannot get it wrong by
doing arithmetic. For `custom`, the model lists the rows and Python still enforces every limit.

**An evaluator that does not share the planner's code for terms.** `evaluation/signed_terms.py` reads shared caps,
signed values and one-booking terms with its own patterns. If planner and evaluator used the same reading, the
evaluator could never catch a misreading. It still shares the evidence table, which is checked separately against
HackerRank's 37 worked plans.

## The model client

`llm/` wraps the OpenAI-compatible API:

- `settings.py`: one model per role, limits per model, optional fallback providers.
- `pacing.py`: requests and tokens per minute, and a daily budget that survives a restart.
- `client.py`: waits as long as the server asks after a rate limit, retries overload, falls back when a daily quota is
  used up, caches replies, and repairs an answer that does not match its schema once.
- A rejected key or a used-up quota stops the whole run, because no later request could succeed. Any other error fails
  only that request.
- `usage.py`: one line per call with tokens, cost and purpose. The usage report is built from it.

## Evaluation

`campaign-agent evaluate` gives one verdict per request:

1. **Rule checks** (`checks.py`) recompute eligibility, caps, the budget, the secondary limit, dates, metrics and signed
   terms. One error means FAIL.
2. **Judge** (`judge.py`): a different model rates evidence, reasoning and decision. It is told where a better-ranked
   ad was passed over, so it can decide whether the reason given is good.
3. **Worked plans:** with `--samples`, allocations are compared with HackerRank's 37 answers.

`--no-judge` runs the rule checks alone, without a key.

## Known limits

- The evaluator's term patterns cover the wordings in this dataset only.
- The grounding check finds figures and ids that are not in the evidence. It does not notice a real figure used in the
  wrong sentence.
- Videos are read from sampled frames. Sound is not used.
- Planning takes two model calls per request instead of one, so a run uses more tokens than version 1.
- Creative approval conditions depend on the vision notes. If a note misses a detail, so does the exclusion.
