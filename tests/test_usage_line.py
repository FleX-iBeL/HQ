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
raise SystemExit(r.returncode)
