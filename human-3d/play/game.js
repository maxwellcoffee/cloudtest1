// The game loop: two people, one stick. Everything else (fights, demons, story, sound) plugs in through G, see the end of start().
import * as THREE from 'three';
import { LITE, wear } from './plain.js';
import { load as loadModel, hand } from './load.js';
import { eight } from './squeeze.js';
import { createWorld, height, SUN } from './world.js';
import { Walker } from './character.js';
import { createInput } from './input.js';
import { createUI } from './ui.js';
import { createInteract } from './interact.js';
import { createHouse, PARTS } from './house.js';
import { coarser, thinner } from './plants.js';
import { ROAD, running } from './lite.js';
import { damp, wrap } from './num.js';
const { sin, cos, PI, min, max, exp, abs, hypot } = Math, $ = id => document.getElementById(id);
const canvas = $('view'), still = matchMedia('(prefers-reduced-motion: reduce)').matches, TEST = location.hash.startsWith('#test'), fail = t => { if (dark) return; $('say').textContent = t; $('bar').parentElement?.remove(); const b = Object.assign(document.createElement('button'), { type: 'button', textContent: 'Try again', onclick: () => location.reload() }); $('load').append(b); b.focus(); };
const PLUGINS = ['moves', 'arms', 'audio', 'demons', 'fight', 'story', 'dog'];   // ./<name>.js, default export (G) => void | Promise. The sound listens in on moves and arms, so it follows them

const nap = ms => new Promise(r => setTimeout(r, ms)), KEEP = 'two-in-the-desert', kept = () => { try { return JSON.parse(localStorage.getItem(KEEP)) ?? undefined; } catch { return undefined; } }, forget = () => { try { localStorage.removeItem(KEEP); } catch { } };

// Every material is compiled anew when the number of lamps in the scene changes: a long stall at a doorway. So the renderer only ever sees LAMPS slots, and each frame the brightest lamps
// that are really on lend them their light. Rooms and plug-ins use a PointLight as ever.
const LAMPS = 4, lamps = new Set(), tell = THREE.EventDispatcher.prototype.dispatchEvent; let slots = null; THREE.PointLight.prototype.dispatchEvent = function (e) { if (!this.isSlot) { if (e.type === 'added') { lamps.add(this); this.layers.mask = 0; } else if (e.type === 'removed') lamps.delete(this); } return tell.call(this, e); };
function lend(scene, eye) {
  slots ??= Array.from({ length: LAMPS }, () => { const l = new THREE.PointLight(0xffffff, 0, 6, 1.7); l.isSlot = true; scene.add(l); return l; }); const on = []; for (const l of lamps) { if (l.intensity < .004) continue; let p = l; while (p && p.visible) p = p.parent; if (p) continue; l.updateWorldMatrix(true, false); const e = l.matrixWorld.elements, d = hypot(e[12] - eye.x, e[13] - eye.y, e[14] - eye.z); l.rank = l.intensity / (1 + d * d * .15); on.push(l); }
  on.sort((a, b) => b.rank - a.rank).length = min(on.length, LAMPS); for (const q of slots) if (!on.includes(q.of)) q.of = null; for (const l of on) if (!slots.some(q => q.of === l)) slots.find(q => !q.of).of = l;
  for (const q of slots) { const l = q.of; q.intensity = l ? l.intensity : 0; if (l) { q.position.setFromMatrixPosition(l.matrixWorld); q.color.copy(l.color); q.distance = l.distance; q.decay = l.decay; } }
}

// The graphics memory was taken away: say so, let the running game put the day away, and begin again on the light road, by itself only once. It listens from the first moment on
let dark = false, onDark = () => {};
canvas.addEventListener('webglcontextlost', e => { e.preventDefault(); if (dark) return; dark = true; try { onDark(); } catch { } const veil = $('load'), again_ = /-again/.test(location.hash), go_ = () => { try { location.hash = '#lite-again'; location.reload(); } catch { } };
  veil.querySelector('.pick')?.remove(); veil.classList.remove('done'); veil.inert = false; veil.style.opacity = 1; $('say').textContent = again_ ? 'The picture was lost again. This device may be short of memory: close other tabs, then start again.' : 'The picture was lost for a moment. Starting again, a little lighter…';
  if (again_) { const b = Object.assign(document.createElement('button'), { type: 'button', textContent: 'Start again', onclick: go_ }); veil.append(b); b.focus(); } else setTimeout(go_, 1200); });
async function start(saved, fromKept = false) {
  let renderer; try { renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' }); } catch { return fail('This browser has 3D graphics turned off, so the house can’t be shown.'); }
  // a phone builds one shader at a time, each in a moment of its own: whatever asks for several (a demon, the arena, the swords) stands in this line
  if (ROAD.lite) { const all = renderer.compileAsync.bind(renderer); let line = Promise.resolve(); renderer.compileAsync = (root, eye, to) => root.isScene ? all(root, eye) : line = line.then(async () => { const L = []; root.traverse(o => { if (o.material) L.push(o); }); for (const o of L) { const P = renderer.info.programs, n = P.length; let done; try { done = all({ traverse: f => f(o), traverseVisible() { } }, eye, to); } catch { continue; } if (P.length === n) continue; await Promise.race([done, nap(3000)]); try { P[n]?.getUniforms(); } catch { } await nap(60); } }); }
  hand(renderer); eight(renderer.getContext()); renderer.toneMapping = THREE.AgXToneMapping; renderer.toneMappingExposure = 1.18; renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  const scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(46, 1, .04, 2600), world = (lend(scene, cam.position), createWorld(scene, renderer)), V3 = (x, y, z) => new THREE.Vector3(x, y, z);
  const input = createInput(canvas), ui = createUI(input), subs = {}, ups = [];
  const G = self.game = { THREE, scene, cam, renderer, world, canvas, input, ui, height, H: height, still, test: TEST, time: 0, mode: 'walk',   // 'intro' | 'walk' | 'fight' | 'busy'
    on(ev, f) { (subs[ev] ??= []).push(f); return () => { subs[ev] = subs[ev].filter(q => q !== f); }; }, emit(ev, ...a) { (subs[ev] ?? []).forEach(f => { try { f(...a); } catch (e) { console.error(ev, e); } }); },
    addUpdate(f) { ups.push(f); return () => { const i = ups.indexOf(f); if (i >= 0) ups.splice(i, 1); }; },   // switching off twice must never take somebody else's
    wait: s => new Promise(r => { let t = s; const off = G.addUpdate(dt => { if ((t -= dt) <= 0) { off(); r(); } }); }),   // game time, so it works while stepping by hand
    driveCam: null };   // (dt, input) => void takes the camera over
  G.interact = createInteract(G);

  const got = {}, want = LITE ? { him: 2.4, her: 2, shell: 1.1, living_n: 1.2, living_s: .8, rest: 6 } : { him: 21, her: 15, shell: 4, living_n: 4, living_s: 4 }, all = Object.values(want).reduce((a, b) => a + b), bar = (id, k) => { got[id] = k * want[id]; $('bar').style.width = 95 * Object.values(got).reduce((a, b) => a + b, 0) / all + '%'; };
  const LOST = 'Max, Kuan Yin and their house didn’t arrive: their 3D models can’t be fetched right now.', load = id => loadModel(`${id}.glb`, k => bar(id, k));
  const house = G.house = await createHouse(G); world.resolve = house.resolve;
  if (!TEST) for (const p of ROAD.lite ? PLUGINS.slice(0, 3) : PLUGINS) import(`./${p}.js`).catch(() => {});
  let glb; try { [glb] = await Promise.all([Promise.all([load('him'), load('her')]), ...PARTS.slice(0, 3).map(id => house.loadPart(id, k => bar(id, k)))]); } catch (e) { console.error(e); return fail(LOST); } if (house.missing.length) return fail(LOST);
  const him = new Walker(glb[0], scene, world), kn = glb[1].scene.userData.sash ?? glb[1].parser.json.scenes[0].extras?.sash ?? [.035, -.16, .98];
  const linen = new THREE.Color(.46, .265, .250), end = (dx, h) => ({ bone: 'spine04', w: .042, h, color: linen, pins: [0, 1, 2, 3].map(i => V3(kn[0] + dx + i * .009 - .013, kn[2] - .012, -kn[1] + .008 + .004 * (i % 2))) });
  const her = new Walker(glb[1], scene, world, { cloths: [end(-.012, .40), end(.016, .33)] }), pair = [him, her]; him.name = 'Max'; her.name = 'Kuan Yin'; him.eye = 1.70; her.eye = 1.52; him.id = 'him'; her.id = 'her'; for (const w of pair) for (const t of w.locks?.pictures ?? []) renderer.initTexture(t);   // handed over now, or it would wait in memory for the first sunny face

  const lead = { pos: V3(), vel: V3(), yaw: 0, m: 0, j: 0, y: 0, gap: 1 }; Object.assign(G, { him, her, hero: him, pair, lead, me: her }); Object.defineProperty(G, 'other', { get: () => G.me === him ? her : him });   // a getter inside Object.assign would be read once and freeze
  for (const w of pair) w.onStep = (l, s, v) => { const inn = house.inside(l.pos); G.emit('step', w, l, v, inn); if (inn) return; const k = min(1, .35 + v * .35); world.print(l.pos.x, l.pos.z, l.yaw + l.sg * .05, .75 + .25 * k, s === 'R', w === her ? .88 : 1); if (v > .5) world.puff(l.pos.x, l.pos.z, k * .8); };

  const nav = (() => {
    const C = .12, X0 = -12.2, Z0 = -8.2, NX = 180, NZ = 125, N = NX * NZ, HX = house.HOME.x, HZ = house.HOME.z, free = new Uint8Array(N), gap = new Uint8Array(N), dist = new Float32Array(N).fill(1e9), reach = new Float32Array(N), Q = new Int32Array(N), inQ = new Uint8Array(N), p = V3(), D8 = [[1, 0, C], [-1, 0, C], [0, 1, C], [0, -1, C], [1, 1, C * 1.414], [1, -1, C * 1.414], [-1, 1, C * 1.414], [-1, -1, C * 1.414]]; let row = 0, todo = NZ;
    const cell = (x, z) => { const i = Math.round((x - HX - X0) / C), j = Math.round((z - HZ - Z0) / C); return min(NZ - 1, max(0, j)) * NX + min(NX - 1, max(0, i)); }, wx = k => HX + X0 + (k % NX) * C, wz = k => HZ + Z0 + Math.floor(k / NX) * C;
    for (const w of house.plan.walls) { const [ax, az] = w.a, [bx, bz] = w.b, l = hypot(bx - ax, bz - az), ux = (bx - ax) / l, uz = (bz - az) / l; for (const o of w.open) if (o.kind !== 'window' && o.e - o.s < 2) for (let k = 0; k < N; k++) { const x = wx(k) - HX - ax, z = wz(k) - HZ - az, u = x * ux + z * uz; if (u > o.s && u < o.e && abs(x * uz - z * ux) < .42) gap[k] = 1; } }
    const test = k => { const x = wx(k), z = wz(k); p.set(x, 0, z); house.resolve(p, .25); let ok = abs(p.x - x) + abs(p.z - z) < .01; if (ok && !gap[k]) for (const c of world.colliders) { const u = c.x - x, v = c.z - z, r = c.r + .27; if (u < r && u > -r && u * u + v * v < r * r) { ok = false; break; } } free[k] = ok ? 1 : 0; };
    const flood = (F, k0, far, no, goal = -1) => { F.fill(1e9); if (k0 < 0) return; let h = 0, t = 1, n = 1; Q[0] = k0; F[k0] = 0; inQ[k0] = 1; while (n) { const k = Q[h]; h = (h + 1) % N; n--; inQ[k] = 0; const i = k % NX, j = (k - i) / NX, f = F[k]; if (f > far || goal >= 0 && f > max(3, F[goal] + .4)) continue; for (const [a, b, l] of D8) { const x = i + a, z = j + b; if (x < 0 || z < 0 || x >= NX || z >= NZ) continue; const q = z * NX + x; if (!free[q] || f + l >= F[q] - 1e-4 || a && b && !(free[k + a] && free[k + b * NX]) || no?.(q)) continue; F[q] = f + l; if (!inQ[q]) { inQ[q] = 1; Q[t] = q; t = (t + 1) % N; n++; } } } };
    const near = (x, z, R = 9) => { const k = cell(x, z); if (free[k]) return k; const i0 = k % NX, j0 = (k - i0) / NX, r = house.roomAt(x, z); let b = -1, bd = 1e9; for (let j = max(0, j0 - R); j <= min(NZ - 1, j0 + R); j++) for (let i = max(0, i0 - R); i <= min(NX - 1, i0 + R); i++) { const q = j * NX + i; if (!free[q]) continue; const d = hypot(i - i0, j - j0) + (house.roomAt(wx(q), wz(q)) === r ? 0 : 12); if (d < bd) { bd = d; b = q; } } return b; };
    const clear = (ax, az, bx, bz) => { const d = hypot(bx - ax, bz - az), n = Math.ceil(d / .05); let on = false; for (let i = 1; i <= n; i++) { const ok = free[cell(ax + (bx - ax) * i / n, az + (bz - az) * i / n)]; if (ok) on = true; else if (on || i * .05 > .35) return false; } return true; };
    return { free, gap, dist, reach, near, clear, wx, wz, N, look() { for (let k = 0; k < N; k++) test(k); }, stale() { todo = 0; }, tick(at) { for (let n = 0; n < (ROAD.lite ? 1 : 3) && todo < NZ; n++, todo++) for (let i = 0; i < NX; i++) test(todo * NX + i); const k = cell(at.x, at.z), i = k % NX, j = (k - i) / NX - 20 + row; row = (row + 1) % 41; if (j >= 0 && j < NZ) for (let a = max(0, i - 20); a <= min(NX - 1, i + 20); a++) test(j * NX + a); },
      spread: (k, goal) => flood(dist, k, 1e8, null, goal), around: (k, far, no) => flood(reach, k, far, no),
      // the furthest point down the slope that can be walked to in a straight line
      next(k, x, z) { let b = k; for (let n = 0; n < 22 && dist[k] > .05; n++) { const i = k % NX, j = (k - i) / NX; let m = k; for (const [a, c] of D8) { const u = i + a, v = j + c; if (u < 0 || v < 0 || u >= NX || v >= NZ) continue; const q = v * NX + u; if (dist[q] < dist[m] && !(a && c && !(free[k + a] && free[k + c * NX]))) m = q; } if (m === k) break; k = m; if (n < 2 || clear(x, z, wx(k), wz(k))) b = k; else break; } return b; } };
  })();
  G.on('part', nav.stale); nav.look();
  // any other tint and the overlay in three's Reflector washes out the picture
  const clean = () => house.group.traverse(o => { if (o.isReflector) o.material.uniforms.color.value.setRGB(.492, .5, .497); }); G.on('part', clean); clean();

  // ---- walking together. Outside they answer the stick side by side; indoors the partner follows through the doorways, and makes way
  const GAP = .92, wa = V3(), wb = V3(), mate = { t: 0, k: -1, spot: -1, spotT: 0, rest: 0, block: 0, stuck: 0, lost: 0, best: 1e9, x: 0, z: 0 }; let sideOf = 1, glance = 3, glT = 0, gl = 0, stuck = 0;
  const calm = () => { mate.k = mate.spot = -1; mate.t = mate.rest = mate.block = mate.stuck = mate.lost = 0; mate.best = 1e9; };
  const together = G.together = (x, z, yaw, side = -1) => { const o = G.other; G.me.reset(x, z, yaw); let ox = x + side * cos(yaw) * GAP * .9, oz = z - side * sin(yaw) * GAP * .9; if (house.inside(G.me.pos)) { nav.spread(nav.near(x, z)); let b = -1, bd = 1e9; for (let k = 0; k < nav.N; k++) { const q = nav.dist[k]; if (q < .7 || q > 1.9 || nav.gap[k]) continue; const d = hypot(nav.wx(k) - ox, nav.wz(k) - oz); if (d < bd) { bd = d; b = k; } } if (b >= 0 && bd > .1) { ox = nav.wx(b); oz = nav.wz(b); } }   // never on the far side of a wall
    o.reset(ox, oz, yaw); world.resolve(o.pos, .27); o.reset(o.pos.x, o.pos.z, yaw); sideOf = G.me === him ? side : -side; calm(); track(0); };
  function track() { const m = lead.pos; m.addVectors(him.pos, her.pos).multiplyScalar(.5); lead.vel.addVectors(him.vel, her.vel).multiplyScalar(.5); lead.yaw = Math.atan2(sin(him.yaw) + sin(her.yaw), cos(him.yaw) + cos(her.yaw)); lead.m = (him.m + her.m) / 2; lead.j = (him.j + her.j) / 2; lead.y = (him.man.position.y + her.man.position.y) / 2; lead.gap = hypot(her.pos.x - him.pos.x, her.pos.z - him.pos.z); }
  G.glances = true;
  function eyes(dt, yaw, pitch) { const dx = her.pos.x - him.pos.x, dz = her.pos.z - him.pos.z, d = hypot(dx, dz), at = Math.atan2(dx, dz); glance -= dt; if (glance < 0) { gl = Math.random() < .5 ? 1 : 2; if (Math.random() < .4) gl = 3; glT = 1.4 + Math.random() * 2.2; glance = glT + 2.5 + Math.random() * 6; } glT -= dt;
    const on = b => G.glances && glT > 0 && gl & b && d < 2.5 && !(G.view.first > .5 && G.me === (b === 1 ? him : her)); return { a: on(1) ? [at, .10] : [yaw, pitch], b: on(2) ? [at + PI, -.08] : [yaw, pitch] }; }
  function walkBoth(dt, wish, run, yaw) {
    const mag = hypot(wish.x, wish.z), dx = her.pos.x - him.pos.x, dz = her.pos.z - him.pos.z, d = hypot(dx, dz) || 1e-4; wa.copy(wish); wb.copy(wish);
    if (mag > .05) { const hx = wish.x / mag, hz = wish.z / mag, lat = dx * hz - dz * hx, fwd = dx * hx + dz * hz; if (abs(lat) > .30) sideOf = Math.sign(lat); const eL = sideOf * GAP - lat, eF = -fwd;
      const k = min(1, d / 6) * .5 + .32, px = (hz * eL + hx * eF) * k, pz = (-hx * eL + hz * eF) * k; wb.x += px * .75; wb.z += pz * .75; wa.x -= px * .30; wa.z -= pz * .30; }
    else if (d > 1.7) { wb.set(-dx / d, 0, -dz / d).multiplyScalar(min(1, (d - 1.2) * .7)); wa.set(0, 0, 0); } else { wa.set(0, 0, 0); wb.set(0, 0, 0); }
    if (d < .66) { const p = (.66 - d) * .5; him.pos.x -= dx / d * p; him.pos.z -= dz / d * p; her.pos.x += dx / d * p; her.pos.z += dz / d * p; }
    const e = eyes(dt, yaw, 0); him.update(dt, wa, run, ...e.a); her.update(dt, wb, run || d > 3.4, ...e.b);
    stuck = d > 9 ? stuck + dt : 0; if (stuck > 2.5) { const s = sin(lead.yaw), k = cos(lead.yaw); her.reset(him.pos.x - s * 1.6 + k * .5, him.pos.z - k * 1.6 - s * .5, him.yaw); stuck = 0; }
  }
  function walkHome(dt, wish, run, yaw) {
    const me = G.me, o = G.other, M = mate, mag = hypot(wish.x, wish.z), a = wa.copy(wish).multiplyScalar(run ? .98 : .66), b = wb.set(0, 0, 0), dx = me.pos.x - o.pos.x, dz = me.pos.z - o.pos.z, d = hypot(dx, dz);
    if (G.view.first > .5) { const low = max(0, min(1, G.c.pitch / .45)), e = wrap(yaw - me.yaw), most = 1.6 - 1.2 * low; if (mag < .05 && abs(e) > .5 - .42 * low) me.yaw = wrap(me.yaw + e * (1 - exp(-(3 + 7 * low) * dt))); if (low > .4 && abs(wrap(yaw - me.yaw)) > most) me.yaw = wrap(yaw - Math.sign(e) * most); }   // whoever looks down sees their own clothes: there the body comes along sooner
    nav.tick(me.pos); const L = nav.near(me.pos.x, me.pos.z), K = nav.near(o.pos.x, o.pos.z); M.t -= dt; if (L >= 0 && (M.t < 0 || L !== M.k && M.t < .38)) { M.k = L; M.t = .5; nav.spread(L, K); }
    if (!o.stay && !o.pin && !o.held) {
      const far = max(d * .9, K < 0 ? 1e9 : nav.dist[K]), hx = mag > .1 ? wish.x / mag : 0, hz = mag > .1 ? wish.z / mag : 0, fwd = -(dx * hx + dz * hz), lat = abs(dz * hx - dx * hz), seen = far < d * 1.25 + .3;
      M.block = mag > .1 && fwd > 0 && fwd < 1.05 && lat < .46 ? M.block + dt : 0; M.rest -= dt; M.spotT -= dt; const lingers = K >= 0 && nav.gap[K] && mag < .1 && far < 1.35 && (M.still = (M.still ?? 0) + dt) > .8; if (!lingers && (mag > .1 || !nav.gap[K])) M.still = 0;
      if (K >= 0 && (M.block > .08 || lingers) && M.spotT < (M.spot < 0 ? 0 : 1.7)) { nav.around(K, 3.2, q => hypot(nav.wx(q) - me.pos.x, nav.wz(q) - me.pos.z) < min(.5, d - .06)); let bk = -1, bs = 1e9; for (let q = 0; q < nav.N; q++) { const r = nav.reach[q]; if (r > 3.3) continue; const x = nav.wx(q) - me.pos.x, z = nav.wz(q) - me.pos.z, l = hypot(x, z), f = x * hx + z * hz, w = abs(x * hz - z * hx), s = r + (hx || hz ? f > -.4 && f < 2.6 ? 10 * max(0, .62 - w) : 0 : 0) + 3 * max(0, .75 - l) + (nav.gap[q] ? 1.6 : 0); if (s < bs) { bs = s; bk = q; } } M.spot = bk; M.spotT = 2.3; }
      const go = (x, z, v) => { b.set(x - o.pos.x, 0, z - o.pos.z); const l = b.length(); b.multiplyScalar(l > .04 ? v / l : 0); return l; };
      if (M.spot >= 0) { o.follow = false; const x = nav.wx(M.spot), z = nav.wz(M.spot), v = nav.clear(o.pos.x, o.pos.z, x, z) ? 0 : 1; let l = hypot(x - o.pos.x, z - o.pos.z); if (v) l = max(l, .2); l = go(x, z, min(.95, .3 + l)); if (l < .1 || M.spotT < 0) { b.set(0, 0, 0); M.spot = -1; M.rest = .7; } }
      else { const door = K >= 0 && nav.gap[K] && far > .85, meets = mag > .1 && seen && fwd > .3 && fwd < 2.6 && lat < .7; if (far > (door ? .85 : 1.6)) o.follow = true; if (far < (door ? .8 : 1.25) || meets || M.rest > 0) o.follow = false;
        if (o.follow) { if (K < 0) go(me.pos.x, me.pos.z, .9); else { const q = nav.next(K, o.pos.x, o.pos.z); go(nav.wx(q), nav.wz(q), min(far > 2.4 ? 1.3 : 1.05, .35 + far * .32)); } } }
      if (d < .62 && d > 1e-3) { const p = (.62 - d) * min(1, dt * 8); o.pos.x -= dx / d * p; o.pos.z -= dz / d * p; }
      // no nearer after a while: found again a few steps behind, where nobody is looking if that can be
      if (o.follow) { M.stuck += dt; if (hypot(o.pos.x - M.x, o.pos.z - M.z) > .35) { M.x = o.pos.x; M.z = o.pos.z; M.stuck = 0; } M.lost = far > 3.2 ? M.lost + dt : 0; if (far < M.best - .5 || far < 3.2) { M.best = far; M.lost = 0; } } else { M.stuck = M.lost = 0; M.best = 1e9; }
      if (M.stuck > 2 || M.lost > 3 || far > 11 && M.stuck > .5) { const f = cam.getWorldDirection(tmp), half = Math.atan(Math.tan(cam.fov * PI / 360) * cam.aspect) + .12, hid = (x, z) => { const u = x - cam.position.x, v = z - cam.position.z; return abs(wrap(Math.atan2(u, v) - Math.atan2(f.x, f.z))) > half || !nav.clear(me.pos.x, me.pos.z, x, z); }, late = M.stuck > 4 || M.lost > 5; let bk = -1, bs = 1e9; if (late || hid(o.pos.x, o.pos.z) || d > 5) for (let q = 0; q < nav.N; q++) { const r = nav.dist[q]; if (r < .9 || r > 2.6 || nav.gap[q]) continue; const s = abs(r - 1.4) + (hid(nav.wx(q), nav.wz(q)) ? 0 : late ? 5 : 1e9); if (s < bs) { bs = s; bk = q; } }
        if (bk >= 0) { o.reset(nav.wx(bk), nav.wz(bk), Math.atan2(me.pos.x - nav.wx(bk), me.pos.z - nav.wz(bk))); M.stuck = M.lost = 0; M.best = 1e9; M.found = (M.found ?? 0) + 1; } }
    } else { M.spot = -1; M.stuck = M.lost = 0; }
    const e = eyes(dt, yaw, G.view.first > .5 ? min(.5, max(-.4, c.pitch)) : 0), mine = me === him ? e.a : e.b, theirs = me === him ? e.b : e.a; me.update(dt, a, false, ...mine); if (!o.held) o.update(dt, b, false, ...(o.speed < .1 && d > .5 ? [Math.atan2(dx, dz), o === her ? -.08 : .08] : theirs));
  }
  G.mate = mate; G.nav = nav;   // nav: the item tests look for free ground with it

  const view = G.view = { first: 1, want: 1, auto: true }, c = G.c = { yaw: 0, pitch: 0, y2: 0, p2: 0, piv: V3(), v: V3(), dist: 3.3, d: 3.3, sh: .42, t: 0, sl: 0, ey: 0, ed: 0 }, goal = V3(), dir = V3(), side = V3(), tgt = V3(), e = V3(), tmp = V3(), fp = V3(), fq = new THREE.Quaternion(), eu = new THREE.Euler(0, 0, 0, 'YXZ');
  // ---- how much this machine can carry: the steps of its road (lite.js). On the full road what can glide glides, and the shadow map and the mirror change size only while nobody can see it.
  // On the light road only the sharpness has steps
  const TIER = ROAD.steps, LAST = TIER.length - 1, Q = G.quality = { level: ROAD.start, lite: ROAD.lite, ms: 16, now: { dpr: 0, tufts: 1, lod: 1, far: 1 }, sun: 0, glass: 0 }, sharpest = () => min(devicePixelRatio || 1, 2); let resize = true, lidsShut = false;
  const size = () => { const w = canvas.clientWidth, h = canvas.clientHeight; renderer.setSize(w, h, false); cam.aspect = w / h; cam.updateProjectionMatrix(); house.sizeMirrors(); }; new ResizeObserver(() => { resize = true; }).observe(canvas);
  Q.set = l => { Q.level = min(LAST, max(0, l)); }; Q.dpr = () => ROAD.lite ? min(sharpest(), Q.now.dpr) : max(min(.65, sharpest()), sharpest() * Q.now.dpr);
  const hiddenStep = () => { const t = TIER[Q.level]; if (Q.sun !== t.sun) { Q.sun = t.sun; const s = world.sun.shadow, k = t.sun; if (s.mapSize.x !== k) { s.mapSize.set(k, k); s.map?.dispose(); s.map = null; } } if (Q.glass !== t.glass) { Q.glass = t.glass; house.sizeMirrors(t.glass); } };
  const glide = (dt, all = false) => { const t = TIER[Q.level], n = Q.now, near = (a, b, s) => all ? b : a < b ? min(b, a + s) : max(b, a - s); n.tufts = near(n.tufts, t.tufts, dt * .08); n.lod = near(n.lod, t.lod, dt * .06); n.far = near(n.far, t.far, dt * .04); world.flora.tufts = n.tufts; world.flora.lod = n.lod; world.detail = Math.round(n.far * 20) / 20; if (all || (Q.t = (Q.t ?? 0) + dt) > .5) { Q.t = 0; const d = ROAD.lite ? t.dpr : near(n.dpr, t.dpr, .04); if (d !== n.dpr) { n.dpr = d; renderer.setPixelRatio(Q.dpr()); resize = true; } } world.views.pace = t.pace; world.views.rest = t.rest; };
  Q.now.dpr = TIER[Q.level].dpr; renderer.setPixelRatio(Q.dpr()); glide(0, true); hiddenStep(); size(); { const shut = ui.lids; ui.lids = k => { lidsShut = k < .02; return shut(k); }; } G.on('room', () => { if (view.first > .99) hiddenStep(); });
  // a new size is set right before it is drawn, never after, or the page would show one empty frame
  const draw = all => { if (resize) { resize = false; size(); } world.views.restless = G.mode === 'fight' || world.shifting; world.views.draw(cam, all === true); };
  const cast = G.cast = (from, d, far) => { const a = world.hit(from, d, far)?.d ?? Infinity; return min(a, house.cast(from, d, far)); };
  // through your own eyes you see your body, but not the inside of your head; shadows and mirrors keep all of you
  const selves = new Map(), HEAD = /^(neck|head)/; for (const w of pair) {
    const on = { value: 0 }, whole = [], up = b => { for (; b && b !== w.man; b = b.parent) if (HEAD.test(b.name)) return true; return false; };
    w.man.traverse(o => { if (!o.isMesh) return; if (!o.isSkinnedMesh) { if (up(o)) whole.push(o); return; }
      const g = o.geometry, J = g.attributes.skinIndex, W = g.attributes.skinWeight, top = o.skeleton.bones.map(up), h = new Float32Array(J.count); let lo = 1, hi = 0; for (let i = 0; i < h.length; i++) { let q = 0, t = 0; for (let k = 0; k < 4; k++) { const v = W.getComponent(i, k); t += v; if (top[J.getComponent(i, k)]) q += v; } h[i] = q / (t || 1); lo = min(lo, h[i]); hi = max(hi, h[i]); }
      if (lo > .4 || /hair|eye|lash|brow/i.test(o.material.name)) { whole.push(o); return; } if (hi < .3) return; g.setAttribute('aHead', new THREE.BufferAttribute(h, 1)); const m = o.material; if (m.userData.self) return; m.userData.self = true; if (LITE) { wear(m, { SELF: 1 }, { uSelf: on }); return; }
      const old = m.onBeforeCompile, key = old.toString() + 'self'; m.customProgramCacheKey = () => key; m.onBeforeCompile = (q, r) => { old.call(m, q, r); q.uniforms.uSelf = on; q.vertexShader = 'attribute float aHead;varying float vHead;\n' + q.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\nvHead=aHead;'); q.fragmentShader = 'uniform float uSelf;varying float vHead;\n' + q.fragmentShader.replace('#include <clipping_planes_fragment>', 'if(uSelf>.5&&vHead>.30)discard;\n#include <clipping_planes_fragment>'); }; m.needsUpdate = true; });
    selves.set(w, { on, whole }); }
  let hidden = null; const cut = (w, v) => { const q = selves.get(w); q.on.value = v ? 1 : 0; for (const o of q.whole) o.material.colorWrite = o.material.depthWrite = !v; };
  // ---- how much of them each picture needs: a coarse body for the shadow, thinner hair from afar, nothing behind one's back or behind a wall
  const strips = (g, step, share = 1) => { let lock = 0, odd = 0; const I = g.index, o = []; for (let i = 0; i < I.count;) { let n = 0; const a = I.getX(i); while (i + n * 6 + 5 < I.count && I.getX(i + n * 6) === a + n * 2 && I.getX(i + n * 6 + 1) === a + n * 2 + 1 && I.getX(i + n * 6 + 5) === a + n * 2 + 2) n++; if (!n) { o.push(a, I.getX(i + 1), I.getX(i + 2)); i += 3; if (++odd > I.count / 12) return null; continue; } if (lock++ % share) { i += n * 6; continue; } for (let k = 0; k < n; k = min(n, k + step)) { const p = a + k * 2, q = a + min(n, k + step) * 2; o.push(p, p + 1, q + 1, p, q + 1, q); } i += n * 6; } return new THREE.BufferAttribute(new (g.attributes.position.count > 65535 ? Uint32Array : Uint16Array)(o), 1); };
  // the lids and the lips keep their own points at any distance: with wider triangles the eyes would sink behind the skin
  const eyes_ = w => { const L = []; w.man.traverse(o => { if (o.isMesh && /^eye/.test(o.name)) { o.geometry.computeBoundingSphere(); L.push([o.geometry.boundingSphere.center.clone(), .031]); } }); if (L.length > 1) L.push([L[0][0].clone().lerp(L[1][0], .5).add(new THREE.Vector3(0, -.068, .02)), .034]); return L; };
  const forms = new Map(), INNER = /teeth|bite|^eye|lash|brow|pearl|hoops|jewels|buttons|baby|fine/i, back = []; const formOf = w => { const L = []; w.man.traverse(o => { if (!o.isMesh || !o.geometry.index) return; const g = o.geometry, q = { o, full: g.index, sun: g.index, far: g.index, inner: INNER.test(o.name), slim: ROAD.lite && /cap|cami|sash|piping|trim/.test(o.name), soft: /_soft$/.test(o.name) }, n = g.index.count / 3; if (!q.inner && n > 1500) { const s = o.isSkinnedMesh && /hair|long/.test(o.name) ? strips(g, 4, ROAD.lite ? 3 : 1) : null; if (s) { q.hair = true; q.sun = s; q.mid = strips(g, 2); if (!ROAD.lite) q.glass = strips(g, 3); q.far = ROAD.lite ? strips(g, 2, 2) : q.mid; } else if (o.isSkinnedMesh) { q.sun = coarser(g, ROAD.lite ? .028 : .009); if (!/hair|long/.test(o.name)) { if (ROAD.lite) { const at = eyes_(w), fine = (x, y, z) => at.some(([a, r]) => hypot(x - a.x, (y - a.y) * 1.3, z - a.z) < r); q.mid = thinner(g, .007, fine); g.index = q.mid; q.far = thinner(g, .028, fine); g.index = q.full; } else q.far = thinner(g, .006); } } } else if (n > 900 && o.isSkinnedMesh && /teeth|bite/.test(o.name)) q.far = coarser(g, .004); q.mid ??= g.index; L.push(q); }); return { L, near: true, bones: ['root', 'head', 'handL', 'handR', 'hand.L', 'hand.R', 'footL', 'footR', 'foot.L', 'foot.R', 'toe3-1L', 'toe3-1R', 'lowerarm01L', 'lowerarm01R', 'spine02'].map(k => w.b?.[k]).filter(Boolean), was: null }; };
  for (const w of pair) forms.set(w, formOf(w)); const mid = V3(), bp = V3();
  // indoors a step only moves a shadow where the sun comes in
  const lit = p => { if (!house.inside(p)) return true; for (const h of [.1, .9, 1.6]) { bp.set(p.x, p.y + h, p.z); if (house.cast(bp, SUN, 30, true) === Infinity) return true; } return false; };
  if (ROAD.lite) for (const w of pair) { const twice = []; w.man.traverse(o => { if (!o.isMesh) return; if (/_soft$/.test(o.name)) twice.push(o); o.material.forceSinglePass = true; }); for (const o of twice) o.removeFromParent(); }
  // is any part of this body in the picture?
  const LIMBS = [['head', .34], ['spine02', .30], ['spine05', .32], ['root', .32], ...['L', 'R'].flatMap(s => [['upperarm01' + s, .24], ['lowerarm01' + s, .24], ['hand' + s, .24], ['hand.' + s, .24], ['upperleg01' + s, .30], ['lowerleg01' + s, .28], ['foot' + s, .26], ['foot.' + s, .26]])], shows = (v, F) => { const self = F.w === hidden && v.kind === 'eye'; if (self && G.cam.matrixWorld.elements[9] > .22) return true; for (const [b, r, near] of F.limbs) { if (self && near) continue; bp.setFromMatrixPosition(b.matrixWorld); if (v.sees(bp.x, bp.y, bp.z, r)) return true; } return !F.limbs.length; };
  for (const [w, F] of forms) { F.w = w; F.limbs = LIMBS.map(([k, r]) => [w.b?.[k], r, /head|spine|root|upper/.test(k)]).filter(q => q[0]); }
  world.views.on(v => { for (const o of back) o.visible = true; back.length = 0; const away = o => { if (o?.visible) { o.visible = false; back.push(o); } };
    for (const w of pair) { const F = forms.get(w), root = w.b?.root; root ? mid.setFromMatrixPosition(root.matrixWorld) : mid.copy(w.pos).setY(w.man.position.y + .9); if (abs(mid.y - w.man.position.y) > 4) mid.copy(w.pos).setY(w.man.position.y + .9);
      const d = v?.e ? v.e.distanceTo(mid) : 0, sunny = v?.kind === 'sun', rough = v && !sunny && (F.near = ROAD.lite ? d < (v.kind === 'eye' ? 2.1 : 1.8) + (F.near ? .1 : 0) : d < (v.kind === 'glass' ? 1.6 : 2.7) + (F.near ? .15 : 0), !F.near); const mid_ = v && !sunny && (F.half = !(ROAD.lite && v.kind === 'glass') && d < (ROAD.lite ? F.half ? 1 : .9 : F.half ? 1.65 : 1.5), !F.half); for (const q of F.L) { q.o.geometry.index = sunny ? q.sun : rough && (!ROAD.lite || !q.hair || d > 3.4) ? v.kind === 'glass' && q.glass || q.far : ROAD.lite && v?.kind === 'glass' && /_1$/.test(q.o.name) ? q.far : mid_ || rough ? q.mid : q.full; if (q.soft && rough && v.kind === 'glass') away(q.o); if ((sunny || rough && v.kind === 'glass') && q.slim) away(q.o); if (q.inner && (sunny || ROAD.lite && v?.kind === 'glass' && /teeth|bite/.test(q.o.name) || ROAD.lite && rough && !/^eye|brow/i.test(q.o.name))) away(q.o); }
      if (!v) continue; if (sunny) { if (!v.throws(mid.x, mid.y, mid.z, 1.35) && !world.views.restless) { away(w.man); w.cloths?.forEach?.(c => away(c.mesh)); } continue; }
      if (v.kind === 'eye' && w === hidden) { if (!shows(v, F)) { away(w.man); w.cloths?.forEach?.(c => away(c.mesh)); continue; } for (const o of selves.get(w).whole) away(o); continue; } if (!v.sees(mid.x, mid.y, mid.z, 1.35) || !house.sees(v, mid.x, mid.z, 1) || !shows(v, F)) { away(w.man); w.cloths?.forEach?.(c => away(c.mesh)); } } });
  world.views.watch(done => { let m = 0; for (const w of pair) { const F = forms.get(w); { const on = lit(w.pos); if (done) F.lit = on; else if (!on && !F.lit) continue; } const n = F.bones.length * 3; F.was ??= new Float32Array(n).fill(1e9); F.bones.forEach((b, i) => { bp.setFromMatrixPosition(b.matrixWorld); const a = F.was, k = i * 3; if (done) { a[k] = bp.x; a[k + 1] = bp.y; a[k + 2] = bp.z; } else m = max(m, abs(a[k] - bp.x), abs(a[k + 1] - bp.y), abs(a[k + 2] - bp.z)); }); } return m > .008 ? 2 : m > .0015 ? 1 : 0; });
  // everything else that throws a shadow on its own: Pearl, the ball, things in hands, a visitor
  { const ours = new Set([house.group, ...pair.map(w => w.man)]); let was = 0, sum = 0; const add = m => { const e = m.elements; for (const i of [0, 5, 6, 10, 12, 13, 14]) sum = (sum * 31 + Math.round(e[i] * 600)) % 9007199254; }, look = o => { if (!o.castShadow || !o.isMesh || o.name === 'flora') return; sum = (sum + o.id) % 9007199254; add(o.matrixWorld); if (o.isSkinnedMesh) for (const b of o.skeleton.bones) add(b.matrixWorld); };
    world.views.watch(done => { sum = 0; for (const o of scene.children) if (o.visible && !ours.has(o) && lit(o.position)) o.traverseVisible(look); if (done) { was = sum; return 0; } return sum !== was || G.demons?.current ? 1 : 0; }); }
  G.showSelf = on => { const w = !on && view.first > .5 && !(G.mode === 'fight' && G.driveCam && G.view.want < .5) ? G.me : null; if (w === hidden) return; if (hidden) cut(hidden, false); if (w) cut(w, true); hidden = w; };
  const face = G.face = yaw => { c.yaw = c.y2 = wrap(yaw); c.pitch = c.p2 = 0; };
  G.swap = async () => { if (swapping || G.mode !== 'walk') return; swapping = true; for (let t = 1; t > 0; t -= .09) { ui.lids(t); await G.wait(.012); } ui.lids(0); G.me = G.other; calm(); face(view.first > .5 ? G.me.yaw : c.yaw); G.emit('swap', G.me); await G.wait(.1); for (let t = 0; t < 1; t += .07) { ui.lids(t); await G.wait(.012); } ui.lids(1); swapping = false; }; let swapping = false;
  const wish = V3(), idle = { x: 0, y: 0, run: false, lookX: 0, lookY: 0, idleLook: 9, press: new Set(), taps: [], device: 'keys' };

  function step(dt, i) {
    i = { ...idle, ...i }; G.raw = i; G.time += dt; c.t += dt; ui.update(dt, i.press); const free = G.mode === 'walk' && !ui.choosing && !G.interact.busy; if (!free) i = { ...i, x: 0, y: 0, run: false }; if (ui.choosing) i.lookX = i.lookY = 0; if (G.mode === 'intro' && guided) i.lookX = i.lookY = 0;
    c.yaw = wrap(c.yaw + i.lookX); c.pitch = min(view.first > .5 ? .84 : 1.2, max(-1.0, c.pitch + i.lookY)); const inn = house.inside(G.me.pos), mag = hypot(i.x, i.y); world.indoors = !!house.roomAt(cam.position.x, cam.position.z);
    for (const w of pair) { w.wind = damp(w.wind ?? 1, house.inside(w.pos) ? 0 : 1, 3, dt); }
    if (free && i.press.has('view')) { view.auto = false; view.mine = view.want = view.want ? 0 : 1; } if (free && i.press.has('swap')) G.swap(); if (view.auto) view.want = view.mine ?? (inn ? 1 : 0); ui.eye(i.device === 'touch' && G.mode === 'walk' && !ui.choosing, view.want);   // own eyes indoors, from behind outside, until somebody chooses: then that stays
    if (inn !== G.wasIn) { G.emit('room', inn ? house.roomAt(G.me.pos.x, G.me.pos.z) : null); view.auto = true; G.wasIn = inn; }
    view.first = min(1, max(0, view.first + (view.want ? dt : -dt) / .7));
    wish.set(sin(c.yaw) * i.y - cos(c.yaw) * i.x, 0, cos(c.yaw) * i.y + sin(c.yaw) * i.x);
    if (view.first < .5 && mag > .1 && i.idleLook > 1.3) { const back = wrap(lead.yaw - c.yaw); if (abs(back) < 2.5) c.yaw = wrap(c.yaw + back * (1 - exp(-1.05 * dt))); c.pitch = damp(c.pitch, .10, .6, dt); }
    if (G.mode !== 'fight') { if (inn || house.inside(G.other.pos)) walkHome(dt, wish, i.run && !inn, c.yaw); else { mate.k = -1; walkBoth(dt, wish, i.run, c.yaw); } } track(dt); ownHands(dt, inn, mag); for (const f of [...ups]) try { f(dt, i); } catch (e) { console.error(e); } world.update(dt, lead.pos); house.update(dt); G.interact.update(i);
    if (G.driveCam) G.driveCam(dt, i); else camera(dt, inn); G.showSelf(false); lend(scene, cam.position);
  }
  let down = 0, seen = false, guided = false; function ownHands(dt, inn, mag) { if (c.pitch < .45) seen = false; const ok = G.mode === 'walk' && inn && view.first > .9 && c.pitch > .60 && mag < .05 && !seen && !G.interact.busy && !ui.choosing && !G.moves?.busy?.(G.me) && !G.moves?.seated?.(G.me) && !G.moves?.holding && !G.arms?.held?.(G.me) && !G.dog?.minded; down = ok ? down + dt : 0; if (down > .5) { seen = true; down = 0; G.moves?.act?.(G.me, 'hands', { secs: 4.6 }); } }
  function camera(dt, inn) {
    c.y2 = wrap(c.y2 + wrap(c.yaw - c.y2) * (1 - exp(-(view.first > .5 ? 26 : 11) * dt))); c.p2 = damp(c.p2, c.pitch, view.first > .5 ? 26 : 11, dt); const k = view.first * view.first * (3 - 2 * view.first);
    const me = G.me; if (abs(me.man.position.y - c.ey) > 1) c.ey = me.man.position.y; c.ey = damp(c.ey, me.man.position.y, 12, dt);
    const ed = me.eyeDrop ?? 0, dd = ed - c.ed; c.ed = abs(ed) < .002 ? damp(c.ed, 0, 6, dt) : c.ed + Math.sign(dd) * max(0, abs(dd) - .02);   // sits and kneels with the body, but does not rock with its breath or its steps
    const nod = max(0, sin(c.p2)); fp.set(me.pos.x + sin(me.yaw) * (.07 + .17 * nod), c.ey + me.eye + c.ed - .03 * nod, me.pos.z + cos(me.yaw) * (.07 + .17 * nod)); if (me.eyeOff) { const o = me.eyeOff, sy = sin(me.yaw), cy = cos(me.yaw); fp.x += cy * o.x + sy * o.z; fp.z += cy * o.z - sy * o.x; } eu.set(-c.p2, c.y2 + PI, 0); fq.setFromEuler(eu);
    if (k < 1) {
      const sx = sin(c.y2) * 2.2, sz = cos(c.y2) * 2.2; c.sl = damp(c.sl, inn ? 0 : .62 * Math.atan((height(lead.pos.x - sx, lead.pos.z - sz) - height(lead.pos.x + sx, lead.pos.z + sz)) / 4.4), 2.2, dt); const pt = min(.95, max(-.42, c.p2)) + c.sl;
      goal.set(lead.pos.x, lead.y, lead.pos.z); const sub = max(1, Math.ceil(dt * 120)), h = dt / sub; for (let q = 0; q < sub; q++) { e.copy(goal).sub(c.piv).multiplyScalar(90).addScaledVector(c.v, -17).add(tgt.copy(lead.vel).multiplyScalar(13.5)); c.v.addScaledVector(e, h); c.piv.addScaledVector(c.v, h); }
      if (c.piv.distanceTo(goal) > 6) { c.piv.copy(goal); c.v.set(0, 0, 0); }
      const run = lead.j, tall = cam.aspect < .8; c.dist = 3.25 + .25 * lead.m + .5 * run + min(1.6, max(0, lead.gap - 1.1) * .6) + (tall ? .9 : 0); dir.set(sin(c.y2) * cos(pt), -sin(pt), cos(c.y2) * cos(pt)); side.set(-cos(c.y2), 0, sin(c.y2));
      tgt.copy(c.piv).addScaledVector(side, tall ? .10 : c.sh); tgt.y += 1.50; let want = c.dist;
      e.copy(dir).negate(); side.copy(tgt).sub(tmp.set(goal.x, goal.y + 1.55, goal.z)); const sl = side.length(), h0 = cast(tmp, side.normalize(), sl + .15); if (h0 < 1e6) tgt.copy(tmp).addScaledVector(side, max(0, h0 - .18));
      const h1 = cast(tgt, e, c.dist + .25); if (h1 < 1e6) want = max(.45, h1 - .25); c.d = damp(c.d, want, want < c.d ? 22 : 2.5, dt); cam.position.copy(tgt).addScaledVector(dir, -c.d); const g = height(cam.position.x, cam.position.z) + .28; if (cam.position.y < g) cam.position.y = g; cam.lookAt(e.copy(tgt).addScaledVector(dir, 6));
      if (k > 0) { cam.position.lerp(fp, k); cam.quaternion.slerp(fq, k); }
    } else { cam.position.copy(fp); cam.quaternion.copy(fq); c.piv.set(lead.pos.x, lead.y, lead.pos.z); c.v.set(0, 0, 0); c.d = .6; }
    const wide = cam.aspect < .8, f3 = (wide ? 58 : 46) + 5 * lead.j, f1 = (wide ? 74 : 62) - (view.near ?? 0) * (wide ? 32 : 28); cam.fov = damp(cam.fov, f3 + (f1 - f3) * k, view.first > 0 && view.first < 1 ? 30 : 6, dt); cam.updateProjectionMatrix();
  }

  // ---- eyes closed, facing the mirror; she blinks them open, sees herself, then her hands
  const S = plan0(house); function plan0(h) { const p = h.plan.start, q = h.at(p.x, 0, p.z), o = h.at(...[p.other?.[0] ?? p.x, 0, p.other?.[1] ?? p.z - .83]); return { x: q.x, z: q.z, yaw: p.yaw * PI / 180, ox: o.x, oz: o.z }; }
  const begin = () => { G.me = her; together(S.x, S.z, S.yaw, -1); him.reset(S.ox, S.oz, S.yaw); calm(); track(0); face(S.yaw); };
  async function intro() {
    G.mode = 'intro'; guided = true; view.first = view.want = 1; view.near = 1; begin(); c.pitch = c.p2 = .09; him.stay = true; G.glances = false; G.emit('intro');
    const eased = k => k * k * (3 - 2 * k), over = async (s, f) => { let t = 0; const w = G.wait(s), off = G.addUpdate(dt => { t += dt; f(eased(min(1, t / s))); }); await w; off(); f(1); };
    // the picture's lids and the lids of the face in the mirror are the same
    const open = k => { ui.lids(k); her.shut = 1 - min(1, k * 1.15); her.blinkT = 2.2; }, lid = (a, b, s) => over(s, k => open(a + (b - a) * k)); open(0);
    await G.wait(1.6); if (still) await lid(0, 1, 1.2); else { await lid(0, .22, .9); await G.wait(.25); await lid(.22, 0, .22); await G.wait(.45); await lid(0, .5, .6); await G.wait(.35); await lid(.5, .04, .13); await lid(.04, .8, .4); await G.wait(.7); await lid(.8, .05, .11); await lid(.05, 1, .45); } open(1); her.shut = 0;
    // any push of the stick or a press moves on
    let skip = false; const off = G.addUpdate(() => { const r = G.raw; if (hypot(r.x, r.y) > .35 || abs(r.lookX) + abs(r.lookY) > .05 || r.press.size || r.taps.length) skip = true; }), hold = async s => { const t = G.time + s; while (G.time < t - 1e-3 && !skip) await G.wait(0); }, tilt = async (to, s) => { if (skip) return; const a = c.pitch; await over(s, k => { if (!skip) c.pitch = a + (to - a) * k; }); };
    await hold(1.5); if (!skip && G.moves?.act) { G.moves.act(her, 'hands', { secs: 7.4 }); await hold(.25); await Promise.all([tilt(.62, 1.3), over(1.3, k => { view.near = 1 - (cam.aspect < .8 ? 1 : .85) * k; })]); await hold(4.5); await tilt(.06, 1.2); await hold(1.0); }
    off(); if (skip) G.moves?.act?.(her, 'look', { secs: .3 }); const n0 = view.near; guided = false; G.mode = 'walk'; him.stay = false; G.glances = true; G.emit('awake'); await over(1.2, k => { view.near = n0 * (1 - k); if (skip && !G.raw.lookY) c.pitch += (0 - c.pitch) * .1 * k; }); view.near = 0;
  }
  G.intro = intro; Object.assign(G, { step, render: () => draw() });
  if (saved?.x !== undefined) { G.me = saved.me === 'him' ? him : her; together(saved.x, saved.z, saved.yaw); face(saved.yaw); view.first = view.want = house.inside(G.me.pos) ? 1 : 0; } else { begin(); if (!TEST) ui.lids(0); }
  for (let k = 0; k < 40; k++) step(1 / 60, idle);
  // the day is kept every 20 s, after a healing, and whenever the page is put away
  let spot = null; const stood = () => { if (G.mode === 'walk' && !G.me.pin && !G.interact.busy) spot = { x: G.me.pos.x, z: G.me.pos.z, yaw: c.yaw, me: G.me.id }; return spot; }, snap = () => ({ ...(stood() ?? { x: G.me.pos.x, z: G.me.pos.z, yaw: G.me.yaw, me: G.me.id }), more: G.save?.() });
  const keep = G.keep = () => { if (G.story?.begun && spot) try { localStorage.setItem(KEEP, JSON.stringify(snap())); } catch { } }; self.claude?.hot?.snapshot?.(snap); if (!TEST) { setInterval(keep, 20000); addEventListener('pagehide', keep); document.addEventListener('visibilitychange', () => { if (document.hidden) keep(); }); G.on('fight', what => { if (what === 'end') keep(); }); } G.saved = saved?.more;
  const plug = async (L = PLUGINS.slice(1)) => { for (const p of L) try { await (await import(`./${p}.js`)).default(G); } catch (err) { if (!/Failed to fetch|404|error loading/i.test(err.message)) console.error('plugin', p, err); } }, asked = {}, part = id => asked[id] ??= house.parts[id] ? Promise.resolve() : house.loadPart(id), place = house.near(G.me.pos.x, G.me.pos.z), rest = async () => { for (const id of place.ids) await part(id); G.emit('home'); lacking(); },
    lacking = async () => { if (!house.missing.length) return; while (G.mode !== 'walk') await nap(500); if (await ui.choose(['Try again', 'Go on without them'], 'Some rooms of the house didn’t arrive.') === 0) { keep(); location.reload(); } };
  await plug(PLUGINS.slice(0, 1));
  if (TEST) { await Promise.all([plug(), rest()]); }
  const warm = () => renderer.compileAsync(scene, cam).catch(() => {}); await warm(); if (dark) return; draw(true); const veil = $('load'), again = !TEST && fromKept; let fresh = !TEST && saved?.x === undefined;
  if (TEST) { $('bar').style.width = '100%'; veil.classList.add('done'); canvas.focus(); self.ready = true; return; }
  const early = ROAD.lite ? Promise.resolve() : plug(PLUGINS.slice(1, 3)); if (again || fresh) await Promise.race([early, new Promise(r => setTimeout(r, 60000))]);   // the sound is there before anyone is asked for a touch: a browser may only allow it inside that touch
  // the room one comes back to arrives while the question stands there; the veil waits for it
  const here = again ? (async () => { for (const id of place.ids.slice(0, place.seen)) await part(id); })() : null;
  if (again) { fresh = await ask(); if (fresh) { forget(); G.saved = undefined; begin(); ui.lids(0); } }
  const plugged = early.then(() => ROAD.lite || plug(PLUGINS.slice(3)));
  // a phone does all that costs time only once while the eyes are still shut: the other rooms, their pictures and shaders, and one first look into each. After eight seconds a slow line may go on as well, and the rest comes along bit by bit
  let shut = true;
  async function tour() {
    const t0 = performance.now(), p0 = cam.position.clone(), q0 = cam.quaternion.clone(), f0 = cam.fov, a0 = cam.aspect, h = house.HOME, R = Object.values(house.plan.rooms).map(r => [(r.x0 + r.x1) / 2, (r.z0 + r.z1) / 2]); cam.fov = 100; cam.aspect = 1.3; cam.updateProjectionMatrix();
    for (const [x, z] of [...R, [9, 1.7], [16, 8]]) for (let k = 0; k < 3; k++) { await nap(0); if (dark || performance.now() - t0 > 3000) break; cam.position.set(h.x + x, height(h.x + x, h.z + z) + 1.55, h.z + z); if (x < 9) cam.position.y = h.y + 1.55; cam.lookAt(cam.position.x + sin(k * 2.1), cam.position.y - .25, cam.position.z + cos(k * 2.1)); cam.updateMatrixWorld(); try { house.update(1 / 60); renderer.setViewport(0, 0, 32, 32); draw(); } catch (e) { console.warn('first look', e.message); } }
    cam.position.copy(p0); cam.quaternion.copy(q0); cam.fov = f0; cam.aspect = a0; cam.updateProjectionMatrix(); cam.updateMatrixWorld(); house.update(1 / 60); resize = true; draw(true);
  }
  const calmly = async () => { const far = (again ? place.ids : PARTS).filter(id => !house.parts[id]).map(id => [part, id]), L = [...PLUGINS.slice(1, 3).map(p => [plug, [p]]), ...far.splice(0, 3), [plug, ['story']], ...far.splice(0, 1), [plug, ['dog']], ...far]; let n = 0; for (const [f, a] of L) { await nap(shut ? 20 : 250); while (document.hidden) await nap(500); await f(a); if (shut) bar('rest', ++n / L.length * .9); } G.emit('home'); lacking(); await nap(shut ? 20 : 6000); await plug(['fight']); await nap(shut ? 20 : 1500); await plug(['demons']); await house.hung; };
  if (here && !fresh) await Promise.race([here, new Promise(r => setTimeout(r, 30000))]);
  if (ROAD.lite) { await Promise.race([calmly(), nap(8000)]); await tour(); shut = false; if (fresh && !again) await wake(); } else if (fresh) { await Promise.race([plugged, new Promise(r => setTimeout(r, 20000))]); await warm(); await tryOut(); rest(); if (!again) await wake(); } else { await tryOut(); rest(); }
  if (dark) return; $('bar').style.width = '100%'; veil.classList.add('done'); veil.inert = true; canvas.focus(); input.read(0); if (fresh) intro();
  // while the veil still hides it: draw a few frames and start where this machine runs smoothly
  async function tryOut() { if (ROAD.lite) return; const frame = () => new Promise(r => requestAnimationFrame(r)); let t0 = performance.now(); const from = t0; for (let round_ = 0; round_ < 4 && performance.now() - from < 2500; round_++) { const L = []; for (let i = 0; i < 9 && performance.now() - from < 2500; i++) { draw(true); renderer.getContext().readPixels(0, 0, 1, 1, 6408, 5121, new Uint8Array(4)); await frame(); const t = performance.now(); if (i > 1) L.push(t - t0); t0 = t; } const m = L.sort((a, b) => a - b)[L.length >> 1] ?? 60; Q.ms = m; if (m < 23 || Q.level >= 4) break; Q.set(Q.level + (m > 50 ? 2 : 1)); glide(0, true); hiddenStep(); } }
  // eyes closed until somebody touches something: from then on the browser allows sound. That touch skips nothing
  function wake() { if (dark) return; $('say').textContent = matchMedia('(pointer: coarse)').matches ? 'Tap to wake up' : 'Click or press a key to wake up'; $('bar').parentElement.style.visibility = 'hidden'; veil.style.cursor = 'pointer';
    return new Promise(go => { const pad = setInterval(() => { if (padDown().size) done(); }, 50), done = () => { clearInterval(pad); for (const e of ['pointerup', 'keydown']) removeEventListener(e, done, true); veil.style.cursor = ''; go(); }; for (const e of ['pointerup', 'keydown']) addEventListener(e, done, true); }); }
  function ask() { if (dark) return new Promise(() => {}); $('say').textContent = 'Welcome back'; $('bar').parentElement.style.visibility = 'hidden'; const box = document.createElement('div'), B = ['Go on with the day', 'Start a new day one'].map(t => Object.assign(document.createElement('button'), { type: 'button', textContent: t })); box.className = 'pick'; box.append(...B); veil.append(box); B[0].focus();
    return new Promise(go => { let held = padDown(); const end = v => { clearInterval(pad); box.remove(); $('bar').parentElement.style.visibility = ''; $('say').textContent = v ? 'Closing the eyes again' : 'One moment'; go(v); }; const pad = setInterval(() => { const on = padDown(); for (const i of on) if (!held.has(i)) { if (i > 11 && i < 16) B[document.activeElement === B[0] ? 1 : 0].focus(); else if (i === 0) return end(document.activeElement === B[1]); } held = on; }, 50); B.forEach((b, i) => { b.onclick = () => end(i === 1); }); box.onkeydown = e => { if (/^Arrow/.test(e.code)) B[document.activeElement === B[0] ? 1 : 0].focus(); }; }); }
  function padDown() { const on = new Set(); try { for (const p of navigator.getGamepads?.() ?? []) p?.buttons.forEach((b, i) => { if (b.pressed) on.add(i); }); } catch { } return on; }
  // ---- the loop. ROAD.gap: how long a picture stands at least; the step always gets the time that really went by
  // the light road runs at half the speed of the screen, so its clock cannot tell how much time is left. A calm phone gets one second at full speed, and if that holds, the finest picture; the first time it is too slow it goes back for good
  let probe = ROAD.lite && sharpest() > 1.7 && canvas.clientWidth * canvas.clientHeight < 42e4 ? 2 : 0, probing = false;
  let last = performance.now(), calm_ = 0, bar_ = ROAD.lite ? 14 : 8, yawWas = 0; const bad = new Set(), took = []; let tookMs = 0;
  const frame = now => {
    const raw = max(0, now - last); if (raw < (probing ? 0 : ROAD.gap) - 5) return; last = now; const dt = min(ROAD.lite ? .075 : .05, raw / 1000); try { step(dt, input.read(dt)); glide(dt); if (lidsShut || abs(wrap(c.y2 - yawWas)) > 1.6 * dt && dt > 0) hiddenStep(); yawWas = c.y2; draw(); stood(); } catch (e) { if (!bad.has(e.message)) { bad.add(e.message); console.error(e); } }
    // the middle one of the last frames decides: too slow, one step down at once; up only after a long smooth stretch, longer each time that proved too much
    if (raw > 0 && raw < 2000) { took.push(raw); tookMs += raw; } if (took.length >= 45 || tookMs > (ROAD.lite ? 900 : 1600) && took.length > 7) { const m = Q.ms = took.sort((a, b) => a - b)[took.length >> 1]; took.length = tookMs = 0;
      if (probing) { probing = false; calm_ = 0; if (m < 19) { probe = 0; Q.set(0); } } else if (probe && Q.level === 1 && m < ROAD.quick && G.mode === 'walk' && calm_ >= 7) { probe--; probing = true; }
      else if (m > (Q.level < ROAD.start ? ROAD.quick + 1 : ROAD.slow) && Q.level < LAST) { if (calm_ < 0) bar_ = min(400, bar_ * 2.5); Q.set(Q.level + (m > 2 * ROAD.slow ? 2 : 1)); calm_ = 0; } else if (m < ROAD.quick && (Q.level > ROAD.start || probe)) { if (++calm_ > bar_ && Q.level > ROAD.start) { Q.set(Q.level - 1); calm_ = -8; } } else calm_ = max(0, calm_ - 1); }
  };
  // While nobody looks the loop stands still. The mark in the storage is there exactly as long as the game runs in front of somebody: if the system throws the page out, it stays, and the next start takes the light road
  const run = on => { on &&= !dark && !document.hidden; last = performance.now(); took.length = tookMs = 0; renderer.setAnimationLoop(on ? frame : null); running(on); };
  document.addEventListener('visibilitychange', () => run(!document.hidden)); addEventListener('pagehide', () => run(false)); addEventListener('pageshow', () => run(true)); G.run = run; run(true);
  onDark = () => { run(false); keep(); };
}
const boot = d => { const k = d || TEST ? undefined : kept(); return start(d ?? k, !!k).catch(e => { console.error(e); fail('Something stopped the game from starting.'); }); };
self.claude?.hot?.ready ? self.claude.hot.ready(boot) : boot(self.claude?.hot?.data);
