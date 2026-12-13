"""FastAPI feature flag control plane, evaluation endpoint, and dashboard."""

from __future__ import annotations

import html
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import HTMLResponse

from feature_flag_service.config import load_settings
from feature_flag_service.models import EvalRequest, EvalResponse, FlagDefinition, FlagRuleCreate
from feature_flag_service.services.evaluator import evaluate_flag
from feature_flag_service.services.storage import FlagStore


def create_app(db_path: Path | str | None = None) -> FastAPI:
    """Create the FastAPI feature-flag control plane app."""
    store = FlagStore(load_settings(db_path=db_path).db_path)
    app = FastAPI(title="Feature Flag Service", version="0.1.0")
    app.state.store = store

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.put("/api/flags", response_model=FlagDefinition)
    def api_upsert_flag(payload: FlagRuleCreate) -> FlagDefinition:
        return store.upsert_flag(payload)

    @app.get("/api/flags", response_model=list[FlagDefinition])
    def api_list_flags() -> list[FlagDefinition]:
        return store.list_flags()

    @app.post("/api/evaluate", response_model=EvalResponse)
    def api_evaluate(payload: EvalRequest) -> EvalResponse:
        flag = store.get_flag(payload.flag_key)
        return evaluate_flag(flag, payload.flag_key, payload.user_id, payload.attributes)

    @app.get("/", response_class=HTMLResponse)
    def dashboard() -> str:
        flags = store.list_flags()
        rows = "".join(
            f"<tr><td><code>{html.escape(f.key)}</code></td>"
            f"<td>{'ON' if f.enabled else 'OFF'}</td>"
            f"<td>{f.rollout_percent}%</td>"
            f"<td>{html.escape(', '.join(f.allowed_users) or '-')}</td></tr>"
            for f in flags
        )
        return (
            "<!doctype html><html><head><meta charset='utf-8'>"
            "<title>Feature Flag Control Plane</title></head><body>"
            "<h1>Feature Flags</h1>"
            "<table border='1' cellpadding='6'><tr><th>Key</th><th>State</th>"
            f"<th>Rollout</th><th>Targeted Users</th></tr>{rows}</table>"
            "</body></html>"
        )

    return app
