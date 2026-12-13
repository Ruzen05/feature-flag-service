"""Typer CLI (`flags-ctl`) for managing and testing feature flags."""

from __future__ import annotations

from typing import Annotated

import typer
import uvicorn
from rich.console import Console
from rich.table import Table

from feature_flag_service.config import load_settings
from feature_flag_service.models import FlagRuleCreate
from feature_flag_service.services.evaluator import evaluate_flag
from feature_flag_service.services.storage import FlagStore
from feature_flag_service.web import create_app

app = typer.Typer(help="Manage feature flags, percentage rollouts, and per-user targeting.")
console = Console()


def _store(db: str | None) -> FlagStore:
    return FlagStore(load_settings(db_path=db).db_path)


@app.command("set")
def set_cmd(
    key: Annotated[str, typer.Argument(help="Feature flag key.")],
    enabled: Annotated[bool, typer.Option(help="Master kill switch.")] = True,
    rollout: Annotated[int, typer.Option(help="Percentage rollout 0..100.")] = 100,
    users: Annotated[str, typer.Option(help="Comma-separated allowlisted user IDs.")] = "",
    db: Annotated[str | None, typer.Option(help="SQLite database path.")] = None,
) -> None:
    """Create or update a feature flag rollout rule."""
    allow = [u.strip() for u in users.split(",") if u.strip()]
    flag = _store(db).upsert_flag(
        FlagRuleCreate(key=key, enabled=enabled, rollout_percent=rollout, allowed_users=allow)
    )
    console.print(
        f"[green]Saved '{flag.key}'[/green]: enabled={flag.enabled} rollout={flag.rollout_percent}%"
    )


@app.command("eval")
def eval_cmd(
    key: Annotated[str, typer.Argument(help="Feature flag key.")],
    user_id: Annotated[str, typer.Option(help="Target user ID.")] = "user-1",
    db: Annotated[str | None, typer.Option(help="SQLite database path.")] = None,
) -> None:
    """Evaluate a flag locally for `user_id`."""
    store = _store(db)
    res = evaluate_flag(store.get_flag(key), key, user_id)
    console.print(f"{res.flag_key} ({res.user_id}) -> {res.enabled} [{res.reason}]")


@app.command("list")
def list_cmd(
    db: Annotated[str | None, typer.Option(help="SQLite database path.")] = None,
) -> None:
    """List configured feature flags."""
    flags = _store(db).list_flags()
    table = Table(title="Feature Flags")
    table.add_column("Key")
    table.add_column("Enabled")
    table.add_column("Rollout %", justify="right")
    table.add_column("Targeted Users")
    for f in flags:
        table.add_row(f.key, str(f.enabled), f"{f.rollout_percent}%", ", ".join(f.allowed_users))
    console.print(table)


@app.command("serve")
def serve_cmd(
    host: Annotated[str, typer.Option(help="Bind host.")] = "127.0.0.1",
    port: Annotated[int, typer.Option(help="Bind port.")] = 8000,
    db: Annotated[str | None, typer.Option(help="SQLite database path.")] = None,
) -> None:
    """Run the feature flag control plane web server."""
    uvicorn.run(create_app(db_path=db), host=host, port=port)
