"""One-time: create a SELECT-only Postgres role for the public dashboard and generate dashboard tokens.
Writes DASHBOARD_DATABASE_URL, SESSION_SECRET, HEAD_TOKEN, OWNER_TOKEN, FAMILY_TOKENS to the git-ignored .env.
Prints names only, never values."""
import os, re, secrets, sys
from urllib.parse import urlsplit, urlunsplit
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from anchorline import config, db, execution as ex, pipeline as pl, report, risk

config.load_dotenv()
url = config.database_url()
c = risk.connect(url); ex.init(c); pl.init(c); report.init(c)
pw = secrets.token_urlsafe(24)
c.execute("DO $$ BEGIN IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname='dash_ro') THEN CREATE ROLE dash_ro LOGIN; END IF; END $$")
c.execute(f"ALTER ROLE dash_ro WITH PASSWORD '{pw}'")
for q in ("GRANT USAGE ON SCHEMA public TO dash_ro", "GRANT SELECT ON ALL TABLES IN SCHEMA public TO dash_ro",
          "ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT ON TABLES TO dash_ro"):
    c.execute(q)
u = urlsplit(url)
ro = urlunsplit((u.scheme, f"dash_ro:{pw}@{u.hostname}" + (f":{u.port}" if u.port else ""), u.path, u.query, ""))
new = {"DASHBOARD_DATABASE_URL": ro, "SESSION_SECRET": secrets.token_hex(32), "HEAD_TOKEN": secrets.token_urlsafe(18),
       "OWNER_TOKEN": secrets.token_urlsafe(18), "FAMILY_TOKENS": "FAM-01:" + secrets.token_urlsafe(18)}
txt = open(".env", encoding="utf-8").read()
for k, v in new.items():
    txt = re.sub(rf"(?m)^{k}=.*\n?", "", txt)
txt = txt.rstrip("\n") + "\n" + "".join(f"{k}={v}\n" for k, v in new.items())
open(".env", "w", encoding="utf-8").write(txt)
print("created role dash_ro (SELECT only); wrote to .env:", ", ".join(new))
