from bi_shared import models


def test_cyber_falls_back_to_flash():
    c = models.candidates("cyber")
    assert c[0] == "gemini-3.8-flash-cyber" and "gemini-3.8-flash" in c


def test_resolve_uses_probe_and_caches(monkeypatch):
    models._resolved.clear()
    picked = models.resolve("cyber", probe=lambda m: not m.endswith("-cyber"))
    assert picked == "gemini-3.8-flash"
    assert models.resolve("cyber") == "gemini-3.8-flash"


def test_env_override(monkeypatch):
    monkeypatch.setenv("MODEL_FAST", "my-model")
    assert models.candidates("fast")[0] == "my-model"
