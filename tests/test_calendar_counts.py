"""Only the user's own calendar and the birthdays count as what they're doing; another calendar only when asked by name; the
template week's boxes still plan; a birthday is told like a very important mail and stays until it's let go."""
import json
import os
from datetime import datetime, timedelta

from _kit import APP, done, need, workspace

tmp = workspace("calcounts")
cal = tmp / "HQ" / "calendar.json"
os.environ.update(HQ_CALENDAR_FILE=str(cal), HQ_DIRECT_DIR=str(tmp / "HQ" / "direct-line"),
                  HQ_DIRECT_LOCAL=str(tmp / "direct-line-local.json"), HQ_DIRECT_DRY="1", HQ_ASLEEP="0",
                  HQ_TODO_SWEEP="0")
for k in ("HQ_CALENDAR", "HQ_CALENDAR_TODO", "HQ_CALENDAR_KINDS", "HQ_BIRTHDAYS", "HQ_DIRECT"):
    os.environ.pop(k, None)
(tmp / "inbox.md").write_text("# Mail to check\n\n## Very important\n\n## To check\n", encoding="utf8")

import agenda  # noqa: E402
import birthdays  # noqa: E402
import briefing  # noqa: E402
import direct_line  # noqa: E402
import open_loops  # noqa: E402
import policy  # noqa: E402
import todo  # noqa: E402

day0 = datetime.now().replace(hour=14, minute=0, second=0, microsecond=0)
now = day0.timestamp()


def iso(d):
    return d.strftime("%Y-%m-%dT%H:%M:%S")


def ev(i, title, a, b, calendar, all_day=False, kind="DEFAULT", gcolor="", where=""):
    return {"id": i, "title": title, "start": a if all_day else iso(a), "end": b if all_day else iso(b), "all_day": all_day,
            "where": where, "notes": "", "calendar": calendar, "free": False, "type": kind, "link": "", "gid": i,
            "cal": calendar.lower(), "others": False, "gcolor": gcolor}


def save(events):
    cal.write_text(json.dumps({"looked": now - 600, "events": events, "calendars": [
        {"id": "me@example.com", "name": "Main"}, {"id": "course", "name": "Course"},
        {"id": "partner", "name": "Partner"}, {"id": "tpl", "name": "Template week"}]}), encoding="utf8")


today, tomorrow = day0.strftime("%Y-%m-%d"), (day0 + timedelta(days=1)).strftime("%Y-%m-%d")
course = ev("c1", "Course call with the coach", day0 - timedelta(minutes=10), day0 + timedelta(minutes=50), "Course",
            where="Online room")
partner = ev("p1", "Partner lecture", day0 + timedelta(minutes=30), day0 + timedelta(hours=2), "Partner", where="Town hall")
box = ev("t1", "Admin block", day0 + timedelta(days=1, hours=-4), day0 + timedelta(days=1, hours=-2), "Template week",
         gcolor="11")
bday = ev("b1", "Sam Example's birthday", today, tomorrow, "Main", all_day=True, kind="BIRTHDAY")
save([course, partner, box])

# 1. one place decides
need(agenda.counts({"calendar": "Main"}) and agenda.counts(bday) and not agenda.counts(course)
     and not agenda.counts(box), "counts: only the own calendar and the birthdays")
need(set(agenda.others()) == {"Course", "Partner", "Template week"}, f"the others are named: {agenda.others()}")

# 2. another calendar at the current time never shows as what he's doing
need(agenda.right_now(now) is None, "an event in another calendar right now isn't 'right now'")
g = agenda.goodbye_note("Alex", now)
need("Course call" not in g and "Partner lecture" not in g and "nothing in his calendar right now" in g,
     "the goodbye note doesn't name another calendar's event")
d = agenda.day_note("Alex", now)
need("Course call" not in d and "Partner lecture" not in d and "Admin block" not in d, "the day note leaves the others out")
need("calendar \"NAME\"" in d and "Course" in d, "the day note says how to read another calendar by name")
b = briefing.calendar_part(day0)
need("Course call" not in b and "Partner lecture" not in b and "Admin block" not in b, "the briefing leaves the others out")

# an own-calendar event does count
own = ev("m1", "Dentist", day0 - timedelta(minutes=5), day0 + timedelta(minutes=40), "Main", where="Main street 1")
save([course, partner, box, own])
need((agenda.right_now(now) or {}).get("title") == "Dentist", "an own event is what he's doing right now")
need("Dentist" in agenda.goodbye_note("Alex", now), "the goodbye names the own event")
need("Dentist" in agenda.day_note("Alex", now) and "Dentist" in briefing.calendar_part(day0),
     "the day note and the briefing name the own event")

# going out: only his own calendar
import weather  # noqa: E402
need(weather._out_event(own) and not weather._out_event(partner), "a time away from home only from his own calendar")

# 3. another calendar can still be read when asked for by name
t = agenda.calendar_text("Course", 7, now)
need("Course call with the coach" in t and "isn't his own calendar" in t, "another calendar reads by its name")
need("No calendar called" in agenda.calendar_text("Nothing here", 7, now), "an unknown name says which calendars there are")
d = agenda.day_note("Alex", now, words="what's on the course calendar today?")
need("Course call with the coach" in d, "naming a calendar on a call brings its day")
pol = policy.Policy(folder=tmp)
may = lambda c: pol.decide("Bash", {"command": c}).verdict  # noqa: E731
need(may(f'python3 "{APP}/agenda.py" calendar "Course" 7') == policy.ALLOW, "a call may read another calendar by name")
need(may(f'python3 "{APP}/agenda.py" look') == policy.DENY, "a call doesn't start a read of Google this way")
need(may(f'python3 "{APP}/birthdays.py" done "Sam" "sent a message"') == policy.ALLOW, "a call may let a birthday go")
need("Whose calendar counts" in direct_line._text_rules(), "the texts carry the rule")
import config  # noqa: E402
need("Whose calendar counts" in config.VOICE_RULES and "birthdays.py" in config.VOICE_RULES, "the calls carry the rule")

# 4. planning the week still finds the boxes in the template week
os.environ["HQ_NOW"] = iso(day0)
bs = todo.blocks(14)
need(any(x["title"] == "Admin block" for x in bs), f"todo blocks still finds the template week's box: {[x['title'] for x in bs]}")

# 5. birthdays: told like a very important mail, stays until let go
need(birthdays.update(now - 86400) == ([], True), "the very first look only takes stock")
save([course, partner, box, own, bday])
out = direct_line.watch(main=True, dry=True, incidents_data=[], inbox=tmp / "inbox.md")
need(("birthday", "Sam Example's birthday") in out, f"a birthday today is texted once, as new: {out}")
need(birthdays.update(now)[0][0]["title"] == "Sam Example's birthday", "the routine keeps it open")
out = direct_line.watch(main=True, dry=True, incidents_data=[], inbox=tmp / "inbox.md")
need(not [o for o in out if o[0] == "birthday"], "not texted a second time")
note = open_loops.call_note(open_loops.read(tmp))
need("Sam Example's birthday (today)" in note and "first reply" in note, "a call names it at the start")
need("Sam Example's birthday" in briefing.birthdays_part(day0), "the briefing names it")
# the next day: the calendar no longer has it (or has moved on), and it's still open
save([course, partner, box, own])
nxt = now + 86400
need(any("Sam Example's birthday" in l and "not answered yet" in l for l in birthdays.lines(nxt)),
     f"the next day it's still there: {birthdays.lines(nxt)}")
r = birthdays.done("sam", "sent a message", now=nxt)
need(r["ok"], f"let go on his word: {r['said']}")
need(birthdays.lines(nxt) == [] and birthdays.note(nxt) == "", "then it's gone")
save([course, partner, box, own, bday])  # a calendar read that still shows today's birthday doesn't bring it back
need(birthdays.lines(now) == [] and birthdays.update(now)[0] == [], "a let-go birthday never comes back")
need(not birthdays.done("nobody", now=nxt)["ok"], "a name that isn't open is refused")
# the text waits for the morning: open from midnight (a call names it), texted only once he's up for the day
late = ev("b2", "Alex Example's birthday", today, tomorrow, "Main", all_day=True, kind="BIRTHDAY")
save([course, partner, box, own, late])
os.environ["HQ_UP"] = "0"  # after midnight, still awake from the day before
out = direct_line.watch(main=True, dry=False, incidents_data=[], inbox=tmp / "inbox.md", spawn=lambda *a, **k: None)
need(not [o for o in out if o[0] == "birthday"], f"no birthday text before he's up for the day: {out}")
need(any("Alex Example's birthday" in l for l in birthdays.lines(now)), "but it's open, so a call then names it")
need("Alex Example's birthday" in open_loops.call_note(open_loops.read(tmp)), "a call after midnight names it")
os.environ["HQ_UP"] = "1"  # the morning
out = direct_line.watch(main=True, dry=True, incidents_data=[], inbox=tmp / "inbox.md")
need(("birthday", "Alex Example's birthday") in out, f"the text still comes in the morning: {out}")
need([b["title"] for b in birthdays.update(now)[0]] == ["Alex Example's birthday"], "once")
need(birthdays.update(now)[0] == [], "and not again")
os.environ.pop("HQ_UP", None)
done()
