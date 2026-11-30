// What she's thinking while she works on her answer, and how long he waited (30 November 2026). His words: "I would
// love to see that smaller in cursive. And maybe also the seconds after it. So 3S, for example, or 1M5S."
// Shared by the call (call.js, hq-think over the data channel) and the chats (texts.js, the progress that direct.json
// and the coaching GET carry while a reply runs). Never read out: only her words are.

// Her thinking stays (his words, 30 November 2026: "it should be permanently there"): small and in italics above the
// answer it led to, in the call's chat log, a past call and the chats, kept in the saved call and the thread.

// 3s under a minute, 1m5s from a minute (app/thoughts.py took() gives the same).
export function took(secs) {
  if (secs == null || !isFinite(secs) || secs < 0) return '';
  const s = Math.round(secs);
  return s < 60 ? s + 's' : Math.floor(s / 60) + 'm' + (s % 60) + 's';
}

// The call's hidden marks ([[END CALL]], [[CALL BACK]], [[SWITCH …]], [[THREE-WAY …]]) never shown, also a half one at the end.
export function unmarked(t) {
  return String(t || '').replace(/\[\[[^[\]\n]{0,60}\]\]/g, '').replace(/\[\[?[^[\]\n]{0,60}$/, '');
}

// One piece tidied the way app/thoughts.py does: her line breaks and formatting stay (30 November 2026, his words: "i do
// want the formatting to be correct in those thoughts, not this braindump thats one big line"); a step is one line.
function tidy(i) {
  const step = i && i.k === 's';
  const x = unmarked(i && i.x);
  const t = step ? x.replace(/\s+/g, ' ').trim()
    : x.replace(/\r/g, '').split('\n').map((l) => l.replace(/[ \t]+/g, ' ').replace(/\s+$/, '')).join('\n').replace(/\n{3,}/g, '\n\n').trim();
  return { k: step ? 's' : 't', x: t };
}

// The items as the page shows them while she works: [{k: 't'|'s', x}], marks out, empty ones gone. All of them (up to
// KEEP): in the chat and in a call's lines everything she has thought so far stays in view. NEWEST is the few the small
// spot under the call's orb shows.
export const KEEP = 60;
export const NEWEST = 4;
export const newest = (list) => (Array.isArray(list) ? list.slice(-NEWEST) : list);
export function items(list) {
  if (!Array.isArray(list)) return [];
  return list.map(tidy).filter((i) => i.x).slice(-KEEP);
}

// What was kept with her answer (a call's line or a text's `thinking`): every piece, marks out, in order.
export function saved(list) {
  if (!Array.isArray(list)) return null;
  const out = list.map(tidy).filter((i) => i.x);
  return out.length ? out : null;
}
