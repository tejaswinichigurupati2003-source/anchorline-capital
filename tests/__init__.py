"""ANCHORLINE_TEST_PG=1 reruns the whole suite against Postgres (Neon) in throwaway schemas
(t_<random>), dropped at exit. Default: SQLite, offline, no secrets."""
import atexit, os

if os.environ.get("ANCHORLINE_TEST_PG") == "1":
    from anchorline import config, db
    config.load_dotenv()
    _URL, _made, _orig = config.database_url(), [], db.connect

    def _pg(target, schema=None):
        if str(target).endswith("t.db"):
            s = "t_" + os.path.basename(os.path.dirname(target)).lower()
            _made.append(s)
            return _orig(_URL, s)
        return _orig(target, schema)
    db.connect = _pg

    def _cleanup():
        c = _orig(_URL)
        for s in set(_made):
            c.execute(f'DROP SCHEMA IF EXISTS "{s}" CASCADE')
    atexit.register(_cleanup)
