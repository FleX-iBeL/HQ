"""Her thinking on the page while she works, and how long he waited (app/thoughts.py, the brain's Thought pieces, the
chat's progress file, the page's side in tests/web/thinking.test.mjs): python3 tests/test_thinking.py. No Claude."""
import json
import os
import shutil
import stat
import subprocess
import sys
import time
from pathlib import Path

import _kit
from _kit import need, done

ws = _kit.workspace("thinking")
line = ws / "HQ" / "direct-line"
line.mkdir(parents=True)
os.environ.update(HQ_DIRECT_DIR=str(line), HQ_DIRECT_DRY="1", HQ_DIRECT_AGENT="donna")
os.environ.pop("HQ_DIRECT_TEAM", None)
os.environ.pop("HQ_DIRECT_COACHING", None)

import thoughts  # noqa: E402

# ---------------------------------------------------------------- the time, in the page's form
need([thoughts.took(x) for x in (0, 3, 3.4, 59.4, 60, 65, 750)] == ["0s", "3s", "3s", "59s", "1m0s", "1m5s", "12m30s"],
     "the time reads 3s under a minute and 1m5s from a minute")
need(thoughts.took(None) == "" and thoughts.took(-1) == "", "no time says nothing")

# ---------------------------------------------------------------- the stream: marks out, a few lines only
s = thoughts.Stream()
s.thought("He wants the list. [[END CALL]]Let me look")
s.step("the to-do list")
s.new_thought()
s.thought("Found it, now saying it [[SWI")
shown = s.shown()
need(all("[[" not in p["x"] and "END CALL" not in p["x"] for p in shown), "the call's hidden marks never show, also half of one")
need([p["k"] for p in shown] == ["t", "s", "t"], "her thinking and her steps keep their order")
s2 = thoughts.Stream()
for i in range(20):
    s2.step(f"step {i}")
    s2.new_thought()
    s2.thought("word " * 400)
need(len(s2.shown()) <= thoughts.KEEP and all(len(p["x"]) <= thoughts.PIECE_MAX + 1 for p in s2.shown()),
     "long thinking is kept to the last few pieces, each cut to its end")
need(s2.shown()[-1]["x"].startswith("…"), "a piece cut short starts with …")

# ---------------------------------------------------------------- her formatting stays, from the stream to the page, the thread and the saved call
f3 = thoughts.Stream()
f3.thought("First I look.\n\n**Plan:**\n- the  list\n- the week")
f3.step("the to-do list")
f3.new_thought()
f3.thought("Then I answer.")
live, kept3 = f3.shown(), f3.full()
need(live[0]["x"] == "First I look.\n\n**Plan:**\n- the list\n- the week" and kept3 == live,
     "line breaks, a paragraph, bold and a list stay in the live view and in what's kept")
need([p["k"] for p in kept3] == ["t", "s", "t"], "separate thoughts stay apart, with the step between them")
ln = thoughts.to_line(kept3, "3s")
need("\n" not in ln and thoughts.from_line(ln) == (kept3, "3s"), "the saved call's one line keeps her line breaks through the round trip")
need(thoughts.from_line("*thinking (2s): an old one-line thought<br>· the calendar*") ==
     ([{"k": "t", "x": "an old one-line thought"}, {"k": "s", "x": "the calendar"}], "2s"), "a thinking line saved before still reads as it was")
long = thoughts.Stream()
long.thought("\n".join(f"- point {i} of the list" for i in range(80)))
cut = long.shown()[0]["x"]
need(cut.startswith("…\n- point") and len(cut) <= thoughts.PIECE_MAX + 3, "a long thought shows its newest part, cut at a line's start")

# ---------------------------------------------------------------- steps in plain words, never the command or the path
class D:
    def __init__(self, verdict, why):
        self.verdict, self.why = verdict, why


need(thoughts.plain_step("Read", D("allow", "reading in the folder")) == "reading in the folder", "a step is the policy's plain why")
need(thoughts.plain_step("Bash", D("allow", "the to-do list (adding a row)")) == "the to-do list", "the why is cut at its aside")
need(thoughts.plain_step("Bash", D("allow", "git push")) is None, "a command is never shown")
need(thoughts.plain_step("Read", D("allow", "reading notes/today.md")) is None, "a path is never shown")
need(thoughts.plain_step("Bash", D("deny", "not allowed here")) is None, "a refused step isn't shown")
need(thoughts.plain_step("ToolSearch", D("allow", "session helper")) is None, "loading tools says nothing")

# ---------------------------------------------------------------- the chat's progress file
p = thoughts.Progress(line, since=time.time() - 5)
p.thought("Thinking about the list")
p.write(force=True)
f = thoughts.progress_file(line)
need(f.exists() and f.parent == _kit.HQ / "scratch" / "progress", "the progress file is in HQ's own scratch")
need(ws not in f.parents, "never in the workspace")
need(stat.S_IMODE(f.stat().st_mode) == 0o600, "only this user can read it")
got = thoughts.read(line)
need(got and got["items"] and got["items"][0]["x"] == "Thinking about the list" and abs(got["since"] - p.since) < 0.01,
     "the page gets her thinking and when his text went in")
p2 = thoughts.Progress(line, since=time.time())
for w in ("A", "B", "C"):
    p2.thought(w)
need(thoughts.read(line)["items"][0]["x"] == "ABC", "every piece of her thinking is written as it comes, none held back")
p.clear()
need(not f.exists() and thoughts.read(line) is None, "cleared, it's gone")
thoughts.write(f, {"pid": 999999, "since": 1, "at": time.time(), "items": [{"k": "t", "x": "left over"}]})
need(thoughts.read(line) is None and not f.exists(), "one left over by a reply that's gone is removed, never shown")
thoughts.write(f, {"pid": os.getpid(), "since": 1, "at": time.time() - thoughts.STALE_S - 5, "items": []})
need(thoughts.read(line) is None and not f.exists(), "one older than a reply can run is removed")

# the status server finds it under the same key (status/server.mjs progressOf)
node = shutil.which("node")
if node:
    js = ("const {createHash}=require('crypto');const fs=require('fs');let r=process.argv[1];try{r=fs.realpathSync(r)}catch{}"
          "console.log(createHash('sha256').update(r,'utf8').digest('hex').slice(0,16))")
    out = subprocess.run([node, "-e", js, str(line)], capture_output=True, text=True).stdout.strip()
    need(out + ".json" == f.name, "the status server's key for the line is the same")
    src = (_kit.HQ / "status" / "server.mjs").read_text(encoding="utf8")
    need("progress: await progressOf(" in src and "now: Date.now() / 1000" in src, "direct.json carries the progress and the server's clock")

# ---------------------------------------------------------------- a reply: the time kept with it, her thinking nowhere
import direct_line  # noqa: E402

his = direct_line.add("me", "What's on my list?")
time.sleep(0.05)
direct_line.reply()
msgs = direct_line.read_lines(line)
hers = [m for m in msgs if m["from"] == "agent"]
need(hers and isinstance(hers[-1].get("took"), (int, float)) and hers[-1]["took"] >= 0, "her reply keeps how long he waited")
need("took" not in [m for m in msgs if m["from"] == "me"][-1], "his own text has no time")
need(not thoughts.progress_file(line).exists(), "no progress file is left once she answered")
raw = (line / "thread.jsonl").read_text(encoding="utf8")
need("items" not in raw, "the thread holds nothing of the running reply's progress")

# ---------------------------------------------------------------- the brain reads her thinking from the stream
import brain  # noqa: E402

need(brain._thinking_delta({"type": "content_block_start", "content_block": {"type": "thinking", "thinking": ""}}) == ("", True),
     "a thinking block's start is a new piece")
need(brain._thinking_delta({"type": "content_block_delta", "delta": {"type": "thinking_delta", "thinking": "Hm"}}) == ("Hm", False),
     "her thinking comes in as it streams")
need(brain._thinking_delta({"type": "content_block_delta", "delta": {"type": "text_delta", "text": "Hi"}}) is None,
     "her words aren't thinking")
need(brain.SHOW_THINKING.get("display") == "summarized", "the session asks for her thinking as words")
import config  # noqa: E402

need(isinstance(config.CALL_THOUGHTS, bool) and isinstance(config.TEXT_THOUGHTS, bool), "calls and chats have a switch each")
# an older Claude Code doesn't know the option and would fail every answer: her thinking is only asked for from the version it was tried with
import stat as _stat, tempfile as _tf
_d = _tf.mkdtemp()
def _fake_cli(ver):
    p_ = os.path.join(_d, "claude-" + ver.replace(".", "_").split()[0])
    open(p_, "w").write("#!/bin/sh\necho '%s'\n" % ver)
    os.chmod(p_, 0o755)
    return p_
need(config.thoughts_known(_fake_cli("2.1.100 (Claude Code)")) is False, "an older Claude Code isn't asked for her thinking")
need(config.thoughts_known(_fake_cli("%d.%d.%d (Claude Code)" % config.THOUGHTS_FROM)) is True, "the version it was tried with is")
need(config.thoughts_known(_fake_cli("9.0.0 (Claude Code)")) is True, "a newer one is")
need(config.thoughts_known(_fake_cli("hello")) is False and config.thoughts_known("/nonexistent/claude") is False, "one that can't be read isn't")

# ---------------------------------------------------------------- on a call: kept in the saved call, never as something said
import transcript  # noqa: E402

seen = []
calls = ws / "calls"
tr = transcript.CallTranscript(folder=calls, agent="Donna") if "agent" in transcript.CallTranscript.__init__.__code__.co_varnames else transcript.CallTranscript(folder=calls)
tr.on_line = lambda who, text, **extra: seen.append((who, text, extra))
tr.user("What's on today?")
kept = [{"k": "t", "x": "He asks about today. [[END CALL]]"}, {"k": "s", "x": "reading the calendar"}]
st = thoughts.Stream()
st.thought(kept[0]["x"])
st.step(kept[1]["x"])
tr.reply("Two things today.", took="3s", thinking=st.full())
tr.reply("Anything else?")
need(seen[-2][2] == {"took": "3s", "thinking": [{"k": "t", "x": "He asks about today."}, {"k": "s", "x": "reading the calendar"}]},
     "her line goes to the page with how long he waited and what she thought")
saved = tr.path.read_text(encoding="utf8")
rows = [l for l in saved.splitlines() if l.startswith("- ")]
need(any(r.split(" ", 2)[2].startswith("*thinking (3s): <hr>He asks about today.<hr>· reading the calendar*") for r in rows),
     "the saved call keeps it as a thinking line of its own")
need([i for i, r in enumerate(rows) if "*thinking" in r][0] + 1 == [i for i, r in enumerate(rows) if "Two things today." in r][0],
     "right before the answer it led to")
lines = transcript.read_lines(tr.path)
need([l["who"] for l in lines] == ["user", "hq", "hq"], "the past call has no line of its own for it: it isn't something said")
need(lines[1].get("took") == "3s" and lines[1].get("thinking", [{}])[1] == {"k": "s", "x": "reading the calendar"},
     "the past call gives it back with her answer")
need("thinking" not in lines[2] and "took" not in lines[2], "her next line has none of it")
data = transcript.read_call(tr.path.stem, calls)
listed = transcript.list_calls(calls)
need(data and data["lines"][1].get("thinking") and listed and listed[0]["said"] == 3, "the call's list counts only what was said")
cont = transcript.continue_from(tr.path.stem, calls, max_chars=4000)
need(cont and "He asks about today" not in cont["text"] and "reading the calendar" not in cont["text"],
     "continuing a call never feeds her thinking back to her")
import about_self  # noqa: E402
_, her_said = about_self.call_lines(saved, [])
need("He asks about today" not in her_said and "Two things today." in her_said, "the harvest of what she said about herself skips it")
need("*thinking" in config.WRAP_UP_PROMPT and "never something said" in config.WRAP_UP_PROMPT,
     "the after-call work is told it's her thinking, never something said")
need(thoughts.from_line("*thinking (1m5s)*") == ([], "1m5s") and thoughts.from_line("**HQ:** hi") is None, "a thinking line reads back, and only a thinking line")

# ---------------------------------------------------------------- a chat: kept with her reply, never in her next reply's context
d = thoughts.Stream()
d.thought("Checking the list first")
d.step("the to-do list")
d.new_thought()
d.thought("**Then:**\n- say it")
m = direct_line.add("agent", "Three things on it.", "reply", took=2.0, thinking=d.full())
back = [x for x in direct_line.read_lines(line) if x.get("id") == m["id"]][0]
need(back.get("thinking") == [{"k": "t", "x": "Checking the list first"}, {"k": "s", "x": "the to-do list"}, {"k": "t", "x": "**Then:**\n- say it"}] and back.get("took") == 2.0,
     "her reply keeps what she thought and how long it took")
direct_line.add("me", "Thanks")
ctx = direct_line.history()
need("Three things on it." in ctx and "Checking the list first" not in ctx and "the to-do list" not in ctx,
     "her next reply's context has her words, never her thinking")
import thread_search  # noqa: E402
need(not thread_search.search(["Checking"], line), "the search of old texts doesn't find her thinking")

# ---------------------------------------------------------------- the page's side
if node:
    r = subprocess.run([node, str(_kit.HQ / "tests" / "web" / "peerprogress.test.mjs")], capture_output=True, text=True, timeout=60, cwd=str(_kit.HQ))
    for ln in r.stdout.strip().splitlines():
        if ln.startswith(("ok   ", "FAIL ")):
            need(ln.startswith("ok"), "the backup asks the main: " + ln[5:])
    need(r.returncode == 0, "the backup's checks ended well")
if node:
    r = subprocess.run([node, str(_kit.HQ / "tests" / "web" / "thinking.test.mjs")], capture_output=True, text=True, timeout=120, cwd=str(_kit.HQ))
    for ln in r.stdout.strip().splitlines():
        if ln.startswith(("ok   ", "FAIL ")):
            need(ln.startswith("ok"), ln[5:])
    need(r.returncode == 0, "the page's checks ended well" + ("" if r.returncode == 0 else ": " + (r.stderr.strip()[-400:] or r.stdout.strip()[-400:])))
done()
