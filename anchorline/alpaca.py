"""Read-only Alpaca client. GET only: there is deliberately no order method here.
Fails closed unless the account is an ACTIVE USD paper account (number starts 'PA')."""
import json
import urllib.error
import urllib.request
from decimal import Decimal as D

DATA_URL = "https://data.alpaca.markets"


class AlpacaError(Exception):
    pass


def verify_paper(acct: dict):
    if not str(acct.get("account_number", "")).startswith("PA"):
        raise AlpacaError("not a paper account (number lacks PA prefix)")
    if acct.get("status") != "ACTIVE" or acct.get("currency") != "USD":
        raise AlpacaError("account not ACTIVE/USD")
    if acct.get("trading_blocked") or acct.get("account_blocked"):
        raise AlpacaError("account blocked")


class ReadOnlyClient:
    def __init__(self, base_url, key, secret):
        self.base, self._h = base_url, {"APCA-API-KEY-ID": key, "APCA-API-SECRET-KEY": secret}

    def _get(self, path, base=None):
        req = urllib.request.Request((base or self.base) + path, headers=self._h)
        try:
            return json.load(urllib.request.urlopen(req, timeout=15))
        except urllib.error.HTTPError as e:
            raise AlpacaError(f"HTTP {e.code} {e.reason} on {path.split('?')[0]}") from None

    def account(self):
        a = self._get("/v2/account"); verify_paper(a); return a

    def positions(self):
        return self._get("/v2/positions")

    def open_orders(self):
        return self._get("/v2/orders?status=open&limit=500")

    def clock(self):
        return self._get("/v2/clock")

    def quote(self, symbol):
        return self._get(f"/v2/stocks/{symbol}/quotes/latest?feed=iex", DATA_URL)


def signed_qty(p: dict) -> int:
    q = abs(int(D(p["qty"])))
    return q if p.get("side", "long") == "long" else -q


def funding_from(acct: dict) -> D:
    """Conservative funding: the smaller of cash and buying power (never margin-magnified)."""
    return max(min(D(acct["cash"]), D(acct["buying_power"])), D(0))
