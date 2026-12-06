"""Cloud Translation helpers: language detection and Translation LLM with optional glossary."""
from __future__ import annotations

from functools import lru_cache

from google.cloud import translate_v3 as translate

from .config import get_settings
from .models import model_config


@lru_cache(maxsize=1)
def _client() -> translate.TranslationServiceClient:
    # Explicit quota project so user ADC works without changing machine-wide gcloud settings.
    return translate.TranslationServiceClient(client_options={"quota_project_id": get_settings().project_id})


def _parent() -> str:
    loc = model_config()["translation"]["location"]
    return f"projects/{get_settings().project_id}/locations/{loc}"


def detect_language(text: str) -> tuple[str, float]:
    r = _client().detect_language(parent=_parent(), content=text, mime_type="text/plain")
    lang = r.languages[0]
    return lang.language_code, lang.confidence


def translate_text(text: str, target: str = "en", source: str | None = None, glossary_id: str | None = None,
                   use_llm: bool = True) -> str:
    cfg = model_config()["translation"]
    req = {"parent": _parent(), "contents": [text], "target_language_code": target, "mime_type": "text/plain"}
    if source:
        req["source_language_code"] = source
    if use_llm:
        req["model"] = f"{_parent()}/models/{cfg['llm_model']}"
    if glossary_id:
        req["glossary_config"] = translate.TranslateTextGlossaryConfig(glossary=f"{_parent()}/glossaries/{glossary_id}")
    r = _client().translate_text(request=req)
    items = r.glossary_translations if glossary_id else r.translations
    return items[0].translated_text
