// Gamepad, keyboard + mouse and touch, merged into one state: move (stick space, y forward), look (radians this frame), run
export function createInput(el) {
  const keys = new Set(), look = { x: 0, y: 0 }, touches = new Map(); let drag = false, stick = null, lastLook = -9, skip = 0; document.addEventListener('pointerlockchange', () => { skip = 2; });   // the first deltas after locking can be a jump
  const typing = e => ({ KeyW: 1, KeyA: 1, KeyS: 1, KeyD: 1, ArrowUp: 1, ArrowDown: 1, ArrowLeft: 1, ArrowRight: 1, ShiftLeft: 1, ShiftRight: 1, Space: 1 })[e.code];
  addEventListener('keydown', e => { if (typing(e) && !e.metaKey && !e.ctrlKey) { keys.add(e.code); e.preventDefault(); } });
  addEventListener('keyup', e => keys.delete(e.code));
  addEventListener('blur', () => { keys.clear(); drag = false; });
  const cap = v => Math.max(-160, Math.min(160, v || 0)), turn = (dx, dy, k) => { look.x -= dx * k; look.y += dy * k; lastLook = performance.now() / 1000; };
  el.addEventListener('pointerdown', e => {
    el.focus();
    if (e.pointerType === 'mouse') { drag = true; try { const p = el.requestPointerLock?.(); p?.catch?.(() => {}); } catch {} }
    else {
      const left = e.clientX < innerWidth / 2 && !stick; touches.set(e.pointerId, { x: e.clientX, y: e.clientY, left });
      if (left) stick = { id: e.pointerId, ox: e.clientX, oy: e.clientY, x: 0, y: 0 };
    }
    try { el.setPointerCapture(e.pointerId); } catch {}
  });
  el.addEventListener('pointermove', e => {
    if (e.pointerType === 'mouse') { if (drag || document.pointerLockElement === el) { if (skip > 0) skip--; else turn(cap(e.movementX), cap(e.movementY), .0026); }; return; }
    const t = touches.get(e.pointerId); if (!t) return;
    if (t.left) { const R = 64; stick.x = (e.clientX - stick.ox) / R; stick.y = -(e.clientY - stick.oy) / R; }
    else turn(e.clientX - t.x, e.clientY - t.y, .0055);
    t.x = e.clientX; t.y = e.clientY;
  });
  const up = e => { drag = false; if (stick?.id === e.pointerId) stick = null; touches.delete(e.pointerId); };
  el.addEventListener('pointerup', up); el.addEventListener('pointercancel', up); el.addEventListener('contextmenu', e => e.preventDefault());
  const dead = (x, y, d = .16) => { const m = Math.hypot(x, y); if (m < d) return [0, 0]; const k = Math.min(1, (m - d) / (1 - d - .04)) / m; return [x * k, y * k]; };
  return {
    read(dt) {
      const k = (...c) => c.some(q => keys.has(q)) ? 1 : 0;
      let x = k('KeyD', 'ArrowRight') - k('KeyA', 'ArrowLeft'), y = k('KeyW', 'ArrowUp') - k('KeyS', 'ArrowDown'), run = !!k('ShiftLeft', 'ShiftRight', 'Space');
      if (stick) { [x, y] = dead(stick.x, stick.y, .1); if (Math.hypot(stick.x, stick.y) > 1.7) run = true; }
      let pads = []; try { pads = navigator.getGamepads?.() ?? []; } catch {}
      for (const p of pads) {
        if (!p?.connected) continue;
        const [mx, my] = dead(p.axes[0] ?? 0, -(p.axes[1] ?? 0)), [lx, ly] = dead(p.axes[2] ?? 0, p.axes[3] ?? 0), b = i => p.buttons[i]?.pressed;
        const dx = (b(15) ? 1 : 0) - (b(14) ? 1 : 0), dy = (b(12) ? 1 : 0) - (b(13) ? 1 : 0);
        if (mx || my || dx || dy) { x = mx || dx; y = my || dy; }
        if (lx || ly) turn(lx * Math.abs(lx), ly * Math.abs(ly) * .7, 2.7 * dt);
        if (b(0) || b(1) || b(5) || b(10) || (p.buttons[7]?.value ?? 0) > .3) run = true;
      }
      const m = Math.hypot(x, y); if (m > 1) { x /= m; y /= m; }
      const o = { x, y, run, lookX: look.x, lookY: look.y, idleLook: performance.now() / 1000 - lastLook }; look.x = look.y = 0; return o;
    }
  };
}
