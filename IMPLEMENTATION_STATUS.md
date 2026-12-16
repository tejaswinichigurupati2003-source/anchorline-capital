# Implementation status (authoritative)

Last updated: 2026-12-16. Nothing is committed, deployed or sent. No external account is connected.

## Capability assessment (2026-12-16, this machine)
| Item | Finding |
|---|---|
| Runtime | Python 3.11.9, Node 26.8.1, git 2.56; sqlite3 via Python stdlib (CLI absent). Chosen stack: Python stdlib + SQLite, no dependencies yet. |
| Credentials | Initially none. Later (same day) the user placed Alpaca paper, Gemini and OpenRouter keys in the git-ignored `.env`; only Alpaca verified. MAX_MODEL_SPEND still unset. |
| Hosting / public URL | None provisioned. No spending limit agreed. |
| Email | No provider/identity. Sending disabled (EMAIL_SEND_ENABLED=false); needs explicit user authorization. |
| **Dates** | Today is the 16 Dec 2026 submission date. The original PDF's test window is 14-18 Dec 2026 and its deadline was 13 Dec; handoff says dates are unconfirmed. Per the PDF the window is already underway, so a deployed, assessed run for the full window is very likely not achievable. Needs user/organizer confirmation. |

## Tasks
| ID | State | Evidence / next |
|---|---|---|
| T00-T01 | passed | Stack choice above. |
| T02-T03 | passed (code) | `anchorline/config.py`; tests `Cfg.*` (live URL rejected, submit only in paper mode, paper needs keys, defaults all off). Run: `python -m unittest discover -s tests -t . -v` -> 15 tests OK (2026-12-16, local, unit). |
| T05 (broker) | passed (read-only) | 2026-12-16, `python scripts/check_alpaca.py` against paper endpoint: status ACTIVE, equity/cash 100000 USD, buying_power 200000 (margin x2), shorting_enabled True, not blocked. No orders placed. Limits: account-level flag only; per-symbol shortable/ETB and data entitlement unchecked. |
| T04 | blocked | Gemini/OpenRouter keys are in .env but untested; MAX_MODEL_SPEND unset so no paid calls. |
| T05 (rest) | blocked | Data entitlement/history, hosting, email. |
| T10 | partial | Tables: kv, equity, positions, decisions, reservations. Missing: source docs, events, analyses, orders/fills, policy versions, usage, reports. |
| T11 | partial | Equity snapshot + staleness check only; no broker reconciliation. |
| T12 | passed (unit) | Long/short/gross/aggregate-short/planned-risk/liquidity/funding sizing in `risk.py`; R01-R03, R10, wrong-side stop. Liquidity & cost parameters are caller-supplied, **not validated**. |
| T13 | partial | Atomic reservation + idempotency (R04 concurrent threads, R05 replay). Closing reservations and partial-fill release (R12) not built. |
| T14-T16 | passed (unit) | Daily/pilot triggers exact-boundary, persisted, restart-safe (R06-R08); decisions incl. rejections stored with policy version. |
| R09 | partial | Detection only; cancel/reduce action not built. |
| R11 | not started | Short collateral/restricted proceeds. |
| T11/X12 | passed (unit + live read-only) | `alpaca.py` read-only client (no order methods; PA/ACTIVE/USD guard), `reconcile.py` mismatch blocks new risk. `scripts/smoke_readonly.py` vs the paper account: 0 positions, 0 orders, quote ok, no issues. |
| Postgres | passed (tests) | `db.py` seam; full suite (41 tests at the time) ran green against Neon in throwaway schemas: `ANCHORLINE_TEST_PG=1 python -m unittest discover -s tests -t .` 328 s, 2026-12-16. Neon not yet used for a deployed worker. |
| T20-T22, T27 | partial | `evidence.py` deterministic gate + dedup key; 9 unit tests (E01, E02, E04-E07). Not built: real source adapters, raw passage/revision store, DB tables for documents/events/analyses. |
| T23-T26 | partial (synthetic only) | `models.py` (Gemini + OpenRouter, structured output, retry, spend cap), 4 unit tests. Evaluation on 14 SYNTHETIC cases: see `eval/README.md`. Primary gemini-3.5-flash-lite, fallback OpenRouter google/gemini-3.5-flash-lite. Model outage -> `BudgetExhausted`/`ModelError`, exits unaffected. No real-news evaluation. |
| T30-T33 | partial (simulated) | `execution.py`: intent persisted before send, unknown-send reconcile by client id, unique fill application, simulated broker. Tests X01, X02, X03, X05, disabled-by-default, no-intent-no-send: 21 tests total OK (2026-12-16, **simulation only**, proves nothing about Alpaca). Gaps: partial reservation release (R12), real broker adapter, reservation release on cancel-with-no-fill beyond terminal close. |
| T34 | passed (unit + read-only broker cross-check) | `calendar.py` (NYSE 2026-27, hand-entered) + `exits.py`. `python scripts/check_calendar.py` (2026-12-16, read-only GET /v2/calendar): 502 Alpaca sessions, 0 mismatches in session days or close times vs our table. Tests: holidays/weekends, Dec 24 early close, DST UTC shift, entry=day one, pilot-end cap, no-window reject, out-of-range raises, X08 catch-up. |
| T35 | passed (simulated) | Shared `closes` reservation: stop+deadline cannot over-close (X06); flat position clears state and a late duplicate cannot reverse into a short; X07 exit path has no model dependency. 33 tests OK, simulation only. |
| T36, X10, X12 | not started | Halt/gap exception records, broker-vs-ledger position mismatch blocking, restart races. Stop/thesis exit triggers (price-based) not built: only the deadline trigger runs. Close orders are market-style via the sim; real order type/TIF unverified. |
| T40-T45 | blocked | Needs Alpaca paper + data. |
| T50-T55 | disabled | Shorts gated off (`Policy.shorts_enabled=False`, S06 tested). Long-only fallback by default. |
| T60-T68 | not started / blocked | Email, reports, dashboards. |
| T70-T78 | not started | |

## Test-quality caveat
Risk tests exercise real SQLite transactions, not mocks, but cover only the sizing/reservation module. No execution, broker, model, evidence, or deployment test exists. Zero trades have been placed; no performance claim exists.

## Blockers to batch to the user
1. Confirm actual deadline/assessed window given today is 16 Dec (PDF window 14-18 Dec).
2. Provide, via env/secret store: Alpaca paper keys, Gemini/OpenRouter keys, and a MAX_MODEL_SPEND cap.
3. Hosting choice + spending limit (a free tier needs persistent storage for SQLite and a worker).
4. Email provider/identity and explicit send authorization; family allocations.

## Next actions
Build broker contract + fault simulator + order/fill ledger (T30-T33), exit worker with exchange calendar (T34), then evidence/model schemas (T20-T27).

## Risk note
**User confirmed (2026-12-16): only one paper account; if damaged they must create another.** So: read-only calls only, no orders of any kind until the user explicitly says so.
Only one Alpaca paper account is known. If it is also the assessed account, development order tests would contaminate it (CLAUDE.md). Ask the user whether a second paper account exists before any T43 order test.

## Spending limits (set 2026-12-16; user delegated the choice, "be wise")
- Model spend: `MAX_MODEL_SPEND=5.00` USD total for the whole pilot (in git-ignored `.env`). Chosen small because funded credits are unverified. Enforcement lives in the model adapter (not built yet): once reached, no new analysis/entries; reconciliation and exits continue. Change only by the user.
- Infrastructure: **$0**. Free tiers only (Vercel Hobby, Neon free, GitHub Actions). No paid upgrade, card or overage to be accepted without the user.
- Known deploy consequence: the SQLite ledger must move to Postgres (Neon) for a serverless host; Vercel Hobby crons run at most daily, so the 5-minute worker/exit loop needs an external scheduler (GitHub Actions cron, best-effort timing, or QStash free tier). Exit reliability on a best-effort scheduler is a disclosed risk.

## Deployment (2026-12-16)
- (superseded by the Dashboard section below) Vercel (free Hobby) project `anchorline-capital`: static build-status page at https://anchorline-capital-eight.vercel.app (HTTP 200 checked with curl, no login). It is NOT the dashboard, has no DB/broker access and proves nothing about trading. Per-deployment URLs are SSO-protected (302), the alias is public.
- Neon: **blocked**. `Neon_Database_Url` in `.env` is a GitHub URL, not a Postgres connection string (`scripts/check_db.py` fails to parse it). Needs the real `postgresql://...` string; code accepts `DATABASE_URL` or `Neon_Database_Url`.
- Postgres port of the ledger, scheduler (GitHub Actions cron) and dashboards: not started.

## Shadow pipeline (2026-12-16)
- `pipeline.py` + `universe.py` (candidate list, unvalidated): live Alpaca News -> model (primary/fallback) -> code gate -> dedup -> entry-window/exit-deadline -> quote+bars -> `risk.reserve`. Shadow only: reservation marked `shadow`, **no broker write path exists in this module or in `alpaca.py`**. 8 unit tests (62 total, SQLite).
- Live shadow pass on the Neon ledger (`python scripts/shadow_run.py 10`): 50 headlines fetched, 6 touched the universe; outcomes: 5 abstain, 1 outside_entry_window; 0 would_trade; spend ~$0.011. Tiny sample; says the plumbing runs on real data, nothing about decision quality.
- Candidate parameters, NOT validated or user-approved: stop 4%, liquidity 0.5% of prior-day IEX volume, cost = spread + 5 bps, pilot end 2026-12-18 (PDF date, unconfirmed).
- Evidence limit: Alpaca news items are short aggregator snippets (e.g. fiscal.ai); no primary-source/EDGAR verification yet, so the verbatim-quote check only proves the model quoted the snippet.

## Where the build is stuck / not done (as of this entry)
1. Executor (Alpaca write path), worker loop and scheduler: not built. Placing paper orders on the user's single account needs the user's explicit go-ahead when it is ready.
2. Reports, policy-email intake, dashboards (head/owner/family), source-score learning, SEC EDGAR: not built. Email needs the mailbox identity and send authorization.
3. Calendar reality: the PDF window is 14-18 Dec 2026; no orders have been placed, so the 20-trade requirement cannot be met and any assessed run is at best partial. To be disclosed.

## Executor, worker, reports (2026-12-16, later)
- `alpaca_exec.py` (the only Alpaca write path; marketable DAY limit orders, 10%-of-equity notional guard, 5xx/timeout -> unknown -> reconcile by client id, duplicate client id adopted, filled-without-visible-fills never treated as terminal) and `worker.py` (one tick: verify account, apply order fills, reconcile positions, loss triggers, exits incl. stop/concentration/pilot-stop/deadline, then entries only if reconciled and not stopped). Tested against the simulated broker only (`tests/test_worker.py`, 5 tests; 72 tests total). **Never exercised against Alpaca order endpoints: zero real orders placed.** The worker test found and fixed a real bug (an entry's exit deadline was deleted before the fill).
- `report.py`: ledger-built pre-open report, quiet-day explanation, SIMULATED label, guarded SMTP delivery (once per period, 3 attempts, disabled unless EMAIL_SEND_ENABLED). No SMTP credentials/mailbox configured; nothing sent. Not wired to a schedule yet.
- `.github/workflows/tick.yml`: 5-minute market-hours cron, inert until repo variable TICK_ENABLED=true. Repo secrets/variables NOT set yet (setting them uploads the API keys to GitHub; needs the user's approval).
- Not built: role dashboards (head/owner/family) and server-side auth, policy-email intake, source-score learning, SEC EDGAR, Postgres-backed Vercel dashboard.

## Scheduler (2026-12-16)
- Repo secrets (Alpaca, Gemini, OpenRouter, Neon) and variables set with the user's approval; mode `shadow`, `ORDER_SUBMISSION_ENABLED=false`, `TICK_ENABLED=true`, `MAX_MODEL_SPEND=5.00`, `PILOT_END_DATE=2026-12-18` (unconfirmed).
- Manual `workflow_dispatch` run of `tick` succeeded in GitHub Actions: `recon_issues=0 | closes_sent=0 | docs={'seen': 6} | entries_placed=0` (shadow, no orders). Cron every 5 min, 14-21 UTC Mon-Fri; best-effort timing. Turn off by setting `TICK_ENABLED=false` or deleting the workflow after the pilot.

## Dashboard (2026-12-16)
- Vercel app (`api/index.py` + `dashboard/`): public status page (no balances), and token-gated Investment head / Owner / Family views with a dark terminal-cyan "ledger" UI. Auth is server-side: signed HttpOnly cookie carries role + family id; the family id never comes from the URL. Untrusted news/model text is HTML-escaped, strict CSP, no JavaScript. 8 dashboard tests (80 total) incl. P07-style family isolation, tampered cookie, XSS escaping, DB-down shows nothing.
- Data comes from Neon through a SELECT-only role (`dash_ro`; write attempt verified blocked). Tokens/secrets generated into the git-ignored `.env` (names: DASHBOARD_DATABASE_URL, SESSION_SECRET, HEAD_TOKEN, OWNER_TOKEN, FAMILY_TOKENS).
- Family allocation is a labeled DEMO (FAM-01 = 6.00%); the real percentages were never supplied. Only one family view exists (PDF: one representative view is enough).
- Deployed code to https://anchorline-capital-eight.vercel.app (public page 200, /head redirects to /login). Production env vars not yet uploaded, so the live site shows "Live data is not connected" until they are.
- Visual check done locally at desktop and mobile widths against the real DB; not yet checked on the deployed site with data.
- 2026-12-16: production env vars uploaded to Vercel with the user's approval and redeployed. Checked on the deployed site (unauthenticated only): public page 200 with live heartbeat (`Mode: shadow`, last tick seconds ago after a manual Actions run), no equity figures on the public page, /head redirects to /login, wrong token rejected. **Authenticated views on the deployed site have not been exercised by me** (they were tested locally and in unit tests); the user should sign in once with each token.

## Email, policy and reports (2026-12-16)
- `anchorline/policy.py`: authenticated typed policy email. Editable: max position (<=7.5), gross (<=80), risk per trade (<=0.25), stop (1-8), pause/resume, exclude/include tickers. Email can only TIGHTEN within the accepted limits; paper-only, 10% ceiling, 3-day hold, short gate are not addressable. Whole message rejected on any invalid part. Sender must match AND the receiving mx.google.com Authentication-Results must show dkim/dmarc pass for the sender domain; one From/Message-ID/Date; no Re/Fw, list or quoted text; plain text only; replay (message fingerprint) and out-of-order (older than last applied) rejected; versions stored with source and effective time. No model in this path. 10 tests (90 total).
- `anchorline/mailbox.py`: Gmail IMAP read-only fetch (BODY.PEEK, readonly) + SMTP factory. Worker polls only if MAIL_USER, MAIL_APP_PASSWORD, POLICY_SENDER are set; otherwise idle. **Not run against a real mailbox yet.**
- Daily report: built once per NY session date from 08:45 ET with same-day catch-up; delivered only if EMAIL_SEND_ENABLED=true and REPORT_RECIPIENT set. EMAIL_SEND_ENABLED is false. **No email has been sent.**
- Dashboard head view: policy versions, mail outcome counts (no senders/text), report status. Deployed role views were exercised with real tokens: head 200 on /head and /owner; owner 200 /owner, 403 /head; family 200 /family (DEMO share only, no ledger), 403 /head and /owner; bad token rejected; unauthenticated redirected.
- Ideas taken from the reference builds (reimplemented): DKIM/dmarc-based sender proof, replay fingerprint, reject-whole-message, no model in the mail path, per-ET-date report with catch-up, quiet-day explanation, mail shown in aggregate only. Their weaknesses avoided: spoofable From-only check, over-broad keyword blocklist, no report catch-up.
- Remaining ideas not built: assessment scorecard page with evidence-type tags, 5-day timeline, "why the agent said no" counts, funnel, per-job health.
- 2026-12-16 mailbox check (read-only): IMAP login to the configured Google Workspace mailbox works (app password). The first POLICY_SENDER was the mailbox owner's own address; 4 self-sent messages were fetched, none carried an mx.google.com Authentication-Results header, so the policy path correctly rejects them (fail-closed). POLICY_SENDER set to the assignment's squad_1@pg27.mesaschool.co. Real faculty mail has NOT been seen yet, so the DKIM/DMARC acceptance path is untested against a real message. Mail settings are not yet in GitHub secrets, so the scheduled worker does not poll mail. EMAIL_SEND_ENABLED=false; nothing sent.
- 2026-12-16: mail settings uploaded to GitHub (secrets MAIL_USER, MAIL_APP_PASSWORD; variables POLICY_SENDER, REPORT_RECIPIENT, EMAIL_SEND_ENABLED=false). A manual tick polled the mailbox: 18 recent messages from other pg27.mesaschool.co addresses were correctly ignored (sender mismatch; Gmail's IMAP FROM search matches loosely); no message from squad_1 has been seen. Report status 'preview' (not sent). The real-faculty-mail acceptance path remains untested.
- 2026-12-16: public read-only evaluator pages added and deployed (/assessment, /trades) after studying the reference builds: evidence-tagged requirement scorecard, pilot timeline, funnel, "why the agent said no", risk monitor, policy history, job health, trades/decisions. Head/owner/family views stay token-gated (the family view will hold real allocations). Public pages show no senders, mail text, keys or account numbers.

## Completion pass (2026-12-16)
- Source-score learning (`learning.py`): completed round trips credit/debit their news source pro rata; Laplace score; source with >=3 closed trades and score <0.35 stops qualifying. Idempotent. Honest limit: needs real closed trades; none exist.
- News-link verification (`links.py`): before any trade that would otherwise proceed, the link must open (http(s) only, public addresses only, capped redirects, cached per doc). A dead link blocks the entry. 9 new tests (100 total), also passed on Neon.
- Dashboard labels corrected (policy intake and learning were shown 'not built'). Head view gains source scores and link-check counts; public scorecard updated.
- README rewritten (handoff README moved to docs/HANDOFF_README.md) with setup, env names, deploy, order-enable steps and known gaps.
- NOT done: live Alpaca order test (needs the user's explicit go-ahead; one account), SEC filings, real family allocations, real faculty email acceptance test, pilot-date confirmation, validated universe/parameters.
- 2026-12-16: paper trading enabled by the user's explicit instruction through 22 Dec (TRADING_MODE=paper, ORDER_SUBMISSION_ENABLED=true, PILOT_END_DATE=2026-12-22); first scheduled run in paper mode clean, market closed so no orders yet. Executor still unproven live until the first order. All dashboard views are now PUBLIC by default for the professor (DASHBOARD_REQUIRE_LOGIN=1 re-locks); family view is a single labeled-demo family, so no real family data is exposed. If real family allocations are ever added, re-lock first.
- 2026-12-16 submission-readiness: (1) dashboard has a three-way view selector (Investment head / Owner summary / Client family) behind one 'Dashboard' nav item; /dashboard?view= redirects to a whitelisted view. (2) Email authorized by the user: EMAIL_SEND_ENABLED=true; reports go from the configured Gmail account to squad_1@pg27.mesaschool.co, one per NY session date, built from 08:45 ET (cron now starts 13:00 UTC so it lands before the 09:30 ET open; GitHub cron is best-effort and can be late). SMTP login verified without sending. A stale 15 Dec preview was marked 'skipped' so it is never sent. NOT yet observed: an actual delivered report, and a real policy email from squad_1. Repo is still PRIVATE: the professor cannot open it until the user makes it public or invites them.
- 2026-12-16: GitHub repo made PUBLIC at the user's instruction (https://github.com/tejaswinichigurupati2003-source/anchorline-capital). Before the change the full history (71 tracked files, all commits) was scanned for env secret values, the mailbox address and key-like strings: none found. The assignment brief PDF is included under sources/ (course material; remove if the course objects).
- 2026-12-16: investment-head dashboard rebuilt after the reference's investment view: equity chart with 4h/24h/pilot ranges (whitelisted query param), key figures + capital allocation, risk monitor (observed), pilot progress, discovery funnel (ingested count starts from the deploy of fetched_ids), latest news with publisher domain and link-check status, autonomous-system health from a new per-run tick_log (ok/failed in last 24h + recent runs), trade ledger, decisions, why-no, timeline, daily cost, policy versions, source scores. Not copied: their search/filter box (needs JavaScript), 240-symbol universe (ours is 40).
- 2026-12-16 universe widened at the user's request: 252 names = original hand-checked 40 + top-250 US common stocks (NYSE/NASDAQ, tradable, price >= $5) by prior-day IEX dollar volume, built read-only from Alpaca assets/snapshots (`scripts/build_universe.py` -> generated `anchorline/universe_data.py`). Aliases are cleaned official names; ETFs, ambiguous one-word names and dual-class duplicates removed; curated aliases merged. Found and fixed a real issuer-check bug on the way: substring matching (a one-letter ticker matched every word, 'apple' matched 'pineapple') -> whole-word matching, tickers only count in upper case, 2+ letters. Worker now queues unseen articles only. Effect on live news: 11 of the latest 50 articles touch the universe (1 before). Limits: liquidity ranking uses IEX-only volume; very recent listings (e.g. new IPOs) are not excluded; aliases are not hand-reviewed beyond a scan; more candidates means more model calls (spend still capped at $5).
- 2026-12-16 INCIDENT + FIX: GitHub's free cron fired only once on schedule in ~17h (everything else was manual dispatch), so unattended operation was NOT working; earlier 'scheduler observed' wording was too strong. Replaced with one long-running loop job (scripts/run_session.py: tick every 5 min, weekdays 13:00-21:30 UTC, ~5h45m per job) that re-dispatches itself via workflow_dispatch; cron kept only as a backup starter. Repo is public so Actions minutes are free. Started manually at 14:16 UTC. Residual risk: if a re-dispatch fails the chain stops until the backup cron or a manual dispatch restarts it; watch the 'Autonomous system' panel.
- 2026-12-16 14:16 UTC: first real report delivered (status sent, 1 attempt; message present in the mailbox Sent folder, addressed to squad_1@pg27.mesaschool.co; 22 items analyzed, no trades). No order placed yet; US open 14:30 UTC.
- 2026-12-16 report email restructured: multipart (HTML + plain-text alternative) rendered from stored JSON data (summary + outcomes, equity/P&L/cash/round trips, open positions with exit-by, recent orders, news reviewed with reason + source link, controls/health, dashboard + repo links). All model/news text is HTML-escaped (tested). A legacy plain body still sends. The 16 Dec report (already sent, plain text) is NOT re-sent; the new format first goes out for 17 Dec, built by the loop job started after the ~20:01 UTC self-restart picks up this commit. Verified: 122 tests, rendered preview of live data. NOT verified: the self-restart itself, and how Gmail/the recipient's client renders the HTML.
- Pilot window in force: sessions 16, 17, 18, 21, 22 Dec 2026 (PILOT_END_DATE=2026-12-22); the loop stops itself after the 22 Dec session. An entry on 22 Dec has no valid exit window and is rejected by design.
- 2026-12-16 pre-submission review of the never-live-tested order path: (1) FIXED exit pricing: sells used the same 20 bps buffer as entries against an IEX-only quote, so a fast move could leave a close resting unfilled past its deadline; exits now use a 100 bps buffer (still a marketable limit, fills at market). (2) ADDED tests/test_alpaca_exec.py (14): limit-price rounding to cents, day-limit shape, 10%-of-equity guard, crossed quote, 429/5xx/timeout = unknown outcome, duplicate client_order_id adopted, other 422/403 = rejection, fill-visibility rule. They test our request building/error mapping against Alpaca's documented behaviour, NOT the broker; the first live order remains the real test. The running loop job picks up this change at its next self-restart.
- Known limitations carried into submission (not bugs): no cancel/replace (an unfilled DAY order simply expires, exits retry next session); partially filled entries keep their full reservation until the order ends (conservative); halts/gaps are not specially recorded; IEX-only quotes/volume; SEC filings not built; family allocation is a labeled demo; evaluation is 14 synthetic cases; 20 completed trades is not achievable; GitHub-hosted scheduler can start late.
