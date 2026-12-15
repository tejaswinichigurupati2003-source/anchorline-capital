"""One SHADOW pass on live Alpaca news: analyze -> gate -> risk, recording decisions, placing nothing.
This script has no broker write path. Usage: shadow_run.py [max_docs]. Spends real (small) model money."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from datetime import date, datetime, timezone
from decimal import Decimal as D
from anchorline import alpaca, config, execution as ex, pipeline as pl, reconcile as rc, risk
from anchorline.universe import UNIVERSE

config.load_dotenv()
cfg = config.load({**os.environ, "TRADING_MODE": "shadow"})
cl = alpaca.ReadOnlyClient(cfg.broker_url, os.environ["ALPACA_API_KEY_ID"], os.environ["ALPACA_API_SECRET_KEY"])
c = risk.connect(config.database_url()); ex.init(c); pl.init(c)
now = datetime.now(timezone.utc).replace(tzinfo=None)
acct = cl.account(); rc.snapshot(c, acct, now)
issues = rc.reconcile(c, cl.positions(), cl.open_orders())
if c.execute("SELECT 1 FROM kv WHERE k='session_base'").fetchone() is None:
    risk.start_session(c, D(acct["equity"]))
print("reconcile issues:", issues)
news = cl._get(f"/v1beta1/news?limit=50&sort=desc&include_content=true", "https://data.alpaca.markets")["news"]
docs = [pl.to_doc(n) for n in news if set(n["symbols"]) & set(UNIVERSE)][: int(sys.argv[1]) if len(sys.argv) > 1 else 10]
print(f"{len(news)} fetched, {len(docs)} touch the universe")
counts = {}
for d in docs:
    o = pl.process(c, d, [("gemini", "gemini-3.5-flash-lite"), ("openrouter", "google/gemini-3.5-flash-lite")],
                   cfg.max_model_spend, now, cl, risk.Policy(), date(2026, 12, 18))
    k = o.split(":")[0]; counts[k] = counts.get(k, 0) + 1
    print(f"  {o[:70]:70s} | {d.title[:60]}")
print("summary:", counts, "| model spend so far $", __import__('anchorline.models', fromlist=['x']).spent(c))
