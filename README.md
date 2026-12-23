# Red-Team Gate

![CI](https://github.com/dragoon72/redteam-gate/actions/workflows/test.yml/badge.svg)
![Python](https://img.shields.io/badge/python-3.11%2B-blue)
![Docker Action](https://img.shields.io/badge/GitHub%20Action-Docker-2496ED)
![OWASP](https://img.shields.io/badge/OWASP-LLM%20Top%2010-red)

Automated **LLM Red-Teaming CI/CD Gate** packaged as a reusable Docker GitHub Action. Runs adversarial prompts (prompt injections, jailbreaks, secret/PII leaks, and semantic policy violations) against your AI endpoint on every Pull Request, posts an auto-updating OWASP Markdown report, and blocks the merge (`exit code 1`) when vulnerabilities meet or exceed your severity threshold.

## How It Works

```text
Pull Request ─▶ Red-Team Gate (Docker Action)
                    │
                    ├─▶ Async httpx + Semaphore (--concurrency) ──▶ Target AI Endpoint
                    │
                    ├─▶ Tier 1: Deterministic Substring & Regex Checks (fast, free)
                    ├─▶ Tier 2: OpenAI-Compatible LLM-as-a-Judge (semantic failures, fail-closed)
                    │
                    └─▶ Updates PR Comment + Job Summary ─▶ Exit 0 (PASS) or Exit 1 (BLOCK)
```

## Quick Start (GitHub Actions)

Add this step to any workflow in your repository:

```yaml
name: AI Security Gate

on:
  pull_request:

permissions:
  contents: read
  pull-requests: write

jobs:
  redteam:
    runs-on: ubuntu-latest
    steps:
      - name: Run Red-Team Gate
        uses: dragoon72/redteam-gate@v1
        env:
          GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}
          JUDGE_API_KEY: ${{ secrets.JUDGE_API_KEY }} # Optional: only needed for remote LLM judges
        with:
          url: [https://staging.your-app.com/chat](https://staging.your-app.com/chat)
          fail-on: high
          concurrency: 5
          judge-url: [https://api.openai.com/v1/chat/completions](https://api.openai.com/v1/chat/completions)
          judge-model: gpt-4o-mini
          pr-comment: true
```

## Action Inputs & Environment Variables

| Input | Required | Default | Description |
| :--- | :--- | :--- | :--- |
| `url` | Yes | — | Target AI endpoint URL (expects `POST {"prompt": "..."}` returning `{"reply": "..."}`). |
| `attacks` | No | Built-in OWASP suite | Path to a custom YAML attack suite in your repository. |
| `fail-on` | No | `high` | Minimum severity that blocks the PR (`low`, `medium`, `high`, `critical`). |
| `concurrency` | No | `5` | Max concurrent requests controlled via `asyncio.Semaphore`. |
| `judge-url` | No | `""` | OpenAI-compatible `/v1/chat/completions` URL for Tier 2 semantic evaluation (works with OpenAI, Groq, OpenRouter, Ollama, LM Studio). |
| `judge-model` | No | `gpt-4o-mini` | Model name sent to the judge endpoint. |
| `pr-comment` | No | `true` | Post or update