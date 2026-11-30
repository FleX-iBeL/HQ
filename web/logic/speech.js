// Talking and listening outside a call, for the texts area (logic/texts.js).
//
// Talk: the microphone next to Send in every text box. A tap starts it and a tap stops it; held
// past the call's hold time (HOLD_MS) it listens until he lets go. The start of talking gets the
// call's buzz and low sound. When it stops, the clip goes to POST api/hear and the text goes into
// the box after what's there, as if typed: nothing is sent until he presses Send.
// Listen: the speaker under one of her texts (or her lines in a past or live call) reads it out in
// her voice (POST api/say, the voice picked for her on this device); it turns into Pause / Carry on
// with Stop beside it. Another text's speaker stops the first. Never his own texts.
// One recording and one reading at a time. No recording while a call is on this page; a reading on a
// call mutes him the way the Mute button does, and puts the mute back afterwards (MUTE_AFTER).
// Both endpoints take plain fetch (see API.md): api.js speaks JSON only.
import { HOLD_MS, TALK_SOUND_MS, wakeSound, talkCue, callHooks, setCallMuted } from './call.js';

// ---------------------------------------------------------------- what can be checked without a browser

// The clip's type: the first the browser can record, Opus in webm first, then AAC in mp4 (Safari,
// the iPhone, the Mac app). '' lets the browser pick.
export const TYPES = ['audio/webm;codecs=opus', 'audio/webm', 'audio/mp4', 'audio/ogg;codecs=opus'];
export function pickType(can) {
  for (const t of TYPES) { try { if (can(t)) return t; } catch (e) { /* not this one */ } }
  return '';
}
// What he said goes after what's already in the box, with one space between.
export function addHeard(was, heard) {
  const h = String(heard == null ? '' : heard).trim();
  const w = String(was == null ? '' : was);
  if (!h) return w;
  if (!w.trim()) return h;
  return w.replace(/\s+$/, '') + ' ' + h;
}
// The server reads at most 4000 characters: a longer text is read up to its last sentence that fits.
export const SAY_MAX = 4000;
export function sayable(text) {
  const t = String(text == null ? '' : text).trim();
  if (t.length <= SAY_MAX) return t;
  const cut = t.slice(0, SAY_MAX);
  const end = Math.max(cut.lastIndexOf('. '), cut.lastIndexOf('! '), cut.lastIndexOf('? '), cut.lastIndexOf('\n'));
  return end > SAY_MAX / 2 ? cut.slice(0, end + 1) : cut;
}
// Her id on the server and the voice picked for her on this device (as a call sends it), else none:
// then the server reads in her own.
const SRV = { donna: 'donna', pepper: 'pepper', mp: 'moneypenny' };
export const serverId = (k) => SRV[k] || k;
export function voiceOf(k, get) {
  const id = serverId(k);
  return (get('hq-voice-' + id) || get('hq-voice') || '');
}

export const WORDS = {
  blocked: 'The microphone isn’t allowed for HQ. Allow it in your settings, then try again.',
  nomic: 'No microphone was found.',
  cant: 'Talking into a text doesn’t work in this browser.',
  nothing: 'Nothing was heard. Try again, a little closer to the microphone.',
  away: 'HQ’s server couldn’t be reached. Try again in a moment.',
  failed: 'That couldn’t be turned into text. Try again.',
  onCall: 'You’re on a call. Hang up first.',
  readFailed: 'That couldn’t be read out. Try again.'
};

// What the page uses, swappable for a test.
export const env = {
  media: () => (typeof navigator !== 'undefined' ? navigator.mediaDevices : null),
  Recorder: () => (typeof MediaRecorder !== 'undefined' ? MediaRecorder : null),
  fetch: (...a) => fetch(...a),
  Audio: () => (typeof Audio !== 'undefined' ? new Audio() : null),
  store: (k) => { try { return localStorage.getItem(k); } catch (e) { return null; } },
  box: (name) => {
    if (typeof document === 'undefined') return null;
    const all = [...document.querySelectorAll('textarea[data-tx-box="' + name + '"]')];
    return all.find((el) => el.offsetParent !== null) || all[0] || null;
  },
  later: (f, ms) => setTimeout(f, ms),
  cue: (voiceOn) => { try { talkCue(voiceOn); } catch (e) { /* no sound */ } },
  wake: () => { try { wakeSound(); } catch (e) { /* no sound */ } },
  mute: (app, m) => setCallMuted(app, m) // the call's own mute, as the Mute button
};

// ---------------------------------------------------------------- the one recording and the one reading

export const rt = { box: '', phase: '', turn: 0, stream: null, rec: null, chunks: [], pressId: null, holdT: null, held: false,
  eaten: false, hooked: false, reading: '', hearState: '', readTurn: 0, player: null, url: '', readCall: false, muteWas: null, app: null };

const show = (app, box, phase) => {
  rt.box = phase ? box : ''; rt.phase = phase;
  app.setState({ txTalkBox: rt.box, txTalkPhase: phase });
};
function micOff() {
  if (rt.stream) { try { rt.stream.getTracks().forEach((t) => t.stop()); } catch (e) { /* gone */ } }
  rt.stream = null;
}
function fail(app, words) {
  rt.turn++;
  micOff();
  rt.rec = null; rt.chunks = [];
  show(app, '', '');
  app.say(words);
}
// The mic he picked in Settings (hq-mic), when this device has it; else the default one.
function micWant() {
  const a = { echoCancellation: true, noiseSuppression: true, autoGainControl: true };
  try { const p = JSON.parse(env.store('hq-mic') || 'null'); if (p && p.id) a.deviceId = { ideal: p.id }; } catch (e) { /* default */ }
  return a;
}
// The buzz and the low sound, and the mic silent while the sound plays (as on a call).
function cue(app) {
  env.cue(app.state.voiceOn !== false);
  const s = rt.stream;
  if (!s || app.state.voiceOn === false) return;
  s.getAudioTracks().forEach((t) => { t.enabled = false; });
  env.later(() => { if (rt.stream === s) s.getAudioTracks().forEach((t) => { t.enabled = true; }); }, TALK_SOUND_MS);
}

async function begin(app, box) {
  if (app.state.onCall) { app.say(WORDS.onCall); return false; }
  stopReading(app);
  const turn = ++rt.turn;
  show(app, box, 'listening');
  const md = env.media(), R = env.Recorder();
  if (!md || !md.getUserMedia || !R) { fail(app, WORDS.cant); return false; }
  let stream;
  try { stream = await md.getUserMedia({ audio: micWant() }); } catch (err) {
    if (turn !== rt.turn) return false;
    const n = (err && err.name) || '';
    fail(app, n === 'NotFoundError' || n === 'OverconstrainedError' ? WORDS.nomic : n === 'NotAllowedError' || n === 'SecurityError' ? WORDS.blocked : WORDS.cant);
    return false;
  }
  if (turn !== rt.turn) { stream.getTracks().forEach((t) => t.stop()); return false; } // stopped before the mic opened
  rt.stream = stream;
  const type = pickType((t) => !!(R.isTypeSupported && R.isTypeSupported(t)));
  let rec;
  try { rec = type ? new R(stream, { mimeType: type }) : new R(stream); } catch (e) {
    try { rec = new R(stream); } catch (e2) { fail(app, WORDS.cant); return false; }
  }
  rt.rec = rec; rt.chunks = [];
  rec.ondataavailable = (ev) => { if (turn === rt.turn && ev.data && ev.data.size) rt.chunks.push(ev.data); };
  rec.onstop = () => heard(app, turn, rec.mimeType || type || 'audio/mp4');
  try { rec.start(); } catch (e) { fail(app, WORDS.cant); return false; }
  return true;
}

// Stop listening: the clip goes to the server. Before the mic even opened, it just stops.
export function finish(app) {
  if (!rt.phase || rt.phase === 'working') return;
  const rec = rt.rec;
  if (!rec || rec.state === 'inactive') { rt.turn++; micOff(); rt.rec = null; show(app, '', ''); return; }
  show(app, rt.box, 'working');
  try { rec.stop(); } catch (e) { fail(app, WORDS.failed); }
}

async function heard(app, turn, type) {
  micOff();
  if (turn !== rt.turn) return;
  const B = typeof Blob !== 'undefined' ? Blob : null;
  const blob = B ? new B(rt.chunks, { type }) : null;
  rt.chunks = []; rt.rec = null;
  if (!blob || !blob.size) { fail(app, WORDS.nothing); return; }
  let r;
  try { r = await env.fetch('api/hear', { method: 'POST', cache: 'no-store', headers: { 'content-type': blob.type || type, 'x-hq': 'speech' }, body: blob }); } catch (e) {
    if (turn === rt.turn) fail(app, WORDS.away);
    return;
  }
  if (turn !== rt.turn) return;
  let j = null;
  try { j = await r.json(); } catch (e) { /* no answer body */ }
  if (turn !== rt.turn) return;
  if (!r.ok) { fail(app, r.status === 400 ? WORDS.nothing : WORDS.failed); return; }
  const text = String((j && j.text) || '').trim();
  if (!text) { fail(app, WORDS.nothing); return; }
  const box = rt.box;
  show(app, '', '');
  putIn(app, box, text);
}

// Into the box as if typed: the box's own input handler keeps the draft and grows the box.
export function putIn(app, box, text) {
  const el = env.box(box);
  const was = el ? el.value : (((app.state.drafts || {})[box]) || '');
  const now = addHeard(was, text);
  if (el) {
    el.value = now;
    if (typeof Event !== 'undefined') el.dispatchEvent(new Event('input', { bubbles: true }));
    try { el.setSelectionRange(now.length, now.length); } catch (e) { /* not a text box */ }
  } else app.setState((x) => ({ drafts: Object.assign({}, x.drafts, { [box]: now }) }));
  return now;
}

// The microphone button: a press starts listening; let go before HOLD_MS and it's a tap (it
// listens until the next tap), held longer it listens until he lets go.
function hook(app) {
  if (rt.hooked || typeof document === 'undefined') return;
  rt.hooked = true;
  document.addEventListener('pointerup', (ev) => letGo(app, ev.pointerId));
  document.addEventListener('pointercancel', (ev) => letGo(app, ev.pointerId));
  if (typeof window !== 'undefined') window.addEventListener('blur', () => letGo(app));
}
export function press(app, box, e) {
  if (e && e.button > 0) return;
  rt.eaten = true; // the click that follows a press is the press's
  if (e && e.preventDefault) e.preventDefault(); // the text box keeps its focus on a computer
  if (rt.phase === 'working') return;
  if (rt.phase) { if (rt.box === box) finish(app); return; } // the second tap
  if (app.state.onCall) { app.say(WORDS.onCall); return; }
  hook(app);
  env.wake();
  try { if (e && e.currentTarget && e.pointerId != null) e.currentTarget.setPointerCapture(e.pointerId); } catch (x) { /* fine without */ }
  rt.pressId = e && e.pointerId != null ? e.pointerId : 'p';
  rt.held = false;
  rt.holdT = env.later(() => { rt.holdT = null; if (rt.phase !== 'listening') return; rt.held = true; cue(app); }, HOLD_MS);
  begin(app, box);
}
export function letGo(app, id) {
  if (rt.pressId === null || (id !== undefined && id !== rt.pressId)) return;
  rt.pressId = null;
  env.later(() => { rt.eaten = false; }, 400); // in case no click follows the press
  if (rt.holdT !== null) { clearTimeout(rt.holdT); rt.holdT = null; if (rt.phase === 'listening') cue(app); return; } // a tap: listens on
  if (rt.held) { rt.held = false; finish(app); }
}
// A click with no press before it (the keyboard): a tap.
export function click(app, box) {
  if (rt.eaten) { rt.eaten = false; return; }
  if (rt.phase === 'working') return;
  if (rt.phase) { if (rt.box === box) finish(app); return; }
  if (app.state.onCall) { app.say(WORDS.onCall); return; }
  env.wake();
  begin(app, box).then((ok) => { if (ok) cue(app); });
}

// ---------------------------------------------------------------- reading her texts out

// A short silent sound, played on the tap itself so a phone lets the reading play when it arrives.
let silent = '';
function silence() {
  if (silent || typeof btoa === 'undefined') return silent;
  const n = 400, b = new Uint8Array(44 + n), v = new DataView(b.buffer);
  const str = (o, s) => { for (let i = 0; i < s.length; i++) b[o + i] = s.charCodeAt(i); };
  str(0, 'RIFF'); v.setUint32(4, 36 + n, true); str(8, 'WAVE'); str(12, 'fmt ');
  v.setUint32(16, 16, true); v.setUint16(20, 1, true); v.setUint16(22, 1, true); v.setUint32(24, 8000, true);
  v.setUint32(28, 8000, true); v.setUint16(32, 1, true); v.setUint16(34, 8, true); str(36, 'data'); v.setUint32(40, n, true);
  b.fill(128, 44);
  silent = 'data:audio/wav;base64,' + btoa(String.fromCharCode(...b));
  return silent;
}
function player() {
  if (!rt.player) {
    rt.player = env.Audio();
    if (rt.player) { try { rt.player.setAttribute('playsinline', ''); } catch (e) { /* fine */ } }
  }
  return rt.player;
}
// ---- the mute while a line is read on a call
// What the mute does once the reading ends, is stopped or fails: 'back' puts it as it was before
// the tap (muted stays muted, open opens again); 'muted' would leave him muted.
export const MUTE_AFTER = 'back';
function muteForReading(app) {
  if (rt.muteWas !== null) return; // already held for the line before
  rt.muteWas = !!app.state.muted;
  env.mute(app, true);
}
export function muteBack(app) {
  if (rt.muteWas === null) return;
  const was = rt.muteWas;
  rt.muteWas = null;
  if (app && app.state.onCall) env.mute(app, MUTE_AFTER === 'back' ? was : true);
}
// He pressed Mute or the space bar himself: his press wins, nothing is put back, and the reading stops.
callHooks.byHand = () => { rt.muteWas = null; if (rt.reading) stopReading(rt.app); };
// Her lines on the call (call.js's tLines) are tapped the same way as her texts.
callHooks.hearLine = (app, st, key, text, k) => hearVals(app, st, key, text, k);

// keep: another line takes over, so the mute held stays held.
export function stopReading(app, keep) {
  if (!keep) muteBack(app);
  rt.readTurn++;
  const p = rt.player;
  if (p) { try { p.onended = null; p.pause(); p.removeAttribute('src'); p.load(); } catch (e) { /* stopped */ } }
  if (rt.url) { try { URL.revokeObjectURL(rt.url); } catch (e) { /* gone */ } rt.url = ''; }
  const was = rt.reading;
  rt.reading = ''; rt.hearState = '';
  if (was && app && app.state.txHearing) app.setState({ txHearing: '', txHearState: '' });
}
const showHear = (app, key, state) => { rt.hearState = state; app.setState({ txHearing: key, txHearState: state }); };
// Pause where it is; on a call the mute goes back meanwhile.
export function pauseReading(app) {
  if (!rt.reading || rt.hearState !== 'playing') return;
  try { rt.player.pause(); } catch (e) { /* paused */ }
  muteBack(app);
  showHear(app, rt.reading, 'paused');
}
// Carry on from where it was paused; on a call he is muted again.
export function resumeReading(app) {
  if (!rt.reading || rt.hearState !== 'paused') return;
  if (app.state.onCall) muteForReading(app);
  const turn = rt.readTurn;
  showHear(app, rt.reading, 'playing');
  let q;
  try { q = rt.player.play(); } catch (x) { q = Promise.reject(x); }
  if (q && q.catch) q.catch(() => { if (turn === rt.readTurn) { stopReading(app); app.say(WORDS.readFailed); } });
}
// The speaker button: start; while it plays, pause; while paused, carry on. Busy: nothing.
export function speaker(app, key, text, k) {
  if (rt.reading === key) {
    if (rt.hearState === 'playing') pauseReading(app);
    else if (rt.hearState === 'paused') resumeReading(app);
    return undefined;
  }
  return hear(app, key, text, k);
}
// key: which text (one at a time), k: whose voice.
export async function hear(app, key, text, k) {
  stopReading(app, true);
  if (rt.phase) { muteBack(app); return; } // while he talks into a box nothing is read out (it would be heard)
  const words = sayable(text);
  if (!words) { muteBack(app); return; }
  const p = player();
  if (!p) { muteBack(app); app.say(WORDS.readFailed); return; }
  rt.app = app;
  rt.readCall = !!app.state.onCall;
  if (rt.readCall) muteForReading(app); else muteBack(app);
  try { p.src = silence(); const q = p.play(); if (q && q.catch) q.catch(() => {}); } catch (x) { /* fine without */ }
  const turn = ++rt.readTurn;
  rt.reading = key;
  showHear(app, key, 'busy');
  const voice = voiceOf(k, env.store);
  let r;
  try {
    r = await env.fetch('api/say', { method: 'POST', cache: 'no-store', headers: { 'content-type': 'application/json', 'x-hq': 'speech' },
      body: JSON.stringify(Object.assign({ text: words, agent: serverId(k) }, voice ? { voice } : {})) });
  } catch (x) {
    if (turn === rt.readTurn) { stopReading(app); app.say(WORDS.away); }
    return;
  }
  if (turn !== rt.readTurn) return;
  if (!r.ok) { stopReading(app); app.say(WORDS.readFailed); return; }
  let blob;
  try { blob = await r.blob(); } catch (x) { if (turn === rt.readTurn) { stopReading(app); app.say(WORDS.readFailed); } return; }
  if (turn !== rt.readTurn) return;
  rt.url = URL.createObjectURL(blob);
  p.onended = () => { if (turn === rt.readTurn) stopReading(app); };
  p.src = rt.url;
  showHear(app, key, 'playing');
  try { await p.play(); } catch (x) { if (turn === rt.readTurn) { stopReading(app); app.say(WORDS.readFailed); } }
}

// A call starting on this page stops both.
export function stopAll(app) {
  if (rt.reading) stopReading(app);
  if (rt.phase) { rt.turn++; micOff(); if (rt.rec && rt.rec.state !== 'inactive') { try { rt.rec.stop(); } catch (e) { /* gone */ } } rt.rec = null; rt.chunks = []; show(app, '', ''); }
}

// ---------------------------------------------------------------- the values

const BOXES = { chat: 'textsChat', space: 'textsSpace', home: 'textsHome' };
// The microphone button of each box: its look follows the call's Mute button (Talking… green,
// Transcribing… yellow).
export function talkVals(app, st, live) {
  const out = { noMenu: (e) => { if (e && e.preventDefault) e.preventDefault(); } };
  for (const k of Object.keys(BOXES)) {
    const box = BOXES[k];
    const ph = live && st.txTalkBox === box ? st.txTalkPhase : '';
    out[k] = {
      press: live ? (e) => press(app, box, e) : () => {},
      click: live ? () => click(app, box) : () => {},
      bg: ph === 'listening' ? '#dcfce7' : ph === 'working' ? '#fef9c3' : '#ffffff',
      fg: ph === 'listening' ? '#14532d' : ph === 'working' ? '#78350f' : '#0f172a',
      label: ph === 'listening' ? 'Listening. Tap to stop' : ph === 'working' ? 'Turning what you said into text' : 'Talk instead of typing',
      pressed: ph === 'listening' ? 'true' : 'false',
      busy: ph === 'working' ? 'true' : 'false'
    };
  }
  return out;
}
// Whether a tap on a text is a tap to hear it (the phone): not on a link, not the end of selecting words.
export function isHearTap(e) {
  if (!e) return true;
  const t = e.target;
  if (t && t.closest && t.closest('a')) return false;
  try {
    const sel = typeof getSelection !== 'undefined' ? getSelection() : null;
    if (sel && !sel.isCollapsed && String(sel).trim() && e.currentTarget && e.currentTarget.contains(sel.anchorNode)) return false;
  } catch (x) { /* no selection */ }
  return true;
}
// The phone: a tap on her text starts it, a tap on the same text while it reads stops it, another text switches.
export function tapText(app, key, text, k, e) {
  if (!isHearTap(e)) return undefined;
  if (rt.reading === key) { stopReading(app); return undefined; }
  return hear(app, key, text, k);
}
// A text of hers that can be read out. The Mac: a speaker beside it (txHearOn), which turns into Pause (or
// Carry on) with Stop beside it while it reads. The phone: a tap on the text (txTap); the same buttons show
// only while it reads (txActive). Busy (dimmed) while the server makes the sound.
export function hearVals(app, st, key, text, k) {
  const ph = st.txHearing === key ? (st.txHearState || 'busy') : '';
  return { txHearOn: true, txActive: !!ph, txTap: (e) => tapText(app, key, text, k, e), txCur: 'pointer',
    txPlay: () => speaker(app, key, text, k), txStop: () => stopReading(app),
    txSpk: ph === '' || ph === 'busy', txPause: ph === 'playing', txResume: ph === 'paused', txStopOn: ph === 'playing' || ph === 'paused',
    txPlayLabel: ph === 'playing' ? 'Pause' : ph === 'paused' ? 'Carry on' : 'Read this out', txBusy: ph === 'busy' ? 'true' : 'false', txOp: ph === 'busy' ? '0.45' : '1' };
}
export const NO_HEAR = { txHearOn: false, txActive: false, txCur: 'auto' };
