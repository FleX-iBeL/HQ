"""The bucketlist and the wishlist: items with a price, links, a time goal, notes and sub-items without end.

The user's words (the laptop chat, 25 November 2026): "i want to build a new feature called bucketlist. this way i can
set sort of mini goals that i want to achieve. can be experiences, products or services to buy (single or recurring),
i want to be able to store links, time goals and costs. also an unlimited amount of subitems should be able to be
added and the total numbers on the main item should also be visible. also notes should be possible." And: "i want to
improve wishlist. i want just like the bucketlist subitems added as an option and add price and link and notes".
From his notes of the day before: "(and scoring based on life vision)" and "Met subtasks, time, goals and money
cost(price) need to spend on it".

Since 30 November 2026 the groceries live here too, as a third list (`groceries`), in their words: "i want in
groceries i can have subtasks just like the other two lists, so i can add a recipe for example and then automatically it
has all the subitems and i can tap them off one by one". A grocery is ticked off (done) and brought back (open) instead
of being added twice; bringing one back brings everything under it back too. An old groceries table in the to-do file
(open and ticked off) moves over by itself, whole, and the to-do file keeps one line saying where they went.

On every list an item with sub-items can only be done (ticked off) once everything under it is done or let go; opening
something under a done item opens that item again too.

One engine, three lists (`bucket`, `wish` and `groceries`), kept in the workspace's HQ/lists.json (or HQ_LISTS); a fresh install has
none. Nothing of anyone's own lists is ever in HQ. An item:

    name     what it is
    kind     experience, product or service (or nothing)
    price    what it costs, with `every`: once, month or year (a recurring one)
    links    as many as wanted
    by       the time goal: a year (2027), a month (2027-06) or a day (2027-06-14)
    hours    the time it takes to do
    score    1 to 5: how much it brings the life they're building closer, with `why`
    notes    free text
    state    open, done, or dropped (let go)
    often    groceries: how often it's bought (from the old table)
    bought   groceries: the day it was last ticked off
    sub      its sub-items, each one an item like this, as deep as wanted

An item's totals add up itself and everything under it that isn't dropped: money once, per month and per year, what
of the one-off money is still to spend (the open ones), the hours, and how many sub-items are done.

    python3 app/lists.py [bucket|wish|groceries]   the lists in a few lines, to say out loud
    python3 app/lists.py json                      everything the app gets (JSON)
    python3 app/lists.py show ITEM                 one item with everything under it
    python3 app/lists.py add "NAME" [--list bucket|wish|groceries] [--under ITEM] [--kind K] [--price N] [--every once|month|year]
                                   [--link URL] [--goal WHEN] [--hours N] [--score N] [--why TEXT] [--notes TEXT]
    python3 app/lists.py set ITEM FIELD VALUE      name, kind, price, every, by, hours, score, why, notes ("" clears it)
    python3 app/lists.py link ITEM URL             add a link;  unlink ITEM URL|N  takes one off
    python3 app/lists.py done ITEM | open ITEM | drop ITEM      done, open again, let go
    python3 app/lists.py tick ITEM | untick ITEM   groceries: ticked off; back on the list, with everything under it
    python3 app/lists.py delete ITEM               gone, with everything under it (undo brings it back)
    python3 app/lists.py move ITEM up|down|top|bottom           its place among its neighbours
    python3 app/lists.py under ITEM PARENT|top     make it a sub-item of PARENT, or a main item again
    python3 app/lists.py import-wish               move an old wishlist table in the to-do file over (HQ does it by itself)
    python3 app/lists.py import-groceries          the same for the old groceries tables
    python3 app/lists.py undo                      puts back the last change made here, if nothing changed since

ITEM is an item's id (L12) or a few words of its name; --list says which list when the words fit more than one. On
the groceries several at once (one per line, or with commas) give one item each, and one already there isn't added
twice: an open one stays, a ticked-off one comes back. Every change
takes --by "<who>" (the time goal is --goal on add, and the field `by` or `goal` on set).
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys
import time
from datetime import date, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent  # HQ
sys.path.insert(0, str(ROOT / "routine"))
import hqlock  # noqa: E402  one lock across processes, unique temp files

FILE = "HQ/lists.json"  # in the workspace
LISTS = {"bucket": "Bucketlist", "wish": "Wishlist", "groceries": "Groceries"}
GRO = "groceries"
KINDS = ("experience", "product", "service")
EVERY = ("once", "month", "year")
WRITES = ("add", "set", "link", "unlink", "done", "open", "drop", "delete", "move", "under", "tick", "untick", "import-wish",
          "import-groceries", "undo")
FIELDS = ("name", "kind", "price", "every", "by", "hours", "score", "why", "notes")
KEEP_LOG = 300
_lock = hqlock.For(lambda: path())


def folder() -> Path:
    return Path(os.environ.get("HQ_FOLDER") or os.path.realpath(os.environ.get("HQ_WORKSPACE", str(ROOT / "workspace"))))


def path() -> Path:
    return Path(os.environ.get("HQ_LISTS") or folder() / FILE)


def _undo_file() -> Path:
    return Path(os.environ.get("HQ_LISTS_UNDO") or ROOT / "scratch" / "lists-undo.json")


def _today() -> str:
    return os.environ.get("HQ_LISTS_TODAY") or date.today().isoformat()


def _now() -> str:
    return _today() + datetime.now().strftime(" %H:%M")


# ---- the file ------------------------------------------------------------------------------------------------

def _empty() -> dict:
    return {"lists": {k: [] for k in LISTS}, "seq": 0, "log": []}


def _load(p: Path | None = None) -> dict:
    try:
        d = json.loads((p or path()).read_text(encoding="utf8"))
    except FileNotFoundError:
        return _empty()
    except ValueError:
        raise ValueError(f"{FILE} isn't readable JSON; fix it by hand first.")
    if not isinstance(d, dict) or not isinstance(d.get("lists"), dict):
        raise ValueError(f"{FILE} has no lists; fix it by hand first.")
    for k in LISTS:
        d["lists"].setdefault(k, [])
    d.setdefault("seq", 0)
    d.setdefault("log", [])
    return d


def _raw() -> str:
    try:
        return path().read_text(encoding="utf8")
    except FileNotFoundError:
        return ""


def _save(d: dict, before: str) -> None:
    p = path()
    p.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(d, ensure_ascii=False, indent=1) + "\n"
    tmp = hqlock.tmp(p)
    tmp.write_text(text, encoding="utf8")
    os.replace(tmp, p)
    try:
        u = _undo_file()
        u.parent.mkdir(parents=True, exist_ok=True)
        u.write_text(json.dumps({"before": before, "after": hashlib.sha1(text.encode()).hexdigest()}), encoding="utf8")
    except OSError:
        pass


def _log(d: dict, what: str, by: str) -> None:
    d["log"].insert(0, {"at": _now(), "by": by or "", "what": what})
    del d["log"][KEEP_LOG:]


# ---- an item's values ----------------------------------------------------------------------------------------

def _num(v, what: str):
    s = str(v).strip().replace("€", "").replace("$", "").replace(" ", "")
    if not s:
        return None
    if re.fullmatch(r"\d{1,3}(\.\d{3})+(,\d+)?", s):  # 1.250,50
        s = s.replace(".", "").replace(",", ".")
    elif re.fullmatch(r"\d{1,3}(,\d{3})+(\.\d+)?", s):  # 1,250.50
        s = s.replace(",", "")
    else:
        s = s.replace(",", ".")
    try:
        n = float(s)
    except ValueError:
        raise ValueError(f"{what} is a number, not {v!r}.")
    if n < 0:
        raise ValueError(f"{what} can't be below nothing.")
    return int(n) if n.is_integer() else round(n, 2)


def _when(v) -> str:
    s = str(v).strip()
    if not s:
        return ""
    if not re.fullmatch(r"\d{4}(-\d{2}(-\d{2})?)?", s):
        raise ValueError(f"A time goal is a year (2027), a month (2027-06) or a day (2027-06-14), not {v!r}.")
    try:
        date.fromisoformat((s + "-01-01")[:10] if len(s) < 10 else s)
    except ValueError:
        raise ValueError(f"{v!r} isn't a real date.")
    return s


def _link(v) -> str:
    s = str(v).strip()
    if not s:
        raise ValueError("A link needs an address.")
    if not re.match(r"https?://", s, re.I):
        s = "https://" + s
    if re.search(r"\s", s) or "." not in s:
        raise ValueError(f"{v!r} isn't a web address.")
    return s[:1000]


def _clean(field: str, value):
    v = "" if value is None else str(value).strip()
    if field == "name":
        v = " ".join(v.split())[:200]
        if not v:
            raise ValueError("An item needs a name.")
        return v
    if field == "kind":
        v = v.lower()
        if v and v not in KINDS:
            raise ValueError(f"A kind is {', '.join(KINDS[:-1])} or {KINDS[-1]}, not {value!r}.")
        return v
    if field == "price":
        return _num(v, "A price")
    if field == "every":
        v = {"": "once", "single": "once", "one-off": "once", "monthly": "month", "a month": "month", "per month": "month",
             "yearly": "year", "a year": "year", "per year": "year", "annual": "year"}.get(v.lower(), v.lower())
        if v not in EVERY:
            raise ValueError(f"A price is once, a month or a year, not {value!r}.")
        return v
    if field == "by":
        return _when(v)
    if field == "hours":
        return _num(v, "The time it takes")
    if field == "score":
        if not v:
            return None
        if v not in "12345" or len(v) != 1:
            raise ValueError(f"A score is 1 to 5, not {value!r}.")
        return int(v)
    if field == "why":
        return v[:500]
    if field == "notes":
        return v[:6000]
    raise ValueError(f"There's no field {field!r}; the fields are {', '.join(FIELDS)}.")


def _new(d: dict, name: str, **vals) -> dict:
    d["seq"] += 1
    it = {"id": f"L{d['seq']}", "name": _clean("name", name), "kind": "", "price": None, "every": "once", "links": [],
          "by": "", "hours": None, "score": None, "why": "", "notes": "", "state": "open", "added": _today(), "sub": []}
    for k, v in vals.items():
        if k == "links":
            it["links"] = [_link(x) for x in v if str(x).strip()]
        elif v not in (None, ""):
            it[k] = _clean(k, v)
    return it


# ---- walking the tree ----------------------------------------------------------------------------------------

def _walk(items: list, parent: dict | None = None, depth: int = 0):
    for it in items:
        yield it, parent, items, depth
        yield from _walk(it.get("sub") or [], it, depth + 1)


def _add_up(n):
    return int(n) if float(n).is_integer() else round(n, 2)


def totals(it: dict) -> dict:
    """The item and everything under it that isn't dropped, added up."""
    t = {"once": 0, "month": 0, "year": 0, "left": 0, "hours": 0, "subs": 0, "subs_done": 0}

    def take(x, top):
        if x.get("state") == "dropped":
            return
        if not top:
            t["subs"] += 1
            t["subs_done"] += x.get("state") == "done"
        p = x.get("price")
        if p:
            t[x.get("every") or "once"] += p
            if (x.get("every") or "once") == "once" and x.get("state") != "done":
                t["left"] += p
        t["hours"] += x.get("hours") or 0
        for s in x.get("sub") or []:
            take(s, False)
    take(it, True)
    return {k: _add_up(v) for k, v in t.items()}


def view(it: dict) -> dict:
    v = {k: it.get(k) for k in ("id", "name", "kind", "price", "every", "links", "by", "hours", "score", "why", "notes",
                                "state", "added", "done", "often", "bought")}
    v["links"] = list(it.get("links") or [])
    v["sub"] = [view(s) for s in it.get("sub") or []]
    v["totals"] = totals(it)
    return v


def read() -> dict:
    """Everything the app gets: both lists, every item with its sub-items and totals, and each list's own totals."""
    try:
        d = _load()
    except ValueError as e:
        return {"lists": [], "error": str(e)}
    out = []
    for key, name in LISTS.items():
        items = [view(i) for i in d["lists"][key]]
        whole = totals({"state": "open", "sub": d["lists"][key]})
        out.append({"key": key, "name": name, "items": items, "totals": whole,
                    "open": sum(1 for i in items if i["state"] == "open")})
    return {"lists": out, "kinds": list(KINDS), "every": list(EVERY), "moved": d.get("moved") or {}}


def _find(d: dict, ref: str, lst: str = "") -> tuple[dict, dict | None, list, str]:
    """The item a reference means: (item, its parent, the list it sits in, which list)."""
    ref = str(ref or "").strip()
    if not ref:
        raise KeyError("Which item?")
    keys = [lst] if lst else list(LISTS)
    hits = []
    for key in keys:
        if key not in LISTS:
            raise KeyError(f"There's no list {key!r}; the lists are bucket, wish and groceries.")
        for it, parent, sibs, _ in _walk(d["lists"][key]):
            if it["id"].lower() == ref.lower():
                return it, parent, sibs, key
            hits.append((it, parent, sibs, key))
    words = [w for w in re.findall(r"\w+", ref.lower())]
    exact = [h for h in hits if h[0]["name"].lower() == ref.lower()]
    found = exact or [h for h in hits if words and all(w in h[0]["name"].lower() for w in words)]
    live = [h for h in found if h[0].get("state") != "dropped"] or found
    if not live:
        raise KeyError(f"Nothing on the lists fits {ref!r}.")
    if len(live) > 1:
        names = "; ".join(f"{h[0]['id']} {h[0]['name']} ({LISTS[h[3]]})" for h in live[:6])
        raise KeyError(f"More than one item fits {ref!r}: {names}. Say which, by its id.")
    return live[0]


def _money(n, every: str = "once") -> str:
    if not n:
        return ""
    s = f"{n:,.2f}".rstrip("0").rstrip(".") if isinstance(n, float) else f"{n:,}"
    return "€" + s + {"once": "", "month": " a month", "year": " a year"}[every]


def money_line(t: dict) -> str:
    parts = [_money(t["once"]), _money(t["month"], "month"), _money(t["year"], "year")]
    return " + ".join(p for p in parts if p)


# ---- changes -------------------------------------------------------------------------------------------------

def _change(fn):
    def run(*a, **k):
        with _lock:
            before = _raw()
            d = _load()
            said = fn(d, *a, **k)
            _save(d, before)
            return {"ok": True, "said": said}
    run.__name__ = fn.__name__
    run.__doc__ = fn.__doc__
    return run


# ---- the tick rule: an item with sub-items is done only when everything under it is -------------------------------

def _blocking(it: dict) -> list[dict]:
    """What under an item is still open, so it can't be done (ticked off) yet. Let-go ones don't count."""
    out = []
    for s in it.get("sub") or []:
        if s.get("state") == "open":
            out.append(s)
        elif s.get("state") == "done":
            out += _blocking(s)  # a done one with something open under it (from before the rule)
    return out


def _above(d: dict, key: str, it: dict) -> list[dict]:
    """The items above this one, from the main item down to its parent."""
    def go(items, trail):
        for x in items:
            if x is it:
                return trail
            got = go(x.get("sub") or [], trail + [x])
            if got is not None:
                return got
        return None
    return go(d["lists"][key], []) or []


def _open_above(d: dict, key: str, it: dict, also: bool = False) -> list[str]:
    """Something under a done item is open again: that item (and a done one above it) is open again too, so a done
    item never holds an open one. With also, the item itself counts as one above."""
    names = []
    for x in _above(d, key, it) + ([it] if also else []):
        if x.get("state") == "done":
            x["state"] = "open"
            x.pop("done", None)
            names.append(x["name"])
    return names


def _open_under(it: dict) -> int:
    """Groceries: a recipe brought back brings back everything ticked off under it."""
    n = 0
    for x, *_ in _walk(it.get("sub") or []):
        if x.get("state") == "done":
            x["state"] = "open"
            x.pop("done", None)
            n += 1
    return n


def _too(names: list[str]) -> str:
    if not names:
        return ""
    return " " + " and ".join(names) + (" is" if len(names) == 1 else " are") + " open again too, since something under it is."


def _add_groceries(d, text: str, parent: dict | None, who: str, vals: dict) -> str:
    """Several at once give one each. One already there isn't added twice: an open one stays, a ticked-off one (or a
    let-go one) comes back with everything under it. Looked for among its neighbours: the main groceries, or what's
    already under the same recipe."""
    import todo
    names = [_clean("name", n) for n in todo.split_items(text, "groceries")]
    if not names:
        raise ValueError("An item needs a name.")
    sibs = parent.setdefault("sub", []) if parent is not None else d["lists"][GRO]
    added, back, had = [], [], []
    for n in names:
        hit = next((x for x in sibs if x["name"].strip().lower() == n.lower()), None)
        if hit is not None and hit.get("state") == "open":
            had.append(hit["name"])
            continue
        if hit is not None:
            hit["state"] = "open"
            hit.pop("done", None)
            _open_under(hit)
            if parent is None:  # back on the list at its end, as the old ticked-off list did
                sibs.remove(hit)
                sibs.append(hit)
            back.append(hit["name"])
            continue
        it = _new(d, n, **vals)
        sibs.append(it)
        added.append(it["name"])
    up = _open_above(d, GRO, parent, also=True) if parent is not None and (added or back) else []
    where = f"under {parent['name']}" if parent is not None else "the groceries"
    bits = ([f"added {', '.join(added)}"] if added else []) + ([f"back on: {', '.join(back)}"] if back else [])
    if not bits:
        return f"Already on {where}: {', '.join(had)}."
    what = "; ".join(bits)
    _log(d, f"{what} ({where})", who)
    return (f"{what[0].upper()}{what[1:]} ({where})." + (f" Already there: {', '.join(had)}." if had else "") + _too(up))


@_change
def add(d, name: str, lst: str = "", under: str = "", who: str = "", **vals) -> str:
    if under:
        parent, _, _, key = _find(d, under, lst)
        if key == GRO:
            return _add_groceries(d, name, parent, who, vals)
        it = _new(d, name, **vals)
        parent.setdefault("sub", []).append(it)
        up = _open_above(d, key, parent, also=True)
        _log(d, f"added {it['name']} under {parent['name']} ({LISTS[key]})", who)
        return f"Added {it['name']} under {parent['name']}, on the {LISTS[key].lower()}." + _too(up)
    key = lst or "bucket"
    if key not in LISTS:
        raise KeyError(f"There's no list {key!r}; the lists are bucket, wish and groceries.")
    if key == GRO:
        return _add_groceries(d, name, None, who, vals)
    it = _new(d, name, **vals)
    d["lists"][key].append(it)
    _log(d, f"added {it['name']} ({LISTS[key]})", who)
    return f"Added {it['name']} to the {LISTS[key].lower()}."


@_change
def set_(d, ref: str, field: str, value, lst: str = "", by: str = "") -> str:
    it, _, _, key = _find(d, ref, lst)
    field = {"link": "links", "time": "hours", "goal": "by", "when": "by", "cost": "price", "title": "name"}.get(field, field)
    if field not in FIELDS:
        raise ValueError(f"There's no field {field!r}; the fields are {', '.join(FIELDS)}.")
    old = it["name"]
    it[field] = _clean(field, value)
    _log(d, f"{old}: {field} is now {it[field]!r}" if field != "notes" else f"{old}: notes changed", by)
    shown = "taken off" if it[field] in ("", None) else f"now {it[field]}"
    return f"{old}: renamed to {it['name']}." if field == "name" else f"{old}: {field} {shown}."


@_change
def link(d, ref: str, url: str, lst: str = "", by: str = "") -> str:
    it, _, _, _ = _find(d, ref, lst)
    u = _link(url)
    if u in it["links"]:
        return f"{it['name']} already has that link."
    it["links"].append(u)
    _log(d, f"{it['name']}: link added", by)
    return f"{it['name']}: link added."


@_change
def unlink(d, ref: str, which: str, lst: str = "", by: str = "") -> str:
    it, _, _, _ = _find(d, ref, lst)
    w = str(which).strip()
    if w.isdigit() and 1 <= int(w) <= len(it["links"]):
        it["links"].pop(int(w) - 1)
    else:
        hit = [u for u in it["links"] if w and w.lower() in u.lower()]
        if len(hit) != 1:
            raise KeyError(f"{it['name']} has {len(it['links'])} links; say which by its number or part of its address.")
        it["links"].remove(hit[0])
    _log(d, f"{it['name']}: link taken off", by)
    return f"{it['name']}: link taken off."


def _state(new: str, word: str):
    @_change
    def go(d, ref: str, lst: str = "", by: str = "") -> str:
        it, _, _, key = _find(d, ref, lst)
        gro = key == GRO
        if new == "done":
            left = _blocking(it)
            if left:  # the rule: only once everything under it is done (let go doesn't hold it up)
                n, names = len(left), ", ".join(x["name"] for x in left[:5]) + (", …" if len(left) > 5 else "")
                raise ValueError(f"{it['name']} can't be {'ticked off' if gro else 'done'} yet: {n} thing{'s' if n != 1 else ''} "
                                 f"under it {'are' if n != 1 else 'is'} still open ({names}). "
                                 + ("Tick those off first." if gro else "Those need to be done or let go first."))
            it["state"] = "done"
            it["done"] = _today()
            if gro:
                it["bought"] = _today()  # the old Last bought
            _log(d, f"{it['name']}: {'ticked off' if gro else word}", by)
            return f"{it['name']}: {'ticked off' if gro else 'done'}."
        was = it.get("state")
        it["state"] = new
        it.pop("done", None)
        under_ = _open_under(it) if gro and new == "open" else 0
        up = _open_above(d, key, it) if new == "open" else []
        if gro and new == "open" and was != "open" and it in d["lists"][GRO]:  # back at the end, as before
            d["lists"][GRO].remove(it)
            d["lists"][GRO].append(it)
        if gro and new == "open" and was == "open" and not under_ and not up:
            return f"{it['name']} is already on the groceries."
        said = f"{it['name']}: back on the groceries" if gro and new == "open" else f"{it['name']}: {word}"
        if under_:
            said += f", with the {under_} under it"
        _log(d, said, by)
        return said + "." + _too(up)
    return go


done = _state("done", "done")
reopen = _state("open", "open again")
drop = _state("dropped", "let go")


@_change
def delete(d, ref: str, lst: str = "", by: str = "") -> str:
    it, _, sibs, _ = _find(d, ref, lst)
    n = sum(1 for _ in _walk(it.get("sub") or []))
    sibs.remove(it)
    _log(d, f"deleted {it['name']}" + (f" with {n} under it" if n else ""), by)
    return f"Deleted {it['name']}" + (f" and the {n} under it." if n else ".")


@_change
def move(d, ref: str, to: str, lst: str = "", by: str = "") -> str:
    it, _, sibs, _ = _find(d, ref, lst)
    i = sibs.index(it)
    to = str(to).strip().lower()
    if to.isdigit():
        j = max(0, min(len(sibs) - 1, int(to) - 1))
    else:
        j = {"up": max(0, i - 1), "down": min(len(sibs) - 1, i + 1), "top": 0, "bottom": len(sibs) - 1}.get(to)
        if j is None:
            raise ValueError("Move it up, down, top, bottom, or to a place (1, 2, …).")
    sibs.insert(j, sibs.pop(i))
    _log(d, f"{it['name']}: moved to place {j + 1}", by)
    return f"{it['name']}: now at place {j + 1} of {len(sibs)}."


@_change
def under(d, ref: str, parent_ref: str, lst: str = "", by: str = "") -> str:
    it, _, sibs, key = _find(d, ref, lst)
    if str(parent_ref).strip().lower() in ("top", "main", "none", ""):
        sibs.remove(it)
        d["lists"][key].append(it)
        _log(d, f"{it['name']}: a main item now", by)
        return f"{it['name']}: a main item on the {LISTS[key].lower()} now."
    parent, _, _, pkey = _find(d, parent_ref, "")
    if parent is it or any(x is parent for x, *_ in _walk(it.get("sub") or [])):
        raise ValueError("An item can't go under itself.")
    sibs.remove(it)
    parent.setdefault("sub", []).append(it)
    up = _open_above(d, pkey, parent, also=True) if it.get("state") == "open" or _blocking(it) else []
    _log(d, f"{it['name']}: now under {parent['name']}", by)
    return f"{it['name']}: now under {parent['name']}" + (f", on the {LISTS[pkey].lower()}." if pkey != key else ".") + _too(up)


_URL = re.compile(r"\[([^\]]*)\]\((https?://[^)\s]+)\)|(https?://[^\s)|]+)")


def _old_wishes() -> list[dict]:
    import todo
    return todo.wish_rows()


@_change
def _move_wishes(d, by: str = "") -> str:
    rows = _old_wishes()
    made = filled = 0
    for r in rows:
        title = str(r.get("title") or "")
        name = _URL.sub(lambda m: m.group(1) or "", title).strip() or "Wish"
        notes = str(r.get("notes") or "")
        links = [m.group(2) or m.group(3) for m in _URL.finditer(notes + " " + title)]
        notes = _URL.sub(lambda m: "" if (m.group(1) or "").strip().lower() in ("", "link") else m.group(1), notes).strip()
        cells = [(str(k).strip(), str(v or "").strip()) for k, v in (r.get("fields") or [])]
        # everything the old row had comes along: its notes, every other column, and the paragraphs in their own words
        pieces = [notes] + [f"{k.capitalize()}: {v}" for k, v in cells
                            if v and k.lower() not in ("notes", "why", "added") and not (k.lower() == "status" and v.lower() == "open")]
        pieces += [str(x).strip() for x in r.get("details") or []]
        pieces = [x for x in pieces if x]
        added = next((v for k, v in cells if k.lower() == "added"), "") or str(r.get("added") or "")
        it = next((x for x in d["lists"]["wish"] if x["name"].strip().lower() == _clean("name", name).strip().lower()), None)
        if it is None:
            it = _new(d, name, notes="\n".join(pieces), links=links)
            if re.fullmatch(r"\d{4}-\d{2}-\d{2}", added):
                it["added"] = added
            d["lists"]["wish"].append(it)
            made += 1
            continue
        have = str(it.get("notes") or "")
        more = [x for x in pieces if x not in have]
        new_links = [u for u in (_link(x) for x in links) if u not in (it.get("links") or [])]
        if more or new_links:
            it["notes"] = _clean("notes", "\n".join([have] + more).strip())
            it["links"] = list(it.get("links") or []) + new_links
            filled += 1
    import todo
    took = todo.take_wishes(by=by)
    d.setdefault("moved", {}).setdefault("wish", _today())
    if not rows and took < 0:
        return "Nothing to move: every wish is already on the wishlist."
    _log(d, f"the wishlist moved over from the to-do list: {made} new, {filled} filled in; the old table is gone", by)
    n = len(rows)
    return (f"Moved {n} wish{'es' if n != 1 else ''} over from the to-do list, with everything each one had"
            + (f" ({made} new, {filled} filled in)" if filled else "") + ". The old list is gone: the wishlist replaces it.")


def import_wish(by: str = "") -> dict:
    """Every wish still in the to-do file's old wishlist table moved to the wishlist, with all it had (its notes, every
    other column, its links, the paragraphs in the user's own words, the day it was added), and the old table taken
    out of the file: the wishlist replaces it. Safe to run again: a wish already here is only filled in, never twice.
    It can't be undone from the lists (an undo would lose the wishes: the old table is gone)."""
    r = _move_wishes(by=by)
    try:
        _undo_file().unlink(missing_ok=True)
    except OSError:
        pass
    return r


def _safety_copy(*files: Path) -> None:
    """A copy of each file as it was, before a move out of the to-do file, kept next to the undo (never synced)."""
    try:
        at = Path(os.environ.get("HQ_LISTS_SAFETY") or _undo_file().parent / "lists-moves")
        at.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        for f in files:
            if f.exists():
                (at / f"{stamp}-{f.name}").write_text(f.read_text(encoding="utf8"), encoding="utf8")
    except OSError:
        pass


def _merge_groceries(d: dict, rows: list[dict]) -> tuple[int, int]:
    """The old rows onto the groceries, in their order (the open ones, then the ticked-off ones), each with all it had:
    its name, how often, last bought, its notes, and every other column in its notes. One already there by its name is
    only filled in, never twice, and keeps how it is now."""
    made = filled = 0
    have = {x["name"].strip().lower(): x for x in d["lists"][GRO]}
    for r in rows:
        name = _clean("name", r.get("title") or "Grocery")
        notes = "\n".join(x for x in [str(r.get("notes") or "").strip()]
                          + [f"{str(k).strip().capitalize()}: {str(v).strip()}" for k, v in r.get("fields") or [] if str(v).strip()] if x)
        often, bought = str(r.get("often") or "").strip(), str(r.get("bought") or "").strip()
        it = have.get(name.lower())
        if it is None:
            it = _new(d, name)
            if notes:
                it["notes"] = notes[:6000]
            if often:
                it["often"] = often
            if bought:
                it["bought"] = bought
            if r.get("ticked"):
                it["state"] = "done"
                it["done"] = bought[:10] if re.fullmatch(r"\d{4}-\d{2}-\d{2}.*", bought) else _today()
            d["lists"][GRO].append(it)
            have[name.lower()] = it
            made += 1
            continue
        more = [x for x in notes.splitlines() if x and x not in (it.get("notes") or "")]
        if more or (often and not it.get("often")) or (bought and not it.get("bought")):
            if more:
                it["notes"] = "\n".join([it.get("notes") or ""] + more).strip()[:6000]
            if often and not it.get("often"):
                it["often"] = often
            if bought and not it.get("bought"):
                it["bought"] = bought
            filled += 1
    return made, filled


def import_groceries(by: str = "") -> dict:
    """Every grocery in the to-do file's old groceries tables (the list and its ticked-off list) moved to the
    groceries here, with all each one had and in its order, the ticked-off ones ticked off; then the old tables taken
    out of the file, with one line saying where they are now. Safe to run again: one already here is only filled in.
    The lists are written first and the old tables only taken out once every row on them is here, so a row added in
    between stays in the file for the next look. A copy of both files from before is kept. Not undone from the lists."""
    import todo
    with _lock:
        rows = todo.grocery_rows()
        if rows is None:
            return {"ok": True, "said": "Nothing to move: the groceries are already here."}
        _safety_copy(todo.path(), path())
        before = _raw()
        d = _load()
        made, filled = _merge_groceries(d, rows)
        d.setdefault("moved", {}).setdefault(GRO, _today())
        n = len(rows)
        _log(d, f"the groceries moved over from the to-do list: {made} new, {filled} filled in; the old tables are gone", by)
        _save(d, before)
        names = {_clean("name", r.get("title") or "Grocery").lower() for r in rows}
    took = todo.take_groceries(by=by, expect=names)
    try:
        _undo_file().unlink(missing_ok=True)
    except OSError:
        pass
    ticked = sum(1 for r in rows if r.get("ticked"))
    said = (f"Moved {n} grocer{'ies' if n != 1 else 'y'} over from the to-do list ({ticked} of them ticked off), with "
            f"everything each one had" + (f" ({made} new, {filled} filled in)" if filled else "") + ".")
    return {"ok": True, "said": said + (" The old tables are gone: the groceries here replace them." if took >= 0 else
                                        " Something was added to the old table meanwhile, so it stays until the next look.")}


_settle_tried = 0.0


def settle(by: str = "HQ") -> None:
    """An old wishlist table or old groceries tables still in the to-do file are moved over by themselves, the first
    time anything looks at the lists. On the backup the main does it (asked at most once every two minutes)."""
    global _settle_tried
    try:
        import todo
        wish, gro = todo.has_wish_table(), todo.has_grocery_table()
        if not (wish or gro):
            return
        if not os.environ.get("HQ_ROLE_HERE"):
            import role
            if role.is_backup():
                if time.time() - _settle_tried > 120:
                    _settle_tried = time.time()
                    for cmd in (["import-wish"] if wish else []) + (["import-groceries"] if gro else []):
                        role.hand("lists", [cmd, "--by", by], keep=False)
                return
        if wish:
            import_wish(by=by)
        if gro:
            import_groceries(by=by)
    except Exception:
        pass  # a look at the lists never fails on this; the next look tries again


def undo() -> dict:
    with _lock:
        try:
            u = json.loads(_undo_file().read_text(encoding="utf8"))
        except (OSError, ValueError):
            return {"ok": False, "said": "Nothing to undo."}
        if hashlib.sha1(_raw().encode()).hexdigest() != u.get("after"):
            return {"ok": False, "said": "The lists changed since, so the last change can't be undone from here."}
        p = path()
        if u.get("before"):
            p.write_text(u["before"], encoding="utf8")
        else:
            p.unlink(missing_ok=True)
        _undo_file().unlink(missing_ok=True)
        return {"ok": True, "said": "Undone."}


# ---- to say out loud -----------------------------------------------------------------------------------------

def line(v: dict, depth: int = 0, gro: bool = False) -> str:
    t = v["totals"]
    bits = [money_line(t)]
    if t["hours"]:
        bits.append(f"{t['hours']} h")
    if v.get("by"):
        bits.append(f"by {v['by']}")
    if t["subs"]:
        bits.append(f"{t['subs_done']} of {t['subs']} under it {'ticked off' if gro else 'done'}")
    if v.get("score"):
        bits.append(f"score {v['score']}")
    mark = {"done": "✓ ", "dropped": "✗ "}.get(v["state"], "")
    tail = " (" + ", ".join(b for b in bits if b) + ")" if any(bits) else ""
    return "  " * depth + f"- {mark}{v['name']} [{v['id']}]" + tail


def summary(which: str = "") -> str:
    r = read()
    if r.get("error"):
        return r["error"]
    out = []
    for l in r["lists"]:
        if which and l["key"] != which:
            continue
        live = [i for i in l["items"] if i["state"] == "open"]
        if not l["items"]:
            out.append(f"{l['name']}: nothing on it yet.")
            continue
        if l["key"] == GRO:  # what's left under a recipe too; the ticked-off ones as a count
            out.append(f"{l['name']}: {len(live)} on it.")

            def under_(items, depth):
                for i in items:
                    if i["state"] == "open":
                        out.append(line(i, depth, True))
                        under_(i["sub"], depth + 1)
            under_(live, 0)
            off = len(l["items"]) - len(live)
            if off:
                out.append(f"  ({off} ticked off: untick one, or add it again, to bring it back)")
            continue
        m = money_line(l["totals"])
        out.append(f"{l['name']}: {len(live)} open" + (f", {m} in all" if m else "") + ".")
        out += [line(i) for i in live]
        gone = len(l["items"]) - len(live)
        if gone:
            out.append(f"  ({gone} done or let go)")
    return "\n".join(out) if out else "There's no such list; the lists are bucket, wish and groceries."


def show(ref: str, lst: str = "") -> str:
    d = _load()
    it, parent, _, key = _find(d, ref, lst)
    v = view(it)
    out = [f"{v['name']} [{v['id']}], on the {LISTS[key].lower()}" + (f", under {parent['name']}" if parent else "") + f": {v['state']}."]
    if v["kind"]:
        out.append(f"Kind: {v['kind']}.")
    if v["price"]:
        out.append(f"Price: {_money(v['price'], v['every'])}.")
    t = v["totals"]
    if v["sub"]:
        m = money_line(t)
        out.append("With everything under it: " + ", ".join(b for b in [m, f"€{t['left']:,} of the one-off still to spend" if t["left"] and t["left"] != t["once"] else "",
                   f"{t['hours']} h" if t["hours"] else "", f"{t['subs_done']} of {t['subs']} done"] if b) + ".")
    if v["by"]:
        out.append(f"Time goal: {v['by']}.")
    if v["hours"]:
        out.append(f"Takes: {v['hours']} h.")
    if v["score"]:
        out.append(f"Score: {v['score']} of 5" + (f" ({v['why']})" if v["why"] else "") + ".")
    out += [f"Link {n}: {u}" for n, u in enumerate(v["links"], 1)]
    if v.get("often"):
        out.append(f"How often: {v['often']}.")
    if v.get("bought"):
        out.append(f"Last bought: {v['bought']}.")
    if v["notes"]:
        out.append("Notes: " + v["notes"])

    def subs(items, depth):
        for s in items:
            out.append(line(s, depth, key == GRO))
            subs(s["sub"], depth + 1)
    if v["sub"]:
        out.append("Under it:")
        subs(v["sub"], 0)
    return "\n".join(out)


# ---- the command line ----------------------------------------------------------------------------------------

def _opt(args: list[str], name: str, flag: bool = False, many: bool = False):
    got = []
    while name in args:
        i = args.index(name)
        if flag:
            del args[i]
            return True
        got.append(args[i + 1] if i + 1 < len(args) else "")
        del args[i:i + 2]
        if not many:
            break
    if many:
        return got
    return got[0] if got else (False if flag else "")


def run(argv: list[str]) -> tuple[int, str]:
    """One command, here (never handed over): its exit code and what it says."""
    args = list(argv)
    by, lst = _opt(args, "--by"), _opt(args, "--list")
    lst = {"bucketlist": "bucket", "wishlist": "wish", "grocery": GRO}.get(lst.lower(), lst.lower()) if lst else ""
    cmd = args[0] if args else "summary"
    if cmd not in ("import-wish", "import-groceries", "undo"):
        settle()
    try:
        if cmd in ("summary", "bucket", "wish", "bucketlist", "wishlist", "groceries"):
            return 0, summary("" if cmd == "summary" else cmd[:6] if cmd.startswith("bucket") else GRO if cmd == GRO else "wish")
        if cmd == "json":
            return 0, json.dumps(read(), ensure_ascii=False, indent=1)
        if cmd == "show" and len(args) == 2:
            return 0, show(args[1], lst)
        if cmd == "add" and len(args) >= 2:
            vals = {k: _opt(args, "--" + k) for k in ("kind", "price", "every", "hours", "score", "why", "notes")}
            vals["by"] = _opt(args, "--goal")
            links, parent = _opt(args, "--link", many=True), _opt(args, "--under")
            if len(args) != 2:
                return 2, "add takes one name, in quotes."
            return 0, add(args[1], lst=lst, under=parent, who=by, links=links, **vals)["said"]
        if cmd == "set" and len(args) == 4:
            return 0, set_(args[1], args[2].lower(), args[3], lst=lst, by=by)["said"]
        if cmd == "link" and len(args) == 3:
            return 0, link(args[1], args[2], lst=lst, by=by)["said"]
        if cmd == "unlink" and len(args) == 3:
            return 0, unlink(args[1], args[2], lst=lst, by=by)["said"]
        if cmd in ("done", "open", "drop", "delete") and len(args) == 2:
            fn = {"done": done, "open": reopen, "drop": drop, "delete": delete}[cmd]
            return 0, fn(args[1], lst=lst, by=by)["said"]
        if cmd in ("tick", "untick") and len(args) == 2:  # the groceries' words for done and open
            return 0, (done if cmd == "tick" else reopen)(args[1], lst=lst or GRO, by=by)["said"]
        if cmd == "move" and len(args) == 3:
            return 0, move(args[1], args[2], lst=lst, by=by)["said"]
        if cmd == "under" and len(args) == 3:
            return 0, under(args[1], args[2], lst=lst, by=by)["said"]
        if cmd == "import-wish":
            return 0, import_wish(by=by)["said"]
        if cmd == "import-groceries":
            return 0, import_groceries(by=by)["said"]
        if cmd == "undo":
            r = undo()
            return (0 if r["ok"] else 1), r["said"]
        return 2, __doc__.strip()
    except (KeyError, ValueError) as e:
        return 1, str(e).strip("'\"")
    except OSError as e:
        return 1, f"Couldn't read or write the lists: {e}"


def main(argv: list[str]) -> int:
    # On the backup HQ a change goes to the main one, which writes it (role.WRITES), like the to-do list and the games.
    if argv and argv[0] in WRITES and not os.environ.get("HQ_ROLE_HERE"):
        import role
        if role.is_backup():
            return role.forward("lists", list(argv))
    code, text = run(argv)
    print(text)
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
