// The arrow that takes him back to the newest message (3 December 2026), as the chat apps have it: bottom right of the
// messages, in a chat with an agent, in a call's chat and in a past call. It shows only while he's scrolled up from the
// newest message; one tap scrolls smoothly all the way down. No count on it.
//
// The page redraws by morphing its own nodes, so the button isn't put inside a template: it sits on the page itself,
// placed over the bottom right corner of the box it belongs to, and follows that box as it moves, hides or goes away.

export const NEAR = 80;   // as close to the end as counts as "at the newest message" (texts.js END_NEAR)
export const SIZE = 38;   // the button, in px
export const INSET = 14;  // from the box's right and bottom edge

// Whether a box is far enough from its end to offer the way back. m: { scrollHeight, scrollTop, clientHeight }.
export const away = (m) => m.scrollHeight - m.scrollTop - m.clientHeight >= NEAR;

// Where the button goes for a box at this place on the screen (r: its rect). Null when the box is too small to carry it.
export function place(r) {
  if (!r || r.width < SIZE + 2 * INSET || r.height < SIZE + 2 * INSET + 40) return null;
  return { left: Math.round(r.right - INSET - SIZE), top: Math.round(r.bottom - INSET - SIZE) };
}

const boxes = new Map(); // box -> its button
let timer = null;

const ARROW = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" '
  + 'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6 9l6 6 6-6"/></svg>';

function make(box) {
  const b = document.createElement('button');
  b.type = 'button';
  b.setAttribute('data-hq-scrolldown', '1');
  b.setAttribute('aria-label', 'Go to the newest message');
  b.title = 'Go to the newest message';
  b.innerHTML = ARROW;
  b.style.cssText = `position: fixed; display: none; width: ${SIZE}px; height: ${SIZE}px; padding: 0; border-radius: 50%; `
    + 'align-items: center; justify-content: center; cursor: pointer; z-index: 40; -webkit-tap-highlight-color: transparent; '
    + 'background: var(--hq-card); color: var(--hq-ink-2); border: 1px solid var(--hq-hair); '
    + 'box-shadow: 0 2px 10px rgba(0,0,0,.16);';
  b.addEventListener('click', () => {
    box._hqEnd = true; // what comes in while it scrolls down is followed again
    try { box.scrollTo({ top: box.scrollHeight, behavior: 'smooth' }); } catch (e) { box.scrollTop = box.scrollHeight; }
  });
  document.body.appendChild(b);
  return b;
}

// Is the box's corner really what he sees there, or is something lying over it (a sheet, a menu, another screen)?
function inSight(box, x, y) {
  if (!document.elementsFromPoint) return true;
  for (const el of document.elementsFromPoint(x, y)) {
    if (el.hasAttribute && el.hasAttribute('data-hq-scrolldown')) continue;
    if (el !== box && !box.contains(el)) return false;
    // a text box that stays put inside the box of messages (sticky) lies over them just the same
    for (let p = el; p && p !== box; p = p.parentElement) {
      const pos = getComputedStyle(p).position;
      if (pos === 'sticky' || pos === 'fixed') return false;
    }
    return true;
  }
  return false;
}

// The corner of the messages he can really see: a text box often lies over the bottom of the box of messages, so the
// button moves up until nothing but the messages is under it and just below it. Null when there's no such place.
function spot(box, full) {
  // only the part of the box that's on the screen counts (a narrow window can cut its right or bottom edge off)
  const w = typeof window !== 'undefined' ? window : {};
  const r = { left: Math.max(full.left, 0), top: Math.max(full.top, 0), right: Math.min(full.right, w.innerWidth || full.right),
    bottom: Math.min(full.bottom, w.innerHeight || full.bottom) };
  r.width = r.right - r.left; r.height = r.bottom - r.top;
  const base = place(r);
  if (!base || !document.elementsFromPoint) return base;
  const xs = [base.left + 2, base.left + SIZE - 2];
  const free = (x, y) => y >= r.bottom - 1 || inSight(box, x, y);
  for (let top = base.top; top > r.top + 40; top -= 6) {
    const ys = [top + 2, top + SIZE / 2, top + SIZE + INSET - 3];
    if (xs.every((x) => ys.every((y) => free(x, y)))) return { left: base.left, top };
  }
  return null;
}

export function sync() {
  for (const [box, b] of boxes) {
    if (!box.isConnected) { b.remove(); boxes.delete(box); continue; }
    const at = box.offsetParent !== null && away(box) ? spot(box, box.getBoundingClientRect()) : null;
    if (!at) { b.style.display = 'none'; continue; }
    b.style.left = at.left + 'px';
    b.style.top = at.top + 'px';
    b.style.display = 'flex';
  }
  if (!boxes.size && timer) { clearInterval(timer); timer = null; }
}

// A box of messages gets its button (once); called wherever a chat is scrolled to its end.
export function watch(box) {
  if (typeof document === 'undefined' || !box || boxes.has(box)) return;
  boxes.set(box, make(box));
  box.addEventListener('scroll', sync, { passive: true });
  if (!timer) {
    timer = setInterval(sync, 300); // the box moves with the page (a keyboard, a sheet, another design): the button follows
    if (typeof window !== 'undefined') window.addEventListener('resize', sync);
  }
  sync();
}
