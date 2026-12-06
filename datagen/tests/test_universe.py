from entities import COUNTRIES, DEPARTMENTS, build_universe


def test_deterministic_and_complete():
    a, b = build_universe(seed=7), build_universe(seed=7)
    assert a.humans == b.humans and len(a.humans) == 400
    assert build_universe(seed=8).humans != a.humans
    assert {h.department for h in a.humans} == set(DEPARTMENTS)
    assert {h.country for h in a.humans} == set(COUNTRIES)
    assert {h.language for h in a.humans} >= {"en", "es", "ar", "ja", "hi", "de"}
    assert all(1 <= h.clearance <= 4 for h in a.humans)
    assert a.get("h-0000").human_id == "h-0000"
