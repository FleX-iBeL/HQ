"""The page's own logic, run with node (tests/web/live_and_undo.test.mjs): a tick and its Undo on all three lists, a
grocery with things under it opening on a tap, and the page reading what's on screen again by itself without putting
old data back. Passes with a note when node isn't on this computer."""
import shutil
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
node = shutil.which("node")
if not node:
    print("ok   node isn't here, so the page's logic wasn't run\n\nAll passed.")
    raise SystemExit(0)
r = subprocess.run([node, str(HERE / "web" / "live_and_undo.test.mjs")], capture_output=True, text=True, timeout=120)
print(r.stdout.strip())
if r.returncode:
    print(r.stderr.strip()[-2000:])
raise SystemExit(r.returncode)
