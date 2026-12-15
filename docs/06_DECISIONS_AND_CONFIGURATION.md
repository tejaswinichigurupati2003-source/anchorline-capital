# Decisions, defaults, configuration and external blockers

This document separates user-approved decisions from implementation recommendations. A default is not an organizer ruling or evidence that a service is accessible.

## Confirmed decisions

- New build from the supplied PDF, core quality first.
- Submission deadline changed to 16 December 2026; exact cutoff unknown.
- Trading dates not confirmed.
- Focused liquid US stocks and the four selected event categories.
- Both directions with a separate short validation gate and accepted long-only fallback.
- Accepted risk settings in docs/03_RISK_AND_EXECUTION.md.
- Gemini/OpenRouter keys exist.
- The user will ask Claude Code to implement; the originating assistant prepared the handoff only.

## Recommended defaults to implement and document

| Topic | Recommended default | Qualification |
|---|---|---|
| Architecture | Single codebase, durable relational ledger, supervised workers | Framework/host selected after environment check |
| Order mode | Replay/shadow and submission off until paper access validated | Never silently fall through to live |
| Stock universe | Versioned, diversified list of liquid US stocks with documented price/volume/spread criteria | Select size/thresholds using actual source coverage and event volume; no invented fixed membership |
| Trading sessions | Regular exchange sessions initially | Confirm order-type and data support before any extended-hours expansion |
| Holding count | Entry session is day one; close by third session or pilot end, whichever earlier | Organizer interpretation still pending |
| Completed trade | Closed round trip, not separate buy/sell legs or order fills | Organizer interpretation still pending |
| Trade shortage | Widen screened liquid-stock coverage within selected event categories; retain evidence standards | Cannot guarantee quota; report shortfall |
| Policy precedence | Paper-only and selected fixed risk rules override ordinary condition-change emails | Clarify authorized change boundary |
| Reports | Pre-open report covers previous completed session; add final-session recap | Confirm cutoff, first report and final recap expectations |
| Family allocation | Actual supplied percentages; otherwise clearly labeled demo data | Never assume equal shares as fact |
| Learning | Bounded updates with priors and sample counts; no radical strategy retraining during pilot | Separate factual reliability and trading utility |
| Costs | Track actual provider usage, price basis/date and estimates where necessary | Missing cost data must be labeled, not represented as zero |
| Spending | Explicit cap before unattended paid calls; disable new analysis on exhaustion | Reconciliation/exits independent of model budget |

Exact liquidity, volatility/stop, correlation and funding-buffer parameters are not approved numbers. Choose conservative candidates, document their basis, and validate. Do not optimize them on the final held-out test or mislabel them user requirements.

## External blockers

| Missing information/access | Blocks | Does not block |
|---|---|---|
| Exact submission cutoff/current deadline status | Final time commitment and submission scheduling | Core implementation/testing |
| Confirmed trading dates | Assessed scheduler/holding deadlines | Replay and session-calendar tests |
| Alpaca paper credentials/account | Real paper smoke tests | Broker contract, simulator, risk tests |
| Model keys/credits/quotas | Actual model evaluation/calls | Schemas, fixtures and model-failure tests |
| Data entitlement/history | Actual news route and credible historical evaluation | Evidence contracts and labeled fixtures |
| Short permission/eligibility | Assessed short activation | Long path and short simulator tests |
| Email identity/provider/authentication | Real intake/sending and sender verification | Typed policy rules and report previews |
| Explicit external-send authorization | Actual sending to recipients | Building/reporting previews and delivery tests with controlled endpoints |
| Hosting/domain/persistence | Deployed autonomous/public checks | Local development and deployment files |
| Family allocations/auth identities | Real family allocation view | Labeled demo flow and access-isolation tests |
| Budget cap | Unattended paid usage/provisioning | Unpaid local development and mock tests |

Continue independent work and batch requests for the missing access. Never mark a blocked real integration as passed because its simulator works.

## Configuration inventory

These are suggested environment/configuration names, not a generated runnable .env or verified API contract. Use secret storage for values. Validate types/ranges and show safe configuration status.

Secrets:
- GEMINI_API_KEY, OPENROUTER_API_KEY
- ALPACA_API_KEY_ID, ALPACA_API_SECRET_KEY
- database/auth/session secrets
- email provider credentials or OAuth secrets

Execution and environment:
- APP_ENV; TRADING_MODE (replay/shadow/paper)
- ORDER_SUBMISSION_ENABLED, SHORTS_ENABLED (default false)
- paper broker base URL, validated against an explicit allowlist
- database connection, worker instance identity, polling/backoff and freshness settings
- separate development and assessed account identifiers

Pilot and policy:
- PILOT_START_DATE, PILOT_END_DATE, exchange/calendar identifier
- accepted risk constants; versioned policy ID
- permitted event types, universe snapshot/version
- entry/exit session policy, loss-trigger bases, liquidity and cost parameters
- source-score priors, minimum observations and bounded update settings

Models and budget:
- primary/fallback provider and model ID; prompt/schema version
- model timeout, bounded retries and concurrency
- MAX_MODEL_SPEND and accounting period; provider pricing basis/date
- request/token logging with sensitive content redacted

Email/reporting:
- authorized policy sender: assignment specifies squad_1@pg27.mesaschool.co
- report recipient: assignment specifies the same address
- sender identity/inbox, verification method, report cutoff
- EMAIL_SEND_ENABLED (default false until explicit authorization)
- external-send idempotency/delivery tracking

Views:
- public submission URL, intended evaluator authentication
- head/owner/family roles and server-side allocation mappings
- demo-data label/flag separate from real pilot mode

## Cost and credential handling

The existing model keys do not establish a spending budget. Report capability without printing keys. Keep values in environment/secret storage, masked in errors, and out of model context and browser code.

Do not automatically send secrets to evaluators. The assignment's key-sharing form is a separate private workflow requiring the user's instruction.

## References to verify during implementation

- Alpaca paper environment and limitations: https://docs.alpaca.markets/us/docs/paper-trading
- Orders, fills and exit semantics: https://docs.alpaca.markets/us/docs/orders-at-alpaca
- Short eligibility/margin: https://docs.alpaca.markets/us/docs/margin-and-short-selling
- News feed schema: https://docs.alpaca.markets/us/docs/streaming-real-time-news
- SEC filings APIs: https://www.sec.gov/search-filings/edgar-application-programming-interfaces
- Gemini structured output: https://ai.google.dev/gemini-api/docs/structured-output
- OpenRouter structured output: https://openrouter.ai/docs/guides/features/structured-outputs

These references were consulted during planning. Verify current models, endpoints, entitlements, fees and library versions during implementation. No claim is made that the user's account has every documented feature.
