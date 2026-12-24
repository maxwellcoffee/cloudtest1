import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { createWorld, height } from './world.js';
import { Walker } from './character.js';
import { createInput } from './input.js';
const { sin, cos, PI, min, max, exp, abs } = Math, damp = (a, b, k, dt) => a + (b - a) * (1 - exp(-k * dt)), wrap = a => Math.atan2(sin(a), cos(a)), $ = id => document.getElementById(id);
const canvas = $('view'), still = matchMedia('(prefers-reduced-motion: reduce)').matches, fail = t => { $('say').textContent = t; $('bar').parentElement.remove(); };

async function fetchBytes(url, onPart) {   // real progress; the response may carry no length, so the known size is the fallback
  const r = await fetch(url); if (!r.ok) throw new Error(url + ' ' + r.status); const total = +r.headers.get('content-length') || 20e6, rd = r.body.getReader(), parts = []; let n = 0;
  for (;;) { const { done, value } = await rd.read(); if (done) break; parts.push(value); n += value.length; onPart(min(1, n / total)); }
  return new Blob(parts).arrayBuffer();
}

async function start(saved) {
  let renderer; try { renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' }); } catch { return fail('This browser has 3D graphics turned off, so the desert can’t be shown.'); }
  let dpr = min(devicePixelRatio || 1, 2); renderer.setPixelRatio(dpr); renderer.toneMapping = THREE.AgXToneMapping; renderer.toneMappingExposure = 1.18; renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  const scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(46, 1, .08, 2600), world = createWorld(scene, renderer);
  const got = [0, 0], bar = (i, k) => { got[i] = k; $('bar').style.width = 47.5 * (got[0] + got[1]) + '%'; }, load = async (u, i) => new GLTFLoader().parseAsync(await fetchBytes(u, k => bar(i, k)), '');
  let glb; try { glb = await Promise.all([load('./him.glb', 0), load('./her.glb', 1)]); } catch (e) { console.error(e); return fail('The two walkers couldn’t be loaded. Check your connection and reload the page.'); }
  const him = new Walker(glb[0], scene, world), kn = glb[1].scene.userData.sash ?? glb[1].parser.json.scenes[0].extras?.sash ?? [.035, -.16, .98], V3 = (x, y, z) => new THREE.Vector3(x, y, z);
  const linen = new THREE.Color(.46, .265, .250), end = (dx, h) => ({ bone: 'spine04', w: .042, h, color: linen, pins: [0, 1, 2, 3].map(i => V3(kn[0] + dx + i * .009 - .013, kn[2] - .012, -kn[1] + .008 + .004 * (i % 2))) });
  const her = new Walker(glb[1], scene, world, { cloths: [end(-.012, .40), end(.016, .33)] }), pair = [him, her], input = createInput(canvas);
  for (const w of pair) w.onStep = (l, s, v) => { const k = min(1, .35 + v * .35); world.print(l.pos.x, l.pos.z, l.yaw + l.sg * .05, .75 + .25 * k, s === 'R', w === her ? .88 : 1); if (v > .5) world.puff(l.pos.x, l.pos.z, k * .8); };
  const GAP = .92; let sideOf = 1;   // which side of him she walks on
  const together = (x, z, yaw) => { him.reset(x + cos(yaw) * GAP / 2, z - sin(yaw) * GAP / 2, yaw); her.reset(x - cos(yaw) * GAP / 2, z + sin(yaw) * GAP / 2, yaw); sideOf = -1; }; together(saved?.x ?? 0, saved?.z ?? 0, saved?.yaw ?? .10);
  for (const w of pair) for (const s of 'LR') { const l = w.leg[s]; world.print(l.pos.x, l.pos.z, l.yaw, .7, s === 'R', w === her ? .88 : 1); }
  // one stick, two people: both answer it at once, and a soft pull keeps them side by side
  const lead = { pos: him.pos.clone(), vel: V3(), yaw: him.yaw, m: 0, j: 0 }, wa = V3(), wb = V3(), slot = V3(); let glance = 3, glT = 0, gl = 0, stuck = 0;
  function walkBoth(dt, wish, run, yaw) {
    const mag = Math.hypot(wish.x, wish.z), dx = her.pos.x - him.pos.x, dz = her.pos.z - him.pos.z, d = Math.hypot(dx, dz) || 1e-4; wa.copy(wish); wb.copy(wish);
    if (mag > .05) { const hx = wish.x / mag, hz = wish.z / mag, lat = dx * hz - dz * hx, fwd = dx * hx + dz * hz; if (abs(lat) > .30) sideOf = Math.sign(lat); const eL = sideOf * GAP - lat, eF = -fwd;   // lat: her offset to his left
      const k = min(1, d / 6) * .5 + .32, px = (hz * eL + hx * eF) * k, pz = (-hx * eL + hz * eF) * k; wb.x += px * .75; wb.z += pz * .75; wa.x -= px * .30; wa.z -= pz * .30; }
    else if (d > 1.7) { wb.set(-dx / d, 0, -dz / d).multiplyScalar(min(1, (d - 1.2) * .7)); } else { wa.set(0, 0, 0); wb.set(0, 0, 0); }
    if (d < .66) { const p = (.66 - d) * .5; him.pos.x -= dx / d * p; him.pos.z -= dz / d * p; her.pos.x += dx / d * p; her.pos.z += dz / d * p; }
    glance -= dt; if (glance < 0) { gl = Math.random() < .5 ? 1 : 2; if (Math.random() < .4) gl = 3; glT = 1.4 + Math.random() * 2.2; glance = glT + 2.5 + Math.random() * 6; } glT -= dt; const at = Math.atan2(dx, dz), on = b => glT > 0 && gl & b && d < 2.5;   // now and then they look at each other
    him.update(dt, wa, run || d > 3.2 && mag > .05 && false, on(1) ? at : yaw, on(1) ? .10 : 0); her.update(dt, wb, run || d > 3.4, on(2) ? at + PI : yaw, on(2) ? -.08 : 0);
    stuck = d > 9 ? stuck + dt : 0; if (stuck > 2.5) { const s = sin(lead.yaw), k = cos(lead.yaw); her.reset(him.pos.x - s * 1.6 + k * .5, him.pos.z - k * 1.6 - s * .5, him.yaw); stuck = 0; }   // never leaves her behind a boulder
    slot.addVectors(him.pos, her.pos).multiplyScalar(.5); lead.vel.addVectors(him.vel, her.vel).multiplyScalar(.5); lead.pos.copy(slot); lead.yaw = Math.atan2(sin(him.yaw) + sin(her.yaw), cos(him.yaw) + cos(her.yaw)); lead.m = (him.m + her.m) / 2; lead.j = (him.j + her.j) / 2; lead.y = (him.man.position.y + her.man.position.y) / 2; lead.gap = d;
  }

  // ---- over-the-shoulder camera on springs
  const c = { yaw: lead.yaw, pitch: .10, y2: lead.yaw, p2: .10, piv: lead.pos.clone(), v: new THREE.Vector3(), dist: 3.3, d: 3.3, sh: .42, t: 0, sl: 0 }, goal = new THREE.Vector3(), dir = new THREE.Vector3(), side = new THREE.Vector3(), tgt = new THREE.Vector3(), e = new THREE.Vector3(), tmp = new THREE.Vector3();
  const size = () => { const w = canvas.clientWidth, h = canvas.clientHeight; renderer.setSize(w, h, false); cam.aspect = w / h; cam.updateProjectionMatrix(); }; const ro = new ResizeObserver(size); ro.observe(canvas); size();
  const wish = new THREE.Vector3();
  function step(dt, i) {
    c.t += dt; c.yaw = wrap(c.yaw + i.lookX); c.pitch = min(.95, max(-.42, c.pitch + i.lookY));
    wish.set(sin(c.yaw) * i.y - cos(c.yaw) * i.x, 0, cos(c.yaw) * i.y + sin(c.yaw) * i.x); const mag = Math.hypot(i.x, i.y);
    if (mag > .1 && i.idleLook > 1.3) { const back = wrap(lead.yaw - c.yaw); if (abs(back) < 2.5) c.yaw = wrap(c.yaw + back * (1 - exp(-1.05 * dt))); c.pitch = damp(c.pitch, .10, .6, dt); }   // drifts back behind him
    walkBoth(dt, wish, i.run, c.yaw); world.update(dt, lead.pos);
    c.y2 = wrap(c.y2 + wrap(c.yaw - c.y2) * (1 - exp(-11 * dt))); c.p2 = damp(c.p2, c.pitch, 11, dt);
    const sx = sin(c.y2) * 2.2, sz = cos(c.y2) * 2.2; c.sl = damp(c.sl, .62 * Math.atan((height(lead.pos.x - sx, lead.pos.z - sz) - height(lead.pos.x + sx, lead.pos.z + sz)) / 4.4), 2.2, dt); const pt = c.p2 + c.sl;   // tilts with the slope
    goal.set(lead.pos.x, lead.y, lead.pos.z); const sub = max(1, Math.ceil(dt * 120)), h = dt / sub; for (let k = 0; k < sub; k++) { e.copy(goal).sub(c.piv).multiplyScalar(90).addScaledVector(c.v, -17).add(tgt.copy(lead.vel).multiplyScalar(13.5)); c.v.addScaledVector(e, h); c.piv.addScaledVector(c.v, h); }
    if (c.piv.distanceTo(goal) > 6) { c.piv.copy(goal); c.v.set(0, 0, 0); }
    const run = lead.j; c.dist = 3.25 + .25 * lead.m + .5 * run + min(1.6, max(0, lead.gap - 1.1) * .6) + (cam.aspect < .8 ? .9 : 0); dir.set(sin(c.y2) * cos(pt), -sin(pt), cos(c.y2) * cos(pt)); side.set(-cos(c.y2), 0, sin(c.y2));
    const n = still ? 0 : .5 + lead.m * .5, bx = n * (.010 * sin(c.t * .9) + .006 * sin(c.t * 2.3 + 1)), by = n * (.008 * sin(c.t * 1.1 + 2) + .010 * lead.m * sin(him.phase * 4 * PI)); const sh = cam.aspect < .8 ? .10 : c.sh;
    tgt.copy(c.piv).addScaledVector(side, sh + bx); tgt.y += 1.50 + by; let want = c.dist;
    e.copy(dir).negate(); const top = goal.y + 1.55; side.copy(tgt).sub(tmp.set(goal.x, top, goal.z)); const sl = side.length(), sh1 = world.hit(tmp, side.normalize(), sl + .15); if (sh1) tgt.copy(tmp).addScaledVector(side, max(0, sh1.d - .18));   // shoulder first, then straight back
    const h1 = world.hit(tgt, e, c.dist + .25); if (h1) want = max(.45, h1.d - .25);
    c.d = damp(c.d, want, want < c.d ? 22 : 2.5, dt); cam.position.copy(tgt).addScaledVector(dir, -c.d); const g = height(cam.position.x, cam.position.z) + .28; if (cam.position.y < g) cam.position.y = g;
    cam.lookAt(e.copy(tgt).addScaledVector(dir, 6)); cam.fov = damp(cam.fov, (cam.aspect < .8 ? 58 : 46) + 5 * run, 3, dt); cam.updateProjectionMatrix();
  }
  const zero = { x: 0, y: 0, run: false, lookX: 0, lookY: 0, idleLook: 9 }; for (let k = 0; k < 40; k++) step(1 / 60, zero);
  self.game = { H: height, step, hero: him, him, her, lead, together, cam, world, c, scene, renderer, render: () => renderer.render(scene, cam) };
  self.claude?.hot?.snapshot?.(() => ({ x: lead.pos.x, z: lead.pos.z, yaw: lead.yaw }));
  await renderer.compileAsync(scene, cam).catch(() => {}); renderer.render(scene, cam); $('bar').style.width = '100%'; $('load').classList.add('done'); canvas.focus();
  if (location.hash === '#test') { self.ready = true; return; }
  let last = performance.now(), avg = 16, tick = 0;
  renderer.setAnimationLoop(now => {
    const raw = now - last; last = now; const dt = min(.05, raw / 1000); step(dt, input.read(dt)); renderer.render(scene, cam);
    if (raw < 200) avg += (raw - avg) * .04; if (++tick % 90 === 0) { const q = min(devicePixelRatio || 1, 2); let d = dpr; if (avg > 24) { d = max(.65, dpr * .85); if (dpr < .7 && world.detail > .35) world.detail *= .75; } else if (avg < 14 && dpr < q) d = min(q, dpr * 1.1); if (abs(d - dpr) > .02) { dpr = d; renderer.setPixelRatio(dpr); size(); } }   // trades sharpness for smoothness on slow machines
  });
}
const boot = d => start(d).catch(e => { console.error(e); fail('Something stopped the desert from starting. Reload the page to try again.'); });
self.claude?.hot?.ready ? self.claude.hot.ready(boot) : boot(self.claude?.hot?.data);
