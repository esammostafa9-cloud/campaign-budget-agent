# Security policy

## Reporting a vulnerability

Please do not open a public issue for a security problem. Open the repository's **Security** tab, choose **Report a vulnerability**, and describe what you found, how to reproduce it and what it affects. I aim to reply within three business days.

## Scope

In scope: the code in `src/`, the Docker files, and the GitHub Actions workflows.

Out of scope: third-party services (Google AI Studio, GitHub), HackerRank's dataset, and free-tier rate limits.

## Supported versions

Only the latest commit on `main` receives fixes.

## How the project protects itself

- **Keys** belong in `.env`, which git and the Docker build both ignore. Only `.env.example`, without any key, is committed. Error messages are scrubbed of anything that looks like a key.
- **Data** is opened read-only, and media paths cannot leave the dataset folder.
- **Prompt injection:** client questions and ad copy are treated as data. Even if a model followed an instruction hidden in them, Python would still refuse a plan that breaks a rule.
- **The container** runs as a normal user with a read-only filesystem and no extra privileges.
- **CI** scans the full git history for secrets, the code for unsafe patterns, and the dependencies for known vulnerabilities. Every action is pinned to a commit.

If a key is ever committed or pasted into an issue, revoke it at the provider first, then report it.
