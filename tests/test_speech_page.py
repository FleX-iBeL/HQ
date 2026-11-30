"""The page's side of talking and listening outside a call (web/logic/speech.js, the bubbles in web/logic/texts.js):
python3 tests/test_speech_page.py. It runs tests/web/speech.test.mjs with node, which stands in for the microphone, the
recorder, the server and the player: the clip's type, the text put into the box after what's typed, his own texts not
tappable, one recording and one reading at a time, and nothing during a call."""
import shutil
import subprocess

import _kit
from _kit import need, done

node = shutil.which("node")
need(bool(node), "node is here to run the page's logic")
if node:
    r = subprocess.run([node, str(_kit.HQ / "tests" / "web" / "speech.test.mjs")], capture_output=True, text=True, timeout=120, cwd=str(_kit.HQ))
    for line in r.stdout.strip().splitlines():
        if line.startswith(("ok   ", "FAIL ")):
            need(line.startswith("ok"), line[5:])
    need(r.returncode == 0, "the page's speech checks ended well" + ("" if r.returncode == 0 else ": " + (r.stderr.strip()[-400:] or r.stdout.strip()[-400:])))
done()
