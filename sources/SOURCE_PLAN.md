# Strengthen the Anchorline trading build

Source: https://chatgpt.com/space/page_9f9ac8eff2888191968b0780c1a4aa7b

Build a dependable, evidence-driven paper-trading system for Anchorline Capital. The first priority is a strong core with measurable decision quality, controlled risk, reliable autonomous operation and checkable results. Integrations follow core validation and remain part of the required submission.

# Agreed scope and constraints

- Start from the supplied two-page requirements document; no existing code, model or deployment exists.

- Submit on 16 December 2026. The exact cutoff is unconfirmed. The assessed trading dates are not confirmed, so the pilot window must be configurable.

- Use a $100,000 paper portfolio only. Focus on liquid US stocks and verifiable earnings, guidance changes, confirmed corporate transactions and material regulatory decisions.

- Support long and short decisions. Enable short execution only after separate validation. If it is incomplete by submission, deliver the validated long side with shorts disabled and disclose that limitation.

- The user has Gemini and OpenRouter API keys. Quotas, funded credits, spend limits, news history access and hosting are not yet verified.

- Retain the assignment requirements: event-based entries, exits within three trading days, no stock above 10% of the portfolio, sufficient cash, twenty completed trades, explanations linked to news, source learning, autonomous policy changes by authorized email, daily reports, and role-specific dashboards.

- Submission requires a working public system link and repository. Required integrations must be tested before final delivery.

# Accepted initial risk policy

The user accepted the previously proposed limits as the starting policy for paper testing. These are not optimized settings or guaranteed loss bounds.

| Control | Starting policy |
|---|---|
| Single long at entry | At most 7.5% of current equity, including pending exposure. |
| Single short at entry | At most 3% of current equity, including pending exposure. |
| Total exposure | At most 80% gross exposure, including at most 20% aggregate short exposure. |
| Planned loss per trade | At most 0.25% of current equity based on entry-to-stop distance and a conservative cost allowance. Allocation caps also apply. |
| Daily loss trigger | At 1% below session-start equity, including realized and unrealized P&L: cancel pending entries and stop opening new positions for the session. Existing positions remain subject to their exit rules. |
| Pilot drawdown trigger | At 3% below pilot equity high-water mark: cancel pending entries, stop new entries for the remaining pilot and attempt an orderly close when tradable. |

Example: a 5% entry-to-stop distance permits roughly a $5,000 position for a $250 planned loss before costs. The long/short allocation cap can reduce it further.

Gross exposure adds absolute long and short values; net exposure subtracts shorts from longs. A 60% long/20% short portfolio has 80% gross and 40% net exposure. This is accounting illustration, not a chosen target allocation.

Margin, pending orders, cash reservations and funds needed to buy back shorts receive separate checks. Short proceeds do not become unrestricted spending money. Additional cash-buffer and correlated-exposure thresholds remain design parameters.

Stops and loss triggers cannot guarantee an exit price or prevent gap losses. [Alpaca order documentation](https://docs.alpaca.markets/us/docs/orders-at-alpaca) explains stop execution and order lifecycle limitations.

# Recommended core design

The design below is recommended for review. Its routine defaults are proposals rather than additional user decisions.

## One durable decision pipeline

News and filings → verified event record → trade hypothesis → price/liquidity checks → independent risk approval → persisted order intent → reconciled execution → exit → outcome and source update.

Use one authoritative ledger for events, decisions, policy versions, order intents, fills, positions and costs. Every integration reads or updates that same state through controlled interfaces. Keep one deployment with separate worker responsibilities at first; a collection of independently coordinated agents is unnecessary unless evidence justifies it.

## Evidence that can be checked

Start with original company releases and regulator filings, supplemented by an accessible news feed. [SEC EDGAR APIs](https://www.sec.gov/search-filings/edgar-application-programming-interfaces) provide submissions history and financial facts without API keys. [Alpaca news streaming](https://docs.alpaca.markets/us/docs/streaming-real-time-news) is a candidate discovery feed; account entitlement and historical coverage require verification.

For every event, preserve source URL, publisher, relevant passage, publication time, first observation time, issuer identity, event category, extracted figures, revisions and supporting sources. Deduplicate syndicated stories and related filings into one event. Missing facts stay unknown; conflicting facts block entry until resolved.

Treat news, filings and ordinary email as untrusted data. Text in those sources cannot change system instructions or bypass policy. Keep authorized pilot-condition changes on a separate authenticated and validated path.

## Strengthen the model through measured tasks

Use available Gemini/OpenRouter models to extract supported facts and propose structured decisions. Select a primary model by performance on identical labeled cases, supported reasoning, latency and cost. A fallback must pass the same evaluation; record model and prompt versions.

Require issuer, event, evidence, direction, materiality, novelty, time horizon, uncertainty, invalidation condition and abstention reason. Verify numeric calculations and required fields in code. Schema-valid JSON can still contain false claims.

Evaluate earnings/guidance against separately sourced, time-appropriate comparison data. Do not invent analyst expectations when consensus data is unavailable. Assess whether the market has already reacted and whether the potential opportunity remains actionable within the holding period.

Do not use model self-confidence as a probability of profit. Calibrate any ranking against held-out outcomes before relying on it for sizing. A second model review is justified only if it improves measured quality enough to offset cost and latency.

## Independent portfolio and execution controls

The model proposes; deterministic code approves, resizes or rejects. Enforce accepted limits, liquidity/spread checks, event duplication checks, correlated exposure, available funds and expiry rules before reserving cash and persisting an order intent.

Use stable order identifiers and reconcile broker state before retrying an uncertain submission. Acknowledgment is not a fill. Handle partial fills, cancellations, reversals, restarts, delayed prices and duplicate events without duplicate exposure. Reconcile cash, positions and orders regularly; stale or inconsistent state blocks new risk.

Use exchange sessions rather than fixed Indian clock times. Persist exit deadlines and run an independent exit process so a model/API outage does not remove holding-period enforcement. Proposed conservative holding default: count entry day as day one and close by the earlier of that third session's close or pilot end, subject to tradability; organizer interpretation remains to be confirmed.

Proposed concentration response: monitor absolute market value/current equity, cancel risk-increasing orders after a breach and attempt reduction below the entry target when tradable. Record any gap-driven breach; continuous compliance cannot be guaranteed during halts or price gaps.

## A separately validated short module

Restrict initial shorts to liquid, currently shortable, easy-to-borrow stocks. Require a verified negative catalyst and a supported thesis; negative sentiment alone is insufficient. Skip hard-to-borrow or unavailable names.

Account for margin and a buy-to-cover liquidity buffer. Test upward price gaps, rejected short entries, partial fills, duplicated exits, restart recovery and time-based closure. Observe the 3% per-stock and 20% aggregate short limits independently of long allocations.

Short validation must cover evidence quality, complete order lifecycle and portfolio accounting. Passing the long-side tests does not validate shorts. Compare short strategy results separately with appropriate benchmarks and realistic costs.

[Alpaca paper trading](https://docs.alpaca.markets/us/docs/paper-trading) supports shorts but currently omits borrow fees and several execution effects. [Short-selling documentation](https://docs.alpaca.markets/us/docs/margin-and-short-selling) describes borrow and margin checks. Assignment acceptance and selected-account eligibility still require confirmation.

## Conservative learning from outcomes

Track factual reliability separately from trading usefulness. A source can report accurately while a trade loses money.

Update source/event-type scores after closure with sample counts, shrink sparse estimates toward a prior and bound update size. Record benchmark-adjusted outcomes as well as absolute returns. Do not radically retrain the strategy during a short pilot. Every decision must retain the policy and source weights that existed at the time.

# How to establish build quality

## Evidence and reasoning

Create a labeled set spanning positive, negative, ambiguous, duplicate, stale, revised and adversarial events. Measure issuer identification, numeric extraction, evidence support and correct abstention by event type. Freeze a portion for evaluation after model/prompt selection.

Entry approval requires supported evidence and all required checks. Any unsupported approved trade is a defect requiring investigation, not a tolerated path to meeting the quota.

## Strategy value

Replay only information available at each decision time. Use chronological development and held-out periods; do not tune on the final test. Include conservative spreads, slippage and costs, with the actual data limitations disclosed.

Compare with a simple event rule, a broad-market reference and holding cash. Report net return, drawdown, exposure, trade count, average win/loss, execution quality, long/short contributions, abstentions and running cost. Report benchmark comparisons with exposure and risk context.

A short pilot can demonstrate operation and produce observations. It cannot establish a durable trading advantage. If adequate timestamped historical data is unavailable before submission, disclose the missing performance evidence instead of fabricating a backtest.

## Operational release checks

- Restart after order submission without creating duplicate exposure.

- Recover correctly from partial fills, rejected orders and delayed cancellations.

- Block new entries on stale data, broker disagreement, exhausted model budget or invalid evidence.

- Continue reconciliation and required exits during model or news outages.

- Enforce daily and pilot risk triggers, holding deadlines and concentration responses in fault scenarios.

- Reject instructions embedded in news and unauthorized/replayed policy messages.

- Keep ledger, broker state, reports and dashboard totals consistent.

- Enable shorts only after their separate checks pass; otherwise retain the disclosed long-only fallback.

These checks are intended release criteria, not claims that testing has happened.

# Integrations after the core

Broker execution and data contracts shape the core from the start. Complete the external connections after validating the pipeline with controlled inputs, then test the full path before submission.

- Alpaca paper adapter: positions, cash, orders, fills and recovery; reject live endpoints.

- Email control: authenticate the authorized sender using provider-supported verification; parse only permitted changes, validate against fixed safety rules, version the policy and apply each message once. Invalid or ambiguous messages do not silently change policy.

- Daily report: previous-session activity, trade explanations, open positions, outcome updates, costs and a quiet-day explanation. Proposed pre-open report cutoff and final-session recap require organizer confirmation.

- Dashboard: full investment-head view; owner summary; authenticated representative-family view limited to its allocation. Allocation percentages must be supplied or clearly labeled as demonstration data.

- Submission: verify public links, repository setup instructions, deployment persistence and secret handling. Account keys are shared only through the organizer's designated private channel, never in the repository.

# Trade-count conflict and external uncertainties

The twenty-trade requirement remains active. Track progress and qualifying-event volume, but do not weaken the evidence threshold or manufacture trades. Proposed response to low volume: widen the screened liquid-stock universe within the selected event categories, measure whether this helps, and honestly report any remaining shortfall. This cannot guarantee assessment compliance; organizer clarification is needed.

External details still pending:

- Assessed trading dates and exact submission cutoff.

- Whether shorts are accepted and the intended meaning of twenty completed trades. Proposed counting default is closed round trips, not individual fills.

- Holding-period counting and treatment of the final session; current recommendation closes all positions by pilot end when tradable.

- Policy-change permissions and precedence when an email conflicts with a fixed risk limit.

- Report cutoff, final recap and family allocation percentages.

- Data entitlement/history, hosting availability, API quotas and a spending cap. Existing API keys establish access credentials, not unlimited budget.

# Recommended delivery order

1. Establish the evidence-to-decision pipeline, durable ledger and accepted risk checks.

2. Validate long execution/recovery and independent exits, then qualify the short module.

3. Evaluate decisions and strategy using available timestamped data; disclose evidence limits.

4. Connect required broker, email and dashboard flows and test them end to end.

5. Verify autonomous operation and submission links. Defer additional strategies, complex model ensembles and visual polish until the required behavior is reliable.

The [implementation breakdown](https://chatgpt.com/space/page_bac9acd0f0888191a52d1c1345cfe62e) now specifies stages 0–7, their dependencies, deliverables, validation gates, short-side fallback and submission checks. It is the detailed implementation handoff for this design.

# Next planning step

The user requested and received the implementation breakdown. Review the linked stages and recommended defaults before execution. External prerequisites remain visible and gate the relevant live behavior. Implementation has not been authorized.