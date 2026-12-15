"""Read-only: compare calendar.py to Alpaca's /v2/calendar for 2026-2027. Prints mismatches only."""
import json, os, sys, urllib.error, urllib.request
from datetime import date, datetime, timedelta
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from anchorline import calendar as cal, config

config.load_dotenv()
cfg = config.load({**os.environ, "TRADING_MODE": "paper"})
req = urllib.request.Request(cfg.broker_url + "/v2/calendar?start=2026-01-01&end=2027-12-31", headers={
    "APCA-API-KEY-ID": os.environ["ALPACA_API_KEY_ID"], "APCA-API-SECRET-KEY": os.environ["ALPACA_API_SECRET_KEY"]})
try:
    rows = json.load(urllib.request.urlopen(req, timeout=20))
except urllib.error.HTTPError as e:
    raise SystemExit(f"HTTP {e.code} {e.reason}")
theirs = {date.fromisoformat(r["date"]): r["close"] for r in rows}
bad = []
d = cal.FIRST
while d <= cal.LAST:
    if cal.is_session(d) != (d in theirs):
        bad.append((d.isoformat(), "session mismatch", d in theirs))
    elif d in theirs:
        h, m = map(int, theirs[d].split(":"))
        if cal.close_at(d).astimezone(cal.NY).time().replace(tzinfo=None) != datetime(2000, 1, 1, h, m).time():
            bad.append((d.isoformat(), "close mismatch", theirs[d]))
    d += timedelta(days=1)
print(f"alpaca sessions: {len(theirs)}; mismatches: {len(bad)}")
for b in bad: print(b)
