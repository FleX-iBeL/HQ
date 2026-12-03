"""Sub-items on the to-do list, on a throwaway workspace: under another item, as deep as wanted, ticked off in place,
the count, the one time a main item shows, moving along, and what planning needs."""
import json
import os

from _kit import done, need, workspace

tmp = workspace("todosubs")
cal = tmp / "HQ" / "calendar.json"
os.environ.update(HQ_CALENDAR="0", HQ_CALENDAR_FILE=str(cal), HQ_NOW="2026-12-03T09:00:00", HQ_TODO_SWEEP="0")
os.environ.pop("HQ_CALENDAR_TODO", None)
os.environ.pop("HQ_CALENDAR_KINDS", None)
import todo  # noqa: E402

F = tmp / "challenges.md"
BY = "a test"


def lst(key):
    return next(l for l in todo.read()["lists"] if l["key"] == key)


def item(words):
    for l in todo.read()["lists"]:
        for i in l["items"]:
            if words.lower() in i["title"].lower():
                return l, i
    return None, None


def refused(fn, *a, **k):
    try:
        fn(*a, **k)
    except ValueError as e:
        return str(e)
    return ""


# ---- adding under an item, as deep as wanted
todo.add("2", "Do the tax return", "", "", "", "", BY)
r = todo.add("anything", "Collect the papers\nFill in the form\nSend it", "", "", "", "", BY, under="tax return")
need(r["ok"] and r["count"] == 3 and r["list"] == "2", f"three at once under one item, on its list: {r['said']}")
todo.add("-", "Find last year's letter", "in the blue folder", "", "", "", BY, under="Collect the papers")
l, main = item("tax return")
need(len(main["subs"]) == 3 and main["sub_open"] == 4 and main["depth"] == 0 and not main["under"],
     "the main item has three under it, four open in all")
l, deep = item("last year's letter")
need(deep["depth"] == 2 and deep["under_title"] == "Collect the papers" and "blue folder" in deep["notes"],
     "a sub-item under a sub-item, with its own notes")
need("Under: Do the tax return." in F.read_text() and "Under: Collect the papers." in F.read_text(),
     "kept in the rows' own notes, by the main item's name")
rows = [i["title"] for i in lst("2")["items"]]
need(rows == ["Do the tax return", "Collect the papers", "Find last year's letter", "Fill in the form", "Send it"],
     f"each new one sits after what's already under its main item: {rows}")

# ---- the count: every open item, the sub-items in it
need(lst("2")["open"] == 5 and sum(1 for i in lst("2")["items"] if not i["under"]) == 1,
     "one main item with four under it counts as five")

# ---- the one time a main item shows: its own plus everything open under it
need(item("letter")[1]["untimed"] and not main["untimed"] and main["sub_untimed"] == 3,
     "a main item with open sub-items isn't untimed itself; the three without one under it are counted")
todo.set_time("Fill in the form", "1h", BY)
todo.set_time("Send it", "30", BY)
todo.set_time("last year's letter", "1h30", BY)
need(item("tax return")[1]["total_minutes"] == 180 and item("tax return")[1]["total"] == "3 hours"
     and item("tax return")[1]["minutes"] is None, "three hours under it, none of its own")
need(item("Collect the papers")[1]["total_minutes"] == 90, "a sub-item with one under it adds up the same way")
todo.set_time("tax return", "2h", BY)
l, main = item("tax return")
need(main["total_minutes"] == 300 and main["total"] == "5 hours" and main["minutes"] == 120 and main["sub_untimed"] == 0,
     "its own two hours on top: one number, five hours")
need("(5 hours in all)" in todo.summary() and "{under it: " in todo.summary(), "the summary says the one number and what's under it")
need("in all 5 hours" in todo.show("tax return") and "Fill in the form (1 hour)" in todo.show("tax return"),
     "show lists what's under it")

# ---- ticking a sub-item off: it stays under its main item and drops out of the count
r = todo.done("Send it", "", BY)
l, sub = item("Send it")
need(l["key"] == "2" and sub["ticked"] == "2026-12-03 09:00" and sub["status"] == "done" and sub["under_title"] == "Do the tax return",
     f"ticked off where it is: {r['said']}")
need(lst("2")["open"] == 4 and len(lst("2")["items"]) == 5, "the count drops by one, the row stays")
need(not any("Send it" in i["title"] for i in lst("7")["items"]), "it didn't go to the done list by itself")
l, main = item("tax return")
need(main["total_minutes"] == 270 and main["sub_open"] == 3 and main["sub_done"] == 1,
     "the time left drops with it, the main item stays open")
r = todo.done("Send it", "", BY)
need("already" in r["said"], "ticking it off twice changes nothing")

# ---- a main item only once everything under it is done
why = refused(todo.done, "tax return", "", BY)
need("still has 3 open under it" in why, f"refused while something under it is open: {why}")
why = refused(todo.done, "Collect the papers", "", BY)
need("still has 1 open under it" in why, "the same one level down")
r = todo.reopen("Send it", BY)
need(not item("Send it")[1]["ticked"] and lst("2")["open"] == 5 and item("Send it")[1]["status"] == "open",
     f"open again: {r['said']}")
r = todo.undo(BY)
need(item("Send it")[1]["ticked"], f"undo takes that back: {r['said']}")

# ---- an existing item goes under another one, with what's under it, also from another list
todo.add("1", "Call the tax office", "", "2026-12-10", "", "", BY)
todo.add("-", "Find the number", "", "", "", "", BY, under="Call the tax office")
r = todo.under("Call the tax office", "tax return", BY)
l, moved = item("Call the tax office")
need(l["key"] == "2" and moved["under_title"] == "Do the tax return" and moved["deadline"] == "2026-12-10",
     f"onto its main item's list, its fields kept: {r['said']}")
l, kid = item("Find the number")
need(l["key"] == "2" and kid["under_title"] == "Call the tax office" and kid["depth"] == 2, "what was under it came along")
need(lst("1")["open"] == 1 and lst("2")["open"] == 6, "the counts follow")
why = refused(todo.under, "tax return", "Find the number", BY)
need("can't go under itself" in why, "an item can't go under something that's under it")
why = refused(todo.move, "Find the number", "3", BY)
need("moves along with it" in why, "a sub-item doesn't change lists on its own")
r = todo.under("Call the tax office", "top", BY)
l, moved = item("Call the tax office")
need(l["key"] == "2" and not moved["under"] and item("Find the number")[1]["under_title"] == "Call the tax office",
     f"a main item again, what's under it stays under it: {r['said']}")
todo.under("Call the tax office", "tax return", BY)

# ---- a rename: what's under it keeps pointing at it
todo.rename("Call the tax office", "Phone the tax office", BY)
need(item("Find the number")[1]["under_title"] == "Phone the tax office" and "Under: Phone the tax office." in F.read_text(),
     "a renamed item keeps what's under it")

# ---- order: among its own neighbours, with what's under it
todo.order("Phone the tax office", 1, BY)
rows = [i["title"] for i in lst("2")["items"]]
need(rows[:4] == ["Do the tax return", "Phone the tax office", "Find the number", "Collect the papers"],
     f"to the top of what's under its main item, its own sub-item with it: {rows}")
todo.add("2", "Water the plants", "", "", "", "", BY)
todo.order("Water the plants", 1, BY)
rows = [i["title"] for i in lst("2")["items"]]
need(rows[0] == "Water the plants" and rows[1] == "Do the tax return" and rows[2] == "Phone the tax office",
     "a main item's place is among the main items; nothing lands inside another one's sub-items")

# ---- moving the main item takes everything along
todo.move("tax return", "1", BY)
need(all(item(w)[0]["key"] == "1" for w in ("tax return", "Phone the tax", "Find the number", "Collect", "letter", "Fill in", "Send it")),
     "the whole group moved to the other list")
need(item("Send it")[1]["ticked"] and item("Fill in the form")[1]["minutes"] == 60, "ticked off and times as they were")
need(lst("1")["open"] == 7 and lst("2")["open"] == 1, "the counts follow the move")

# ---- planning: not while something open under it has no time and no estimate session
need("Find the number" in item("tax return")[1]["hold"], "the main item says what holds it")
why = refused(todo.plan_own, "tax return", "g-block", "me", "2026-12-07T10:00:00", "2026-12-07T15:00:00", "", BY)
need("can't be planned yet" in why and "Find the number" in why, f"refused: {why}")
r = todo.plan_own("Find the number", "g-est", "me", "2026-12-04T10:00:00", "2026-12-04T10:30:00", "Estimate: Find the number",
                  BY, estimate=True)
p = item("Find the number")[1]["planned"]
need(r["ok"] and p and p["estimate"] and "estimate session" in r["said"], f"its estimate session is planned: {r['said']}")
need(item("tax return")[1]["hold"] == "", "with the estimate session planned the main item can be planned")
r = todo.plan_own("tax return", "g-block", "me", "2026-12-07T10:00:00", "2026-12-07T15:00:00", "", BY)
need(r["ok"], f"the main item's block: {r['said']}")
todo.plan_own("Fill in the form", "g-sub1", "me", "2026-12-07T10:00:00", "2026-12-07T11:00:00", "", BY)
r = todo.plan_own("tax return", "g-own", "me", "2026-12-07T13:00:00", "2026-12-07T15:00:00", "", BY, own_time=True)
p = item("tax return")[1]["planned"]
need(r["ok"] and p["start"].startswith("2026-12-07T10:00") and p["own_time"]["start"].startswith("2026-12-07T13:00"),
     f"its own time is a second appointment, the block stays its plan: {r['said']}")
ev = lambda i, title, s, e, color="": {"id": i, "title": title, "start": s, "end": e, "all_day": False,
                                       "calendar": "Main", "cal": "me", "gid": i, "gcolor": color, "free": False}
cal.write_text(json.dumps({"looked": 1796000000, "events": [
    ev("box1", "Admin essentials", "2026-12-07T10:00:00", "2026-12-07T16:00:00", "11")]}), encoding="utf8")
b = {x["id"]: x for x in todo.blocks(14)}["box1"]
need(b["minutes"] == 360 and b["taken"] == 300,
     f"the block and the appointments inside it count once in the box around them ({b['taken']} of 360)")
todo.rename("Do the tax return", "Do this year's tax return", BY)
p = item("this year's tax return")[1]["planned"]
need(p and p.get("own_time"), "both links go with a new name")
r = todo.unplan("this year's tax return", BY)
need(item("this year's tax return")[1]["planned"] is None, f"unplanning takes both off: {r['said']}")

# ---- a sub-item let go leaves its main item
todo.letgo("Find the number", "it's on the letter", BY)
lg = [i for i in lst("5")["items"] if "Find the number" in i["title"]]
need(lg and "Was under: Phone the tax office." in lg[0]["notes"] and "it's on the letter" in lg[0]["notes"] and not lg[0]["under"],
     "let go: on the let-go list, on its own, the row says where it was")

# ---- everything under it done: the main item goes to the done list, with all of it
for w in ("Phone the tax", "letter", "Collect the papers", "Fill in the form"):
    todo.done(w, "", BY)
need(lst("1")["open"] == 2, "only the main item and the old one still count")
r = todo.done("this year's tax return", "", BY)
d = lst("7")
need(r["ok"] and "with the 5 under it" in r["said"], f"done with everything under it: {r['said']}")
need(d["open"] == 1 and len(d["items"]) == 6 and all(i["under"] for i in d["items"] if "tax return" not in i["title"]),
     "the done list counts it once; what was under it is still under it there")
need(lst("1")["open"] == 1 and not any("tax" in i["title"].lower() for i in lst("1")["items"]), "nothing of it left behind")
r = todo.undo(BY)
need(item("this year's tax return")[0]["key"] == "1" and lst("1")["open"] == 2, f"one undo brings the whole group back: {r['said']}")

# ---- a repeating main item comes back with what was under it, open again
todo.repeat("this year's tax return", "every year on 1 May", BY)
todo.done("this year's tax return", "", BY)
l, back = item("this year's tax return")
need(l["key"] == "1" and back["sub_open"] == 5 and back["sub_done"] == 0 and back["deadline"] == "2028-05-01",
     "it comes back for its next date with its five sub-items open again")

# ---- what the agents are told, and what the backup hands to the main
import config  # noqa: E402
import role  # noqa: E402
need("--under ITEM" in config.TODO_RULE and "open ITEM brings it back" in config.TODO_RULE
     and "under ITEM top" in config.TODO_RULE, "the to-do rule says how sub-items are kept")
need("--estimate" in config.TODO_RULE and "its own 30-minute session" in config.TODO_RULE
     and "never count toward a day's five" in config.TODO_RULE, "every untimed item its own estimate session, not one of the five")
need("--own-time" in config.TODO_RULE and "colorId" in config.TODO_RULE and "planned as one block" in config.TODO_RULE,
     "a main item with sub-items is planned as one block in its kind's colour, its own time last")
need("That session counts as one of that day's five" not in config.TODO_RULE, "the one shared estimate session is gone")
need({"under", "open"} <= role.WRITES["todo"], "the backup hands the new changes to the main")
cal.write_text(json.dumps({"looked": 1796000000, "events": [
    ev("box1", "Admin essentials", "2026-12-07T10:00:00", "2026-12-07T16:00:00", "11")]}), encoding="utf8")
need("colorId 11" in todo.blocks_text(14), "blocks says each box's colour, for the main item's block")

# ---- an old list without sub-items reads as before
need(item("Read a book")[1]["untimed"] and not item("Read a book")[1]["subs"] and item("Read a book")[1]["total_minutes"] == 0,
     "an item on its own is as it was")

done()
