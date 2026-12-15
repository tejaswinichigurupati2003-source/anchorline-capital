# Ordered implementation tasks

This is a build backlog, not evidence that work has been performed. The implementation agent maintains IMPLEMENTATION_STATUS.md with task ID, state (not started/in progress/passed/blocked/disabled), validation evidence and next action.

## Dependency order

0 → 1 → (2 and 3) → 4 → final release.
Short qualification (5) branches from 4. Required integrations (6) must continue if shorts fail.
Evaluation begins in 2 and continues throughout. Planning for deployment begins in 0; external deployment verification is part of 7.

Reserve the final 20–25% of actual available time for full-path checks, recovery, deployment and links. Do not treat this as a duration guarantee. Re-evaluate the deadline against the actual current date and cutoff.

## 0. Capability check and project decisions

- [ ] T00 Inspect existing files, installed runtime and hosting/deployment options.
- [ ] T01 Choose a compatible stack and durable storage; record the reason and setup.
- [ ] T02 Define paper/replay/shadow/development/assessment modes with dangerous defaults off.
- [ ] T03 Define validated configuration and secret handling; reject live broker endpoints.
- [ ] T04 Verify provider models, quotas, funds and structured outputs when credentials exist.
- [ ] T05 Verify paper account, short eligibility, data coverage, timestamped history and email/hosting access.
- [ ] T06 Record external blockers and proposed defaults without stalling independent core work.

Deliver: capability matrix, architecture decision, configuration guide and implementation status.
Pass: meaningful replay mode works without secrets; unverified modes cannot pretend to be live paper trading.

## 1. Durable ledger and deterministic risk

- [ ] T10 Implement schema/migrations and immutable identifiers for all records in architecture.
- [ ] T11 Implement fresh account/quote snapshots and explicit reconciliation discrepancies.
- [ ] T12 Implement accepted sizing, per-stock, gross/short and planned-risk checks.
- [ ] T13 Implement atomic funding/exposure/closing reservations and uniqueness constraints.
- [ ] T14 Persist session equity bases, pilot high-water mark and daily/pilot stop flags.
- [ ] T15 Add risk boundary, restart and concurrent-request tests.
- [ ] T16 Record approved, resized and rejected decisions with checks and policy version.

Deliver: core ledger, risk service and test evidence.
Pass: cash/exposure cannot be oversubscribed through concurrent or duplicated requests; trigger state survives restart.

## 2. Evidence and model evaluation

- [ ] T20 Define source adapters and event/analysis schemas.
- [ ] T21 Preserve raw passages, publication/first-seen/revision times and issuer mapping.
- [ ] T22 Deduplicate syndicated/related events; detect stale or unresolved evidence.
- [ ] T23 Add Gemini/OpenRouter adapter(s), structured output validation, bounded retries and spend accounting.
- [ ] T24 Build labeled cases covering each agreed event category and edge cases.
- [ ] T25 Compare candidate models on identical cases; freeze a held-out subset.
- [ ] T26 Select/version primary and validated fallback; test model outage behavior.
- [ ] T27 Implement uncertainty/abstention and code verification of critical facts.

Deliver: evidence pipeline, comparison report and traceable decisions.
Pass: wrong issuer, unsupported critical facts and instructions inside source text cannot approve a test trade. Report measured error rates and sample counts.

## 3. Execution simulator, order lifecycle and independent exits

- [ ] T30 Implement broker contract with a fault-controllable simulator.
- [ ] T31 Persist intent/reservations before send; stable client order IDs.
- [ ] T32 Handle acknowledgment, unknown send, partial fills, cancellation and rejection.
- [ ] T33 Implement account/order reconciliation and exactly-once fill application.
- [ ] T34 Implement exit/deadline scheduling with exchange sessions and startup catch-up.
- [ ] T35 Coordinate protective and deadline exits to prevent over-closing/reversal.
- [ ] T36 Exercise timeout/restart races, stale data and duplicated events.

Deliver: simulator, execution/reconciliation/exit workers and recovery evidence.
Pass: all critical execution acceptance scenarios in docs/05_ACCEPTANCE_TESTS.md pass.

## 4. Real data and paper-long qualification

- [ ] T40 Add real source/data adapters with explicit coverage/freshness.
- [ ] T41 Add Alpaca paper adapter and strict endpoint/account-mode checks.
- [ ] T42 Start with shadow decisions, then reconcile actual account state.
- [ ] T43 Run controlled development-account entry/cancel/close checks.
- [ ] T44 Verify deployed runtime, persistent state and worker supervision.
- [ ] T45 Distinguish observed broker behavior from simulated fault scenarios.

Deliver: paper smoke-test evidence and complete event-to-exit audit trail.
Pass: broker and ledger reconcile; all entry/exit/risk dependencies operate in deployed environment.

## 5. Restricted short qualification

- [ ] T50 Implement current shortable/easy-to-borrow checks.
- [ ] T51 Implement collateral, restricted proceeds, short P&L and cover accounting.
- [ ] T52 Test rejection, partial entry/cover, upward shock, restart and deadlines.
- [ ] T53 Evaluate short hypotheses separately from long results.
- [ ] T54 Record assignment/account permission and gate decision.
- [ ] T55 Enable only if all prerequisites pass; otherwise explicitly disable and document.

Deliver: short validation evidence and enabled/disabled manifest.
Pass: full short acceptance gate; long success alone is insufficient.
Fallback: validated long-only delivery is permitted. Continue stage 6.

## 6. Required email, reports and dashboards

- [ ] T60 Integrate authenticated policy intake and typed permitted changes.
- [ ] T61 Deduplicate/reject replayed, forged, conflicting or ambiguous messages.
- [ ] T62 Version and apply permitted changes to subsequent decisions exactly once.
- [ ] T63 Implement pre-open/quiet-day/final reports, delivery logs and bounded retry.
- [ ] T64 Require explicit authorization before actual external sending.
- [ ] T65 Implement investment-head, owner and family views over the same ledger.
- [ ] T66 Enforce family allocation access server-side; label demo allocations.
- [ ] T67 Include model/provider/hosting cost basis and operational health.
- [ ] T68 Test email-to-policy-to-decision and fills-to-report/dashboard totals.

Deliver: working required integrations and authorization/delivery evidence.
Pass: policy and role isolation tests pass; external reports and dashboard reconcile.

## 7. Evaluation, autonomous soak and submission

- [ ] T70 Run untouched chronological evaluation where timestamped history permits.
- [ ] T71 Include spreads/slippage/costs and benchmark/exposure context.
- [ ] T72 Record actual sample sizes, missing history and long/short contribution.
- [ ] T73 Implement bounded source/event-type learning with priors and sample counts.
- [ ] T74 Run deployed autonomous checks and failure drills; disclose soak duration.
- [ ] T75 Verify calendar/holiday/early-close behavior with controlled cases.
- [ ] T76 Verify public links, evaluator access, repository instructions and no secrets.
- [ ] T77 Complete release manifest, known gaps and operating/recovery runbook.
- [ ] T78 Confirm assessment window/account and disable replay contamination before pilot.

Deliver: release manifest, evaluation, test report, live link and repository.
Pass: mandatory gates below are satisfied; blocked/disabled features are disclosed.

## Mandatory gates

- No unresolved duplicate-order, funding, risk, exit, authorization or family-data isolation defect.
- No unsupported critical evidence in approved test decisions.
- Real integration status represented honestly.
- Reconciliation and existing exits survive model outages and worker restarts.
- Shorts qualified or disabled.
- Reports/dashboard totals agree with reconciled broker state.
- Submission links open with intended access.
- Historical performance claims supported by actual data and methodology.

## If time becomes tight

Keep the complete reliable path, risk/exit/recovery checks and required integrations.
Disable unqualified shorts; defer additional strategies, extra model-review calls, expanded coverage and UI polish.
Do not skip critical tests, fabricate backtests or count synthetic trades to make the deadline.

Missing credentials/dates can block external stages while core/simulator tasks continue. The exact assessed trade quota interpretation and performance evidence limitations must remain in the release record.
