"""Read-only capability check (T05). One GET /v2/account on the allowlisted paper
endpoint. Prints status fields only; never prints keys or the account number."""
import json, os, sys, urllib.error, urllib.request
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from anchorline import config

config.load_dotenv()
cfg = config.load({**os.environ, "TRADING_MODE": "paper"})  # raises on live URL / missing keys
req = urllib.request.Request(cfg.broker_url + "/v2/account", headers={
    "APCA-API-KEY-ID": os.environ["ALPACA_API_KEY_ID"], "APCA-API-SECRET-KEY": os.environ["ALPACA_API_SECRET_KEY"]})
try:
    a = json.load(urllib.request.urlopen(req, timeout=15))
except urllib.error.HTTPError as e:
    raise SystemExit(f"HTTP {e.code} {e.reason} (401/403 = key/secret rejected or not a paper key)")
for k in ("status", "currency", "equity", "cash", "buying_power", "multiplier", "shorting_enabled", "trading_blocked", "account_blocked"):
    print(k, "=", a.get(k))
