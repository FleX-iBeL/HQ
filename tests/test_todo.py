"""The to-do list on a throwaway workspace: add, move, done, a repeating item coming back, undo, and the groceries
passed on to the lists."""
from _kit import done, need, workspace

tmp = workspace("todo")
import todo  # noqa: E402

r = todo.add("2", "Call the dentist", "", "", "", "", "a test")
need(r.get("ok"), f"add to 2: {r.get('said')}")
items = {i["title"]: i for l in todo.read()["lists"] for i in l.get("items", [])}
need("Call the dentist" in items, "the new item is on the list")
r = todo.move("dentist", "1", "a test")
need(r.get("ok"), f"move it to 1: {r.get('said')}")
lists = {l["key"]: [i["title"] for i in l.get("items", [])] for l in todo.read()["lists"]}
need("Call the dentist" in lists.get("1", []) and "Call the dentist" not in lists.get("2", []), "it moved")
r = todo.done("dentist", "", "a test")
need(r.get("ok"), f"done: {r.get('said')}")
need("Call the dentist" in (tmp / "challenges.md").read_text().split("## 7. Done")[1], "it's under Done")
todo.add("3", "Pay the rent", "", "2026-12-24", "", "", "a test")
r = todo.repeat("rent", "every month", "a test")
need(r.get("ok"), f"repeat every month: {r.get('said')}")
todo.done("rent", "", "a test")
text = (tmp / "challenges.md").read_text()
need(text.count("Pay the rent") >= 2 and "2027-01-24" in text, "done brings a repeating item back with its next date")
before = text
r = todo.undo("a test")
need(r.get("ok") and (tmp / "challenges.md").read_text() != before, f"undo puts the last change back: {r.get('said')}")
need("## Log" in (tmp / "challenges.md").read_text(), "the file keeps its shape")

# the groceries live with the lists now: add, tick and untick here go there, and the old (empty) table moves first
import lists  # noqa: E402
r = todo.add("groceries", "milk, pancakes", "", "", "", "", "a test")
g = lambda: {x["name"]: x for x in lists.read()["lists"][2]["items"]}
text = (tmp / "challenges.md").read_text()
need(set(g()) == {"milk", "pancakes"} and "| milk |" not in text and "Moved to the groceries in HQ on" in text and not todo.has_grocery_table(),
     f"add to the groceries lands in the lists, and the file's old table is replaced by a line: {r.get('said')}")
need(not any(l["kind"] in ("groceries", "grocoff") for l in todo.read()["lists"]), "the to-do list shows no groceries of its own")
lists.add("eggs", lst="groceries", under="pancakes", who="a test")
try:
    todo.tick("pancakes", "a test")
    need(False, "a recipe isn't ticked off while something under it is open")
except ValueError:
    need(g()["pancakes"]["state"] == "open", "a recipe isn't ticked off while something under it is open")
todo.tick("eggs", "a test")
r = todo.tick("pancakes", "a test")
need(g()["pancakes"]["state"] == "done", f"once everything under it is, it ticks off: {r.get('said')}")
r = todo.untick("pancakes", "a test")
need(g()["pancakes"]["state"] == "open" and g()["pancakes"]["sub"][0]["state"] == "open", f"untick brings back everything under it: {r.get('said')}")
todo.tick("milk", "a test")
r = todo.add("groceries", "milk", "", "", "", "", "a test")
need(list(g()).count("milk") == 1 and g()["milk"]["state"] == "open", f"adding a ticked-off one brings it back, not twice: {r.get('said')}")
r = todo.undo("a test")
need(r.get("ok") and g()["milk"]["state"] == "done", f"undo takes it back in the lists: {r.get('said')}")
done()
