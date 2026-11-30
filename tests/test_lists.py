"""The bucketlist and the wishlist, checked on a throwaway folder: python3 tests/test_lists.py (no Claude, no network).

The engine (add, sub-items as deep as wanted, the totals, links, the time goal, done, let go, move, under, delete,
undo), an old wishlist in the to-do file moving over by itself, whole, with the old table gone after, the groceries
(their old tables moving over whole, a recipe with its ingredients under it, the tick rule on all three lists, untick
with everything under it, bring back instead of twice, undo), what a call may and may not run, and the rule the agents
get."""
import json
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent / "app"  # the app's modules
tmp = Path(tempfile.mkdtemp(prefix="hq-lists-test-"))
(tmp / "HQ").mkdir()
(tmp / "challenges.md").write_text("""# Challenges

## 1. Important, not urgent

| Challenge | Type | Deadline | Status | In calendar | Added | Notes |
|---|---|---|---|---|---|---|
| Read a book | active | | open | | 2026-10-05 | |

## Log

- 2026-10-05 10:00: started.
""", encoding="utf8")
os.environ.update(HQ_FOLDER=str(tmp), HQ_WORKSPACE=str(tmp), HQ_ROLE_HERE="1", HQ_UNDER_TEST="1",
                  HQ_LISTS_UNDO=str(tmp / "lists-undo.json"), HQ_TODO_UNDO=str(tmp / "todo-undo.json"),
                  HQ_LISTS_TODAY="2026-11-26")
os.environ.pop("HQ_LISTS", None)
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "routine"))
import lists  # noqa: E402

fails = []


def need(ok, what):
    print(("ok   " if ok else "FAIL ") + what)
    if not ok:
        fails.append(what)


def run(*a):
    return lists.run(list(a))


# the engine
need(run()[1].count("nothing on it yet") == 3, "a fresh HQ has three empty lists and no file")
need(not (tmp / "HQ" / "lists.json").exists(), "reading makes no file")
need(run("add", "Road trip", "--kind", "experience", "--goal", "2028", "--score", "5", "--why", "freedom", "--by", "test")[0] == 0, "add with a kind, a time goal and a score")
run("add", "Licence", "--under", "road trip", "--price", "2.500", "--hours", "40", "--kind", "service")
run("add", "Flights", "--under", "L1", "--price", "1800")
run("add", "Car", "--under", "L1", "--price", "900", "--link", "example.com/cars")
run("add", "Insurance", "--under", "car", "--price", "30", "--every", "month")
run("add", "Deep one", "--under", "insurance", "--price", "12,50", "--every", "year")
run("done", "flights")
d = lists.read()
top = d["lists"][0]["items"][0]
need(top["totals"] == {"once": 5200, "month": 30, "year": 12.5, "left": 3400, "hours": 40, "subs": 5, "subs_done": 1},
     f"the main item adds up everything under it, four levels deep: {top['totals']}")
need(top["sub"][2]["sub"][0]["sub"][0]["name"] == "Deep one", "a sub-item of a sub-item of a sub-item")
need(top["sub"][2]["links"] == ["https://example.com/cars"], "a link without https gets it")
run("drop", "licence")
need(lists.read()["lists"][0]["items"][0]["totals"]["once"] == 2700, "a let-go sub-item no longer counts")
run("open", "licence")
need(run("set", "L1", "price", "abc")[0] == 1 and run("set", "L1", "goal", "next year")[0] == 1 and run("set", "L1", "score", "9")[0] == 1,
     "a price, a time goal and a score that make no sense are refused in plain words")
need(run("set", "L1", "goal", "2028-06")[0] == 0 and lists.read()["lists"][0]["items"][0]["by"] == "2028-06", "the time goal takes a month")
need(run("set", "L1", "notes", "West coast")[0] == 0 and run("set", "L1", "notes", "")[0] == 0, "notes set and cleared")
need(run("link", "L1", "https://a.example")[0] == 0 and run("unlink", "L1", "1")[0] == 0, "a link on and off")
run("add", "Gym", "--price", "35", "--every", "month")
need(lists.read()["lists"][0]["totals"]["month"] == 65, "the whole list adds up")
need("place 1 of 2" in run("move", "gym", "top")[1], "an item moves among its neighbours")
need(run("under", "insurance", "top")[0] == 0 and len(lists.read()["lists"][0]["items"]) == 3, "a sub-item becomes a main item")
need(run("under", "L1", "flights")[0] == 1, "an item can't go under its own sub-item")
need(run("under", "insurance", "car")[0] == 0, "and back under another")
code, said = run("delete", "L1")
need(code == 0 and "5 under it" in said and len(lists.read()["lists"][0]["items"]) == 1, "delete takes everything under it")
need(run("undo")[0] == 0 and len(lists.read()["lists"][0]["items"]) == 2, "undo brings it back")
need(run("undo")[0] == 1, "one undo, not two")
need(run("show", "L1")[1].count("\n") > 5 and "€5,200" in run("show", "L1")[1], "show says the item with its totals")
run("add", "Car", "--list", "wish")
need(run("show", "car")[0] == 1 and run("show", "car", "--list", "wish")[0] == 0, "a name on both lists asks which, --list answers")
run("delete", "car", "--list", "wish")

# an old wishlist in the to-do file: it moves over by itself, whole, and the old table goes
import todo  # noqa: E402
run("add", "Headphones", "--list", "wish", "--notes", "The old ones are worn out.")  # one already on the new list
todo_file = tmp / "challenges.md"
todo_file.write_text(todo_file.read_text(encoding="utf8").replace(
    "| Read a book | active | | open | | 2026-10-05 | |", "| Read a book | active | | open | | 2026-10-05 | |\n| Hang the lamp | active | | open | | 2026-10-06 | |").replace("## Log\n", """## Shopping wishlist

Things to buy.

| Item | Type | When | Status | Added | Notes |
|---|---|---|---|---|---|
| A lamp | | | open | 2026-10-09 | [Link](https://example.com/lamp) |
| Headphones | passive | when there's money | on hold | 2026-10-05 | The old ones are worn out. |

## Details in my own words

**Headphones.** They broke in March.

**Book.** A paragraph about reading, not about a lamp.

**Lamp.** Loosely about lamps.

## Log
"""), encoding="utf8")
need(todo.has_wish_table() and any(l["kind"] == "wish" for l in todo.read()["lists"]), "before: the to-do file has its own wishlist")
run("wish")  # any look at the lists
w = lists.read()["lists"][1]["items"]
need([i["name"] for i in w] == ["Headphones", "A lamp"], "every wish is on the wishlist, none twice")
need(w[1]["links"] == ["https://example.com/lamp"] and w[1]["notes"] == "" and w[1]["added"] == "2026-10-09",
     "a link in the notes becomes a link, the date is kept, and a paragraph that also names another item stays out")
h = w[0]["notes"]
need("reading" not in h and h.count("worn out") == 1 and "When: when there's money" in h and "Status: on hold" in h and "Type: passive" in h
     and "They broke in March" in h, "one already there is filled in with everything the old row had: " + h.replace("\n", " / "))
text = todo_file.read_text(encoding="utf8")
need("| A lamp |" not in text and "| Headphones |" not in text and "Things to buy." not in text and not todo.has_wish_table(),
     "the old table is gone from the to-do file")
need("## Shopping wishlist" in text and "Moved to the wishlist in HQ on" in text and "the wishlist moved to the wishlist in HQ (2 wishes)" in text,
     "the file says where the wishes went, and its log has the line")
need("They broke in March" in text and "| Read a book |" in text, "the rest of the file is as it was")
need(not any(l["kind"] == "wish" for l in todo.read()["lists"]), "the to-do list has no wishlist of its own any more")
need("Nothing to move" in run("import-wish")[1] and len(lists.read()["lists"][1]["items"]) == 2, "a second time moves nothing twice")
need(run("undo")[0] == 1 and len(lists.read()["lists"][1]["items"]) == 2, "the move can't be undone from the lists (the old table is gone)")
r = todo.add("wishlist", "A kettle", by="test")
need("wishlist" in r["said"].lower() and lists.read()["lists"][1]["items"][-1]["name"] == "A kettle"
     and "kettle" not in todo_file.read_text(encoding="utf8"), "a wish added through the to-do script lands on the wishlist")
need(lists.read()["moved"].get("wish") == "2026-11-26", "the app is told the wishlist moved")

# the tick rule on the bucketlist and the wishlist: done only once everything under it is done or let go
run("add", "Holiday", "--by", "test")
run("add", "Book the flat", "--under", "holiday")
run("add", "Pack", "--under", "holiday")
code, said = run("done", "holiday")
need(code == 1 and "can't be done yet" in said and "Book the flat" in said and "Pack" in said, f"done is refused while something under it is open: {said}")
need(lists.read()["lists"][0]["items"][-1]["state"] == "open", "and nothing changed")
run("done", "book the flat")
run("drop", "pack")
need(run("done", "holiday")[0] == 0, "a let-go one under it doesn't hold it up")
code, said = run("open", "book the flat")
h = lists.read()["lists"][0]["items"][-1]
need(code == 0 and h["state"] == "open" and "Holiday is open again too" in said, f"opening one under a done item opens that item too: {said}")
need(h["sub"][0]["state"] == "open" and h["sub"][1]["state"] == "dropped", "the rest under it stays as it was")
run("done", "book the flat")
run("done", "holiday")
code, said = run("add", "Insurance", "--under", "holiday")
need(code == 0 and lists.read()["lists"][0]["items"][-1]["state"] == "open", f"something new under a done item opens it again: {said}")
run("add", "Desk lamp", "--list", "wish")
run("add", "Bulb", "--list", "wish", "--under", "desk lamp")
need(run("done", "desk lamp")[0] == 1, "the same rule on the wishlist")

# the groceries: the old tables in the to-do file move over by themselves, whole, ticked-off ones too
text = todo_file.read_text(encoding="utf8")
todo_file.write_text(text.replace("## Log\n", """## Groceries

| Item | How often | Last bought | Notes | Shop |
|---|---|---|---|---|
| Milk | every week | 2026-11-20 | the oat one | market |
| Pancakes | | | | |
| Bread | | | | |

## Groceries ticked off

Ticked off in the app or on a call; tick one back on to put it on the groceries again.

| Item | How often | Last bought | Notes | Shop |
|---|---|---|---|---|
| Eggs | | 2026-11-27 | for the cake | |
| Butter | | 2026-11-25 | | |

## Log
""", 1), encoding="utf8")
need(todo.has_grocery_table() and len(todo.grocery_rows()) == 5, "before: the to-do file has its own groceries, five rows")
os.environ["HQ_LISTS_SAFETY"] = str(tmp / "safety")
run("groceries")  # any look at the lists
g = lists.read()["lists"][2]
names = [i["name"] for i in g["items"]]
need(g["key"] == "groceries" and names == ["Milk", "Pancakes", "Bread", "Eggs", "Butter"], f"every grocery is there, in its order, none twice: {names}")
m = g["items"][0]
need(m["often"] == "every week" and m["bought"] == "2026-11-20" and m["notes"] == "the oat one\nShop: market" and m["state"] == "open",
     "a row keeps how often, last bought, its notes and every other column")
e = g["items"][3]
need(e["state"] == "done" and e["bought"] == "2026-11-27" and e["notes"] == "for the cake" and g["items"][4]["state"] == "done",
     "a ticked-off row is ticked off, with its last bought")
text = todo_file.read_text(encoding="utf8")
need("| Milk |" not in text and "| Eggs |" not in text and "## Groceries ticked off" not in text and not todo.has_grocery_table(),
     "the old tables are gone from the to-do file")
need("## Groceries" in text and "Moved to the groceries in HQ on" in text and "(5 items, 2 of them ticked off)" in text,
     "the file says where the groceries went, and its log has the line")
need("| Read a book |" in text and "They broke in March" in text, "the rest of the file is as it was")
need(any(f.name.endswith("challenges.md") and "| Milk |" in f.read_text() for f in (tmp / "safety").iterdir()),
     "a copy of the to-do file from before the move is kept")
need(not any(l["kind"] in ("groceries", "grocoff") for l in todo.read()["lists"]) and lists.read()["moved"].get("groceries"),
     "the to-do list has no groceries of its own any more, and the app is told they moved")
need("Nothing to move" in run("import-groceries")[1] and len(lists.read()["lists"][2]["items"]) == 5, "a second time moves nothing twice")
# as if the first move was cut off after the lists were written: the same rows again only fill in
todo_file.write_text(todo_file.read_text(encoding="utf8").replace("## Log\n", """## Groceries ticked off

| Item | How often | Last bought | Notes |
|---|---|---|---|
| Milk | every week | 2026-11-20 | the oat one |

## Log
""", 1), encoding="utf8")
need(todo.take_groceries(expect={"something else"}) == -2 and todo.has_grocery_table(), "a table with a row not moved yet stays")
run("groceries")
need(len(lists.read()["lists"][2]["items"]) == 5 and not todo.has_grocery_table(), "moved again, nothing twice, and the table goes")

# a recipe with its ingredients under it; the tick rule; untick with everything under it
code, said = run("add", "flour, eggs, milk", "--under", "pancakes", "--by", "test")
pan = lambda: next(x for x in lists.read()["lists"][2]["items"] if x["name"] == "Pancakes")
need(code == 0 and [x["name"] for x in pan()["sub"]] == ["flour", "eggs", "milk"], f"several at once under a recipe give one each: {said}")
code, said = run("tick", "pancakes")
need(code == 1 and "can't be ticked off yet" in said and pan()["state"] == "open", f"a recipe isn't ticked off while something under it is open: {said}")
run("tick", "flour")
need("More than one" in run("tick", "eggs")[1], "a name that fits two (the eggs on the list and under the recipe) asks which")
run("tick", pan()["sub"][1]["id"])
need(pan()["state"] == "open" and pan()["sub"][0]["state"] == "done", "ticking what's under it doesn't tick the recipe; a ticked one stays under it")
run("tick", pan()["sub"][2]["id"])
need(pan()["state"] == "open" and pan()["totals"]["subs_done"] == 3, "the last one ticked: the recipe stays open, and can be ticked now")
code, said = run("tick", "pancakes")
need(code == 0 and pan()["state"] == "done" and pan()["bought"] == "2026-11-26", f"then it ticks off, with its last bought: {said}")
code, said = run("untick", "pancakes")
need(code == 0 and pan()["state"] == "open" and all(x["state"] == "open" for x in pan()["sub"]) and "with the 3 under it" in said,
     f"unticking the recipe brings everything under it back: {said}")
need(lists.read()["lists"][2]["items"][-1]["name"] == "Pancakes", "back at the end of the list, as the old ticked-off list did")
for x in pan()["sub"]:
    lists.run(["tick", x["id"]])
run("tick", "pancakes")
code, said = lists.run(["untick", pan()["sub"][1]["id"]])
need(code == 0 and pan()["state"] == "open" and pan()["sub"][1]["state"] == "open" and pan()["sub"][0]["state"] == "done"
     and "Pancakes is open again too" in said, f"unticking one under a ticked recipe opens the recipe too: {said}")

# bring back instead of twice
before = len(lists.read()["lists"][2]["items"])
code, said = run("add", "eggs, Milk, apples", "--list", "groceries")
gi = lists.read()["lists"][2]["items"]
need(code == 0 and len(gi) == before + 1 and [x["name"] for x in gi].count("Eggs") == 1 and "back on: Eggs" in said and "Already there: Milk" in said,
     f"one ticked off comes back, one on already stays, a new one is added: {said}")
need(next(x for x in gi if x["name"] == "Eggs")["state"] == "open", "the one brought back is open again")
n = len(gi)
need(run("undo")[0] == 0 and len(lists.read()["lists"][2]["items"]) == n - 1, "undo takes the add back")

# the groceries through the to-do script, as the agents and older pages do it
r = todo.add("groceries", "rice, butter", by="an agent")
gi = lists.read()["lists"][2]["items"]
need("back on: Butter" in r["said"] and [x["name"] for x in gi].count("Butter") == 1 and "rice" in [x["name"] for x in gi]
     and "rice" not in todo_file.read_text(encoding="utf8"), f"add to the groceries lands on the groceries, bringing back what's ticked off: {r['said']}")
r = todo.tick("rice", by="an agent")
need("ticked off" in r["said"] and next(x for x in lists.read()["lists"][2]["items"] if x["name"] == "rice")["state"] == "done", "tick goes there too")
r = todo.undo("an agent")
need(r["ok"] and next(x for x in lists.read()["lists"][2]["items"] if x["name"] == "rice")["state"] == "open", f"and the agent's undo takes it back there: {r['said']}")
todo.tick("rice", by="an agent")
need("back on the groceries" in todo.untick("rice", by="an agent")["said"], "untick too")
try:
    todo.tick("pancakes", by="an agent")
    need(False, "the to-do script keeps the tick rule")
except ValueError as e:
    need("can't be ticked off yet" in str(e), "the to-do script keeps the tick rule")
need("Groceries:" in todo.summary() and "Pancakes" in todo.summary(), "the to-do summary still names the groceries")
sys.path.insert(0, str(HERE.parent / "routine"))
import briefing  # noqa: E402
need(any("Pancakes" in x for x in briefing._groceries(tmp / "HQ" / "lists.json")), "the agents' briefing reads the groceries from here")

# what a call may run, and what the agents are told
sys.path.insert(0, str(HERE.parent / "routine"))
import policy  # noqa: E402
pol = policy.Policy(folder=tmp)
script = HERE / "lists.py"


def may(cmd):
    return pol.decide("Bash", {"command": cmd}).verdict


ok = [may(f'python3 "{script}"'), may(f'python3 "{script}" add "A trip" --price 100'), may(f'python3 "{script}" done L1'),
      may(f'python3 "{script}" groceries'), may(f'python3 "{script}" tick milk'), may(f'python3 "{script}" untick L2')]
no = [may(f'python3 "{script}" delete L1'), may(f'python3 "{script}" import-wish'), may(f'python3 "{script}" import-groceries')]
need(all(x == policy.ALLOW for x in ok), f"a call reads, adds and ticks off without a yes: {ok}")
need(all(x == policy.DENY for x in no), f"a call never deletes for good or brings the old list over: {no}")
need(may(f"echo x > {tmp}/HQ/lists.json") != policy.ALLOW and pol.decide("Write", {"file_path": str(tmp / "HQ" / "lists.json"), "content": "x"}).verdict != policy.ALLOW,
     "the lists file isn't written past its script")
import config  # noqa: E402
need("untick ITEM" in config.LISTS_RULE and "ticked off comes back" in config.TODO_RULE, "the rules tell the agents about recipes and bringing back")
need("lists.py" in config.GAMES_RULE and config.GAMES_RULE in config.VOICE_RULES and "{" not in config.LISTS_RULE.replace("{HQ}", "").replace("{user}", ""),
     "calls get the lists rule")
import role  # noqa: E402
need("delete" in role.WRITES["lists"] and role.SCRIPTS["lists"].endswith("app/lists.py") and "HQ/lists.json" in role.ONE_WRITER,
     "on the backup a change goes to the main, which is the only writer")
need(set(lists.WRITES) == set(role.WRITES["lists"]), "the script and the hand-over agree on what a change is")

print()
print("FAILED: " + "; ".join(fails) if fails else "All passed.")
sys.exit(1 if fails else 0)
