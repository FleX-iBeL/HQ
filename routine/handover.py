#!/usr/bin/env python3
"""One writer (H203, 17 October 2026): the main writes a change the backup handed it.

On the backup, a call or chat never writes the files only the main writes (role.ONE_WRITER: the roadmap, the coaching
log, the mail list, the to-do list, and an agent's own notes). Its edit goes to the main through role.hand(), the
same way the team's list and the schedule already do; the main makes it here, on its own copy, and the sync brings
it back. In the user's words (call of 17 October 2026, 14:45): "i am even more confused, you give it to the server
but then also do it yourself? why?"

usage (run by the main, through /api/forward; never from a call. H298, piece 8: also by an agent's own cycle on the
main, where it is the one serialized way into the log, the mail list and the to-do list; the roadmap takes the
queue's lock, every other shared file its own lock next to it):
  python3 "routine/handover.py" edit REL JSON   make the edits in the workspace file REL; JSON is
                                                {"edits": [{"old": "...", "new": "...", "all": false}, ...]},
                                                the call's own Edit (or MultiEdit), all or nothing
F99 (30 October 2026): a direct Edit of the mail list is refused on a call or a text, so `edit inbox.md JSON` is their
way in too (app/policy.py lets only that one through); run on the backup, it goes to the main.
  python3 "routine/handover.py" tidy JSON       3 December 2026: new folders, moves, renames and copies in the workspace
                                                that a call on the backup asked for, made here on the main's own copy;
                                                JSON is {"ops": [{"op": "mkdir", "path": REL}, {"op": "move"|"copy",
                                                "from": REL, "to": REL}, ...]}, checked whole first, nothing replaced
  python3 "routine/handover.py" mail-off JSON   3 December 2026: mails off the mail list by their link, each with its
                                                line under Closed; JSON is {"ids": ["<the number after thread-f:>", ...],
                                                "answer": "his answer in a few words"}. From a call or a text; run on
                                                the backup, it goes to the main.
Exit 0 when written, 1 when the main's copy doesn't have the text (nothing written), 2 when it's refused.
"""
from __future__ import annotations

import contextlib, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import hqpaths
import role


def apply(text: str, edits: list[dict]) -> str:
    """The edits in order, like the Edit tool: each old text once (or every time with all), all or nothing."""
    for i, e in enumerate(edits, 1):
        old, new = str(e.get("old") or ""), str(e.get("new") or "")
        n = f" (edit {i})" if len(edits) > 1 else ""
        if not old:
            raise ValueError(f"an empty text to replace{n}")
        count = text.count(old)
        if not count:
            raise LookupError(f"the main's copy doesn't have the text to replace{n}")
        if count > 1 and not e.get("all"):
            raise LookupError(f"the text to replace is there {count} times in the main's copy{n}")
        text = text.replace(old, new) if e.get("all") else text.replace(old, new, 1)
    return text


@contextlib.contextmanager
def _file_lock(path: str):
    """H298, piece 8: one writer at a time on a shared file. The call line, a text, the routine and an agent's own
    cycle (a headless run as her) can all reach the log, the mail list or the to-do list in the same minute; each
    takes this lock (flock on a file named after it in HQ's own scratch/routine/locks, next to the queue's lock,
    never in the user's folder) around its read, edit and replace, so no edit is lost under another's. The roadmap
    keeps the queue's own lock."""
    import hqlock  # F102: one lock, also for the to-do list, the notes, the games, the coaching file and the mail list
    with hqlock.locked(path):
        yield


def _lock(rel):
    """The roadmap is also written by the queue and the schedule: take their turn. The rest takes the file's own
    lock (H298, piece 8), so two writers in the same minute land one after the other."""
    if rel == "HQ/roadmap.md":
        import jobs
        return jobs.locked()
    return _file_lock(os.path.join(hqpaths.FOLDER, rel))


def edit(rel: str, payload: str) -> int:
    folder = os.path.realpath(hqpaths.FOLDER)
    if os.path.isabs(rel) and os.path.realpath(rel).startswith(folder + os.sep):  # F155: the full path of a file in the folder
        rel = os.path.relpath(os.path.realpath(rel), folder)
    rel = rel.replace(os.sep, "/").lstrip("./")
    if not role.one_writer(rel) or ".." in rel.split("/"):
        print(f"Refused: {rel} isn't one of the files only the main writes.")
        return 2
    try:
        edits = json.loads(payload).get("edits") or []
        assert isinstance(edits, list) and edits and all(isinstance(e, dict) for e in edits)
    except Exception:
        print("Refused: no edits given.")
        return 2
    path = hqpaths.ROADMAP if rel == "HQ/roadmap.md" else os.path.join(hqpaths.FOLDER, rel)
    with _lock(rel):
        try:
            with open(path, encoding="utf-8") as f:
                text = f.read()
        except OSError as e:
            print(f"The main couldn't read {rel}: {e.strerror}")
            return 1
        try:
            new = apply(text, edits)
        except (LookupError, ValueError) as e:
            print(f"Not written: {e}.")
            return 1
        if rel == hqpaths.MAIL_SWITCH_REL and hqpaths.mail_switch_changed(text, new):  # F114: his own hand's, never handed over
            print(f"Refused: {hqpaths.MAIL_SWITCH_WORDS}.")
            return 2
        tmp = f"{path}.handover.{os.getpid()}"
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(new)
        with contextlib.suppress(OSError):
            os.chmod(tmp, os.stat(path).st_mode & 0o777)
        os.replace(tmp, path)
        if rel == "inbox.md":  # F102: taken out by a call during a mail check isn't that check's doing
            import mailguard
            mailguard.touched(path)
    print(f"Written by the main: {rel}.")
    return 0


PUT_MOST = 100_000


def put(rel: str, payload: str) -> int:
    """Fable, 27 October 2026 (one-way sync): a whole small file from the backup, written by the main as it is: a
    new file, or one the backup made whole (a call's transcript at its end, a note). The payload is {"text": …}."""
    rel = rel.replace(os.sep, "/").lstrip("./")
    if ".." in rel.split("/") or rel.startswith(".git") or not rel:
        print(f"Refused: {rel} can't be written.")
        return 2
    try:
        text = json.loads(payload).get("text")
        assert isinstance(text, str)
    except Exception:
        print("Refused: no text given.")
        return 2
    if len(text.encode("utf8")) > PUT_MOST:
        print(f"Refused: {rel} is over {PUT_MOST // 1000} KB; make it as Edits.")
        return 2
    path = hqpaths.ROADMAP if rel == "HQ/roadmap.md" else os.path.join(hqpaths.FOLDER, rel)
    with _lock(rel):
        if rel == hqpaths.MAIL_SWITCH_REL:  # F114: the mail switch is his own hand's, never handed over
            try:
                was = open(path, encoding="utf-8").read()
            except OSError:
                was = ""
            if hqpaths.mail_switch_changed(was, text):
                print(f"Refused: {hqpaths.MAIL_SWITCH_WORDS}.")
                return 2
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = f"{path}.handover.{os.getpid()}"
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(text)
        os.replace(tmp, path)
    print(f"Written by the main: {rel} (whole).")
    return 0


TIDY_MOST = 200


def tidy(payload: str) -> int:
    """New folders, moves, renames and copies in the workspace, as a call on the backup asked: checked whole with the
    call's own rules (app/policy.py: his own files, HQ's own folders and anything already there are refused), then made
    in order. Nothing is ever replaced or removed."""
    import shutil
    from pathlib import Path
    try:
        ops = json.loads(payload).get("ops")
        assert isinstance(ops, list) and ops and len(ops) <= TIDY_MOST
    except Exception:
        print("Refused: no steps given, or too many in one go.")
        return 2
    sys.path.insert(0, os.path.join(os.path.dirname(HERE), "app"))
    import policy
    folder = os.path.realpath(hqpaths.FOLDER)
    why = policy.Policy(folder=Path(folder)).tidy_refused(ops)
    if why:
        gone = why.endswith("check the name")
        print(("Not made: " if gone else "Refused: ") + why + ".")
        return 1 if gone else 2
    made = 0
    for op in ops:
        try:
            if op["op"] == "mkdir":
                os.makedirs(os.path.join(folder, op["path"]), exist_ok=True)
            else:
                src, dst = os.path.join(folder, op["from"]), os.path.join(folder, op["to"])
                if os.path.lexists(dst):
                    raise FileExistsError(dst)
                if op["op"] == "move":
                    shutil.move(src, dst)
                elif os.path.isdir(src):
                    shutil.copytree(src, dst)
                else:
                    shutil.copy2(src, dst)
        except OSError as e:
            print(f"Stopped at step {made + 1} of {len(ops)} ({op.get('from') or op.get('path')}): {e.strerror or e!r}. "
                  f"The {made} before it are made.")
            return 1
        made += 1
    print(f"Made by the main: {made} step{'s' if made != 1 else ''} (folders, moves, copies).")
    return 0


def mail_off(payload: str) -> int:
    """Mails off the mail list in one go: every line whose link carries one of these thread numbers is taken out, and
    one line a mail goes under Closed (its date, sender, subject and his answer), so the mail check doesn't bring it
    back. All or nothing: a number that's on no line stops it, with nothing written."""
    import datetime
    try:
        d = json.loads(payload)
        ids = [str(x).strip() for x in d.get("ids") or [] if str(x).strip()]
        answer = " ".join(str(d.get("answer") or "").split())
        assert ids and answer and all(x.isalnum() for x in ids)
    except Exception:
        print('Refused: give {"ids": ["<the number after thread-f: in its link>", ...], "answer": "his answer in a few words"}.')
        return 2
    path = os.path.join(hqpaths.FOLDER, "inbox.md")
    with _lock("inbox.md"):
        try:
            with open(path, encoding="utf-8") as f:
                lines = f.read().split("\n")
        except OSError as e:
            print(f"The mail list couldn't be read: {e.strerror}")
            return 1
        try:
            closed_at = next(i for i, l in enumerate(lines) if l.strip() == "## Closed")
        except StopIteration:
            print("Not written: the mail list has no Closed section.")
            return 1
        end = next((i for i in range(closed_at + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
        took, missing = [], []
        for x in ids:
            hits = [i for i, l in enumerate(lines) if l.startswith("- ") and f"thread-f:{x})" in l and not closed_at < i < end]
            if not hits:
                missing.append(x)
            took += hits
        if missing:
            print(f"Not written: no line on the list has {', '.join(missing)} in its link. Nothing was taken off.")
            return 1
        today = datetime.date.today().isoformat()
        new = []
        for i in sorted(set(took)):
            parts = lines[i][2:].split(" · ")
            who, what = (parts[1], parts[2]) if len(parts) > 3 else ("", parts[0][:80])
            new.append(f"- {today} · {who} · {what} · {answer}")
        first = next((i for i in range(closed_at + 1, end) if lines[i].startswith("- ")), end)
        gone = set(took)
        out = []
        for i, l in enumerate(lines):
            if i == first:
                out += new + ([""] if first == end else [])
            if i not in gone:
                out.append(l)
        if first == len(lines):
            out += new
        tmp = f"{path}.handover.{os.getpid()}"
        with open(tmp, "w", encoding="utf-8") as f:
            f.write("\n".join(out))
        with contextlib.suppress(OSError):
            os.chmod(tmp, os.stat(path).st_mode & 0o777)
        os.replace(tmp, path)
        import mailguard
        mailguard.touched(path)
    n = len(gone)
    print(f"Taken off the mail list: {n} line{'s' if n != 1 else ''}, each with its line under Closed.")
    return 0


def main(argv):
    if len(argv) == 2 and argv[0] == "tidy":
        return tidy(argv[1])
    if len(argv) == 2 and argv[0] == "mail-off":
        if role.is_backup() and not os.environ.get("HQ_ROLE_HERE"):
            return role.forward("handover", argv)
        return mail_off(argv[1])
    if len(argv) == 3 and argv[0] == "edit":
        if role.is_backup() and not os.environ.get("HQ_ROLE_HERE"):  # F99: from a call on the backup: the main makes it
            return role.forward("handover", argv)
        return edit(argv[1], argv[2])
    if len(argv) == 3 and argv[0] == "put":
        return put(argv[1], argv[2])
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
