# Architecture and data contracts

## Recommended shape

Use one application codebase, one durable relational database and supervised workers. Start with familiar tools supported by the deployment environment. Framework/package/model choices are implementation decisions to verify, not fixed requirements.

Responsibilities:
- Ingestion: retrieve permitted sources and preserve raw evidence and timestamps.
- Analysis: normalize events and generate validated structured hypotheses.
- Risk: calculate size, reserve funds and enforce accepted constraints.
- Execution: submit/reconcile paper orders and account for fills.
- Exit worker: enforce stops, thesis invalidation and session deadlines independently of model availability.
- Policy worker: validate authorized condition changes and version configuration.
- Evaluation/learning: attribute closed outcomes and update bounded source scores.
- Reporting/API/UI: serve role-scoped ledger views and daily reports.

```mermaid
flowchart LR
  A[News and filings] --> B[Event evidence]
  B --> C[Model analysis]
  C --> D[Deterministic risk checks]
  D --> E[Atomic reservation and durable intent]
  E --> F[Paper execution]
  F --> G[Fills and positions]
  G --> H[Independent exits]
  H --> I[Closed outcomes]
  I --> J[Evaluation and bounded learning]
  P[Validated policy versions] --> C
  P --> D
  G --> R[Reports and role-scoped views]
```

News and ordinary email are untrusted content. They cannot change system instructions. Policy messages pass through a separate authenticated, typed validation path.

## Core records

| Record | Required fields/behavior |
|---|---|
| SourceDocument | Stable ID, URL, publisher, published_at, first_seen_at, retrieved_at, content/hash, revisions and retrieval status |
| Event | Stable event ID, issuer/ticker identity, category, source references, event time, evidence status and deduplication relationship |
| Analysis | Event/version, model and prompt versions, supported claims, missing facts, hypothesis, direction, horizon, invalidation and abstention reason |
| Decision | Approve/reject/resize, checks and input snapshot, policy version, trace ID and timestamp |
| Reservation/Intent | Stable intent ID/client order ID, side/open-or-close purpose, quantity, funding/exposure reservation, state and optimistic/transaction guard |
| BrokerOrder/Fill | Broker ID, client ID, raw status, requested/filled quantity, prices, timestamps; unique fill application |
| Position | Signed quantity, average entry, event lineage, realized/unrealized P&L, exit deadline and reconciled state |
| PolicyVersion | Immutable validated settings, source message ID, received/effective times and accepted/rejected change record |
| EquitySnapshot | Broker and internal values, price freshness, gross/net exposure, drawdown bases and discrepancies |
| Outcome/SourceScore | Closed-trade attribution, costs, benchmark context, source/event-type sample count, prior and bounded update |
| Usage/Report | Provider/model usage and cost basis; report period, idempotency/delivery state and linked ledger snapshot |

Use UTC for persisted instants and explicit exchange timezone/session IDs for schedules. Preserve first-seen times when source content is revised. Use fixed-precision decimal money in storage/calculation and decimal strings at serialization boundaries.

## Event and analysis contract

Each approved decision must resolve a real issuer and cite passages supporting its critical claims. Do not let the model create an unrestricted ticker or invented quote.

Recommended analysis fields:
- event_id, event_version, issuer_id, ticker, event_type;
- evidence_refs containing document ID, passage location and supporting quote;
- verified numeric facts with units, period, GAAP/non-GAAP context and source;
- thesis, proposed direction (long/short/abstain), horizon and invalidation;
- materiality, novelty, observed price reaction, uncertainty and missing facts;
- abstention_reason when evidence or opportunity is insufficient;
- model_id, provider, prompt_version and analysis time.

A model confidence score is not a calibrated win probability. The risk engine independently derives quantities, stops and permissible exposure from validated inputs and selected rules.

## Decision and execution boundaries

Analysis cannot call the broker. Risk approval atomically creates a reservation and persisted intent. The sender consumes that intent. On an unknown submission result, reconciliation queries the stable client ID before any retry.

Keep these states distinct:
- Event/decision: observed → verified → analyzed → rejected or approved.
- Order: intent → submitting → unknown/submitted → partial/filled/cancelled/rejected.
- Position: open → closing → closed, with explicit exception/reconciliation states.

Persist external side effects through a durable job/outbox pattern or equivalent. Do not hold database transactions open while awaiting model/provider responses. Use database locks/atomic comparisons to prevent overlapping workers from authorizing the same exposure or applying the same fill twice.

## Suggested internal/API operations

Names below are contracts to implement, not working endpoints:
- ingest document; normalize event; analyze event; evaluate proposal;
- reserve approved intent; submit intent; reconcile account/order;
- evaluate exits; close available position quantity; record outcome;
- validate policy message; apply version once;
- compute portfolio snapshot; generate report; serve scoped dashboard;
- health/liveness, dependency freshness and operational readiness.

Readiness must distinguish a healthy web server from a ready trading worker. Public health responses must not leak secrets or account details.

## Data and source approach

Original company releases and regulator filings anchor verification; an accessible news feed discovers candidates. Verify actual entitlements, licensing/access and timestamped history during setup.

SEC APIs: https://www.sec.gov/search-filings/edgar-application-programming-interfaces
Alpaca news: https://docs.alpaca.markets/us/docs/streaming-real-time-news

For earnings, compare equivalent figures and time periods. Consensus must be separately sourced and available at decision time. Missing consensus stays unknown; use a supported alternative thesis or abstain.

## Model use

Evaluate available Gemini/OpenRouter candidates against identical labeled cases. Choose primary/fallback using evidence accuracy, critical error rate, appropriate abstention, cost and latency. Both must pass the same contract. Version all changes.

Structured-output references:
- https://ai.google.dev/gemini-api/docs/structured-output
- https://openrouter.ai/docs/guides/features/structured-outputs

Schema validation verifies structure, not truth. A second review model is optional only after measuring its benefit. Set a runtime spend limit; if paid analysis stops, exits/reconciliation must continue.

## Dashboards and policy

Server-side authorization scopes family data; hiding UI elements is insufficient. Do not invent equal family shares. Label demonstration allocations.

Authenticate policy sender using provider-supported evidence, not visible From text alone. Validate permitted fields and effective time; deduplicate/reject replayed changes. Keep an audit record and policy version on each subsequent decision.
