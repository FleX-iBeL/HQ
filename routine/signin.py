"""A warning before this computer's Claude sign-in runs out (11 December 2026).

A sign-in with a claude.ai plan has an end date, about four weeks after it was made, and using Claude doesn't move
it. On that day every call, chat and text fails until someone signs in again. The one-year sign-in
(`claude setup-token`) is no way out for HQ: it can't fetch the claude.ai connectors, and the mail check and the
calendar read through those. So HQ warns instead: the agent texts DAYS[0] days before and again the day before,
with the one command, once the user is up for the day. The user's pick between that and a spare sign-in as well:
"Warning only".

The main looks once an hour (`claude auth status`, which answers from the stored sign-in and costs nothing). A
sign-in with no end date gives no warning. A new sign-in has a new end date, so its warnings start afresh. What was
looked up and what was sent is this computer's own (scratch/routine/signin.json): a sign-in is per computer.

  python3 routine/signin.py        what it knows now, in a line
"""
import json
import os
import subprocess
import sys
import time
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
import hqpaths  # noqa: E402

DAYS = (3, 1)  # a text this many days before the end, each once
EVERY = 3600  # how often the sign-in is asked for its end date
# As a call does (app/brain.py): the stored sign-in is the one asked, never a key or a token from the environment
STRIP = ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_BASE_URL", "CLAUDECODE")


def state_file() -> str:
    return os.environ.get("HQ_SIGNIN_STATE") or os.path.join(ROOT, "scratch", "routine", "signin.json")


def _read() -> dict:
    try:
        with open(state_file(), encoding="utf8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def _write(s: dict) -> None:
    p = state_file()
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = f"{p}.{os.getpid()}.tmp"
    with open(tmp, "w", encoding="utf8") as f:
        json.dump(s, f, indent=1)
    os.replace(tmp, p)


def ask() -> tuple[bool, float | None]:
    """(answered, when this computer's stored sign-in ends as epoch seconds). The end is None when the sign-in has
    no end date or nobody is signed in; answered is False when Claude couldn't be asked, so the last answer stays."""
    env = {k: v for k, v in os.environ.items() if k not in STRIP and not k.startswith("CLAUDE_CODE_")}
    try:
        p = subprocess.run([hqpaths.tool("claude", "/opt/homebrew/bin/claude"), "auth", "status"], env=env,
                           capture_output=True, text=True, timeout=30, stdin=subprocess.DEVNULL)
        d = json.loads(p.stdout[p.stdout.index("{"):p.stdout.rindex("}") + 1])
    except Exception:
        return False, None
    if not isinstance(d, dict) or not d.get("loggedIn") or not d.get("loginExpiresAt"):
        return True, None
    try:
        return True, datetime.fromisoformat(str(d["loginExpiresAt"]).replace("Z", "+00:00")).timestamp()
    except ValueError:
        return True, None


def command() -> str:
    """The one command that signs in again, as typed on the user's own computer: over ssh when this HQ is a server
    reached that way (HQ_SSH_HOST), else on this computer itself."""
    host = os.environ.get("HQ_SSH_HOST", "").strip()
    return f"ssh -t {host} claude auth login" if host else "claude auth login"


def _day(t: float, now: float) -> str:
    d, n = datetime.fromtimestamp(t), datetime.fromtimestamp(now)
    days = (d.date() - n.date()).days
    rel = "today" if days == 0 else "tomorrow" if days == 1 else f"in {days} days"
    return f"{d.strftime('%A')} {d.day} {d.strftime('%B')} at {d.strftime('%H:%M')} ({rel})"


def says(s: dict | None = None, now: float | None = None) -> str:
    """Where the sign-in stands, in a line (the routine's line on the status page)."""
    s, t = _read() if s is None else s, now or time.time()
    e = s.get("ends")
    if not e:
        return "Signed in, with no end date" if s.get("checked") else "Not looked yet"
    return f"Runs out {_day(e, t)}" if e > t else "It ran out: sign in again"


def look(now: float | None = None, up=None) -> dict | None:
    """One look, from the routine on the main every minute: asks the sign-in for its end date when that's due, and
    gives the warning that's due now, marked as sent: {"facts", "step", "ends"}; None when nothing is. up(t) says
    whether the user is up for the day: a warning waits for that."""
    t = now or time.time()
    s = _read()
    if t - float(s.get("checked") or 0) >= EVERY:
        ok, e = ask()
        if ok:
            s["ends"] = e
        s["checked"] = t
        s["sent"] = {k: v for k, v in (s.get("sent") or {}).items() if s.get("ends") and k == str(int(s["ends"]))}
        _write(s)
    e = s.get("ends")
    if not e or e <= t:
        return None
    left = (e - t) / 86400
    step = next((d for d in sorted(DAYS) if left <= d), None)  # the nearest warning reached
    sent = (s.get("sent") or {}).get(str(int(e))) or []
    if step is None or any(x <= step for x in sent):  # not yet, or this one (or a nearer one) already went
        return None
    if up is not None and not up(t):
        return None
    s.setdefault("sent", {})[str(int(e))] = sorted(set(sent + [step]), reverse=True)
    _write(s)
    facts = (f"HQ's Claude sign-in on {hqpaths.short_name()} runs out {_day(e, t)}.\n"
             "From then on the agents can't answer calls, chats or texts and the mail check stops, until it's signed in again.\n"
             "Signing in again takes a minute and can be done any time before then.\n"
             f"The command, typed in a terminal on his own computer: {command()}")
    return {"facts": facts, "step": step, "ends": e}


if __name__ == "__main__":
    look_ = _read()
    print(says(look_))
