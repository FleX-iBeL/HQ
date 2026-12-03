"""Tidying in the folder goes without a yes: a new folder, a move, a rename, a copy, reading a Word file, a loop over
files, a checksum. Removing still asks, the outside still asks, and the files with their own way in stay shut. On the
backup the main makes the moves. And mails come off the mail list in one go."""
import json
import os
import subprocess
import sys
import zipfile

from _kit import APP, ROUTINE, done, need, workspace

tmp = workspace("tidy")
import policy  # noqa: E402

docs = tmp / "HQ" / "papers"
docs.mkdir()
for n in ("a.txt", "b.txt", "letter one.pdf"):
    (docs / n).write_text("x", encoding="utf8")
(docs / "kept").mkdir()
(docs / "kept" / "old.txt").write_text("x", encoding="utf8")
(docs / "guide").mkdir()
(docs / "guide" / "CLAUDE.md").write_text("x", encoding="utf8")
(tmp / "CLAUDE.md").write_text("x", encoding="utf8")
(tmp / "inbox.md").write_text("x", encoding="utf8")
(tmp / "HQ" / "games.json").write_text("{}", encoding="utf8")
(tmp / "coaching").mkdir()
(tmp / "coaching" / "log-archive.md").write_text("x", encoding="utf8")
with zipfile.ZipFile(docs / "note.docx", "w") as z:
    z.writestr("word/document.xml", '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>'
               "<w:p><w:r><w:t>Eight hours a week</w:t></w:r></w:p><w:p><w:r><w:t>Next: </w:t><w:tab/><w:t>5 January</w:t></w:r></w:p>"
               "</w:body></w:document>")

pol = policy.Policy(folder=tmp)
A, D, ASK = policy.ALLOW, policy.DENY, policy.ASK


def may(cmd):
    return pol.decide("Bash", {"command": cmd}).verdict


q = f'"{docs}"'
need(may(f"mkdir -p {q}/Letters") == A, "a new folder in the folder is free")
need(may(f"mv -n {q}/a.txt {q}/first.txt") == A, "a rename is free")
need(may(f"mv {q}/a.txt {q}/kept/") == A, "a move into a folder is free")
need(may(f"cp -n {q}/a.txt {q}/a-copy.txt") == A, "a copy is free")
need(may(f'cd {q} && mkdir -p Letters "Old ones" && mv -n a.txt b.txt Letters/ && mv -n "letter one.pdf" "Old ones/01-01-2026 letter.pdf"') == A,
     "a whole tidy in one command: the folder made a step earlier is known")
need(may(f"cd {q} && mv -n *.txt kept/") == A, "a star is filled in as the shell would")
need(may(f"cd {q} && mv -n kept sorted") == A, "a folder is renamed too")
need(may(f"mv -n {q}/a.txt {q}/b.txt") == ASK, "never over a file that's there: that asks")
need(may(f"mv -f {q}/a.txt {q}/c.txt") == ASK, "a flag that replaces asks")
need(may(f"rm {q}/a.txt") == ASK and may(f"rmdir {q}/kept") == ASK, "removing always asks")
need(may(f"mv -n {q}/a.txt /tmp/a.txt") == ASK and may(f"cp -n /etc/hosts {q}/hosts") == ASK, "the outside always asks")
need(may(f"mv -n {q}/nothing.txt {q}/x.txt") == D, "a file that isn't there is said, not asked")
need(may(f'mv -n "{tmp}/inbox.md" {q}/') == D and may(f'cp -n {q}/a.txt "{tmp}/inbox.md"') == D, "the mail list keeps its own way in")
need(may(f'mv -n "{tmp}/CLAUDE.md" {q}/') == ASK and may(f"mv -n {q}/guide {q}/guide2") == ASK,
     "a CLAUDE.md asks, also inside a folder that's moved whole")
need(may(f'cd "{tmp}" && mv -n * HQ/papers/') != A, "a star never carries his own files along")
need(may(f'mv -n "{tmp}/HQ/games.json" {q}/') == D and may(f'mv -n {q}/a.txt "{tmp}/HQ/a.txt"') == ASK,
     "HQ's own files aren't moved, and nothing lands among them")
need(may(f'mv -n "{tmp}/coaching/log-archive.md" {q}/') == ASK and may(f'mv -n "{tmp}/HQ" "{tmp}/HQ-old"') == ASK,
     "the folders HQ keeps itself ask")
need(may(f'python3 "{APP}/readdoc.py" {q}/note.docx') == A, "a Word file is read without a yes")
need(may(f'python3 "{APP}/readdoc.py" /etc/hosts') == ASK, "the reader outside the folder asks")
need(may(f'cd {q} && for f in *.docx; do echo "=== $f"; python3 "{APP}/readdoc.py" "$f"; done') == A, "a loop over the files in a folder is followed")
need(may(f"cd /tmp && for f in *; do cat $f; done") == ASK, "a loop over files elsewhere still asks")
need(may(f"cd {q} && md5 -r a.txt b.txt") == A and may(f"shasum {q}/a.txt") == A, "a checksum only reads")
need((may(f"open {q}") == A) == (sys.platform == "darwin"), "showing a folder in Finder is free on a Mac")
need(may("open /Applications") == ASK and may(f"open {q}/a.txt") == ASK, "opening anything else asks")
after = policy.Policy(folder=tmp, after_call=True)
need(after.decide("Bash", {"command": f"mv -n {q}/a.txt {q}/z.txt"}).verdict != A, "after a call nothing is tidied")

r = subprocess.run([sys.executable, str(APP / "readdoc.py"), str(docs / "note.docx")], capture_output=True, text=True)
need(r.returncode == 0 and "Eight hours a week" in r.stdout and "Next: \t5 January" in r.stdout, "the reader prints what the Word file says")

# On the backup: the main makes the moves.
handed = []
import role  # noqa: E402
was = (policy.is_backup, policy.one_writer, role.hand)
policy.is_backup, policy.one_writer = (lambda: True), (lambda rel: True)
role.hand = lambda script, args, **k: (handed.append((script, args)) or (0, "Made by the main.", "", "main"))
d = pol.decide("Bash", {"command": f"cd {q} && mkdir -p Letters && mv -n a.txt Letters/"})
ops = json.loads(handed[0][1][1])["ops"] if handed else []
need(d.verdict == D and d.handed and handed[0][0] == "handover" and handed[0][1][0] == "tidy"
     and ops == [{"op": "mkdir", "path": "HQ/papers/Letters"}, {"op": "move", "from": "HQ/papers/a.txt", "to": "HQ/papers/Letters/a.txt"}],
     "on the backup the folders and moves go to the main, in order, with their real places")
n = len(handed)
d = pol.decide("Bash", {"command": f"cd {q} && mv -n a.txt first.txt && ls"})
need(d.verdict == D and d.retry and len(handed) == n, "mixed with a look, nothing is handed: the moves go on their own")
need(pol.decide("Bash", {"command": f"cd {q} && ls && md5 -r a.txt"}).verdict == A, "a look on the backup is still a look")
policy.is_backup, policy.one_writer, role.hand = was

# The main's side: the same check, then made.
run = lambda *a: subprocess.run([sys.executable, str(ROUTINE / "handover.py"), *a], capture_output=True, text=True)  # noqa: E731
r = run("tidy", json.dumps({"ops": ops}))
need(r.returncode == 0 and (docs / "Letters" / "a.txt").exists() and not (docs / "a.txt").exists(), "the main makes them on its own copy")
r = run("tidy", json.dumps({"ops": [{"op": "move", "from": "inbox.md", "to": "HQ/papers/inbox.md"}]}))
need(r.returncode == 2 and (tmp / "inbox.md").exists(), "the main refuses what a call couldn't do either")
r = run("tidy", json.dumps({"ops": [{"op": "move", "from": "HQ/papers/b.txt", "to": "../b.txt"}]}))
need(r.returncode == 2 and (docs / "b.txt").exists(), "nothing leaves the folder that way")
r = run("tidy", json.dumps({"ops": [{"op": "copy", "from": "HQ/papers/b.txt", "to": "HQ/papers/Letters/a.txt"}]}))
need(r.returncode == 2 and (docs / "Letters" / "a.txt").read_text() == "x", "and nothing is replaced")

# Mails off the mail list in one go.
(tmp / "inbox.md").write_text("""# Mail to check

## Closed

Events already answered.

- 2026-11-27 · someone@example.org · An old one · answered

## Very important

- 27 Nov 2026 · doctor@example.org · The plan · Open it · Why: health · Status: new · [Gmail](https://mail.example/#all/thread-f:111)

## To check

### 3 December 2026

- 3 Dec 2026 · shop@example.org · Your parcel · Delivered; nothing asked · [Gmail](https://mail.example/#all/thread-f:222)
- 3 Dec 2026 · bank@example.org · Your invoice · An invoice; nothing asked · [Gmail](https://mail.example/#all/thread-f:333)
- 2 Dec 2026 · friend@example.org · Hello · Wants an answer · [Gmail](https://mail.example/#all/thread-f:444)
""", encoding="utf8")
need(may(f'python3 "{ROUTINE}/handover.py" mail-off \'{{"ids": ["222"], "answer": "fine"}}\'') == A, "a call may take mails off the list")
r = run("mail-off", json.dumps({"ids": ["222", "999"], "answer": "arrived"}))
need(r.returncode == 1 and "thread-f:222" in (tmp / "inbox.md").read_text(), "a number that's on no line stops it, nothing taken off")
r = run("mail-off", json.dumps({"ids": ["222", "333"], "answer": "arrived, nothing to do"}))
text = (tmp / "inbox.md").read_text()
closed = text.split("## Closed")[1].split("## Very important")[0]
need(r.returncode == 0 and "thread-f:222" not in text and "thread-f:333" not in text and "thread-f:444" in text and "thread-f:111" in text,
     "the named mails are off the list, the others stay")
need("· shop@example.org · Your parcel · arrived, nothing to do" in closed and "· bank@example.org · Your invoice · arrived, nothing to do" in closed
     and "An old one" in closed, "each has its line under Closed, above the ones that were there")

# On the backup a change the main made isn't called refused.
import transcript  # noqa: E402
t = transcript.CallTranscript.__new__(transcript.CallTranscript)
said = []
t._line = said.append
t.tool("Edit notes.md", "deny", "this HQ is the backup, so the main wrote this change", handed=True)
t.tool("Edit notes.md", "deny", "the main can't be reached right now, so it is kept here", handed=True)
t.tool("Edit inbox.md", "deny", "never edited directly")
need("done on the main" in said[0] and "kept for the main" in said[1] and "refused" in said[2], "the transcript says done on the main, kept for the main, or refused")
done()
