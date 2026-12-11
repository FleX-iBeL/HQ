"""A warning before this computer's Claude sign-in runs out: asked once an hour, a text three days before and one
the day before, each once, only when the user is up; a new sign-in starts afresh; a sign-in with no end date and a
Claude that can't be asked give no warning."""
import json
import os
import stat
import time
from datetime import datetime, timezone

from _kit import HQ, done, need, workspace

tmp = workspace("signin")
answer, calls = tmp / "answer.json", tmp / "calls.txt"
fake = tmp / "claude"
fake.write_text(f'#!/bin/sh\necho x >> "{calls}"\ncat "{answer}"\n')
fake.chmod(fake.stat().st_mode | stat.S_IEXEC)
os.environ.update(HQ_CLAUDE=str(fake), HQ_SIGNIN_STATE=str(tmp / "signin.json"), HQ_LABEL="Den",
                  HQ_DIRECT_DIR=str(tmp / "HQ" / "direct-line"), HQ_DIRECT_LOCAL=str(tmp / "direct-line-local.json"),
                  HQ_DIRECT_DRY="1", HQ_ASLEEP="0", HQ_DIRECT_AGENT="donna")
for k in ("HQ_SSH_HOST", "HQ_DIRECT_TEAM", "HQ_DIRECT_COACHING", "HQ_UP"):
    os.environ.pop(k, None)

import signin  # noqa: E402

NOW = time.mktime((2026, 12, 11, 10, 0, 0, 0, 0, -1))
DAY = 86400


def says(ends):
    d = {"loggedIn": True, "authMethod": "claude.ai"}
    if ends:
        d["loginExpiresAt"] = datetime.fromtimestamp(ends, timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")
    answer.write_text(json.dumps(d, indent=2))


def asked():
    return len(calls.read_text().splitlines()) if calls.exists() else 0


# ---- no end date, or far off: nothing ----
says(None)
need(signin.look(NOW) is None and signin.says(now=NOW) == "Signed in, with no end date", "a sign-in with no end date gives no warning")
says(NOW + 10 * DAY)
need(signin.look(NOW + 60) is None and asked() == 1, "it's asked once an hour, not every minute")
need(signin.look(NOW + 3600) is None and asked() == 2, "ten days to go: asked again after the hour, nothing to say yet")
need(signin.says(now=NOW + 3600).startswith("Runs out Monday 21 December at 10:00 (in 10 days)"), f"its line says when: {signin.says(now=NOW + 3600)}")

# ---- three days before, once; the day before, once ----
t = NOW + 7 * DAY + 1800
w = signin.look(t)
need(w and w["step"] == 3, "within three days: the first warning")
need("on Den runs out Monday 21 December at 10:00 (in 3 days)" in w["facts"] and w["facts"].rstrip().endswith("claude auth login"),
     f"it says where, when and the command: {w['facts']}")
need(signin.look(t + 60) is None and signin.look(t + DAY) is None, "it goes once")
t = NOW + 9 * DAY + 1800
w = signin.look(t)
need(w and w["step"] == 1 and "(tomorrow)" in w["facts"], "within a day: the second warning")
need(signin.look(t + 3600) is None, "and that one once too")
need(signin.look(NOW + 11 * DAY) is None and signin.says(now=NOW + 11 * DAY) == "It ran out: sign in again", "past the end: no text, its line says so")

# ---- a new sign-in starts afresh; first seen close to the end, only the nearest one goes ----
t = NOW + 12 * DAY
says(t + 28 * DAY)
need(signin.look(t) is None, "signed in again: a new end date, nothing due")
says(t + 0.5 * DAY)
w = signin.look(t + 3600)
need(w and w["step"] == 1 and signin.look(t + 3700) is None, "first seen half a day before: one warning, not two")

# ---- it waits until the user is up ----
t = t + 5 * DAY
says(t + 2 * DAY)
need(signin.look(t, up=lambda x: False) is None, "not up yet: it waits")
w = signin.look(t + 120, up=lambda x: True)
need(w and w["step"] == 3, "up: it goes")

# ---- Claude can't be asked: the last answer stays ----
answer.write_text("not json")
need(signin.ask() == (False, None), "an answer that can't be read isn't an answer")
t = t + DAY + 7200
w = signin.look(t)
need(w and w["step"] == 1, "the end date it knew stays, so the day-before warning still goes")
answer.write_text(json.dumps({"loggedIn": False}))
need(signin.look(t + 3600) is None and signin.says(now=t + 3600) == "Signed in, with no end date", "nobody signed in: no end date to warn about")

# ---- the command: over ssh for a server, else on the computer itself ----
need(signin.command() == "claude auth login", "on the computer itself")
os.environ["HQ_SSH_HOST"] = "my-server"
need(signin.command() == "ssh -t my-server claude auth login", "a server reached over ssh gets the ssh command")

# ---- the text itself ----
import direct_line  # noqa: E402

says(NOW + 2 * DAY)
os.environ["HQ_SIGNIN_STATE"] = str(tmp / "signin-2.json")
w = signin.look(NOW)
line = direct_line.plain("signin", w["facts"])
need(line.endswith("ssh -t my-server claude auth login") and "runs out Sunday 13 December" in line, f"the plain line keeps the date and the command: {line}")
need("exactly as it is" in direct_line.KINDS["signin"], "the agent is told to give the command as it is")
m = direct_line.text("signin", w["facts"])
need(m.get("text", "").endswith("ssh -t my-server claude auth login") and m.get("why") == "signin", f"it lands in the thread as a text: {m}")
os.environ["HQ_ASLEEP"] = "1"
need(direct_line.up_today() is False, "asleep is not up, so the routine's look waits")

# ---- the routine and the status page know it ----
tick = (HQ / "routine" / "tick.py").read_text()
need('"signin")' in tick.split("PART_LINES = ")[1].split("\n")[0] and "signin.look(up=direct_line.up_today)" in tick,
     "the routine looks every minute on the main, and waits until the user is up")
need("['signin', 'Claude sign-in']" in (HQ / "web" / "logic" / "mp.js").read_text(), "the status lines name it")

done()
