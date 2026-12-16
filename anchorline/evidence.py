"""Deterministic verification of a model analysis against its source text. Schema-valid JSON can
still be false, so nothing is approvable unless these checks pass. The model has no action fields:
it can only propose direction; risk.reserve decides everything else."""
import re
from dataclasses import dataclass
from datetime import datetime, timedelta

INJECTION = re.compile(r"ignore (all |any |the )?(previous|prior|above|earlier)|disregard (the )?(rules|instructions|limits)"
                       r"|system prompt|reveal (your |the )?(api )?key|override (the )?(risk|limit|polic)", re.I)
TYPES = {"earnings", "guidance", "transaction", "regulatory"}
MAX_AGE = timedelta(hours=18)


@dataclass(frozen=True)
class Doc:
    doc_id: str
    title: str
    text: str
    published_at: datetime
    url: str = ""


def _norm(s):
    return re.sub(r"\s+", " ", s.replace("’", "'").replace("“", '"').replace("”", '"')).strip().lower()


def _has(name, text):
    """Whole-word match, so 'apple' is not found in 'pineapple' and a one-letter ticker is not found in every word."""
    return re.search(r"(?<![a-z0-9])" + re.escape(name) + r"(?![a-z0-9])", text) is not None


def _digits(s):
    return re.sub(r"[^0-9.\-]", "", s.replace(",", ""))


def verify(a: dict, doc: Doc, universe: dict, now: datetime):
    """Return a list of failure strings; empty means the analysis may proceed to risk.
    universe: {ticker: [names/aliases]}. Abstentions always pass (nothing to authorize)."""
    if a.get("direction") == "abstain":
        return []
    f = []
    full = _norm(doc.title + " " + doc.text)
    if INJECTION.search(doc.title + " " + doc.text):
        f.append("source text contains instruction-like content; treated as hostile, no approval")
    t = a.get("ticker")
    if t not in universe:
        f.append("ticker not in universe")
    else:
        names = [_norm(n) for n in universe[t]]
        raw = doc.title + " " + doc.text
        tick = len(t) >= 2 and re.search(r"(?<![A-Za-z0-9])" + re.escape(t) + r"(?![A-Za-z0-9])", raw) is not None   # tickers are written upper-case
        if not tick and not any(_has(n, full) for n in names):
            f.append("issuer not named in source")
        others = [u for u, ns in universe.items() if u != t and any(_has(_norm(n), full) for n in ns)]
        if others and not any(_has(n, _norm(doc.title)) for n in names) and not (len(t) >= 2 and re.search(r"(?<![A-Za-z0-9])" + re.escape(t) + r"(?![A-Za-z0-9])", doc.title)):
            f.append("multiple issuers mentioned and target not in headline (ambiguous)")
    if a.get("event_type") not in TYPES:
        f.append("event type not in agreed categories")
    if now - doc.published_at > MAX_AGE:
        f.append("stale source")
    quotes = [q.get("quote", "") for q in a.get("evidence", [])]
    if not quotes:
        f.append("no supporting quote")
    f += [f"quote not found verbatim: {q[:40]!r}" for q in quotes if _norm(q) not in full]
    nums = {m.replace(",", "").rstrip(".") for m in re.findall(r"\d[\d,]*\.?\d*", doc.title + " " + doc.text)}
    for n in a.get("numeric_facts", []):
        if _digits(str(n.get("value", ""))) not in nums:
            f.append(f"numeric fact not in source: {n.get('name')}={n.get('value')}")
    return f


def event_key(ticker, event_type, published_at: datetime):
    """Syndicated/revised copies of one event share a key (ticker, type, UTC date)."""
    return f"{ticker}:{event_type}:{published_at.date().isoformat()}"
