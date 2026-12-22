# Security policy

## Reporting a vulnerability

Please do not open a public issue for a security problem. Open the repository's **Security** tab, choose **Report a vulnerability**, and describe what you found, how to reproduce it and what it affects. I aim to reply within three business days.

## Scope

In scope: the code in `src/`, the Docker files, and the GitHub Actions workflows.

Out of scope: third-party services (Google AI Studio, GitHub), HackerRank's dataset, and free-tier rate limits.

## Supported versions

Only the latest commit on `main` receives fixes.

## Secrets

Keys belong in `.env`, which git and the Docker build both ignore. Only `.env.example`, with empty values, is committed. CI runs gitleaks over the full history on every pull request. If a key is ever committed or pasted into an issue, revoke it at the provider first, then report it.
