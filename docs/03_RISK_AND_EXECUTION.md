# Risk, accounting and execution specification

## Accepted initial policy

These limits were accepted by the user for the $100,000 paper pilot. They are starting settings to validate, not optimized parameters or guaranteed maximum losses.

| Control | Policy |
|---|---|
| Single long at entry | At most 7.5% of current equity, including pending entry exposure |
| Single short at entry | At most 3% of current equity, including pending entry exposure |
| Gross exposure | At most 80% of current equity |
| Aggregate shorts | At most 20% of current equity |
| Planned loss per trade | At most 0.25% of current equity using entry-to-stop distance plus conservative costs |
| Daily loss trigger | At or below 99% of session-start equity: cancel pending entries, prohibit new entries for that session, manage existing exits |
| Pilot drawdown trigger | At or below 97% of pilot equity high-water mark: cancel pending entries, prohibit new entries for the rest of the pilot, attempt orderly closure |
| Assignment stock ceiling | Absolute market value of any stock must be monitored against 10% of current equity |
| Holding period | Within three trading days; conservative proposed interpretation below |

Include realized and unrealized P&L in equity. Record daily bases and pilot high-water mark durably so restarts do not erase loss triggers. A pilot-stop flag cannot be cleared by a routine policy email under the recommended default.

## Calculations

Let E be current reconciled equity, positive and fresh. Let V_i be marked signed position value and O_i the conservative reserved opening exposure. Do not let opposite signed intents hide gross risk.

- Long exposure = sum of positive position and reserved opening values.
- Short exposure = sum of absolute negative position and reserved opening values.
- Gross exposure = long + short.
- Net exposure = long - short.
- Per-stock exposure aggregates all positions/entry intents in that stock.
- Closing reservations prevent duplicate closes; they are not treated as completed reductions until filled.

60% long plus 20% short gives 80% gross and 40% net. Both exposure measures are useful; the 80% cap applies to gross.

Calculate:
- allocation-constrained quantity from the applicable per-stock and portfolio caps;
- planned-risk quantity from (0.0025 × E) divided by per-share adverse entry-to-stop distance plus cost allowance;
- liquidity-constrained quantity from a documented, validated volume/spread rule;
- funding/collateral-constrained quantity from broker state and conservative internal reservations.

The approved quantity is the smallest, rounded down to broker-supported units. Reject if invalid, zero or below practical order requirements. Exact liquidity/volatility/cost parameters are implementation defaults to document and validate, not user-selected facts.

A 5% adverse distance gives about $5,000 notional for $250 planned risk before costs. A 3% short allocation cap would reduce that to at most $3,000 at initial equity.

Do not place an arbitrary tight stop just to make a large position fit the risk allowance. A valid strategy/invalidation and volatility rule determines the distance first.

## Cash and collateral

Use broker-account fields and actual commitments, with documented meanings for the selected API. Do not substitute a naive equity-minus-notional formula for available cash or short collateral.

Maintain atomic reservations for pending openings. Treat pending sale proceeds as unavailable until fills are reconciled. Short proceeds are restricted by collateral and cover obligations; they are not fresh unrestricted buying capacity.

Require current account equity, cash/funding, buying power, margin requirements, pending orders and a documented buffer for adverse cover/exit costs. The exact extra liquidity buffer and correlated-risk cap remain recommended configuration choices to validate before unattended use.

If state is missing, stale, non-positive, inconsistent or unaffordable: block risk-increasing orders. Preserve protective/deadline exit capability when possible.

## Concentration drift

Entry limits deliberately sit below the assignment's 10% ceiling. Check exposure before reservation, before submission and after fills/price updates.

Recommended breach response: cancel risk-increasing intents, stop adding to the affected stock and attempt reduction below its entry target when tradable. Record detection, action, fill and remaining breach. A gap or halt can cause a temporary breach or prevent immediate correction; do not claim continuous guaranteed compliance.

## Exit policy

Every position has a persisted event lineage, invalidation rule, protective-exit plan and session-based deadline. Recommended default pending organizer clarification:
- entry session counts as day one;
- exit by the earlier of the third session's close or confirmed pilot end;
- reject a new entry if an enforceable exit window cannot be established.

Build an independent exit worker with startup catch-up. Use exchange calendars, including holidays and early closes. Track overnight deadlines by trading session, not 72 elapsed hours or fixed Indian times.

Protective orders are useful where supported, but do not replace reconciliation/time exits. Check actual broker semantics for partially filled entry orders. Do not assume all bracket protections activate immediately or eliminate race conditions.

Coordinate all exits through shared quantity reservations. Reconcile existing exit orders before issuing another close. A delayed fill must not accidentally reverse the position.

Stops and action thresholds cannot guarantee loss size or execution price during gaps/halts. Reference: https://docs.alpaca.markets/us/docs/orders-at-alpaca

## Order reliability

1. Verify fresh evidence, quote, account, policy and limits.
2. Atomically reserve exposure/funds and persist intent with a stable client order ID.
3. Submit through the paper adapter.
4. Persist acknowledgment or explicitly record an unknown outcome.
5. Reconcile by client order ID and broker records before retrying an unknown send.
6. Apply fills once using durable uniqueness guards.
7. Update reservations and position state from actual fills, not acknowledgment.
8. Recover pending work after restart; reconcile before authorizing new risk.
9. Keep an audit trace of retries, exceptions and corrective actions.

Exactly-once network delivery is not assumed. At-least-once jobs must have idempotent financial effects.

## Separate short gate

Default off. Enable only if:
- assignment permits it and the selected paper account supports it;
- stock is currently tradable, shortable and easy to borrow;
- a verified negative event supports an actionable thesis;
- per-stock, total short, gross, planned risk and collateral checks pass;
- entry rejection, upward shock, partial fill, restart and buy-to-cover tests pass;
- short evidence/performance evaluation is separately reported.

Skip hard-to-borrow names and unavailable eligibility data. Recheck eligibility at submission. No use of extra broker buying power to magnify exposure beyond the accepted gross cap.

Paper shorting is supported, but paper execution omits several real effects and currently borrow fees. Record conservative evaluation costs separately. References:
- https://docs.alpaca.markets/us/docs/paper-trading
- https://docs.alpaca.markets/us/docs/margin-and-short-selling

## Failure behavior

| Failure | Required behavior |
|---|---|
| Model unavailable or spend cap reached | Block new analysis/entries; keep reconciliation and existing exits running |
| News unavailable | Do not invent evidence; apply freshness rules and keep existing position management |
| Stale quote/account | Block new risk; reconcile and use supported exit procedures |
| Broker timeout | Mark unknown, query stable identifiers and reconcile before retry |
| Database unavailable | Do not send unrecorded new orders; preserve broker-side protections and recover from durable state |
| Duplicate/replayed job | Return existing result or apply one durable effect |
| Policy ambiguity or forged sender | Reject/log change; retain active policy |
| Position halted | Record attempted exit and exception; resume when tradable |
| Pilot drawdown stop | Persist stop, cancel entry intents and attempt orderly closure; no automatic restart into new risk |
