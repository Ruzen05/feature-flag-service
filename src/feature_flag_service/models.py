"""Domain schemas for feature flags, targeting rules, and evaluations."""

from __future__ import annotations

from pydantic import BaseModel, Field


class FlagRuleCreate(BaseModel):
    """Create or update a feature flag rollout definition."""

    key: str = Field(min_length=2, max_length=80, pattern="^[a-zA-Z0-9_.-]+$")
    description: str = Field(default="", max_length=250)
    enabled: bool = True
    rollout_percent: int = Field(default=0, ge=0, le=100)
    allowed_users: list[str] = Field(default_factory=list)
    attribute_filters: dict[str, list[str]] = Field(default_factory=dict)


class FlagDefinition(FlagRuleCreate):
    """Stored feature flag rule."""

    updated_at: str


class EvalRequest(BaseModel):
    """Evaluation context sent by SDKs or clients."""

    flag_key: str
    user_id: str
    attributes: dict[str, str] = Field(default_factory=dict)


class EvalResponse(BaseModel):
    """Deterministic feature evaluation outcome with matching reason."""

    flag_key: str
    user_id: str
    enabled: bool
    reason: str
