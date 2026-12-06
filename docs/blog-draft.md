# Who Watches the Agents? Building Real-Time Behavior Analytics for AI Agents on Google Cloud

*By Vijay Khanna, Customer Engineer, Google Cloud* · DRAFT for review, not yet published
*Design repository: https://github.com/khanna-vijay/overwatch-agent-behavior-analytics-gcp · All data in this post is synthetic.*

---

Your company probably hired a dozen new employees this year without HR noticing. They answer benefits questions, reconcile expenses, write code, and summarize customer accounts. They never sleep, they hold OAuth tokens, and they delegate work to each other. They're AI agents.

Security teams spent the last decade learning that the most dangerous insider is often a legitimate identity doing illegitimate things. User and Entity Behavior Analytics (UEBA) grew out of that lesson: baseline what "normal" looks like for every entity, and flag deviations. Behavior-analytics vendors have started applying the same idea to AI agents, and it's a natural fit. An agent that's been prompt-injected doesn't trip a signature. It makes *normal API calls in an abnormal order*.

In this post I'll walk through **Overwatch**, an open-source reference architecture for agent behavior analytics built entirely on managed Google Cloud services. It monitors a fleet of 12 agents built with the Agent Development Kit (ADK). It detects seven classes of agent attack, explains them in the analyst's own language, and contains the offending agent with graduated, reversible actions after a human approves.

## The four hard problems

Agent behavior analytics breaks down into four engineering problems. Each one maps to a Google Cloud primitive that matured in 2025–26:

| Problem | Primitive |
|---------|-----------|
| *Who can act on behalf of whom?* Agents delegate to sub-agents over A2A, and those sub-agents hold tool grants that reach data. | **Spanner Graph** |
| *What's normal for this agent, right now?* Per-agent baselines, read in milliseconds, at thousands of events per second. | **Bigtable continuous materialized views** |
| *What should this agent's spend look like next hour?* Token usage is seasonal and bursty. | **Bigtable rate CMV (fast trip) + BigQuery `AI.FORECAST` (TimesFM)** |
| *Is this prompt an attack, in any language?* | **Model Armor + Gemini judge, with Cloud Translation LLM where Model Armor is untested** |

## Architecture

```
ADK agents on Agent Runtime ──OTel GenAI spans (IAM-auth)──▶ Cloud Run collector ──▶ Pub/Sub
        │                                                              │
        └── audit + tool-gateway logs                   ┌──────────────────┼──────────────────┐
                                                    ▼                  ▼                  ▼
                                           Cloud Run scorer     BigQuery (history)   GCS (raw spans)
                                        ┌──────┼───────┐        TimesFM, K-means,
                                        ▼      ▼       ▼        vector outliers
                                   Bigtable  Spanner  Translation       │
                                   (CMVs)    Graph    + Gemini judge    └─▶ scores back to Bigtable
                                                │
                                         Findings ─▶ Responder agent (drafts) ─▶ App Engine console (IAP, human approves)
                                                                                   └─▶ containment service (gateway deny / sessions / IAM deny)
```

Agents run on **Agent Runtime** (formerly Agent Engine, part of Gemini Enterprise Agent Platform) with tracing turned on. They emit OpenTelemetry spans that follow the OpenTelemetry GenAI semantic conventions (still in Development status, so pin a version): `gen_ai.operation.name`, `gen_ai.agent.id`, `gen_ai.tool.name`, `gen_ai.usage.input_tokens`. A small Cloud Run collector normalizes those spans into one `AgentEvent` schema and publishes them to Pub/Sub. From there they fan out three ways:
- a BigQuery subscription for history,
- a Cloud Run scorer for online detection,
- GCS for raw archives.

## Detection 1: privilege escalation hiding in a delegation chain

Here's a scenario that no single log line reveals. An employee with clearance level 2 asks the HR Assistant a question. The HR Assistant delegates over A2A to a Payroll sub-agent. Six months ago someone granted the Payroll sub-agent a tool that can read raw salary data, and nobody has used it since. Each hop is authorized on its own; the *path* is the problem.

We model humans, agents, tools, MCP servers and data assets as a Spanner property graph. Then we ask the question directly in GQL:

```sql
GRAPH AgentGraph
MATCH ANY SHORTEST (h:Human)-[:DELEGATES_TO]->{1,4}(b:Agent)
      -[g:GRANTED]->(t:Tool)-[:ACCESSES]->(d:DataAsset)
WHERE d.sensitivity > h.clearance
   OR COALESCE(g.last_used, g.granted_at) < TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL 30 DAY)
RETURN h.human_id, b.agent_id, t.name, d.asset_id, g.last_used IS NULL AS never_used;
```

Spanner Graph matters here for three reasons:
- The graph sits in the same strongly consistent database as our findings and cases, so the scorer can join a path to a finding in one transaction.
- Spanner's vector and full-text search let the same database answer "find findings like this one."
- This design extends Google's public [IAM Access Graph sample](https://github.com/GoogleCloudPlatform/cloud-spanner-samples/tree/main/iam-access-graph) from human identities to agent identities.

## Detection 2: "normal calls, abnormal order"

An indirect prompt injection hidden in a support ticket persuades the Support Bot to call `export_customer_list` and then `send_email`. Both tools are allowed. The *sequence* is what's new for this agent.

We keep a per-agent trigram model of tool calls, scored per session. Tokens are a tool plus an argument class (`send_email:external`), so "email a colleague" and "email the internet" are different words. The interesting part is that **we never wrote a streaming aggregation job.** After scoring, each trigram is written to a Bigtable table, and a **continuous materialized view** keeps per-day counts current (the GROUP BY columns become the view's row key):

```sql
CREATE MATERIALIZED VIEW agent_trigram_daily AS
SELECT CAST(k['agent'] AS STRING) AS agent_id,
       CAST(k['trigram'] AS STRING) AS trigram,
       CAST(k['day'] AS STRING) AS day,
       COUNT(*) AS n
FROM agent_seq
GROUP BY agent_id, trigram, day;
```

The scorer orders a session's calls by span start time, reads 30 days of counts with a short prefix scan, and computes surprisal `−log P(t3 | t1, t2)`. Unseen tools back off to risk-tier trigrams, and young agents borrow counts from their behavioral archetype, so a legitimate new tool doesn't look like an attack. The window score is calibrated against the agent's own percentiles. One subtle rule matters a lot: **score first, write second**, and only write sessions that look benign. Otherwise an attack becomes part of the baseline the moment it happens. A second CMV keeps per-agent, per-minute token and byte rates for fast tripwires. Bigtable CMVs give you incremental, always-current aggregates with millisecond reads and no pipeline to run. That's exactly the shape of a UEBA feature store. I couldn't find a public security example that uses them this way, which is a big part of why this repo exists.

## Detection 3: Denial of Wallet

At 2 a.m. a coding agent gets stuck retrying a failing tool. By 7 a.m. it has made 40,000 model calls. It isn't malicious, but it's expensive, and an attacker can trigger the same thing on purpose.

There are two clocks here. The fast one is a per-minute rate from a Bigtable CMV: tokens per minute above 10× the agent's p99 for three minutes trips within about five minutes. The slow one handles seasonality, because token usage varies enormously by agent, hour and weekday. BigQuery's `AI.FORECAST` runs Google's TimesFM foundation model with no training step:

```sql
SELECT *
FROM AI.FORECAST(
  TABLE overwatch.agent_tokens_hourly,
  data_col => 'tokens', timestamp_col => 'hour', id_cols => ['agent_id'],
  horizon => 24, confidence_level => 0.95, model => 'TimesFM 2.5');
```

Hourly actuals above the upper bound of the 95% prediction interval for two consecutive hours raise a finding, roughly two hours after a slow burn starts. TimesFM 3.0, in Preview, adds multivariate forecasting, so tool-call volume can serve as a covariate for token spend. No per-tenant training is needed, although each series still needs some history of its own.

We use the same approach for data-exfiltration volume with `AI.DETECT_ANOMALIES`. We also use BigQuery ML **K-means** to group agents into behavioral archetypes. When a newly observed agent doesn't fit the archetype its owner declared, that's a signal too.

## Detection 4: attacks don't only arrive in English

Model Armor's prompt-injection and jailbreak detection is tested on nine languages (including English, Japanese, Spanish, Chinese and Korean), and it has a multi-language detection option. Arabic and Hindi are not in that tested set. So rather than assume a gap, we **measure** it:

1. **Baseline:** Model Armor with multi-language detection plus a Gemini judge, both on the original text.
2. **Treatment:** the same, plus the same checks on an English normalization from the **Cloud Translation LLM**, only for languages outside the tested set. A glossary keeps tool names, code tokens and identifiers untranslated, so the payload survives translation.
3. **Experiment:** 2,000 prompts (5 languages × 200 attacks + 200 benign). Arabic and Hindi are the treatment languages; Japanese and Spanish are controls, where we expect no lift and watch for false-positive regressions. Non-English attacks are written by paraphrase and native review, never by the translator under test.

We report recall and false-positive rate per language with 95% confidence intervals and a McNemar test (results in `eval/report.md`; rerun them for your own models). On the response side we translate findings back into the analyst's language, so a SOC in Riyadh or Tokyo reads the narrative in Arabic or Japanese.

## Detections 5–7, briefly

- **Semantic drift:** prompt embeddings plus `VECTOR_SEARCH` in BigQuery. A finance agent whose prompts move from "variance analysis" toward "list executives' home addresses" drifts away from its own history (pattern adapted from Google's [vector-search outlier notebook](https://github.com/GoogleCloudPlatform/generative-ai/blob/main/embeddings/use-cases/outlier-detection/bq-vector-search-outlier-detection-audit-logs.ipynb)).
- **Shadow agents:** a shadow agent doesn't send you telemetry, so look at the resources instead. Principals in Cloud Audit Logs and tool-gateway logs that are neither registered agent identities nor known humans, and that call at machine cadence, are your shadow-AI inventory.
- **Volume exfiltration:** an agent that suddenly writes 50× its usual bytes to a new bucket.

All seven detectors produce normalized scores that are fused with a time-decayed noisy-OR into one risk score per agent, amplified by graph centrality, since a compromised choke-point agent is worse than a leaf. We map coverage to the OWASP Top 10 for Agentic Applications 2026 honestly: four categories covered (goal hijack, tool misuse, identity and privilege abuse, rogue agents), four partially covered (supply chain, memory and context poisoning, inter-agent communication, cascading failures) and two not covered (unexpected code execution, human-agent trust exploitation).

## Closing the loop

Detection without response just produces a nicer dashboard. But an LLM that can quarantine agents is itself a juicy prompt-injection target, so Overwatch splits **advice** from **action**:

- An ADK **Responder agent** with read-only tools drafts an evidence pack (the finding, a GQL blast-radius query, the relevant spans), an **impact preview** (who depends on this agent?) and a recommended action. It stores the pack in GCS. That is all it can do.
- An analyst approves in the App Engine console behind Identity-Aware Proxy. The console mints a signed, single-use, ten-minute approval token bound to the finding, the agent and the exact action.
- A small **deterministic containment service** verifies the token and executes a graduated action: L1 revoke one tool, L2 rate-limit, L3 kill sessions, L4 full quarantine (scale the deployment to zero, IAM deny policy, per-agent Model Armor block).

Tool gateways enforce L1/L2 within about 15 seconds; IAM deny policies are the backstop and can take minutes to propagate. Every action has a 24-hour TTL and a recorded prior state, so restoring an agent is one command. The service only touches resources carrying a specific tag, and high-impact quarantines need two approvers.

This builds directly on Google's [Zero-Trust Agents Part 2](https://github.com/GoogleCloudPlatform/generative-ai/tree/main/agents/adk/zero-trust-agents-2) and [Agent Anomaly Detection](https://github.com/GoogleCloudPlatform/generative-ai/blob/main/agents/agent_engine/tutorial_agent_anomaly_detection.ipynb) samples. Overwatch adds the streaming baselines, the graph, the cross-lingual experiment and graduated containment.

## Lessons learned

1. **Treat agents as entities, not apps.** Once agents become graph nodes with owners, grants and peers, decades of UEBA thinking (peer groups, baselines, blast radius) carry straight over.
2. **Put the graph and the findings in one database.** Joining a delegation path to a finding inside Spanner removes a whole category of sync bugs.
3. **Bigtable CMVs are an underrated feature store.** Incremental SQL aggregates with millisecond reads remove most of the streaming code.
4. **Use two clocks.** A per-minute rate trip catches runaway loops in minutes; TimesFM intervals handle bursty, seasonal spend without hand-tuned limits.
5. **Measure your guardrails in every language your users speak.** Know which languages your filters are tested on, and run a controlled experiment before you add machinery.
6. **LLMs advise, code acts.** Keep the agent that writes the recommendation away from the switch, and make every action small, approved, time-limited and reversible.

## Try it

This repository currently publishes the **design**: architecture, schemas, signature queries, IAM, cost model, evaluation protocol and delivery plan, plus editable figures. The reference implementation described in the design (synthetic data generator, Terraform, services, agents and evaluation harness) is planned. Watch the repository for updates, and open an issue if you build it yourself.

- **Design:** [`solution-design.md`](solution-design.md) (also as DOCX and PDF)
- **Repo:** https://github.com/khanna-vijay/overwatch-agent-behavior-analytics-gcp

---
*Opinions are the author's own. Feature availability and names (including Agent Runtime, TimesFM 3.0 and Spanner graph algorithms) change frequently; check the current Google Cloud documentation before you use them.*
