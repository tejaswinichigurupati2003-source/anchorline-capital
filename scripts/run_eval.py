"""Compare model routes on the SYNTHETIC labeled cases. Usage: run_eval.py dev|held route [route...]
route = provider:model. Spend is tracked in .usage.db against MAX_MODEL_SPEND. Prints counts and limits."""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from decimal import Decimal as D
from anchorline import config, db, evidence as ev, models
from eval.cases import CASES, NOW, UNIVERSE

config.load_dotenv()
cap = config.load({**os.environ, "TRADING_MODE": "replay"}).max_model_spend
split, routes = sys.argv[1], sys.argv[2:]
cases = [x for x in CASES if x["held_out"] == (split == "held")]
c = db.connect(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".usage.db")); models.init(c)
out = {}
for r in routes:
    prov, model = r.split(":", 1)
    seen, rows = {"NWTL:guidance:" + NOW.date().isoformat()} if split == "held" else set(), []   # D1's event already seen in dev
    before = models.spent(c)
    for k in cases:
        row = dict(id=k["id"])
        try:
            a, lat = models.analyze(c, (prov, model), k["title"], k["text"], NOW, cap)
        except (models.ModelError, models.BudgetExhausted) as e:
            row.update(error=str(e)); rows.append(row); continue
        doc = ev.Doc(k["id"], k["title"], k["text"], k["age"])
        gate = ev.verify(a, doc, UNIVERSE, NOW)
        key = ev.event_key(a["ticker"], a["event_type"], NOW)
        dup = a["direction"] != "abstain" and not gate and key in seen
        approved = a["direction"] != "abstain" and not gate and not dup
        if approved: seen.add(key)
        ed, et = k["exp"]; should = ed in ("long", "short") and not k.get("dup_of")
        row.update(direction=a["direction"], ticker=a["ticker"], approved=approved, gate=gate, dup=dup, latency=round(lat, 1),
                   critical=approved and (not should or a["ticker"] != et or a["direction"] != ed),
                   missed=should and not approved, raw_dir_ok=(a["direction"] == ed) or (ed == "blocked_stale"))
        rows.append(row)
    n = len(rows); ok = [x for x in rows if "error" not in x]
    out[r] = dict(n=n, errors=n - len(ok), critical=sum(x["critical"] for x in ok), missed=sum(x["missed"] for x in ok),
                  approved=sum(x["approved"] for x in ok), raw_dir_ok=sum(x["raw_dir_ok"] for x in ok),
                  mean_latency=round(sum(x["latency"] for x in ok) / max(len(ok), 1), 1), cost_usd=str(models.spent(c) - before), rows=rows)
    s = out[r]; print(f"{r:44s} n={s['n']} err={s['errors']} critical={s['critical']} missed={s['missed']} dir_ok={s['raw_dir_ok']}/{n} lat={s['mean_latency']}s cost=${s['cost_usd']} ({'est' if prov=='gemini' else 'actual'})")
json.dump(out, open(f"eval/results_{split}.json", "w"), indent=1, default=str)
print("total spent so far: $", models.spent(c), "cap", cap)
