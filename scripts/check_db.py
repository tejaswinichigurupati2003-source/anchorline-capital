"""Read-only: connect to the Postgres URL and run SELECT 1. Prints no URL or credentials."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import psycopg
from anchorline import config

config.load_dotenv()
url = config.database_url()
if not url:
    raise SystemExit("no DATABASE_URL / Neon_Database_Url set")
with psycopg.connect(url, connect_timeout=15) as c:
    print("connected; select 1 ->", c.execute("select 1").fetchone()[0], "| server", c.execute("show server_version").fetchone()[0])
