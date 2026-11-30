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

// The items as the page shows them: [{k: 't'|'s', x}], marks out, empty ones gone, the last few only.
export const KEEP = 4;
export function items(list) {
  if (!Array.isArray(list)) return [];
  return list.map((i) => ({ k: i && i.k === 's' ? 's' : 't', x: unmarked(i && i.x).replace(/\s+/g, ' ').trim() }))
    .filter((i) => i.x).slice(-KEEP);
}

// What was kept with her answer (a call's line or a text's `thinking`): every piece, marks out, in order.
export function saved(list) {
  if (!Array.isArray(list)) return null;
  const out = list.map((i) => ({ k: i && i.k === 's' ? 's' : 't', x: unmarked(i && i.x).replace(/\s+/g, ' ').trim() })).filter((i) => i.x);
  return out.length ? out : null;
}
