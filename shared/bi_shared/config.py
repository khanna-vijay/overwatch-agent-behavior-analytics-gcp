"""Environment-driven settings. Reads .env at the repo root if present; real env vars win."""
from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]


def _load_dotenv(path: Path) -> None:
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"'))


@dataclass(frozen=True)
class Settings:
    project_id: str
    region: str
    bq_location: str
    gemini_location: str
    spanner_instance: str
    bigtable_instance: str

    @property
    def bucket(self) -> str:  # per-POC buckets are f"{project_id}-{poc}"
        return f"{self.project_id}-overwatch"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    _load_dotenv(REPO_ROOT / ".env")
    return Settings(
        project_id=os.environ.get("PROJECT_ID", ""),
        region=os.environ.get("REGION", "us-central1"),
        bq_location=os.environ.get("BQ_LOCATION", "US"),
        gemini_location=os.environ.get("GEMINI_LOCATION", "global"),
        spanner_instance=os.environ.get("SPANNER_INSTANCE", "bi-spanner"),
        bigtable_instance=os.environ.get("BIGTABLE_INSTANCE", "bi-bigtable"),
    )


class _Lazy:
    def __getattr__(self, name):
        return getattr(get_settings(), name)


settings = _Lazy()
