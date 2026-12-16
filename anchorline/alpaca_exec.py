"""The ONLY place that can write to Alpaca. Constructed per tick; refuses unless explicitly enabled and the
account is a verified paper account. Marketable DAY limit orders (no market orders). Implements the Broker
contract used by execution.py (submit / get_by_client_id)."""
import json
import urllib.error
import urllib.request
from decimal import Decimal as D, ROUND_CEILING, ROUND_FLOOR

from .alpaca import AlpacaError, ReadOnlyClient
from .execution import BrokerRejected, BrokerTimeout

SLIP = D("0.002")      # entries: marketable limit 20 bps through the touch (candidate, unvalidated)
SLIP_EXIT = D("0.01")  # exits (sells; shorts are off): 100 bps through the IEX-only touch so a fast move cannot leave a close resting
                       # unfilled past its deadline. A marketable limit still fills at the market price, not at the limit.
STATUS = {"filled": "filled", "canceled": "cancelled", "expired": "cancelled", "rejected": "rejected", "done_for_day": "cancelled"}


class AlpacaBroker:
    def __init__(self, client: ReadOnlyClient, enabled: bool, equity: D):
        self.c, self.enabled, self.equity = client, enabled, equity

    def _send(self, method, path, body=None):
        req = urllib.request.Request(self.c.base + path, json.dumps(body).encode() if body is not None else None,
                                    {**self.c._h, "Content-Type": "application/json"}, method=method)
        try:
            return json.load(urllib.request.urlopen(req, timeout=15))
        except urllib.error.HTTPError as e:
            msg = e.read()[:300].decode("utf-8", "ignore")
            if e.code >= 500 or e.code == 429:
                raise BrokerTimeout() from None            # outcome unknown: reconcile before any retry
            if e.code == 422 and "client_order_id" in msg:
                return {"duplicate": True}                 # already exists: adopt via get_by_client_id
            if e.code == 404 and method == "GET":
                return None
            raise BrokerRejected(f"HTTP {e.code}: {msg}") from None
        except (urllib.error.URLError, TimeoutError, OSError):
            raise BrokerTimeout() from None

    def submit(self, client_id, ticker, side, qty):
        if not self.enabled:
            raise AlpacaError("order submission not enabled")
        q = self.c.quote(ticker)["quote"]
        bid, ask = D(str(q["bp"])), D(str(q["ap"]))
        if bid <= 0 or ask <= 0 or ask < bid:
            raise BrokerRejected("bad quote")
        px = (ask * (1 + SLIP)).quantize(D("0.01"), ROUND_CEILING) if side == "buy" else (bid * (1 - SLIP_EXIT)).quantize(D("0.01"), ROUND_FLOOR)
        if px * qty > D("0.10") * self.equity and side == "buy":   # defense in depth: assignment 10% ceiling
            raise BrokerRejected("order notional above 10% of equity")
        self._send("POST", "/v2/orders", {"symbol": ticker, "qty": str(qty), "side": side, "type": "limit",
                                           "time_in_force": "day", "limit_price": str(px), "client_order_id": client_id})

    def get_by_client_id(self, client_id):
        o = self._send("GET", f"/v2/orders:by_client_order_id?client_order_id={client_id}")
        if not o:
            return None
        acts = self._send("GET", "/v2/account/activities/FILL?page_size=100&direction=desc") or []
        fills = [{"id": a["id"], "qty": int(D(a["qty"])), "price": D(a["price"])} for a in acts if a.get("order_id") == o["id"]]
        status = STATUS.get(o["status"], "submitted")
        if sum(f["qty"] for f in fills) < int(D(o.get("filled_qty") or 0)):
            status = "submitted"                           # fills not visible yet: never close on partial knowledge
        return {"id": o["id"], "status": status, "fills": fills, "qty": int(D(o["qty"]))}
