# Overwatch: Real-Time Behavior Analytics for AI Agents on Google Cloud

![License](https://img.shields.io/badge/license-Apache%202.0-blue) ![Status](https://img.shields.io/badge/status-design%20v1.1%20%2B%20reference%20code-6f42c1) ![Cloud](https://img.shields.io/badge/Google%20Cloud-reference%20architecture-4285F4) ![Data](https://img.shields.io/badge/data-100%25%20synthetic-2ea44f)

> The new insider is not a person. Agent attacks look like *normal calls in an abnormal order*, so Overwatch watches behavior and contains it only with human approval.

<p align="center"><img src="docs/diagrams/F2_solution_architecture.png" width="640" alt="Overwatch solution architecture"></p>

## Why this exists

Enterprises now run fleets of AI agents that hold OAuth tokens, call tools, delegate to sub-agents and read sensitive data on behalf of employees, at machine speed and with non-deterministic behavior. Signature rules struggle when an attack is a sequence of individually legitimate calls. That is a behavioral problem, which is what behavior analytics was built for. Overwatch is an open reference system for applying it to agents, built on Google Cloud managed services.

## What the design does

- **Agent Identity & Delegation Graph** in **Spanner Graph**: humans, agents, sub-agents, tools, MCP servers and data assets. Multi-hop privilege escalation, blast radius and containment impact are single GQL queries.
- **Per-agent and per-session baselines** in **Bigtable**, with continuous materialized views maintaining tool-call trigram counts and per-minute rates.
- **Seven detectors (D1–D7)** in three honest latency tiers (online < 60 s, near-real-time ≤ 5 min, forecast ≈ 2 h): sequence rarity, delegation escalation, Denial of Wallet (rate CMV + TimesFM in BigQuery), semantic drift, cross-lingual prompt injection, shadow agents and volume exfiltration.
- **OWASP Top 10 for Agentic Applications 2026** coverage stated honestly: 4 covered, 4 partial, 2 not covered.
- **Safe closed loop**: an LLM agent only *drafts* the evidence pack. A **deterministic containment service** executes graduated actions (revoke one tool → rate-limit → kill sessions → quarantine) only after a human approves in an IAP-protected **App Engine** console, using a signed, single-use token.

## Targets the POC is designed to prove

- Online detection in < 60 s for sequence and delegation anomalies on a live fleet of 12 ADK agents (plus one shadow agent)
- Measured cross-lingual prompt-injection detection across languages (a controlled experiment, not a claim)
- Tool-gateway deny effective in about 15 s; IAM deny policies as a backstop
- Every containment is human-approved, audited and reversible
- POC cloud budget cap of about $1,000 (target ≈ $650)

## Google Cloud services

| Service | Role in Overwatch |
|---------|-----------------|
| Agent Runtime + ADK | Monitored fleet of 12 agents, responder and SOC agents |
| Cloud Run (services & jobs) | Telemetry collector, stream scorer, detectors, registry sync, containment service |
| Pub/Sub | Agent event bus, findings, resource-side audit stream |
| Bigtable + continuous materialized views | Per-agent/session baselines, trigram counts, rate windows |
| Spanner Enterprise (Graph, GQL) | Agent identity & delegation graph, findings, approvals |
| BigQuery (`AI.FORECAST` TimesFM, `AI.DETECT_ANOMALIES`) | Denial-of-Wallet forecasting, batch detectors, analytics |
| Model Armor | Prompt-injection and sensitive-data screening, per-agent templates |
| Cloud Translation + Gemini | Cross-lingual detection and multilingual narratives |
| App Engine Standard + IAP, Secret Manager | Approval console with signed single-use approval tokens |
| Gemini Enterprise | SOC agent for conversational investigation |

## Key design decisions

1. **LLMs advise, code acts.** No LLM holds IAM or containment tools; a deterministic service executes after human approval.
2. **Graduated, reversible containment**: the smallest action that stops the behavior comes first.
3. **Honest latency tiers and honest OWASP coverage**, stated up front instead of implied.
4. **Ground truth never leaks into detection**: scenario labels exist only for evaluation.
5. **OpenTelemetry GenAI conventions** for agent telemetry (Development status, pinned and versioned).

## Quick start (offline, no Google Cloud project needed)

```bash
uv sync                                          # Python 3.12+, installs pinned deps from uv.lock
make test                                        # 134 offline unit tests (fakes, no cloud)
make -C pocs/overwatch gen-baseline-quick        # 3 days of synthetic fleet telemetry -> data/generated/
make -C pocs/overwatch gen-scenarios-quick       # attack scenarios S1–S7 + hard negatives
make -C pocs/overwatch help                      # every target, including the cloud ones
```

**Deploying to Google Cloud** (`make up seed demo`) creates billable resources (Spanner Enterprise, Bigtable, App Engine, Cloud Run). Copy `.env.example` to `.env`, set `PROJECT_ID`, and read [`docs/code.md`](docs/code.md) first. Names and interfaces are fixed in [`pocs/overwatch/CONTRACTS.md`](pocs/overwatch/CONTRACTS.md).

## Documents

| Document | Format |
|----------|--------|
| **Solution design** (19 sections: context, architecture, components, data model, security, cost, evaluation, risks, plan, demo) | [Markdown](docs/solution-design.md) · [Word (DOCX)](docs/Overwatch_Solution_Design.docx) · [PDF](docs/Overwatch_Solution_Design.pdf) |
| Blog draft: the story in about 10 minutes | [Markdown](docs/blog-draft.md) |
| Verification log: every API fact and syntax check, with official sources | [Markdown](docs/verification-log.md) |
| Shared platform figure (all sibling designs share one platform) | [PNG](docs/diagrams/S1_platform_architecture.png) · [draw.io](docs/diagrams/S1_platform_architecture.drawio) |

## Figures (A4 portrait, editable)

<table><tr><td width="50%" align="center"><img src="docs/diagrams/F3_end_to_end_flow.png" width="100%" alt="End-to-end flow"><br><sub>Figure 3.3 · End-to-end flow</sub></td> <td width="50%" align="center"><img src="docs/diagrams/F4_sequence_closed_loop.png" width="100%" alt="Sequence: detect → approve → graduated containment"><br><sub>Figure 3.4 · Sequence: detect → approve → graduated containment</sub></td></tr></table>

| # | Figure | Source |
|---|--------|--------|
| Figure 3.1 | [Context & value map](docs/diagrams/F1_context_value_map.png) | [`.drawio`](docs/diagrams/F1_context_value_map.drawio) · [`.svg`](docs/diagrams/F1_context_value_map.svg) |
| Figure 3.2 | [Solution architecture (logical)](docs/diagrams/F2_solution_architecture.png) | [`.drawio`](docs/diagrams/F2_solution_architecture.drawio) · [`.svg`](docs/diagrams/F2_solution_architecture.svg) |
| Figure 3.3 | [End-to-end flow](docs/diagrams/F3_end_to_end_flow.png) | [`.drawio`](docs/diagrams/F3_end_to_end_flow.drawio) · [`.svg`](docs/diagrams/F3_end_to_end_flow.svg) |
| Figure 3.4 | [Sequence: detect → approve → graduated containment](docs/diagrams/F4_sequence_closed_loop.png) | [`.drawio`](docs/diagrams/F4_sequence_closed_loop.drawio) · [`.svg`](docs/diagrams/F4_sequence_closed_loop.svg) |
| Figure 3.5 | [Deployment & security architecture](docs/diagrams/F5_deployment_security.png) | [`.drawio`](docs/diagrams/F5_deployment_security.drawio) · [`.svg`](docs/diagrams/F5_deployment_security.svg) |
| Figure 3.6 | [Data model](docs/diagrams/F6_data_model.png) | [`.drawio`](docs/diagrams/F6_data_model.drawio) · [`.svg`](docs/diagrams/F6_data_model.svg) |
| Figure 3.7 | [Approach & delivery plan](docs/diagrams/F7_approach_delivery_plan.png) | [`.drawio`](docs/diagrams/F7_approach_delivery_plan.drawio) · [`.svg`](docs/diagrams/F7_approach_delivery_plan.svg) |
| Figure 3.8 | [Demo storyline](docs/diagrams/F8_demo_storyline.png) | [`.drawio`](docs/diagrams/F8_demo_storyline.drawio) · [`.svg`](docs/diagrams/F8_demo_storyline.svg) |

## Repository layout

```
overwatch-agent-behavior-analytics-gcp/
├── README.md
├── docs/
│   ├── solution-design.md          # master design (Markdown)
│   ├── Overwatch_Solution_Design.docx
│   ├── Overwatch_Solution_Design.pdf
│   ├── blog-draft.md
│   ├── verification-log.md
│   ├── code.md                     # code guide: modules ↔ design sections
│   └── diagrams/                   # F1–F8 + S1 as .drawio / .svg / .png
├── config/
├── datagen/
├── infra/
├── pocs/
├── shared/
├── Makefile  pyproject.toml  .env.example
├── CHANGELOG.md  CITATION.cff  CONTRIBUTING.md  SECURITY.md  CODE_OF_CONDUCT.md
└── LICENSE
```

## Status

**Design complete (v1.1), independently reviewed, plus a full reference implementation.** The code includes the synthetic agent fleet and data generator, collector, stream scorer, detectors D1–D7, the human-approved containment service with signed single-use tokens, the responder and SOC agents, the App Engine console, Terraform for every resource and the evaluation harness. **134 unit tests pass offline.** The Terraform validates and plans cleanly, but the stack has **not yet been deployed end to end**, so expect to fix integration details on first deployment.

## Sibling designs

- **[Waypoint](https://github.com/khanna-vijay/waypoint-siem-migration-copilot-gcp)**: proof-carrying SIEM migration copilot
- **[Constellation](https://github.com/khanna-vijay/constellation-ueba-behavior-graph-gcp)**: real-time behavior graph for UEBA
- **[Pulse](https://github.com/khanna-vijay/pulse-ingest-forecasting-cogs-gcp)**: forecast-driven ingest and COGS intelligence
- **[Polyglot SOC](https://github.com/khanna-vijay/polyglot-soc-multilingual-security-gcp)**: multilingual security operations with a glossary-safe translation router
- **[Foundry](https://github.com/khanna-vijay/foundry-agentic-detection-factory-gcp)**: agentic parser and detection factory with verifiable lineage
- **[Compass](https://github.com/khanna-vijay/compass-customer-success-intelligence-gcp)**: customer-success intelligence with explainable renewal risk

All seven designs share one platform (Figure S.1): Spanner Enterprise, Bigtable, BigQuery, Cloud Storage, Agent Runtime and Gemini Enterprise.

## Verify before you build

This is a **design**, written against Google Cloud documentation as of 2026-12-05. Several capabilities it relies on are new or in **Preview** (they are labelled in the design). Before implementing, re-check each item in the design's *verify before build* appendix and in [`docs/verification-log.md`](docs/verification-log.md), which records every API fact and syntax check with its official source.

## Editing the figures

Every figure is an **A4-portrait draw.io file** (`docs/diagrams/*.drawio`). Open it in [app.diagrams.net](https://app.diagrams.net) or draw.io Desktop, edit it, then re-export SVG and PNG:

```bash
drawio -x -f svg -o docs/diagrams/F2_solution_architecture.svg docs/diagrams/F2_solution_architecture.drawio
drawio -x -f png -s 2 -o docs/diagrams/F2_solution_architecture.png docs/diagrams/F2_solution_architecture.drawio
```

Colour encodes layer: blue = ingest, green = data, yellow = AI/ML, purple = agents, red = experience, grey = security.

## Disclaimer

- This is a personal reference architecture by a Google Cloud Customer Engineer. It is **not an official Google product**, and it is not supported by Google.
- It describes no specific customer and implies no endorsement by, or affiliation with, any third party. All organisations, people, logs and metrics are **synthetic**. KPIs are design targets until they are measured.
- Prices and quotas change; cost figures are planning estimates only.

## Author

**Vijay Khanna**, Customer Engineer & lead architect, Google Cloud.
Questions and corrections are welcome via [issues](../../issues).

## License

[Apache License 2.0](LICENSE). Diagrams and documents are under the same license.
