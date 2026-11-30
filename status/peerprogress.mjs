// What she's thinking while her answer runs, asked of the main when this HQ is the backup (30 November 2026).
// On the backup a text's answer is handed to the main (app/direct_line.py reply, role.hand "reply-bg"), so the running
// reply's progress file is in the MAIN's scratch/progress/, and the backup's page saw nothing until the answer came.
// Now the backup's status server asks the main's for that line's progress only (GET /progress.json?line=…&own=1: the
// main never asks back), with a short timeout, kept a moment so two looks in the same second ask once. A lone HQ (no
// role.json, or no peer) never asks. The main's clock comes with it (now), so the page counts from the main's times.
import { readFile } from 'node:fs/promises';
import { request as httpRequest } from 'node:http';
import { request as httpsRequest } from 'node:https';
import { join } from 'node:path';

export const KEEP_MS = Number(process.env.HQ_PEER_PROGRESS_CACHE ?? 800);
export const TIMEOUT_MS = 1500;

// This HQ's pairing, read as routine/role.py's acting() reads it: role-state.json's "acting" when the routine decided,
// else backup when another HQ is the chosen main. null when this HQ isn't the backup of a pair.
export async function backupOf(dir) {
  let c = null, s = {};
  try { c = JSON.parse(await readFile(join(dir, 'role.json'), 'utf8')); } catch { return null; }
  if (!c || !c.peer) return null;
  try { s = JSON.parse(await readFile(join(dir, 'role-state.json'), 'utf8')) || {}; } catch {}
  const acting = s.acting === 'main' || s.acting === 'backup' ? s.acting : (c.main && c.name && c.main !== c.name ? 'backup' : 'main');
  return acting === 'backup' ? c : null;
}

// One GET to the main's status server: {progress, now} or null (no answer within TIMEOUT_MS, or anything odd).
export function askPeer(c, line) {
  return new Promise((resolve) => {
    let url;
    try { url = new URL(`${String(c.peer).replace(/\/+$/, '')}/progress.json?line=${line === 'team' ? 'team' : 'direct'}&own=1`); } catch { resolve(null); return; }
    const secure = url.protocol === 'https:';
    const opts = { method: 'GET', timeout: TIMEOUT_MS, headers: { accept: 'application/json' } };
    if (secure && process.env.HQ_ROLE_INSECURE) opts.rejectUnauthorized = false;
    if (c.peer_ip) opts.lookup = (host, o, cb) => (o?.all ? cb(null, [{ address: c.peer_ip, family: c.peer_ip.includes(':') ? 6 : 4 }]) : cb(null, c.peer_ip, c.peer_ip.includes(':') ? 6 : 4));
    const req = (secure ? httpsRequest : httpRequest)(url, opts, (r) => {
      let b = '';
      r.on('data', (d) => { b += d; if (b.length > 100000) req.destroy(); });
      r.on('end', () => {
        try {
          const d = r.statusCode === 200 ? JSON.parse(b) : null;
          resolve(d && typeof d === 'object' && typeof d.now === 'number' ? { progress: d.progress && typeof d.progress === 'object' ? d.progress : null, now: d.now } : null);
        } catch { resolve(null); }
      });
      r.on('error', () => resolve(null));
    });
    req.on('timeout', () => req.destroy());
    req.on('error', () => resolve(null));
    req.end();
  });
}

// The main's progress for this line, kept KEEP_MS; its clock moved on by the time it was kept. null on a lone HQ, the
// main itself, or when the main can't be reached.
const kept = {};
export async function peerProgress(dir, line, ask = askPeer) {
  const c = await backupOf(dir);
  if (!c) return null;
  const k = line === 'team' ? 'team' : 'direct';
  const was = kept[k];
  if (!was || Date.now() - was.at >= KEEP_MS) kept[k] = { at: Date.now(), busy: ask(c, k) };
  const slot = kept[k];
  const got = await slot.busy;
  if (!got) return null;
  return { progress: got.progress, now: got.now + (Date.now() - slot.at) / 1000 };
}
