# datagen: shared synthetic entity universe

`entities` builds the fictional **Cymbal** organisation used by all POCs: departments, countries, languages,
humans with clearance levels. Deterministic for a given seed. Every name is synthetic.

```python
from entities import build_universe   # 'datagen/' is on the pytest/uv pythonpath
u = build_universe(seed=7, n_humans=400)
```
POC-specific generators (agents, tools, events, scenarios) live under `pocs/<poc>/datagen/`.
