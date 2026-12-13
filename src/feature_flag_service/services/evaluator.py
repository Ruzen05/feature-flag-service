"""Deterministic SHA-256 bucketed percentage rollout and targeting rule evaluator."""

from __future__ import annotations

import hashlib

from feature_flag_service.models import EvalResponse, FlagDefinition


def user_bucket(flag_key: str, user_id: str) -> int:
    """Hash `(flag_key, user_id)` deterministically into `0..99`."""
    digest = hashlib.sha256(f"{flag_key}:{user_id}".encode()).digest()
    return int.from_bytes(digest[:4], "big") % 100


def evaluate_flag(
    flag: FlagDefinition | None,
    flag_key: str,
    user_id: str,
    attributes: dict[str, str] | None = None,
) -> EvalResponse:
    """Evaluate flag enablement: kill switch -> user allowlist -> attributes -> rollout %."""
    if flag is None:
        return EvalResponse(
            flag_key=flag_key, user_id=user_id, enabled=False, reason="flag_not_found"
        )
    if not flag.enabled:
        return EvalResponse(
            flag_key=flag_key, user_id=user_id, enabled=False, reason="kill_switch_off"
        )
    if user_id in flag.allowed_users:
        return EvalResponse(
            flag_key=flag_key, user_id=user_id, enabled=True, reason="user_targeted"
        )

    attrs = attributes or {}
    for attr_name, accepted_values in flag.attribute_filters.items():
        if attr_name in attrs and attrs[attr_name] in accepted_values:
            return EvalResponse(
                flag_key=flag_key,
                user_id=user_id,
                enabled=True,
                reason=f"attribute_match:{attr_name}",
            )

    bucket = user_bucket(flag_key, user_id)
    if bucket < flag.rollout_percent:
        return EvalResponse(
            flag_key=flag_key,
            user_id=user_id,
            enabled=True,
            reason=f"rollout_bucket_{bucket}<{flag.rollout_percent}",
        )
    return EvalResponse(
        flag_key=flag_key,
        user_id=user_id,
        enabled=False,
        reason=f"rollout_excluded_{bucket}>={flag.rollout_percent}",
    )
