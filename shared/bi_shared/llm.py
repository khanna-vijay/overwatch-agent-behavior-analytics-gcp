"""Thin Gemini client (google-genai on Agent Platform) with role-based model fallback."""
from __future__ import annotations

import json
from functools import lru_cache

from google import genai
from google.genai import types

from .config import get_settings
from .models import candidates, model_config

_working: dict[str, str] = {}


@lru_cache(maxsize=1)
def client() -> genai.Client:
    s = get_settings()
    return genai.Client(vertexai=True, project=s.project_id, location=model_config().get("location", s.gemini_location))


def _is_not_found(e: Exception) -> bool:
    msg = str(e)
    return "404" in msg or "NOT_FOUND" in msg or "not found" in msg.lower() or "PERMISSION_DENIED" in msg


def generate(prompt: str, role: str = "fast", system: str | None = None, json_schema: dict | None = None,
             temperature: float = 0.2, max_output_tokens: int = 2048) -> str:
    """Generate text; on model-not-available errors, fall back through the role's candidates."""
    cfg = types.GenerateContentConfig(
        temperature=temperature,
        max_output_tokens=max_output_tokens,
        system_instruction=system,
        response_mime_type="application/json" if json_schema else None,
        response_schema=json_schema,
    )
    order = ([_working[role]] if role in _working else []) + [m for m in candidates(role) if m != _working.get(role)]
    last: Exception | None = None
    for model in order:
        try:
            r = client().models.generate_content(model=model, contents=prompt, config=cfg)
            _working[role] = model
            return r.text or ""
        except Exception as e:  # noqa: BLE001
            last = e
            if not _is_not_found(e):
                raise
    raise RuntimeError(f"All models failed for role={role}") from last


def generate_json(prompt: str, schema: dict, role: str = "fast", system: str | None = None) -> dict:
    return json.loads(generate(prompt, role=role, system=system, json_schema=schema))


def model_for(role: str) -> str:
    """The model actually in use for a role (after any fallback), for logging/evidence."""
    return _working.get(role) or candidates(role)[0]


def embed(texts: list[str]) -> list[list[float]]:
    last = None
    for model in candidates("embedding"):
        try:
            r = client().models.embed_content(model=model, contents=texts,
                                              config=types.EmbedContentConfig(output_dimensionality=768))
            return [e.values for e in r.embeddings]
        except Exception as e:  # noqa: BLE001
            last = e
            if not _is_not_found(e):
                raise
    raise RuntimeError("No embedding model available") from last
