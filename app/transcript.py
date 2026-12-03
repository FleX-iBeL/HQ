"""The call transcript: one Markdown file per call, written line by line as the call goes.

Each line is appended and flushed straight away, so a crash loses at most the reply that
was still being spoken. File name: HQ/calls/YYYY-MM-DD-HHMM.md, in this Mac's time zone, at the
time of the call start (a second call in the same minute gets -2, -3, ...).

What goes in:
  **<Name>** what they said (the name from me.md, else Me) (as Whisper heard it)        · (cut in) when he talked over HQ
                                                         · (typed) when he typed it on the call page (H18)
                                                         · (cancelled) when he tapped Cancel before she answered (H31)
  **HQ** what Claude said (before H54: its old name)          · (cut off) when he stopped it
  *filler* what the call system said while Claude worked (not Claude's words; Claude never sees them)
  `tool` one short line per tool call, with the decision (done / asked / refused)
  *call* call system notes (permission answers, connect, hang-up, after-call work)

H6: on_line, when set, is told every spoken line as it is written (who, text), so the call
page can show the chat log. H7 (free mode): keep=False writes no file at all; on_line still works.
"""
from __future__ import annotations

import re
from collections.abc import Callable
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "routine"))
import hqpaths  # noqa: E402  F102: a key said or pasted on a call is never written down whole
import config  # noqa: E402

TZ = ZoneInfo(config.TIMEZONE)


def now() -> datetime:
    return datetime.now(TZ)


class CallTranscript:
    def __init__(self, folder: Path | None = None, *, model: str = "", started: datetime | None = None,
                 keep: bool = True, agent: str = "", continues: dict | None = None, about: str = ""):
        self.started = started or now()
        self.on_line: Callable[[str, str], None] | None = None  # H6: (who, text) for the call page
        self.path: Path | None = None
        self._last_user = ""  # H31: the last line he said, so Cancel can mark it
        self.speaker = ""  # H79: on a three-way call, who answers now; her lines say **HQ (Name):**
        if not keep:
            return  # H7: free mode, nothing written to disk
        folder = folder or config.CALLS
        folder.mkdir(parents=True, exist_ok=True)
        base = self.started.strftime("%Y-%m-%d-%H%M")
        path = folder / f"{base}.md"
        n = 2
        while path.exists():
            path = folder / f"{base}-{n}.md"
            n += 1
        self.path = path
        self._write(
            f"# Call {self.started.strftime('%-d %B %Y, %H:%M')}\n\n"
            "> **Private.** Only for this workspace. A HQ call, "
            "written down as it happened.\n\n"
            f"Started {self.started.strftime('%H:%M:%S')} · " + (f"agent {agent} · " if agent else "")
            + f"brain {model or config.MODEL}\n\n"
            # H60: a call that continues an earlier one says which, so it can be found back
            + (f"Continues the call of {continues['started']} ({continues['name']})\n\n" if continues else "")
            # H101: a call started from an appointment in the calendar says which
            + (f"About the {'to-do item' if '(to-do, ' in about else 'life coaching' if about.endswith('(life coaching)') else 'call they agreed' if ' called at ' in about else 'appointment'}: {about}\n\n" if about else "")  # H200, H225, H238
        )

    @property
    def start_hhmm(self) -> str:
        return self.started.strftime("%H:%M")

    def _write(self, text: str) -> None:
        if self.path is None:
            return
        with open(self.path, "a", encoding="utf8") as f:
            f.write(hqpaths.mask_keys(text))
            f.flush()

    def _line(self, text: str) -> None:
        self._write(f"- {now().strftime('%H:%M:%S')} {text}\n")

    def _tell(self, who: str, text: str, **extra) -> None:
        if self.on_line and text:
            try:
                self.on_line(who, text, **extra) if extra else self.on_line(who, text)
            except Exception:
                pass

    def user(self, words: str, *, cut_in: bool = False, typed: bool = False, button: bool = False) -> None:
        """button (H38): the line came from the Cancel button, tapped after she had started answering."""
        self._tell("user", _one_line(words) + (" (Cancel button)" if button else ""))
        line = (f"- {now().strftime('%H:%M:%S')} **{config.USER_LABEL}:** {_one_line(words)}" + (" *(typed)*" if typed else "")
                + (" *(Cancel button)*" if button else "") + (" *(cut in)*" if cut_in else ""))
        self._last_user = line
        self._write(line + "\n")

    def cancel_last(self) -> None:
        """H31: he tapped Cancel before she answered: his last line gets *(cancelled)*."""
        line, self._last_user = self._last_user, ""
        if not line or self.path is None:
            return
        try:
            text = self.path.read_text(encoding="utf8")
            i = text.rfind(line + "\n")
            if i >= 0:
                text = text[:i] + line + " *(cancelled)*" + text[i + len(line):]
                self.path.write_text(text, encoding="utf8")
        except OSError:
            pass

    def reply(self, words: str, *, cut_off: bool = False, took: str = "", thinking: list | None = None) -> None:
        """took (30 November 2026): how long he waited for her first words ("3s", "1m5s"); thinking: what she thought and
        did before it ([{k, x}], thoughts.Stream.full). Both go to the page with her line, and are kept in the file as a
        thinking line of their own right before hers (thoughts.to_line), never as something said."""
        # H82: her lines keep their line breaks (a list), for the chat; in the file they are <br>.
        words = _keep_lines(words)
        if not words and not cut_off:
            return
        extra = {**({"took": took} if took else {}), **({"thinking": thinking} if thinking else {})}
        self._tell("hq", (words or "…") + (" (cut off)" if cut_off else ""), **extra)
        if took or thinking:
            import thoughts
            self._line(thoughts.to_line(thinking or [], took))
        words = words.replace("\n", "<br>")
        hq = f"**HQ ({self.speaker}):**" if self.speaker else "**HQ:**"
        if cut_off:
            self._line(f"{hq} {words or '…'} *(cut off)*")
        else:
            self._line(f"{hq} {words}")

    def filler(self, words: str) -> None:
        self._tell("filler", _one_line(words))
        self._line(f"*filler: {words}*")

    def tool(self, summary: str, verdict: str, why: str, handed: bool = False) -> None:
        label = {"allow": "done", "ask": f"asked {config.USER_LABEL}", "deny": "refused"}.get(verdict, verdict)
        if handed and verdict == "deny":  # 3 December 2026: on the backup the main made the change; "refused" read as a failure
            label = "kept for the main" if "can't be reached" in why else "done on the main"
        self._line(f"`{_one_line(summary)}` · {label} ({why})")

    def note(self, text: str) -> None:
        self._line(f"*call: {_one_line(text)}*")

    def end(self) -> None:
        self._write(f"\nEnded {now().strftime('%H:%M:%S')}\n")


# Her lines: **HQ:** since H54 (11 October 2026); saved calls from before still say the old name.
_HERS = ("**HQ:** ", "**Jar" "vis:** ")  # F104: the second is the old name, in old transcripts
_HERS_ON_THREE_WAY = re.compile(r"^\*\*HQ \(([^)*]+)\):\*\* ")  # H79: **HQ (Donna):** on a three-way call
_LINE = re.compile(r"^- (\d\d:\d\d):\d\d (.*)$")
_MARK = re.compile(r"\s*\*\((typed|cut in|cut off|cancelled|Cancel button)\)\*\s*$")


def _sort_key(path: Path) -> tuple[str, int]:
    """2026-10-10-1727.md, then 2026-10-10-1727-2.md: a second call in the same minute is later."""
    m = re.match(r"^(\d{4}-\d\d-\d\d-\d{4})(?:-(\d+))?$", path.stem)
    return (m.group(1), int(m.group(2) or 1)) if m else ("", 0)


# H164: the day starts at 5 in the morning (where config.day_part's night ends), so a call at 1 at night still
# counts for the day before. Claude's choice.
DAY_STARTS = 5


def first_call_today(folder: Path | None = None, at: datetime | None = None, agent: str | None = None) -> bool:
    """H164: is this the first call of the day? True when no call was saved yet since the day started. Read before
    this call's own transcript exists. H237: with `agent`, only her calls count (a call whose head names no agent
    counts for everyone), so Pepper doesn't say "hey, again" when he only talked to Donna today."""
    from datetime import timedelta
    at = at or now()
    start = at.replace(hour=DAY_STARTS, minute=0, second=0, microsecond=0)
    if at < start:
        start -= timedelta(days=1)
    since, until = start.strftime("%Y-%m-%d-%H%M"), at.strftime("%Y-%m-%d-%H%M")
    return not any(since <= _sort_key(p)[0] <= until and (not agent or _agent_of(p) in ("", agent))
                   for p in _calls(folder or config.CALLS))


def _agent_of(path: Path) -> str:
    """The agent named in a saved call's head ("· agent Pepper ·"), or "" when none."""
    try:
        with path.open(encoding="utf8") as f:
            head = f.read(600)
    except OSError:
        return ""
    m = re.search(r"· agent ([^·\n]+?)\s*(?:·|$)", head, re.M)
    return m.group(1).strip() if m else ""


def read_lines(path: Path) -> list[dict]:
    """H34: what was said on a saved call, the way the chat on the call page shows it:
    his lines, her lines and her waiting lines. Tool lines and call notes are left out. Her thinking line (30 November
    2026) is never a line of its own here: its pieces and the time go with her next line, as `thinking` and `took`."""
    out = []
    held: dict = {}
    for raw in path.read_text(encoding="utf8").splitlines():
        m = _LINE.match(raw)
        if not m:
            continue
        hhmm, rest = m.groups()
        if rest.startswith("*thinking"):  # 30 November 2026: her thinking before her next line; never said
            import thoughts
            got = thoughts.from_line(rest)
            if got:
                held = {**({"thinking": got[0]} if got[0] else {}), **({"took": got[1]} if got[1] else {})}
            continue
        marks = []
        while (mm := _MARK.search(rest)):
            marks.insert(0, mm.group(1))
            rest = rest[:mm.start()]
        if rest.startswith(f"**{config.USER_LABEL}:** "):
            text = rest[len(config.USER_LABEL) + 5:].strip() + (" (Cancel button)" if "Cancel button" in marks else "")
            out.append({"who": "user", "text": text, "at": hhmm, "cancelled": "cancelled" in marks})
        elif rest.startswith(_HERS) or _HERS_ON_THREE_WAY.match(rest):
            text = rest.split(":** ", 1)[1].strip().replace("<br>", "\n") + (" (cut off)" if "cut off" in marks else "")
            who3 = _HERS_ON_THREE_WAY.match(rest)
            out.append({"who": "hq", "text": text, "at": hhmm, **({"agent": who3.group(1)} if who3 else {}), **held})
            held = {}
        elif rest.startswith("*filler: ") and rest.endswith("*"):
            out.append({"who": "filler", "text": rest[9:-1].strip(), "at": hhmm})
    return [line for line in out if line["text"]]


_NAME = re.compile(r"^\d{4}-\d\d-\d\d-\d{4}(?:-\d+)?$")
_AGENT = re.compile(r"^Started [\d:]+ · agent ([^·]+?) · ", re.M)
_CONTINUES = re.compile(r"^Continues the call of .+ \((\d{4}-\d\d-\d\d-\d{4}(?:-\d+)?)\)$", re.M)


def _calls(folder: Path) -> list[Path]:
    """The saved calls, newest first."""
    try:
        return sorted((p for p in folder.glob("*.md") if _sort_key(p)[0]), key=_sort_key, reverse=True)
    except OSError:
        return []


def _said(lines: list[dict]) -> bool:
    return any(line["who"] != "filler" for line in lines)


def _about(path: Path, lines: list[dict]) -> dict:
    day, hhmm = _sort_key(path)[0].rsplit("-", 1)
    started = datetime.strptime(day + hhmm, "%Y-%m-%d%H%M")
    try:
        head = path.read_text(encoding="utf8")[:800]
    except OSError:
        head = ""
    m, c = _AGENT.search(head), _CONTINUES.search(head)
    return {"name": path.stem, "started": started.strftime("%-d %B, %H:%M"), "date": started.strftime("%Y-%m-%d"),
            "time": started.strftime("%H:%M"), "agent": m.group(1).strip() if m else "",
            "continues": c.group(1) if c else ""}


def last_call(folder: Path | None = None) -> dict | None:
    """H34: the most recent saved call where something was said, read only. None if there is none."""
    for path in _calls(folder or config.CALLS):
        try:
            lines = read_lines(path)
        except OSError:
            continue
        if _said(lines):
            return {**_about(path, lines), "lines": lines}
    return None


def list_calls(folder: Path | None = None) -> list[dict]:
    """H57: every saved call where something was said, newest first, read only: when, which agent
    (older calls had none), and how many lines he and she said. Free calls are never saved, so never here."""
    out = []
    for path in _calls(folder or config.CALLS):
        try:
            lines = read_lines(path)
        except OSError:
            continue
        if _said(lines):
            out.append({**_about(path, lines), "said": sum(1 for line in lines if line["who"] != "filler")})
    return out


def read_call(name: str, folder: Path | None = None) -> dict | None:
    """H57: one saved call by its name (as list_calls gives it), read only, the way the chat shows it.
    None for a name that isn't a saved call's, so nothing outside the calls folder can be asked for."""
    if not _NAME.match(name or ""):
        return None
    path = (folder or config.CALLS) / f"{name}.md"
    try:
        lines = read_lines(path)
    except OSError:
        return None
    return {**_about(path, lines), "lines": lines}


def continue_from(name: str, folder: Path | None = None, max_chars: int | None = None,
                  me: str | None = None) -> dict | None:
    """H60: an earlier saved call, to continue on a new call: when it was, its agent, and what was said
    as a block of text for the new call's Claude (his lines and hers as read_lines gives them, her waiting
    lines and cancelled lines left out). A long call is trimmed from the start, so the newest is kept.
    None when it isn't a saved call or nothing was said on it."""
    data = read_call(name, folder)
    if not data:
        return None
    limit = config.CONTINUE_MAX_CHARS if max_chars is None else max_chars
    said = [ln for ln in data["lines"] if ln["who"] != "filler" and not ln.get("cancelled")]
    if not said:
        return None
    # H79: me is the agent who continues it; lines another agent said (a hand-over, a three-way call) carry her name
    def who(ln: dict) -> str:
        if ln["who"] == "user":
            return config.USER_LABEL
        hers = ln.get("agent") or data.get("agent") or ""
        return hers if me and hers and hers != me else "You"
    rows = [f"{ln['at']} {who(ln)}: {_one_line(ln['text'])}" for ln in said]
    kept, size = [], 0
    for row in reversed(rows):
        if kept and size + len(row) + 1 > limit:
            break
        kept.insert(0, row)
        size += len(row) + 1
    text = "\n".join(kept)
    if len(kept) < len(rows):
        text = f"(the first {len(rows) - len(kept)} lines left out, the call was long)\n" + text
    return {**{k: data[k] for k in ("name", "started", "date", "time", "agent")}, "text": text,
            "lines": len(said), "trimmed": len(rows) - len(kept)}


def _one_line(text: str) -> str:
    return " ".join((text or "").split()).replace("`", "'")


def _keep_lines(text: str) -> str:
    """H82: like _one_line, but her line breaks stay (one at most between two lines)."""
    lines = [_one_line(line) for line in (text or "").replace("<br>", "\n").splitlines()]
    out: list[str] = []
    for line in lines:
        if line or (out and out[-1]):
            out.append(line)
    return "\n".join(out).strip()
