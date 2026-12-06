"""The arrow back to the newest message in the chats, and a chat opening at its end, run with node
(tests/web/scrolldown.test.mjs). Passes with a note when node isn't on this computer."""
import shutil
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent

# The Mac call screen fits the window (6 December 2026): the chat of the call scrolls in its own box, so the call's
# buttons and the text box stay in view and the arrow has a box that really scrolls.
for design in ("desk", "spotlight"):
    page = (HERE.parent / "web" / "templates" / "mac" / design / "call.html").read_text()
    fit = page.split("data-hq-call-fit", 1)[1].split(">", 1)[0]
    for need in ("flex-shrink: 1", "min-height: 0", "grid-template-rows: minmax(0, 1fr)"):
        assert need in fit, f"the Mac {design} call screen no longer fits the window: {need} is gone"
    assert 'class="callorb"' in page, f"the Mac {design} call circle lost the class that shrinks it in a low window"
assert ".callorb" in (HERE.parent / "web" / "css" / "mac.css").read_text()
print("ok   the Mac call screen fits the window, in Desk and Spotlight")
node = shutil.which("node")
if not node:
    print("ok   node isn't here, so the page's logic wasn't run\n\nAll passed.")
    raise SystemExit(0)
r = subprocess.run([node, str(HERE / "web" / "scrolldown.test.mjs")], capture_output=True, text=True, timeout=120)
print(r.stdout.strip())
if r.returncode:
    print(r.stderr.strip()[-2000:])
    raise SystemExit(r.returncode)
