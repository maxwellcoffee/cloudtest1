// Gamepad, keyboard + mouse and touch, merged into one state each frame:
//   x, y        move (stick space, y forward)        run       bool
//   lookX,lookY look, radians this frame             idleLook  seconds since the last look
//   press       Set of actions pressed this frame:   act  view  swap  up  down  left  right  ok  back  c1  c2  c3  a  b  x  y  lb  rb
//   taps        [{ x, y }] quick taps or clicks this frame, normalised -1..1 (the centre while the mouse is captured)
//               (two fingers tapped together change the view)
//               a flick (one finger, quick, gone while still moving) or a quick two-finger scroll on a trackpad: shut (down); with the eyes shut also open (up), next, prev (left, right).
//               mind (X, right stick pressed) closes and opens the eyes. mind.js says when a flick counts: input.flick = 'walk' (eyes open: only down) | 'mind' (eyes shut) | null (everything as if there were none);
//               input.flicked is when the finger of the last flick came down (performance.now), so that the look it caused can be taken back; input.swipe(element) listens there for flicks too
//   device      'pad' | 'keys' | 'touch', whichever was used last
const HOLD = { KeyW: 1, KeyA: 1, KeyS: 1, KeyD: 1, ArrowUp: 1, ArrowDown: 1, ArrowLeft: 1, ArrowRight: 1, ShiftLeft: 1, ShiftRight: 1, Space: 1 };
const PRESS = { KeyE: ['act', 'ok'], KeyF: ['act'], Enter: ['act', 'ok'], Space: ['ok', 'a'], KeyV: ['view'], KeyC: ['swap'], Tab: ['swap'], Digit1: ['c1'], Digit2: ['c2'], Digit3: ['c3'], KeyW: ['up'], ArrowUp: ['up'], KeyS: ['down'], ArrowDown: ['down'],
  KeyA: ['left'], ArrowLeft: ['left'], KeyD: ['right'], ArrowRight: ['right'], Backspace: ['back'], Escape: ['back'], KeyQ: ['lb'], KeyR: ['rb'], KeyJ: ['x'], KeyK: ['y'], KeyL: ['b'], KeyX: ['mind'] };
const PAD = { 0: ['a', 'ok', 'act'], 1: ['b', 'back'], 2: ['x', 'act'], 3: ['y', 'view'], 4: ['lb', 'swap'], 5: ['rb'], 11: ['mind'], 12: ['up'], 13: ['down'], 14: ['left'], 15: ['right'] };

// whoever writes in a field, or is on a button of the page behind the closed eyes, keeps those keys
const own = e => { const t = e.target; return !!t?.closest && (!!t.closest('input,textarea,[contenteditable]') || !!t.closest('[data-own]') && (e.code === 'Tab' || /^(Enter|Space)$/.test(e.code) && !!t.closest('button'))); };
// Was that a flick? What tells it from a thumb that looks around or walks: short, far, straight, and the finger leaves the glass while it is still quick (whoever aims slows down first)
const FLICK = { walk: { ms: 270, far: h => Math.min(90, Math.max(60, .14 * h)), end: .8, pace: .3, lean: 2 }, mind: { ms: 520, far: h => Math.min(56, Math.max(40, .09 * h)), end: .15, pace: .1, lean: 1.2 } };
const trace = (t, e) => { let L = []; try { L = e.getCoalescedEvents?.() ?? L; } catch { } for (const q of L.length ? L : [e]) t.path.push([q.timeStamp, q.clientX, q.clientY]); if (t.path.length > 90) t.path.splice(1, 40); };   // a slow picture hands over several steps of the finger at once
const flickOf = (t, x, y, now, how) => {
  const F = FLICK[how], dx = x - t.x0, dy = y - t.y0, d = Math.hypot(dx, dy), age = now - t.t0; if (!F || age > F.ms || d < F.far(innerHeight)) return null; const P = t.path, z = P[P.length - 1]; let k = P.length - 1; while (k > 0 && z[0] - P[k][0] < 33) k--; const p = P[k], v = Math.hypot(z[1] - p[1], z[2] - p[2]) / Math.max(12, z[0] - p[0]);   // how quick it still was at the end, against its whole way
  let l = 0; for (let i = 1; i < t.path.length; i++) l += Math.hypot(t.path[i][1] - t.path[i - 1][1], t.path[i][2] - t.path[i - 1][2]); if (now - z[0] > 60 || d / age < F.pace || v < F.end * d / age || l > 1.35 * d) return null;
  const up = Math.abs(dy) > F.lean * Math.abs(dx), side = Math.abs(dx) > F.lean * Math.abs(dy); return up ? dy > 0 ? 'shut' : how === 'mind' ? 'open' : null : side && how === 'mind' ? dx < 0 ? 'next' : 'prev' : null;
};

export function createInput(el) {
  const keys = new Set(), look = { x: 0, y: 0 }, touches = new Map(); let press = new Set(), taps = [], drag = false, stick = null, lastLook = -9, skip = 0, device = 'keys', down = null, two = null, lockT = -1e4; const was = {}, rep = { t: 0 };
  document.addEventListener('pointerlockchange', () => { skip = 2; lockT = performance.now(); });   // the first deltas after locking can be a jump
  addEventListener('keydown', e => { if (e.metaKey || e.ctrlKey || e.altKey || own(e)) return; if (HOLD[e.code]) { keys.add(e.code); e.preventDefault(); } if (PRESS[e.code]) { if (!e.repeat) PRESS[e.code].forEach(a => press.add(a)); if (e.code === 'Tab' || e.code === 'Space') e.preventDefault(); device = 'keys'; } });
  addEventListener('keyup', e => keys.delete(e.code));
  addEventListener('blur', () => { keys.clear(); drag = false; });
  const cap = v => Math.max(-160, Math.min(160, v || 0)), turn = (dx, dy, k) => { look.x -= dx * k; look.y += dy * k; lastLook = performance.now() / 1000; };
  const ndc = (x, y) => ({ x: x / el.clientWidth * 2 - 1, y: 1 - y / el.clientHeight * 2 });
  el.addEventListener('pointerdown', e => {
    el.focus(); down = { id: e.pointerId, x: e.clientX, y: e.clientY, t: performance.now(), far: 0, locked: document.pointerLockElement === el };
    if (e.pointerType === 'mouse') { drag = true; device = 'keys'; }
    else { device = 'touch'; two = touches.size === 1 ? { t: performance.now(), far: 0 } : null; const left = e.clientX < innerWidth / 2 && !stick; for (const q of touches.values()) q.alone = false; touches.set(e.pointerId, { x: e.clientX, y: e.clientY, x0: e.clientX, y0: e.clientY, t0: e.timeStamp, path: [[e.timeStamp, e.clientX, e.clientY]], alone: !touches.size, owe: 0, left }); if (left) stick = { id: e.pointerId, ox: e.clientX, oy: e.clientY, x: 0, y: 0 }; }
    try { el.setPointerCapture(e.pointerId); } catch {}
  });
  el.addEventListener('pointermove', e => {
    if (down?.id === e.pointerId) down.far += Math.hypot(e.movementX || 0, e.movementY || 0);
    if (e.pointerType === 'mouse') {
      if (drag || document.pointerLockElement === el) { if (skip > 0) skip--; else if (performance.now() - lockT > 400 || Math.hypot(e.movementX || 0, e.movementY || 0) < 60) turn(cap(e.movementX), cap(e.movementY), .0026); }
      if (drag && down && down.far > 14 && document.pointerLockElement !== el && api.lock) try { const p = el.requestPointerLock?.(); p?.catch?.(() => {}); } catch {}
      return;
    }
    const t = touches.get(e.pointerId); if (!t) return; trace(t, e); if (two) two.far += Math.hypot(e.clientX - t.x, e.clientY - t.y);
    if (t.left) { const R = 64; stick.x = (e.clientX - stick.ox) / R; stick.y = -(e.clientY - stick.oy) / R; } else { const dy = e.clientY - t.y; if (may(t, e.timeStamp, e.clientX, e.clientY)) { t.owe += dy * .7; turn(e.clientX - t.x, dy * .3, .0055); } else { turn(e.clientX - t.x, dy + t.owe, .0055); t.owe = 0; } }   // what may still become a flick turns the view only a little; if it is none, the rest follows at once
    t.x = e.clientX; t.y = e.clientY;
  });
  const may = (t, now, x, y) => { if (api.flick !== 'walk' || !t.alone) return false; const age = now - t.t0, dy = y - t.y0; return age < FLICK.walk.ms && dy > 14 && dy > 1.6 * Math.abs(x - t.x0) && dy > .3 * age; };
  const up = e => { { const t = touches.get(e.pointerId); if (t) { const f = e.type === 'pointerup' && api.flick && t.alone && flickOf(t, e.clientX, e.clientY, e.timeStamp, api.flick); if (f) { press.add(f); api.flicked = t.t0; } else if (t.owe) turn(0, t.owe, .0055); } } if (two && touches.has(e.pointerId)) { if (e.type === 'pointerup' && performance.now() - two.t < 320 && two.far < 24) { if (touches.size === 1) { press.add('view'); two = null; } down = null; } else two = null; } if (down?.id === e.pointerId) { if (e.type === 'pointerup' && performance.now() - down.t < 320 && Math.hypot(e.clientX - down.x, e.clientY - down.y) < 14 && down.far < 26) taps.push(down.locked ? { x: 0, y: 0 } : ndc(e.clientX, e.clientY)); down = null; } drag = false; if (stick?.id === e.pointerId) stick = null; touches.delete(e.pointerId); };
  el.addEventListener('pointerup', up); el.addEventListener('pointercancel', up); el.addEventListener('contextmenu', e => e.preventDefault());
  // A phone does not always tell when a finger has left (text selection, a system gesture, a call). A walking thumb that never ends would turn every later touch into looking:
  // so with each touch the fingers known here are held against those really on the glass, and what is not there any more is let go, for the fight as well
  const letGo = on => {
    const lost = new Map(touches); for (const f of on) { let k = null, d = 60; for (const [id, t] of lost) { const q = Math.hypot(f.clientX - t.x, f.clientY - t.y); if (q <= d) { d = q; k = id; } } lost.delete(k); }   // each real finger stands for one, the nearest, at a tie the newest
    const thumb = !!stick; for (const id of lost.keys()) el.dispatchEvent(new PointerEvent('pointercancel', { pointerId: id, pointerType: 'touch' }));
    if (thumb && !stick) for (const [id, t] of touches) if (!stick && t.x0 < innerWidth / 2) { t.left = true; stick = { id, ox: t.x, oy: t.y, x: 0, y: 0 }; }   // the thumb that has just come down takes over the walking
  };
  for (const n of ['touchstart', 'touchend', 'touchcancel']) addEventListener(n, e => letGo([...e.touches]), { capture: true, passive: true });
  addEventListener('blur', () => letGo([])); document.addEventListener('visibilitychange', () => letGo([]));
  el.addEventListener('touchstart', e => e.preventDefault(), { passive: false }); for (const n of ['gesturestart', 'selectstart', 'contextmenu', 'dragstart']) document.addEventListener(n, e => e.preventDefault());   // nothing on the page is ever selected, dragged, magnified or zoomed: the thumbs belong to the game
  const dead = (x, y, d = .16) => { const m = Math.hypot(x, y); if (m < d) return [0, 0]; const k = Math.min(1, (m - d) / (1 - d - .04)) / m; return [x * k, y * k]; };
  // two fingers on a trackpad: what comes without a pause is one swipe, its long tail included; only a clearly stronger push begins the next
  const W = { last: -1e4, t0: 0, x: 0, y: 0, done: 0, low: 0 };
  addEventListener('wheel', e => { const how = api.flick; if (!how || e.ctrlKey || e.target?.closest?.('[data-scroll]')) return; const now = e.timeStamp, notch = e.deltaMode !== 0 || Math.abs(e.deltaY) >= 50 && Math.abs(e.wheelDeltaY ?? 0) % 120 === 0 && Math.abs(e.wheelDeltaY) !== 3 * Math.abs(e.deltaY), size = Math.hypot(e.deltaX, e.deltaY);
    const gap = now - W.last; W.last = now; if (gap > 180 || W.done && now - W.done > 380 && size > Math.max(14, 3 * W.low)) { W.t0 = now; W.x = W.y = W.done = 0; } else if (now - W.t0 > 320 && !W.done) { W.t0 = now; W.x = W.y = 0; } if (W.done) { W.low = Math.min(W.low, size); return; } W.x += e.deltaX; W.y += e.deltaY;
    let f = null; if (notch) { if (how === 'mind') f = e.deltaY > 0 ? 'shut' : 'open'; } else { const x = Math.abs(W.x), y = Math.abs(W.y); if (Math.max(x, y) < (how === 'mind' ? 60 : 130)) return; f = y > 1.5 * x ? W.y < 0 ? 'shut' : how === 'mind' ? 'open' : null : x > 1.5 * y && how === 'mind' ? W.x > 0 ? 'next' : 'prev' : null; }
    if (f) { press.add(f); W.done = now; W.low = size; device = 'keys'; } }, { passive: true });
  const api = {
    flick: null, flicked: 0,
    // flicks on something that lies over the picture; a tap that ends one is none
    swipe(box) { let t = null, n = 0, at = -1e9; const end = e => { n = Math.max(0, n - 1); if (t?.id !== e.pointerId) return; const f = e.type === 'pointerup' && t.alone && api.flick && flickOf(t, e.clientX, e.clientY, e.timeStamp, api.flick); t = null; if (f) { press.add(f); at = performance.now(); } };
      box.addEventListener('pointerdown', e => { if (e.pointerType !== 'mouse') device = 'touch'; if (e.isPrimary) { n = 0; t = null; } n++; if (t) { t.alone = false; return; } if (e.target.closest?.('[data-scroll],input,textarea')) return; t = { id: e.pointerId, x0: e.clientX, y0: e.clientY, t0: e.timeStamp, path: [[e.timeStamp, e.clientX, e.clientY]], alone: n < 2 }; }, true);
      addEventListener('pointermove', e => { if (t?.id === e.pointerId) trace(t, e); }, true); addEventListener('pointerup', end, true); addEventListener('pointercancel', end, true);
      box.addEventListener('click', e => { if (performance.now() - at < 350) { e.stopPropagation(); e.preventDefault(); } }, true); },
    lock: true,   // may the mouse be captured? (off while choices are on screen)
    release() { try { document.exitPointerLock?.(); } catch {} },
    read(dt) {
      for (const t of touches.values()) if (t.owe && performance.now() - t.t0 > FLICK.walk.ms) { turn(0, t.owe, .0055); t.owe = 0; }   // a finger that rests by now meant to look
      const k = (...c) => c.some(q => keys.has(q)) ? 1 : 0;
      let x = k('KeyD', 'ArrowRight') - k('KeyA', 'ArrowLeft'), y = k('KeyW', 'ArrowUp') - k('KeyS', 'ArrowDown'), run = !!k('ShiftLeft', 'ShiftRight', 'Space');
      if (stick && !(stick.y < 0 && performance.now() - (touches.get(stick.id)?.t0 ?? 0) < FLICK.walk.ms && (q => q && may(q, performance.now(), q.x, q.y))(touches.get(stick.id)))) { [x, y] = dead(stick.x, stick.y, .1); if (Math.hypot(stick.x, stick.y) > 1.7) run = true; }
      let pads = []; try { pads = navigator.getGamepads?.() ?? []; } catch {}
      for (const p of pads) {
        if (!p?.connected) continue;
        const [mx, my] = dead(p.axes[0] ?? 0, -(p.axes[1] ?? 0)), [lx, ly] = dead(p.axes[2] ?? 0, p.axes[3] ?? 0), b = i => p.buttons[i]?.pressed;
        const dx = (b(15) ? 1 : 0) - (b(14) ? 1 : 0), dy = (b(12) ? 1 : 0) - (b(13) ? 1 : 0);
        for (const i in PAD) { const id = p.index + ':' + i, on = !!b(i); if (on && !was[id]) { PAD[i].forEach(a => press.add(a)); device = 'pad'; } was[id] = on; }
        rep.t -= dt; if (Math.abs(my) > .6) { if (rep.t <= 0) { press.add(my > 0 ? 'up' : 'down'); rep.t = .35; } } else rep.t = 0;
        if (mx || my || dx || dy) { x = mx || dx; y = my || dy; device = 'pad'; }
        if (lx || ly) { turn(lx * Math.abs(lx), ly * Math.abs(ly) * .7, 2.7 * dt); device = 'pad'; }
        if (b(1) || b(5) || b(10) || (p.buttons[7]?.value ?? 0) > .3) run = true;
      }
      const m = Math.hypot(x, y); if (m > 1) { x /= m; y /= m; }
      const o = { x, y, run, lookX: look.x, lookY: look.y, idleLook: performance.now() / 1000 - lastLook, press, taps, device }; look.x = look.y = 0; press = new Set(); taps = []; return o;
    }
  };
  return api;
}
