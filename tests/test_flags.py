"""Tests for deterministic rollout bucketing, user/attribute targeting, SDK, and CLI."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient
from typer.testing import CliRunner

from feature_flag_service.cli import app as cli_app
from feature_flag_service.sdk import FeatureFlagClient
from feature_flag_service.web import create_app


def test_rollout_targeting_and_sdk_caching(tmp_path: Path) -> None:
    db_file = tmp_path / "flags.db"
    app = create_app(db_path=db_file)
    api = TestClient(app)
    assert api.get("/health").json() == {"status": "ok"}

    # 20% rollout with targeted VIP user and attribute rule for plan=pro
    put = api.put(
        "/api/flags",
        json={
            "key": "dark-mode",
            "enabled": True,
            "rollout_percent": 20,
            "allowed_users": ["vip-1"],
            "attribute_filters": {"plan": ["pro"]},
        },
    )
    assert put.status_code == 200

    sdk = FeatureFlagClient(base_url="http://testserver", cache_ttl_sec=10.0, client=api)
    assert sdk.is_enabled("dark-mode", "vip-1") is True
    assert sdk.is_enabled("dark-mode", "normal-99", attributes={"plan": "pro"}) is True

    # Deterministic across 200 simulated users close to ~20% target
    hits = sum(1 for i in range(200) if sdk.is_enabled("dark-mode", f"user-{i}"))
    assert 15 <= hits <= 65

    # Disable kill switch -> immediate evaluation returns False for fresh user
    api.put("/api/flags", json={"key": "dark-mode", "enabled": False, "rollout_percent": 100})
    assert (
        api.post("/api/evaluate", json={"flag_key": "dark-mode", "user_id": "vip-1"}).json()[
            "enabled"
        ]
        is False
    )

    # CLI verification
    runner = CliRunner()
    res = runner.invoke(
        cli_app,
        ["set", "beta-ui", "--rollout", "50", "--users", "alice", "--db", str(db_file)],
    )
    assert res.exit_code == 0, res.output
    ev = runner.invoke(cli_app, ["eval", "beta-ui", "--user-id", "alice", "--db", str(db_file)])
    assert "True" in ev.output
