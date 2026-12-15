"""Local preview of the dashboard on http://127.0.0.1:8777 against the real read-only DB.
Uses a throwaway SESSION_SECRET, so the printed dev cookies are worthless against production."""
import os, secrets, sys
from http.server import HTTPServer
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, root); sys.path.insert(0, os.path.join(root, "api"))
from anchorline import config
config.load_dotenv()
os.environ["SESSION_SECRET"] = secrets.token_hex(16)
import index as dash
for role, fid in (("head", ""), ("owner", ""), ("family", "FAM-01")):
    print(role, dash.make_cookie(role, fid), flush=True)
HTTPServer(("127.0.0.1", 8777), dash.handler).serve_forever()
