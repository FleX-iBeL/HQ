// The inbox area (Donna): mail on home, his quick notes, her notes (in each of the three
// spaces), her nudges, what she keeps an eye out for, cleared notes.
// Conventions: see ../WIRING.md. vals(st, ctx, D): D is the demo module or the real data.
//
// Real data: state.data.inbox = { notes: the answer of GET api/notes, mail: the very important
// mail (the `mail` of GET api/todo), notesFailed / mailFailed: why a load failed }.
import * as demo from './demo/inbox.js';
import { flip } from './util.js';

export const NAME = 'inbox';
export const WIRED = true;
export const LOADING_OK = true;
export { demo };

export const start = { nudges: { passport: false, fine: false }, nbell: { passport: true, fine: true }, clearedOpen: false };

// ---- loading ----------------------------------------------------------------------------

const put = (app, part) => app.setData('inbox', (old) => Object.assign({}, old || {}, part));
async function fetchNotes(app) {
  try { put(app, { notes: await app.api.get('api/notes'), notesFailed: '' }); } catch (err) { put(app, { notesFailed: err.message || 'no answer' }); }
}
async function fetchMail(app) {
  try {
    const t = await app.api.get('api/todo');
    put(app, { mail: (t && Array.isArray(t.mail)) ? t.mail : [], mailFailed: '' });
  } catch (err) { put(app, { mailFailed: err.message || 'no answer' }); }
}
export async function load(app) { await Promise.all([fetchNotes(app), fetchMail(app)]); }
export const enter = { notes: fetchNotes, mail: fetchMail };
// live: what each screen re-reads by itself every few seconds while it's shown (app.js liveTick), so a change
// made elsewhere (a call, a text, the other computer) shows without opening the screen again.
export const live = { mail: fetchMail, notes: fetchNotes, home: load, donna: load };

// A change to the notes: shown at once, then the server's answer (or back as it was, and said).
async function notesChange(app, body, patch, fail) {
  if (patch) put(app, { notes: patch(app.state.data.inbox.notes) });
  try {
    const notes = await app.api.post('api/notes', body, 'notes');
    if (notes && Array.isArray(notes.items)) put(app, { notes });
    return true;
  } catch (err) {
    app.say(fail || 'Couldn’t save that. Try again.');
    fetchNotes(app);
    return false;
  }
}

// ---- words ------------------------------------------------------------------------------

const DAYS = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'];
const MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
// "2026-11-26 10:38:27" or "2026-11-26": Today, 10:38 / Yesterday / Tuesday / 4 Nov
function when(s, withTime) {
  const m = /^(\d{4})-(\d\d)-(\d\d)(?:[ T](\d\d):(\d\d))?/.exec(String(s || ''));
  if (!m) return String(s || '');
  const d = new Date(+m[1], +m[2] - 1, +m[3]), now = new Date();
  const diff = Math.round((new Date(now.getFullYear(), now.getMonth(), now.getDate()) - d) / 864e5);
  const t = withTime && m[4] ? ', ' + m[4] + ':' + m[5] : '';
  if (diff === 0) return 'Today' + t;
  if (diff === 1) return 'Yesterday' + t;
  if (diff > 1 && diff < 7) return DAYS[d.getDay()] + t;
  return d.getDate() + ' ' + MON[d.getMonth()] + (d.getFullYear() !== now.getFullYear() ? ' ' + d.getFullYear() : '') + t;
}
const short = (t, n) => (t.length > n ? t.slice(0, n - 1).trimEnd() + '…' : t);

// ---- a nudge, opened ----------------------------------------------------------------------
// A nudge tied to a to-do item opens that item: by its name as the nudge has it, else an open item that was
// renamed from that name (the to-do list keeps "Renamed from: …" in its notes), else the one open item whose
// name holds all its words. Anything else opens the nudge's own sheet: what it is, why, how often, the next one.
const norm = (t) => String(t || '').toLowerCase().replace(/[\u2018\u2019]/g, "'").replace(/\s+/g, ' ').trim();
const OPEN = (it) => !it.status || /open|scheduled|waiting|on hold/i.test(it.status);
function itemFor(app, name) {
  const lists = (app.state.data.todo && app.state.data.todo.lists) || [];
  const want = norm(name);
  if (!want) return null;
  const all = [];
  for (const l of lists) if (!/done|letgo|groc|wish/.test(l.kind || '')) for (const it of l.items || []) all.push([l, it]);
  let hit = all.filter(([, it]) => norm(it.title) === want);
  if (hit.length !== 1) hit = all.filter(([, it]) => OPEN(it) && norm(it.notes).includes('renamed from: ' + want + '.'));
  if (hit.length !== 1) { const words = want.split(' ').filter((w) => w.length > 2); hit = all.filter(([, it]) => OPEN(it) && words.length && words.every((w) => norm(it.title).includes(w))); }
  return hit.length === 1 ? hit[0] : null;
}
const HOW_OFTEN = { little: 'About once a day', normal: 'About twice a day', much: 'About every three hours' };
function dayWords(s) {
  const m = /^(\d{4})-(\d\d)-(\d\d)/.exec(s || '');
  if (!m) return '';
  const d = new Date(+m[1], +m[2] - 1, +m[3]), now = new Date();
  const ahead = Math.round((d - new Date(now.getFullYear(), now.getMonth(), now.getDate())) / 864e5);
  const t = /[ T](\d\d:\d\d)/.exec(s);
  if (ahead === 1) return 'Tomorrow' + (t ? ', ' + t[1] : '');
  return when(s, true);
}
function openNudge(app, x, done) {
  const hit = x.item ? itemFor(app, x.item) : null;
  if (hit) { app.go('todoItem', { tdItem: hit[1].id, tdList: hit[0].key, tdPath: [hit[1].id] }); return; }
  const rows = [];
  if (x.reason) rows.push({ a: 'Why it matters', b: x.reason, pick: () => {} });
  rows.push({ a: 'How often', b: (x.paused ? 'Paused for now' : (HOW_OFTEN[x.matters] || HOW_OFTEN.normal)) + (x.added ? ', since ' + dayWords(x.added).toLowerCase() : ''), pick: () => {} });
  if (x.next && !x.paused) rows.push({ a: 'The next nudge', b: dayWords(x.next), pick: () => {} });
  if (x.deadline) rows.push({ a: 'Deadline', b: dayWords(x.deadline), pick: () => {} });
  if (x.item) rows.push({ a: 'On your to-do list', b: x.item, pick: () => {} });
  rows.push({ a: 'Done', b: 'It’s done: she stops nudging', pick: () => { app.setState({ sheet: null }); done(); } });
  app.setState({ sheet: 'nudge', nudgeOpen: { title: x.text, rows } });
}

// ---- shaping ----------------------------------------------------------------------------

export function vals(st, ctx, D) {
  if (D === demo) return demoVals(st, ctx, D);
  const { app } = ctx;
  const notes = D && D.notes, mail = D && Array.isArray(D.mail) ? D.mail.filter((m) => !/resolved/i.test(m.status || '')) : null;
  const hers = (notes && notes.hers) || { items: [], watches: [], nudges: [] };
  const nudging = Array.isArray(hers.nudges) ? hers.nudges : [];
  const ready = !!(notes && Array.isArray(notes.items));

  const patchNudge = (x, fn) => (n) => Object.assign({}, n, { hers: Object.assign({}, n.hers, { nudges: fn(n.hers.nudges || []) }) });
  const nudgeDone = (x) => () => notesChange(app, { nudge_done: x.n }, patchNudge(x, (ns) => ns.filter((y) => y.n !== x.n)), 'Couldn’t stop that nudge. Try again.')
    .then((ok) => { if (ok) app.say('Done. She stopped nudging', () => notesChange(app, { nudge_reopen: x.n }, null, 'Couldn’t bring that nudge back. Try again.')); });
  // The bell: quiet until tomorrow morning; tapped again, she goes on as before.
  const nudgeBell = (x) => () => {
    const quiet = !x.paused;
    notesChange(app, quiet ? { nudge_later: x.n } : { nudge_wake: x.n }, patchNudge(x, (ns) => ns.map((y) => (y.n === x.n ? Object.assign({}, y, { paused: quiet }) : y))),
      quiet ? 'Couldn’t quiet that nudge. Try again.' : 'Couldn’t wake that nudge. Try again.')
      .then((ok) => { if (ok) app.say(quiet ? 'Quiet until tomorrow morning' : 'She’s nudging you again'); });
  };
  const quietWords = (x) => (x.next ? 'Quiet until ' + dayWords(x.next).replace(/^(Today|Tomorrow|Yesterday)/, (w) => w.toLowerCase()) : 'Quiet for now');
  // A button inside a tappable row does only its own thing.
  const keyOpen = (fn) => (e) => { if (e.target === e.currentTarget && (e.key === 'Enter' || e.key === ' ')) { e.preventDefault(); fn(); } };
  const own = (fn) => (e) => { if (e && e.stopPropagation) e.stopPropagation(); fn(); };
  const nudges = nudging.map((x) => ({ title: x.text, sub: x.paused ? quietWords(x) : 'She’s nudging you until it’s done', label: 'Done', deco: 'none', fc: '#0f172a',
    toggle: own(nudgeDone(x)), open: () => openNudge(app, x, nudgeDone(x)), key: keyOpen(() => openNudge(app, x, nudgeDone(x))) }));
  const nudgeRows = nudging.map((x) => ({ id: 'n' + x.n, t: x.text, when: x.paused ? quietWords(x) : 'Nudging you until it’s done',
    bell: own(nudgeBell(x)), bellBg: x.paused ? '#f1f5f9' : '#f5f3ff', bellFg: x.paused ? '#94a3b8' : '#6d28d9',
    bellAria: x.paused ? 'Quiet until tomorrow morning. Tap to nudge again' : 'Nudging you. Tap for quiet until tomorrow morning',
    done: own(nudgeDone(x)), doneLabel: 'Done', open: () => openNudge(app, x, nudgeDone(x)), key: keyOpen(() => openNudge(app, x, nudgeDone(x))) }));

  // Newest first, as the design lists them.
  const myNotes = ready ? notes.items.slice().reverse().map((it) => ({ id: it.id, t: it.text, when: when(it.when, true),
    clear: () => notesChange(app, { clear: it.id }, (n) => Object.assign({}, n, { items: n.items.filter((y) => y.id !== it.id) }), 'Couldn’t clear that note. Try again.')
      .then((ok) => { if (ok) app.say('Cleared the note', () => notesChange(app, { restore: it.id }, null, 'Couldn’t bring that note back. Try again.')); }) })) : [];
  const addNote = (text) => notesChange(app, { add: text }, (n) => Object.assign({}, n, { items: n.items.concat([{ id: 'new-' + Date.now(), when: '', text }]) }), 'Couldn’t save that note. Try again.');
  // Only Donna keeps notes of her own in HQ; Pepper's and Moneypenny's lists are empty until HQ keeps theirs.
  const herNotes = st.space === 'donna' && Array.isArray(hers.items) ? hers.items.map((it) => ({ id: it.id, t: it.text, when: when(it.when, false),
    clear: () => notesChange(app, { clear_hers: it.id }, (n) => Object.assign({}, n, { hers: Object.assign({}, n.hers, { items: (n.hers.items || []).filter((y) => y.id !== it.id) }) }), 'Couldn’t clear her note. Try again.')
      .then((ok) => { if (ok) app.say('Cleared her note', () => notesChange(app, { restore_hers: it.id }, null, 'Couldn’t bring her note back. Try again.')); }) })) : [];
  const eyeRows = (hers.watches || []).map((w) => ({ t: w.text,
    when: [w.until ? 'until ' + when(w.until, false) : '', w.matches ? w.matches + (w.matches === 1 ? ' update' : ' updates') : ''].filter(Boolean).join(' · ') || 'always' }));
  // His newest cleared notes (`cleared` on api/notes), each with Put back.
  const clearedRows = ready && Array.isArray(notes.cleared) ? notes.cleared.map((c) => ({ id: c.id, t: c.text, when: 'Cleared ' + when(c.cleared, false).replace(/^(Today|Yesterday)/, (w) => w.toLowerCase()),
    back: () => notesChange(app, { restore: c.id }, (n) => Object.assign({}, n, { items: n.items.concat([{ id: c.id, when: c.when, text: c.text }]), cleared: (n.cleared || []).filter((y) => y.id !== c.id) }), 'Couldn’t put that note back. Try again.')
      .then((ok) => { if (ok) app.say('The note is back'); }) })) : [];

  const mailItems = (mail || []).map((m) => ({ subject: m.subject || '(no subject)', from: 'From ' + (m.from || 'someone') + ' · ' + when(m.when, false).toLowerCase(),
    what: m.what || '', onList: /on the list/i.test(m.status || '') }));
  const nMail = mailItems.length;
  const mine = myNotes.length, herCount = (hers.items || []).length;
  const homeLines = { nudges: { t: nudging.length ? nudging.length + (nudging.length === 1 ? ' nudge: ' : ' nudges: ') + nudging.map((x) => short(x.text, 28)).join(', ') : 'No nudges left', c: '#0f172a', w: '400' } };
  if (nMail) homeLines.mail = { t: nMail + ' very important mail', c: '#b42318', w: '600' };
  const retry = (what) => () => { put(app, { [what + 'Failed']: '' }); (what === 'notes' ? fetchNotes : fetchMail)(app); };

  return {
    sheets: { nudge: st.nudgeOpen || { title: '', rows: [] } },
    agent: { donna: { rows: {
      mail: ['Mail', mail ? (nMail ? nMail + ' very important' : 'Nothing important') : (D && D.mailFailed ? 'Didn’t load' : ''), 'mail', nMail ? '#b42318' : '#475569', nMail ? '600' : '400'],
      notes: ['Notes', ready ? (mine ? mine + ' of yours' : 'None of yours') + (herCount ? ', ' + herCount + ' of hers' : '') : '', 'notes']
    }, homeLines } },
    submit: { inboxNote: addNote },
    values: {
      nudges, nudgeCount: nudging.length, nudgeRows,
      myNotes, myNotesEmpty: ready && !mine, herNotes, herNotesEmpty: ready && !herNotes.length, isDonnaNotes: st.space === 'donna',
      nudgesEmpty: !nudging.length, eyesEmpty: !eyeRows.length,
      eyeRows, clearedRows, hasCleared: clearedRows.length > 0, clearedOpen: st.clearedOpen,
      toggleCleared: () => app.setState((x) => ({ clearedOpen: !x.clearedOpen })), clearedLabel: st.clearedOpen ? 'Hide cleared notes' : 'Show cleared notes (' + clearedRows.length + ')',
      notesLoading: !ready && !(D && D.notesFailed), notesFailed: !!(D && D.notesFailed), notesRetry: retry('notes'),
      mailItems, mailEmpty: !!mail && !nMail, mailLoading: !mail && !(D && D.mailFailed), mailFailed: !!(D && D.mailFailed), mailRetry: retry('mail'), mailRest: false
    }
  };
}

// The made-up content, shaped exactly as the prototypes do (demo mode). The mail screen's one
// example is the prototypes' own text, which their markup had written in.
const DEMO_MAIL = [{ subject: 'Your contract is ready to sign', from: 'From the landlord · this morning', what: 'Donna flagged it because it has a deadline: Monday.', onList: false }];
function demoVals(st, ctx, D) {
  const { app } = ctx;
  const nudges = D.nudges.map((n) => {
    const isDone = st.nudges[n.id];
    return { title: n.title, sub: isDone ? 'Done · she stopped nudging' : n.sub, label: isDone ? 'Undo' : 'Done',
      deco: isDone ? 'line-through' : 'none', fc: isDone ? '#94a3b8' : '#0f172a', toggle: flip(app, 'nudges', n.id) };
  });
  const nudgeCount = D.nudges.filter((n) => !st.nudges[n.id]).length;
  const allDone = D.nudges.every((n) => st.nudges[n.id]);
  const nudgeRows = D.nudgeNotes.map((n) => {
    const on = st.nbell[n[0]]; const isDone = st.nudges[n[0]];
    return { t: n[1], when: isDone ? 'Done' : 'Nudging you ' + n[2], bell: flip(app, 'nbell', n[0]),
      bellBg: on ? '#f5f3ff' : '#f1f5f9', bellFg: on ? '#6d28d9' : '#94a3b8', bellAria: on ? 'Stop the texts for this nudge' : 'Text me for this nudge',
      done: flip(app, 'nudges', n[0]), doneLabel: isDone ? 'Undo' : 'Done' };
  });
  // The real screens also give each of his notes a Clear; here it does nothing.
  const myNotes = D.myNotes.map((n) => Object.assign({ clear: () => {} }, n));
  return {
    agent: { donna: { rows: D.rows, homeLines: Object.assign({ nudges: { t: allDone ? D.nudgeLines.none : D.nudgeLines.left, c: '#0f172a', w: '400' } }, D.homeLines) } },
    submit: { inboxNote: () => {} },
    values: {
      nudges, nudgeCount, nudgeRows,
      myNotes, myNotesEmpty: false, herNotes: D.notesBy[st.space], herNotesEmpty: false, isDonnaNotes: st.space === 'donna', nudgesEmpty: false, eyesEmpty: false,
      eyeRows: D.eyeRows, clearedRows: D.clearedRows, hasCleared: true, clearedOpen: st.clearedOpen,
      toggleCleared: () => app.setState((x) => ({ clearedOpen: !x.clearedOpen })), clearedLabel: st.clearedOpen ? 'Hide cleared notes' : 'Show cleared notes (' + D.clearedRows.length + ')',
      notesLoading: false, notesFailed: false, notesRetry: () => {},
      mailItems: DEMO_MAIL, mailEmpty: false, mailLoading: false, mailFailed: false, mailRetry: () => {}, mailRest: true
    }
  };
}
