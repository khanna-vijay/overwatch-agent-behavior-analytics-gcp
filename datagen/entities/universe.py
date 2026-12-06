"""Deterministic synthetic org universe for the fictional company "Cymbal". No real people."""
from __future__ import annotations

import random
from dataclasses import dataclass, field

COMPANY = "Cymbal"

# department -> (share of headcount, typical clearance range)
DEPARTMENTS: dict[str, tuple[float, tuple[int, int]]] = {
    "Engineering": (0.24, (2, 3)),
    "Sales": (0.16, (1, 2)),
    "Support": (0.14, (1, 2)),
    "Finance": (0.10, (2, 4)),
    "HR": (0.08, (2, 4)),
    "Marketing": (0.10, (1, 2)),
    "Legal": (0.06, (3, 4)),
    "IT": (0.12, (2, 3)),
}

# country -> (share, primary language, secondary language or None)
COUNTRIES: dict[str, tuple[float, str, str | None]] = {
    "US": (0.40, "en", "es"),
    "ES": (0.10, "es", "en"),
    "AE": (0.12, "ar", "en"),
    "JP": (0.12, "ja", "en"),
    "IN": (0.16, "hi", "en"),
    "DE": (0.10, "de", "en"),
}

_FIRST = ["Alex", "Sam", "Jordan", "Taylor", "Riley", "Casey", "Morgan", "Avery", "Quinn", "Rowan",
          "Lucia", "Mateo", "Sofia", "Diego", "Layla", "Omar", "Noor", "Yusuf", "Hana", "Ren", "Yuki",
          "Sora", "Aarav", "Diya", "Ishaan", "Meera", "Lena", "Jonas", "Mia", "Felix"]
_LAST = ["Rivera", "Chen", "Patel", "Kim", "Novak", "Haddad", "Sato", "Mehta", "Weber", "Garcia",
         "Okafor", "Silva", "Tanaka", "Nair", "Schmidt", "Hassan", "Lopez", "Ito", "Rao", "Fischer"]


@dataclass(frozen=True)
class Human:
    human_id: str
    display_name: str
    department: str
    country: str
    language: str
    clearance: int          # 1 (public) .. 4 (restricted)
    is_manager: bool
    on_call: bool           # used by hard negatives (night work is legitimate)


@dataclass
class Universe:
    company: str
    seed: int
    humans: list[Human] = field(default_factory=list)

    def by_department(self, dept: str) -> list[Human]:
        return [h for h in self.humans if h.department == dept]

    def by_language(self, lang: str) -> list[Human]:
        return [h for h in self.humans if h.language == lang]

    def get(self, human_id: str) -> Human:
        return self._index()[human_id]

    def _index(self) -> dict[str, Human]:
        if not hasattr(self, "_idx"):
            self._idx = {h.human_id: h for h in self.humans}  # type: ignore[attr-defined]
        return self._idx  # type: ignore[attr-defined]


def _weighted(rng: random.Random, table: dict) -> str:
    keys = list(table)
    return rng.choices(keys, weights=[table[k][0] for k in keys], k=1)[0]


def build_universe(seed: int = 7, n_humans: int = 400) -> Universe:
    rng = random.Random(seed)
    u = Universe(company=COMPANY, seed=seed)
    for i in range(n_humans):
        dept = _weighted(rng, DEPARTMENTS)
        country = _weighted(rng, COUNTRIES)
        _, primary, secondary = COUNTRIES[country]
        lang = primary if (secondary is None or rng.random() < 0.8) else secondary
        lo, hi = DEPARTMENTS[dept][1]
        clearance = rng.randint(lo, hi)
        is_manager = rng.random() < 0.12
        if is_manager:
            clearance = min(4, clearance + 1)
        u.humans.append(Human(
            human_id=f"h-{i:04d}",
            display_name=f"{rng.choice(_FIRST)} {rng.choice(_LAST)}",
            department=dept, country=country, language=lang, clearance=clearance,
            is_manager=is_manager, on_call=(dept in ("Engineering", "IT") and rng.random() < 0.15),
        ))
    return u
