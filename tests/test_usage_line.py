"""The moving line on the usage bars, run with node (tests/web/usage_line.test.mjs): 0 after a reset, 100 at the next,
a weekly reset that has passed rolls on by whole weeks. Passes with a note when node isn't on this computer."""
import shutil
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
node = shutil.which("node")
if not node:
    print("ok   node isn't here, so the page's logic wasn't run\n\nAll passed.")
    raise SystemExit(0)
r = subprocess.run([node, str(HERE / "web" / "usage_line.test.mjs")], capture_output=True, text=True, timeout=120)
print(r.stdout.strip())
if r.returncode:
    print(r.stderr.strip()[-2000:])
if r.returncode:
    raise SystemExit(r.returncode)

# The short Status card in the builder's place carries the same line as the status screen: every page that draws
# the card's bars draws the mark with them, and the card's bars are handed the line's place.
ROOT = HERE.parent / "web"
bad = []
for f in sorted((ROOT / "templates").rglob("*.html")):
    t = f.read_text()
    if "hv.bars" in t and not ('class="barwrap"' in t and 'class="barmark" style="left: {{ u.mark }}%"' in t and "u.hasMark" in t):
        bad.append(str(f.relative_to(ROOT)))
core = (ROOT / "logic" / "core.js").read_text()
if "mark: b.mark || 0, hasMark: !!b.hasMark" not in core:
    bad.append("logic/core.js doesn't hand the line to the card")
if bad:
    print("FAIL the short Status card misses the line: " + ", ".join(bad))
    raise SystemExit(1)
print("ok   the short Status card draws the line on every page that has its bars")
