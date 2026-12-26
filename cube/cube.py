"""Cube configuration."""

from cube import config


@config("context_to_groups")
def context_to_groups(ctx: dict) -> list[str]:
    """Return the groups of the user. Cube reads them from the token."""
    security_context = ctx.get("securityContext") or {}
    return (security_context.get("cubeCloud") or {}).get("groups", [])
