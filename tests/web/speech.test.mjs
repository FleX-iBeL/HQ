// Talking and listening outside a call (web/logic/speech.js and the bubbles in texts.js), run with
// node: node tests/web/speech.test.mjs. No browser: the microphone, the recorder, the server and the
// player are stand-ins, so only the page's own logic is checked. One line per check, as tests/_kit.py.
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..');
const sp = await import(path.join(ROOT, 'web', 'logic', 'speech.js'));
const tx = await import(path.join(ROOT, 'web', 'logic', 'texts.js'));

const fails = [];
const need = (ok, what) => { console.log((ok ? 'ok   ' : 'FAIL ') + what); if (!ok) fails.push(what); };
const tick = () => new Promise((r) => setTimeout(r, 0));
const settle = async () => { for (let i = 0; i < 10; i++) await tick(); };

// ---------------------------------------------------------------- the clip's type
need(sp.pickType((t) => t === 'audio/webm;codecs=opus' || t === 'audio/mp4') === 'audio/webm;codecs=opus', 'a browser with Opus records webm');
need(sp.pickType((t) => t === 'audio/mp4') === 'audio/mp4', 'Safari, the iPhone and the Mac app record mp4');
need(sp.pickType(() => false) === '', 'with none it leaves the type to the browser');
need(sp.pickType((t) => { if (t.startsWith('audio/webm')) throw new Error('no'); return t === 'audio/mp4'; }) === 'audio/mp4', 'a type check that throws is skipped');

// ---------------------------------------------------------------- the text into the box
need(sp.addHeard('', 'Book the dentist') === 'Book the dentist', 'an empty box gets what was said');
need(sp.addHeard('Book it', 'for Friday') === 'Book it for Friday', 'what was said goes after what was typed, with a space');
need(sp.addHeard('Book it \n', ' for Friday ') === 'Book it for Friday', 'one space between, whatever was at the end');
need(sp.addHeard('Book it', '   ') === 'Book it', 'nothing heard leaves the box as it was');
need(sp.sayable('x'.repeat(5000)).length === sp.SAY_MAX, 'a text over the cap is cut to it');
need(sp.sayable('One. ' + 'y'.repeat(2100) + '. ' + 'z'.repeat(3000)).endsWith('.'), 'a long text is cut at the last sentence that fits');
need(sp.voiceOf('mp', (k) => ({ 'hq-voice-moneypenny': 'bf_emma' }[k] || null)) === 'bf_emma', 'her voice is the one picked on this device');
need(sp.voiceOf('donna', () => null) === '', 'no pick: the server reads in her own voice');

// ---------------------------------------------------------------- his texts never, hers with a tap
const D = { lines: { donna: { msgs: [
  { at: 1000, from: 'me', text: 'Hi' },
  { at: 1001, from: 'agent', text: 'Morning.', id: 'a1' },
  { at: 1002, from: 'agent', text: 'A note for myself', quiet: true }
], waiting: true, ok: true } }, pending: { donna: [{ id: 'p1', text: 'Sent now', at: 1003, state: 'sent' }] }, seen: {} };
const ag = { name: 'Agent', tint: '#eee', accent: '#123456' };
const hearOf = (key, text) => ({ txHearOn: true, txPlay: () => key + '|' + text });
const bs = tx.bubblesFor('donna', D, ag, true, hearOf).filter((b) => b.txText);
const his = bs.filter((b) => b.align === 'flex-end');
need(his.length === 2 && his.every((b) => !b.txHearOn && !b.txPlay && !b.txTap), 'his own texts (sent and on their way) have no speaker and no tap');
need(bs.filter((b) => b.align === 'flex-start' && !b.txTyping).every((b) => b.txHearOn && typeof b.txPlay === 'function'), 'each of her texts has a speaker');
need(bs.some((b) => b.txTyping && !b.txHearOn), '"is typing…" has no speaker');
need(bs.find((b) => b.txPlay && b.txPlay().endsWith('|Morning.')).txPlay().startsWith('donna:a1:'), 'a text is known by its own id');
need(tx.bubblesFor('donna', D, ag, false, null).every((b) => !b.txHearOn), 'without hearing (the demo) there is no speaker');
// a tap on the text itself reads nothing: no handler on a bubble or a line in any template
const fs = await import('node:fs');
const TPL = ['phone/shared/chat.html', 'mac/spotlight/chat.html', 'mac/desk/chat.html', 'mac/thread/shell.html', 'phone/thread/space.html',
  'phone/shared/callLog.html', 'mac/shared/callLog.html', 'mac/spotlight/call.html', 'mac/desk/call.html', 'mac/thread/transcript.html', 'phone/shared/transcript.html'];
const tpl = TPL.map((f) => fs.readFileSync(path.join(ROOT, 'web', 'templates', f), 'utf8'));
const mac = TPL.map((f, i) => [f, tpl[i]]).filter(([f]) => f.startsWith('mac/')).map(([, t]) => t);
const phone = TPL.map((f, i) => [f, tpl[i]]).filter(([f]) => f.startsWith('phone/')).map(([, t]) => t);
need(mac.every((t) => !/onClick="\{\{ [bl]\.txTap/.test(t) && t.includes('.txHearOn }}')), 'on the Mac a tap on the text reads nothing: the speaker beside it does');
need(phone.every((t) => /onClick="\{\{ [bl]\.txTap \}\}"/.test(t) && t.includes('.txActive }}') && !t.includes('.txHearOn }}')), 'on the phone the text itself is tapped, the buttons only show while it reads');
need(tpl.every((t) => t.includes('.txPlay }}') && t.includes('aria-label="Stop"')), 'every chat and call template has Pause and Stop');
need(tpl.every((t) => /aria-label="Stop" onClick="\{\{ [bl]\.txStop \}\}" style="[^"]*margin-left: -\d+px/.test(t)), 'Stop sits close to Pause, like one small control');

// ---------------------------------------------------------------- stand-ins for the browser
function makeApp(st) {
  const said = [];
  const app = { state: Object.assign({ drafts: {}, voiceOn: true }, st || {}), said,
    setState(p) { Object.assign(this.state, typeof p === 'function' ? p(this.state) : p); }, say(t) { said.push(t); } };
  return app;
}
const fetched = [];
const player = { src: '', plays: 0, paused: 0, played: [], setAttribute() {}, removeAttribute(n) { if (n === 'src') this.src = ''; }, load() {},
  pause() { this.paused++; }, play() { this.plays++; this.played.push(this.src); return Promise.resolve(); } };
let heardText = 'for Friday', sayGate = null;
sp.env.fetch = async (url, o) => {
  fetched.push({ url, o });
  if (url === 'api/say') { if (sayGate) await sayGate; return { ok: true, status: 200, blob: async () => new Blob(['wav'], { type: 'audio/wav' }) }; }
  if (url === 'api/hear') return { ok: true, status: 200, json: async () => ({ ok: true, text: heardText }) };
  throw new Error('not asked for: ' + url);
};
sp.env.Audio = () => player;
sp.env.store = () => null;
sp.env.cue = () => { cues++; };
sp.env.wake = () => {};
let cues = 0;
const timers = [];
sp.env.later = (f) => { timers.push(f); return timers.length; };
const runTimers = () => { while (timers.length) timers.shift()(); };
const tracks = [];
sp.env.media = () => ({ getUserMedia: async () => { const t = { enabled: true, stopped: false, stop() { this.stopped = true; } }; tracks.push(t); return { getTracks: () => [t], getAudioTracks: () => [t] }; } });
class Rec {
  static isTypeSupported(t) { return t === 'audio/mp4'; }
  constructor(stream, o) { this.mimeType = (o && o.mimeType) || ''; this.state = 'inactive'; }
  start() { this.state = 'recording'; }
  stop() { this.state = 'inactive'; this.ondataavailable({ data: new Blob(['clip'], { type: this.mimeType }) }); this.onstop(); }
}
sp.env.Recorder = () => Rec;
const box = { value: 'Book it', events: [], dispatchEvent(e) { this.events.push(e.type); }, setSelectionRange() {} };
sp.env.box = () => box;

// ---------------------------------------------------------------- talking: a tap, a tap
let app = makeApp();
sp.click(app, 'textsChat');
await settle();
need(app.state.txTalkPhase === 'listening' && app.state.txTalkBox === 'textsChat', 'a tap starts listening in that box');
need(cues === 1, 'the buzz and the low sound when talking starts');
sp.click(app, 'textsChat');
await settle();
const hearCall = fetched.find((f) => f.url === 'api/hear');
need(!!hearCall && hearCall.o.headers['content-type'] === 'audio/mp4' && hearCall.o.headers['x-hq'] === 'speech', 'a second tap sends the clip as mp4 when that is what records');
need(box.value === 'Book it for Friday' && box.events.includes('input'), 'the text lands after what was typed, as typed text');
need(!fetched.some((f) => f.url !== 'api/hear'), 'nothing is sent to her');
need(app.state.txTalkPhase === '' && tracks.every((t) => t.stopped), 'idle again, and the microphone is let go');

// a press held past the hold time listens until he lets go
fetched.length = 0; cues = 0; box.value = ''; heardText = 'Call me at three';
app = makeApp();
sp.press(app, 'textsSpace', { pointerId: 7, button: 0, preventDefault() {} });
await settle();
runTimers();
need(cues === 1 && app.state.txTalkPhase === 'listening', 'held: the cue comes at the hold time');
sp.letGo(app, 7);
await settle();
need(box.value === 'Call me at three', 'let go: what was said is in the box');

// a short press is a tap: it listens on until the next one
fetched.length = 0; box.value = '';
app = makeApp();
sp.press(app, 'textsHome', { pointerId: 8, button: 0, preventDefault() {} });
await settle();
sp.letGo(app, 8);
need(app.state.txTalkPhase === 'listening', 'a short press keeps listening');
sp.press(app, 'textsHome', { pointerId: 9, button: 0, preventDefault() {} });
await settle();
need(fetched.some((f) => f.url === 'api/hear') && app.state.txTalkPhase === '', 'the next press stops it');
runTimers(); // the click a press is followed by is the press's; this test sends none

// nothing heard, and never during a call
heardText = '';
app = makeApp();
sp.click(app, 'textsChat'); await settle(); sp.click(app, 'textsChat'); await settle();
need(app.said[app.said.length - 1] === sp.WORDS.nothing, 'nothing heard says so in plain words');
app = makeApp({ onCall: true });
sp.click(app, 'textsChat'); await settle();
need(!app.state.txTalkPhase && app.said[0] === sp.WORDS.onCall, 'no recording while a call is on this page');

// ---------------------------------------------------------------- hearing: speaker, pause, carry on, stop
fetched.length = 0;
app = makeApp();
const sv = () => sp.hearVals(app, app.state, 'a', 'First', 'donna');
need(sv().txSpk && !sv().txStopOn && sv().txPlayLabel === 'Read this out', 'at rest: one speaker, "Read this out"');
let open; sayGate = new Promise((r) => { open = r; });
const go = sp.speaker(app, 'a', 'First', 'donna');
await tick();
need(sv().txSpk && sv().txBusy === 'true' && !sv().txStopOn, 'while the server makes the sound: the speaker is busy');
open(); sayGate = null; await go;
need(app.state.txHearing === 'a' && player.played[player.played.length - 1].startsWith('blob:'), 'the speaker reads her text out');
need(JSON.parse(fetched[0].o.body).agent === 'donna' && !('voice' in JSON.parse(fetched[0].o.body)), 'her own voice when none was picked here');
need(sv().txPause && sv().txStopOn && sv().txPlayLabel === 'Pause', 'while it reads: Pause, with Stop beside it');
const paused0 = player.paused, srcNow = player.src;
sp.speaker(app, 'a', 'First', 'donna');
need(player.paused === paused0 + 1 && player.src === srcNow && sv().txResume && sv().txPlayLabel === 'Carry on', 'Pause pauses where it is: the button becomes Carry on');
const plays0 = player.plays;
sp.speaker(app, 'a', 'First', 'donna');
need(player.plays === plays0 + 1 && player.src === srcNow && sv().txPause, 'Carry on goes on from there');
sv().txStop();
need(app.state.txHearing === '' && player.src === '' && sv().txSpk && !sv().txStopOn, 'Stop ends it: back to the one speaker');
await sp.speaker(app, 'a', 'First', 'donna');
player.onended();
need(app.state.txHearing === '' && sv().txSpk, 'when it finishes by itself: back to the speaker');
const blobs = () => player.played.filter((s) => s.startsWith('blob:')).length;
const blobs0 = blobs();
sayGate = new Promise((r) => { open = r; });
const first = sp.speaker(app, 'a', 'First', 'mp');
await tick();
const second = sp.speaker(app, 'b', 'Second', 'mp');
open(); sayGate = null;
await first; await second;
need(app.state.txHearing === 'b' && blobs() === blobs0 + 1, 'another speaker stops the first and reads the second only');
need(JSON.parse(fetched[fetched.length - 1].o.body).agent === 'moneypenny', 'her id on the server');
sp.stopReading(app);
app = makeApp();
sp.click(app, 'textsChat'); await settle();
const before = fetched.length;
await sp.speaker(app, 'c', 'Third', 'donna');
need(fetched.length === before && !app.state.txHearing, 'nothing is read out while he talks into a box');
sp.stopAll(app);
need(!app.state.txTalkPhase, 'a call starting stops the recording');

// the phone: a tap on the text
app = makeApp();
await sp.tapText(app, 'p1', 'One', 'donna');
need(app.state.txHearing === 'p1', 'phone: a tap on her text reads it out');
need(sp.hearVals(app, app.state, 'p1', 'One', 'donna').txActive && !sp.hearVals(app, app.state, 'p2', 'Two', 'donna').txActive, 'phone: the buttons show only beside the text being read');
await sp.tapText(app, 'p2', 'Two', 'donna');
need(app.state.txHearing === 'p2', 'phone: a tap on another text switches');
await sp.tapText(app, 'p2', 'Two', 'donna');
need(app.state.txHearing === '', 'phone: a tap on the same text while it reads stops it');
await sp.tapText(app, 'p3', 'Three', 'donna', { target: { closest: (q) => (q === 'a' ? {} : null) } });
need(app.state.txHearing === '', 'phone: a tap on a link in her text opens the link, it is not read out');

// ---------------------------------------------------------------- hearing during a call: muted while it plays
const mutes = [];
sp.env.mute = (a, m) => { mutes.push(m); a.state.muted = m; };
const { callHooks } = await import(path.join(ROOT, 'web', 'logic', 'call.js'));
app = makeApp({ onCall: true, muted: false });
await sp.speaker(app, 'd', 'Fourth', 'donna');
need(app.state.txHearing === 'd' && !app.said.length, 'her line is read out during a call');
need(mutes.join() === 'true' && app.state.muted === true, 'he is muted while it plays, as with the Mute button');
sp.speaker(app, 'd', 'Fourth', 'donna');
need(app.state.muted === false && mutes.join() === 'true,false', 'paused: the mute goes back');
sp.speaker(app, 'd', 'Fourth', 'donna');
need(app.state.muted === true && mutes.join() === 'true,false,true', 'carried on: muted again');
player.onended();
need(app.state.txHearing === '' && app.state.muted === false && mutes.join() === 'true,false,true,false', 'when it ends, the mute goes back: open again');
mutes.length = 0;
app = makeApp({ onCall: true, muted: true });
await sp.speaker(app, 'e1', 'Fifth', 'donna');
sp.stopReading(app);
need(app.state.muted === true && !app.state.txHearing, 'already muted stays muted once it is stopped');
mutes.length = 0;
app = makeApp({ onCall: true, muted: false });
await sp.speaker(app, 'f1', 'One', 'pepper');
await sp.speaker(app, 'f2', 'Two', 'pepper');
need(app.state.txHearing === 'f2' && mutes.join() === 'true', 'another line switches without opening the mic in between');
callHooks.byHand();
need(!app.state.txHearing && mutes.join() === 'true', 'his own press on Mute wins: the reading stops and nothing is put back');
mutes.length = 0;
const real = sp.env.fetch;
sp.env.fetch = async () => { throw new Error('away'); };
app = makeApp({ onCall: true, muted: false });
await sp.speaker(app, 'g', 'Six', 'donna');
sp.env.fetch = real;
need(app.state.muted === false && mutes.join() === 'true,false' && app.said[0] === sp.WORDS.away, 'a reading that fails puts the mute back');
const lines = callHooks.hearLine(app, app.state, 'call:1:0', 'Hi', 'donna');
need(lines.txHearOn && typeof lines.txPlay === 'function', 'her lines on the call have a speaker');
app = makeApp({ onCall: true });
sp.click(app, 'textsChat'); await settle();
need(!app.state.txTalkPhase && app.said[0] === sp.WORDS.onCall, 'talking into a box is still refused during a call');

console.log();
console.log(fails.length ? 'FAILED: ' + fails.join('; ') : 'All passed.');
process.exit(fails.length ? 1 : 0);
