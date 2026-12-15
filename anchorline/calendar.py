"""NYSE regular sessions for 2026-2027 (hand-entered; verified against Alpaca's
calendar by scripts/check_calendar.py, not assumed). Outside the range it raises.
shortcut: extend/replace with a maintained calendar library before 2028."""
from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

NY = ZoneInfo("America/New_York")
FIRST, LAST = date(2026, 1, 1), date(2027, 12, 31)
HOLIDAYS = {date(*d) for d in [
    (2026, 1, 1), (2026, 1, 19), (2026, 2, 16), (2026, 4, 3), (2026, 5, 25), (2026, 6, 19), (2026, 7, 3),
    (2026, 9, 7), (2026, 11, 26), (2026, 12, 25),
    (2027, 1, 1), (2027, 1, 18), (2027, 2, 15), (2027, 3, 26), (2027, 5, 31), (2027, 6, 18), (2027, 7, 5),
    (2027, 9, 6), (2027, 11, 25), (2027, 12, 24)]}
EARLY = {date(2026, 11, 27), date(2026, 12, 24), date(2027, 11, 26)}  # 13:00 ET close


def _chk(d):
    if not FIRST <= d <= LAST:
        raise ValueError(f"{d} outside calendar coverage {FIRST}..{LAST}")


def is_session(d: date) -> bool:
    _chk(d)
    return d.weekday() < 5 and d not in HOLIDAYS


def open_at(d: date) -> datetime:
    return datetime.combine(d, time(9, 30), NY).astimezone(timezone.utc)


def close_at(d: date) -> datetime:
    return datetime.combine(d, time(13, 0) if d in EARLY else time(16, 0), NY).astimezone(timezone.utc)


def next_session(d: date) -> date:
    d += timedelta(days=1)
    while not is_session(d):
        d += timedelta(days=1)
    return d


def is_open(now: datetime) -> bool:
    d = now.astimezone(NY).date()
    return is_session(d) and open_at(d) <= now < close_at(d)


def exit_deadline(entry_session: date, pilot_end: date) -> datetime:
    """Entry session = day one; exit by the earlier of 3rd session close or pilot-end close.
    Raises if no enforceable window exists (caller must reject the entry)."""
    if not is_session(entry_session) or entry_session > pilot_end:
        raise ValueError("no enforceable exit window")
    d = entry_session
    for _ in range(2):
        d = next_session(d)
    last = pilot_end if is_session(pilot_end) else _prev_session(pilot_end)
    return close_at(min(d, last))


def _prev_session(d):
    d -= timedelta(days=1)
    while not is_session(d):
        d -= timedelta(days=1)
    return d
