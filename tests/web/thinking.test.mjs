// Her thinking on the page while she works, and how long he waited (web/logic/thinking.js, the call's hq-think in
// call.js, the chats' bubbles in texts.js, the engine's rich text), run with node: node tests/web/thinking.test.mjs.
// No browser, no server: only the page's own logic. One line per check, as tests/_kit.py.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..');
const th = await import(path.join(ROOT, 'web', 'logic', 'thinking.js'));
const call = await import(path.join(ROOT, 'web', 'logic', 'call.js'));
const tx = await import(path.join(ROOT, 'web', 'logic', 'texts.js'));
const eng = await import(path.join(ROOT, 'web', 'engine.js'));

const fails = [];
const need = (ok, what) => { console.log((ok ? 'ok   ' : 'FAIL ') + what); if (!ok) fails.push(what); };

// ---------------------------------------------------------------- the time's form
need([0, 3, 59.4, 60, 65, 750].map(th.took).join(',') === '0s,3s,59s,1m0s,1m5s,12m30s', 'the time reads 3s, and 1m5s from a minute');
need(th.took(null) === '' && th.took(-2) === '', 'no time says nothing');
need(th.saved([{ k: 's', x: 'the list [[CALL BACK]]' }, { k: 't', x: ' ' }]).length === 1 && th.saved([]) === null, 'what was kept shows with marks out, all of it');

// ---------------------------------------------------------------- marks out, a few lines only
const its = th.items([{ k: 't', x: 'Okay [[END CALL]] done' }, { k: 's', x: 'the to-do list' }, { k: 't', x: '' }, { k: 't', x: 'and [[THREE-WA' }]);
need(its.every((i) => !i.x.includes('[[') && !i.x.includes('END CALL')), 'the call\'s hidden marks never show');
need(its.length === 3 && its[1].k === 's', 'empty pieces go, steps stay steps');
need(th.items(Array.from({ length: 9 }, (_, i) => ({ k: 't', x: 'p' + i }))).length === 9, 'everything she has thought so far is kept for the page');
need(th.items(Array.from({ length: th.KEEP + 9 }, (_, i) => ({ k: 't', x: 'p' + i }))).length === th.KEEP, 'up to a generous most');
need(th.newest(th.items(Array.from({ length: 9 }, (_, i) => ({ k: 't', x: 'p' + i })))).length === th.NEWEST, 'the spot under the orb takes the newest few');

// ---------------------------------------------------------------- a call: the count, frozen at her first words, then gone
let t = call.thinkStep(null, { on: true }, 1000);
need(t && t.took === null && t.items.length === 0, 'his turn goes in: the count starts');
need(call.thinkCount(t, 13000) === '12s' && call.thinkCount(t, 66000) === '1m5s', 'the count runs while he waits');
t = call.thinkStep(t, { items: [{ k: 't', x: 'Looking at the week' }] }, 2000);
need(t.items[0].x === 'Looking at the week', 'her thinking comes as it comes');
t = call.thinkStep(t, { took: 3.2 }, 4200);
need(call.thinkCount(t, 99000) === '3s', 'at her first words the count stops: it took 3s');
need(call.thinkStep(t, { on: false }, 5000) === null, 'when the turn is over her thinking goes');
need(call.thinkStep(null, { items: [{ k: 't', x: 'late' }] }, 6000) === null, 'a late piece after the turn shows nothing');

// ---------------------------------------------------------------- a chat: the typing bubble and her answer's time
const now = Date.now() / 1000;
const D = { lines: { donna: { msgs: [
  { at: now - 100, from: 'me', text: 'Hi' },
  { at: now - 97, from: 'agent', text: 'Morning.', id: 'a1', took: 3, thinking: [{ k: 't', x: 'He says hi' }, { k: 's', x: 'the to-do list' }] },
  { at: now - 30, from: 'me', text: 'What\'s on today?' }
], waiting: true, ok: true, think: { since: now - 30, items: [{ k: 't', x: 'Checking the agenda' }, { k: 's', x: 'reading the calendar' }], skew: 0 } } },
pending: { donna: [] }, seen: {} };
const ag = { name: 'Donna', tint: '#eee', accent: '#123456' };
const bs = tx.bubblesFor('donna', D, ag, true, null).filter((b) => b.txText);
const typing = bs.find((b) => b.txTyping);
need(typing && String(typing.t) === 'Donna is typing… 30s', 'the typing bubble counts how long he has waited');
need(typing.t.think && typing.t.think.length === 2 && typing.t.think[1].k === 's', 'her thinking and steps ride with it, small');
const hers = bs.find((b) => b.align === 'flex-start' && !b.txTyping);
need(hers.t.took === '3s' && !hers.t.think, 'her answer keeps how long it took');
need(hers.t.thought && hers.t.thought.length === 2 && hers.t.thought[0].x === 'He says hi', 'what she thought stays with her answer, above it');
need(!String(hers.t).includes('3s') && !String(hers.t).includes('He says hi') && !String(typing.t).includes('agenda'), 'her thinking and the time are never in the text that is read out');
const heard = [];
tx.bubblesFor('donna', D, ag, true, (key, text) => { heard.push(text); return { txHearOn: true }; });
need(heard.length && heard.every((x) => !x.includes('He says hi') && !x.includes('the to-do list')), 'the speaker reads her words only, never her thinking');
need(tx.bubblesFor('donna', D, ag, true, (key, text) => ({ txHearOn: true })).filter((b) => b.txTyping).every((b) => !b.txHearOn), 'the live thinking line has no speaker');
const done = { lines: { donna: Object.assign({}, D.lines.donna, { waiting: false, think: null }) }, pending: { donna: [] }, seen: {} };
need(!tx.bubblesFor('donna', done, ag, true, null).some((b) => b.txTyping), 'no reply running: nothing changes');
need(tx.WAIT_LOOK_MS === 1000, 'while her reply runs the chat is looked at every second');

// ---------------------------------------------------------------- the engine draws it, small and in italics
const r = eng.rich('Donna is typing… 5s', { marks: false, think: [{ k: 't', x: 'Hm' }], took: '' });
need(r.think && String(r) === 'Donna is typing… 5s', 'the thinking is drawn beside the text, never part of it');
const src = fs.readFileSync(path.join(ROOT, 'web', 'engine.js'), 'utf8');
need(/THINK_STYLE = '[^']*font-style: italic[^']*max-height: 96px|THINK_STYLE = '[^']*max-height: 96px[^']*font-style: italic/.test(src), 'under the orb: small, italic, a few lines at most');
need(/THINK_ALL_STYLE = '[^']*font-style: italic/.test(src) && !/THINK_ALL_STYLE = '[^']*max-height/.test(src), 'in the chat and a call\'s lines: small, italic, nothing slides away');

// ---------------------------------------------------------------- every call screen without the lines beside it shows it under her name
const CALLS = ['phone/spotlight/call.html', 'phone/desk/call.html', 'phone/thread/call.html', 'mac/thread/call.html'];
need(CALLS.every((f) => { const s = fs.readFileSync(path.join(ROOT, 'web', 'templates', f), 'utf8'); return s.includes('{{ cl.thinkOn }}') && s.includes('{{ cl.think }}') && s.includes('{{ cl.thinkCount }}'); }),
  'the phone\'s three call screens and Thread on the Mac show the count and her thinking under the orb');

// ---------------------------------------------------------------- her thinking keeps its shape, and nothing in it runs
const shaped = th.items([{ k: 't', x: 'First I look.\n\n**Plan:**\n- the list\n-   the  week\n\n\n\nDone' }, { k: 's', x: ' the to-do\n list ' }]);
need(shaped[0].x === 'First I look.\n\n**Plan:**\n- the list\n- the week\n\nDone', 'her line breaks, paragraphs and list stay (only doubled spaces and empty lines go)');
need(shaped[1].x === 'the to-do list', 'a step stays one line');
need(th.saved([{ k: 't', x: 'a\nb' }])[0].x === 'a\nb' && th.saved([{ k: 't', x: 'old one-line thought' }])[0].x === 'old one-line thought', 'kept thinking keeps its lines; an old one-line one reads as it was');
const nodes = eng.thinkNodes(th.items([{ k: 't', x: '**Plan:**\n- one\n- two\n\n<img src=x onerror="window.bad=1"><script>window.bad=2</script>' }, { k: 's', x: 'the calendar' }]));
const names = new Set(), texts = [];
const walk = (n) => { if (n.text !== undefined) { texts.push(n.text); return; } names.add(n.name); (n.kids || []).forEach(walk); };
nodes.forEach(walk);
need(names.has('ul') && names.has('li') && names.has('strong'), 'a thought is drawn like her answers: bold and a list');
need([...names].every((x) => ['span', 'p', 'ul', 'ol', 'li', 'strong', 'em', 'a', 'br'].includes(x)), 'no element from her text other than the safe renderer\'s own');
need(texts.some((t) => t.includes('<img src=x')) && texts.some((t) => t.includes('<script>')), 'markup in a thought stays words, never runs');
need(texts.includes('· the calendar'), 'a step shows as one quiet line between her thoughts');

console.log(fails.length ? 'FAILED: ' + fails.join('; ') : 'All passed.');
process.exit(fails.length ? 1 : 0);

// ---------------------------------------------------------------- one sentence a line, more air between thoughts
{
  const eng = await import(path.join(ROOT, 'web', 'engine.js'));
  const s = eng.sentencesOf('First one. Second one, e.g. this, goes on. Dr. Smith is at 10.30. Done? Yes');
  need(s.length === 5 && s[1] === 'Second one, e.g. this, goes on.' && s[2] === 'Dr. Smith is at 10.30.', 'running text is cut into its sentences, not at an abbreviation or inside a number');
  need(eng.sentencesOf('- one\n- two').length === 1, 'a list stays whole');
  need(eng.sentencesOf('Para one. Still one.\n\nPara two!').length === 3, 'paragraphs are cut too');
  const es = fs.readFileSync(path.join(ROOT, 'web', 'engine.js'), 'utf8');
  const sg = Number((es.match(/SENT_GAP = (\d+)/) || [])[1]), pg = Number((es.match(/PIECE_GAP = (\d+)/) || [])[1]);
  need(sg > 0 && pg > sg, 'a little air between sentences, more between one thought and the next');
}

// ---------------------------------------------------------------- the chat follows what comes in while he is at its end
{
  const mk = (top) => { const b = { scrollHeight: 1000, clientHeight: 400, scrollTop: top, on: null, addEventListener(ev, fn) { this.on = fn; } }; return b; };
  const a = mk(600);                       // at the end
  tx.followEnd(a, false);
  a.scrollHeight = 1600;                   // a long text of hers comes in: measured now he'd look scrolled up
  tx.followEnd(a, false);
  need(a.scrollTop === 1600, 'at the end, a long new text still pulls the chat down');
  const b = mk(600);
  tx.followEnd(b, false);
  b.scrollTop = 100; b.on();               // he scrolls up to read
  b.scrollHeight = 1600;
  tx.followEnd(b, false);
  need(b.scrollTop === 100, 'scrolled up, the chat stays where he is reading');
  b.scrollTop = 1200; b.on();              // he scrolls back down to the end
  b.scrollHeight = 2000;
  tx.followEnd(b, false);
  need(b.scrollTop === 2000, 'back at the end, it follows again');
  const c = mk(0);
  tx.followEnd(c, true);
  need(c.scrollTop === 1000, 'opening a chat always goes to its end');
}
