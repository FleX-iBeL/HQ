// The backup asks the main for a running reply's progress (status/peerprogress.mjs), run with node:
// node tests/web/peerprogress.test.mjs. A fake main on this computer stands in; no real HQ is asked.
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { createServer } from 'node:http';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..');
const pp = await import(path.join(ROOT, 'status', 'peerprogress.mjs'));
const fails = [];
const need = (ok, what) => { console.log((ok ? 'ok   ' : 'FAIL ') + what); if (!ok) fails.push(what); };

let asked = [];
const main = createServer((req, res) => {
  asked.push(req.url);
  res.writeHead(200, { 'content-type': 'application/json' }).end(JSON.stringify({ progress: { since: 1000, items: [{ k: 't', x: 'On the main' }] }, now: 1010 }));
});
await new Promise((r) => main.listen(0, '127.0.0.1', r));
const peer = `http://127.0.0.1:${main.address().port}`;
const dir = (o) => { const d = fs.mkdtempSync(path.join(os.tmpdir(), 'hq-peerprog-')); for (const [f, v] of Object.entries(o)) fs.writeFileSync(path.join(d, f), JSON.stringify(v)); return d; };

const lone = dir({});
need(await pp.peerProgress(lone, 'direct') === null && asked.length === 0, 'a lone HQ never asks anyone');
const isMain = dir({ 'role.json': { name: 'laptop', peer, main: 'laptop' } });
need(await pp.peerProgress(isMain, 'direct') === null && asked.length === 0, 'the main never asks the backup');
const actsMain = dir({ 'role.json': { name: 'laptop', peer, main: 'server' }, 'role-state.json': { acting: 'main' } });
need(await pp.peerProgress(actsMain, 'direct') === null && asked.length === 0, 'a backup that took over as main asks nobody');
const backup = dir({ 'role.json': { name: 'laptop', peer, main: 'server', peer_name: 'server' } });
const got = await pp.peerProgress(backup, 'team');
need(got && got.progress.items[0].x === 'On the main' && got.now >= 1010 && got.now < 1012, 'the backup gets the main\'s progress, in the main\'s clock');
need(asked.length === 1 && asked[0] === '/progress.json?line=team&own=1', 'it asks for that line\'s progress only, marked so the main never asks back');
await pp.peerProgress(backup, 'team');
need(asked.length === 1, 'two looks within a moment ask once');
await new Promise((r) => setTimeout(r, pp.KEEP_MS + 50));
await pp.peerProgress(backup, 'team');
need(asked.length === 2, 'a moment later it asks again');
main.close();
const gone = dir({ 'role.json': { name: 'laptop', peer: 'http://127.0.0.1:9', main: 'server' } });
const t = Date.now();
need(await pp.peerProgress(gone, 'direct') === null && Date.now() - t < pp.TIMEOUT_MS + 500, 'a main that can\'t be reached gives nothing, quickly');
const src = fs.readFileSync(path.join(ROOT, 'status', 'server.mjs'), 'utf8');
need(src.includes("'/progress.json'") && /progressOf\(team \? TEAM_DIR : DIRECT_DIR\)/.test(src), 'the main answers with its own progress only');
need(src.includes('await lineProgress(DIRECT_DIR') && src.includes("last.from !== 'me'"), 'direct.json asks only while his text waits and it has none of its own');

console.log(fails.length ? 'FAILED: ' + fails.join('; ') : 'All passed.');
process.exit(fails.length ? 1 : 0);
