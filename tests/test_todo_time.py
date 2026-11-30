"""The time a to-do item takes, and what planning a week into the time boxes needs, on a throwaway workspace."""
import json
import os

from _kit import done, need, workspace

tmp = workspace("todotime")
cal = tmp / "HQ" / "calendar.json"
os.environ.update(HQ_CALENDAR="0", HQ_CALENDAR_FILE=str(cal), HQ_NOW="2026-12-03T09:00:00",
                  HQ_TODO_SWEEP="0")
os.environ.pop("HQ_CALENDAR_TODO", None)
os.environ.pop("HQ_CALENDAR_KINDS", None)
import todo  # noqa: E402

F = tmp / "challenges.md"


def item(words):
    for l in todo.read()["lists"]:
        for i in l["items"]:
            if words.lower() in i["title"].lower():
                return l, i
    return None, None


# typing forms and how they show
for typed, mins in [("45", 45), ("45 min", 45), ("45m", 45), ("1.5h", 90), ("1,5 uur", 90), ("1h30", 90),
                    ("1h 30m", 90), ("1:30", 90), ("2 hours", 120), ("1 hour 30", 90), ("1 hour and 30 minutes", 90),
                    ("half an hour", 30), ("90", 90)]:
    got = None
    try:
        got = todo.parse_time(typed)
    except ValueError:
        pass
    need(got == mins, f"{typed!r} is {mins} minutes (got {got})")
for m, words in [(45, "45 min"), (60, "1 hour"), (90, "1 hour 30"), (120, "2 hours"), (135, "2 hours 15")]:
    need(todo.time_words(m) == words, f"{m} minutes shows as {words!r}")
for bad in ("soon", "0", "30 hours"):
    try:
        todo.parse_time(bad)
        need(False, f"{bad!r} is refused")
    except ValueError:
        need(True, f"{bad!r} is refused")

# the not-timed mark, set, change, off
todo.add("2", "Sort the receipts", "keep the old ones", "", "", "", "a test")
l, i = item("receipts")
need(i["untimed"] and i["minutes"] is None and i["time"] == "", "an item without a time is marked not timed yet")
need(not item("Read a book")[1]["minutes"] and item("Read a book")[1]["untimed"], "an old item is not timed yet too")
r = todo.set_time("receipts", "1.5h", "a test")
l, i = item("receipts")
need(r["ok"] and i["minutes"] == 90 and i["time"] == "1 hour 30" and not i["untimed"], f"set: {r['said']}")
need("Time: 1 hour 30. keep the old ones" in F.read_text(), "kept in its notes, before its own words")
todo.set_time("receipts", "45", "a test")
need(item("receipts")[1]["minutes"] == 45 and F.read_text().count("Time: ") == 1, "changed, one time only")
todo.repeat("receipts", "every month", "a test")
need(item("receipts")[1]["repeats"] == "every month on the 3rd" and item("receipts")[1]["minutes"] == 45,
     "a repeat rule and the time live side by side")
todo.set_time("receipts", "off", "a test")
l, i = item("receipts")
need(i["minutes"] is None and i["untimed"] and i["repeats"] and "keep the old ones" in i["notes"],
     "off takes only the time off; the rule and the notes stay")
r = todo.undo("a test")
need(item("receipts")[1]["minutes"] == 45, f"undo puts the time back: {r['said']}")
need("(45 min)" in todo.summary() and "time: 45 min" in todo.show("receipts"), "summary and show say it")
need("(not timed yet)" in todo.summary(), "summary marks what isn't timed")

# it survives a rename, a move, a repeating item coming back, done and let go
todo.rename("receipts", "Sort all the receipts", "a test")
need(item("all the receipts")[1]["minutes"] == 45, "survives a rename")
todo.move("all the receipts", "1", "a test")
l, i = item("all the receipts")
need(l["key"] == "1" and i["minutes"] == 45, "survives a move")
todo.done("all the receipts", "", "a test")
lists = todo.read()["lists"]
back = [i for l in lists if l["kind"] not in ("done",) for i in l["items"] if "receipts" in i["title"]]
gone = [i for l in lists if l["kind"] == "done" for i in l["items"] if "receipts" in i["title"]]
need(back and back[0]["minutes"] == 45, "a repeating item comes back with its time")
need(gone and gone[0]["minutes"] == 45 and not gone[0]["untimed"], "the done row keeps it, not marked")
todo.add("3", "Book the boiler check", "", "", "", "", "a test")
todo.set_time("boiler", "20 min", "a test")
todo.letgo("boiler", "the landlord does it", "a test")
lg = [i for l in todo.read()["lists"] if l["kind"] == "letgo" for i in l["items"] if "boiler" in i["title"]]
need(lg and lg[0]["minutes"] == 20 and "landlord" in lg[0]["notes"], "let go keeps it next to the why")
try:
    todo.set_time("boiler", "1h", "a test")
    need(False, "a let-go item takes no time")
except ValueError:
    need(True, "a let-go item takes no time")

# blocks: kind, length, taken, the day's labels; a planned item's own appointment is no box
ev = lambda i, title, s, e, color="", allday=False, gid=None: {
    "id": i, "title": title, "start": s, "end": e, "all_day": allday, "calendar": "Main", "cal": "me",
    "gid": gid or i, "gcolor": color, "free": False}
events = [
    ev("lab1", "Admin day", "2026-12-07", "2026-12-08", allday=True),
    ev("box1", "Admin essentials", "2026-12-07T10:00:00", "2026-12-07T12:00:00", "11"),
    ev("box2", "Money makers", "2026-12-07T13:00:00", "2026-12-07T15:00:00", "5"),
    ev("box3", "Not set yet", "2026-12-08T10:00:00", "2026-12-08T11:00:00", "8"),
]
cal.write_text(json.dumps({"looked": 1796000000, "events": events}), encoding="utf8")
bs = {b["id"]: b for b in todo.blocks(14)}
need(bs["box1"]["kind"] == "admin" and bs["box1"]["kind_name"] == "Admin essentials", "a box's kind comes from its colour")
need(bs["box1"]["minutes"] == 120 and bs["box1"]["taken"] == 0, "its length, nothing taken yet")
need(bs["box2"]["kind"] == "money" and bs["box3"]["kind"] == "template", "the other kinds, and a template")
need("lab1" not in bs, "an all-day label isn't a box")
days = {d["day"]: d["labels"] for d in todo.read()["days"]}
need(days.get("2026-12-07") == ["Admin day"] and days.get("2026-12-08") == [], "each day says its labels")

# linking to an appointment just made, before HQ's copy of the calendar has read it
todo.add("2", "Pay the water bill", "", "", "", "", "a test")
todo.set_time("water", "30 min", "a test")
r = todo.plan_own("water", "g-new-1", "me", "2026-12-07T10:00:00", "2026-12-07T10:30:00", "", "a test")
need(r["ok"], f"linked to its new appointment: {r['said']}")
p = item("water")[1]["planned"]
need(p and p["own"] and p["start"].startswith("2026-12-07T10:00") and p["seen"] is None,
     "planned shows its time from the link, not as gone, while the calendar hasn't read it")
bs = {b["id"]: b for b in todo.blocks(14)}
need(bs["box1"]["taken"] == 30, "its minutes count as taken in the box around it at once")
txt = todo.blocks_text(14)
need("Admin essentials" in txt and "120 min, 30 taken" in txt and "the day's label: Admin day" in txt, "blocks_text says it")
# the next read of the calendar shows the new appointment, in the same colour as the box
import agenda  # noqa: E402
new_id = agenda._event_id("someone@example.com", "g-new-1")  # read under the calendar's full id, not "me"
events.append({**ev(new_id, "Pay the water bill", "2026-12-07T10:00:00", "2026-12-07T10:30:00", "11", gid="g-new-1"),
               "cal": "someone@example.com"})
cal.write_text(json.dumps({"looked": 1796100000, "events": events}), encoding="utf8")
bs = {b["id"]: b for b in todo.blocks(14)}
need(new_id not in bs, "a planned item's own appointment isn't a box, even in a box's colour (matched by its id)")
need(bs["box1"]["taken"] == 30, "still counted once as taken")
p = item("water")[1]["planned"]
need(p and p["seen"] is True and p["id"], "the link finds the appointment in the new read")
try:
    todo.plan("Read a book", new_id, "a test")
    need(False, "nothing else can be planned into an item's own appointment")
except ValueError:
    need(True, "nothing else can be planned into an item's own appointment")
r = todo.plan("Read a book", "box1", "a test")
need(r["ok"], "a box still takes an item the old way")
r = todo.unplan("water", "a test")
need("stays in the calendar" in r["said"], f"unplan says its appointment stays: {r['said']}")
bs = {b["id"]: b for b in todo.blocks(14)}
need(bs["box1"]["taken"] == 0, "unplanned, its minutes aren't taken any more")
todo.undo("a test")
need(item("water")[1]["planned"] and {b["id"]: b for b in todo.blocks(14)}["box1"]["taken"] == 30,
     "undo puts the link back")
try:
    todo.plan_own("water", "g2", "me", "2026-12-07T11:00:00", "2026-12-07T10:00:00", "", "a test")
    need(False, "an end before the start is refused")
except ValueError:
    need(True, "an end before the start is refused")
done()
