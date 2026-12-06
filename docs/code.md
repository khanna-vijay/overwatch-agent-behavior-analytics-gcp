# Overwatch code guide

| Path | What it is | Design section |
|------|------------|----------------|
| `pocs/overwatch/CONTRACTS.md` | Resource names, event and finding schemas: the single source of truth for interfaces | §8, §9 |
| `pocs/overwatch/datagen/` | Synthetic agent fleet (Markov sessions, personas, 7 attack scenarios, hard negatives, replay to Pub/Sub) | §9, §14 |
| `pocs/overwatch/overwatch_common/` | Shared detection logic: AgentEvent model, D1 sequence rarity, D5 cross-lingual, fusion, findings | §8.4 |
| `pocs/overwatch/services/` | Cloud Run services and jobs: `collector`, `scorer`, `batch_detectors`, `registry_sync` | §8.2–8.6 |
| `pocs/overwatch/fleet/` | The monitored ADK agents and their tool gateways | §8.1 |
| `pocs/overwatch/responder/` | Responder agent: drafts the evidence pack and recommendation (no IAM tools) | §8.7 |
| `pocs/overwatch/containment/` | Deterministic containment service: graduated actions, signed single-use approval tokens | §8.7, §11 |
| `pocs/overwatch/soc_agent/` | SOC agent for Gemini Enterprise | §8.8 |
| `pocs/overwatch/console/` | App Engine console behind IAP (findings, approvals, scenario injector) | §8.9 |
| `pocs/overwatch/schemas/` | Spanner DDL (AgentGraph), BigQuery SQL, Bigtable CMV definitions, Avro schema | §9 |
| `pocs/overwatch/infra/`, `infra/terraform/` | Terraform for the POC and the shared platform; IAM in `iam.tf` | §7.4, §11 |
| `pocs/overwatch/eval/` | Evaluation harness, frozen thresholds, cross-lingual corpus | §14 |
| `shared/bi_shared/` | Settings, model selection with fallback, Gemini and Translation wrappers, telemetry constants | §7 |
| `datagen/` | Shared synthetic entity universe (people, groups, assets) | §9 |

## Offline

```bash
uv sync
make test                                     # unit tests; integration tests are marked and deselected
make -C pocs/overwatch gen-baseline-quick     # synthetic baseline (Parquet) under data/generated/
make -C pocs/overwatch gen-scenarios-quick    # labelled scenarios for evaluation
make -C pocs/overwatch seed-spanner-dry       # show the graph seed without touching Google Cloud
```

## On Google Cloud

1. `cp .env.example .env` and set `PROJECT_ID` (and optionally model overrides).
2. `make up`: Terraform for the shared platform and the POC, then Spanner DDL, Bigtable CMVs and BigQuery DDL. **Creates billable resources**; App Engine's region cannot be changed later.
3. `make seed`: generate and load synthetic data.
4. `make demo`: build and deploy detection services, agents and the console. Enable IAP with `make -C pocs/overwatch console-iap`.
5. `make destroy` when finished. Bigtable and Spanner bill while they exist.

Detectors never read `scenario_id`; it exists only for evaluation.
