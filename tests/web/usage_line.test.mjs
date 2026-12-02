// The moving line on the usage bars: node tests/web/usage_line.test.mjs
// 0 right after a reset, 100 at the next one, about 0.3% a minute on the 5-hour bar and about 14% a day on a weekly
// one; a weekly reset that has passed rolls on by whole weeks; a 5-hour one that has passed gives no line.
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..');
const { linePassed } = await import(path.join(ROOT, 'web', 'logic', 'mp.js'));

let bad = 0;
const ok = (c, what) => { console.log((c ? 'ok   ' : 'FAIL ') + what); if (!c) bad++; };
const H = 3600e3, D = 24 * H;
const reset = Date.UTC(2030, 0, 8, 12, 0, 0);
const iso = new Date(reset).toISOString();

ok(linePassed(iso, 'five', reset - 5 * H) === 0, 'the 5-hour line starts at 0 right after a reset');
ok(linePassed(iso, 'five', reset - 5 * H + 60e3) === 0.3, 'a minute later it stands at 0.3%');
ok(linePassed(iso, 'five', reset - 2.5 * H) === 50, 'halfway the 5 hours it stands at 50%');
ok(linePassed(iso, 'five', reset - 30e3) === 99.7, 'in the last minute it is nearly at the end');
ok(linePassed(iso, 'five', reset + 60e3) === null, 'a 5-hour reset that has passed gives no line');
ok(linePassed(iso, 'week', reset - 7 * D) === 0, 'a weekly line starts at 0 right after a reset');
ok(linePassed(iso, 'week', reset - 6 * D) === 14.3, 'a day later it stands at 14.3%');
ok(linePassed(iso, 'week', reset - 3.5 * D) === 50, 'halfway the week it stands at 50%');
ok(linePassed(iso, 'week', reset + D) === 14.3, 'a weekly reset that has passed rolls on: a day into the next week, 14.3%');
ok(linePassed(iso, 'week', reset + 15 * D) === 14.3, 'also weeks later (an old reading): a day into that week');
ok(linePassed(iso, 'week', reset) === 0, 'at the reset itself the new week starts at 0');
ok(linePassed('', 'week', reset) === null && linePassed(iso, 'other', reset) === null, 'no reset time, or no known window: no line');

console.log(bad ? `\n${bad} failed.` : '\nAll passed.');
process.exit(bad ? 1 : 0);
