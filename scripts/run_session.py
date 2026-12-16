"""Long-running scheduler body for GitHub Actions: GitHub's free cron proved unreliable (one scheduled run in ~17h),
so ONE job loops worker ticks every 5 minutes during US hours (weekdays 13:00-21:30 UTC) for ~5h45m, then the workflow
re-dispatches itself. Each tick is independent and idempotent; a failing tick is logged and the loop continues.
Writes continue=true|false to $GITHUB_OUTPUT: false once the pilot end date's session is over."""
import os, sys, time
from datetime import datetime, timezone, date, time as dtime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from anchorline import worker

BUDGET = 5 * 3600 + 45 * 60          # stay under GitHub's 6h job limit
STEP = 300


def in_hours(now):
    return now.weekday() < 5 and dtime(13, 0) <= now.time() <= dtime(21, 30)


def main():
    end = date.fromisoformat(os.environ.get("PILOT_END_DATE") or "2026-12-22")
    t0, over = time.time(), False
    while time.time() - t0 < BUDGET:
        now = datetime.now(timezone.utc)
        if now.date() > end or (now.date() == end and now.time() > dtime(21, 30)):
            over = True; break
        if in_hours(now):
            try:
                worker.main()
            except BaseException as e:                       # SystemExit from a config guard included: log, keep looping
                print(f"{now:%H:%M} tick failed: {type(e).__name__}: {str(e)[:120]}", flush=True)
        else:
            print(f"{now:%a %H:%M} outside US hours, idle", flush=True)
        time.sleep(STEP - (time.time() % STEP))              # next 5-minute boundary
    out = os.environ.get("GITHUB_OUTPUT")
    if out:
        with open(out, "a") as f: f.write(f"continue={'false' if over else 'true'}\n")
    print("session over" if over else "budget reached; re-dispatching", flush=True)


if __name__ == "__main__":
    main()
