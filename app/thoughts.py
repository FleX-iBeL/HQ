"""What she's thinking while she works on her answer, and how long it took: shown small on the page, and kept with her
answer (in the saved call and the chat's thread), never spoken, never read out, never in HQ's logs.

His words (30 November 2026): "I love that we have a spinning icon that shows the model is thinking, which is fine. But
I would love, because I know it is giving output already as a thought process, I would love to see that smaller in
cursive. And maybe also the seconds after it. So 3S, for example, or 1M5S. So we know how long it took before we got the
next response. ... sometimes I'm waiting for a minute and I don't know what's going on."

What's here (stdlib only, so the chat's reply process and the tests load it without the call's packages):
- took(seconds): the time in the page's form, "3s" under a minute, "1m5s" from a minute (the page has the same, thinking.js).
- Stream: the live stream of one answer, her thinking and her steps in plain words, kept short (the last few pieces,
  each cut to its end), with the call's hidden marks taken out.
- plain_step(tool, decision): a step in everyday words, from the policy's own "why" ("reading in the folder", "the to-do
  list"), never the command, the path or the tool's name; None for what isn't worth a line.
- The progress file of a chat's running reply (write, read, clear), in HQ's own scratch/progress/, never in the
  workspace, mode 600, removed as soon as her answer is written. The page's poll reads it through direct.json and
  the coaching GET; one whose writer has gone or that is older than STALE_S is ignored and removed.

Then, his words the same day: "it should be permanently there". So what she thought and did before an answer is kept
with it (Stream.full): in a saved call as a thinking line of its own right before her line (to_line, from_line), in a
chat's thread as her reply's `thinking`. Her thoughts can hold private things: they go only into those, his own files,
which already hold everything said; nothing here logs them.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
PROGRESS_DIR = ROOT / "scratch" / "progress"

# The live stream's size: the last KEEP pieces, each its last PIECE_MAX characters (from a line's start, so its formatting
# stays whole). Generous on purpose (30 November 2026, his words: "they dissapear"): in the chat and in a call's lines
# everything she has thought so far stays in view while she works; only the spot under the call's orb shows the newest
# few. What's kept with her answer is full() (SAVE_ caps below).
KEEP = 60
PIECE_MAX = 1500
STALE_S = 20 * 60  # a progress file this old (no reply runs that long) is left over: ignored and removed

# The call's hidden marks (config.HANGUP_MARK, CALLBACK_MARK, and the switch and three-way marks, agents.SWITCH_MARK and
# THREE_WAY_MARK: "[[...]]"), taken out of anything shown, also a mark only half written so far.
_MARK = re.compile(r"\[\[[^\[\]\n]{0,60}\]\]")
_HALF = re.compile(r"\[\[?[^\[\]\n]{0,60}$")


def took(seconds: float | None) -> str:
    """3s, 59s, 1m0s, 1m5s, 12m30s; empty for nothing."""
    if seconds is None or seconds < 0:
        return ""
    s = int(round(seconds))
    return f"{s}s" if s < 60 else f"{s // 60}m{s % 60}s"


def unmarked(text: str) -> str:
    """The text without the call's hidden marks."""
    return _MARK.sub("", text or "")


def _one(text: str, at_end: bool = False) -> str:
    """Her text as she wrote it, marks out and tidied (30 November 2026, his words: "i do want the formatting to be correct
    in those thoughts, not this braindump thats one big line"): her line breaks, paragraphs and light formatting stay;
    only spaces inside a line are made single and more than one empty line becomes one."""
    t = unmarked(text)
    if at_end:
        t = _HALF.sub("", t)
    lines = [re.sub(r"[ \t]+", " ", ln).rstrip() for ln in t.replace("\r", "").split("\n")]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip("\n").strip()


def _tail(x: str, most: int) -> str:
    """The end of a long text, starting at the start of a line when one is near (so a list or bold isn't cut in half)."""
    if len(x) <= most:
        return x
    cut = x[-most:]
    nl = cut.find("\n")
    if 0 <= nl < most // 2:
        return "…\n" + cut[nl + 1:]
    sp = cut.find(" ")
    return "…" + (cut[sp + 1:] if 0 <= sp < 40 else cut)


def plain_step(tool: str, decision) -> str | None:
    """A step she takes, in everyday words, or None. Only what was allowed; the session's own housekeeping (loading tools,
    its to-do list) says nothing. The why is cut at its first aside, and anything that looks like a command or a path
    is never shown."""
    try:
        import policy as _policy
        session = _policy.SESSION_TOOLS
    except Exception:
        session = {"ToolSearch", "Skill", "TaskCreate", "TaskGet", "TaskList", "TaskUpdate", "TaskOutput"}
    if tool in session or getattr(decision, "verdict", "") != "allow":
        return None
    why = str(getattr(decision, "why", "") or "")
    why = re.split(r" \(|;|: |\n", why, maxsplit=1)[0].strip().rstrip(".,")
    if not why or len(why) > 70 or re.search(r"[/\\`$|<>{}=]|\.(py|md|json|sh|js|mjs)\b|^(git|python|node|bash|cd|ls|cat|grep)\b", why, re.I):
        return None
    return why[0].lower() + why[1:] if not why[:2].isupper() else why


class Stream:
    """One answer's live stream: thought pieces and steps, in order. A thought delta grows the current thought; a step is
    its own piece. shown() is what the page gets: the last KEEP pieces, each cut to its last PIECE_MAX characters."""

    def __init__(self):
        self.pieces: list[dict] = []  # {"k": "t"|"s", "x": text}

    def thought(self, delta: str) -> None:
        if not delta:
            return
        if self.pieces and self.pieces[-1]["k"] == "t":
            self.pieces[-1]["x"] += delta
        else:
            self.pieces.append({"k": "t", "x": delta})
        self._trim()

    def new_thought(self) -> None:
        """A new thinking block starts: its words are a piece of their own."""
        if self.pieces and self.pieces[-1]["k"] == "t" and self.pieces[-1]["x"].strip():
            self.pieces.append({"k": "t", "x": ""})

    def step(self, words: str | None) -> None:
        if words and not (self.pieces and self.pieces[-1] == {"k": "s", "x": words}):
            self.pieces.append({"k": "s", "x": words})
            self._trim()

    def _trim(self) -> None:
        """Only a safety bound: far more than what's shown or kept (full() caps what's kept)."""
        if len(self.pieces) > 400:
            self.pieces = self.pieces[-300:]
        last = self.pieces[-1]
        if len(last["x"]) > SAVE_PIECE_MAX * 4:
            last["x"] = last["x"][-SAVE_PIECE_MAX * 2:]

    def shown(self) -> list[dict]:
        out = []
        for i, p in enumerate(self.pieces):
            x = _one(p["x"], at_end=i == len(self.pieces) - 1)
            if x:
                out.append({"k": p["k"], "x": _tail(x, PIECE_MAX) if p["k"] == "t" else " ".join(x.split())})
        return out[-KEEP:]

    def full(self) -> list[dict]:
        """What is kept with her answer (30 November 2026, his words: "it should be permanently there"): every piece in
        order, her line breaks and formatting kept, marks out, each at most SAVE_PIECE_MAX characters (its end kept), at
        most SAVE_MAX in all (the newest kept)."""
        out = []
        for i, p in enumerate(self.pieces):
            x = _one(p["x"], at_end=i == len(self.pieces) - 1)
            if x:
                out.append({"k": p["k"], "x": _tail(x, SAVE_PIECE_MAX) if p["k"] == "t" else " ".join(x.split())})
        kept, size = [], 0
        for p in reversed(out):
            if kept and size + len(p["x"]) > SAVE_MAX:
                break
            kept.insert(0, p)
            size += len(p["x"])
        return kept

    def __bool__(self) -> bool:
        return bool(self.shown())


# ---- kept with her answer: in a saved call as its own kind of line ---------------------------------------------------

SAVE_PIECE_MAX = 1500
SAVE_MAX = 5000
# A call's transcript holds her thinking before her answer as one line of its own (the transcript is one line per entry):
# `*thinking (3s): <hr>a thought<br>its next line<hr>· a step<hr>more thinking*`. Pieces are kept apart by <hr>, her line
# breaks inside one are <br>, a step starts with "· ". The body starting with <hr> marks this way of writing it; a line
# written before (30 November 2026, earlier the same day) has its pieces apart by <br> and no line breaks, and still reads.
# It's never something said: transcript.read_lines hands it to the page with her next line, and every reader of what was
# said skips it. "(3s)" is how long he waited for her first words; a line without thinking is only `*thinking (3s)*`.
THINKING_LINE = re.compile(r"^\*thinking(?: \((\d+s|\d+m\d+s)\))?(?:: (.*))?\*$")


def _flat(x: str) -> str:
    """One piece for the transcript's single line: what would break the line's shape goes, her line breaks become <br>."""
    x = x.replace("<br>", " ").replace("<hr>", " ").replace("`", "'").replace("\r", "")
    return x.replace("\n", "<br>")


def to_line(items: list[dict], took_s: str = "") -> str:
    """The transcript's thinking line for these pieces (without the time stamp in front)."""
    body = "".join("<hr>" + ("· " + " ".join(i["x"].split()) if i["k"] == "s" else _flat(i["x"])) for i in items if i.get("x"))
    return "*thinking" + (f" ({took_s})" if took_s else "") + (f": {body}" if body else "") + "*"


def from_line(rest: str) -> tuple[list[dict], str] | None:
    """(pieces, took) from a transcript line after its time stamp, or None when it isn't a thinking line."""
    m = THINKING_LINE.match(rest.strip())
    if not m:
        return None
    body = m.group(2) or ""
    if body.startswith("<hr>"):
        parts = [(x[2:], "s") if x.startswith("· ") else (x.replace("<br>", "\n"), "t") for x in body.split("<hr>")[1:]]
    else:  # written before line breaks were kept: one piece per <br>
        parts = [(x[2:], "s") if x.startswith("· ") else (x, "t") for x in body.split("<br>")]
    return [{"k": k, "x": x.strip()} for x, k in parts if x.strip()], m.group(1) or ""


# ---- a chat's running reply: its progress file ------------------------------------------------------------------------

def _key(line_dir: Path | str) -> str:
    return hashlib.sha256(os.path.realpath(str(line_dir)).encode("utf8")).hexdigest()[:16]


def progress_file(line_dir: Path | str) -> Path:
    """Where a line's running reply shows how it's going. Keyed by the line's folder (Donna's, Moneypenny's, the coaching
    line), so the page's poll of that line finds it; status/server.mjs makes the same key."""
    return PROGRESS_DIR / f"{_key(line_dir)}.json"


class Progress:
    """The progress file of one running reply. since: when his text went in (the thread's time), so the page counts from
    there. Written on every piece that comes in, at once (a small file): her thinking comes from Claude in bursts every few
    seconds, and a write held back to space them out left a burst's end unseen until the next burst, measured 30 November
    2026 at up to 4.6 s late. clear() removes it (called once her answer is written, and on the way out)."""

    def __init__(self, line_dir: Path | str, since: float, *, on: bool = True):
        self.path = progress_file(line_dir)
        self.since = since
        self.on = on
        self.stream = Stream()
        self._at = 0.0
        self.first_words: float | None = None  # when her first words came (time.time())

    def thought(self, delta: str) -> None:
        self.stream.thought(delta)
        self.write()

    def new_thought(self) -> None:
        self.stream.new_thought()

    def step(self, words: str | None) -> None:
        self.stream.step(words)
        self.write(force=True)

    def words(self) -> None:
        if self.first_words is None:
            self.first_words = time.time()

    def write(self, force: bool = False) -> None:
        if not self.on:
            return
        now = time.time()
        self._at = now
        write(self.path, {"pid": os.getpid(), "since": self.since, "at": now, "items": self.stream.shown()})

    def clear(self) -> None:
        clear_file(self.path)


def write(path: Path, data: dict) -> None:
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(f".{os.getpid()}.tmp")
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w", encoding="utf8") as f:
            json.dump(data, f, ensure_ascii=False)
        tmp.replace(path)
    except OSError:
        pass  # the page just shows the count without her thoughts


def clear_file(path: Path) -> None:
    try:
        path.unlink()
    except OSError:
        pass


def _alive(pid) -> bool:
    try:
        os.kill(int(pid), 0)
        return True
    except (OSError, ValueError, TypeError):
        return False


def read(line_dir: Path | str) -> dict | None:
    """The running reply's progress for the page, or None. A file whose writer has gone, or that is older than STALE_S,
    is left over from a reply that was stopped: removed, never shown."""
    path = progress_file(line_dir)
    try:
        d = json.loads(path.read_text(encoding="utf8"))
    except (OSError, ValueError):
        return None
    if not isinstance(d, dict) or not _alive(d.get("pid")) or time.time() - float(d.get("at") or 0) > STALE_S:
        clear_file(path)
        return None
    return {"since": d.get("since"), "items": d.get("items") or []}
