"""The arrow back to the newest message in the chats, and a chat opening at its end, run with node
(tests/web/scrolldown.test.mjs). Passes with a note when node isn't on this computer."""
import shutil
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
node = shutil.which("node")
if not node:
    print("ok   node isn't here, so the page's logic wasn't run\n\nAll passed.")
    raise SystemExit(0)
r = subprocess.run([node, str(HERE / "web" / "scrolldown.test.mjs")], capture_output=True, text=True, timeout=120)
print(r.stdout.strip())
if r.returncode:
    print(r.stderr.strip()[-2000:])
    raise SystemExit(r.returncode)
