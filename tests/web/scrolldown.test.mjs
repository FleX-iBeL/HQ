// The arrow back to the newest message (web/logic/scrolldown.js) and a chat opening at its end: node tests/web/scrolldown.test.mjs
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..');
const sd = await import(path.join(ROOT, 'web', 'logic', 'scrolldown.js'));
const tx = await import(path.join(ROOT, 'web', 'logic', 'texts.js'));

let bad = 0;
const ok = (c, what) => { console.log((c ? 'ok   ' : 'FAIL ') + what); if (!c) bad++; };

// shown only while he's scrolled up from the newest message
ok(!sd.away({ scrollHeight: 1000, clientHeight: 400, scrollTop: 600 }), 'at the newest message there is no arrow');
ok(!sd.away({ scrollHeight: 1000, clientHeight: 400, scrollTop: 560 }), 'nor a few lines above it');
ok(sd.away({ scrollHeight: 1000, clientHeight: 400, scrollTop: 300 }), 'scrolled up, the arrow is offered');
ok(!sd.away({ scrollHeight: 300, clientHeight: 400, scrollTop: 0 }), 'a chat that fits on the screen has none');

// bottom right of the messages
const at = sd.place({ left: 100, top: 50, right: 700, bottom: 650, width: 600, height: 600 });
ok(at && at.left === 700 - sd.INSET - sd.SIZE && at.top === 650 - sd.INSET - sd.SIZE, 'it sits in the bottom right corner of the messages');
ok(sd.place({ left: 0, top: 0, right: 40, bottom: 600, width: 40, height: 600 }) === null
  && sd.place({ left: 0, top: 0, right: 400, bottom: 60, width: 400, height: 60 }) === null, 'a box too small to carry it gets none');

// a chat he comes back to opens at the newest message, also when its texts arrive after the page first tried
const mk = (top) => ({ scrollHeight: 3000, clientHeight: 400, scrollTop: top, on: null, addEventListener(ev, fn) { this.on = fn; } });
const a = mk(0);
tx.followEnd(a, false);
ok(a.scrollTop === 3000, 'a chat seen for the first time goes to its newest message, not the top');
a.scrollTop = 500; a.on();
a.scrollHeight = 3400;
tx.followEnd(a, false);
ok(a.scrollTop === 500, 'once he has scrolled up it stays where he reads');

// wired into both chats, with no count on it
const src = (f) => fs.readFileSync(path.join(ROOT, 'web', 'logic', f), 'utf8');
ok(/scrolldown\.watch\(box\)/.test(src('texts.js')), 'the chats with the agents and a past call carry it');
ok(/scrolldown\.watch\(el\)/.test(src('call.js')) && /_hqEnd = true;[^\n]*\n\s*el\.addEventListener\('scroll'/.test(src('call.js')), "a call's chat carries it and opens at its newest line");
ok(/export const enter = \{ call: \(\) => scrollLogs\(true\), transcript: \(\) => scrollLogs\(true\) \}/.test(src('call.js')), "a call's chat he opens or comes back to goes to its newest line");
const s = src('scrolldown.js');
ok(/behavior: 'smooth'/.test(s) && /scrollHeight/.test(s), 'one tap scrolls smoothly all the way down');
ok(/b\.innerHTML = ARROW;/.test(s) && !/textContent|innerText|unread|badge/.test(s), 'only the arrow on it: no count of new messages');
ok(/var\(--hq-card\)/.test(s) && /var\(--hq-ink-2\)/.test(s), "it takes the design's own colours, light and dark");

console.log(bad ? `\nFAILED: ${bad}` : '\nAll passed.');
process.exit(bad ? 1 : 0);
