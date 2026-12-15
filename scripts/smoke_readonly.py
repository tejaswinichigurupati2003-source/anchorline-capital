"""Read-only paper smoke (T42): account, positions, open orders, clock, one quote, reconcile
against an empty temp ledger. GETs only; prints counts/booleans, never keys or account number."""
import os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from datetime import datetime, timezone
from anchorline import alpaca, config, execution as ex, reconcile as rc, risk

config.load_dotenv()
cfg = config.load({**os.environ, "TRADING_MODE": "paper"})
cl = alpaca.ReadOnlyClient(cfg.broker_url, os.environ["ALPACA_API_KEY_ID"], os.environ["ALPACA_API_SECRET_KEY"])
acct = cl.account()
pos, orders, clock = cl.positions(), cl.open_orders(), cl.clock()
print("account ok (PA, ACTIVE, USD); equity", acct["equity"], "funding", alpaca.funding_from(acct))
print("positions:", len(pos), "| open orders:", len(orders), "| market open:", clock["is_open"])
try:
    q = cl.quote("AAPL"); print("AAPL quote keys ok:", "ap" in q["quote"] and "bp" in q["quote"])
except alpaca.AlpacaError as e:
    print("quote:", e)
c = risk.connect(os.path.join(tempfile.mkdtemp(), "t.db")); ex.init(c)
rc.snapshot(c, acct, datetime.now(timezone.utc).replace(tzinfo=None))
print("reconcile vs empty ledger issues:", rc.reconcile(c, pos, orders))
