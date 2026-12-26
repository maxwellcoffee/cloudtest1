// What the rooms share: words and sounds, movements in game time, where people look and walk.
import { wrap, soft, damp } from '../num.js';
export * from '../num.js';
const { sin, cos, PI, min, max, abs, exp, hypot, atan2, floor, random } = Math;
export const pick = L => L[floor(random() * L.length)], last = new Map(), fresh = L => { let i; do i = floor(random() * L.length); while (L.length > 1 && i === last.get(L)); last.set(L, i); return L[i]; };   // fresh: never the same twice in a row
// a round spot that fades out: [[0 .. 1 from the middle, how much is left], ...]
export function spot(THREE, stops) { const c = document.createElement('canvas'); c.width = c.height = 64; const x = c.getContext('2d'), g = x.createRadialGradient(32, 32, 0, 32, 32, 32); for (const [k, a] of stops) g.addColorStop(k, `rgba(255,255,255,${a})`); x.fillStyle = g; x.fillRect(0, 0, 64, 64); return new THREE.CanvasTexture(c); }

export function kit(G, part, room) {
  const at = (x, y, z) => G.house.at(x, y, z), jobs = new Set(), step = dt => { for (const j of [...jobs]) j(dt); };   // step: the room calls it once a frame, seen or not, so everything ends
  const say = (t, w) => G.ui.say(t, w ? { who: w.name } : {}), did = (k, c = null) => G.emit('did', room + ':' + k, c), snd = (name, p, gain = 1, more) => G.audio?.play?.(name, { at: p, gain, ...more });
  const act = (w, name, o) => { G.moves.act(w, name, o).catch(() => {}); };   // the pose is only a bonus: nobody waits for it
  const run = (secs, f) => new Promise(done => { let t = 0; const j = dt => { t += dt; f(min(1, t / secs), t, dt); if (t >= secs) { jobs.delete(j); done(); } }; jobs.add(j); }), glide = (secs, f) => run(secs, k => f(soft(k), k));
  const cap = (p, s) => Promise.race([Promise.resolve(p).catch(() => {}), G.wait(s)]);   // nothing takes longer than s
  // the player's own eyes; pitch: down is positive
  const turn = (yaw, pitch = 0, secs = .5) => { const y = G.c.yaw, p = G.c.pitch, d = wrap(yaw - y); return glide(secs, k => { G.c.yaw = y + d * k; G.c.pitch = p + (pitch - p) * k; }); };
  const look = (q, secs = .6) => { const c = G.cam.position, dx = q.x - c.x, dz = q.z - c.z; return turn(atan2(dx, dz), -atan2(q.y - c.y, hypot(dx, dz)), secs); };
  // walks there; whoever is still more than 'near' away after 'most' seconds is slid the rest of the way
  const slide = (w, p, secs, yaw = w.yaw) => { const a = w.pos.x, b = w.pos.z, y = w.yaw, d = wrap(yaw - y); return glide(secs, k => { w.pos.x = a + (p.x - a) * k; w.pos.z = b + (p.z - b) * k; w.yaw = y + d * k; }); };
  const walk = async (w, x, z, yaw, most = 4, near = .3, secs = () => .8) => { const p = at(x, 0, z); await cap(G.moves.walkTo(w, p.x, p.z, yaw), most); const d = hypot(w.pos.x - p.x, w.pos.z - p.z); if (d > near) await slide(w, p, secs(d), yaw); };
  const both = f => async it => { const me = G.me, o = G.other; o.stay = true; try { await f(me, o, it); } finally { o.stay = false; } };   // the partner does not trail after you meanwhile

  // Their own eyes: while someone sits, lies or bends, the view rides on the eyes instead of standing where the feet are. lens.on(dt): is that still wanted? tilt: the eyes sit a little before the neck, also up and down
  function ride({ on, rise = .5, tilt = false }) {
    const V = () => new G.THREE.Vector3(), E = V(), p = V(), f = V(), e = new G.THREE.Euler(0, 0, 0, 'YXZ'), known = new Map(), lens = { roll: 0, down: 0, eye, drive }; let k = 0, dn = 0;
    function eye(w, out) { let L = known.get(w); if (!L) { L = []; w.man.traverse(o => { if (o.isBone && /^eye/i.test(o.name)) L.push(o); }); known.set(w, L); } if (!L.length) return false; out.set(0, 0, 0); for (const b of L) out.add(b.getWorldPosition(p)); out.multiplyScalar(1 / L.length); return true; }
    function drive(dt) { const c = G.c, C = G.cam, me = G.me, end = () => { k = dn = 0; if (G.driveCam === drive) G.driveCam = null; }; if (G.mode === 'fight' || G.view.first < .99) { on(0, true); return end(); }
      const go = on(dt); k = go ? min(1, k + dt / rise) : max(0, k - dt / .5); c.y2 = wrap(c.y2 + wrap(c.yaw - c.y2) * (1 - exp(-26 * dt))); c.p2 = damp(c.p2, c.pitch, 26, dt); if (abs(me.man.position.y - c.ey) > 1) c.ey = me.man.position.y; c.ey = damp(c.ey, me.man.position.y, 12, dt);
      const nod = max(0, sin(c.p2)); f.set(me.pos.x + sin(me.yaw) * (.07 + .17 * nod), c.ey + me.eye + (me.eyeDrop ?? 0) - .03 * nod, me.pos.z + cos(me.yaw) * (.07 + .17 * nod));   // where game.js would stand
      if (eye(me, E)) { const h = tilt ? cos(c.p2) * .05 : .05; E.x += sin(c.y2) * h; E.z += cos(c.y2) * h; if (tilt) E.y -= sin(c.p2) * .05; f.lerp(E, soft(k)); }
      C.position.copy(f); C.quaternion.setFromEuler(e.set(-c.p2 - (dn = damp(dn, go ? lens.down : 0, 4, dt)), c.y2 + PI, lens.roll)); const wide = C.aspect < .8; C.fov = damp(C.fov, (wide ? 74 : 62) - (G.view.near ?? 0) * (wide ? 32 : 28), 6, dt); C.updateProjectionMatrix(); if (!go && k <= 0) end(); }
    return lens;
  }
  return { at, jobs, step, say, did, snd, act, run, glide, cap, turn, look, slide, walk, both, ride, node: k => part.node(k) };
}
