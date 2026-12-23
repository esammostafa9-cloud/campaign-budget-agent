# Contributing

Issues and small, focused pull requests are welcome. Everyone who takes part follows the [code of conduct](.github/CODE_OF_CONDUCT.md). The files in `reports/v1.0.0/` are the submitted contest reports and do not change.

## Set up

1. Install [uv](https://docs.astral.sh/uv/).
2. Get the code and the dataset with the first three lines of the [demo command](README.md#demo). Tests that need it are skipped when it is missing.
3. Run `uv sync`.

## Before you open a pull request

```bash
uv run ruff check src tests
uv run ruff format --check src tests
uv run mypy
uv run pytest
```

Or run all four in a container: `docker compose run --rm test`.

- Open an issue first for anything larger than a small fix.
- One change per pull request. Say what changed and how you tested it.
- Add or update tests for the behaviour you change. Tests never call a real model; use `FakeClient` in `tests/conftest.py`.
- Never commit `.env`, a key, or HackerRank's dataset.
