"""Changing a to-do item after it was made: its notes, its deadline, active or passive and who it's for, on a
throwaway workspace. Also: a call may run these, the backup hands them to the main, and the agents are told."""
import json
import os
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

from _kit import APP, done, need, workspace

tmp = workspace("todoedit")
os.environ.update(HQ_CALENDAR="0", HQ_NOW="2026-12-09T17:00:00", HQ_TODO_SWEEP="0")
import todo  # noqa: E402

F = tmp / "challenges.md"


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


# ---- notes: add keeps what's there, replace only when asked, off --replace empties ----
todo.add("1", "Sleep early", notes="Wake at 9 first.", by="a test")
todo.set_time("Sleep early", "30 min", by="a test")
todo.repeat("Sleep early", "every week", by="a test")
r = todo.set_notes("Sleep early", "Mornings: reading, yoga, piano.", by="Pepper, on a call")
_, it = item("Sleep early")
need(r["ok"] and "Wake at 9 first." in it["notes"] and "Mornings: reading, yoga, piano." in it["notes"],
     f"added to the notes, what was there stays: {it['notes']}")
need(it["minutes"] == 30 and it["repeats"] == "every week", "its time and its repeat are untouched")
need("Sleep early: added to its notes" in F.read_text() and "(Pepper, on a call)" in F.read_text(),
     "the log says what and who")
again = todo.set_notes("Sleep early", "Mornings: reading, yoga, piano.", by="a test")
need("already" in again["said"] and F.read_text().count("Mornings: reading, yoga, piano.") == 2,
     "the same words twice aren't added twice (once in the row, once in the log)")
u = todo.undo("Pepper, on a call")
_, it = item("Sleep early")
need(u["ok"] and "Mornings" not in it["notes"] and "Wake at 9 first." in it["notes"], "undo takes the added words back")

todo.set_notes("Sleep early", "A link: https://example.com/sleep", by="a test")
todo.set_notes("Sleep early", "Only this now.", replace=True, by="a test")
_, it = item("Sleep early")
need("Only this now." in it["notes"] and "Wake at 9" not in it["notes"] and "example.com" not in it["notes"],
     f"replace puts the new words in their place: {it['notes']}")
need(it["minutes"] == 30 and it["repeats"] == "every week", "replace keeps the time and the repeat")
todo.set_notes("Sleep early", "off", replace=True, by="a test")
_, it = item("Sleep early")
need(it["minutes"] == 30 and it["repeats"] == "every week" and "Only this" not in it["notes"],
     f"off with replace empties the notes, the time and the repeat stay: {it['notes']}")
need("no notes" in todo.set_notes("Sleep early", "off", replace=True)["said"], "emptying empty notes changes nothing")
need(refused(todo.set_notes, "Sleep early", "off"), "off without replace is refused: nothing is emptied by accident")
need("time ITEM" in refused(todo.set_notes, "Sleep early", "Time: 2 hours."),
     "what the list keeps in the notes itself is refused there, with the command for it")
need("repeat ITEM" in refused(todo.set_notes, "Sleep early", "Repeats: daily."), "a repeat too")

# ---- line breaks: a list in the notes stays a list, in the file one row ----
todo.add("1", "Mornings", by="a test")
todo.set_time("Mornings", "45", by="a test")
todo.repeat("Mornings", "every week", by="a test")
todo.set_notes("Mornings", "Ideas:\\n- Reading\n- **Yoga**, slow\n\n\n\nA link: https://example.com/x  ", by="a test")
_, it = item("Mornings")
row = next(l for l in F.read_text().splitlines() if l.startswith("| Mornings "))
need("Ideas:<br>- Reading<br>- **Yoga**, slow<br><br>A link: https://example.com/x |" in row,
     f"a real new line and a typed \\n both stay, as <br> in the one row; empty lines are at most one: {row}")
need(it["note"] == "Ideas:\n- Reading\n- **Yoga**, slow\n\nA link: https://example.com/x",
     f"the app gets the notes with their new lines, without the time and the repeat: {it['note']!r}")
need(it["minutes"] == 45 and it["repeats"] == "every week" and it["notes"].startswith("Time: 45 min. Repeats: every week. Ideas:\n"),
     "the time and the repeat still read as before")
todo.set_notes("Mornings", "Later: piano", by="a test")
_, it = item("Mornings")
need(it["note"].endswith("https://example.com/x\n\nLater: piano") and it["minutes"] == 45 and it["repeats"] == "every week",
     f"words added to laid-out notes start after an empty line: {it['note']!r}")
todo.set_field("Mornings", "for", "Sam", by="a test")
_, it = item("Mornings")
need(it["note"].endswith("Later: piano\n\nFor: Sam."), f"what else HQ keeps in the notes follows on a last line of its own: {it['note']!r}")
need("- Reading\n    - **Yoga**" in todo.show("Mornings"), "an agent reads the notes with their lines too")
todo.set_notes("Mornings", "One line now.", replace=True, by="a test")
_, it = item("Mornings")
need(it["note"] == "One line now. For: Sam." and it["minutes"] == 45, f"back to one line, as before: {it['note']!r}")
todo.add("1", "Made with a list", notes="Buy:\n- nails\n- glue", by="a test")
_, it = item("Made with a list")
need(it["note"] == "Buy:\n- nails\n- glue", "notes given when an item is made keep their lines too")
_, old_one = item("Sleep early")
need("\n" not in old_one["note"] and "Time:" not in old_one["note"], "notes on one line show as they always did")
todo.done("Mornings", by="a test")
need(todo.undo("a test")["ok"] and item("Mornings")[1]["minutes"] == 45, "done and back: the row survives its line breaks")
todo.letgo("Mornings", "enough", by="a test")
todo.letgo("Made with a list", "enough", by="a test")

# ---- under another item: the notes change, it stays under its main item ----
todo.add("2", "Bedroom curtains", by="a test")
todo.add("-", "Measure the window", by="a test", under="Bedroom curtains")
todo.set_notes("Measure the window", "Twice, the frame is odd.", by="a test")
_, sub = item("Measure the window")
need(sub["under_title"] == "Bedroom curtains" and "Twice, the frame is odd." in sub["notes"],
     "a sub-item's notes change and it stays under its main item")
todo.set_notes("Measure the window", "New words.", replace=True, by="a test")
_, sub = item("Measure the window")
need(sub["under_title"] == "Bedroom curtains" and "New words." in sub["notes"] and "Twice" not in sub["notes"],
     "replacing a sub-item's notes keeps it under its main item")
_, main = item("Bedroom curtains")
need(len(main["subs"]) == 1, "and the main item still holds it")

# ---- deadline, type, for: in the list's column, or in the notes where the list has none ----
todo.set_field("Bedroom curtains", "deadline", "2026-12-20", by="a test")
todo.set_field("Bedroom curtains", "type", "Passive", by="a test")
_, it = item("Bedroom curtains")
need(it["deadline"] == "2026-12-20" and it["type"] == "passive", f"the deadline and the type are set: {it['deadline']} {it['type']}")
todo.set_field("Bedroom curtains", "for", "Sam", by="a test")
_, it = item("Bedroom curtains")
need("For: Sam." in it["notes"], f"who it's for goes in the notes on a list without that column: {it['notes']}")
todo.set_field("Bedroom curtains", "for", "Alex", by="a test")
_, it = item("Bedroom curtains")
need("For: Alex." in it["notes"] and "Sam" not in it["notes"], "changed, not added twice")
todo.set_notes("Bedroom curtains", "Blackout ones.", replace=True, by="a test")
_, it = item("Bedroom curtains")
need("For: Alex." in it["notes"] and "Blackout ones." in it["notes"], "replacing the notes keeps who it's for")
todo.set_field("Bedroom curtains", "for", "off", by="a test")
_, it = item("Bedroom curtains")
need("For:" not in it["notes"] and "Blackout ones." in it["notes"], "off takes it off, the notes stay")
todo.add("0", "Send the workshop", by="a test")
todo.set_field("Send the workshop", "for", "Mum", by="a test")
_, it = item("Send the workshop")
need(it["for"] == "Mum" and "For:" not in it["notes"], "on a list with that column it goes in the column")
todo.set_field("Bedroom curtains", "deadline", "off", by="a test")
todo.set_field("Bedroom curtains", "type", "off", by="a test")
_, it = item("Bedroom curtains")
need(it["deadline"] == "" and it["type"] == "", "off takes the deadline and the type off")
need("already" in todo.set_field("Send the workshop", "for", "Mum")["said"], "the same again changes nothing")
need(refused(todo.set_field, "Bedroom curtains", "type", "urgent"), "a type is active or passive")
todo.set_field("Send the workshop", "deadline", "2026-12-24", by="Donna, on a call")
u = todo.undo("Donna, on a call")
_, it = item("Send the workshop")
need(u["ok"] and it["deadline"] == "", "undo takes a deadline back")

# ---- only an open item: what's done, let go or ticked off stays as it is ----
todo.done("Measure the window", by="a test")
need("ticked off" in refused(todo.set_notes, "Measure the window", "More."), "a ticked-off sub-item isn't changed")
todo.done("Send the workshop", by="a test")
need("only an open to-do item" in refused(todo.set_notes, "Send the workshop", "More."), "a done item's notes aren't changed")
need("only an open to-do item" in refused(todo.set_field, "Send the workshop", "deadline", "2027-01-01"),
     "nor its deadline")
todo.letgo("Sleep early", "not now", by="a test")
need("only an open to-do item" in refused(todo.set_notes, "Sleep early", "More."), "a let-go item isn't changed either")

# ---- from the command line, as an agent runs it ----
todo.add("3", "Call the plumber", by="a test")


def run(*args, env=None):
    return subprocess.run([sys.executable, str(APP / "todo.py"), *args], env=env or os.environ, capture_output=True,
                          text=True, timeout=60)


r = run("notes", "Call the plumber", "The tap in the kitchen.", "--by", "Moneypenny, on a call")
need(r.returncode == 0 and "added to its notes" in r.stdout, f"notes ITEM TEXT: {r.stdout.strip()}")
r = run("notes", "Call the plumber", "Only the tap.", "--replace", "--by", "Moneypenny, on a call")
need(r.returncode == 0 and "replaced" in r.stdout, f"notes ITEM TEXT --replace: {r.stdout.strip()}")
r = run("deadline", "Call the plumber", "2026-12-15", "--by", "Donna, in the chat")
need(r.returncode == 0 and "deadline 2026-12-15" in r.stdout, f"deadline ITEM WHEN: {r.stdout.strip()}")
r = run("type", "Call the plumber", "passive", "--by", "Donna, in the chat")
need(r.returncode == 0 and "passive" in r.stdout, f"type ITEM passive: {r.stdout.strip()}")
r = run("for", "Call the plumber", "the landlord", "--by", "Pepper, on a call")
need(r.returncode == 0 and "for the landlord" in r.stdout, f"for ITEM WHO: {r.stdout.strip()}")
_, it = item("Call the plumber")
need(it["deadline"] == "2026-12-15" and it["type"] == "passive" and "For: the landlord." in it["notes"]
     and "Only the tap." in it["notes"], f"all four are on the item: {it['fields']}")
r = run("notes", "Call the plumber", "off")
need(r.returncode == 1, "a refusal ends with an error, so the agent hears it")

# ---- a call may run them, for every agent the same gate ----
import policy  # noqa: E402

pol = policy.Policy(folder=tmp)
for cmd in ('notes "Call the plumber" "More"', 'notes "Call the plumber" "New" --replace',
            'deadline "Call the plumber" 2026-12-20', 'type "Call the plumber" active', 'for "Call the plumber" "Sam"'):
    need(pol.decide("Bash", {"command": f'python3 "{APP}/todo.py" {cmd} --by "Donna, on a call"'}).verdict == policy.ALLOW,
         f"a call may run: {cmd.split()[0]}")
need(pol.decide("Bash", {"command": f'python3 "{APP}/todo.py" wipe'}).verdict == policy.DENY, "an unknown command is still refused")

need(pol.decide("Bash", {"command": f'python3 "{APP}/todo.py" notes "Call the plumber" "Ideas:\\n- one\\n- two" --by "Pepper, on a call"'}).verdict == policy.ALLOW,
     "a note with typed new lines is let through")

# ---- the agents are told ----
import config  # noqa: E402

need(all(w in config.TODO_RULE for w in ("notes ITEM", "--replace", "deadline ITEM", "type ITEM", "for ITEM")),
     "the to-do rule on calls and in the chats names the four commands")
need("a new line is \\n" in config.TODO_RULE and "lay it out" in config.TODO_RULE, "and says how to lay notes out")

# ---- the app draws the notes as it draws the chats ----
from _kit import HQ  # noqa: E402

js = (HQ / "web" / "logic" / "todo.js").read_text()
need("rich(t)" in js and "it.note" in js, "the item screen draws the notes with the chats' formatter, from the notes as HQ gives them")
for dev in ("mac", "phone"):
    t = (HQ / "web" / "templates" / dev / "shared" / "todoItem.html").read_text()
    need("flex-direction: {{ f.dir }}" in t and "text-align: {{ f.ta }}" in t, f"{dev}: laid-out notes get the row's width under their label")

# ---- on the backup the main writes: the command is handed over as it was given ----
got = []


class Main(BaseHTTPRequestHandler):
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers.get("content-length") or 0)) or b"{}")
        got.append(body)
        out = json.dumps({"ok": True, "code": 0, "out": "handed", "err": ""}).encode()
        self.send_response(200)
        self.send_header("content-type", "application/json")
        self.send_header("content-length", str(len(out)))
        self.end_headers()
        self.wfile.write(out)

    def log_message(self, *a):
        pass


srv = HTTPServer(("127.0.0.1", 0), Main)
threading.Thread(target=srv.serve_forever, daemon=True).start()
sup = tmp / "support"
sup.mkdir(exist_ok=True)
(sup / "role.json").write_text(json.dumps({"peer": f"http://127.0.0.1:{srv.server_port}", "name": "laptop", "main": "server",
                                           "peer_name": "server"}))
(sup / "role-state.json").write_text(json.dumps({"acting": "backup"}))
env = {k: v for k, v in os.environ.items() if k != "HQ_ROLE_HERE"}
env["HQ_SUPPORT"] = str(sup)
before = F.read_text()
for args in (["notes", "Call the plumber", "From the laptop.", "--by", "Pepper, on a call"],
             ["deadline", "Call the plumber", "off", "--by", "Pepper, on a call"],
             ["type", "Call the plumber", "active"], ["for", "Call the plumber", "off"]):
    run(*args, env=env)
srv.shutdown()
need([b.get("args", [None])[0] for b in got] == ["notes", "deadline", "type", "for"] and all(b.get("script") == "todo" for b in got),
     f"the four go to the main from the backup: {[b.get('args', [None])[0] for b in got]}")
need(F.read_text() == before, "and nothing is written on the backup itself")
done()
