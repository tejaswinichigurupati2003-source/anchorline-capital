# Anchorline Capital: news-driven paper-trading pilot

An autonomous, **paper-only** US-stock pilot for a family office. A position may open only for a specific, verified news event, passes risk checks that live **outside the model**, and must close within three trading days. This is a learning exercise, not investment advice, and nothing here claims returns.

**Live site (public pages):** https://anchorline-capital-eight.vercel.app: `/` status, `/assessment` evidence-tagged scorecard, `/trades` orders and every news item considered. Head / owner / family dashboards are token-gated (`/login`).

## Honest status (see IMPLEMENTATION_STATUS.md for the authoritative list)
| Area | State |
|---|---|
| Config guard (paper endpoint only, orders off by default) | tested |
| Risk engine, atomic reservations, daily/pilot stops, Postgres ledger | tested (SQLite and Neon) |
| News → model → evidence gate → risk decision | running in **shadow** on live Alpaca news |
| Order lifecycle, exits, NYSE calendar | tested against a **fault-injecting simulator only** |
| Alpaca order executor | **never exercised live**; order submission is OFF |
| Policy-by-email (authenticated, typed, versioned) | tested on constructed mail; no real faculty mail seen |
| Daily pre-open report | built; sending OFF (previews only) |
| Source-score learning, news-link verification | built; need completed trades to mean anything |
| Shorts | disabled (gate not passed) |
| Dashboards (public + head/owner/family) | deployed; family allocation is a labeled DEMO |

Known gaps: no real order has gone to Alpaca; 20 completed trades is not achievable in the remaining window; the model evaluation is 14 synthetic cases; evidence is short aggregator snippets (no SEC filings yet); the universe is a generated top-250 by IEX dollar volume plus 40 curated names, not independently validated; GitHub's free cron is best-effort so exits can run late; pilot dates and family allocations are unconfirmed.

## Architecture (one app, one database)
`anchorline/` Python package: `config` (guards) · `risk` (sizing, reservations, stops) · `execution` + `alpaca_exec` (order lifecycle; the only Alpaca write path) · `exits` + `calendar` · `reconcile` · `pipeline` (news → `models` → `evidence` gate → `links` → `learning` → risk) · `policy` + `mailbox` (email) · `report` · `worker.tick` (one scheduled run).
`dashboard/` + `api/index.py`: Vercel Python function, read-only DB role, signed-cookie roles, no JavaScript.
Storage: Neon Postgres in deployment, SQLite for tests (`db.py` is the only seam). Money is `Decimal`, stored as text.

## Setup
```
python -m venv .venv && . .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install "psycopg[binary]>=3.2"
cp .env.example .env                            # fill values; .env is git-ignored
python -m unittest discover -s tests -t .       # 100 tests, SQLite
ANCHORLINE_TEST_PG=1 python -m unittest discover -s tests -t .   # same suite on Postgres (slow)
```
Environment variable names (values only in `.env` / secret stores): `TRADING_MODE` (`replay`|`shadow`|`paper`), `ORDER_SUBMISSION_ENABLED`, `SHORTS_ENABLED`, `EMAIL_SEND_ENABLED`, `ALPACA_API_KEY_ID`, `ALPACA_API_SECRET_KEY`, `GEMINI_API_KEY`, `OPENROUTER_API_KEY`, `MAX_MODEL_SPEND`, `DATABASE_URL`, `PILOT_END_DATE`, `MAIL_USER`, `MAIL_APP_PASSWORD`, `POLICY_SENDER`, `REPORT_RECIPIENT`; dashboard: `DASHBOARD_DATABASE_URL`, `SESSION_SECRET`, `HEAD_TOKEN`, `OWNER_TOKEN`, `FAMILY_TOKENS`.

## Deploy
- **Scheduler:** `.github/workflows/tick.yml` runs `python -m anchorline.worker` every 5 minutes in US hours when repo variable `TICK_ENABLED=true`; secrets/variables as above.
- **Dashboard:** `vercel deploy --prod` (Hobby plan); set the dashboard variables in the Vercel project. `.vercelignore` keeps the engine out of the bundle.
- **Dashboard DB role:** `python scripts/setup_dashboard_access.py` creates a SELECT-only Postgres role and generates tokens into `.env`.

## Turning on paper orders (deliberate, reversible)
Orders are disabled everywhere by default. To start the pilot, set repo variables `TRADING_MODE=paper` and `ORDER_SUBMISSION_ENABLED=true`. The config guard rejects any broker URL other than `https://paper-api.alpaca.markets` and any non-paper mode with submission on. Set `ORDER_SUBMISSION_ENABLED=false` to stop new orders (open positions are not auto-closed). Never enable email sending without the owner's explicit authorization.

## Evidence
`IMPLEMENTATION_STATUS.md` (task state and checks actually run) · `eval/README.md` (model evaluation, sample sizes, limits) · `docs/` (requirements, architecture, risk, acceptance tests, decisions) · `tests/`.
