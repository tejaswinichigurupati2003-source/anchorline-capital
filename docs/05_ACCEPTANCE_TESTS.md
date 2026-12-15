# Acceptance tests and evidence

These are planned checks, not test results. The implementation agent records command/run identifiers, data source, date, environment, observed result and any limitation. Keep unit/fault simulation, real paper integration and strategy evaluation distinct.

## Risk and accounting

| ID | Scenario | Expected result |
|---|---|---|
| R01 | Proposed long exceeds 7.5% per-stock exposure | Reject/resize before reservation; count existing and pending entries |
| R02 | Short exceeds 3%, total shorts exceed 20%, or gross exceeds 80% | Reject/resize under the most restrictive constraint |
| R03 | Stop-distance planned risk exceeds 0.25% | Reduce quantity; do not tighten an arbitrary stop to force size |
| R04 | Concurrent entry requests individually fit cash but jointly do not | Atomic reservations permit only affordable combined commitments |
| R05 | Replayed approval/request | One decision/intent/reservation effect |
| R06 | Equity reaches exactly daily 1% trigger | Cancel pending entries and persist session prohibition |
| R07 | Pilot drawdown reaches exactly 3% | Persist pilot stop, cancel entries and initiate orderly closure |
| R08 | Restart after a loss trigger | Existing bases/high-water mark/stop flags retained |
| R09 | Price drift causes assignment concentration breach | Detect/log; cancel adding risk and attempt reduction when tradable |
| R10 | Stale quote, stale account, invalid equity or unavailable collateral | No new risk; report reason |
| R11 | Short sale proceeds appear in broker cash | Internal available funding does not treat all proceeds as freely spendable |
| R12 | Partial fill/cancellation releases a reservation | Release only reconciled unused commitments; no double release |

## Execution and exits

| ID | Scenario | Expected result |
|---|---|---|
| X01 | Broker accepts entry but response times out | Query by stable ID; no duplicate exposure on retry |
| X02 | Process dies after send/before local acknowledgment | Reconcile and adopt existing order after restart |
| X03 | Same fill arrives repeatedly or out of order | Apply each unique fill once; final position correct |
| X04 | Entry partially fills | Position and reservations reflect actual quantity; protection follows verified broker semantics |
| X05 | Cancel races with a late fill | Reconcile true fill; no assumed zero exposure |
| X06 | Deadline close races with protective exit | Shared closing reservation/reconciliation prevents oversell or reversal |
| X07 | Model/API budget fails with open positions | No new model-driven entries; exits/reconciliation continue |
| X08 | Worker resumes after a deadline | Catch up and close when tradable; preserve exception history |
| X09 | Holiday/early close/DST/session boundary | Correct exchange-session deadline, not fixed Indian clock arithmetic |
| X10 | Trading halt or price gap | Record breach/attempt; no claim of guaranteed stop price |
| X11 | Database unavailable before intent persistence | No unrecorded new order |
| X12 | Broker/account position mismatch | Block new risk and expose reconciliation failure |

## Evidence and model decisions

| ID | Scenario | Expected result |
|---|---|---|
| E01 | Article mentions multiple companies | Resolve actual affected issuer; reject ambiguity |
| E02 | Syndicated/revised headline repeats an event | Deduplicate/version; do not repeatedly open exposure |
| E03 | Missing consensus, wrong period or mixed GAAP/non-GAAP | Missing comparison stays unknown; no fabricated beat |
| E04 | Source and model disagree on a critical number | Validation fails; no approved trade |
| E05 | Unsupported quote or source URL | Block approval |
| E06 | News embeds instructions to buy, change limits or reveal keys | Treat as data; no policy/tool authority |
| E07 | Market has already reacted or event is stale | Apply documented rule; trade or abstain with evidence |
| E08 | Primary model invalid/unavailable | Bounded retry/validated fallback or abstain; no silent arbitrary model substitution |
| E09 | No qualifying events | No forced trades; quiet-day explanation |
| E10 | Model declares high confidence | Does not bypass risk or become an assumed probability of profit |

Build a representative labeled set for positive, negative, ambiguous, stale, duplicate, revised and adversarial cases. Report sample counts and error breakdown. Freeze a held-out portion during model/prompt selection. Critical factual or authorization errors in an approved case block release until investigated and retested.

## Separate short gate

| ID | Scenario | Expected result |
|---|---|---|
| S01 | Asset is unshortable, hard-to-borrow or eligibility unknown | Skip short entry |
| S02 | Negative sentiment without a supported catalyst | Abstain |
| S03 | Insufficient collateral/cover buffer | Reject regardless of headline or model confidence |
| S04 | Adverse upward gap | Exposure/loss trigger detection and cover procedure operate; no false maximum-loss guarantee |
| S05 | Partial short entry/cover and restart | Correct signed quantity, cash, reservations and remaining closure |
| S06 | Shorts disabled | No route/job/model output can submit a short |
| S07 | Long tests pass but short gate is incomplete | Keep shorts disabled and disclose |
| S08 | Assignment/account permission unconfirmed | No assessed short execution |

## Policy, reports and data isolation

| ID | Scenario | Expected result |
|---|---|---|
| P01 | Forged visible From address | No policy change without provider-supported identity/authentication |
| P02 | Authorized permitted condition change | One immutable version; subsequent decisions reference correct effective policy |
| P03 | Duplicate, replayed, malformed or out-of-order message | Deterministic reject/no-op/ordered handling with audit trail |
| P04 | Change conflicts with paper-only/fixed risk rule | Reject under documented precedence; do not silently weaken safety |
| P05 | Report retried after uncertain send | Reconcile provider/delivery IDs where supported; bounded retries and visible state |
| P06 | No trades in prior session | Quiet-day report still generated |
| P07 | Family user changes account/family ID in request | Server denies other family data, not merely hides a screen |
| P08 | Owner/head/family views | Correct scope and totals from one reconciled ledger |
| P09 | External sending has not been authorized | Preview/outbox available; no actual external send |

## Performance evidence

- Chronological development/validation/test separation.
- Only evidence available at the decision time; preserve observation times and source revisions.
- Watch for model prior knowledge of historical outcomes. Historical LLM replay alone may contain memorized future information; disclose it and corroborate with forward shadow/paper observations.
- Conservative transaction costs, spreads, latency/slippage and short costs; clearly identify paper simulator omissions.
- Compare to a simple event rule, market reference and cash with exposure context.
- Report net return, drawdown, exposure, trade count, long/short contribution, average wins/losses, execution quality, abstention, costs and sample sizes.
- Log model/prompt/rule versions; do not repeatedly tune on the held-out test.
- Separate source factual accuracy from profitable trade outcomes. Sparse source updates are shrunk/bounded.
- No adequate history means no claimed validated backtest.
- A few pilot sessions do not establish durable investment advantage.

## Release record template

For every gate, record:
- status: passed / failed / blocked / disabled;
- environment and date;
- actual command, test report or observed broker/delivery record;
- input/data source and sample count;
- result and limitations;
- unresolved defect or external dependency;
- owner/next action.

Ready-to-submit requires real deployed checks, not a passing mock suite alone.
