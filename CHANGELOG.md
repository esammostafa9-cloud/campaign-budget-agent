# Changelog

All notable changes to this project are documented here.
Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/). Versions: [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added
- A code of conduct and a pull request template.

## [2.1.2] - 2026-12-23

### Fixed
- On Linux, a user whose id is not 1000 got a traceback when a command could not write to `results/`. The message now says how to run the container as yourself, and CI tests that command.

### Changed
- The banner and README say that the figures are synthetic and come from the challenge.
- The documents state when the model, and not Python, sets the funding order.

## [2.1.1] - 2026-12-23

### Changed
- The README is half as long. Security details are in the security policy, and known limits are in the architecture document.
- A new banner shows a decision, and the recording starts on its result.

## [2.1.0] - 2026-12-23

### Added
- `campaign-agent show <case>`: the evidence, limits and budget split for one request, without a model or a key.
- A terminal recording and an overview table in the README.

### Changed
- The README has a centred header, a start command near the top and a diagram that is readable at page width.

## [2.0.0] - 2026-12-23

The first version in this repository: a rebuild after studying the submitted run. Checked offline on all 500 requests; not run against the live models.

### Added
- Three-step planning: the model reads the terms, Python allocates, then the model explains the final amounts.
- Shared caps, signed values per outcome, one-booking terms and creative exclusions, each accepted only with a quote found in the source.
- Projected results for whole bookings, ranking per dollar, and a check for figures and ids that are not in the evidence.
- An evaluator that reads signed terms on its own, and a judge that sees spend, limits, terms and rule notes.
- Results of peer ads as labelled context when a client asks about a rival.
- The `campaign-agent` command line, a Docker image, type checks, linting and a coverage floor in CI.
- 189 tests, up from 103, covering every one of the 500 requests without a model.

### Changed
- The code is a package in `src/campaign_agent/`, with exact versions in `uv.lock`.
- A rejected API key stops the run instead of failing every request.

### Fixed
- Carousel ads: every image is now described. Version 1 skipped them silently (six ads, seen by 20 requests).

## [1.0.0] - 2026-12-13

Submitted to HackerRank Orchestrate (December 2026), "Are the Campaigns Working?". This repository starts with version 2; the reports of version 1 are in [reports/v1.0.0](reports/v1.0.0).

### Added
- Budget agent: read-only SQLite tools with a cutoff date, a Python evidence table, one Gemma 4 31B planning decision per request, cached Gemini Flash creative notes, and a Python verifier with one repair round.
- A full run over 500 requests. Every row passed that version's rule checks.
- Evaluator: rule checks plus an independent Gemini Flash-Lite judge (463 PASS, 11 PARTIAL, 26 FAIL) and a usage report (633 calls, 2.35M tokens, $0 on the free tier).

[2.1.2]: https://github.com/esammostafa9-cloud/campaign-budget-agent/releases/tag/v2.1.2
[2.1.1]: https://github.com/esammostafa9-cloud/campaign-budget-agent/releases/tag/v2.1.1
[2.1.0]: https://github.com/esammostafa9-cloud/campaign-budget-agent/releases/tag/v2.1.0
[2.0.0]: https://github.com/esammostafa9-cloud/campaign-budget-agent/releases/tag/v2.0.0
[1.0.0]: reports/v1.0.0
