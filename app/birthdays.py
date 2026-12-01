"""A birthday is told like a very important mail, and keeps coming back until the user has done something (1 December 2026).

The user's words, in short: a birthday should remind them just like an important mail, until they say they congratulated
the person or did something; then it can be let go. No heads-up the day before; one not answered moves over to the next
days.

So, mirroring the very important mail (direct_line.watch, open_loops, the briefing):
  - From the day of the birthday (its date in HQ's copy of the calendar, the Birthdays view in agenda.py), it is open.
  - The texting agent texts about it once, when it's new, by the same rules as a new very important mail (direct_line.watch on
    the main, kind "birthday"; while the user sleeps it waits for the morning, as every text that can wait does).
  - Every call and the briefing name it at the start, every time, until it's closed (open_loops.call_note, briefing.py,
    quick_context.py).
  - It stays open on the following days, also once the calendar copy no longer holds that day, until the user says so; then an
    agent closes it: `birthdays.py done "NAME" "what they did"`. One per person per birthday.

Kept in the workspace next to the calendar copy, as HQ/birthdays.json (HQ_BIRTHDAYS; the user's own data, synced; only the
main writes it, a close on the backup is handed to the main, routine/role.py).

    python3 app/birthdays.py                 the open ones, in plain lines
    python3 app/birthdays.py json            the same as JSON
    python3 app/birthdays.py done WORDS ["what they did"]   close one (an agent, on the user's word)
"""
from __future__ import annotations

import fcntl
import json
import os
import re
import sys
import time
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "routine"))
import hqpaths  # noqa: E402


def calendar_file(folder: Path | None = None) -> Path:
    if os.environ.get("HQ_CALENDAR_FILE"):
        return Path(os.environ["HQ_CALENDAR_FILE"])
    return (Path(folder) / "HQ" / "calendar.json") if folder else Path(hqpaths.DATA) / "calendar.json"


def data_file(folder: Path | None = None) -> Path:
    return Path(os.environ.get("HQ_BIRTHDAYS") or calendar_file(folder).with_name("birthdays.json"))


def _read(folder: Path | None = None) -> dict:
    try:
        s = json.loads(data_file(folder).read_text(encoding="utf8"))
    except (OSError, ValueError):
        return {}
    return s if isinstance(s, dict) else {}


def _write(s: dict) -> None:
    p = data_file()
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(f"{p.name}.{os.getpid()}.tmp")
    tmp.write_text(json.dumps(s, indent=1, ensure_ascii=False) + "\n", encoding="utf8")
    os.replace(tmp, p)


class _Lock:
    def __enter__(self):
        p = data_file()
        p.parent.mkdir(parents=True, exist_ok=True)
        self.f = open(p.with_name(f".{p.name}.lock"), "w")
        fcntl.flock(self.f, fcntl.LOCK_EX)
        return self

    def __exit__(self, *a):
        fcntl.flock(self.f, fcntl.LOCK_UN)
        self.f.close()


def _norm(s: str) -> str:
    return " ".join(re.sub(r"[^\w\s]", " ", str(s or "").lower()).split())


def key_of(title: str, date: str) -> str:
    """One per person per birthday: the day and the name as the calendar has it."""
    return f"{date}|{_norm(title)}"


def today_in_calendar(now: float | None = None, folder: Path | None = None) -> list[dict]:
    """The birthdays on today's date in HQ's copy of the calendar, each {key, title, date}."""
    import agenda
    t = now or time.time()
    today = datetime.fromtimestamp(t).strftime("%Y-%m-%d")
    try:
        events = json.loads(calendar_file(folder).read_text(encoding="utf8")).get("events") or []
    except (OSError, ValueError, AttributeError):
        events = []
    out, seen = [], set()
    for e in events:
        if not isinstance(e, dict) or agenda.view_of(e) != agenda.BIRTHDAYS:
            continue
        if str(e.get("start") or "")[:10] != today:
            continue
        title = " ".join(str(e.get("title") or "").split()) or "a birthday"
        k = key_of(title, today)
        if k not in seen:
            seen.add(k)
            out.append({"key": k, "title": title, "date": today})
    return out


def open_ones(now: float | None = None, folder: Path | None = None) -> list[dict]:
    """What's open now: today's birthdays and the earlier ones not closed yet, oldest first, each {key, title, date}."""
    t = now or time.time()
    today = datetime.fromtimestamp(t).strftime("%Y-%m-%d")
    s = _read(folder)
    closed = s.get("closed") or {}
    have = {k: {"key": k, "title": v.get("title", ""), "date": v.get("date", "")}
            for k, v in (s.get("open") or {}).items() if isinstance(v, dict) and k not in closed
            and str(v.get("date") or "") <= today}
    for b in today_in_calendar(t, folder):
        if b["key"] not in closed:
            have.setdefault(b["key"], b)
    return sorted(have.values(), key=lambda b: (b["date"], b["title"]))


def update(now: float | None = None, write: bool = True, up: bool = True) -> tuple[list[dict], bool]:
    """On the main, every minute (direct_line.watch): today's birthdays not seen before are kept as open, from midnight on,
    so a call after midnight can already name them. The text waits for the morning: only once he's up for the day (`up`)
    are the open ones that weren't texted yet given back, once. (the ones to text now, whether this was the very first
    look). The first look only takes stock, as the very important mail's does."""
    t = now or time.time()
    with _Lock():
        s = _read()
        first = not s.get("started")
        s.setdefault("open", {})
        s.setdefault("closed", {})
        known = set(s["open"]) | set(s["closed"])
        new = [b for b in today_in_calendar(t) if b["key"] not in known]
        for b in new:  # the first look's are taken as told already
            s["open"][b["key"]] = {"title": b["title"], "date": b["date"], "since": t, "texted": first}
        tell = [] if first or not up else [
            {"key": k, "title": v.get("title", ""), "date": v.get("date", "")} for k, v in s["open"].items()
            if isinstance(v, dict) and v.get("texted") is False and k not in s["closed"]]
        for b in tell:
            s["open"][b["key"]]["texted"] = True
        if (new or first or tell) and write:
            s["started"] = True
            _write(s)
    return sorted(tell, key=lambda b: (b["date"], b["title"])), first


def done(words: str, what: str = "", now: float | None = None) -> dict:
    """Close one open birthday on the user's word (they congratulated the person, or did something). By a few words of
    its name, or its key. {ok, said}."""
    t = now or time.time()
    with _Lock():
        s = _read()
        opened = open_ones(t)
        w = _norm(words)
        hit = [b for b in opened if b["key"] == words] or \
              [b for b in opened if w and all(p in _norm(b["title"]) for p in w.split())]
        if not hit:
            return {"ok": False, "said": f"No open birthday fits {words!r}. Open: "
                                         + ("; ".join(f"{b['title']} ({b['date']})" for b in opened) or "none") + "."}
        if len(hit) > 1:
            return {"ok": False, "said": "More than one fits: " + "; ".join(f"{b['title']} ({b['date']})" for b in hit)
                                         + ". Say which."}
        b = hit[0]
        s.setdefault("open", {}).pop(b["key"], None)
        s.setdefault("closed", {})[b["key"]] = {"title": b["title"], "date": b["date"], "at": t,
                                                 "what": " ".join(str(what or "").split())[:300]}
        s["started"] = True
        _write(s)
    return {"ok": True, "said": f"{b['title']} ({b['date']}): let go, it won't come back."}


def _when(b: dict, today: str) -> str:
    if b["date"] == today:
        return "today"
    try:
        d = datetime.fromisoformat(b["date"])
        return f"{d:%A} {d.day} {d:%B}, not answered yet"
    except ValueError:
        return f"{b['date']}, not answered yet"


def lines(now: float | None = None, folder: Path | None = None) -> list[str]:
    t = now or time.time()
    today = datetime.fromtimestamp(t).strftime("%Y-%m-%d")
    return [f"{b['title']} ({_when(b, today)})" for b in open_ones(t, folder)]


def close_way() -> str:
    return f"python3 \"{HERE / 'birthdays.py'}\" done \"NAME\" \"what he did\""


def note(now: float | None = None, folder: Path | None = None) -> str:
    """The briefing's and a start's part: "" when nothing's open."""
    ls = lines(now, folder)
    if not ls:
        return ""
    return ("Birthdays, still open until he says he congratulated them or did something (name them at the start, every "
            f"time, like the very important mail; when he says so, close it: {close_way()}):\n"
            + "\n".join(f"- {l}" for l in ls))


def main(argv: list[str]) -> int:
    cmd = argv[0] if argv else "list"
    if cmd == "done" and len(argv) >= 2:
        if not os.environ.get("HQ_ROLE_HERE"):  # on the backup a close goes to the main, which writes the file
            try:
                import role
                if role.is_backup():
                    return role.forward("birthdays", list(argv))
            except Exception:
                pass
        r = done(argv[1], " ".join(argv[2:]))
        print(r["said"])
        return 0 if r["ok"] else 1
    if cmd == "json":
        print(json.dumps(open_ones(), ensure_ascii=False, indent=1))
        return 0
    if cmd == "list":
        ls = lines()
        print("\n".join(f"- {l}" for l in ls) if ls else "No open birthdays.")
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
