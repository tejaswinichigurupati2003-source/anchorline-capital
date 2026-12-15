# Anchorline implementation breakdown

Source: https://chatgpt.com/space/page_bac9acd0f0888191a52d1c1345cfe62e

This breakdown turns the [Anchorline core design](https://chatgpt.com/space/page_9f9ac8eff2888191968b0780c1a4aa7b) into an ordered build plan. No implementation or account connection has been performed.

# Outcome and delivery rule

Produce a working paper-only system with checkable event-based decisions, the accepted risk limits, resilient order/exit handling, and required reports and dashboards. Submission is 16 December 2026; exact cutoff and assessed trading dates remain unconfirmed.

Build the long path first. Enable shorts only after a separate release check. Required email/dashboard delivery must continue even if short validation fails. Reserve the final 20–25% of available build time for integration checks, recovery drills, deployment and submission verification; this is a planning allocation, not an effort guarantee.

# Component responsibilities

| Component | Owns | Must not own |
|---|---|---|
| Event ingestion | Raw documents, sources, first-seen times, revisions and deduplication | Trading permission or policy changes |
| Model analysis | Evidence extraction, event classification, hypothesis and abstention | Cash arithmetic, portfolio limits or direct broker orders |
| Risk service | Sizing, available funds, pending reservations, exposure and loss triggers | Invented market facts |
| Execution worker | Intent, broker identifiers, fills, reconciliation and exits | Repeating an uncertain order without checking |
| Learning/evaluation | Outcome attribution, source scores, held-out results and costs | Unbounded strategy changes during the pilot |
| Policy worker | Authenticated, validated, versioned condition changes | Free-form email instructions becoming executable commands |
| Reporting/API | Role-scoped ledger views, summaries and costs | Independent copies of portfolio accounting |

Recommended deployment shape: one application codebase, one durable relational database, and separately supervised workers for ingestion, execution/reconciliation, exits, policy and reports. Keep model calls outside order-state database transactions. Routine framework and hosting selection can be made during implementation after the environment check.

# Dependencies at a glance

Stage 0 → Stage 1 → Stages 2 and 3 → Stage 4 → Stage 7.

Stage 5, short qualification, branches from Stage 4 and can fail closed without blocking Stage 6, required integrations. Evaluation starts in Stage 2 and continues throughout. Stage 6 depends on the ledger and policy contracts established in Stage 1 and integrates with Stage 4 before final release.

# Stage 0 — Confirm capabilities and freeze configuration

Deliver a capability checklist, configuration schema, dependency list and release checklist.

- Check the available runtime/deployment environment and persistent storage.

- Verify model availability, structured-output support, quotas and funded credits for the selected Gemini/OpenRouter routes.

- Verify the paper account endpoint, permission to short, available data entitlements, news content and timestamped history. Credentials stay outside source control and browser bundles.

- Record the accepted risk limits in versioned configuration.

- Separate development/replay and assessed-paper environments so test activity cannot contaminate assessed results.

- Make pilot start/end dates, exchange sessions, allowed events, report cutoff, sender identity and spend cap explicit configuration.

- Record unresolved assessment interpretations rather than silently treating defaults as organizer-approved.

Pass: configuration rejects live broker endpoints, missing required limits and invalid pilot windows. Missing credentials support controlled replay mode, but cannot produce a claim that live paper integration works.

External gating: account/data/model capability checks require the user's actual access during implementation. Missing dates do not block core development; they block scheduling the assessed run.

# Stage 1 — Create the durable ledger and deterministic risk engine

Deliver migrations/data definitions, core services, risk boundary tests, state transitions and an append-only decision/policy audit trail.

Store source documents, event versions, analysis, decisions including rejections, policy versions, order intents, reservations, broker orders/fills, positions, equity snapshots, source scores, API usage and reports.

Enforce the accepted 7.5% long, 3% short, 80% gross, 20% aggregate short and 0.25% planned-risk limits. Implement 1% daily and 3% pilot drawdown triggers as specified in the main brief. Pending orders must consume reservations before another entry can be approved.

Use fixed-precision financial arithmetic. Model-provided numbers are inputs to validate, not authoritative balances. Size by the smallest of the allocation limit, planned-risk allowance, liquidity allowance and available funding/collateral. Missing price, invalid stop distance or unreconciled cash blocks entry.

Recommended state flow: observed → verified → analyzed → rejected or approved/reserved → intent persisted → submitted/unknown → partial/filled/cancelled/rejected → closing → closed → outcome recorded. Keep broker order state and event decision state separate.

Pass: simultaneous entry requests cannot overspend or bypass exposure limits. Daily/pilot trigger boundaries work with realized plus unrealized P&L. Rejected decisions retain reasons. All financial views reconcile to the same ledger.

# Stage 2 — Build evidence extraction and compare models

Deliver an event normalizer, evidence store, structured analysis contract, representative labeled cases and a model comparison report.

Begin with the agreed event categories. Resolve company identity, preserve source passages and first-observation times, group related updates and reject stale/ambiguous events. For earnings, use comparable periods and supported GAAP/non-GAAP figures; unsupported consensus estimates stay unknown.

Define a decision record containing issuer, event type, evidence references, materiality, novelty, direction, remaining thesis, horizon, uncertainty and invalidation/abstention reason. Financial calculations stay in code.

Compare candidate models on the same fixed cases. Keep a held-out subset untouched during selection. Include positive and negative catalysts, revised releases, conflicting figures, duplicated news, wrong-ticker traps and malicious instructions inside source text.

Pass: every candidate approved by the test pipeline has traceable evidence and valid required fields. Unsupported critical claims, wrong issuers and policy bypasses are blocking defects. Report field-level error rates and sample counts; do not call a small sample proof of broad accuracy.

Choose the primary and fallback by measured quality, cost and latency. A second review call is added only if it demonstrates incremental value.

# Stage 3 — Implement execution and exits against a controllable simulator

Deliver a broker adapter contract, deterministic fault simulator, order worker, reconciler, independent exit worker and recovery tests.

Persist intent and cash/exposure reservations before sending. Use a stable client order identifier. After a timeout, query broker state before any retry. Reconcile partial fills and available quantity; distinguish an exit from an entry that accidentally reverses the position.

Persist exchange-session exit deadlines. Count entry day as day one and close by the earlier of the third session or pilot end as a conservative proposed default, pending organizer interpretation. Stop/target exits and deadline exits must share quantity reservations to prevent duplicate closes.

Exercise missed events, duplicate events, unknown submission results, rejected orders, cancellations arriving late, partial fills, restarts and stale prices. During model outages, execution reconciliation and existing-position exits must keep running.

Pass: retries do not duplicate exposure; each fill is applied once; reservations match outstanding commitments; restart reconstructs state; partial-fill and deadline exits cannot silently over-close or reverse a position.

# Stage 4 — Connect real inputs and qualify paper long trading

Deliver real news/filing and broker adapters, account reconciliation, long-side smoke-test evidence and a live shadow decision log.

Verify source access and document timestamps before enabling autonomous analysis. Compare actual account equity, cash, orders and positions against the ledger. Respect the selected market-data coverage and record its limitations.

First observe without placing orders; then run controlled paper checks in the designated development account. Demonstrate entry, partial-fill handling where observable, cancellation, closure and restart recovery. Fault scenarios that cannot be reliably induced at the broker remain covered by Stage 3 and are labeled simulated.

Pass: complete event → evidence → decision → risk → order → fill → exit trace; broker and ledger agree; no live endpoint reachable; model failures block new entries without disabling exits. Do not reset or mix test trades into the assessed account.

# Stage 5 — Qualify shorts independently

Deliver the short adapter path, margin/buy-to-cover checks, directional evaluation and a recorded enabled/disabled decision.

Allow only currently tradable, shortable and easy-to-borrow names within the focused universe. Check eligibility again before submission. Reject unavailable or hard-to-borrow stocks. Confirm assignment acceptance before using shorts in assessment.

Implement short collateral, exposure, P&L and buy-to-cover accounting. Test upward price gaps, margin changes, entry rejection, partial fills, deadline closure and a restart during closing. Use the same exit quantity protections as the long path.

Pass: all short-specific operational checks pass and evidence evaluation supports use of the selected event rules. Long-side success does not substitute for this. No fixed claim of profitable shorts follows from a few examples.

Fallback: keep short execution disabled, preserve short analysis for review, clearly disclose the restriction, and complete required integrations. This fallback was accepted by the user.

# Stage 6 — Complete the required email and dashboard flows

Deliver authenticated policy processing, scheduled reports, role-scoped dashboards and cost visibility using the shared ledger.

Policy email:

- Verify authorized sender through provider-supported authentication and identity checks; a visible From address alone is insufficient.

- Parse allowed fields into a typed change, validate constraints, record effective time and policy version, and apply each message once.

- Give fixed paper-only and risk constraints precedence under the recommended default. Conflicts or ambiguity are logged and do not silently modify policy; organizer permission boundaries remain to be clarified.

- Test forged senders, replayed messages, malformed changes, out-of-order messages and permitted changes while orders are pending.

Reports:

- Pre-open report covers the previous completed session; final recap covers the last pilot session under the proposed default.

- Include buys/sells, linked reasons, open exposure, earlier outcomes, quiet-day reasons, costs and operational problems.

- Deduplicate delivery, retry bounded failures and log delivery status. Replay/synthetic trades are clearly labeled and never counted as assessed trades.

Dashboard:

- Investment head sees full decisions, portfolio, exposure, execution health and costs.

- Owner sees an overall summary.

- Family user sees only its assigned allocation through server-side access control. Demonstration allocations are labeled until actual percentages exist.

Pass: authorized changes affect subsequent decisions under the correct policy version; unauthorized changes fail; reports and views match broker-reconciled ledger totals; a family user cannot fetch another family's data.

# Stage 7 — Final evaluation, autonomous soak and submission

Deliver an evaluation report, fault-test report, autonomous-run log, deployment/runbook, public dashboard link and repository link.

Continue chronological replay and held-out evaluation throughout the build. Compare the event strategy with a simple event rule, market reference and cash, with exposure context and conservative costs. Report drawdown, long/short contribution, trade count, execution quality, abstention and total API/hosting cost.

Use an untouched chronological test with only information available at decision time. Document sources, covered dates, sample counts and missing data. If adequate history is unavailable, explicitly separate demonstrated functional behavior from unproven performance.

Run the deployed workers unattended through available market and scheduled-event boundaries. Test early close/holiday calendars through controlled cases if no such session occurs. A compressed soak is disclosed as such, not represented as a full pilot.

Pass:

- No unresolved duplicate-order, cash, risk, authorization or exit defects.

- Selected models and data routes work in the deployed environment.

- Independent exits and reconciliation survive worker/model failures.

- The short feature is either qualified or visibly disabled.

- External links open with the intended evaluator access; family data remains protected.

- Repository includes setup, configuration, architecture, validation results and operating procedures, with no credentials.

- Monitoring shows liveness, stale inputs, pending exits, reconciliation errors, model spend and report delivery.

- The system can restart without human repair of account state.

No assessment trades or performance results are claimed before they exist.

# Requirements that must not be lost

Twenty completed trades remains an assessment requirement. Proposed counting is twenty closed round trips, pending clarification. Event replay, order attempts, partial fills and opening/closing legs do not inflate that count. Monitor qualifying-event volume; widen within the agreed liquid-stock/event scope if justified. Never lower the evidence bar to manufacture trades, and report any remaining shortfall honestly.

The three-day holding rule, 10% concentration ceiling and sufficient cash remain applicable even with stricter entry limits. Gaps and halts need explicit breach records and recovery actions; software cannot guarantee immediate execution in an untradable market.

# Decisions and prerequisites still external

- Confirm exact submission cutoff and assessed trading dates.

- Confirm short acceptance, completed-trade definition, holding-period counting and last-session closure.

- Confirm allowed policy changes, report cutoff and family allocations.

- Obtain working paper, model, data, email and hosting access through secure configuration during implementation.

- Set API spending cap and verify deployment persistence.

Core scaffolding, replay, risk and simulator work can proceed without these external answers once implementation is explicitly authorized. Unverified access and policy choices gate their respective external behavior.

# Handoff checklist

The implementer should produce a single release record listing each stage as passed, failed, blocked or disabled, with links to evidence. Distinguish tested code paths, simulated failure cases, observed broker behavior and historical performance evidence.

Begin implementation only after the user explicitly requests it. This document is the requested breakdown, not authorization to execute it.
