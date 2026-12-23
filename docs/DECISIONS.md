# Decisions

Each entry gives the decision, the alternative and the reason. Entries 1 to 9 were made during the 24-hour contest and still hold. Entries 10 to 18 came afterwards, from reading every plan the judge had marked down.

## From the contest (13 December 2026)

### 1. The model reasons, Python counts
- **Decision:** the model reads, chooses and writes. Python computes every metric and enforces eligibility, caps, the budget, the secondary limit and the cutoff date.
- **Alternative:** give the model the raw records and ask for a finished plan.
- **Why:** a wrong sum in a budget is not acceptable, and a language model gives no guarantee against one. A purely rule-based agent fails the other way: it cannot read a condition written in prose.

### 2. Fixed read-only tools with the cutoff built in
- **Decision:** a small set of SQL queries on read-only connections. The `as_of` date is part of every query. When a report was published again, the latest snapshot on or before the cutoff counts.
- **Alternative:** let the model write SQL.
- **Why:** using later evidence breaks a rule of the task. If the filter sits in the tool, no caller can forget it.

### 3. Plain Python, no agent framework
- **Decision:** the OpenAI SDK, Pydantic and the standard library.
- **Why:** each request follows the same steps. A framework would add a layer to learn and debug, and nothing the task needs.

### 4. One model per role
- **Decision:** Gemma 4 31B plans, Gemini 3.8 Flash describes creatives, Gemini 3.5 Flash-Lite judges.
- **Alternative:** one model for everything.
- **Why:** the free tier meters each model separately, so image work does not slow planning down. A judge from another model also does not grade its own work. Among Google's free models, only Gemma's daily quota could carry 500 planning calls.

### 5. Read each creative once
- **Decision:** the vision model describes each image or video one time. The notes are cached by content hash and reused as text.
- **Alternative:** send the images with every request.
- **Why:** 88 files serve 500 requests, and the vision model allowed 20 calls a day. Several files share one call; each keeps its own notes.

### 6. Video frames through OpenCV
- **Decision:** `opencv-python-headless`, sampled at 0, 1 and 3 seconds and then evenly, at most six frames of 512 pixels.
- **Alternative:** a system FFmpeg.
- **Why:** the wheel brings its own decoder, so there is nothing else to install. Openings are sampled more densely because openings are what clients test.

### 7. Pacing, retries and resuming
- **Decision:** a sliding 60-second window per model for requests and tokens, a daily budget that survives a restart, and one saved record per finished request.
- **Alternative:** the SDK's own retries and a single write at the end.
- **Why:** those retries do not separate a one-minute limit from a used-up day. On a run of several hours, one outage must not cost the finished work.

### 8. How a worked plan is built
- **Finding:** in HackerRank's 37 worked plans, funding the qualifying ads best first, each up to its tightest cap, reproduces 36 exactly. The other one ranks by net value **per dollar**, because its question asks for that.
- **Decision:** the order depends on the question, so the model chooses it. The filling is arithmetic, so Python does it.

### 9. Two kinds of evaluation
- **Decision:** rules recomputed from the records for every row, then an LLM judge for what rules cannot see.
- **Alternative:** only a judge.
- **Why:** a judge misses arithmetic, and rules cannot tell whether an explanation answers the question.

## After the contest (22 and 23 December 2026)

### 10. Decide, allocate, explain
- **Decision:** two model calls per request, with the allocation between them.
- **Alternative:** keep one call and ask for a better rationale.
- **Why:** version 1 wrote the rationale before the amounts existed. In 12 of the marked-down cases, all from one family of questions, the text contradicted the plan. No prompt can describe amounts that are not known yet.
- **Cost:** more tokens per request, and a longer run on the free tier.

### 11. The model quotes terms, Python checks the quote
- **Decision:** shared caps, signed values, one-booking terms and creative exclusions each need an exact quote. Python looks for it in the question or in that ad's limits, and checks that the amount is inside it.
- **Alternative:** find these terms with regular expressions in the planner.
- **Why:** patterns only find wordings already seen, and a model without quotes can invent a cap. The quote keeps the model's flexibility and removes the trust.

### 12. Ranking keys, not a free order
- **Decision:** the model chooses `objective`, `per_dollar` or `custom`. Python computes the order for the first two. `custom` is for orders that neither can express: the model lists the rows, and every limit still applies.
- **Alternative:** the model lists the rows itself, as in version 1.
- **Why:** version 1 differed from the plain objective order in 16 of 500 requests, and one of those was an arithmetic mistake by the model. The one worked sample it missed was a division the model did itself.

### 13. An evaluator with its own reading of the terms
- **Decision:** `evaluation/signed_terms.py` reads signed terms with regular expressions and shares no code with the planner's reading. The judge now also sees spend, limits, terms and rule notes.
- **Why:** version 1's evaluator did not know these terms, so it could not report that the planner had missed them. The new checks fail 29 of the 500 submitted rows. The old judge had passed 18 of those.
- **Limit:** the patterns fit this dataset. The evaluator would not notice a new wording.

### 14. Stop the run when no call can succeed
- **Decision:** a rejected key and a used-up daily quota stop the run and keep the finished work. Other errors fail one request.
- **Why:** version 1 would have tried all 500 requests with an expired key and logged 500 failures.

### 15. A package, a lock file and a container
- **Decision:** a `src/` package with one command, `uv.lock` for exact versions, and a small non-root image that holds only code.
- **Alternative:** keep the folder layout that HackerRank fixed for the upload.
- **Why:** the contest is over. The build context denies everything by default, so a key or the dataset cannot enter the image by accident.

### 16. Peer results are context, never a benchmark
- **Decision:** load how the campaign's peer ads did in other placements, show it only to the explain step, and keep it out of the rows that can be funded.
- **Why:** 19 scored questions name a peer, and version 1 loaded none of their results. The new evaluator exposed this by rejecting a source that one of HackerRank's own worked plans cites.

### 17. Every image of a carousel
- **Decision:** an ad's media field may hold several files, one per line. Each file gets its own notes, and the model sees them in order.
- **Why:** both versions took the whole field for one file name, did not find it and skipped it without a word. Six ads in 20 requests had no creative notes. I noticed because the command line counted 77 files in a folder of 88. A test now compares the two.

### 18. Say what is not measured
- **Decision:** version 2 is published without a live score, and every live result in the README is labelled as version 1.
- **Alternative:** another full run of 500 requests. The contest is over, and the submitted run stays the result of record.
- **Why:** the offline tests prove that correct terms lead to valid plans. They say nothing about how often the model reads the terms correctly.
