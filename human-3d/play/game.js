// The game loop: two people, one stick. Everything else (fights, demons, story, sound) plugs in through G, see the end of start().
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { createWorld, height } from './world.js';
import { Walker } from './character.js';
import { createInput } from './input.js';
import { createUI } from './ui.js';
import { createInteract } from './interact.js';
import { createHouse, PARTS } from './house.js';
const { sin, cos, PI, min, max, exp, abs, hypot } = Math, damp = (a, b, k, dt) => a + (b - a) * (1 - exp(-k * dt)), wrap = a => Math.atan2(sin(a), cos(a)), $ = id => document.getElementById(id);
const canvas = $('view'), still = matchMedia('(prefers-reduced-motion: reduce)').matches, TEST = location.hash.startsWith('#test'), fail = t => { $('say').textContent = t; $('bar').parentElement.remove(); };
const PLUGINS = ['moves', 'arms', 'demons', 'fight', 'story', 'audio'];   // ./<name>.js, default export (G) => void | Promise; each is optional

async function fetchBytes(url, onPart) {   // real progress; the response may carry no length, so the known size is the fallback
  const r = await fetch(url); if (!r.ok) throw new Error(url + ' ' + r.status); const total = +r.headers.get('content-length') || 14e6, rd = r.body.getReader(), parts = []; let n = 0;
  for (;;) { const { done, value } = await rd.read(); if (done) break; parts.push(value); n += value.length; onPart(min(1, n / total)); }
  onPart(1); return new Blob(parts).arrayBuffer();
}

async function start(saved) {
  let renderer; try { renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' }); } catch { return fail('This browser has 3D graphics turned off, so the house can’t be shown.'); }
  let dpr = min(devicePixelRatio || 1, 2); renderer.setPixelRatio(dpr); renderer.toneMapping = THREE.AgXToneMapping; renderer.toneMappingExposure = 1.18; renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  const scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(46, 1, .04, 2600), world = createWorld(scene, renderer), V3 = (x, y, z) => new THREE.Vector3(x, y, z);
  const input = createInput(canvas), ui = createUI(input), subs = {}, ups = [];
  const G = self.game = { THREE, scene, cam, renderer, world, canvas, input, ui, fetchBytes, height, H: height, still, test: TEST, time: 0, mode: 'walk',   // 'intro' | 'walk' | 'fight' | 'busy' (a scripted moment: no walking)
    on(ev, f) { (subs[ev] ??= []).push(f); return () => { subs[ev] = subs[ev].filter(q => q !== f); }; }, emit(ev, ...a) { (subs[ev] ?? []).forEach(f => { try { f(...a); } catch (e) { console.error(ev, e); } }); },
    addUpdate(f) { ups.push(f); return () => ups.splice(ups.indexOf(f), 1); },
    wait: s => new Promise(r => { let t = s; const off = G.addUpdate(dt => { if ((t -= dt) <= 0) { off(); r(); } }); }),   // game time, so it works while stepping by hand
    driveCam: null };                                                                                              // (dt, input) => void takes the camera over
  G.interact = createInteract(G);

  const got = {}, want = { him: 14, her: 14, shell: 4, living_n: 4, living_s: 4 }, all = Object.values(want).reduce((a, b) => a + b), bar = (id, k) => { got[id] = k * want[id]; $('bar').style.width = 95 * Object.values(got).reduce((a, b) => a + b, 0) / all + '%'; };
  const load = async id => new GLTFLoader().parseAsync(await fetchBytes(`./${id}.glb`, k => bar(id, k)), '');
  const house = G.house = await createHouse(G); world.resolve = house.resolve;
  let glb; try { [glb] = await Promise.all([Promise.all([load('him'), load('her')]), ...PARTS.slice(0, 3).map(id => house.loadPart(id, k => bar(id, k)))]); } catch (e) { console.error(e); return fail('Max and Kuan Yin couldn’t be loaded. Check your connection and reload the page.'); }
  const him = new Walker(glb[0], scene, world), kn = glb[1].scene.userData.sash ?? glb[1].parser.json.scenes[0].extras?.sash ?? [.035, -.16, .98];
  const linen = new THREE.Color(.46, .265, .250), end = (dx, h) => ({ bone: 'spine04', w: .042, h, color: linen, pins: [0, 1, 2, 3].map(i => V3(kn[0] + dx + i * .009 - .013, kn[2] - .012, -kn[1] + .008 + .004 * (i % 2))) });
  const her = new Walker(glb[1], scene, world, { cloths: [end(-.012, .40), end(.016, .33)] }), pair = [him, her]; him.name = 'Max'; her.name = 'Kuan Yin'; him.eye = 1.70; her.eye = 1.52; him.id = 'him'; her.id = 'her';
  const lead = { pos: V3(), vel: V3(), yaw: 0, m: 0, j: 0, y: 0, gap: 1 }; Object.assign(G, { him, her, hero: him, pair, lead, me: him, get other() { return G.me === him ? her : him; } });
  for (const w of pair) w.onStep = (l, s, v) => { const inn = house.inside(l.pos); G.emit('step', w, l, v, inn); if (inn) return; const k = min(1, .35 + v * .35); world.print(l.pos.x, l.pos.z, l.yaw + l.sg * .05, .75 + .25 * k, s === 'R', w === her ? .88 : 1); if (v > .5) world.puff(l.pos.x, l.pos.z, k * .8); };

  // ---- walking together. Outside they answer the stick at once, side by side; indoors the partner follows through the doorways.
  const GAP = .92, wa = V3(), wb = V3(), trail = []; let sideOf = 1, glance = 3, glT = 0, gl = 0, stuck = 0;
  const together = G.together = (x, z, yaw, side = -1) => { const o = G.other; G.me.reset(x, z, yaw); o.reset(x + side * cos(yaw) * GAP * .9, z - side * sin(yaw) * GAP * .9, yaw); world.resolve(o.pos, .27); o.reset(o.pos.x, o.pos.z, yaw); sideOf = G.me === him ? side : -side; trail.length = 0; track(0); };
  function track(d) { const m = lead.pos; m.addVectors(him.pos, her.pos).multiplyScalar(.5); lead.vel.addVectors(him.vel, her.vel).multiplyScalar(.5); lead.yaw = Math.atan2(sin(him.yaw) + sin(her.yaw), cos(him.yaw) + cos(her.yaw)); lead.m = (him.m + her.m) / 2; lead.j = (him.j + her.j) / 2; lead.y = (him.man.position.y + her.man.position.y) / 2; lead.gap = hypot(her.pos.x - him.pos.x, her.pos.z - him.pos.z); }
  G.glances = true;
  function eyes(dt, yaw, pitch) { const dx = her.pos.x - him.pos.x, dz = her.pos.z - him.pos.z, d = hypot(dx, dz), at = Math.atan2(dx, dz); glance -= dt; if (glance < 0) { gl = Math.random() < .5 ? 1 : 2; if (Math.random() < .4) gl = 3; glT = 1.4 + Math.random() * 2.2; glance = glT + 2.5 + Math.random() * 6; } glT -= dt;   // now and then they look at each other
    const on = b => G.glances && glT > 0 && gl & b && d < 2.5 && !(G.view.first > .5 && G.me === (b === 1 ? him : her)); return { a: on(1) ? [at, .10] : [yaw, pitch], b: on(2) ? [at + PI, -.08] : [yaw, pitch] }; }
  function walkBoth(dt, wish, run, yaw) {
    const mag = hypot(wish.x, wish.z), dx = her.pos.x - him.pos.x, dz = her.pos.z - him.pos.z, d = hypot(dx, dz) || 1e-4; wa.copy(wish); wb.copy(wish);
    if (mag > .05) { const hx = wish.x / mag, hz = wish.z / mag, lat = dx * hz - dz * hx, fwd = dx * hx + dz * hz; if (abs(lat) > .30) sideOf = Math.sign(lat); const eL = sideOf * GAP - lat, eF = -fwd;   // lat: her offset to his left
      const k = min(1, d / 6) * .5 + .32, px = (hz * eL + hx * eF) * k, pz = (-hx * eL + hz * eF) * k; wb.x += px * .75; wb.z += pz * .75; wa.x -= px * .30; wa.z -= pz * .30; }
    else if (d > 1.7) { wb.set(-dx / d, 0, -dz / d).multiplyScalar(min(1, (d - 1.2) * .7)); wa.set(0, 0, 0); } else { wa.set(0, 0, 0); wb.set(0, 0, 0); }
    if (d < .66) { const p = (.66 - d) * .5; him.pos.x -= dx / d * p; him.pos.z -= dz / d * p; her.pos.x += dx / d * p; her.pos.z += dz / d * p; }
    const e = eyes(dt, yaw, 0); him.update(dt, wa, run, ...e.a); her.update(dt, wb, run || d > 3.4, ...e.b);
    stuck = d > 9 ? stuck + dt : 0; if (stuck > 2.5) { const s = sin(lead.yaw), k = cos(lead.yaw); her.reset(him.pos.x - s * 1.6 + k * .5, him.pos.z - k * 1.6 - s * .5, him.yaw); stuck = 0; }   // never leaves her behind a boulder
  }
  function walkHome(dt, wish, run, yaw) {
    const me = G.me, o = G.other, mag = hypot(wish.x, wish.z), a = wa.copy(wish).multiplyScalar(run ? .98 : .66), b = wb.set(0, 0, 0), L = trail.at(-1);
    if (!L || hypot(L.x - me.pos.x, L.z - me.pos.z) > .12) trail.push({ x: me.pos.x, z: me.pos.z }); if (trail.length > 160) trail.shift();
    if (mag < .05 && G.view.first > .5) { const e = wrap(yaw - me.yaw); if (abs(e) > .5) me.yaw = wrap(me.yaw + e * (1 - exp(-3 * dt))); }
    const dx = me.pos.x - o.pos.x, dz = me.pos.z - o.pos.z, d = hypot(dx, dz); let far = d;
    if (!o.stay) { let i = trail.length - 1, bi = i, bd = 1e9; for (let k = 0; k <= i; k++) { const q = hypot(trail[k].x - o.pos.x, trail[k].z - o.pos.z); if (q <= bd) { bd = q; bi = k; } }   // where on the trail the partner is, then a few steps further along it
      far = (i - bi) * .12; if (d > 1.35 || o.follow) { o.follow = d > 1.05 && (far > .9 || d > 1.35); const t = trail[min(i, bi + 5)]; if (t) { b.set(t.x - o.pos.x, 0, t.z - o.pos.z); const l = b.length() || 1; b.multiplyScalar(min(1.05, .35 + max(far, d) * .32) / l); } if (!o.follow) b.set(0, 0, 0); }
      if (d < .62 && d > 1e-3) { const p = (.62 - d) * min(1, dt * 8); o.pos.x -= dx / d * p; o.pos.z -= dz / d * p; }
      stuck = d > 3.2 && o.speed < .15 ? stuck + dt : 0; if (stuck > 2 || d > 9) { const t = trail[max(0, trail.length - 11)] ?? me.pos; o.reset(t.x, t.z, me.yaw); stuck = 0; } }
    const e = eyes(dt, yaw, G.view.first > .5 ? min(.5, max(-.4, c.pitch)) : 0), mine = me === him ? e.a : e.b, theirs = me === him ? e.b : e.a; me.update(dt, a, false, ...mine); if (!o.held) o.update(dt, b, false, ...(o.speed < .1 && d > .5 ? [Math.atan2(dx, dz), o === her ? -.08 : .08] : theirs));
  }

  // ---- cameras: over the shoulder on springs outside, through their eyes at home
  const view = G.view = { first: 1, want: 1, auto: true }, c = G.c = { yaw: 0, pitch: 0, y2: 0, p2: 0, piv: V3(), v: V3(), dist: 3.3, d: 3.3, sh: .42, t: 0, sl: 0, ey: 0 }, goal = V3(), dir = V3(), side = V3(), tgt = V3(), e = V3(), tmp = V3(), fp = V3(), fq = new THREE.Quaternion(), eu = new THREE.Euler(0, 0, 0, 'YXZ');
  const size = () => { const w = canvas.clientWidth, h = canvas.clientHeight; renderer.setSize(w, h, false); cam.aspect = w / h; cam.updateProjectionMatrix(); house.sizeMirrors(); }; new ResizeObserver(size).observe(canvas); size();
  const cast = G.cast = (from, d, far) => { const a = world.hit(from, d, far)?.d ?? Infinity; return min(a, house.cast(from, d, far)); };
  const bodies = new Map(); for (const w of pair) { const L = []; w.man.traverse(o => { if (o.isMesh) L.push(o); }); for (const k of w.cloths) L.push(k.mesh); bodies.set(w, L); } let hidden = null;
  // your own body stays out of your eyes, but keeps its shadow and its reflection
  G.showSelf = on => { const w = view.first > .5 ? G.me : null; if (hidden && (on || hidden !== w)) { for (const o of bodies.get(hidden)) o.material.colorWrite = o.material.depthWrite = true; hidden = null; } if (!on && w && !hidden) { for (const o of bodies.get(w)) o.material.colorWrite = o.material.depthWrite = false; hidden = w; } };
  const face = G.face = yaw => { c.yaw = c.y2 = wrap(yaw); c.pitch = c.p2 = 0; };
  G.swap = async () => { if (swapping || G.mode !== 'walk') return; swapping = true; for (let t = 1; t > 0; t -= .09) { ui.lids(t); await G.wait(.012); } ui.lids(0); G.me = G.other; trail.length = 0; face(view.first > .5 ? G.me.yaw : c.yaw); G.emit('swap', G.me); await G.wait(.1); for (let t = 0; t < 1; t += .07) { ui.lids(t); await G.wait(.012); } ui.lids(1); swapping = false; }; let swapping = false;
  const wish = V3(), idle = { x: 0, y: 0, run: false, lookX: 0, lookY: 0, idleLook: 9, press: new Set(), taps: [], device: 'keys' };

  function step(dt, i) {
    i = { ...idle, ...i }; G.time += dt; c.t += dt; ui.update(dt, i.press); const free = G.mode === 'walk' && !ui.choosing && !G.interact.busy; if (!free) i = { ...i, x: 0, y: 0, run: false }; if (ui.choosing) i.lookX = i.lookY = 0;
    c.yaw = wrap(c.yaw + i.lookX); c.pitch = min(1.2, max(-1.0, c.pitch + i.lookY)); const inn = house.inside(G.me.pos), mag = hypot(i.x, i.y); world.indoors = !!house.roomAt(cam.position.x, cam.position.z);
    for (const w of pair) w.wind = damp(w.wind ?? 1, house.inside(w.pos) ? 0 : 1, 3, dt);
    if (free && i.press.has('view')) { view.auto = false; view.want = view.want ? 0 : 1; } if (free && i.press.has('swap')) G.swap(); if (view.auto) view.want = inn ? 1 : 0; if (inn !== G.wasIn) { G.emit('room', inn ? house.roomAt(G.me.pos.x, G.me.pos.z) : null); view.auto = true; G.wasIn = inn; }
    view.first = min(1, max(0, view.first + (view.want ? dt : -dt) / .7));
    wish.set(sin(c.yaw) * i.y - cos(c.yaw) * i.x, 0, cos(c.yaw) * i.y + sin(c.yaw) * i.x);
    if (view.first < .5 && mag > .1 && i.idleLook > 1.3) { const back = wrap(lead.yaw - c.yaw); if (abs(back) < 2.5) c.yaw = wrap(c.yaw + back * (1 - exp(-1.05 * dt))); c.pitch = damp(c.pitch, .10, .6, dt); }   // drifts back behind them
    if (G.mode !== 'fight') { if (inn || house.inside(G.other.pos)) walkHome(dt, wish, i.run && !inn, c.yaw); else { trail.length = 0; walkBoth(dt, wish, i.run, c.yaw); } } track(dt); for (const f of [...ups]) f(dt, i); world.update(dt, lead.pos); house.update(dt); G.interact.update(i);
    if (G.driveCam) G.driveCam(dt, i); else camera(dt, inn); G.showSelf(false);
  }
  function camera(dt, inn) {
    c.y2 = wrap(c.y2 + wrap(c.yaw - c.y2) * (1 - exp(-(view.first > .5 ? 26 : 11) * dt))); c.p2 = damp(c.p2, c.pitch, view.first > .5 ? 26 : 11, dt); const k = view.first * view.first * (3 - 2 * view.first);
    const me = G.me; if (abs(me.man.position.y - c.ey) > 1) c.ey = me.man.position.y; c.ey = damp(c.ey, me.man.position.y, 12, dt); const bob = still ? 0 : me.m;
    fp.set(me.pos.x + sin(me.yaw) * .07 + cos(c.y2) * .010 * bob * sin(me.phase * 2 * PI), c.ey + me.eye + (me.eyeDrop ?? 0) + .013 * bob * cos(me.phase * 4 * PI) + (still ? 0 : .003 * sin(c.t * 1.6)), me.pos.z + cos(me.yaw) * .07 - sin(c.y2) * .010 * bob * sin(me.phase * 2 * PI)); eu.set(-c.p2, c.y2 + PI, 0); fq.setFromEuler(eu);
    if (k < 1) {
      const sx = sin(c.y2) * 2.2, sz = cos(c.y2) * 2.2; c.sl = damp(c.sl, inn ? 0 : .62 * Math.atan((height(lead.pos.x - sx, lead.pos.z - sz) - height(lead.pos.x + sx, lead.pos.z + sz)) / 4.4), 2.2, dt); const pt = min(.95, max(-.42, c.p2)) + c.sl;   // tilts with the slope
      goal.set(lead.pos.x, lead.y, lead.pos.z); const sub = max(1, Math.ceil(dt * 120)), h = dt / sub; for (let q = 0; q < sub; q++) { e.copy(goal).sub(c.piv).multiplyScalar(90).addScaledVector(c.v, -17).add(tgt.copy(lead.vel).multiplyScalar(13.5)); c.v.addScaledVector(e, h); c.piv.addScaledVector(c.v, h); }
      if (c.piv.distanceTo(goal) > 6) { c.piv.copy(goal); c.v.set(0, 0, 0); }
      const run = lead.j, tall = cam.aspect < .8; c.dist = 3.25 + .25 * lead.m + .5 * run + min(1.6, max(0, lead.gap - 1.1) * .6) + (tall ? .9 : 0); dir.set(sin(c.y2) * cos(pt), -sin(pt), cos(c.y2) * cos(pt)); side.set(-cos(c.y2), 0, sin(c.y2));
      const n = still ? 0 : .5 + lead.m * .5, bx = n * (.010 * sin(c.t * .9) + .006 * sin(c.t * 2.3 + 1)), by = n * (.008 * sin(c.t * 1.1 + 2) + .010 * lead.m * sin(him.phase * 4 * PI)); tgt.copy(c.piv).addScaledVector(side, (tall ? .10 : c.sh) + bx); tgt.y += 1.50 + by; let want = c.dist;
      e.copy(dir).negate(); side.copy(tgt).sub(tmp.set(goal.x, goal.y + 1.55, goal.z)); const sl = side.length(), h0 = cast(tmp, side.normalize(), sl + .15); if (h0 < 1e6) tgt.copy(tmp).addScaledVector(side, max(0, h0 - .18));   // shoulder first, then straight back
      const h1 = cast(tgt, e, c.dist + .25); if (h1 < 1e6) want = max(.45, h1 - .25); c.d = damp(c.d, want, want < c.d ? 22 : 2.5, dt); cam.position.copy(tgt).addScaledVector(dir, -c.d); const g = height(cam.position.x, cam.position.z) + .28; if (cam.position.y < g) cam.position.y = g; cam.lookAt(e.copy(tgt).addScaledVector(dir, 6));
      if (k > 0) { cam.position.lerp(fp, k); cam.quaternion.slerp(fq, k); }
    } else { cam.position.copy(fp); cam.quaternion.copy(fq); c.piv.set(lead.pos.x, lead.y, lead.pos.z); c.v.set(0, 0, 0); c.d = .6; }
    const wide = cam.aspect < .8, f3 = (wide ? 58 : 46) + 5 * lead.j, f1 = wide ? 74 : 62; cam.fov = damp(cam.fov, f3 + (f1 - f3) * k, view.first > 0 && view.first < 1 ? 30 : 6, dt); cam.updateProjectionMatrix();
  }

  // ---- eyes closed, facing the mirror; then they blink open
  const S = plan0(house); function plan0(h) { const p = h.plan.start, q = h.at(p.x, 0, p.z); return { x: q.x, z: q.z, yaw: p.yaw * PI / 180 }; }
  async function intro() {
    G.mode = 'intro'; view.first = view.want = 1; ui.lids(0); together(S.x, S.z, S.yaw, -1); face(S.yaw); G.emit('intro'); const lid = async (a, b, s) => { for (let t = 0; t < s; t += 1 / 60) { const k = t / s; ui.lids(a + (b - a) * k * k * (3 - 2 * k)); canvas.style.filter = still ? '' : `blur(${max(0, (1 - a - (b - a) * k) * 7).toFixed(1)}px)`; await G.wait(1 / 60); } ui.lids(b); };
    await G.wait(1.6); if (still) await lid(0, 1, 1.2); else { await lid(0, .22, .9); await G.wait(.25); await lid(.22, 0, .22); await G.wait(.45); await lid(0, .5, .6); await G.wait(.35); await lid(.5, .04, .13); await lid(.04, .8, .4); await G.wait(.9); await lid(.8, .1, .11); await lid(.1, 1, .5); } canvas.style.filter = ''; ui.lids(1); G.mode = 'walk'; G.emit('awake');
  }
  G.intro = intro; Object.assign(G, { step, render: () => renderer.render(scene, cam) });
  if (saved?.x !== undefined) { G.me = saved.me === 'her' ? her : him; together(saved.x, saved.z, saved.yaw); face(saved.yaw); view.first = view.want = house.inside(G.me.pos) ? 1 : 0; } else { together(S.x, S.z, S.yaw, -1); face(S.yaw); if (!TEST) ui.lids(0); }
  for (let k = 0; k < 40; k++) step(1 / 60, idle);
  self.claude?.hot?.snapshot?.(() => ({ x: G.me.pos.x, z: G.me.pos.z, yaw: G.me.yaw, me: G.me.id, more: G.save?.() })); G.saved = saved?.more;
  const plug = async () => { for (const p of PLUGINS) try { await (await import(`./${p}.js`)).default(G); } catch (err) { if (!/Failed to fetch|404|error loading/i.test(err.message)) console.error('plugin', p, err); } }, rest = async () => { for (const id of PARTS.slice(3)) await house.loadPart(id); G.emit('home'); };
  if (TEST) { await Promise.all([plug(), rest()]); }
  await renderer.compileAsync(scene, cam).catch(() => {}); renderer.render(scene, cam); $('bar').style.width = '100%'; $('load').classList.add('done'); canvas.focus();
  if (TEST) { self.ready = true; return; }
  plug(); rest(); if (saved?.x === undefined) intro();
  let last = performance.now(), avg = 16, tick = 0;
  renderer.setAnimationLoop(now => {
    const raw = now - last; last = now; const dt = min(.05, raw / 1000); step(dt, input.read(dt)); renderer.render(scene, cam);
    if (raw < 200) avg += (raw - avg) * .04; if (++tick % 90 === 0) { const q = min(devicePixelRatio || 1, 2); let d = dpr; if (avg > 24) { d = max(.65, dpr * .85); if (dpr < .7 && world.detail > .35) world.detail *= .75; } else if (avg < 14 && dpr < q) d = min(q, dpr * 1.1); if (abs(d - dpr) > .02) { dpr = d; renderer.setPixelRatio(dpr); size(); } }   // trades sharpness for smoothness on slow machines
  });
}
const boot = d => start(d).catch(e => { console.error(e); fail('Something stopped the game from starting. Reload the page to try again.'); });
self.claude?.hot?.ready ? self.claude.hot.ready(boot) : boot(self.claude?.hot?.data);
