# Feature Flag Service & Python SDK

[![CI](https://github.com/Ruzen05/feature-flag-service/actions/workflows/ci.yml/badge.svg)](https://github.com/Ruzen05/feature-flag-service/actions/workflows/ci.yml)

A lightweight feature-flagging platform with a **FastAPI control plane**, SQLite flag persistence, deterministic SHA-256 **percentage rollouts**, **per-user & attribute targeting**, and a caching **`FeatureFlagClient` Python SDK** with safe offline fallbacks.

## Architecture

```mermaid
flowchart LR
    SDK[Python SDK FeatureFlagClient] -->|POST /api/evaluate + TTL Cache| API[FastAPI Control Plane]
    API --> Store[SQLite FlagStore]
    API --> Eval[Rule Evaluator: Kill Switch -> User -> Attributes -> Rollout %]
```

## Quickstart

```bash
uv sync --dev
uv run flags-ctl set new-checkout --rollout 25 --users "beta_alice,qa_bob"
uv run flags-ctl eval new-checkout --user-id beta_alice
```

## Development

```bash
uv run ruff check .
uv run ruff format --check .
uv run pytest -v
```

## License

MIT
