"""Model resolution with automatic fallback (e.g. allowlist-only -cyber models -> GA model)."""
from __future__ import annotations

import os
from functools import lru_cache

import yaml

from .config import REPO_ROOT

_CFG = REPO_ROOT / "config" / "models.yaml"


@lru_cache(maxsize=1)
def model_config() -> dict:
    return yaml.safe_load(_CFG.read_text(encoding="utf-8"))


def candidates(role: str) -> list[str]:
    """Ordered model IDs for a role: env override MODEL_<ROLE>, then preferred, then fallbacks."""
    cfg = model_config()["roles"][role]
    out = []
    override = os.environ.get(f"MODEL_{role.upper()}")
    if override:
        out.append(override)
    out.append(cfg["preferred"])
    out += cfg.get("fallbacks", [])
    seen, ordered = set(), []
    for m in out:
        if m not in seen:
            seen.add(m)
            ordered.append(m)
    return ordered


_resolved: dict[str, str] = {}


def resolve(role: str, probe=None) -> str:
    """Return the first model for `role` that the probe accepts (probe(model)->bool). Cached per process."""
    if role in _resolved:
        return _resolved[role]
    cands = candidates(role)
    if probe is None:
        _resolved[role] = cands[0]
        return cands[0]
    for m in cands:
        try:
            if probe(m):
                _resolved[role] = m
                return m
        except Exception:  # noqa: BLE001 - any failure means "try the next model"
            continue
    raise RuntimeError(f"No usable model for role={role}; tried {cands}")
