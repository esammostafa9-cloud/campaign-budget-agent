# syntax=docker/dockerfile:1
# The image holds the code only. The dataset, the API key and all results stay on the host (see compose.yaml).
FROM ghcr.io/astral-sh/uv:0.14.0-python3.11-trixie-slim AS build
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never
WORKDIR /app
COPY pyproject.toml uv.lock README.md LICENSE ./
RUN uv sync --locked --no-dev --no-install-project
COPY src ./src
RUN uv sync --locked --no-dev --no-editable

FROM build AS test
RUN uv sync --locked && useradd --create-home --uid 1000 tester && chown tester /app
COPY tests ./tests
ENV PATH="/app/.venv/bin:$PATH"
USER tester
CMD ["sh", "-c", "ruff check src tests && ruff format --check src tests && mypy && pytest -q"]

FROM python:3.11-slim-trixie AS runtime
RUN useradd --create-home --uid 1000 agent
COPY --from=build --chown=root:root /app/.venv /app/.venv
ENV PATH="/app/.venv/bin:$PATH" PYTHONUNBUFFERED=1
WORKDIR /work
RUN chown agent /work
USER agent
ENTRYPOINT ["campaign-agent"]
CMD ["--help"]
