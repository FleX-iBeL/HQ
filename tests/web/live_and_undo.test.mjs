// The page's own logic, without a browser: node tests/web/live_and_undo.test.mjs
// 1. A tick and its Undo on all three lists: the toast says where it went, its Undo sends the undo, and the
//    list is as the server has it after. 2. A grocery with things under it opens on a tap; only its circle
//    ticks it; a plain one still ticks on a tap. 3. The live look: what's on screen is read again by itself,
//    nothing renders when nothing changed, and it never puts old data back over a change on its way.
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..');
const { Component } = await import(path.join(ROOT, 'web', 'app.js'));

let bad = 0;
const ok = (c, what) => { console.log((c ? 'ok   ' : 'FAIL ') + what); if (!c) bad++; };
const wait = (ms = 15) => new Promise((r) => setTimeout(r, ms));

const it = (id, name, state, sub = [], extra = {}) => Object.assign({ id, name, state, sub, links: [],
  totals: { subs: sub.length, subs_done: sub.filter((s) => s.state === 'done').length } }, extra);
// The lists as the server keeps them; `over` sets one item's state, as a change would.
function lists(over = {}) {
  const st = (id, s) => over[id] || s;
  return { lists: [
    { key: 'bucket', name: 'Bucketlist', items: [it('B1', 'Road trip', st('B1', 'open'))], totals: {}, open: 1 },
    { key: 'wish', name: 'Wishlist', items: [it('W1', 'Lamp', st('W1', 'open'))], totals: {}, open: 1 },
    { key: 'groceries', name: 'Groceries', items: [
      it('G1', 'Milk', st('G1', 'open')),
      it('G2', 'Pancakes', st('G2', 'open'), [it('G3', 'flour', st('G3', 'done')), it('G4', 'eggs', st('G4', 'done'))]),
      it('G5', 'Salad', st('G5', 'open'), [it('G6', 'tomatoes', st('G6', 'open'))])
    ], totals: {}, open: 3 }] };
}

// A page on made-up data, with a server that does what HQ's does for these few changes.
function page(screen, extra) {
  const posts = [], gets = [];
  let now = lists(), before = null;
  const server = {
    get: async (p) => { gets.push(p); await wait(5); return p === 'api/lists' ? now : { lists: [], blocks: [] }; },
    post: async (p, b) => {
      posts.push(b);
      await wait(5);
      if (b.do === 'undo') { if (!before) throw Object.assign(new Error('Nothing to undo.'), { status: 400 }); now = before; before = null; return Object.assign({}, now, { said: 'Undone.', undo: false }); }
      before = now;
      now = lists(Object.assign({}, ...JSON.parse(JSON.stringify(now)).lists.flatMap((l) => l.items.flatMap((x) => [x, ...x.sub])).map((x) => ({ [x.id]: x.state })), { [b.item]: b.do === 'done' ? 'done' : 'open' }));
      return Object.assign({}, now, { said: b.item + ': ' + (b.do === 'done' ? 'ticked off.' : 'open again.'), undo: true });
    }
  };
  const c = new Component({ design: 'desk', device: 'phone' });
  c.api = c.trackPosts(server);
  c.setData('lists', now);
  c.setState(Object.assign({ screen, listTab: 'groceries' }, extra || {}));
  return { c, posts, gets, server: { set: (d) => { now = d; }, get now() { return now; } } };
}
const state = (c, id) => {
  for (const l of c.state.data.lists.lists) for (const x of l.items) { if (x.id === id) return x.state; for (const s of x.sub) if (s.id === id) return s.state; }
  return null;
};
const ev = { stopPropagation() {}, preventDefault() {} };

// 1. tick, toast, Undo
async function tickAndUndo(what, find, list, id, words) {
  const { c, posts } = page(list === 'item' ? 'bucketItem' : 'lists', list === 'item' ? { bucketList: 'groceries', bucketPath: ['G5'], bucketId: 'G5', lClosed: true } : { listTab: list });
  find(c.renderVals())(ev);
  await wait(30);
  let v = c.renderVals();
  ok(state(c, id) === 'done' && v.toastUndo && v.toast.includes(words), `${what}: ticked, and the toast says where it went with its Undo: "${v.toast}"`);
  v.undo();
  await wait(30);
  v = c.renderVals();
  ok(JSON.stringify(posts[posts.length - 1]) === '{"do":"undo"}' && state(c, id) === 'open' && v.toast === 'Undone.', `${what}: the toast's Undo sends the undo, and it's open again`);
}
await tickAndUndo('a half-ticked recipe, from its circle', (v) => v.groceries.find((g) => g.name === 'Pancakes').toggle, 'groceries', 'G2', 'It’s under Ticked off now.');
await tickAndUndo('a plain grocery, from a tap on its row', (v) => v.groceries.find((g) => g.name === 'Milk').tap, 'groceries', 'G1', 'It’s under Ticked off now.');
await tickAndUndo('an ingredient, on its recipe', (v) => () => v.subs.find((s) => s.name === 'tomatoes').toggle(), 'item', 'G6', 'It’s under Ticked off now.');
await tickAndUndo('a bucketlist item', (v) => v.bucket[0].toggle, 'bucket', 'B1', 'It’s under Done or let go now.');
await tickAndUndo('a wishlist item', (v) => v.wish[0].toggle, 'wish', 'W1', 'It’s under Done or let go now.');

// 2. a grocery with things under it opens on a tap; only its circle ticks it
{
  const { c, posts } = page('lists');
  let v = c.renderVals();
  const pan = v.groceries.find((g) => g.name === 'Pancakes'), salad = v.groceries.find((g) => g.name === 'Salad');
  pan.tap(ev);
  await wait(20);
  ok(c.state.screen === 'bucketItem' && c.state.bucketId === 'G2' && !posts.length, 'a half-ticked recipe opens on a tap on its row, nothing is ticked');
  c.setState({ screen: 'lists', stack: [] });
  salad.tap(ev);
  ok(c.state.screen === 'bucketItem' && c.state.bucketId === 'G5', 'a recipe still waiting opens on a tap too');
  c.setState({ screen: 'lists', stack: [] });
  v = c.renderVals();
  v.groceries.find((g) => g.name === 'Pancakes').key({ key: 'Enter', target: 1, currentTarget: 1, preventDefault() {} });
  ok(c.state.bucketId === 'G2' && !posts.length, 'and with Enter on the keyboard');
  ok(salad.off === true && pan.off === false, 'its circle waits while something under it is open, and ticks once all are');
}

// 3. the live look
{
  const { c, gets, server } = page('lists');
  ok(c.liveTick(false).includes('lists') && c.liveTick(false).length === 0, 'the lists screen reads the lists again, one read at a time');
  await wait(20);
  const was = c.state.data.lists;
  ok(gets.includes('api/lists') && c.state.data.lists === was, 'an answer with nothing new changes nothing (no render)');
  const fresh = lists(); fresh.lists[2].items.push(it('G9', 'Rice', 'open'));
  server.set(fresh);
  c.liveTick(false);
  await wait(20);
  ok(c.renderVals().groceries.some((g) => g.name === 'Rice'), 'something added elsewhere shows by itself');

  // a change sent while a read is on its way: the read's (older) answer is dropped
  const slow = lists(); slow.lists[2].items.push(it('G10', 'Old', 'open'));
  server.set(slow);
  c.liveTick(false);
  c.api.post('api/lists', { do: 'done', item: 'G1' }, 'lists');
  await wait(30);
  ok(!c.renderVals().groceries.some((g) => g.name === 'Old'), 'a read that crossed a change on its way doesn’t put old data back');

  c._postEnd = 0;
  c._posts = 1;
  ok(c.liveTick(false).length === 0, 'nothing is read while a change is on its way');
  c._posts = 0;
  c.setState({ sheet: 'plan' });
  ok(c.liveTick(false).length === 0, 'nor while a sheet is open');
  c.setState({ sheet: null, screen: 'home' });
  ok(c.liveTick(false).length === 0 && c.liveTick(true).includes('lists') && c.liveTick(true).length === 0, 'home and the spaces read every few looks, not every one');
  await wait(20);
  c.setState({ screen: 'pastCalls' });
  ok(c.liveTick(false).includes('texts'), 'past calls are read again through their own opening');
  c.demoMode = true;
  ok(c.liveTick(true).length === 0, 'never in demo mode');
}

console.log(bad ? `\n${bad} failed.` : '\nAll passed.');
process.exit(bad ? 1 : 0);
