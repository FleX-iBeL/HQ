"""H200: the to-do list, the Eisenhower way, as HQ reads and keeps it (17 October 2026).

The list is the user's own file in the workspace, challenges.md (or HQ_TODO), never HQ's: their priority lists as
"## N. Name" headings, each with a table whose first column is the thing to do, then a wishlist and groceries, the
details in their own words and a log. The template ships it blank. Their numbering and list names are theirs: a
list's place in the matrix comes from its name (important or not, urgent or not), and the lists outside the matrix
from their number or name (0 commitments to other people, 5 decided not to pursue, 7 done, a wishlist, groceries).

Calls, Donna's chat and the app keep it the same way: a change moves or adds a table row, keeps every column (a
column the other list doesn't have goes into its Notes), and writes one line in the file's log, newest first.

    python3 app/todo.py                         the list in a few lines, to say out loud
    python3 app/todo.py json                    everything the app gets (JSON)
    python3 app/todo.py add LIST "TEXT" [--notes "…"] [--deadline "…"] [--type active|passive] [--for "…"]
    python3 app/todo.py done "ITEM" ["NOTE"]    to the done list, with the date and time
    python3 app/todo.py letgo "ITEM" "WHY"      to the let-go list
    python3 app/todo.py move "ITEM" LIST        to another list
    python3 app/todo.py tick "ITEM"             groceries: ticked off, onto the ticked-off list (not done)
    python3 app/todo.py untick "ITEM"           groceries: from the ticked-off list back onto the list
    python3 app/todo.py order "ITEM" N          to place N in its own list (1 is the top)
    python3 app/todo.py rename "ITEM" "NEW"     a new name, the rest of its row kept
    python3 app/todo.py undo [--by WHO]         puts back WHO's last change (F115: his own; others' since stay), or the newest
    python3 app/todo.py blocks [DAYS]           the calendar blocks coming up (14 days), each with its id, to plan into
    python3 app/todo.py plan "ITEM" "BLOCK"     H243: the item is planned in that calendar block (linked by hand)
    python3 app/todo.py unplan "ITEM"           the link taken off
    python3 app/todo.py repeat "ITEM" "RULE"     H245: it comes back by itself when it's ticked off (RULE: off to stop)
    python3 app/todo.py time "ITEM" "VALUE"     the time it takes (45, 45 min, 1.5h, 1h30, 2 hours; off takes it off)
    python3 app/todo.py notes "ITEM" "TEXT"     added to its notes, what's there stays (--replace: in their place; off --replace: none)
    python3 app/todo.py deadline "ITEM" "WHEN"  its deadline (a date as YYYY-MM-DD, or their words; off takes it off)
    python3 app/todo.py type "ITEM" active|passive   picked by them, or what life throws at them (off takes it off)
    python3 app/todo.py for "ITEM" "WHO"        who it's for (off takes it off)
    python3 app/todo.py plan "ITEM" --event ID --cal CAL --start ISO --end ISO [--title "…"] [--estimate | --own-time]
                                                planned in an appointment just made for it alone (the connector's id);
                                                --estimate: the appointment is its 30-minute estimate session;
                                                --own-time: a main item's own time, the last appointment in its block
    python3 app/todo.py add LIST "TEXT" --under "ITEM"   a sub-item under ITEM (on ITEM's list, whatever LIST says)
    python3 app/todo.py under "ITEM" "PARENT"|top   an item (with what's under it) under another one; top: a main item again
    python3 app/todo.py open "ITEM"             a ticked-off sub-item open again

LIST is a list's number (0, 1, 2 …), a few words of its name, or matrix words: "important urgent", "important not
urgent", "urgent", "neither", "wishlist", "groceries". ITEM is the item's id or a few words of it; more than one
match is refused with the matches listed. Adding several things at once (one per line, or with commas on the
groceries) adds one item each.

F40 (18 October 2026), in the user's words: "maybe it should get it's own list that's ticked off, so i can also scroll
through it and tick it back on (can put it on alphabetical order), can be inside once you open groceries button". A
ticked grocery goes to its own list, "## Groceries ticked off" (made under the groceries when it's first needed, with
the groceries' own columns), its Last bought set to the day; untick puts it back. The app shows it A to Z.

Since 30 November 2026 the groceries live with the bucketlist and the wishlist (lists.py), where a grocery can hold
others (a recipe and its ingredients). add to the groceries, tick and untick still work here and go there; an old
groceries table (and its ticked-off one) moves over by itself, whole, and the file keeps one line saying where.

H231 (22 October 2026), in the user's words: "And i want to be able to move items on my list and rename them", and
"No I just want to change the order". order puts an item at another place in its own list (the row moves in the
table, nothing else changes), rename gives it a new name and keeps the rest of its row. Both get their log line and
undo. A rename whose old name the details in their own words were found by, and the new one isn't, keeps the old name
in its Notes ("Renamed from: …"), so the details stay with it.

H243 (25 October 2026, call at 18:11, Moneypenny), in the user's words: "todo items match per title doesnt work, cause
pepper sometimes puts multiple in a block. can't she just manually tap them? i discuss everything on the calendar
anyway on friday mornings". plan links an item to one calendar block by hand (one block can hold several items);
the link is kept next to the calendar, as HQ/calendar-todo.json (HQ_CALENDAR_TODO; synced, off GitHub: titles are
private), by the item's name, with the block's id and its title and time as they were. Every read shows the block's
time as the last read of the calendar has it now, so a moved block shows its new time. BLOCK is a block's id from
`blocks`, or a few words of its title, with a day (a weekday, today, tomorrow, or YYYY-MM-DD) and a time (10:00) when
more than one fits. Nothing is ever written in Google Calendar, and nothing is matched by title by itself. plan and
unplan get their line in the list's log and undo, like every change here.

H245 (23 October 2026, call at 18:30, Pepper), in the user's words: "our to-do list needs to have it as a recurring
item. So that's every time we... Every week we go through our... To do a list, it comes back up". An item can repeat:
repeat ITEM RULE writes "Repeats: RULE." in its Notes (in the row, so it's in their own file and synced). RULE is said
loosely and kept in one plain form: every week (every 2 weeks, every week on Friday), every month on the 26th (every 2
months on the 1st), every quarter on the 31st, every year on 1 May, or every month, the Friday before the 26th. A
month, quarter or year without a day takes the day from the item's deadline, else today's. When it's ticked off (done)
the done row is written as always, and the item comes back on its own list, at its place, open, with its notes and
the next date as its deadline: one step on from its deadline (a day past the month's end is its last day, and the
31st stays the 31st after a shorter month), or the first one after today when it has no date. One change, one undo,
a log line each. Let go stops it: it doesn't come back. repeat ITEM off takes the rule off.

The time an item takes: time ITEM VALUE writes "Time: 1 hour 30." in its Notes (in the row, as Repeats is), so it goes
with the item through a rename, a move, done, let go (kept after the why), a repeating item coming back, and undo. It's
typed loosely (45, 45 min, 1.5h, 1h30, 2 hours) and kept in one plain form: under an hour "45 min", from an hour up
"1 hour 30". time ITEM off takes it off. An open to-do item without one is marked not timed yet (untimed in read()).

Changing an item after it was made (9 December 2026), in the user's words: "There is a notes section right under this
item. So why can't you put it there?" and "everyone needs to have access to edits. Basic things within the app".
notes ITEM TEXT adds to its notes (what's there stays, and so does what HQ keeps in the notes itself: the time, the
repeat, what it sits under); --replace puts the text in the notes' place, off --replace empties them. deadline, type
and for set that one thing, change it or take it off (off): in the list's own column, or where the list has none in
the notes ("For: …."), as a moved row keeps it. A link is text in the notes. Only on an open to-do item: what's done,
let go or ticked off under its main item is the record and isn't changed. Each gets its log line and undo.
Notes keep their line breaks (same day: "there is no formatting in this notes block. can you add that so it actually
becomes readable?"): a new line in what's typed (a real one, or \\n) stays a new line, kept in the row as <br>, and the
app draws the notes as it draws the chats: paragraphs, a list from lines that start with "- ", **bold**, links.

Sub-items (3 December 2026), in the user's words: "items can have sub-items with a lot of different fields. I want to
have the same with our to-do list", "A main item can only be ticked off once everything under it is done. Subitem does
move along with the main item in the matrix", "it should show the total of all the sub items, but also included the
item itself can also have a time, and it should show just the total", and on the count: "let's say we have 4 main
items, but there are 20 sub items. When you open the Eisenhower matrix, it should still say a total of 24 ... if one
sub item in those 20 are done, it should show a total of 23, but the 4 main ones should stay open". A sub-item is a
row like any other on its main item's list, with "Under: <its main item's name>." in its Notes, as deep as wanted;
it's a full to-do item (time, deadline, notes, repeat, plan). done on a sub-item ticks it off where it is ("Ticked off:
<when>." in its Notes): it stays under its main item and drops out of the list's count; open brings it back. A main
item is only done once nothing under it is open, and then everything under it goes to the done list with it. move,
let go and order take what's under an item along; a sub-item doesn't change lists on its own (let go does take it out).
An item's one number is its own time plus everything still open under it. It can't be planned while something open
under it has no time, unless that one's estimate session is planned. read() gives every row (`under`, `subs`, `ticked`,
`total`, `sub_untimed`, `hold`) and each list's `open`: the count with the sub-items in it.

Planning a week into the time boxes: blocks gives each block its kind (its colour, kinds.py), its length and how much
of it is taken by to-do items' own appointments, by day with the day's all-day labels. An item planned into an
appointment made for it alone (plan ITEM --event ID ..., right after the calendar connector made it) is linked like
plan links, marked as its own; that appointment is then never a block to plan into, and its minutes count as taken in
the block around it.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys
import calendar
from datetime import date, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent  # HQ
sys.path.insert(0, str(Path(__file__).resolve().parent))  # loose_ends (F43)
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "routine"))
import hqlock  # noqa: E402  F102: one lock across processes, unique temp files
FILE = "challenges.md"
_lock = hqlock.For(lambda: path())
_HEAD = re.compile(r"^##\s+(?:(\d+)\.\s*)?(.+?)\s*$")
_DETAIL = re.compile(r"^\*\*(.+?)\*\*\s*(.*)$")


def folder() -> Path:
    return Path(os.environ.get("HQ_FOLDER") or os.path.realpath(os.environ.get("HQ_WORKSPACE", str(ROOT / "workspace"))))


def path() -> Path:
    return Path(os.environ.get("HQ_TODO") or folder() / FILE)


def _undo_file() -> Path:
    return Path(os.environ.get("HQ_TODO_UNDO") or ROOT / "scratch" / "todo-undo.json")


# ---- reading -------------------------------------------------------------------------------------------------

def kind_of(num: str | None, name: str) -> str:
    """Where a list sits: q1 important and urgent, q2 important not urgent, q3 urgent not important, q4 neither,
    commit, letgo, done, wish, groceries, or other. From its name first, the number only for the lists outside."""
    n = name.lower()
    if "grocer" in n:
        return "grocoff" if re.search(r"ticked|\boff\b|\bgot\b|bought", n) else "groceries"
    if "wish" in n or "shopping" in n:
        return "wish"
    if re.search(r"\bdone\b|\bfinished\b|\bcompleted\b", n) or (num == "7" and "urgent" not in n):
        return "done"
    if "not to pursue" in n or "let go" in n or "letting go" in n or (num == "5" and "urgent" not in n):
        return "letgo"
    if "commitment" in n or (num == "0" and "urgent" not in n):
        return "commit"
    imp = "important" in n and not re.search(r"\b(not|un)\s*important", n)
    urg = "urgent" in n and not re.search(r"\b(not|non)[\s-]*urgent", n)
    if "important" not in n and "urgent" not in n:
        return "other"
    return {(True, True): "q1", (True, False): "q2", (False, True): "q3", (False, False): "q4"}[(imp, urg)]


def _cells(line: str) -> list[str]:
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|") and not s.endswith("\\|"):
        s = s[:-1]
    return [c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", s)]


def _is_sep(line: str) -> bool:
    return bool(re.fullmatch(r"\s*\|?(\s*:?-{3,}:?\s*\|)*\s*:?-{3,}:?\s*\|?\s*", line))


def _row_line(cells: list[str]) -> str:
    return "| " + " | ".join(c.replace("|", "\\|").replace("\n", " ") for c in cells) + " |"


def _item_id(title: str, seen: dict) -> str:
    base = hashlib.sha1(re.sub(r"\s+", " ", title.strip().lower()).encode()).hexdigest()[:10]
    seen[base] = seen.get(base, 0) + 1
    return base if seen[base] == 1 else f"{base}-{seen[base]}"


def parse(text: str) -> dict:
    """The file as lists of items, plus where each table sits in the lines (for changes)."""
    lines = text.splitlines()
    lists, details, log, how = [], [], [], []
    section, cur, seen = None, None, {}
    i = 0
    while i < len(lines):
        line = lines[i]
        m = _HEAD.match(line) if line.startswith("## ") else None
        if m:
            num, name = m.group(1), m.group(2)
            section = name.lower()
            cur = None
            k = kind_of(num, name)
            if not section.startswith(("details", "log", "how i prioritise", "how i prioritize", "patterns")):
                cur = {"key": num if num is not None else re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-"),
                       "num": num, "name": name, "kind": k, "head": i, "columns": [], "items": [],
                       "table": None}
                lists.append(cur)
            i += 1
            continue
        if cur is not None and line.lstrip().startswith("|") and cur["table"] is None:
            if i + 1 < len(lines) and _is_sep(lines[i + 1]):
                cur["columns"] = _cells(line)
                j = i + 2
                while j < len(lines) and lines[j].lstrip().startswith("|"):
                    cells = _cells(lines[j])
                    cells += [""] * (len(cur["columns"]) - len(cells))
                    title = cells[0]
                    if title:
                        row = dict(zip(cur["columns"], cells))
                        cur["items"].append({"id": _item_id(title, seen), "title": title, "line": j,
                                             "cells": cells[:len(cur["columns"])], "row": row})
                    j += 1
                cur["table"] = (i, j)  # the header line, and the line after the last row
                _tree(cur)
                i = j
                continue
        if section and section.startswith("details"):
            d = _DETAIL.match(line.strip())
            if d:
                details.append({"label": d.group(1).strip().rstrip(".").strip(), "text": d.group(2).strip()})
            elif line.strip() and details and not line.startswith("From "):
                details[-1]["text"] += "\n" + line.strip()
        elif section == "log" and line.startswith("- "):
            log.append(line[2:].strip())
        elif section and section.startswith("how i priorit") and line.strip():
            how.append(line)
        i += 1
    return {"lists": [x for x in lists if x["columns"]], "details": details, "log": log, "how": "\n".join(how),
            "lines": lines}


def _words(s: str) -> list[str]:
    return [w for w in re.findall(r"[\w']+", s.lower()) if len(w) >= 4]


# ---- sub-items -------------------------------------------------------------------------------------------------
# An item whose Notes say "Under: <the name of another item on the same list>." sits under that item, as deep as
# wanted. It's a to-do item like any other (its own row, time, deadline, notes, plan); it moves with its main item
# and is ticked off in place ("Ticked off: 2026-12-03 16:40." in its Notes) instead of going to the done list.

_TICKED = re.compile(r"(?<![\w])Ticked off: (\d{4}-\d\d-\d\d(?: \d\d:\d\d)?)\.(?=\s|$)")
_UNDER_AT = re.compile(r"(?<![\w])Under: ")
OWN_TIME = " [own time]"  # the key of a main item's second link: the appointment for its own time, last in its block


def _tidy(note: str) -> str:
    return re.sub(r"\s{2,}", " ", note or "").strip()


# Line breaks in an item's notes (9 December 2026, in the user's words: "there is no formatting in this notes block.
# can you add that so it actually becomes readable?"). A row is one line of the table, so a break is kept there as
# <br>; everything that reads the list for a person or an agent gets it back as a real new line (read(), show). What's
# typed may carry real new lines, a typed \n, or <br>. A list is lines that start with "- ", and **bold** stays as
# typed: the app draws those the way it draws the chats.
BR = "<br>"


def _breaks(text: str) -> str:
    """Typed notes as one table cell: every line tidied, at most one empty line in a row, the breaks as <br>."""
    t = re.sub(r"<br\s*/?>", "\n", (text or "").replace("\r", "").replace("\\n", "\n"), flags=re.I)
    out = []
    for ln in t.split("\n"):
        ln = re.sub(r"[ \t]+", " ", ln).rstrip()
        if ln.strip() or (out and out[-1]):
            out.append(ln if ln.strip() else "")
    while out and not out[-1]:
        out.pop()
    if out:
        out[0] = out[0].strip()
    return BR.join(out)


def _lines(cell: str) -> str:
    """A notes cell as it's read: its breaks as real new lines."""
    return (cell or "").replace(BR, "\n")


def _tree(lst: dict) -> None:
    """Who sits under whom on one list: each item gets `up` (its main item, or None), `kids` (in the table's order)
    and `ticked` (when it was ticked off under its main item, else "")."""
    items = lst["items"]
    for it in items:
        it["up"], it["kids"] = None, []
        note = _field(it["row"], "notes")
        t = _TICKED.search(note)
        it["ticked"] = t.group(1) if t else ""
        m = _UNDER_AT.search(note)
        if m:
            rest = note[m.end():]
            for other in items:  # the longest name that fits, so a name inside another name isn't taken for it
                if other is not it and rest.startswith(other["title"] + ".") and (
                        it["up"] is None or len(other["title"]) > len(it["up"]["title"])):
                    it["up"] = other
    for it in items:  # a ring (A under B under A) is cut where it closes
        seen, x = {id(it)}, it["up"]
        while x is not None:
            if id(x) in seen:
                it["up"] = None
                break
            seen.add(id(x))
            x = x["up"]
    for it in items:
        if it["up"] is not None:
            it["up"]["kids"].append(it)


def _subtree(it: dict) -> list[dict]:
    """The item and everything under it, depth first."""
    out = [it]
    for k in it["kids"]:
        out += _subtree(k)
    return out


def _open_below(it: dict) -> list[dict]:
    return [x for x in _subtree(it)[1:] if not x["ticked"]]


def _root(it: dict) -> dict:
    while it["up"] is not None:
        it = it["up"]
    return it


def _depth(it: dict) -> int:
    n = 0
    while it["up"] is not None:
        it, n = it["up"], n + 1
    return n


def _is_untimed(lst: dict, it: dict) -> bool:
    """Not timed yet: an open to-do item without a time of its own and nothing open under it (with something open
    under it, its time is theirs added up, plus its own when it has one)."""
    return lst["kind"] in _TIME_KINDS and not it["ticked"] and not time_of(it["row"]) and not _open_below(it)


def _total_minutes(it: dict) -> int:
    """The one number a main item shows: its own time plus everything still open under it."""
    if it["ticked"]:
        return 0
    return (time_of(it["row"]) or 0) + sum(time_of(x["row"]) or 0 for x in _open_below(it))


def _left_words(it: dict, left: list[dict]) -> str:
    names = "; ".join(x["title"] for x in left[:6]) + ("; …" if len(left) > 6 else "")
    return (f"{it['title']} still has {len(left)} open under it ({names}). It can be ticked off once "
            f"{'that is' if len(left) == 1 else 'those are'} done or let go.")


def _hold(lst: dict, it: dict, plans) -> str:
    """Why an item can't be planned yet ("" when it can): something open under it has no time and no estimate
    session planned for it."""
    wait = [x for x in _open_below(it) if _is_untimed(lst, x) and not plans(x["title"])]
    if not wait:
        return ""
    names = "; ".join(x["title"] for x in wait[:6]) + ("; …" if len(wait) > 6 else "")
    return (f"{it['title']} can't be planned yet: {len(wait)} under it {'has' if len(wait) == 1 else 'have'} no time "
            f"and no estimate session planned ({names}). Give {'it' if len(wait) == 1 else 'each'} a time, or plan "
            f"{'its' if len(wait) == 1 else 'their'} estimate session first.")


def details_for(title: str, details: list[dict]) -> list[str]:
    """The paragraphs in their own words that belong to an item: its label (up to a colon) in the item's name, or
    every longer word of the label in it."""
    t = title.lower()
    out = []
    for d in details:
        key = re.split(r"[:?]", d["label"])[0].strip().lower()
        if not key:
            continue
        hit = re.search(r"(?<!\w)" + re.escape(key) + r"(?!\w)", t) is not None
        if not hit:
            ws = _words(key)
            hit = bool(ws) and all(w in t for w in ws)
        if hit:
            out.append(f"{d['label']}. {d['text']}".strip())
    return out


_RENAMED = re.compile(r"Renamed from: (.+?)\.(?=\s|$)")  # H231

_FIELDS = {"type": ("type",), "for": ("for",), "deadline": ("deadline", "when"), "status": ("status",),
           "calendar": ("in calendar", "calendar"), "added": ("added",), "notes": ("notes", "why"),
           "at": ("done", "decided", "last bought"), "often": ("how often",)}


def _field(row: dict, name: str) -> str:
    for col, val in row.items():
        c = col.lower()
        if any(c == w or c.startswith(w + " ") or c.startswith(w + "(") for w in _FIELDS[name]):
            return val
    return ""


def _wish_moved() -> bool:
    """Has the wishlist been moved to the lists (lists.py)? Then wishes are kept there."""
    try:
        import lists as _lists
        return bool((_lists._load().get("moved") or {}).get("wish"))
    except Exception:
        return False


def _for_wishlist(doc: dict, want: str) -> bool:
    """Is this a wish? Wishes live in the lists (lists.py), whether or not the file still has its old wishlist table."""
    w = want.strip().lower().lstrip("#").strip()
    if not re.search(r"wish|shopping", w):
        return False
    return not any(w == x["name"].lower() or w == x["key"] for x in doc["lists"] if x["kind"] != "wish")


def has_wish_table(p: Path | None = None) -> bool:
    """Does the to-do file still have a wishlist table of its own (from before the lists)? lists.settle() moves it."""
    try:
        return any(x["kind"] == "wish" for x in parse((p or path()).read_text(encoding="utf8"))["lists"])
    except OSError:
        return False


def wish_rows(p: Path | None = None) -> list[dict]:
    """The old wishlist table's rows with all each one has, for lists.py to move them: the title, every filled column,
    the notes, the day added, and the paragraphs in the user's own words that are this wish's alone: the paragraph's
    label names the wish as whole words and no other item on any list, or of several only this one's name starts with
    it (a loose match would put a paragraph about something else into a wish for good)."""
    p = p or path()
    try:
        doc = parse(p.read_text(encoding="utf8"))
    except OSError:
        return []
    titles = [(it["title"], lst["kind"]) for lst in doc["lists"] for it in lst["items"]]
    out = []
    for lst in doc["lists"]:
        if lst["kind"] != "wish":
            continue
        for it in lst["items"]:
            r, own = it["row"], []
            for d in doc["details"]:
                key = re.split(r"[:?]", d["label"])[0].strip().lower()
                if not key:
                    continue
                rx = re.compile(r"(?<!\w)" + re.escape(key) + r"(?!\w)")
                hits = [t for t, _ in titles if rx.search(t.lower())]
                if len(hits) > 1:  # named in several: it's the one whose name starts with it, when that's one
                    hits = [t for t in hits if t.lower().startswith(key)]
                if not hits:  # a label that goes on after an item's first two words ("Sous vide links" for "Sous vide and …")
                    hits = [t for t, _ in titles if len(t.split()) >= 2
                            and (key + " ").startswith(" ".join(t.lower().split()[:2]) + " ")]
                if hits == [it["title"]]:
                    own.append(f"{d['label']}. {d['text']}".strip())
            out.append({"title": it["title"], "notes": _field(r, "notes"), "added": _field(r, "added"),
                        "fields": [[c, v] for c, v in r.items() if v and c != lst["columns"][0]], "details": own})
    return out


def take_wishes(by: str = "", p: Path | None = None) -> int:
    """The old wishlist table taken out of the to-do file, once every wish on it is in the lists (lists.py): the
    heading stays, with one line saying where they are now. Returns how many rows it held, -1 when there was none."""
    p = p or path()
    with _lock:
        try:
            before = p.read_text(encoding="utf8")
        except OSError:
            return -1
        doc = parse(before)
        lst = next((x for x in doc["lists"] if x["kind"] == "wish" and x["table"]), None)
        if lst is None:
            return -1
        n = len(lst["items"])
        lines = list(doc["lines"])
        day = _now().strftime("%Y-%m-%d")
        lines[lst["head"] + 1:lst["table"][1]] = ["", f"Moved to the wishlist in HQ on {day}: open To-do, then Wishlist."]
        stamp = _now().strftime("%Y-%m-%d %H:%M")
        lines = _insert_log(lines, f"- {stamp}: the wishlist moved to the wishlist in HQ ({n} wish{'es' if n != 1 else ''}); "
                                   f"its old table is gone from this file{_by(by)}.")
        _write(p, before, lines, "the wishlist moved to the wishlist in HQ", by=by)
    return n


def has_grocery_table(p: Path | None = None) -> bool:
    """Does the to-do file still have a groceries table (or its ticked-off one) of its own? lists.settle() moves them."""
    try:
        return any(x["kind"] in ("groceries", "grocoff") for x in parse((p or path()).read_text(encoding="utf8"))["lists"])
    except OSError:
        return False


def grocery_rows(p: Path | None = None) -> list[dict] | None:
    """The old groceries tables' rows, for lists.py to move them, in their order: the groceries, then the ticked-off
    ones. Each with its name, how often, last bought, notes, and every other filled column. None when there's no table."""
    try:
        doc = parse((p or path()).read_text(encoding="utf8"))
    except OSError:
        return None
    tables = [x for x in doc["lists"] if x["kind"] in ("groceries", "grocoff")]
    if not tables:
        return None
    out = []
    for lst in sorted(tables, key=lambda x: x["kind"] == "grocoff"):
        for it in lst["items"]:
            r = it["row"]
            known = {c for c in r if _field({c: "x"}, "often") or _field({c: "x"}, "at") or _field({c: "x"}, "notes")}
            out.append({"title": it["title"], "often": _field(r, "often"), "bought": _field(r, "at"),
                        "notes": _field(r, "notes"), "ticked": lst["kind"] == "grocoff",
                        "fields": [[c, v] for c, v in r.items() if v and c != lst["columns"][0] and c not in known]})
    return out


def take_groceries(by: str = "", p: Path | None = None, expect: set | None = None) -> int:
    """The old groceries tables taken out of the to-do file, once every row on them is in the lists (expect: their
    names, lower case): the groceries' heading stays, with one line saying where they are now; the ticked-off one goes
    whole. Returns how many rows they held, -1 when there was none, -2 when a row isn't in the lists yet (left)."""
    p = p or path()
    with _lock:
        try:
            before = p.read_text(encoding="utf8")
        except OSError:
            return -1
        doc = parse(before)
        tables = [x for x in doc["lists"] if x["kind"] in ("groceries", "grocoff") and x["table"]]
        if not tables:
            return -1
        rows = [it for x in tables for it in x["items"]]
        if expect is not None and any(it["title"].strip().lower() not in expect for it in rows):
            return -2
        keep = next((x for x in tables if x["kind"] == "groceries"), tables[0])
        lines = list(doc["lines"])
        day = _now().strftime("%Y-%m-%d")
        for x in sorted(tables, key=lambda t: t["head"], reverse=True):  # from the bottom, so the places above hold
            if x is keep:
                lines[x["head"] + 1:x["table"][1]] = ["", f"Moved to the groceries in HQ on {day}: open To-do, then Groceries."]
            else:
                start = x["head"] - (1 if x["head"] > 0 and not lines[x["head"] - 1].strip() else 0)
                del lines[start:x["table"][1]]
        n, off = len(rows), sum(len(x["items"]) for x in tables if x["kind"] == "grocoff")
        stamp = _now().strftime("%Y-%m-%d %H:%M")
        lines = _insert_log(lines, f"- {stamp}: the groceries moved to the groceries in HQ ({n} item{'s' if n != 1 else ''}, "
                                   f"{off} of them ticked off); the old tables are gone from this file{_by(by)}.")
        _write(p, before, lines, "the groceries moved to the groceries in HQ", by=by)
    return n


def _groceries_moved() -> bool:
    """Have the groceries been moved to the lists (lists.py)? Then they're kept there."""
    try:
        import lists as _lists
        return bool((_lists._load().get("moved") or {}).get("groceries"))
    except Exception:
        return False


def _for_groceries(doc: dict, want: str) -> bool:
    """Is this the groceries? They live in the lists (lists.py), whether or not the file still has its old table."""
    w = want.strip().lower().lstrip("#").strip()
    if "grocer" not in w:
        return False
    return not any(w == x["name"].lower() or w == x["key"] for x in doc["lists"] if x["kind"] not in ("groceries", "grocoff"))


def _to_lists(cmd: str, item: str, by: str) -> dict:
    """tick and untick, on the groceries in the lists; the to-do undo of whoever did it takes it back there."""
    import lists as _lists
    _lists.settle()
    r = (_lists.done if cmd == "tick" else _lists.reopen)(item, lst="groceries", by=by)
    _lists_slot(by, r["said"])
    return {"ok": True, "said": r["said"], "list": "groceries"}


def _lists_slot(by: str, what: str) -> None:
    """The to-do undo of `by` now means the lists' undo (a grocery changed through here)."""
    with _lock:
        try:
            slots = _undo_slots()
            slots[by or ""] = {"lists": True, "what": what.rstrip("."),
                               "seq": max([int(v.get("seq") or 0) for v in slots.values()] + [0]) + 1}
            u = _undo_file()
            u.parent.mkdir(parents=True, exist_ok=True)
            t = u.with_name(f"{u.name}.{os.getpid()}.tmp")
            t.write_text(json.dumps({"slots": slots}), encoding="utf8")
            os.replace(t, u)
        except OSError:
            pass


def read(p: Path | None = None, hide_moved: bool = True) -> dict:
    """What the app shows: the matrix, the lists outside it, every item with its fields and details."""
    p = p or path()
    try:
        text = p.read_text(encoding="utf8")
    except OSError:
        return {"lists": [], "missing": True, "file": p.name}
    doc = parse(text)
    out = []
    plans = _plans()
    for lst in doc["lists"]:
        items = []
        todo_list = lst["kind"] in _TIME_KINDS
        for it in lst["items"]:
            r = it["row"]
            below = _subtree(it)[1:]
            left = [x for x in below if not x["ticked"]]
            total = _total_minutes(it) if todo_list else 0
            items.append({"id": it["id"], "title": it["title"], "type": _field(r, "type"), "for": _field(r, "for"),
                          # sub-items: who it's under, what's under it, and the one number it shows
                          "under": it["up"]["id"] if it["up"] is not None else "",
                          "under_title": it["up"]["title"] if it["up"] is not None else "",
                          "depth": _depth(it), "ticked": it["ticked"], "subs": [k["id"] for k in it["kids"]],
                          "sub_open": len(left), "sub_done": len(below) - len(left),
                          "total_minutes": total, "total": time_words(total),
                          "sub_untimed": sum(1 for x in left if _is_untimed(lst, x)) if todo_list else 0,
                          "hold": _hold(lst, it, plans) if todo_list and left else "",
                          "deadline": _field(r, "deadline"), "status": _field(r, "status"),
                          "calendar": _field(r, "calendar"), "added": _field(r, "added"),
                          "notes": _lines(_field(r, "notes")), "note": _note_shown(lst, it),
                          "at": _field(r, "at"), "often": _field(r, "often"),
                          "repeats": repeats_of(r),
                          "minutes": time_of(r), "time": time_words(time_of(r)),
                          "untimed": _is_untimed(lst, it),
                          "fields": [[c, _lines(v)] for c, v in r.items() if v and c != lst["columns"][0]],
                          "details": details_for(it["title"] + " " + " ".join(_RENAMED.findall(_field(r, "notes"))),
                                                 doc["details"]),
                          "planned": plans(it["title"]) if lst["kind"] not in ("done", "letgo", "grocoff") else None})
        # open: what the list counts. On a to-do list every open item, the ones under another included (a ticked-off
        # sub-item drops out); elsewhere the main items.
        out.append({"key": lst["key"], "num": lst["num"], "name": lst["name"], "kind": lst["kind"], "items": items,
                    "open": sum(1 for it in lst["items"] if not it["ticked"]) if todo_list
                    else sum(1 for it in lst["items"] if it["up"] is None)})
    if hide_moved and _wish_moved():  # an old wishlist table still in the file: the app shows the new wishlist
        out = [l for l in out if l["kind"] != "wish"]
    if hide_moved and _groceries_moved():  # the same for old groceries tables: the groceries are in the lists
        out = [l for l in out if l["kind"] not in ("groceries", "grocoff")]
    return {"lists": out, "log": doc["log"][:12], "how": doc["how"], "file": p.name,
            "changed": int(p.stat().st_mtime), "mail": very_important(), "blocks": blocks(), "days": day_labels()}


def very_important(folder_: Path | None = None) -> list[dict]:
    """The mail list's very important items (inbox.md), waiting for an answer: things to do too, shown on top."""
    try:
        text = ((folder_ or folder()) / "inbox.md").read_text(encoding="utf8")
    except OSError:
        return []
    m = re.search(r"^## Very important\s*$(.*?)(?=^## |\Z)", text, re.M | re.S)
    out = []
    for line in (m.group(1) if m else "").splitlines():
        if not line.startswith("- "):
            continue
        parts = [x.strip() for x in line[2:].split(" · ")]
        if len(parts) < 4:
            continue
        status = next((x[len("Status:"):].strip() for x in parts if x.startswith("Status:")), "")
        out.append({"when": parts[0], "from": parts[1], "subject": parts[2], "what": parts[3], "status": status})
    return out


# ---- finding ---------------------------------------------------------------------------------------------------

_MATRIX_WORDS = [("q2", r"important\W+not\W+urgent|not urgent\W+important|schedule"),
                 ("q1", r"important\W+(and\W+)?urgent|urgent\W+(and\W+)?important|^do$|do (it )?now"),
                 ("q3", r"urgent\W+not\W+important|not important\W+urgent|^urgent$|delegate"),
                 ("q4", r"neither|not urgent\W+not important|not important\W+not urgent|drop"),
                 ("done", r"^done$"), ("letgo", r"let ?go|not to pursue"), ("commit", r"commit|other people"),
                 ("wish", r"wish|shopping"), ("groceries", r"grocer")]


def find_list(doc: dict, want: str) -> dict:
    w = want.strip().lower().lstrip("#").strip()
    lists = doc["lists"]
    for lst in lists:
        if lst["num"] is not None and w in (lst["num"], f"list {lst['num']}", f"{lst['num']}."):
            return lst
    for lst in lists:
        if w == lst["name"].lower() or w == lst["key"]:
            return lst
    for kind, rx in _MATRIX_WORDS:
        if re.search(rx, w):
            hit = [x for x in lists if x["kind"] == kind]
            if hit:
                return hit[0]
    hit = [x for x in lists if w and w in x["name"].lower()]
    if len(hit) == 1:
        return hit[0]
    raise KeyError(f"No list called {want!r}. The lists: " + "; ".join(
        (f"{x['num']}. " if x["num"] is not None else "") + x["name"] for x in lists))


def find_item(doc: dict, want: str) -> tuple[dict, dict]:
    w = want.strip()
    for lst in doc["lists"]:
        for it in lst["items"]:
            if it["id"] == w:
                return lst, it
    low = w.lower()
    exact = [(l, it) for l in doc["lists"] for it in l["items"] if it["title"].lower() == low]
    if len(exact) == 1:
        return exact[0]
    ws = [x for x in re.findall(r"[\w']+", low)]
    hits = [(l, it) for l in doc["lists"] for it in l["items"] if ws and all(x in it["title"].lower() for x in ws)]
    open_hits = [h for h in hits if h[0]["kind"] not in ("done", "letgo")]
    if len(open_hits) == 1:
        return open_hits[0]
    if len(hits) == 1:
        return hits[0]
    if not hits:
        raise KeyError(f"Nothing on the list matches {want!r}.")
    raise KeyError(f"More than one matches {want!r}: " + "; ".join(f"{it['title']} ({it['id']})" for _, it in hits[:8]))


# ---- changing --------------------------------------------------------------------------------------------------

def _now() -> datetime:
    t = os.environ.get("HQ_NOW")
    return datetime.fromisoformat(t) if t else datetime.now()


def _list_label(lst: dict) -> str:
    return f"{lst['num']} ({lst['name'].lower()})" if lst["num"] is not None else lst["name"].lower()


def _row_for(lst: dict, values: dict, extra: list[tuple[str, str]]) -> list[str]:
    """A row for this list's columns from named values; what has no column goes into Notes (or the last column)."""
    cols = lst["columns"]
    cells = [""] * len(cols)
    used = set()
    for i, col in enumerate(cols):
        if i == 0:
            cells[0] = values.get("title", "")
            continue
        c = col.lower()
        for name, words in _FIELDS.items():
            if name in values and values[name] and any(c == w or c.startswith(w + " ") or c.startswith(w + "(") for w in words):
                cells[i] = values[name]
                used.add(name)
                break
    left = [f"{k}: {v}" for k, v in extra if v] + [
        f"{k.capitalize()}: {v}" for k, v in values.items() if k not in used and k not in ("title", "notes") and v]
    note_at = next((i for i, c in enumerate(cols) if i and c.lower().split(" ")[0] in ("notes", "why")), len(cols) - 1)
    if note_at and (values.get("notes") or left):
        base = cells[note_at] or ("" if "notes" in used else values.get("notes", ""))
        cells[note_at] = " ".join(x for x in [base] + [x + "." if not x.endswith(".") else x for x in left] if x).strip()
    return cells


def _insert_log(lines: list[str], line: str) -> list[str]:
    """One line at the top of the log (newest first); a log section is added at the end when there's none."""
    at = next((i for i, l in enumerate(lines) if re.match(r"^##\s+Log\s*$", l)), None)
    if at is None:
        return lines + ["", "## Log", "", "Newest first. One line per change: what happened, and why.", "", line]
    end = next((i for i in range(at + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
    first = next((i for i in range(at + 1, end) if lines[i].startswith("- ")), None)
    if first is None:
        k = end
        while k > at + 1 and not lines[k - 1].strip():
            k -= 1
        return lines[:k] + ["", line] + lines[k:]
    return lines[:first] + [line] + lines[first:]


def _write(p: Path, before: str, lines: list[str], what: str, swept: list | None = None,
           links_before: dict | None = None, by: str = "", links_after: dict | None = None) -> None:
    text = "\n".join(lines) + ("\n" if before.endswith("\n") else "")
    tmp = hqlock.tmp(p)
    tmp.write_text(text, encoding="utf8")
    os.replace(tmp, p)
    try:
        # F115: one undo per whoever made the change (his taps "in the app", each agent, each call), so his undo
        # takes back his own last change, never an agent's that came after it.
        slots = _undo_slots()
        slots[by or ""] = {"file": str(p), "before": before, "after": text, "after_sha": hashlib.sha1(text.encode()).hexdigest(),
                           "what": what, "seq": max([int(v.get("seq") or 0) for v in slots.values()] + [0]) + 1} \
            | ({"swept": swept} if swept else {}) \
            | ({"links_before": links_before, "links_after": json.loads(json.dumps(links_after))}
               if links_before is not None and links_after is not None else
               {"links_before": links_before} if links_before is not None else {})
        u = _undo_file()
        u.parent.mkdir(parents=True, exist_ok=True)
        t = u.with_name(f"{u.name}.{os.getpid()}.tmp")
        t.write_text(json.dumps({"slots": slots}), encoding="utf8")
        os.replace(t, u)
    except OSError:
        pass


def _undo_slots() -> dict:
    try:
        d = json.loads(_undo_file().read_text(encoding="utf8"))
    except (OSError, ValueError):
        return {}
    if isinstance(d, dict) and isinstance(d.get("slots"), dict):
        return d["slots"]
    return {"": d} if isinstance(d, dict) and d.get("file") else {}  # the one slot from before F115


def _reverse(after: list[str], before: list[str], current: list[str]) -> list[str] | None:
    """F115: take one change (before -> after) back out of the list as it is now, keeping whatever came after it
    elsewhere in the file. None when something else changed right where that change was (then it can't be undone)."""
    import difflib
    amap = {}
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, after, current, autojunk=False).get_opcodes():
        if tag == "equal":
            for k in range(i2 - i1):
                amap[i1 + k] = j1 + k
    drop, put = set(), {}  # lines of now to take out; lines to put back, before a line of now (by its index)
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, after, before, autojunk=False).get_opcodes():
        if tag == "equal":
            continue
        if i2 > i1:  # lines the change wrote: each must still be there as it wrote them
            if not all(k in amap for k in range(i1, i2)):
                return None
            drop.update(amap[k] for k in range(i1, i2))
            at = amap[i1]
        elif i1 > 0 and (i1 - 1) in amap:  # lines the change took out: back after the line before them
            at = amap[i1 - 1] + 1
        elif i1 < len(after) and i1 in amap:
            at = amap[i1]
        elif i1 == 0:
            at = 0
        else:
            return None
        put.setdefault(at, []).extend(before[j1:j2])
    out = []
    for i in range(len(current) + 1):
        out += put.get(i, [])
        if i < len(current) and i not in drop:
            out.append(current[i])
    return out


def _by(by: str) -> str:
    return f" ({by})" if by else ""


def _move_cells(src: dict, dst: dict, it: dict, at_value: str, note: str, root: bool) -> list[str]:
    """The row an item takes along to another list. `root` is the item that was asked for; what sits under it goes
    with it, each with its own row, and the note (a why, a done note) is the root's alone."""
    r = it["row"]
    vals = {"title": it["title"]}
    for name in _FIELDS:
        v = _field(r, name)
        if v:
            vals[name] = v
    if not (src["kind"] in ("groceries", "grocoff") and dst["kind"] in ("groceries", "grocoff")):
        vals.pop("at", None)
    extra = []
    if dst["kind"] in ("done", "letgo"):
        vals["at"] = (at_value if root else it["ticked"]) or _now().strftime("%Y-%m-%d %H:%M")
        if note and root:
            vals["notes"] = note if dst["kind"] == "letgo" else " ".join(x for x in (note, vals.get("notes", "")) if x)
            if dst["kind"] == "letgo" and time_of(r):  # its time goes with it, also when the why takes the notes' place
                vals["notes"] = f"{vals['notes']} Time: {time_words(time_of(r))}."
        for k in ("type", "for", "deadline", "calendar", "added", "often"):
            vals.pop(k, None)
        vals.pop("status", None)
    elif dst["kind"] == "grocoff":
        vals["at"] = _now().strftime("%Y-%m-%d")
    else:
        if src["kind"] in ("done", "letgo"):
            vals["status"] = "done" if it["ticked"] and not root else "open"
        elif note and root:
            vals["notes"] = " ".join(x for x in (vals.get("notes", ""), note) if x)
    if root and it["up"] is not None:  # it leaves its main item: on its own from here, and the row says where it was
        n = _TICKED.sub("", vals.get("notes", "").replace(f"Under: {it['up']['title']}.", ""))
        vals["notes"] = _tidy(f"{n} Was under: {it['up']['title']}.")
    # what the source row had in a column the target doesn't know goes into its notes, so nothing is lost
    known = {c.lower() for c in dst["columns"]}
    for col, v in r.items():
        if col == src["columns"][0] or not v or col.lower() in known:
            continue
        if any(col.lower() == w or col.lower().startswith(w + " ") for name in _FIELDS for w in _FIELDS[name]
               if name in vals):
            continue
        if dst["kind"] in ("done", "letgo") and col.lower().split(" ")[0] in ("status", "added", "in", "type", "deadline"):
            continue
        extra.append((col, v))
    return _row_for(dst, vals, extra)


def _open_cells(lst: dict, it: dict) -> list[str]:
    """A ticked-off sub-item's row, open again."""
    cells = list(it["cells"]) + [""] * (len(lst["columns"]) - len(it["cells"]))
    k = _note_at(lst)
    cells[k] = _tidy(_TICKED.sub("", cells[k]))
    _set_cell(lst, cells, "status", "open")
    return cells


def _move(p: Path, want_item: str, to: dict | str, at_value: str = "", note: str = "", by: str = "",
          log_what: str = "") -> dict:
    with _lock:
        before = p.read_text(encoding="utf8")
        doc = parse(before)
        src, it = find_item(doc, want_item)
        dst = find_list(doc, to) if isinstance(to, str) else to
        # F115: found again in the list as it is now, by its key: a row another writer added above it since the
        # first read moved its line, and a tick then failed with a 500 (1 in 60 on the checklist re-run)
        dst = next((x for x in doc["lists"] if x["key"] == dst["key"]), None) or find_list(doc, dst["key"])
        if dst["head"] == src["head"]:
            return {"ok": True, "said": f"{it['title']} is already on {_list_label(dst)}.", "id": it["id"]}
        if it["up"] is not None and dst["kind"] != "letgo":
            raise ValueError(f"{it['title']} is under {it['up']['title']} and moves along with it. Move "
                             f"{it['up']['title']}, or take {it['title']} out from under it first.")
        if dst["kind"] == "done" and src["kind"] not in ("done", "letgo") and _open_below(it):
            raise ValueError(_left_words(it, _open_below(it)))
        r = it["row"]
        tree = _subtree(it)  # what sits under it goes with it
        rows = [_row_line(_move_cells(src, dst, x, at_value, note, x is it)) for x in tree]
        gone = sorted(x["line"] for x in tree)

        def shift(n: int) -> int:  # a line's place once the moved rows are out
            return n - sum(1 for g in gone if g < n)
        lines = [l for k, l in enumerate(doc["lines"]) if k not in set(gone)]
        end = shift(dst["table"][1])
        lines[end:end] = rows
        stamp = _now().strftime("%Y-%m-%d %H:%M")
        what = log_what or f"moved to {_list_label(dst)}"
        if len(tree) > 1:
            what += f", with the {len(tree) - 1} under it"
        # H245: a repeating item ticked off comes back on its own list, at its place, with its next date (and what
        # sat under it comes back with it, open again).
        again = None
        rule = repeats_of(r)
        if rule and dst["kind"] == "done" and src["kind"] not in ("done", "letgo"):
            nxt = next_date(rule, _base_date(_field(r, "deadline")))
            back = [_row_line(_again_cells(src, it, nxt))] + [_row_line(_open_cells(src, x)) for x in tree[1:]]
            at = shift(it["line"]) + (len(rows) if end <= shift(it["line"]) else 0)
            lines[at:at] = back
            again = nxt.isoformat()
        lines = _insert_log(lines, f"- {stamp}: {it['title']}: {what}{_by(by)}.")
        if again:
            lines = _insert_log(lines, f"- {stamp}: {it['title']}: comes back on {_list_label(src)} for {again} "
                                       f"(repeats {rule}){_by(by)}.")
        # F43: done or let go, so what still hangs on to it elsewhere (her notes, reminders, watches, nudges, the
        # mail list's To check lines) goes with it; what only might belong to it is left and named once.
        cleared, records, unsure = [], [], []
        if dst["kind"] in ("done", "letgo") and src["kind"] not in ("done", "letgo") and os.environ.get(
                "HQ_TODO_SWEEP", "1") != "0":
            try:
                import loose_ends
                cleared, records, unsure = loose_ends.sweep(it["title"], p)
            except Exception:
                cleared, records, unsure = [], [], []
            for c in reversed(cleared):
                lines = _insert_log(lines, f"- {stamp}: {it['title']}: cleared with it: {c}{_by(by)}.")
        _write(p, before, lines, f"{it['title']}: {what}", records, by=by)
    out = {"ok": True, "said": f"{it['title']}: {what}.", "id": it["id"], "list": dst["key"]}
    if again:
        out["said"] += f" It comes back on {_list_label(src)} for {_say_date(again)}."
        out["again"] = again
    elif rule and dst["kind"] == "letgo" and src["kind"] not in ("done", "letgo"):
        out["said"] += " It repeated; let go, it doesn't come back."
    if cleared or unsure:
        import loose_ends
        out["said"] += " " + loose_ends.said(cleared, unsure)
        out["cleared"], out["left"] = cleared, unsure
    return out


def split_items(text: str, kind: str) -> list[str]:
    """F40: several things at once give one item each: one per line on any list, and with commas on the groceries
    (outside brackets, so "beef (150 gram, lean)" stays one). A list marker at the start of a line is dropped."""
    parts = [re.sub(r"^\s*(?:[-*\u2022]|\d+[.)])\s+", "", x) for x in re.split(r"[\r\n]+", text or "")]
    if kind == "groceries":
        out = []
        for x in parts:
            out += re.split(r"[,;](?![^()]*\))", x)
        parts = out
    seen, items = set(), []
    for x in parts:
        x = re.sub(r"\s+", " ", x).strip()
        if x and x.lower() not in seen:
            seen.add(x.lower())
            items.append(x)
    return items


def _add_under(parent: str, text: str, notes: str, deadline: str, type_: str, for_: str, by: str, p: Path) -> dict:
    """One or more new items under PARENT (one per line), on PARENT's list, after what's already under it."""
    titles = [re.sub(r"\s+", " ", t).strip() for t in split_items(text, "todo")]
    titles = [t for t in titles if t]
    if not titles:
        raise ValueError("nothing to add")
    with _lock:
        before = p.read_text(encoding="utf8")
        doc = parse(before)
        dst, par = find_item(doc, parent)
        if dst["kind"] not in _TIME_KINDS:
            raise ValueError(f"{par['title']} is on {_list_label(dst)}: a sub-item only goes under an open to-do item.")
        if par["ticked"]:
            raise ValueError(f"{par['title']} is ticked off: open it again first.")
        has = {name for name in _FIELDS for c in dst["columns"][1:]
               if any(c.lower() == w or c.lower().startswith(w + " ") or c.lower().startswith(w + "(") for w in _FIELDS[name])}
        rows = []
        for title in titles:
            vals = {"title": title, "notes": _tidy(f"{notes} Under: {par['title']}."), "deadline": deadline,
                    "type": type_, "for": for_, "status": "open", "added": _now().strftime("%Y-%m-%d")}
            vals = {k: v for k, v in vals.items() if v and (k in ("title", "notes", "deadline", "type", "for") or k in has)}
            rows.append(_row_line(_row_for(dst, vals, [])))
        at = max(x["line"] for x in _subtree(par)) + 1
        lines = list(doc["lines"])
        lines[at:at] = rows
        stamp = _now().strftime("%Y-%m-%d %H:%M")
        what = f"added {', '.join(titles)} under {par['title']}"
        lines = _insert_log(lines, f"- {stamp}: {what} ({_list_label(dst)}){_by(by)}.")
        _write(p, before, lines, what, by=by)
    return {"ok": True, "said": f"Added {', '.join(titles)} under {par['title']}.", "list": dst["key"],
            "count": len(rows)}


def add(lst_want: str, title: str, notes: str = "", deadline: str = "", type_: str = "", for_: str = "",
        by: str = "", p: Path | None = None, under: str = "") -> dict:
    p = p or path()
    typed, notes = notes, _breaks(notes)  # on the to-do list the notes keep their line breaks (the lists get them as typed)
    if (under or "").strip():  # a sub-item: it goes on its main item's list, whatever list was said
        return _add_under(under, title, notes, deadline, type_, for_, by, p)
    doc0 = parse(p.read_text(encoding="utf8"))
    if _for_groceries(doc0, lst_want):  # the groceries live with the lists (lists.py); an old table moves first
        import lists as _lists
        _lists.settle()
        r = _lists.add(title, lst="groceries", who=by, notes=typed)
        _lists_slot(by, r["said"])
        return {"ok": True, "said": r["said"], "list": "groceries"}
    if _for_wishlist(doc0, lst_want):  # the wishlist lives with the bucketlist (lists.py); an old table moves first
        import lists as _lists
        _lists.settle()
        r = _lists.add(title, lst="wish", who=by, notes=typed)
        return {"ok": True, "said": r["said"], "list": "wish"}
    dst = find_list(doc0, lst_want)
    many = split_items(title, dst["kind"])
    if len(many) > 1 or (many and dst["kind"] == "groceries"):
        return _add_many(dst, many, notes, deadline, type_, for_, by, p)
    title = re.sub(r"\s+", " ", title).strip()
    if not title:
        raise ValueError("nothing to add")
    with _lock:
        before = p.read_text(encoding="utf8")
        doc = parse(before)
        dst = find_list(doc, lst_want)
        vals = {"title": title, "notes": notes, "deadline": deadline, "type": type_, "for": for_,
                "status": "open" if dst["kind"] not in ("done", "letgo", "groceries") else "",
                "added": _now().strftime("%Y-%m-%d")}
        if dst["kind"] in ("done", "letgo"):
            vals["at"] = _now().strftime("%Y-%m-%d %H:%M")
        # the values HQ fills in itself only where the list has a column for them; what was said always stays
        has = {name for name in _FIELDS for c in dst["columns"][1:]
               if any(c.lower() == w or c.lower().startswith(w + " ") or c.lower().startswith(w + "(") for w in _FIELDS[name])}
        vals = {k: v for k, v in vals.items() if v and (k in ("title", "notes", "deadline", "type", "for") or k in has)}
        cells = _row_for(dst, vals, [])
        lines = list(doc["lines"])
        lines.insert(dst["table"][1], _row_line(cells))
        stamp = _now().strftime("%Y-%m-%d %H:%M")
        lines = _insert_log(lines, f"- {stamp}: added {title} to {_list_label(dst)}{_by(by)}.")
        _write(p, before, lines, f"added {title}", by=by)
    return {"ok": True, "said": f"Added {title} to {_list_label(dst)}.", "list": dst["key"]}


def _add_many(dst: dict, titles: list[str], notes: str, deadline: str, type_: str, for_: str, by: str, p: Path) -> dict:
    """Several items in one change (one undo, one log line). On the groceries, one that's already on the list stays
    as it is, and one on the ticked-off list goes back on instead of twice."""
    with _lock:
        before = p.read_text(encoding="utf8")
        doc = parse(before)
        dst = next((x for x in doc["lists"] if x["key"] == dst["key"]), None) or find_list(doc, dst["key"])  # F115
        on = {it["title"].lower() for it in dst["items"]}
        off = next((x for x in doc["lists"] if x["kind"] == "grocoff"), None) if dst["kind"] == "groceries" else None
        back = {it["title"].lower(): it for it in (off["items"] if off else [])}
        lines = list(doc["lines"])
        added, again, had, rows = [], [], [], []
        for title in titles:
            if title.lower() in on:
                had.append(title)
                continue
            if title.lower() in back:
                it = back.pop(title.lower())
                vals = {"title": it["title"]}
                for name in _FIELDS:
                    v = _field(it["row"], name)
                    if v:
                        vals[name] = v
                rows.append(_row_for(dst, vals, []))
                lines[it["line"]] = None
                again.append(it["title"])
                continue
            vals = {"title": title, "notes": notes, "deadline": deadline, "type": type_, "for": for_,
                    "status": "open" if dst["kind"] not in ("done", "letgo", "groceries") else "",
                    "added": _now().strftime("%Y-%m-%d")}
            if dst["kind"] in ("done", "letgo"):
                vals["at"] = _now().strftime("%Y-%m-%d %H:%M")
            has = {name for name in _FIELDS for c in dst["columns"][1:]
                   if any(c.lower() == w or c.lower().startswith(w + " ") or c.lower().startswith(w + "(") for w in _FIELDS[name])}
            vals = {k: v for k, v in vals.items() if v and (k in ("title", "notes", "deadline", "type", "for") or k in has)}
            rows.append(_row_for(dst, vals, []))
            on.add(title.lower())
            added.append(title)
        if not rows:
            return {"ok": True, "said": f"Already on {_list_label(dst)}: {', '.join(had)}.", "list": dst["key"]}
        at = dst["table"][1]
        lines = lines[:at] + [_row_line(c) for c in rows] + lines[at:]
        lines = [l for l in lines if l is not None]
        stamp = _now().strftime("%Y-%m-%d %H:%M")
        bits = ([f"added {', '.join(added)}"] if added else []) + ([f"back on: {', '.join(again)}"] if again else [])
        what = "; ".join(bits)
        lines = _insert_log(lines, f"- {stamp}: {what} ({_list_label(dst)}){_by(by)}.")
        _write(p, before, lines, what, by=by)
    said = f"{what[0].upper()}{what[1:]} ({_list_label(dst)})." + (f" Already there: {', '.join(had)}." if had else "")
    return {"ok": True, "said": said, "list": dst["key"], "count": len(rows)}


def _ensure_ticked_list(p: Path) -> dict:
    """The groceries' ticked-off list, made right under the groceries with their columns when there's none yet."""
    with _lock:
        before = p.read_text(encoding="utf8")
        doc = parse(before)
        off = next((x for x in doc["lists"] if x["kind"] == "grocoff"), None)
        if off:
            return off
        gro = next((x for x in doc["lists"] if x["kind"] == "groceries"), None)
        if not gro:
            raise KeyError("There's no groceries list in the file.")
        lines = list(doc["lines"])
        at = gro["table"][1]
        block = ["", "## Groceries ticked off", "",
                 "Ticked off in the app or on a call; tick one back on to put it on the groceries again.", "",
                 _row_line(gro["columns"]), "|" + "|".join("---" for _ in gro["columns"]) + "|"]
        lines = lines[:at] + block + lines[at:]
        text = "\n".join(lines) + ("\n" if before.endswith("\n") else "")
        tmp = hqlock.tmp(p)
        tmp.write_text(text, encoding="utf8")
        os.replace(tmp, p)
        return next(x for x in parse(text)["lists"] if x["kind"] == "grocoff")


def tick(item: str, by: str = "", p: Path | None = None) -> dict:
    """F40: a grocery ticked off goes to the groceries' own ticked-off list, not to done. Since the groceries moved,
    it's ticked off there (lists.py): only once everything under it is."""
    p = p or path()
    if p == path():
        return _to_lists("tick", item, by)
    doc = parse(p.read_text(encoding="utf8"))
    gro = [x for x in doc["lists"] if x["kind"] == "groceries"]
    want = item
    try:
        src, it = find_item({"lists": gro}, item)
        want = it["id"]
    except KeyError:
        src, it = find_item(doc, item)
        if src["kind"] == "grocoff":
            return {"ok": True, "said": f"{it['title']} is already ticked off.", "id": it["id"]}
        raise KeyError(f"{it['title']} isn't on the groceries.")
    dst = _ensure_ticked_list(p)
    return _move(p, want, dst, by=by, log_what="ticked off (groceries)")


def untick(item: str, by: str = "", p: Path | None = None) -> dict:
    """F40: back from the ticked-off list onto the groceries. Since the groceries moved, there (lists.py), with
    everything under it."""
    p = p or path()
    if p == path():
        return _to_lists("untick", item, by)
    doc = parse(p.read_text(encoding="utf8"))
    off = [x for x in doc["lists"] if x["kind"] == "grocoff"]
    gro = next((x for x in doc["lists"] if x["kind"] == "groceries"), None)
    if not off or not gro:
        raise KeyError("Nothing is ticked off on the groceries.")
    src, it = find_item({"lists": off}, item)
    return _move(p, it["id"], gro, by=by, log_what="back on the groceries")


def done(item: str, note: str = "", by: str = "", p: Path | None = None) -> dict:
    p = p or path()
    doc = parse(p.read_text(encoding="utf8"))
    try:
        lst, it = find_item(doc, item)
    except KeyError:
        lst, it = None, None  # _move says what's wrong
    if it is not None and it["up"] is not None and lst["kind"] in _TIME_KINDS:
        return _tick_sub(p, item, note, by)  # a sub-item stays under its main item, ticked off
    dst = next((x for x in doc["lists"] if x["kind"] == "done"), None)
    if not dst:
        raise KeyError("There's no done list in the file.")
    return _move(p, item, dst, note=note, by=by, log_what=f"done, moved to {_list_label(dst)}")


def letgo(item: str, why: str = "", by: str = "", p: Path | None = None) -> dict:
    p = p or path()
    doc = parse(p.read_text(encoding="utf8"))
    dst = next((x for x in doc["lists"] if x["kind"] == "letgo"), None)
    if not dst:
        raise KeyError("There's no let-go list in the file.")
    return _move(p, item, dst, note=why, by=by, log_what=f"let go, moved to {_list_label(dst)}")


def move(item: str, to: str, by: str = "", p: Path | None = None) -> dict:
    return _move(p or path(), item, to, by=by)


def _tick_sub(p: Path, want: str, note: str = "", by: str = "") -> dict:
    """A sub-item done: it stays where it is, under its main item, ticked off (its Notes say when), and drops out of
    the list's count. One that repeats isn't ticked off: it stays open with its next date."""
    with _lock:
        before = p.read_text(encoding="utf8")
        doc = parse(before)
        lst, it = find_item(doc, want)
        up = it["up"]
        if up is None or lst["kind"] not in _TIME_KINDS:
            raise ValueError(f"{it['title']} isn't under another item.")
        if it["ticked"]:
            return {"ok": True, "said": f"{it['title']} is already ticked off under {up['title']}.", "id": it["id"],
                    "list": lst["key"]}
        if _open_below(it):
            raise ValueError(_left_words(it, _open_below(it)))
        stamp = _now().strftime("%Y-%m-%d %H:%M")
        rule = repeats_of(it["row"])
        k = _note_at(lst)
        if rule:
            nxt = next_date(rule, _base_date(_field(it["row"], "deadline")))
            cells = _again_cells(lst, it, nxt)
            what = f"done under {up['title']}; it repeats {rule}, so it stays open for {nxt.isoformat()}"
        else:
            cells = list(it["cells"]) + [""] * (len(lst["columns"]) - len(it["cells"]))
            cells[k] = _tidy(" ".join(x for x in (cells[k], note, f"Ticked off: {stamp}.") if x))
            _set_cell(lst, cells, "status", "done")
            what = f"ticked off under {up['title']}"
        lines = list(doc["lines"])
        lines[it["line"]] = _row_line(cells)
        lines = _insert_log(lines, f"- {stamp}: {it['title']}: {what} ({_list_label(lst)}){_by(by)}.")
        cleared, records, unsure = [], [], []
        if not rule and os.environ.get("HQ_TODO_SWEEP", "1") != "0":  # F43, as for an item that's done
            try:
                import loose_ends
                cleared, records, unsure = loose_ends.sweep(it["title"], p)
            except Exception:
                cleared, records, unsure = [], [], []
            for c in reversed(cleared):
                lines = _insert_log(lines, f"- {stamp}: {it['title']}: cleared with it: {c}{_by(by)}.")
        _write(p, before, lines, f"{it['title']}: {what}", records, by=by)
    left = [x for x in _open_below(_root(it)) if x is not it] if not rule else _open_below(_root(it))
    out = {"ok": True, "said": f"{it['title']}: {what}.", "id": it["id"], "list": lst["key"]}
    if not rule:
        root = _root(it)
        out["said"] += (f" Nothing open is left under {root['title']}: it can be ticked off now." if not left
                        else f" {len(left)} still open under {root['title']}.")
    if cleared or unsure:
        import loose_ends
        out["said"] += " " + loose_ends.said(cleared, unsure)
        out["cleared"], out["left"] = cleared, unsure
    return out


def reopen(item: str, by: str = "", p: Path | None = None) -> dict:
    """A ticked-off sub-item open again (and any ticked-off item it sits under with it)."""
    p = p or path()
    with _lock:
        before = p.read_text(encoding="utf8")
        doc = parse(before)
        lst, it = find_item(doc, item)
        if lst["kind"] not in _TIME_KINDS or not it["ticked"]:
            if lst["kind"] in ("done", "letgo"):
                raise ValueError(f"{it['title']} is on {_list_label(lst)}: move it back to a list to open it again.")
            return {"ok": True, "said": f"{it['title']} is open.", "id": it["id"], "list": lst["key"]}
        chain, x = [it], it["up"]
        while x is not None and x["ticked"]:
            chain.append(x)
            x = x["up"]
        lines = list(doc["lines"])
        for c in chain:
            lines[c["line"]] = _row_line(_open_cells(lst, c))
        stamp = _now().strftime("%Y-%m-%d %H:%M")
        what = "open again" + (f" under {it['up']['title']}" if it["up"] is not None else "") + (
            f" (and {', '.join(c['title'] for c in chain[1:])} with it)" if len(chain) > 1 else "")
        lines = _insert_log(lines, f"- {stamp}: {it['title']}: {what} ({_list_label(lst)}){_by(by)}.")
        _write(p, before, lines, f"{it['title']}: {what}", by=by)
    return {"ok": True, "said": f"{it['title']}: {what}.", "id": it["id"], "list": lst["key"]}


def under(item: str, parent: str, by: str = "", p: Path | None = None) -> dict:
    """The item (with everything under it) made a sub-item of PARENT, on PARENT's list; or a main item again
    (PARENT: top)."""
    p = p or path()
    top = (parent or "").strip().lower() in ("", "top", "main", "none", "off", "-", "nothing")
    with _lock:
        before = p.read_text(encoding="utf8")
        doc = parse(before)
        src, it = find_item(doc, item)
        if src["kind"] not in _TIME_KINDS:
            raise ValueError(f"{it['title']} is on {_list_label(src)}: only an open to-do item goes under another.")
        tree = _subtree(it)
        gone = sorted(x["line"] for x in tree)

        def shift(n: int) -> int:
            return n - sum(1 for g in gone if g < n)
        if top:
            if it["up"] is None:
                return {"ok": True, "said": f"{it['title']} is already a main item.", "id": it["id"], "list": src["key"]}
            if it["ticked"]:
                raise ValueError(f"{it['title']} is ticked off under {it['up']['title']}: open it again first.")
            dst, par = src, None
            after = max(x["line"] for x in _subtree(_root(it)) if x not in tree or x is _root(it))
            what = f"a main item again (was under {it['up']['title']})"
        else:
            dst, par = find_item(doc, parent)
            if dst["kind"] not in _TIME_KINDS:
                raise ValueError(f"{par['title']} is on {_list_label(dst)}: an item only goes under an open to-do item.")
            if any(par is x for x in tree):
                raise ValueError(f"{it['title']} can't go under itself or under something that's under it.")
            if it["up"] is par:
                return {"ok": True, "said": f"{it['title']} is already under {par['title']}.", "id": it["id"],
                        "list": src["key"]}
            if par["ticked"] and not it["ticked"]:
                raise ValueError(f"{par['title']} is ticked off: open it again first.")
            after = max(x["line"] for x in _subtree(par) if not any(x is y for y in tree))
            what = f"under {par['title']}"
        rows = []
        for x in tree:
            if dst is src:
                cells = list(x["cells"]) + [""] * (len(src["columns"]) - len(x["cells"]))
            else:  # onto its main item's list, every column kept (one the list doesn't have goes into its notes)
                cells = _move_cells(src, dst, {**x, "up": None} if x is it else x, "", "", False)
                if x["ticked"]:
                    _set_cell(dst, cells, "status", "done")
            if x is it:
                k = _note_at(dst)
                n = cells[k].replace(f"Under: {it['up']['title']}.", "") if it["up"] is not None else cells[k]
                cells[k] = _tidy(f"{n} Under: {par['title']}." if par is not None else n)
            rows.append(_row_line(cells))
        lines = [l for k, l in enumerate(doc["lines"]) if k not in set(gone)]
        at = shift(after) + (0 if after in gone else 1)
        lines[at:at] = rows
        stamp = _now().strftime("%Y-%m-%d %H:%M")
        extra = f", with the {len(tree) - 1} under it" if len(tree) > 1 else ""
        lines = _insert_log(lines, f"- {stamp}: {it['title']}: {what}{extra} ({_list_label(dst)}){_by(by)}.")
        _write(p, before, lines, f"{it['title']}: {what}", by=by)
        nid = next((x["id"] for l in parse("\n".join(lines))["lists"] if l["key"] == dst["key"]
                    for x in l["items"] if x["title"] == it["title"]), it["id"])
    return {"ok": True, "said": f"{it['title']}: {what}{extra}.", "id": nid, "list": dst["key"]}


def order(item: str, place: int, by: str = "", p: Path | None = None) -> dict:
    """H231: the item to place N (1 is the top) among its neighbours: the main items of its list, or, for a sub-item,
    the other items under the same main item. Its rows move in the table (what's under it goes along), nothing else
    changes."""
    p = p or path()
    with _lock:
        before = p.read_text(encoding="utf8")
        doc = parse(before)
        lst, it = find_item(doc, item)
        items = [x for x in lst["items"] if x["up"] is it["up"]]
        n = max(1, min(int(place), len(items)))
        now = next(k for k, x in enumerate(items) if x is it) + 1
        if n == now:
            return {"ok": True, "said": f"{it['title']} is already at place {n}.", "id": it["id"], "list": lst["key"]}
        tree = _subtree(it)
        gone = sorted(x["line"] for x in tree)
        rest = [x for x in items if x is not it]
        # the line it goes before (or after the last neighbour and what's under that one), counted before its own
        # rows are taken out
        at = rest[n - 1]["line"] if n - 1 < len(rest) else max(x["line"] for x in _subtree(rest[-1])) + 1
        rows = [doc["lines"][g] for g in gone]
        lines = [l for k, l in enumerate(doc["lines"]) if k not in set(gone)]
        at -= sum(1 for g in gone if g < at)
        lines[at:at] = rows
        stamp = _now().strftime("%Y-%m-%d %H:%M")
        where = f"under {it['up']['title']}" if it["up"] is not None else f"on {_list_label(lst)}"
        what = f"to place {n} of {len(items)} {where}"
        lines = _insert_log(lines, f"- {stamp}: {it['title']}: {what}{_by(by)}.")
        _write(p, before, lines, f"{it['title']}: {what}", by=by)
    return {"ok": True, "said": f"{it['title']}: {what}.", "id": it["id"], "list": lst["key"]}


def rename(item: str, title: str, by: str = "", p: Path | None = None) -> dict:
    """H231: a new name; the rest of the row stays. Not to a name another item on the same list already has."""
    p = p or path()
    new = re.sub(r"\s+", " ", title or "").strip()
    if not new:
        raise ValueError("a new name is needed")
    with _lock:
        before = p.read_text(encoding="utf8")
        doc = parse(before)
        lst, it = find_item(doc, item)
        old = it["title"]
        if new == old:
            return {"ok": True, "said": f"It's already called {old}.", "id": it["id"], "list": lst["key"]}
        if any(x is not it and x["title"].lower() == new.lower() for x in lst["items"]):
            raise ValueError(f"{new} is already on {_list_label(lst)}.")
        cells = list(it["cells"])
        cells[0] = new
        r = it["row"]
        had = details_for(old + " " + " ".join(_RENAMED.findall(_field(r, "notes"))), doc["details"])
        if had and len(details_for(new, doc["details"])) < len(had):
            note_at = next((i for i, c in enumerate(lst["columns"]) if i and c.lower().split(" ")[0] in ("notes", "why")),
                           len(lst["columns"]) - 1)
            if note_at and "Renamed from: " + old + "." not in cells[note_at]:
                cells[note_at] = " ".join(x for x in (cells[note_at], f"Renamed from: {old}.") if x)
        lines = list(doc["lines"])
        lines[it["line"]] = _row_line(cells)
        for kid in it["kids"]:  # what sits under it says so by its name
            kc = list(kid["cells"]) + [""] * (len(lst["columns"]) - len(kid["cells"]))
            k = _note_at(lst)
            kc[k] = kc[k].replace(f"Under: {old}.", f"Under: {new}.")
            lines[kid["line"]] = _row_line(kc)
        stamp = _now().strftime("%Y-%m-%d %H:%M")
        lines = _insert_log(lines, f"- {stamp}: {old}: renamed to {new} ({_list_label(lst)}){_by(by)}.")
        links = _links()
        moved = None
        for tail in ("", OWN_TIME):  # H243: the link goes with the new name (and its own-time one)
            if _norm(old) + tail in links["links"]:
                moved = moved or json.loads(json.dumps(links))
                links["links"][_norm(new) + tail] = {**links["links"].pop(_norm(old) + tail), "item": new}
        _write(p, before, lines, f"{old}: renamed to {new}", links_before=moved, links_after=links, by=by)
        if moved is not None:
            _save_links(links)
        nid = next((x["id"] for l in parse("\n".join(lines))["lists"] if l["head"] == lst["head"]
                    for x in l["items"] if x["line"] == it["line"]), "")
    return {"ok": True, "said": f"{old}: renamed to {new}.", "id": nid, "list": lst["key"]}

# ---- H245: items that come back ----------------------------------------------------------------------------------

_REPEATS = re.compile(r"Repeats: (.+?)\.(?=\s|$)")
_WEEKDAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
_MONTHS = ("january", "february", "march", "april", "may", "june", "july", "august", "september", "october",
           "november", "december")
_NUMS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "other": 2}


def repeats_of(row: dict) -> str:
    m = _REPEATS.search(_field(row, "notes") or "")
    return m.group(1).strip() if m else ""


def _nth(d: int) -> str:
    return f"{d}" + ("th" if 10 <= d % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(d % 10, "th"))


def _rule(text: str) -> dict:
    """A rule said loosely, as its parts: unit (week, month, year), every (how many), day, month, weekday, before."""
    t = re.sub(r"\s+", " ", (text or "").lower()).strip().rstrip(".")
    t = re.sub(r"^(repeats?:?|recurring,?)\s*", "", t)
    out = {"every": 1}
    m = re.search(r"\bevery (\d+|" + "|".join(_NUMS) + r")\b", t)
    if m:
        out["every"] = int(m.group(1)) if m.group(1).isdigit() else _NUMS[m.group(1)]
    if re.search(r"\b(quarter|quarterly)\b", t):
        out["unit"], out["every"] = "month", 3 * out["every"]
    elif re.search(r"\b(year|years|yearly|annual|annually)\b", t):
        out["unit"] = "year"
    elif re.search(r"\b(month|months|monthly)\b", t):
        out["unit"] = "month"
    elif re.search(r"\b(week|weeks|weekly)\b", t):
        out["unit"] = "week"
    elif re.search(r"\b(fortnight|fortnightly|biweekly)\b", t):
        out["unit"], out["every"] = "week", 2
    else:
        raise ValueError(f"{text!r} isn't a rule HQ knows: say every week, every month on the 26th, every quarter, "
                         "every year, or every month, the Friday before the 26th")
    if not 1 <= out["every"] <= 24:
        raise ValueError("that's too far apart")
    wd = next((i for i, w in enumerate(_WEEKDAYS) if re.search(r"\b" + w + r"s?\b", t)), None)
    b = re.search(r"\b(" + "|".join(_WEEKDAYS) + r") (?:just )?before the (\d{1,2})(?:st|nd|rd|th)?\b", t)
    if b and out["unit"] == "month":
        out["weekday"], out["before"] = _WEEKDAYS.index(b.group(1)), int(b.group(2))
    elif wd is not None and out["unit"] == "week":
        out["weekday"] = wd
    mo = next((i + 1 for i, w in enumerate(_MONTHS) if re.search(r"\b" + w[:3] + r"[a-z]*\b", t)), None)
    d = re.search(r"\b(?:on (?:the )?|day )?(\d{1,2})(?:st|nd|rd|th)?\b(?! (?:weeks?|months?|years?)\b)",
                  re.sub(r"\bevery \d+\b", "", t))
    if d and "before" not in out:
        out["day"] = int(d.group(1))
    if out["unit"] == "year" and mo:
        out["month"] = mo
    if "day" in out and not 1 <= out["day"] <= 31 or "before" in out and not 1 <= out["before"] <= 31:
        raise ValueError("a day of the month is 1 to 31")
    return out


def _words_of(r: dict) -> str:
    """The plain form a rule is kept in."""
    n = r["every"]
    if r["unit"] == "week":
        s = "every week" if n == 1 else f"every {n} weeks"
        return s + (f" on {_WEEKDAYS[r['weekday']].capitalize()}" if "weekday" in r else "")
    if r["unit"] == "year":
        s = "every year" if n == 1 else f"every {n} years"
        return s + (f" on {r['day']} {_MONTHS[r['month'] - 1].capitalize()}" if "day" in r and "month" in r else "")
    s = "every month" if n == 1 else "every quarter" if n == 3 else f"every {n} months"
    if "before" in r:
        return f"{s}, the {_WEEKDAYS[r['weekday']].capitalize()} before the {_nth(r['before'])}"
    return s + (f" on the {_nth(r['day'])}" if "day" in r else "")


def _base_date(deadline: str):
    m = re.search(r"\b(\d{4})-(\d\d)-(\d\d)\b", deadline or "")
    if m:
        try:
            return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        except ValueError:
            pass
    return None


def _month_day(y: int, m: int, d: int):
    while m > 12:
        y, m = y + 1, m - 12
    return date(y, m, min(d, calendar.monthrange(y, m)[1]))


def next_date(rule: str, base=None):
    """The next date after base (its deadline), one step on; with no base, the first one after today."""
    r = _rule(rule)
    today = _now().date()
    start = base or today
    if r["unit"] == "week":
        if "weekday" in r:
            d = start + timedelta(days=(r["weekday"] - start.weekday()) % 7 or 7)
            return d + timedelta(weeks=r["every"] - 1) if base else d
        return start + timedelta(weeks=r["every"]) if base else today + timedelta(weeks=r["every"])
    if r["unit"] == "year":
        mo, dy = r.get("month", start.month), r.get("day", start.day)
        d = _month_day(start.year, mo, dy)
        while d <= start:
            d = _month_day(d.year + r["every"], mo, dy)
        return d
    step = r["every"]

    def on(y, m):
        y, m = y + (m - 1) // 12, (m - 1) % 12 + 1
        if "before" in r:
            x = _month_day(y, m, r["before"]) - timedelta(days=1)
            return x - timedelta(days=(x.weekday() - r["weekday"]) % 7)
        return _month_day(y, m, r.get("day", start.day))
    d = on(start.year, start.month)
    if d > start:  # still to come in its own month
        return d
    if base is None:
        k = 1
        while on(start.year, start.month + k) <= start:
            k += 1
        return on(start.year, start.month + k)
    return on(start.year, start.month + step)


def _say_date(iso: str) -> str:
    d = date.fromisoformat(iso)
    return f"{_WEEKDAYS[d.weekday()].capitalize()} {d.day} {_MONTHS[d.month - 1].capitalize()} {d.year}"


def _set_cell(lst: dict, cells: list[str], name: str, value: str) -> bool:
    for i, c in enumerate(lst["columns"]):
        cl = c.lower()
        if i and any(cl == w or cl.startswith(w + " ") or cl.startswith(w + "(") for w in _FIELDS[name]):
            cells[i] = value
            return True
    return False


def _note_at(lst: dict) -> int:
    cols = lst["columns"]
    return next((i for i, c in enumerate(cols) if i and c.lower().split(" ")[0] in ("notes", "why")), len(cols) - 1)


def _again_cells(lst: dict, it: dict, nxt) -> list[str]:
    """The row it comes back with: the same, open, the next date as its deadline, not in the calendar yet."""
    cells = list(it["cells"]) + [""] * (len(lst["columns"]) - len(it["cells"]))
    if not _set_cell(lst, cells, "deadline", nxt.isoformat()):
        k = _note_at(lst)
        cells[k] = (re.sub(r"\s*Next: \d{4}-\d\d-\d\d\.", "", cells[k]) + f" Next: {nxt.isoformat()}.").strip()
    _set_cell(lst, cells, "status", "open")
    _set_cell(lst, cells, "calendar", "")
    return cells


def repeat(item: str, rule: str, by: str = "", p: Path | None = None) -> dict:
    """The item comes back by itself when it's ticked off (rule), or no longer ("off")."""
    p = p or path()
    off = (rule or "").strip().lower() in ("off", "no", "none", "never", "stop", "doesn't repeat", "not")
    with _lock:
        before = p.read_text(encoding="utf8")
        doc = parse(before)
        lst, it = find_item(doc, item)
        if lst["kind"] in ("done", "letgo", "groceries", "grocoff", "wish"):
            raise ValueError(f"{it['title']} is on {_list_label(lst)}: only an open to-do item can repeat.")
        had = repeats_of(it["row"])
        if off:
            if not had:
                return {"ok": True, "said": f"{it['title']} doesn't repeat.", "id": it["id"], "list": lst["key"]}
            words = ""
        else:
            r = _rule(rule)
            base = _base_date(_field(it["row"], "deadline")) or _now().date()
            if r["unit"] in ("month", "year") and "day" not in r and "before" not in r:
                r["day"] = base.day
            if r["unit"] == "year" and "month" not in r:
                r["month"] = base.month
            words = _words_of(r)
            if words == had:
                return {"ok": True, "said": f"{it['title']} already repeats {words}.", "id": it["id"],
                        "list": lst["key"]}
        cells = list(it["cells"]) + [""] * (len(lst["columns"]) - len(it["cells"]))
        k = _note_at(lst)
        note = _REPEATS.sub("", cells[k]).strip()
        cells[k] = (f"Repeats: {words}. " + note).strip() if words else note
        first = None
        if words and not _base_date(_field(it["row"], "deadline")):
            # no date yet: the first one becomes its deadline, so ticking it off early doesn't bring the same one back
            first = next_date(words, None)
            if not _set_cell(lst, cells, "deadline", first.isoformat()):
                cells[k] = (cells[k] + f" Next: {first.isoformat()}.").strip()
        lines = list(doc["lines"])
        lines[it["line"]] = _row_line(cells)
        stamp = _now().strftime("%Y-%m-%d %H:%M")
        what = f"repeats {words}" if words else "doesn't repeat any more"
        lines = _insert_log(lines, f"- {stamp}: {it['title']}: {what} ({_list_label(lst)}){_by(by)}.")
        _write(p, before, lines, f"{it['title']}: {what}", by=by)
    said = f"{it['title']}: {what}."
    if first:
        said += f" The first one is {_say_date(first.isoformat())}."
    elif words:
        nd = _base_date(_field(it["row"], "deadline"))
        said += " When it's ticked off it comes back for " + _say_date(next_date(words, nd).isoformat()) + "."
    return {"ok": True, "said": said, "id": it["id"], "list": lst["key"], "repeats": words}

# ---- the time an item takes ----------------------------------------------------------------------------------------

_TIME = re.compile(r"(?<![\w])Time: (.+?)\.(?=\s|$)")
TIME_MAX = 24 * 60  # a day at most
_TIME_KINDS = ("commit", "q1", "q2", "q3", "q4", "other")  # the lists whose items are to-dos (not timed: marked)


def time_words(minutes: int | None) -> str:
    """How a time shows: under an hour "45 min", from an hour up "1 hour", "1 hour 30", "2 hours 15"."""
    if not minutes:
        return ""
    h, m = divmod(int(minutes), 60)
    if not h:
        return f"{m} min"
    return f"{h} hour{'s' if h > 1 else ''}" + (f" {m}" if m else "")


def parse_time(text: str) -> int:
    """A time said loosely, in minutes: 45, 45 min, 1.5h, 1,5 uur, 1h30, 1:30, 2 hours, 1 hour 30, half an hour."""
    t = re.sub(r"\s+", " ", (text or "").strip().lower()).rstrip(".")
    t = re.sub(r"(\d),(\d)", r"\1.\2", t)
    t = re.sub(r"\ba (quarter|half)\b", r"\1", t)
    words = {"half an hour": 30, "half hour": 30, "quarter of an hour": 15, "quarter hour": 15, "an hour": 60,
             "one hour": 60, "an hour and a half": 90, "one and a half hours": 90, "hour and a half": 90}
    if t in words:
        return words[t]
    mins = None
    m = re.fullmatch(r"(\d{1,2}):(\d\d)", t)
    if m:
        mins = int(m.group(1)) * 60 + int(m.group(2))
    else:
        m = re.fullmatch(r"(\d+(?:\.\d+)?)\s*(?:h|hr|hrs|hour|hours|u|uur)(?![a-z])\s*(?:and\s+)?(?:(\d+)\s*(?:m|min|mins|minute|minutes)?)?", t)
        if m:
            mins = round(float(m.group(1)) * 60) + int(m.group(2) or 0)
        else:
            m = re.fullmatch(r"(\d+)\s*(?:m|min|mins|minute|minutes)?", t)
            if m:
                mins = int(m.group(1))
    if mins is None:
        raise ValueError(f"{text!r} isn't a time HQ knows: say it in minutes or hours, like 45, 45 min, 1.5h, 1h30 "
                         "or 2 hours")
    if not 1 <= mins <= TIME_MAX:
        raise ValueError("a time is a minute up to a day")
    return mins


def time_of(row: dict) -> int | None:
    """The item's time in minutes, kept in its Notes as "Time: 1 hour 30." (None when it has none)."""
    m = _TIME.search(_field(row, "notes") or "")
    if not m:
        return None
    try:
        return parse_time(m.group(1))
    except ValueError:
        return None


def set_time(item: str, value: str, by: str = "", p: Path | None = None) -> dict:
    """The time the item takes (in its Notes, so it goes with it everywhere), or none any more ("off")."""
    p = p or path()
    off = (value or "").strip().lower() in ("", "off", "no", "none", "clear", "remove")
    mins = None if off else parse_time(value)
    with _lock:
        before = p.read_text(encoding="utf8")
        doc = parse(before)
        lst, it = find_item(doc, item)
        if lst["kind"] not in _TIME_KINDS:
            raise ValueError(f"{it['title']} is on {_list_label(lst)}: only an open to-do item takes a time.")
        had = time_of(it["row"])
        if had == mins:
            said = f"{it['title']} already takes {time_words(mins)}." if mins else f"{it['title']} has no time."
            return {"ok": True, "said": said, "id": it["id"], "list": lst["key"], "minutes": mins}
        cells = list(it["cells"]) + [""] * (len(lst["columns"]) - len(it["cells"]))
        k = _note_at(lst)
        note = re.sub(r"\s{2,}", " ", _TIME.sub("", cells[k])).strip()
        cells[k] = (f"Time: {time_words(mins)}. " + note).strip() if mins else note
        lines = list(doc["lines"])
        lines[it["line"]] = _row_line(cells)
        stamp = _now().strftime("%Y-%m-%d %H:%M")
        what = f"takes {time_words(mins)}" if mins else "no time any more"
        lines = _insert_log(lines, f"- {stamp}: {it['title']}: {what} ({_list_label(lst)}){_by(by)}.")
        _write(p, before, lines, f"{it['title']}: {what}", by=by)
    return {"ok": True, "said": f"{it['title']}: {what}.", "id": it["id"], "list": lst["key"], "minutes": mins}



# ---- an item's notes, its deadline, active or passive, and who it's for, changed after it was made ------------------
# 9 December 2026, in the user's words: "There is a notes section right under this item. So why can't you put it
# there?" and "everyone needs to have access to edits. Basic things within the app". Until then these were only set
# when an item was made (add --notes …). Each is one change to the item's own row, with its log line and undo, on an
# open to-do item only: what's done or let go is the record and stays as it is.

_FIELD_MARKS = {"for": re.compile(r"(?<![\w])For: (.+?)\.(?=\s|$)"),
                "type": re.compile(r"(?<![\w])Type: (.+?)\.(?=\s|$)"),
                "deadline": re.compile(r"(?<![\w])Deadline: (.+?)\.(?=\s|$)")}
_OWN_MARK = re.compile(r"(?<![\w])(Time|Repeats|Under|Ticked off|Renamed from): ")  # what HQ keeps in the notes itself
_OFF = ("", "off", "no", "none", "clear", "remove")


def _editable(lst: dict, it: dict) -> None:
    if lst["kind"] not in _TIME_KINDS:
        raise ValueError(f"{it['title']} is on {_list_label(lst)}: only an open to-do item can be changed.")
    if it["ticked"]:
        raise ValueError(f"{it['title']} is ticked off: open it again first (open ITEM), then change it.")


def _has_column(lst: dict, name: str) -> bool:
    return any(i and any(c.lower() == w or c.lower().startswith(w + " ") or c.lower().startswith(w + "(")
                         for w in _FIELDS[name]) for i, c in enumerate(lst["columns"]))


def _own_marks(lst: dict, it: dict, cell: str) -> tuple[list[str], str]:
    """The notes cell as what HQ keeps there itself (the time, the repeat, what it sits under, a field the list has no
    column for) and the rest: the notes as they were written."""
    marks, rest = [], cell
    pats = [_TIME, _REPEATS, _TICKED, _RENAMED] + [m for n, m in _FIELD_MARKS.items() if not _has_column(lst, n)]
    for pat in pats:
        for m in pat.finditer(rest):
            marks.append(m.group(0))
        rest = pat.sub("", rest)
    if it["up"] is not None and f"Under: {it['up']['title']}." in rest:
        marks.append(f"Under: {it['up']['title']}.")
        rest = rest.replace(f"Under: {it['up']['title']}.", "")
    return marks, _tidy(rest)


def _note_shown(lst: dict, it: dict) -> str:
    """An item's notes as the app shows them: without what has its own place on the screen (the time, what it sits
    under, when it was ticked off, on an open item how it comes back), the breaks as new lines. Notes laid out over several lines stand on their own, and
    whatever else HQ keeps in the notes (the repeat, an old name, who it's for) follows as a last line of its own."""
    cell = _field(it["row"], "notes")
    if not cell:
        return ""
    marks, free = _own_marks(lst, it, cell)
    own_row = ("Time: ", "Under: ", "Ticked off: ") + (("Repeats: ",) if lst["kind"] in _TIME_KINDS else ())
    if BR not in free:  # one line, as it always was
        x = _TICKED.sub("", _TIME.sub("", cell, count=1))
        if "Repeats: " in own_row:  # an open item shows how it comes back in a row of its own
            x = _REPEATS.sub("", x)
        if it["up"] is not None:
            x = x.replace(f"Under: {it['up']['title']}.", "")
        return _tidy(x)
    rest = [m for m in marks if not m.startswith(own_row)]
    return _lines(free) + ("\n\n" + " ".join(rest) if rest else "")


def _short(text: str, n: int = 80) -> str:
    text = _tidy(text.replace(BR, " "))
    return text if len(text) <= n else text[:n - 1].rstrip() + "…"


def set_notes(item: str, text: str, replace: bool = False, by: str = "", p: Path | None = None) -> dict:
    """Add to an item's notes (what's there stays), or with replace put new notes in their place ("off": none). What HQ
    keeps in the notes itself (the time, the repeat, what it sits under) stays either way."""
    p = p or path()
    text = _breaks(text)  # the line breaks stay: a list in the notes is a list in the app
    off = text.lower() in _OFF
    if off and not replace:
        raise ValueError("What goes in its notes? (To empty them: notes ITEM off --replace.)")
    m = None if off else _OWN_MARK.search(text)
    if m:
        how = {"Time": "time ITEM VALUE", "Repeats": "repeat ITEM RULE", "Under": "under ITEM PARENT",
               "Ticked off": "done ITEM", "Renamed from": "rename ITEM NEW"}[m.group(1)]
        raise ValueError(f"\"{m.group(1)}: \" in the notes is how the list keeps that itself: use {how} for it, "
                         f"or say it in other words.")
    with _lock:
        before = p.read_text(encoding="utf8")
        doc = parse(before)
        lst, it = find_item(doc, item)
        _editable(lst, it)
        cells = list(it["cells"]) + [""] * (len(lst["columns"]) - len(it["cells"]))
        k = _note_at(lst)
        marks, had = _own_marks(lst, it, cells[k])
        if replace:
            if had == ("" if off else text):
                said = f"{it['title']} has no notes." if off else f"{it['title']}: its notes already say that."
                return {"ok": True, "said": said, "id": it["id"], "list": lst["key"]}
            front = [x for x in marks if x.startswith(("Time: ", "Repeats: "))]
            back = [x for x in marks if x not in front]
            cells[k] = _tidy(" ".join(front + ([] if off else [text]) + back))
            what = "notes emptied" if off else f"notes replaced: \"{_short(text)}\""
            said = f"{it['title']}: its notes are empty now." if off else f"{it['title']}: its notes are replaced."
        else:
            if text in had:
                return {"ok": True, "said": f"{it['title']}: that's already in its notes.", "id": it["id"],
                        "list": lst["key"]}
            if BR in text or BR in had:  # laid out over lines: the new words start on their own, after an empty line
                front = [x for x in marks if x.startswith(("Time: ", "Repeats: "))]
                back = [x for x in marks if x not in front]
                cells[k] = _tidy(" ".join(front + [BR.join(x for x in (had, "", text) if x or had)] + back))
            else:
                cells[k] = _tidy(f"{cells[k]} {text}")
            what = f"added to its notes: \"{_short(text)}\""
            said = f"{it['title']}: added to its notes."
        lines = list(doc["lines"])
        lines[it["line"]] = _row_line(cells)
        stamp = _now().strftime("%Y-%m-%d %H:%M")
        lines = _insert_log(lines, f"- {stamp}: {it['title']}: {what} ({_list_label(lst)}){_by(by)}.")
        _write(p, before, lines, f"{it['title']}: {what}", by=by)
    return {"ok": True, "said": said, "id": it["id"], "list": lst["key"]}


def set_field(item: str, name: str, value: str, by: str = "", p: Path | None = None) -> dict:
    """An item's deadline, its type (active or passive) or who it's for: set, changed, or taken off ("off"). In the
    list's own column where it has one, else in the item's notes ("For: …."), as a moved row keeps it."""
    if name not in _FIELD_MARKS:
        raise ValueError("deadline, type or for")
    p = p or path()
    value = _tidy((value or "").replace("\n", " "))
    off = value.lower() in _OFF
    if name == "type" and not off:
        value = value.lower()
        if value not in ("active", "passive"):
            raise ValueError("The type is active (picked by them) or passive (what life throws at them), or off.")
    label = {"deadline": "Deadline", "type": "Type", "for": "For"}[name]
    with _lock:
        before = p.read_text(encoding="utf8")
        doc = parse(before)
        lst, it = find_item(doc, item)
        _editable(lst, it)
        cells = list(it["cells"]) + [""] * (len(lst["columns"]) - len(it["cells"]))
        k = _note_at(lst)
        mark = _FIELD_MARKS[name]
        in_notes = mark.search(cells[k])
        if _has_column(lst, name):
            old = _field(it["row"], name) or (in_notes.group(1) if in_notes else "")
            if in_notes:  # one place: the column
                cells[k] = _tidy(mark.sub("", cells[k]))
            _set_cell(lst, cells, name, "" if off else value)
        else:
            old = in_notes.group(1) if in_notes else ""
            if not off:
                value = value.rstrip(".").strip()
                if ". " in value:
                    raise ValueError(f"Without a full stop in it, please: on {_list_label(lst)} it's kept in the notes.")
            note = _tidy(mark.sub("", cells[k]))
            cells[k] = note if off else _tidy(f"{note} {label}: {value}.")
        new = "" if off else value
        if old == new and _row_line(cells) == _row_line(list(it["cells"]) + [""] * (len(lst["columns"]) - len(it["cells"]))):
            none = {"deadline": "has no deadline", "type": "has no type", "for": "isn't for anyone in particular"}[name]
            has = {"deadline": f"already has {new} as its deadline", "type": f"is already {new}",
                   "for": f"is already for {new}"}[name]
            return {"ok": True, "said": f"{it['title']} {has if new else none}.", "id": it["id"], "list": lst["key"]}
        what = ({"deadline": f"deadline {new}", "type": f"{new} now", "for": f"for {new}"}[name] if new else
                {"deadline": "no deadline any more", "type": "no type any more",
                 "for": "not for anyone in particular any more"}[name])
        lines = list(doc["lines"])
        lines[it["line"]] = _row_line(cells)
        stamp = _now().strftime("%Y-%m-%d %H:%M")
        lines = _insert_log(lines, f"- {stamp}: {it['title']}: {what} ({_list_label(lst)}){_by(by)}.")
        _write(p, before, lines, f"{it['title']}: {what}", by=by)
    return {"ok": True, "said": f"{it['title']}: {what}.", "id": it["id"], "list": lst["key"]}


def undo(by: str | None = None) -> dict:
    """The last change made through here by `by` (his taps are "in the app"), put back. F115: also when someone else
    changed the list since, elsewhere in it: only that change is taken out, theirs stays. Without `by`, the newest
    change of anyone, as before."""
    with _lock:
        slots = _undo_slots()
        if by is None:
            key = max(slots, key=lambda k: slots[k].get("seq") or 0, default=None)  # the newest of anyone's
        else:
            key = by if by in slots else None
        if key is None:
            return {"ok": False, "said": "Nothing to undo."}
        u = slots[key]
        if u.get("lists"):  # a grocery changed through here: the lists' own undo
            import lists as _lists
            slots.pop(key, None)
            try:
                t = _undo_file().with_name(f"{_undo_file().name}.{os.getpid()}.tmp")
                t.write_text(json.dumps({"slots": slots}), encoding="utf8")
                os.replace(t, _undo_file())
            except OSError:
                pass
            r = _lists.undo()
            return {"ok": r["ok"], "said": r["said"] if not r["ok"] else f"Undone: {u.get('what', 'the last change')}."}
        p = Path(u["file"])
        try:
            now_text = p.read_text(encoding="utf8")
        except OSError:
            return {"ok": False, "said": "The list isn't there."}
        exact = hashlib.sha1(now_text.encode()).hexdigest() == u.get("after_sha")
        if exact:
            back = u["before"]
        else:
            new = _reverse(u["after"].splitlines(), u["before"].splitlines(), now_text.splitlines()) \
                if isinstance(u.get("after"), str) else None
            if new is None:
                return {"ok": False, "said": "The list changed right there since, so it can't be undone from here."}
            back = "\n".join(new) + ("\n" if now_text.endswith("\n") else "")
        tmp = hqlock.tmp(p)
        tmp.write_text(back, encoding="utf8")
        os.replace(tmp, p)
        if isinstance(u.get("links_before"), dict):  # H243
            if exact or not isinstance(u.get("links_after"), dict):
                _save_links(u["links_before"])
            else:  # only the links this change made, back as they were
                cur = _links()
                was, aft = u["links_before"].get("links") or {}, u["links_after"].get("links") or {}
                for k in set(was) | set(aft):
                    if was.get(k) != aft.get(k):
                        if k in was:
                            cur.setdefault("links", {})[k] = was[k]
                        else:
                            cur.get("links", {}).pop(k, None)
                _save_links(cur)
        slots.pop(key, None)
        try:
            t = _undo_file().with_name(f"{_undo_file().name}.{os.getpid()}.tmp")
            t.write_text(json.dumps({"slots": slots}), encoding="utf8")
            os.replace(t, _undo_file())
        except OSError:
            pass
    back = 0
    if u.get("swept"):
        try:
            import loose_ends  # F43: what was cleared with it comes back too
            back = loose_ends.put_back(u["swept"], p)
        except Exception:
            back = 0
    return {"ok": True, "said": f"Undone: {u.get('what', 'the last change')}." + (
        f" Put back what was cleared with it ({back})." if back else "")}


# ---- H243: planned in a calendar block, linked by hand -----------------------------------------------------------

_DAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")


def links_file() -> Path:
    import agenda
    return Path(os.environ.get("HQ_CALENDAR_TODO") or agenda.data_file().with_name("calendar-todo.json"))


def _norm(title: str) -> str:
    return re.sub(r"\s+", " ", (title or "").strip().lower())


def _links() -> dict:
    try:
        s = json.loads(links_file().read_text(encoding="utf8"))
        return s if isinstance(s, dict) and isinstance(s.get("links"), dict) else {"links": {}}
    except (OSError, ValueError):
        return {"links": {}}


def _save_links(s: dict) -> None:
    f = links_file()
    f.parent.mkdir(parents=True, exist_ok=True)
    tmp = hqlock.tmp(f)
    tmp.write_text(json.dumps(s, indent=1, ensure_ascii=False) + "\n", encoding="utf8")
    os.replace(tmp, f)


def _events() -> tuple[list[dict], dict]:
    """The last read of the calendar, and which appointment ids stand for a mark id (as appt_notes does)."""
    try:
        import agenda
        events = agenda._read().get("events") or []
    except Exception:
        events = []
    try:
        import planning
        by = planning._index(planning._marks(planning._read()))[0]
    except Exception:
        by = {}
    return events, by


def _looked() -> float:
    """When the calendar was last read (0 when never)."""
    try:
        import agenda
        return float(agenda._read().get("looked") or 0)
    except Exception:
        return 0.0


def _ts(start: str) -> float:
    try:
        return datetime.fromisoformat(start).timestamp()
    except (TypeError, ValueError):
        return 0.0


def short_when(start: str, now: float | None = None) -> str:
    """How a planned block reads on a row: "Today 10:00", "Wednesday 10:00" within the coming week, else
    "Wed 4 Nov, 10:00". The wording is Claude's choice."""
    try:
        d = datetime.fromisoformat(start)
    except (TypeError, ValueError):
        return ""
    d = d.astimezone() if d.tzinfo else d
    today = datetime.fromtimestamp(now or _now().timestamp()).date()
    days = (d.date() - today).days
    t = d.strftime("%H:%M")
    if days == 0:
        return f"Today {t}"
    if days == 1:
        return f"Tomorrow {t}"
    if 1 < days < 7:
        return f"{_DAYS[d.weekday()].capitalize()} {t}"
    return f"{d.strftime('%a')} {d.day} {d.strftime('%b')}, {t}"


def _block(e: dict, now: float) -> dict:
    return {"id": e.get("id", ""), "title": e.get("title", ""), "start": e.get("start", ""), "end": e.get("end", ""),
            "calendar": e.get("calendar", ""), "short": short_when(e.get("start", ""), now),
            "past": bool(e.get("end")) and _ts(e.get("end", "")) < now}


def _own_links(events: list[dict]) -> list[dict]:
    """The to-do items that have an appointment of their own (made for the item, `plan ITEM --event`), each with the
    appointment's times as the calendar has them now, or as they were linked while the last read doesn't show it yet."""
    out = []
    for ln in _links()["links"].values():
        if not isinstance(ln, dict) or not ln.get("own"):
            continue
        e = next((x for x in events if x.get("id") == ln.get("block")
                  or (ln.get("gid") and x.get("gid") == ln.get("gid"))), None)
        out.append({"ids": {ln.get("block"), (e or {}).get("id")} - {None, ""}, "gid": ln.get("gid") or "",
                    "start": (e or ln).get("start", ""), "end": (e or ln).get("end", ""), "item": ln.get("item", "")})
    return out


def _is_own(e: dict, own: list[dict]) -> dict | None:
    """The own appointment of a to-do item this event is, or None (then it's a block things can be planned into)."""
    return next((o for o in own if e.get("id") in o["ids"] or (o["gid"] and e.get("gid") == o["gid"])), None)


def _minutes(start: str, end: str) -> int:
    return max(0, round((_ts(end) - _ts(start)) / 60)) if start and end else 0


def blocks(days: int = 14, now: float | None = None) -> list[dict]:
    """The calendar's timed blocks from now (still running included) to DAYS ahead, soonest first: what an item can be
    planned into. A day's all-day label isn't a block, and neither is an appointment that is a to-do item's own. Each
    block says its kind (from its colour, kinds.py), its length in minutes, and how many of those are already taken
    by to-do items' own appointments inside it."""
    t = now or _now().timestamp()
    events, _ = _events()
    own = _own_links(events)
    try:
        import kinds as _kinds
        ks = _kinds.kinds()
    except Exception:
        _kinds, ks = None, []
    names = {k["id"]: k["name"] for k in ks}
    out = []
    for e in events:
        if e.get("all_day") or not e.get("start") or _ts(e.get("end") or e["start"]) <= t \
                or _ts(e["start"]) >= t + days * 86400 or _is_own(e, own):
            continue
        b = _block(e, t)
        kid = _kinds.kind_of(e.get("gcolor"), ks) if _kinds else ""
        a, z = _ts(e["start"]), _ts(e.get("end") or e["start"])
        # counted once where they overlap: a main item's block holds its sub-items' appointments
        spans = sorted((max(a, _ts(o["start"])), min(z, _ts(o["end"]))) for o in own if o["start"] and o["end"])
        taken, upto = 0.0, a
        for x, y in spans:
            if y > max(x, upto):
                taken += y - max(x, upto)
                upto = y
        b.update({"cal": e.get("cal", ""), "kind": kid, "kind_name": names.get(kid, ""),
                  "color_id": str(e.get("gcolor") or "") if kid else "",
                  "minutes": _minutes(e["start"], e.get("end", "")), "taken": round(taken / 60)})
        out.append(b)
    out.sort(key=lambda b: _ts(b["start"]))
    return out


def day_labels(days: int = 14, now: float | None = None) -> list[dict]:
    """Each day from today to DAYS ahead with the titles of its all-day appointments (a day's label, its theme)."""
    t = now or _now().timestamp()
    events, _ = _events()
    today = datetime.fromtimestamp(t).date()
    out = []
    for n in range(days):
        d = (today + timedelta(days=n)).isoformat()
        labels = [e.get("title", "") for e in events if e.get("all_day") and (e.get("start") or "")[:10] <= d
                  and (d < (e.get("end") or "")[:10] if e.get("end") else (e.get("start") or "")[:10] == d)]
        out.append({"day": d, "labels": labels})
    return out


def _plans(now: float | None = None):
    """A function from an item's name to its planned block, as the calendar has it now (None when not planned)."""
    links = _links()["links"]
    if not links:
        return lambda title: None
    t = now or _now().timestamp()
    events, by = _events()

    def one(title: str) -> dict | None:
        ln = links.get(_norm(title))
        if not isinstance(ln, dict):
            return None
        key = ln.get("block", "")
        e = (next((x for x in events if x.get("id") == key), None)
             or next((x for x in events if by.get(x.get("id")) == key or x.get("mark_id") == key), None)
             or next((x for x in events if ln.get("gid") and x.get("gid") == ln.get("gid")), None))
        b = _block(e or ln, t)
        b["id"] = key
        b["seen"] = e is not None  # False: not in the last read of the calendar, so its time as it was linked
        b["own"] = bool(ln.get("own"))  # an appointment made for this item alone, not a block several share
        b["estimate"] = bool(ln.get("estimate"))  # a session to work out how long it takes, not the work itself
        if e is None and ln.get("own") and float(ln.get("ts") or 0) >= _looked():
            b["seen"] = None  # made after the last read of the calendar: not missing, just not read yet
        o = links.get(_norm(title) + OWN_TIME)
        if isinstance(o, dict):  # a main item's own time, the last appointment in its block
            b["own_time"] = {"start": o.get("start", ""), "end": o.get("end", ""),
                             "short": short_when(o.get("start", ""), t)}
        return b
    return one


def _find_block(want: str, now: float) -> dict:
    """BLOCK: an id, or words of its title with a day and a time when more than one fits."""
    events, by = _events()
    want = (want or "").strip()
    e = next((x for x in events if x.get("id") == want or by.get(x.get("id")) == want), None)
    if e:
        return e
    w = want.lower()
    cands = [x for x in events if not x.get("all_day") and x.get("start")]
    day = None
    m = re.search(r"\d{4}-\d\d-\d\d", w)
    if m:
        day = m.group(0)
        w = w.replace(day, " ")
    else:
        today = datetime.fromtimestamp(now).date()
        if re.search(r"\btoday\b", w):
            day, w = today.isoformat(), re.sub(r"\btoday\b", " ", w)
        elif re.search(r"\btomorrow\b", w):
            from datetime import timedelta
            day, w = (today + timedelta(days=1)).isoformat(), re.sub(r"\btomorrow\b", " ", w)
        else:
            for i, dn in enumerate(_DAYS):
                if re.search(r"\b" + dn + r"\b", w):
                    from datetime import timedelta
                    day = (today + timedelta(days=(i - today.weekday()) % 7)).isoformat()
                    w = re.sub(r"\b" + dn + r"\b", " ", w)
                    break
    hm = re.search(r"\b(\d{1,2})[:.](\d\d)\b", w)
    at = f"{int(hm.group(1)):02d}:{hm.group(2)}" if hm else None
    if hm:
        w = w.replace(hm.group(0), " ")
    words = [x for x in re.findall(r"[\w']+", w) if x not in ("at", "on", "the", "block", "from")]
    if day:
        cands = [x for x in cands if x["start"][:10] == day]
    else:  # no day said: only what's still to come
        cands = [x for x in cands if _ts(x.get("end") or x["start"]) > now]
    if at:
        cands = [x for x in cands if x["start"][11:16] == at]
    if words:
        cands = [x for x in cands if all(k in x.get("title", "").lower() for k in words)]
    if not words and not day and not at:
        cands = []
    cands.sort(key=lambda x: _ts(x["start"]))
    if not cands:
        raise KeyError(f"No calendar block fits {want!r}. python3 app/todo.py blocks lists them with their ids.")
    if len(cands) > 1 and not (day and at):
        raise ValueError("More than one block fits; say the day and time, or its id: " + "; ".join(
            f"{x.get('title', '')} {short_when(x['start'], now)} #{x.get('id', '')}" for x in cands[:8]))
    return cands[0]


def plan(item: str, block: str, by: str = "", p: Path | None = None) -> dict:
    """H243: the item planned in a calendar block, by hand. One block can hold several items; an item has one block
    (planning it again moves the link)."""
    p = p or path()
    t = _now().timestamp()
    with _lock:
        before = p.read_text(encoding="utf8")
        doc = parse(before)
        lst, it = find_item(doc, item)
        if lst["kind"] in ("done", "letgo", "grocoff"):
            raise ValueError(f"{it['title']} is on {_list_label(lst)}, so there's nothing to plan.")
        why = _hold(lst, it, _plans(t))
        if why:
            raise ValueError(why)
        e = _find_block(block, t)
        o = _is_own(e, _own_links(_events()[0]))
        if o and _norm(o["item"]) != _norm(it["title"]):
            raise ValueError(f"{e.get('title', 'That appointment')} is {o['item']}'s own appointment, not a block to "
                             "plan into.")
        if o:
            return {"ok": True, "said": f"{it['title']} is already planned in its own appointment.", "id": it["id"],
                    "list": lst["key"]}
        links = _links()
        was = json.loads(json.dumps(links))
        key = e.get("mark_id") or e.get("id", "")
        links["links"][_norm(it["title"])] = {"item": it["title"], "block": key, "title": e.get("title", ""),
                                              "start": e.get("start", ""), "end": e.get("end", ""),
                                              "calendar": e.get("calendar", ""), "at": _now().strftime("%Y-%m-%d %H:%M")}
        import agenda
        when = agenda.when_words(e)
        stamp = _now().strftime("%Y-%m-%d %H:%M")
        what = f"planned in {e.get('title', 'a block')} ({when})"
        lines = _insert_log(list(doc["lines"]), f"- {stamp}: {it['title']}: {what}{_by(by)}.")
        _write(p, before, lines, f"{it['title']}: {what}", links_before=was, links_after=links, by=by)
        _save_links(links)
    return {"ok": True, "said": f"{it['title']}: {what}.", "id": it["id"], "list": lst["key"]}


def plan_own(item: str, event: str, cal: str, start: str, end: str, title: str = "", by: str = "",
             p: Path | None = None, estimate: bool = False, own_time: bool = False) -> dict:
    """The item linked to an appointment made for it alone, just now, with the calendar connector: EVENT is the id
    the connector gave back, CAL the calendar it was made in, START and END its times as sent. HQ's saved copy of the
    calendar doesn't hold it yet, so the link keeps the times and the Google id; the next read of the calendar gives
    the appointment HQ's own id for that calendar and id, and the link is matched to it by either one."""
    p = p or path()
    if not (event or "").strip():
        raise ValueError("the appointment's id, as the calendar gave it back, is needed")
    try:
        a, z = datetime.fromisoformat(start), datetime.fromisoformat(end)
    except (TypeError, ValueError):
        raise ValueError("its start and end, as YYYY-MM-DDTHH:MM (with the offset, as sent to the calendar)")
    if z <= a:
        raise ValueError("its end comes after its start")
    import agenda
    cal = (cal or "primary").strip()
    with _lock:
        before = p.read_text(encoding="utf8")
        doc = parse(before)
        lst, it = find_item(doc, item)
        if lst["kind"] in ("done", "letgo", "grocoff"):
            raise ValueError(f"{it['title']} is on {_list_label(lst)}, so there's nothing to plan.")
        if estimate and own_time:
            raise ValueError("an estimate session, or the item's own time: one of the two")
        if not estimate:  # the work itself: not while something under it has no time and no estimate session
            why = _hold(lst, it, _plans())
            if why:
                raise ValueError(why)
        events = _events()[0]
        seen = next((x for x in events if x.get("gid") == event.strip()), None)
        links = _links()
        was = json.loads(json.dumps(links))
        e = {"title": (title or "").strip() or it["title"], "start": start, "end": end}
        links["links"][_norm(it["title"]) + (OWN_TIME if own_time else "")] = {
            "item": it["title"], "block": (seen or {}).get("id") or agenda._event_id(cal, event.strip()),
            "gid": event.strip(), "cal": cal, "title": e["title"], "start": start, "end": end,
            "calendar": (seen or {}).get("calendar", ""), "own": True, "at": _now().strftime("%Y-%m-%d %H:%M"),
            "ts": _now().timestamp()} | ({"estimate": True} if estimate else {}) | (
                {"part": "own time"} if own_time else {})
        stamp = _now().strftime("%Y-%m-%d %H:%M")
        what = (f"its estimate session is planned ({agenda.when_words(e)})" if estimate
                else f"its own time is planned ({agenda.when_words(e)})" if own_time
                else f"planned in its own appointment ({agenda.when_words(e)})")
        lines = _insert_log(list(doc["lines"]), f"- {stamp}: {it['title']}: {what}{_by(by)}.")
        _write(p, before, lines, f"{it['title']}: {what}", links_before=was, links_after=links, by=by)
        _save_links(links)
    return {"ok": True, "said": f"{it['title']}: {what}.", "id": it["id"], "list": lst["key"]}


def unplan(item: str, by: str = "", p: Path | None = None) -> dict:
    p = p or path()
    with _lock:
        before = p.read_text(encoding="utf8")
        doc = parse(before)
        lst, it = find_item(doc, item)
        links = _links()
        if _norm(it["title"]) not in links["links"] and _norm(it["title"]) + OWN_TIME not in links["links"]:
            return {"ok": True, "said": f"{it['title']} isn't planned in a block.", "id": it["id"], "list": lst["key"]}
        was = json.loads(json.dumps(links))
        mine = links["links"].pop(_norm(it["title"]) + OWN_TIME, None)  # its own-time appointment goes with it
        ln = links["links"].pop(_norm(it["title"]), None) or mine
        stamp = _now().strftime("%Y-%m-%d %H:%M")
        what = f"no longer planned in {ln.get('title') or 'its block'}" + (
            " (its own appointment stays in the calendar)" if ln.get("own") else "")
        lines = _insert_log(list(doc["lines"]), f"- {stamp}: {it['title']}: {what}{_by(by)}.")
        _write(p, before, lines, f"{it['title']}: {what}", links_before=was, links_after=links, by=by)
        _save_links(links)
    return {"ok": True, "said": f"{it['title']}: {what}.", "id": it["id"], "list": lst["key"]}


def blocks_text(days: int = 14) -> str:
    bs = blocks(days)
    if not bs:
        return "No calendar blocks coming up in the last read of the calendar."
    import agenda
    labels = {d["day"]: d["labels"] for d in day_labels(days)}
    out, day = ["Calendar blocks coming up, by day (plan ITEM BLOCK takes the id after #; a to-do item's own "
                "appointment isn't a block and isn't listed):"], None
    for b in bs:
        d = b["start"][:10]
        if d != day:
            day = d
            out.append(f"{_say_date(d)}" + (f" (the day's label: {', '.join(labels[d])})" if labels.get(d) else ""))
        out.append(f"- {b['title']} ({agenda.when_words(b)}; {b['calendar'] or 'Main'}; "
                   f"{b['kind_name'] or 'no kind'}{', colorId ' + b['color_id'] if b.get('color_id') else ''}; "
                   f"{b['minutes']} min, {b['taken']} taken by planned items) "
                   f"#{b['id']} cal {b['cal'] or '?'}")
    return "\n".join(out)


# ---- for a call ------------------------------------------------------------------------------------------------

def about(item_id: str, p: Path | None = None) -> dict | None:
    """One item by its id, for a call started from it in the app."""
    if not item_id:
        return None
    for lst in read(p).get("lists", []):
        for it in lst["items"]:
            if it["id"] == item_id:
                return {**it, "kind": "todo", "list": lst["name"], "list_num": lst["num"]}
    return None


def when_line(it: dict) -> str:
    return f"{it.get('title', '')} (to-do, {it.get('list', '')})".replace("\n", " ")


def greetings(it: dict, name: str = "") -> list[str]:
    """The call system's greeting on a call about a to-do item (spoken, so plain words only). Wording Claude's choice."""
    title = re.sub(r"[^\w\s,.'&:/-]", "", it.get("title", "")).strip() or "this one"
    title = title.split(":")[0].strip() or title
    n = f", {name}" if name else ""
    return [f"Hi{n}. About {title}. Where are you with it?", f"Hey{n}. Let's look at {title}. What's on your mind?"]


def call_note(it: dict, user: str = "the user") -> str:
    lines = [f"Item: {it.get('title', '')}", f"List: {it.get('list', '')}"]
    for c, v in it.get("fields") or []:
        lines.append(f"{c}: {v}")
    for d in it.get("details") or []:
        lines.append(f"In their own words: {d}")
    if it.get("planned"):
        lines.append(f"Planned in the calendar: {it['planned']['title']}, {it['planned']['short']}")
    if it.get("under_title"):
        lines.append(f"It sits under: {it['under_title']}")
    if it.get("subs"):
        lines.append(f"Under it: {it.get('sub_open', 0)} open, {it.get('sub_done', 0)} ticked off"
                     + (f", in all {it['total']}" if it.get("total") else ""))
    return (
        f"{user} started this call by tapping an item on the to-do list in HQ, so this call is about it. The call "
        "system greets them by naming it; pick it up from their answer, without reading it all back, and help with "
        "whatever it needs: the next small step, a time for it in the calendar, moving it to another list, letting it "
        "go or ticking it off (the to-do list's own commands, as the call rules say).\n"
        "<todo>\n" + "\n".join(lines) + "\n</todo>\n"
    )


def show(want: str, p: Path | None = None) -> str:
    """One item in full, in their own words (Fable, 27 October 2026: the library behind the briefing): its list, every
    field it has, and its details paragraph(s)."""
    d = read(p)
    if d.get("missing"):
        return f"There's no to-do list yet ({d['file']} in the workspace)."
    lst, it = find_item(d, want)
    out = [f"{it['title']} (on {lst['num']}. {lst['name']}" if lst.get("num") is not None else f"{it['title']} (on {lst['name']}"]
    out[0] += f"; id {it['id']})"
    for c, v in it.get("fields") or []:
        out.append(f"- {c}: " + v.replace("\n", "\n    "))
    if it.get("repeats"):
        out.append(f"- repeats: {it['repeats']}")
    if it.get("under_title"):
        out.append(f"- under: {it['under_title']}" + (f" (ticked off {it['ticked']})" if it.get("ticked") else ""))
    if it.get("time"):
        out.append(f"- time: {it['time']}" + (" (its own)" if it.get("subs") else ""))
    elif it.get("untimed"):
        out.append("- time: not timed yet")
    if it.get("subs"):
        out.append(f"- under it: {it['sub_open']} open, {it['sub_done']} ticked off"
                   + (f"; in all {it['total']}" if it.get("total") else "")
                   + (f"; {it['sub_untimed']} not timed yet" if it.get("sub_untimed") else ""))
        byid = {x["id"]: x for x in lst["items"]}

        def walk(ids, pad):
            for i in ids:
                x = byid.get(i)
                if not x:
                    continue
                out.append(f"{pad}- {x['title']}" + (" (ticked off)" if x["ticked"] else f" ({x['time']})" if x.get("time")
                                                       else " (not timed yet)" if x.get("untimed") else "")
                           + (f" (planned {x['planned']['short']})" if x.get("planned") and x["planned"].get("short") else "")
                           + f" #{x['id']}")
                walk(x["subs"], pad + "  ")
        walk(it["subs"], "  ")
    if it.get("hold"):
        out.append(f"- {it['hold']}")
    if it.get("planned") and it["planned"].get("short"):
        out.append(f"- planned: {it['planned']['short']}"
                   + (" (its estimate session)" if it["planned"].get("estimate") else ""))
    for para in it.get("details") or []:
        out.append("")
        out.append(para)
    return "\n".join(out)


def summary(p: Path | None = None) -> str:
    """The list in a few lines: each list with how many are on it and the first few, the matrix first."""
    d = read(p)
    if d.get("missing"):
        return f"There's no to-do list yet ({d['file']} in the workspace)."
    order = {"commit": 0, "q2": 1, "q1": 2, "q3": 3, "q4": 4, "other": 5, "wish": 6, "groceries": 7, "grocoff": 8, "letgo": 9, "done": 10}
    out = []
    for lst in sorted(d["lists"], key=lambda x: order.get(x["kind"], 5)):
        items = lst["items"]
        label = (f"{lst['num']}. " if lst["num"] is not None else "") + lst["name"]
        if lst["kind"] == "grocoff":
            out.append(f"{label}: {len(items)}" + ("" if not items else ": " + "; ".join(
                f"{it['title']} #{it['id']}" for it in sorted(items, key=lambda x: x["title"].lower()))))
            continue
        if lst["kind"] in ("done", "letgo"):
            out.append(f"{label}: {lst.get('open', len(items))}" + (f", latest {items[0]['title']}" if items else ""))
            continue
        byid = {x["id"]: x for x in items}

        def one(it: dict) -> str:
            # a main item's time is the one number: its own plus what's still open under it
            t = it.get("total") if it.get("subs") else it.get("time")
            w = (it["title"] + (f" [{it['deadline']}]" if it["deadline"] else "")
                 + (" (ticked off)" if it.get("ticked") else f" ({it['status']})" if it["status"] and it["status"] != "open" else "")
                 + (f" ({'estimate session ' if it['planned'].get('estimate') else ''}planned {it['planned']['short']}, "
                    f"{it['planned']['title']})" if it.get("planned") else "")
                 + (f" (repeats {it['repeats']})" if it.get("repeats") and lst["kind"] not in ("done", "letgo") else "")
                 + ("" if it.get("ticked") else f" ({t}{' in all' if it.get('subs') else ''})" if t and lst["kind"] in _TIME_KINDS
                    else " (not timed yet)" if it.get("untimed") else "")
                 + (f" (can't be planned yet: {it['sub_untimed']} under it not timed)" if it.get("hold") else "")
                 + f" #{it['id']}")
            if it.get("subs"):
                w += " {under it: " + "; ".join(one(byid[i]) for i in it["subs"] if i in byid) + "}"
            return w
        mains = [it for it in items if not it.get("under")]
        n = lst.get("open", len(items))
        out.append(f"{label}: {n}" + (f" ({len(mains)} main items)" if n != len(mains) else "")
                   + ("" if not mains else ": " + "; ".join(one(it) for it in mains)))
    if not any(l["kind"] in ("groceries", "grocoff") for l in d["lists"]):  # they're in the lists now
        try:
            import lists as _lists
            out.append(_lists.summary("groceries"))
        except Exception:
            pass
    if d.get("mail"):
        out.append(f"Very important mail waiting for an answer: {len(d['mail'])}")
    return "\n".join(out)


def _opt(args: list[str], name: str) -> str:
    if name in args:
        i = args.index(name)
        v = args[i + 1] if i + 1 < len(args) else ""
        del args[i:i + 2]
        return v
    return ""


def main(argv: list[str]) -> int:
    args = list(argv)
    # H203: on the backup HQ, a change to the list goes to the main one, which writes it (role.WRITES), like the queue.
    if args and args[0] in ("add", "done", "letgo", "move", "tick", "untick", "order", "rename", "undo", "plan",
                             "unplan", "repeat", "time", "under", "open", "notes", "deadline", "type",
                             "for") and not os.environ.get("HQ_ROLE_HERE"):
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "routine"))
        import role
        if role.is_backup():
            return role.forward("todo", list(argv))
    by = _opt(args, "--by")
    cmd = args[0] if args else "summary"
    try:
        if cmd == "summary":
            print(summary())
        elif cmd == "json":
            print(json.dumps(read(), ensure_ascii=False, indent=1))
        elif cmd == "show" and len(args) >= 2:
            print(show(" ".join(args[1:])))
        elif cmd == "add" and len(args) >= 3:
            notes, deadline, type_, for_, und = (_opt(args, "--notes"), _opt(args, "--deadline"), _opt(args, "--type"),
                                                 _opt(args, "--for"), _opt(args, "--under"))
            if len(args) < 3:
                raise ValueError("what to add?")
            print(add(args[1], args[2], notes=notes, deadline=deadline, type_=type_, for_=for_, by=by,
                      under=und)["said"])
        elif cmd == "under" and len(args) >= 3:
            print(under(args[1], args[2], by=by)["said"])
        elif cmd == "open" and len(args) >= 2:
            print(reopen(args[1], by=by)["said"])
        elif cmd == "done" and len(args) >= 2:
            print(done(args[1], args[2] if len(args) > 2 else "", by=by)["said"])
        elif cmd == "letgo" and len(args) >= 2:
            print(letgo(args[1], args[2] if len(args) > 2 else "", by=by)["said"])
        elif cmd == "move" and len(args) >= 3:
            print(move(args[1], args[2], by=by)["said"])
        elif cmd == "tick" and len(args) >= 2:
            print(tick(args[1], by=by)["said"])
        elif cmd == "untick" and len(args) >= 2:
            print(untick(args[1], by=by)["said"])
        elif cmd == "order" and len(args) >= 3 and args[2].strip().isdigit():
            print(order(args[1], int(args[2]), by=by)["said"])
        elif cmd == "rename" and len(args) >= 3:
            print(rename(args[1], args[2], by=by)["said"])
        elif cmd == "undo":
            print(undo(by or None)["said"])
        elif cmd == "blocks":
            print(blocks_text(int(args[1]) if len(args) > 1 and args[1].isdigit() else 14))
        elif cmd == "plan" and "--event" in args:
            ev, cal, a, z, ti = (_opt(args, "--event"), _opt(args, "--cal"), _opt(args, "--start"), _opt(args, "--end"),
                                 _opt(args, "--title"))
            est, own = "--estimate" in args, "--own-time" in args
            args = [x for x in args if x not in ("--estimate", "--own-time")]
            if len(args) < 2:
                raise ValueError("which item?")
            print(plan_own(args[1], ev, cal, a, z, ti, by=by, estimate=est, own_time=own)["said"])
        elif cmd == "plan" and len(args) >= 3:
            print(plan(args[1], args[2], by=by)["said"])
        elif cmd == "unplan" and len(args) >= 2:
            print(unplan(args[1], by=by)["said"])
        elif cmd == "repeat" and len(args) >= 3:
            print(repeat(args[1], args[2], by=by)["said"])
        elif cmd == "time" and len(args) >= 3:
            print(set_time(args[1], " ".join(args[2:]), by=by)["said"])
        elif cmd == "notes" and len([x for x in args if x != "--replace"]) >= 3:
            rep = "--replace" in args
            args = [x for x in args if x != "--replace"]
            print(set_notes(args[1], " ".join(args[2:]), replace=rep, by=by)["said"])
        elif cmd in ("deadline", "type", "for") and len(args) >= 3:
            print(set_field(args[1], cmd, " ".join(args[2:]), by=by)["said"])
        else:
            print(__doc__.strip())
            return 2
    except (KeyError, ValueError) as e:
        print(str(e).strip("'\""))
        return 1
    except OSError as e:
        print(f"Couldn't read or write the list: {e}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
