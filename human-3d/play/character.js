// Procedural locomotion: feet lock to the sand where they land, legs are solved with two-bone IK,
// pelvis, spine and arms follow the gait phase, speed, turning, slope and wind.
import * as THREE from 'three';
import { height, normalAt, smooth } from './world.js';
import { skin, eye } from './skin.js';
import { WIND, windAt } from './wind.js';
const { sin, cos, PI, abs, min, max, floor, hypot, sqrt, acos, exp } = Math, V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), Qn = () => new THREE.Quaternion();
const mix = (a, b, t) => a + (b - a) * t, clamp = (x, a, b) => min(b, max(a, x)), wrap = a => Math.atan2(sin(a), cos(a)), damp = (a, b, k, dt) => mix(a, b, 1 - exp(-k * dt));
const X = V(1, 0, 0), Y = V(0, 1, 0), Z = V(0, 0, 1);
// how a shoe stands on flat ground: the line under its heel and ball on which it rests gives the turn that lays it flat (flat), and where the ankle is then (up, on: metres above and before its place)
function sole_(root, l, a) {
  const n = 24, lo = new Array(n).fill(9), s = sin(l.splay), c = cos(l.splay), z = i => -.12 + (i + .5) * .015; root.traverse(o => { if (!o.isMesh || !/shoes/.test(o.name)) return; const p = o.geometry.attributes.position; for (let v = 0; v < p.count; v++) { if (p.getX(v) * l.sg < 0) continue; const i = floor(((p.getX(v) - a.x) * s + (p.getZ(v) - a.z) * c + .12) / .015); if (i >= 0 && i < n) lo[i] = min(lo[i], p.getY(v)); } });
  l.flat = 0; l.up = l.ankle; l.on = 0; for (let i = 0; i < n; i++) for (let j = i + 1; j < n; j++) { if (z(i) > .045 || z(j) < .045 || lo[i] > 1 || lo[j] > 1) continue; const k = (lo[j] - lo[i]) / (z(j) - z(i)); if (lo.some((y, q) => y < lo[i] + k * (z(q) - z(i)) - 1e-6)) continue; const t = Math.atan(k), h = l.ankle - lo[j], b = z(j); l.flat = clamp(-t, -.2, .2); l.up = h * cos(l.flat) - b * sin(l.flat); l.on = b - h * sin(l.flat) - b * cos(l.flat); }
}
// a rug or a mat on the floor, which height() does not know: how far its top lies above the floor at x, z
const MATS = { t: -9, list: [] }, _ray = new THREE.Raycaster(), _box = new THREE.Box3(), _hits = [];
function matAt(scene, x, z, y, now) {
  if (abs(now - MATS.t) > (MATS.list.length ? 30 : 3)) { MATS.t = now; MATS.list = []; scene.traverse(o => { if (o.isMesh && /(^|_)(rug|yogamat)(_|$)/.test(o.name)) { _box.setFromObject(o); MATS.list.push({ o, a: _box.min.clone(), b: _box.max.clone() }); } }); }
  let h = 0; for (const { o, a, b } of MATS.list) { if (x < a.x || x > b.x || z < a.z || z > b.z || abs(b.y - y) > .06) continue; _ray.set(_top.set(x, b.y + .02, z), _dn); _ray.far = .06; _hits.length = 0; o.raycast(_ray, _hits); for (const q of _hits) h = max(h, q.point.y - y); } return h;
}
const _top = V(), _dn = V(0, -1, 0);

export class Walker {
  constructor(gltf, scene, world, cfg = {}) {
    this.world = world; this.scene = scene; this.env = scene.environment; const man = this.man = new THREE.Group(), root = gltf.scene; man.add(root); scene.add(man); this.b = {}; this.base = {};
    root.traverse(o => { if (o.isBone) { this.b[o.name] = o; this.base[o.name] = { q: o.quaternion.clone().normalize(), p: o.position.clone() }; } });
    this.lid = root.userData.lid ?? [.27, .05]; this.eyeEnv = root.userData.eyeEnv ?? 1.3; this.hem = root.userData.hem ?? .05; this.shut = 0;   // how far the lids turn in a blink (per person); shut = 1 holds the eyes closed; hem: half the width over which a skirt passes from one thigh to the other
    this.black = !!root.userData.blackhair; this.materials(root); man.updateMatrixWorld(true);
    const at = n => man.worldToLocal(this.b[n].getWorldPosition(V())); this.at = at;
    this.leg = {}; for (const [s, sg] of [['L', 1], ['R', -1]]) { const h = at('upperleg01' + s), k = at('lowerleg01' + s), a = at('foot' + s); const fq = this.mq(this.b['foot' + s], Qn());
      const toe = at('toe2-1' + s), splay = Math.atan2(toe.x - a.x, toe.z - a.z); this.leg[s] = { sg, a: h.distanceTo(k), b: k.distanceTo(a), fq, splay, ankle: a.y, ball: hypot(toe.x - a.x, toe.z - a.z) + .015,
        pos: V(sg * .095, 0, 0), yaw: 0, from: V(), fromYaw: 0, to: V(), toYaw: 0, planted: true, w: 0, t: 0, dur: .4, pitch: 0, contact: false, order: null, heel: 0, hu: 0, ov: { w: 0, p: V(), q: Qn() }, pole: V(0, 0, 1), pw: 0 }; sole_(root, this.leg[s], a); }
    this.smiles = []; const lips_ = root.userData.lips ?? (root.userData.squint ? [.0225, 1.6590, 1.6606, -.166] : null); root.traverse(o => { const i = o.morphTargetDictionary?.smile; if (i !== undefined) this.smiles.push([o, i, lips_ ? closed_(o, i, lips_) : -1]); }); this.smile = null; this.grin = 0; this.grinT = 6; this.dart = V();   // smile: 0..1 on request, null: now and then by itself in a quiet moment
    this.rootBase = at('root'); this.pos = V(); this.vel = V(); this.yaw = 0; this.speed = 0; this.phase = 0; this.time = 0; this.turn = 0; this.acc = 0; this.pelY = 0; this.lean = V(); this.look = V(); this.blinkT = 2; this.moving = false; this.m = 0; this.j = 0;
    this.body = [0, 0, 0, 0, 0, 0]; this.go = this.face = this.pin = this.stance = null; this.drive = V(); this.lift = this.air = this.hop = 0; this.steps = false; this.course = 0; this.measure(); this.drape();   // hooks for moves.js, see act() below
    this.k = (this.leg.L.a + this.leg.L.b) / .86; this.phase0 = cfg.phase ?? 0; this.cloths = (cfg.cloths ?? []).map(c => new Cloth(scene, this, c)); this.findHair(); this.reset(0, 0, 0);
  }
  reset(x, z, yaw) { this.go = this.face = this.pin = null; this.onReset?.(); this.pos.set(x, height(x, z), z); this.yaw = this.course = yaw; for (const s of 'LR') { const l = this.leg[s]; this.home(l, l.pos); l.yaw = yaw; l.planted = true; l.order = null; } this.pelY = this.pos.y; this.speed = 0; this.vel.set(0, 0, 0); this.moving = false; }
  home(l, out, yaw = this.yaw) { const st = this.stance?.[l.sg > 0 ? 'L' : 'R'], x = st ? st[0] * this.k : l.sg * .098, z = st ? st[1] * this.k : l.sg * .035; out.set(this.pos.x + cos(yaw) * x + sin(yaw) * z, 0, this.pos.z - sin(yaw) * x + cos(yaw) * z); out.y = height(out.x, out.z); return out; }
  materials(root) {
    this.locks = new Locks(this, root);
    root.traverse(o => { if (!o.isMesh) return; o.castShadow = o.receiveShadow = true; o.frustumCulled = false; const n = o.material.name, m = o.material; m.envMap = this.env; m.envMapIntensity = 1.7; for (const k of ['map', 'normalMap']) if (m[k]) m[k].anisotropy = 8;
      if (n.includes('skin')) { skin(m, { env: this.env, mesh: o, outside: () => this.wind ?? 1, lines: !!root.userData.squint }); if (this.black) { m.normalScale.multiplyScalar(.86); const q = m.userData.skin; if (q?.uMicro) { m.userData.tune = { ...m.userData.tune, shade: 1.75 }; q.uMicro = { value: .58 }; q.uGrain = { value: .70 }; q.uGloss = { value: .62 }; q.uSpark = { value: .50 }; }   /* a matte skin: a bright room must not lie on her cheeks as white patches */ if (!n.includes('hands')) this.lidN = steady_(m, o, root, this); } else { const q = m.userData.skin; if (q?.uGloss) { q.uGloss = { value: 1.05 }; q.uSpark = { value: .28 }; q.uMicro = { value: .34 }; } inner_(m); his_(m, o, this); } }   // skin.js: light under the skin, pores, thin parts
      else if (n.includes('eye')) { o.material = new THREE.MeshPhysicalMaterial({ map: m.map, roughness: .35, clearcoat: 1, clearcoatRoughness: .02, envMap: this.env, envMapIntensity: this.eyeEnv }); eye(o.material, { mesh: o, clear: this.black, narrow: root.userData.squint ? () => Math.max(root.userData.squint * this.grin, .55 * smooth(.2, .7, this.lidC ?? 0)) : null }); if (this.black) { o.material.specularIntensity = .25; o.material.envMapIntensity = .16; window_(o.material, /R/.test(o.name.slice(3)) ? 1 : 0, o, this); } else ball_(o.material, o, this); o.castShadow = false; }
      else if (n.includes('hair')) { m.side = THREE.DoubleSide; m.roughness = .72; m.envMapIntensity = 1; if (n.includes('long')) { m.roughness = .48; m.envMapIntensity = .13; m.alphaTest = .36; m.transparent = false; m.alphaToCoverage = true; m.blending = THREE.CustomBlending; m.blendSrc = m.blendSrcAlpha = m.blendDstAlpha = THREE.OneFactor; m.blendDst = THREE.ZeroFactor; if (m.map) { strands(o.geometry); if (this.black) { m.map = cover_(m.map); m.defines = { ...m.defines, BLACK: 1 }; m.envMapIntensity = .07; m.roughness = .95; } m.onBeforeCompile = silk; m.customProgramCacheKey = () => 'silk'; if (this.black) (this.fringes ??= []).push(o); } } if (/brow|lash|beard/.test(o.name)) { o.castShadow = false; thin_(o, /brow/.test(o.name), this.black); } if (o.name.startsWith('haircap')) { const c = o.material = m.clone(); c.envMapIntensity = this.black ? .15 : o.name.startsWith('haircaptop') ? .62 : .50; c.roughness = 1; if (!this.black) under_(c); } }
      else if (n.includes('teeth') && this.black) { m.envMapIntensity = .5; m.roughness = 1; m.color.setRGB(1.5, 1., 1.); } else if (n.includes('teeth') && m.vertexColors) { m.envMapIntensity = .95; if (!this.black) mouth_(m, o, this); }   // modelled teeth: little sky gets into the mouth
      else if (/suit|sash|cami|trim/.test(n)) { m.side = THREE.DoubleSide; m.envMapIntensity = 1.35; m.roughness = .88; cloth_(m, o, this); } });
    root.traverse(o => { const r = o.isMesh && { rt_gold: .42, rt_hoop: .65, rt_pearl: 2.2, rt_silver: 4.7 }[o.material.name]; if (r) fade_(o, r); });
    for (const o of this.fringes ?? []) soft_(o, this);
    const curls = []; root.traverse(o => { if (o.isMesh && o.material.name.includes('longhair_curl')) { sides(o.geometry, { hairfront: .30, hairlong: 1, hairnape: .9, hairfall: 1, hairfine: .8, hairloose: .25, hairmop: .6 }[o.name] ?? 0); curls.push(o); this.sway ??= { value: V() }; o.material.onBeforeCompile = s => { silk(s); brown(s); s.uniforms.uSway = this.sway; }; o.material.alphaTest = .27; o.material.customProgramCacheKey = () => 'silk-brown'; } if (o.morphTargetDictionary?.shut !== undefined) (this.lids ??= []).push(o); });
    let q = null; for (const o of curls) { const view = R => { R.getCurrentViewport(uView.value); uHairX.value = R.toneMappingExposure; }; o.onBeforeRender = view; if (/under/.test(o.name)) continue;   // the outermost hairs are drawn a second time, blended: soft edges against sky and white walls
      if (!q) { q = o.material.clone(); q.name = o.material.name + '_soft'; q.envMap = o.material.envMap; q.defines = { ...o.material.defines, VEIL: 1 }; q.onBeforeCompile = o.material.onBeforeCompile; q.customProgramCacheKey = () => 'silk-brown-soft'; q.alphaToCoverage = false; q.alphaTest = 0; q.transparent = true; q.blending = THREE.NormalBlending; q.forceSinglePass = true; Object.defineProperty(q, 'depthWrite', { get: () => false, set() {} }); }
      if (!this.core) { const m = this.core = o.material.clone(); m.envMap = o.material.envMap; m.defines = { ...o.material.defines, CORE: 1 }; m.onBeforeCompile = o.material.onBeforeCompile; m.customProgramCacheKey = () => 'silk-brown-core'; m.alphaToCoverage = false; m.blending = THREE.NormalBlending; }
      const f = o.clone(); f.material = q; o.material = this.core; f.name = o.name + '_soft'; f.castShadow = false; f.renderOrder = 2; f.onBeforeRender = view; o.parent.add(f); }
  }
  // the skirt of a tunic or robe follows the thighs under it, so sitting and lunging don't push the trousers through the cloth
  drape() {
    let o = null; this.man.traverse(q => { if (q.isSkinnedMesh && /suit/.test(q.material.name)) o = q; }); if (!o) return; const g = o.geometry, P = g.attributes.position, J = g.attributes.skinIndex, W = g.attributes.skinWeight, n = P.count, ix = g.index, id = new Map(), par = new Int32Array(n), find = i => { while (par[i] !== i) i = par[i] = par[par[i]]; return i; };
    for (let i = 0; i < n; i++) { const k = `${Math.round(P.getX(i) * 4000)},${Math.round(P.getY(i) * 4000)},${Math.round(P.getZ(i) * 4000)}`; par[i] = i; if (id.has(k)) par[i] = id.get(k); else id.set(k, i); }
    for (let i = 0; i < ix.count; i += 3) { const a = find(ix.getX(i)), b = find(ix.getX(i + 1)), c = find(ix.getX(i + 2)); par[b] = a; par[find(c)] = a; }
    const lo = new Map(), hi = new Map(); for (let i = 0; i < n; i++) { const r = find(i), y = P.getY(i); lo.set(r, min(lo.get(r) ?? 9, y)); hi.set(r, max(hi.get(r) ?? -9, y)); }
    const hip = this.at('upperleg01L').y, sh = this.at('upperarm01L').y, bones = o.skeleton.bones, arm = bones.map(b => /arm|wrist|finger|clav|shoulder|meta/.test(b.name)), legs = [], skirt = []; for (let i = 0; i < n; i++) { const r = find(i), y = P.getY(i); if (hi.get(r) > sh - .1) { if (y < hip + .10 && !arm[J.getX(i)]) skirt.push(i); } else if (lo.get(r) < hip - .3 && y < hip + .12 && y > hip - .36) legs.push(i); } if (!legs.length || !skirt.length) return;
    const near = (x, y, z, sg) => { let b = -1, bd = 9; for (const j of legs) { const jx = P.getX(j); if (jx * sg < .012) continue; const dx = jx - x, dy = P.getY(j) - y, dz = P.getZ(j) - z, d = dx * dx + dy * dy + dz * dz; if (d < bd) { bd = d; b = j; } } return b; }, sum = new Map(), put = (j, k) => { if (k > 0) for (let q = 0; q < 4; q++) { const w = W.getComponent(j, q) * k, b = J.getComponent(j, q); if (w > 0) sum.set(b, (sum.get(b) ?? 0) + w); } };
    // hw: half the width over which the cloth passes from one thigh to the other; kk: how closely it follows them
    const lay = (hw, kk) => skirt.map(i => { const x = P.getX(i), y = P.getY(i), z = P.getZ(i), k = (1 - smooth(hip - .10, hip + .045, y)) * kk, l = smooth(-hw, hw, x); sum.clear(); put(i, 1 - k); const a = l > 0 ? near(max(x, .03), y, z, 1) : -1, b = l < 1 ? near(min(x, -.03), y, z, -1) : -1; if (a >= 0) put(a, k * l); if (b >= 0) put(b, k * (1 - l)); return [...sum]; });
    const set = (i, w) => { const t = w.sort((p, q) => q[1] - p[1]).slice(0, 4), s = t.reduce((p, q) => p + q[1], 0) || 1; for (let q = 0; q < 4; q++) { J.setComponent(i, q, t[q]?.[0] ?? 0); W.setComponent(i, q, (t[q]?.[1] ?? 0) / s); } }, tight = lay(.05, 1); if (!(this.hem > .05)) { skirt.forEach((i, n) => set(i, tight[n])); J.needsUpdate = W.needsUpdate = true; return; }
    // a loose shirt: its hem hangs almost level in a step, and lies on the thighs once they are raised to sit or crouch
    const loose = lay(this.hem, .4), A = V(), B = V(); let at = -1; const mixTo = f => { if (abs(f - at) < .02 && f % 1) return; if (f === at) return; at = f; skirt.forEach((i, n) => { const m = new Map(); for (const [b, w] of loose[n]) m.set(b, w * (1 - f)); for (const [b, w] of tight[n]) m.set(b, (m.get(b) ?? 0) + w * f); set(i, [...m]); }); J.needsUpdate = W.needsUpdate = true; };
    mixTo(0); o.onBeforeRender = () => { let up = 0; for (const s of 'LR') { this.mp(this.b['upperleg01' + s], A); this.mp(this.b['lowerleg01' + s], B).sub(A); up = max(up, Math.atan2(B.z, -B.y)); } mixTo(smooth(.55, .85, up)); };
  }
  // ---- model-space rotations on top of whatever the bone currently has
  mq(b, out) { out.copy(b.quaternion); for (let p = b.parent; p && p !== this.man; p = p.parent) out.premultiply(p.quaternion); return out; }
  add(name, axis, ang) { const b = this.b[name]; if (!b || abs(ang) < 1e-6) return; this.rotQ(b, _q.setFromAxisAngle(axis, ang)); }
  rotQ(b, r) { this.mq(b.parent, _p); b.quaternion.premultiply(_p).premultiply(r).premultiply(_p.invert()).normalize(); }
  setQ(b, q) { this.mq(b.parent, _p); b.quaternion.copy(q).premultiply(_p.invert()).normalize(); }
  mp(b, out) { out.set(0, 0, 0); for (let p = b; p && p !== this.man; p = p.parent) out.multiply(p.scale).applyQuaternion(p.quaternion).add(p.position); return out; }

  // ---- what moves.js uses. go {x,z,run}: walk there instead of where the stick says; face: keep turned to this yaw, stepping sideways if need be; pin {x,z,yaw,y}: held in place (a chair, a bed);
  // stance {L:[x,z,yaw],R:..}: where the feet stand; leg.order {x,z,yaw,dur,lift}: one step; body [x,y,z,pitch,roll,yaw]: pelvis offset; leg.ov: ankle placed by hand (body space); leg.pole/pw: knee direction
  measure() { const at = this.at, R = this.rest = {}, unit = (a, b) => b.clone().sub(a).normalize(), orth = (v, d) => v.clone().addScaledVector(d, -v.dot(d)).normalize(), put = (n, d, side) => { R[n] = { d, s: side, q: this.mq(this.b[n], Qn()), i: basis(d, side, Qn()).invert() }; };
    for (const s of 'LR') { const S = at('upperarm01' + s), E = at('lowerarm01' + s), W = at('wrist' + s), H = at('upperleg01' + s), K = at('lowerleg01' + s), A = at('foot' + s), u = unit(S, E), f = unit(E, W), t = unit(H, K), c = unit(K, A); for (const n of ['upperarm01', 'upperarm02']) put(n + s, u, orth(Z, u)); for (const n of ['lowerarm01', 'lowerarm02']) put(n + s, f, orth(Z, f)); for (const n of ['upperleg01', 'upperleg02']) put(n + s, t, orth(Z, t)); for (const n of ['lowerleg01', 'lowerleg02']) put(n + s, c, orth(Z, c));
      const k3 = at('finger3-1' + s), h = unit(W, k3), kn = orth(at('finger2-1' + s).sub(at('finger5-1' + s)), h), palm = kn.clone().multiplyScalar(-FIST[s]).cross(h).normalize(); R['hand' + s] = { f: h, k: kn, p: palm, len: W.distanceTo(k3), q: this.mq(this.b['wrist' + s], Qn()), i: basis(h, palm, Qn()).invert() }; }
    this.arm = { a: at('upperarm01L').distanceTo(at('lowerarm01L')), b: at('lowerarm01L').distanceTo(at('wristL')) }; this.shY = at('upperarm01L').y; this.headY = at('head').y; this.hipY = at('upperleg01L').y; }
  // turns a bone so it runs along dir with its hinge side toward side; k is its share of the twist
  aim(n, dir, side, k = 1) { const b = this.b[n], r = this.rest[n]; basis(dir, side, _q4).multiply(r.i).multiply(r.q); if (k < 1) { this.mq(b, _q3); _q2.copy(_q3).multiply(_q.copy(r.q).invert()); _a2.copy(r.d).applyQuaternion(_q2); _q3.premultiply(_q2.setFromUnitVectors(_a2, dir)); _q4.slerp(_q3, 1 - k); } this.setQ(b, _q4); }

  update(dt, wish, run, lookYaw, lookPitch = 0) {   // wish: desired world-space direction, length 0..1 (a little more to catch up)
    this.before?.(this, dt); const pin = this.pin, face = pin ? null : this.face; if (this.go) { wish = this.go; run = !!this.go.run; }
    this.time += dt; const T = this.time, want = min(1.35, hypot(wish.x, wish.z)), P = this.pos;
    // ---- steering: he turns first, then drives forward along his own heading
    let err = 0, target = 0; if (face !== null) { err = wrap(face - this.yaw); target = want * (run ? 2.4 : 1.15); } else if (want > .02) { err = wrap(Math.atan2(wish.x, wish.z) - this.yaw); target = want * (run ? 2.75 : 1.45); target *= clamp(1.15 - abs(err) / 2.1, .12, 1); }
    normalAt(P.x, P.z, _n); const grade = -(_n.x * sin(this.yaw) + _n.z * cos(this.yaw)) / _n.y; target *= clamp(1 - grade * .75, .5, 1.12);
    const maxTurn = mix(2.6, 3.4, this.m) - this.j * .6, tr = face !== null ? clamp(err * 8, -5, 5) : want > .02 ? clamp(err * 5.5, -maxTurn, maxTurn) : 0; this.turn = damp(this.turn, tr, 9, dt); this.yaw = wrap(this.yaw + this.turn * dt);
    const v0 = this.speed; this.speed = damp(this.speed, target, target > this.speed ? 3.2 : 4.6, dt); if (this.speed < .03 && target === 0) this.speed = 0; this.acc = damp(this.acc, (this.speed - v0) / max(dt, 1e-4), 6, dt);
    if (face !== null) { const w = max(want, 1e-4), k = 1 - exp(-6 * dt); this.vel.x += (wish.x / w * target - this.vel.x) * k; this.vel.z += (wish.z / w * target - this.vel.z) * k; this.speed = hypot(this.vel.x, this.vel.z); if (this.speed > .05) this.course = Math.atan2(this.vel.x, this.vel.z); }
    else { this.course = this.yaw; this.vel.set(sin(this.yaw), 0, cos(this.yaw)).multiplyScalar(this.speed); }
    P.addScaledVector(this.vel, dt).add(this.drive); this.drive.set(0, 0, 0); const cr = this.course, side = wrap(cr - this.yaw), along = cos(side);
    if (!pin) {
    for (const c of this.world.colliders) { const dx = P.x - c.x, dz = P.z - c.z, d = hypot(dx, dz), r = c.r + .3; if (d < r && d > 1e-4) { const k = r - d; P.x += dx / d * k; P.z += dz / d * k; const f = -(sin(this.yaw) * dx + cos(this.yaw) * dz) / d; if (f > 0) this.speed *= 1 - min(1, f * f * dt * 9); } }
    if (this.speed > .05) for (const hh of [.55, 1.35]) for (const an of [0, .7, -.7]) { _a.set(P.x, height(P.x, P.z) + hh, P.z); _b.set(sin(this.yaw + an), 0, cos(this.yaw + an)); const h = this.world.hit(_a, _b, .42);
      if (h) { const nl = hypot(h.n.x, h.n.z); if (nl < .25) continue; const nx = h.n.x / nl, nz = h.n.z / nl, into = -(_b.x * nx + _b.z * nz), k = (.42 - h.d) * max(0, into); P.x += nx * k; P.z += nz * k; const f = -(sin(this.yaw) * nx + cos(this.yaw) * nz); if (f > 0) this.speed *= 1 - min(1, f * f * dt * 9); } }
    this.world.resolve?.(P, .27, this);   // walls and furniture at home
    } else { P.x = pin.x; P.z = pin.z; this.yaw = pin.yaw; this.speed = this.turn = 0; this.vel.set(0, 0, 0); }
    const D = hypot(P.x, P.z - 60); if (D > 700) { P.x *= 700 / D; P.z = 60 + (P.z - 60) * 700 / D; }
    P.y = pin?.y ?? height(P.x, P.z); const v = this.speed, m = this.m = damp(this.m, smooth(.05, 1.1, v), 7, dt), j = this.j = damp(this.j, smooth(1.75, 2.5, v), 5, dt);

    // ---- gait clock
    const duty = mix(.62, .40, j), step = mix(.30 * this.k + .295 * v, .40 * this.k + .245 * v, j) * mix(1, this.k, .35) * (1 - .3 * abs(sin(side))), per = v > .05 ? clamp(2 * step / v, .66, 1.9) : 1.2, mv = !pin && (v > .16 || (target > .2 && v > .05));
    if (mv && !this.moving) this.phase = this.turn > 0 ? duty + .001 : (duty + .501) % 1;   // set off on the outside foot
    this.moving = mv; if (mv) this.phase = (this.phase + dt / per) % 1;
    const fw = _f.set(sin(this.yaw), 0, cos(this.yaw)); let swinging = 0; for (const s of 'LR') swinging += this.leg[s].planted ? 0 : 1;
    for (const [s, off] of [['L', 0], ['R', .5]]) {
      const l = this.leg[s], fp = (this.phase + 1 - off) % 1; l.fp = fp; l.contact = false;
      if (mv) {
        if (l.planted && fp >= duty && fp < .97) { l.planted = false; l.from.copy(l.pos); l.fromYaw = l.yaw; l.w = 0; l.lift = l.pitch; }
        if (!l.planted) { const w = fp >= duty ? (fp - duty) / (1 - duty) : 1; l.w = max(l.w, w); l.free = (1 - l.w) * (1 - duty) * per;
          const yw = this.yaw + this.turn * l.free * .8, ahead = v * l.free + v * duty * per * mix(.47, .36, j), wd = mix(face !== null ? .13 : .085, .055, j) * l.sg, cw = cr + this.turn * l.free * .8; l.to.set(P.x + sin(cw) * ahead + cos(yw) * wd, 0, P.z + cos(cw) * ahead - sin(yw) * wd); l.toYaw = yw; }
      } else {   // standing: finish the step, then shuffle only when a foot is out of place
        if (this.steps && l.planted && !l.order && l.ex > .06 && !swinging) { this.home(l, _a); l.order = { x: _a.x, z: _a.z, yaw: this.yaw + this.toe(l), dur: .22, lift: .05 }; }   // left behind by a long lunge: it follows
        if (l.planted && l.order?.wait > 0) l.order.wait -= dt; else if (l.planted && l.order) { l.planted = false; l.from.copy(l.pos); l.fromYaw = l.yaw; l.w = 0; l.lift = l.pitch; } else if (l.planted && !pin && !this.steps) { this.home(l, _a); const e = hypot(l.pos.x - _a.x, l.pos.z - _a.z) + abs(wrap(l.yaw - this.yaw - this.toe(l))) * .13; if (e > .085 && !swinging) { l.planted = false; swinging = 1; l.from.copy(l.pos); l.fromYaw = l.yaw; l.w = 0; l.lift = l.pitch; } }
        if (!l.planted) { const o = l.order; l.w += dt / (o?.dur ?? (this.stance ? .30 : .42)); if (o) { l.to.set(o.x, 0, o.z); l.toYaw = o.yaw; } else { this.home(l, l.to); l.toYaw = this.yaw + this.toe(l); } }
      }
      if (!l.planted) {
        const w = min(1, l.w), w1 = l.order ? w ** 1.5 : w, e = clamp(w1 - sin(2 * PI * w1) / (2 * PI) * .72, 0, 1); l.pos.lerpVectors(l.from, l.to, e); const g = height(l.pos.x, l.pos.z), far = hypot(l.to.x - l.from.x, l.to.z - l.from.z), lift = l.order?.lift ?? min(.05 + .05 * far, .14) + .10 * j;
        l.pos.y = g + lift * sin(PI * w ** .8) ** 1.25 * (1 - .25 * w); l.yaw = l.fromYaw + wrap(l.toYaw - l.fromYaw) * smooth(.1, .9, w); const amp = clamp(far / .9, 0, 1.15) * max(0, along);
        const up = mix(l.lift, 1.02 * amp + .35 * j, smooth(0, .22, w)); l.pitch = mix(up, -.36 * amp * (1 - .55 * j), smooth(.18, .86, w));
        if (l.w >= 1) { l.planted = true; l.contact = true; l.pos.copy(l.to); l.pos.y = height(l.to.x, l.to.z); l.yaw = l.toYaw; l.order = null; this.onStep?.(l, s, v); }
      } else if (mv) { const st = clamp(fp / duty, 0, 1); const hs = -.36 * max(0, along) * m * (1 - .55 * j) * (1 - smooth(0, .20, st)), to = mix(.88, .98, j) * m * smooth(.50, 1.04, st) ** 1.35; l.pitch = damp(l.pitch, hs + to, 34, dt); }
      else l.pitch = damp(l.pitch, l.heel, 9, dt);
    }
    this.pose(dt, lookYaw, lookPitch, v, m, j, duty, grade); this.soft(dt);
  }

  toe(l) { return this.stance?.[l.sg > 0 ? 'L' : 'R'][2] ?? 0; }

  pose(dt, lookYaw, lookPitch, v, m, j, duty, grade) {
    const B = this.b, T = this.time, P = this.pos, L = this.leg, ph = this.phase * 2 * PI; for (const n in this.base) if (!n.startsWith('hair')) { B[n].quaternion.copy(this.base[n].q); B[n].position.copy(this.base[n].p); }
    const br = sin(T * 2 * PI / mix(3.6, 1.9, m)), mid = duty / 2, g = m;                                        // breathing, mid-stance phase
    const bob = mix(.021 * cos(4 * PI * (this.phase - mid)), -.042 * cos(4 * PI * (this.phase - mid)), j) * g, sway = .026 * cos(2 * PI * (this.phase - mid)) * g * (1 - .5 * j) + (1 - g) * .012 * sin(T * .55);
    this.lean.x = damp(this.lean.x, clamp(this.turn * v * .045, -.13, .13), 5, dt); this.lean.z = damp(this.lean.z, .035 * g + .13 * j + clamp(this.acc * .028, -.09, .11) + clamp(grade * .32, -.12, .2), 5, dt);
    const calm = this.wind ?? 1, windF = calm * (WIND.x * sin(this.yaw) + WIND.z * cos(this.yaw)), windS = calm * (WIND.x * cos(this.yaw) - WIND.z * sin(this.yaw)), gust = .35 + .55 * windAt(P.x, P.z, undefined, _air).g;   // the same gust that bows the plants around them
    this.lift = this.man.position.y - this.pelY - this.air;   // someone (a trampoline, a swing) raised the body since the last frame
    this.pelY = this.pin ? damp(this.pelY, P.y, 14, dt) : P.y > this.pelY + .4 || P.y < this.pelY - .4 ? P.y : damp(this.pelY, min(P.y, (L.L.pos.y + L.R.pos.y) / 2 * .5 + P.y * .5), 14, dt);
    this.man.position.set(P.x, this.pelY + (this.air = this.hop), P.z); this.man.rotation.y = this.yaw;
    const side = cos(wrap(this.course - this.yaw)), O = this.body, held = O[1] < -.02 || !!this.pin; const pelvisYaw = .115 * side * cos(ph) * g * (1 + .35 * j), roll = -.055 * cos(2 * PI * (this.phase - mid)) * g;     // left foot strikes at 0
    let crouch = .012 + .020 * g + .035 * j; const rb = B.root;
    const setRoot = drop => { _a.set(this.rootBase.x + sway + O[0], this.rootBase.y - drop + bob + O[1], this.rootBase.z + this.lean.z * .10 + O[2]); this.mq(rb.parent, _p).invert(); this.mp(rb.parent, _b); rb.position.copy(_a.sub(_b).applyQuaternion(_p)); };
    this.add('root', Z, O[4]); this.add('root', X, O[3]); this.add('root', Y, O[5]);
    this.add('root', Y, -pelvisYaw); this.add('root', Z, roll - this.lean.x * .5); this.add('root', X, this.lean.z * .45);
    // ankle targets in model space
    for (const s of 'LR') {   // on the edge of a rug heel and ball stand at two heights
      const l = L[s], c = l.pos.x * 7 + l.pos.z * 13 + l.yaw; if (l.matAt === c && T < l.matT) continue; l.matAt = c; l.matT = T + 1; const fx = sin(l.yaw), fz = cos(l.yaw), g = height(l.pos.x, l.pos.z), at = d => matAt(this.scene, l.pos.x + fx * d, l.pos.z + fz * d, g, T), h = at(-.055), b = at(l.ball); l.matY = h + (b - h) * .055 / (l.ball + .055); l.matX = Math.atan2(b - h, l.ball + .055); }
    const ankles = () => { for (const s of 'LR') { const l = L[s]; normalAt(l.pos.x, l.pos.z, _n); const pitch = l.pitch + l.hu, pv = pitch >= 0 ? l.ball : -.055, yw = l.yaw - this.yaw + (l.sg * .05); l.q ??= Qn(); l.t3 ??= V();
      _q2.setFromUnitVectors(Y, _n.applyAxisAngle(Y, -this.yaw).lerp(Y, l.planted ? .1 : .6).normalize()); _q3.setFromAxisAngle(Y, yw - 0).premultiply(_q2); if (l.matX) _q3.multiply(_q4.setFromAxisAngle(X, -l.matX)); _q4.setFromAxisAngle(X, pitch); l.q.copy(_q3).multiply(_q4);
      _a.copy(l.pos).sub(this.man.position); _a.y += l.matY; _a.applyAxisAngle(Y, -this.yaw); _b.set(0, 0, pv).applyQuaternion(_q3); _c.set(0, l.up - mix(.003, .012, min(1, this.wind ?? 1)), l.on - pv).applyQuaternion(l.q); l.t3.copy(_a).add(_b).add(_c); l.q.multiply(_q4.setFromAxisAngle(X, -l.flat)); if (l.ov.w > 0) { l.t3.lerp(l.ov.p, l.ov.w); l.q.slerp(l.ov.q, l.ov.w); } } }; ankles();
    if (held || this.steps) { setRoot(crouch); for (const s of 'LR') { const l = L[s]; const short = l.planted && l.t3.z < this.rootBase.z + O[2] + .16 ? this.mp(B['upperleg01' + s], _a).distanceTo(l.t3) - (l.a + l.b) * .992 : 0; l.hu = clamp(damp(l.hu, max(0, l.hu + short / l.ball * 1.3 - (short < 0 ? .02 : 0)), short > 0 ? 45 : 14, dt), 0, 1.05); } ankles(); } else for (const s of 'LR') L[s].hu = damp(L[s].hu, 0, 12, dt);   // a leg at full stretch first lifts its heel
    setRoot(crouch); for (let i = 0; i < (this.pin ? 0 : this.steps ? 1 : 3); i++) { let ex = 0; for (const s of 'LR') { const l = L[s]; if (this.steps && !l.planted) continue; const d = this.mp(B['upperleg01' + s], _a).distanceTo(l.t3); ex = max(ex, d - (l.a + l.b) * .9965); } if (ex <= 0) break; crouch += min(ex * 1.12, this.steps ? .09 : 9); setRoot(crouch); }
    this.dropS = damp(this.dropS ?? crouch, crouch, crouch > (this.dropS ?? 0) ? 40 : 10, dt); setRoot(this.dropS); if (this.steps) for (const s of 'LR') { const l = L[s]; l.ex = l.planted ? this.mp(B['upperleg01' + s], _a).distanceTo(l.t3) - (l.a + l.b) : 0; }
    for (const s of 'LR') { const l = L[s], up = B['upperleg01' + s], lo = B['lowerleg01' + s], ft = B['foot' + s], H = this.mp(up, _h), K = this.mp(lo, _k); _d.copy(l.t3).sub(H); const d = clamp(_d.length(), held ? .16 : .35, (l.a + l.b) * .9985); _d.normalize();
      const ca = clamp((l.a * l.a + d * d - l.b * l.b) / (2 * l.a * d), -1, 1), sa = sqrt(1 - ca * ca), fy = wrap(l.yaw - this.yaw) * .55; _e.set(sin(fy) + l.sg * .07, 0, cos(fy)); if (l.pw > 0) _e.lerp(l.pole, l.pw); _e.addScaledVector(_d, -_e.dot(_d)).normalize();
      _g.copy(H).addScaledVector(_d, l.a * ca).addScaledVector(_e, l.a * sa); this.rotQ(up, _q.setFromUnitVectors(_a.copy(K).sub(H).normalize(), _b.copy(_g).sub(H).normalize()));
      if (l.pw > 0) { _a.copy(_g).sub(H).normalize(); _b.copy(_e).addScaledVector(_a, -_e.dot(_a)).normalize(); _h2.copy(_a); this.aim('upperleg01' + s, _h2, _b, .5 * l.pw); this.aim('upperleg02' + s, _h2, _b, l.pw); }
      this.mp(lo, K); const A = this.mp(ft, _c); _b.copy(H).addScaledVector(_d, d); this.rotQ(lo, _q.setFromUnitVectors(_a.copy(A).sub(K).normalize(), _b.sub(K).normalize()));
      if (l.pw > 0) { _h3.copy(_e).addScaledVector(_h2, -_e.dot(_h2)).normalize(); const cb = _b.dot(_h2), sb = -_b.dot(_h3); _a.copy(_h2).multiplyScalar(sb).addScaledVector(_h3, cb); _h3.copy(_b); _b.copy(_a).addScaledVector(_h3, -_a.dot(_h3)).normalize(); this.aim('lowerleg01' + s, _h3, _b, l.pw); }
      this.setQ(ft, _q.copy(l.q).multiply(l.fq)); const bend = l.planted && l.pitch > 0 ? -min(.62, l.pitch * .85) : 0; if (bend) { _a.set(1, 0, 0).applyQuaternion(l.q); for (const t of '12345') this.add(`toe${t}-1${s}`, _a, bend); } }
    // trunk: shoulders counter the hips, head stays level and looks where the camera looks
    const tw = pelvisYaw * 1.75; this.add('spine04', Y, tw * .35); this.add('spine03', Y, tw * .35); this.add('spine02', Y, tw * .35); this.add('spine04', Z, -roll * .6 + this.lean.x * -.25); this.add('spine02', Z, -roll * .55);
    this.add('spine03', X, this.lean.z * .5 - .008 * br + .015 * windF * -gust); this.add('spine01', X, .02 * j - .010 * br); this.add('spine03', Z, .022 * windS * gust);
    const lp = this.lookP = damp(this.lookP ?? 0, lookPitch, 4, dt), ly = clamp(wrap(lookYaw - this.yaw), -1.05, 1.05) * (abs(wrap(lookYaw - this.yaw)) > 2.3 ? 0 : 1); this.look.x = damp(this.look.x, this.black ? clamp(ly * .8 + this.turn * .10, -.62, .48) : ly * .8 + this.turn * .10, 4.5, dt);
    const hy = this.look.x - tw * .05; this.add('neck01', Y, hy * .2); this.add('neck02', Y, hy * .3 - .16); this.add('head', Y, hy * .5 - .02); this.add('neck02', X, -this.lean.z * .5 + .02); this.add('head', X, -this.lean.z * .45 + bob * .6 + .03 + lp); this.add('head', Z, this.lean.x * .6 - .02 * windS * gust);
    for (const s of 'LR') { const l = L[s], k = cos(ph + (l.sg > 0 ? PI : 0)), sw = mix(.40, .66, j) * g * clamp(v / 1.35, .35, 1.1), a = -k * sw + .05 * g - .05 * j; const lag = cos(ph + (l.sg > 0 ? PI : 0) - .45);
      this.add('clavicle' + s, Z, l.sg * (.012 * br + .02 * j)); this.add('clavicle' + s, Y, -k * .05 * g * 1); this.add('upperarm01' + s, X, a * .92 + this.lean.z * -.35); this.add('upperarm01' + s, Z, l.sg * (.05 * g + .10 * j)); this.add('upperarm01' + s, Y, -l.sg * .22 * j);
      const fl = -(.10 * g + .26 * g * max(0, lag) + j * (1.12 + .22 * lag)); _a.set(1, 0, 0).applyAxisAngle(Y, -l.sg * .28 * j); this.add('lowerarm01' + s, _a, fl); this.add('wrist' + s, X, -.10 * lag * g);
      const cu = (this.black ? .07 : .16) + .10 * g + .42 * j; _a.copy(this.mp(B['finger5-1' + s], _b)).sub(this.mp(B['finger2-1' + s], _c)).normalize(); _e.copy(_a); for (const f of '2345') for (const q of '123') this.add(`finger${f}-${q}${s}`, _e, FIST[s] * cu * (.8 + .1 * f)); }
    this.overlay?.(this, dt, lookYaw, lookPitch);   // moves.js layers sword work, sitting, reaching... on top of the gait
    // blinks
    this.blinkT -= dt; if (this.blinkT < -.26) this.blinkT = 1.6 + Math.random() * 3.6; const bt = -this.blinkT, c = max(this.shut, bt > 0 ? smooth(0, .07, bt) * (1 - smooth(this.lids ? .115 : .1, .26, bt)) : 0); if (!this.black && this.lids) for (const o of this.balls ??= (l => (this.man.traverse(o => { if (o.isMesh && /^eye(?!brow|lash)/.test(o.name)) l.push(o); }), l))([])) o.visible = c < .955, o.material.color && ((o.userData.c0 ??= o.material.color.clone()), o.material.color.copy(o.userData.c0).multiplyScalar(1 - .80 * smooth(.55, .92, c))); if (this.lidN) { this.lidN.value = c; const a = this.wind ?? 1; this.airN.value.set(1 - smooth(0, .4, a), smooth(.5, 1, a)); } const lb = this.lids ? 0 : c; for (const s of 'LR') this.mq(B.head, _q2), _a.set(1, 0, 0).applyQuaternion(_q3.copy(_q2).multiply(this.hq ??= this.headBase())), this.add('orbicularis03' + s, _a, this.lid[0] * lb + (this.lids ? 0 : this.black ? .015 + .040 * (1 - c) : .015)), this.add('orbicularis04' + s, _a, -this.lid[1] * lb); this.beam(dt, c);
    if (this.black && B.eyeL) { const d = this.dart; if ((d.z -= dt) < 0) { d.z = .7 + Math.random() * 2.6; d.x = (Math.random() - .5) * .07; d.y = (Math.random() - .5) * .035; }   // level gaze with small quick glances
      this.mq(B.head, _q2).multiply(this.hq); _a.set(0, 0, 1).applyQuaternion(_q2); const up = clamp(-Math.asin(clamp(_a.y, -1, 1)) - (this.lookP ?? 0) * .6, -.24, .24); _b.set(1, 0, 0).applyQuaternion(_q2); for (const s of 'LR') { this.add('eye' + s, _b, -up + d.y); this.add('eye' + s, Y, d.x); } }
    this.man.updateMatrixWorld(true);
  }
  // a face with a 'smile' shape: set walker.smile to 0..1 to ask for one (greeting, mirror, petting), or null to leave it to them: now and then a brief, smaller one while they stand at ease
  beam(dt, c) {
    const her = this.black; if (this.smiles.length) {
      this.grinT -= dt; if (her) { if (this.grinT < -4.5 || this.speed > .3) { this.grinT = 12 + Math.random() * 16; this.grinA = Math.random() < .35 ? .95 : .55; } } else if (this.grinT < -3.6) { this.grinT = 11 + Math.random() * 15; this.grinA = Math.random() < .4 ? .92 : .56; }
      const w = this.smile ?? (this.grinT < 0 && !this.shut && (her || (!this.stance && !this.go && this.m < .3)) ? this.grinA ?? (her ? .55 : .56) : her ? (this.shut ? 0 : .03) : this.stance ? 0 : .14 * (1 - this.shut)), k = this.grin = damp(this.grin, w, her ? 4.2 : w > this.grin ? 4.5 : 2.4, dt); if (this.beamN) this.beamN.value = k; { if (!this.bites) { this.bites = []; if (her) this.bites = teeth_(this.man); else this.man.traverse(o => { if (o.isMesh && /teeth/.test(o.material.name)) this.bites.push(o.material); }); } for (const m of this.bites) m.visible = k > (this.smiles[0]?.[2] >= 0 ? .58 : .22); }   /* behind closed lips the teeth are not drawn: from afar single white pixels of them came through */ for (const [o, i, q] of this.smiles) { const p = q >= 0 ? k * (her ? smooth(.56, .78, k) : smooth(.62, .90, k)) : k; o.morphTargetInfluences[i] = p; if (q >= 0) o.morphTargetInfluences[q] = k - p; }   // a small smile keeps the lips closed
      if (!this.lids && k > .002) for (const s of 'LR') { this.add('orbicularis04' + s, _a, -this.lid[1] * (her ? 1.7 : 1.5) * k * (1 - .8 * c)); this.add('orbicularis03' + s, _a, this.lid[0] * (her ? .085 - .040 * smooth(.56, .78, k) : .11) * k * (1 - c)); } }   // the eyes narrow with it
    if (this.lids) { this.lidC = c; const w = { shut: c, shutmid: 4 * c * (1 - c), shutsmile: c * this.grin }; for (const o of this.lids) for (const n in w) { const i = o.morphTargetDictionary[n]; if (i !== undefined) o.morphTargetInfluences[i] = w[n]; } }   // sculpted closed eyes: the lid slides over the eyeball, half-way and in a smile it has a shape of its own
  }
  headBase() { let q = this.base.head.q.clone(); for (let p = this.b.head.parent; p && p !== this.man; p = p.parent) q.premultiply(this.base[p.name]?.q ?? p.quaternion); return q.invert(); }

  capsules() { const pt = n => this.b[n].getWorldPosition(V()), k = this.k, cap = [[pt('root'), pt('spine03'), .150 * k], [pt('spine03'), pt('spine01'), .150 * k], [pt('spine01'), pt('neck02'), .075 * k]]; for (const s of 'LR') cap.push([pt('clavicle' + s), pt('upperarm01' + s), .068 * k], [pt('upperarm01' + s), pt('lowerarm01' + s), .062 * k], [pt('upperleg01' + s), pt('lowerleg01' + s), .105 * k]); return cap; }
  // short hair: only the tips give a little when the head moves
  tips(dt) {
    const s = this.sw ??= { p: this.b.head.getWorldPosition(V()), v: V(), x: V(), u: V() }, n = this.b.head.getWorldPosition(_a); if (dt <= 0) return; dt = min(dt, .04); _b.copy(n).sub(s.p).divideScalar(dt); s.p.copy(n); if (_b.length() > 9) { s.v.set(0, 0, 0); return; }
    _c.copy(_b).sub(s.v).divideScalar(dt).clampLength(0, 14); s.v.copy(_b); for (let i = 0; i < 2; i++) { const h = dt / 2; s.u.addScaledVector(_c, -.16 * h).addScaledVector(s.x, -190 * h).multiplyScalar(Math.exp(-9 * h)); s.x.addScaledVector(s.u, h); } s.x.clampLength(0, .0045); this.sway.value.copy(s.x);
  }
  soft(dt) { if (this.sway) this.tips(dt); if (dt <= 0 || !(this.cloths.length || this.chains.length)) return; const cap = this.capsules(); const own = this.black ? cap.concat([...'LR'].map(s => [this.b['wrist' + s].getWorldPosition(V()), this.b['finger3-2' + s].getWorldPosition(V()), .004])) : cap; for (const c of this.cloths) c.step(dt, this, own); this.hair(dt, cap.slice(0, 3).concat(cap.filter((_, i) => i > 2 && i % 3 === 0))); }
  // ---- long hair: heavy and settled. Each chain of bones keeps its styled shape, carried by the head at the roots and by the back and shoulders further down;
  //      the only freedom is a small, well damped lag when she speeds up, bounces or turns.
  findHair() {
    this.chains = []; if (!this.b.hair0_0) return; const inv = b => new THREE.Matrix4().copy(b.matrixWorld).invert(), hi = inv(this.b.head), si = inv(this.b.spine01), cap = this.hairCaps(this.capsules()), ro = this.black ? this.robe = robe_(this) : null;
    for (let j = 0; this.b[`hair${j}_0`]; j++) {
      const bones = []; for (let k = 0; this.b[`hair${j}_${k}`]; k++) bones.push(this.b[`hair${j}_${k}`]);
      const N = bones.length, rest = bones.map((b, k) => k + 1 < N ? bones[k + 1].position.clone() : V(0, bones[k].position.length() || .07, 0)), w = bones.map(b => b.getWorldPosition(V())); w.push(bones[N - 1].localToWorld(rest[N - 1].clone()));
      const rel = p => { const q = p.getWorldQuaternion(Qn()).invert(); return bones.map(b => q.clone().multiply(b.getWorldQuaternion(Qn()))); };
      this.chains.push({ qh: rel(this.b.head), qs: rel(this.b.spine01), bones, rest, dir: rest.map(r => r.clone().normalize()), len: rest.map(r => r.length()), hp: w.map(p => p.clone().applyMatrix4(hi)), sp: w.map(p => p.clone().applyMatrix4(si)), p: w.map(p => p.clone()), t: w.map(() => V()), v: w.map(() => V()), e: w.map(() => V()), u: w.map(() => V()), n: 0,
        R: cap.map(([a, b, r]) => w.map(p => min(r, segDist(p, a, b) * .96))), D: ro ? w.map(p => { ro.near(_a.copy(p).applyMatrix4(si)); return clamp(ro.d, .014, .045); }) : null });
    }
  }
  hairCaps(c) { return c.slice(0, 3).concat(c.filter((_, i) => i > 2 && i % 3 === 0)); }
  hair(dt, cap) {
    if (!this.chains.length) return; dt = max(dt, .001); const T = this.time, hm = this.b.head.matrixWorld, sm = this.b.spine01.matrixWorld, sub = max(1, Math.ceil(dt * 120)), h = dt / sub, W = 8.5, D = 2 * .8 * W, gale = .35 + 1.3 * windAt(this.pos.x, this.pos.z, undefined, _air).g;
    for (const c of this.chains) {
      const N = c.bones.length, P = c.p;
      for (let k = 0; k <= N; k++) {
        const s = k / N, lie = this.black ? .95 * smooth(.02, .60, s) : .88 * smooth(.12, .75, s); _a.copy(c.hp[k]).applyMatrix4(hm); _b.copy(c.sp[k]).applyMatrix4(sm); _a.lerp(_b, lie);   // where this point rests now
        const t = c.t[k], v = c.v[k], e = c.e[k], u = c.u[k]; if (!c.n || t.distanceToSquared(_a) > .25) { t.copy(_a); v.set(0, 0, 0); e.set(0, 0, 0); u.set(0, 0, 0); }
        _c.copy(_a).sub(t).divideScalar(dt); _d.copy(_c).sub(v).divideScalar(dt); const g = _d.length(); if (g > 25) _d.multiplyScalar(25 / g); v.copy(_c); t.copy(_a);
        for (let i = 0; i < sub; i++) { u.addScaledVector(_d, -h).addScaledVector(e, -W * W * h).multiplyScalar(1 / (1 + D * h)); e.addScaledVector(u, h); }
        if (!k) { P[0].copy(_a); continue; }
        const L = this.black ? .032 : .045, M = this.black ? .24 : .34, m = M * s * sqrt(s) / (1 + e.length() * M / L), br = (this.black ? 0 : .0022) * gale * (this.wind ?? 1) * s * s * sin(T * .9 + c.hp[0].x * 25); P[k].copy(_a).addScaledVector(e, m); P[k].x += WIND.x * br; P[k].z += WIND.z * br;
        for (let i = 0; i < cap.length; i++) { const [a, b] = cap[i], R = c.R[i][k]; _d.copy(b).sub(a); _e.copy(P[k]).sub(a); _e.addScaledVector(_d, -clamp(_e.dot(_d) / _d.lengthSq(), 0, 1)); const q = _e.length(); if (q < R) P[k].addScaledVector(_e, R / (q || 1e-5) - 1); }
        _d.copy(P[k]).sub(P[k - 1]); if (this.black) { const l = c.len[k - 1]; _e.copy(c.hp[k]).sub(c.hp[k - 1]).transformDirection(hm); _f.copy(c.sp[k]).sub(c.sp[k - 1]).transformDirection(sm); _e.lerp(_f, .97 * smooth(0, .5, s)).normalize(); _d.multiplyScalar(.45).addScaledVector(_e, .8 * l); }   // each piece runs as it was combed, the pull toward its place is soft: turning the head lets a lock slide over the shoulder, never fold
        P[k].copy(P[k - 1]).addScaledVector(_d, c.len[k - 1] / (_d.length() || 1e-5));
        if (c.D) for (let i = 0; i < 5; i++) { this.robe.near(_e.copy(P[k]).applyMatrix4(_m.copy(sm).invert())); const q = c.D[k] - this.robe.d; if (q < .0005) break; P[k].addScaledVector(_f.copy(this.robe.n).transformDirection(sm), q); _d.copy(P[k]).sub(P[k - 1]); P[k].copy(P[k - 1]).addScaledVector(_d, c.len[k - 1] / (_d.length() || 1e-5)); }   // it slides over shoulder and collar, never through them
      }
      c.n++;
      if (this.black) { this.b.head.getWorldQuaternion(_q3); this.b.spine01.getWorldQuaternion(_q4); for (let k = 0; k < N; k++) { const b = c.bones[k]; if (k && c.len[k] < .012) { b.quaternion.copy(this.base[b.name].q); b.updateWorldMatrix(false, false); continue; }   // each piece is turned about its length as much as the back it lies on: a lock is not wrung by the head, it slides
        _q.copy(_q3).multiply(c.qh[k]).slerp(_q2.copy(_q4).multiply(c.qs[k]), .97 * smooth(0, .5, (k + .5) / N)); _a.copy(c.dir[k]).applyQuaternion(_q); _b.copy(P[k + 1]).sub(P[k]).normalize(); _q.premultiply(_q2.setFromUnitVectors(_a, _b)); b.quaternion.copy(b.parent.getWorldQuaternion(_q2).invert()).multiply(_q); b.updateWorldMatrix(false, false); } continue; }
      for (let k = 0; k < N; k++) { const b = c.bones[k]; b.quaternion.copy(this.base[b.name].q); b.updateWorldMatrix(false, false); _b.copy(P[k + 1]).sub(b.getWorldPosition(_c)).normalize(); b.getWorldQuaternion(_q).invert(); _b.applyQuaternion(_q); b.quaternion.multiply(_q2.setFromUnitVectors(c.dir[k], _b)); b.updateWorldMatrix(false, false); }
    }
  }
}

// ---- a strip of Verlet cloth pinned to a bone (sash ends)
class Cloth {
  constructor(scene, me, { bone, pins, w, h, cols = 4, rows = 12, color, wind = 1 }) {
    this.W = cols; this.H = rows; this.sx = w / (cols - 1); this.sy = h / (rows - 1); this.wind = wind; this.bone = me.b[bone]; me.man.updateMatrixWorld(true); this.pins = pins.map(p => this.bone.worldToLocal(me.man.localToWorld(p.clone()))); this.t = 0;
    const g = new THREE.PlaneGeometry(1, 1, cols - 1, rows - 1), o = this.mesh = new THREE.Mesh(g, new THREE.MeshStandardMaterial({ color, side: THREE.DoubleSide, roughness: .95, envMap: me.env, envMapIntensity: 1.35 })); cloth_(o.material, o, me, [w * 1e3, h * 1e3]); o.castShadow = o.receiveShadow = true; o.frustumCulled = false; scene.add(o);
  }
  step(dt, me, cap) {
    const { W, H, sx, sy, bone, pins } = this, N = W * H, h = 1 / 120, T = me.time; bone.localToWorld(_a.copy(pins[0])); const A = windAt(_a.x, _a.z, undefined, _air), calm = me.black, gu = this.wind * (me.wind ?? 1) * (calm ? .3 : 1), keep = calm ? .975 : .994, ux = A.x * gu, uz = A.z * gu;
    if (!this.p || hypot(this.p[0] - _a.x, this.p[2] - _a.z) > 1.5) { this.p = new Float32Array(N * 3); for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) { bone.localToWorld(_a.copy(pins[x])); this.p.set([_a.x, _a.y - y * sy, _a.z], (y * W + x) * 3); } this.o = this.p.slice(); }
    const p = this.p, o = this.o; this.t = min(this.t + dt, 5 * h);
    while (this.t >= h) { this.t -= h;
      for (let i = W; i < N; i++) { const k = i * 3, ph = p[k] * 9 + p[k + 1] * 11 + p[k + 2] * 9 - T * 9, tu = 1 + 1.1 * sin(ph), vx = (p[k] - o[k]) / h, vy = (p[k + 1] - o[k + 1]) / h, vz = (p[k + 2] - o[k + 2]) / h; o[k] = p[k]; o[k + 1] = p[k + 1]; o[k + 2] = p[k + 2]; p[k] += vx * h * keep + (ux * tu - vx) * 1.4 * h * h; p[k + 1] += vy * h * keep + (-9.8 - vy * 1.2) * h * h; p[k + 2] += vz * h * keep + (uz * tu - vz) * 1.4 * h * h; }
      for (let i = 0; i < W; i++) { bone.localToWorld(_a.copy(pins[i])); p[i * 3] = o[i * 3] = _a.x; p[i * 3 + 1] = o[i * 3 + 1] = _a.y; p[i * 3 + 2] = o[i * 3 + 2] = _a.z; }
      const link = (a, b, r, k) => { a *= 3; b *= 3; const dx = p[b] - p[a], dy = p[b + 1] - p[a + 1], dz = p[b + 2] - p[a + 2], d = sqrt(dx * dx + dy * dy + dz * dz) || 1e-5, wa = a < W * 3 ? 0 : 1, wb = b < W * 3 ? 0 : 1; if (!(wa + wb)) return; const f = (d - r) / d * k / (wa + wb); p[a] += dx * f * wa; p[a + 1] += dy * f * wa; p[a + 2] += dz * f * wa; p[b] -= dx * f * wb; p[b + 1] -= dy * f * wb; p[b + 2] -= dz * f * wb; };
      for (let it = 0; it < 6; it++) { for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) { const i = y * W + x; if (y) link(i - W, i, sy, 1); if (x) link(i - 1, i, sx, .9); if (x && y) { link(i - W - 1, i, hypot(sx, sy), .3); link(i - W, i - 1, hypot(sx, sy), .3); } if (y > 1) link(i - 2 * W, i, 2 * sy, .08); }
        for (const [a, b, r0] of cap) { const r = r0 + (me.black ? .046 - .026 * min(1, me.speed * 1.5) : .02); _d.copy(b).sub(a); const L2 = _d.lengthSq(); for (let i = W; i < N; i++) { const k = i * 3, t = clamp(((p[k] - a.x) * _d.x + (p[k + 1] - a.y) * _d.y + (p[k + 2] - a.z) * _d.z) / L2, 0, 1), dx = p[k] - a.x - _d.x * t, dy = p[k + 1] - a.y - _d.y * t, dz = p[k + 2] - a.z - _d.z * t, q = dx * dx + dy * dy + dz * dz; if (q < r * r) { const f = r / sqrt(q || 1e-9) - 1; p[k] += dx * f; p[k + 1] += dy * f; p[k + 2] += dz * f; } } }
        if (calm && !me.pin) for (let i = W; i < N; i++) { const k = i * 3, j = (i % W) * 3, dx = p[k] - p[j], dz = p[k + 2] - p[j + 2], q = hypot(dx, dz), L = (i / W | 0) * sy, lim = .006 + .37 * L; if (q > lim) { const f = lim / q; p[k] = p[j] + dx * f; p[k + 2] = p[j + 2] + dz * f; } p[k + 1] = min(p[k + 1], p[j + 1] - .86 * L); } }
    }
    this.mesh.geometry.attributes.position.array.set(p); this.mesh.geometry.attributes.position.needsUpdate = true; this.mesh.geometry.computeVertexNormals();
  }
}
function inner_(m) {
  const f = m.onBeforeCompile, key = m.customProgramCacheKey?.() ?? ''; m.customProgramCacheKey = () => key + 'inner'; m.onBeforeCompile = function (s, r) { f.call(this, s, r);
    // a sliver of skin seen exactly from its edge (ear, throat, inside of the mouth) has no depth to rely on: it came through the face as dots
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nflat varying vec3 vFlat;').replace('#include <fog_vertex>', '#include <fog_vertex>\nvFlat=vec3(mvPosition.z,projectionMatrix[2][2],abs(projectionMatrix[0][2])+abs(projectionMatrix[1][2])>1e-5?0.:projectionMatrix[3][2]);');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nflat varying vec3 vFlat;').replace('#include <map_fragment>', 'if(vFlat.z!=0.&&abs(-vFlat.z/(gl_FragCoord.z*2.-1.+vFlat.y)-vFlat.x)>.035)discard;\n#include <map_fragment>'); };
}
// neck, shoulders and chest with the robe on them as a few hundred small patches, fixed to the upper back; the inner side of the cloth does not count, or the lapel would pull the hair under itself. near(p): d = how far p lies outside of them, n = which way is out
function robe_(me) {
  const si = me.b.spine01.matrixWorld.clone().invert(), hi = me.at('neck02').y, lo = me.at('upperarm01L').y - .36, cell = new Map(), v = V(), n = V(); me.man.traverse(o => { if (!o.isSkinnedMesh || !/suit|skin|cami/.test(o.material.name) || /hand/.test(o.material.name)) return; const N = o.geometry.attributes.normal, S = o.skeleton.bones.map(b => /lowerarm|wrist|finger|upperarm02/.test(b.name)), J = o.geometry.attributes.skinIndex;
    for (let i = 0; i < N.count; i++) { o.getVertexPosition(i, v); if (v.y < lo || v.y > hi || S[J.getX(i)]) continue; v.applyMatrix4(o.matrixWorld).applyMatrix4(si); n.fromBufferAttribute(N, i).transformDirection(o.matrixWorld).transformDirection(si); if (n.x * v.x * .6 + n.y * .07 + n.z * (v.z - .025) < 0) continue; const k = v.toArray().map(q => Math.round(q / .016)).join(), c = cell.get(k) ?? cell.set(k, [0, 0, 0, 0, 0, 0, 0]).get(k); c[0] += v.x; c[1] += v.y; c[2] += v.z; c[3] += n.x; c[4] += n.y; c[5] += n.z; c[6]++; } });
  const l = []; for (const c of cell.values()) { const q = hypot(c[3], c[4], c[5]); if (q > .5 * c[6]) l.push(c[0] / c[6], c[1] / c[6], c[2] / c[6], c[3] / q, c[4] / q, c[5] / q); } const A = new Float32Array(l), out = { d: 9, n: V(), size: l.length / 6 };
  out.near = p => { let best = 9; for (let i = 0; i < A.length; i += 6) { const x = p.x - A[i], y = p.y - A[i + 1], z = p.z - A[i + 2], q = x * x + y * y + z * z; if (q < best) best = q; } const lim = best * 2.2 + 2e-4; let W = 0, d = 0; out.n.set(0, 0, 0);
    for (let i = 0; i < A.length; i += 6) { const x = p.x - A[i], y = p.y - A[i + 1], z = p.z - A[i + 2], q = x * x + y * y + z * z; if (q > lim) continue; const w = (1 - q / lim) ** 2; W += w; d += w * (x * A[i + 3] + y * A[i + 4] + z * A[i + 5]); out.n.x += w * A[i + 3]; out.n.y += w * A[i + 4]; out.n.z += w * A[i + 5]; }
    if (best > .01 || !W) { out.d = 9; return; } out.d = d / W; out.n.normalize(); }; return out;
}
const segDist = (p, a, b) => { const d = b.clone().sub(a), q = p.clone().sub(a); return q.addScaledVector(d, -clamp(q.dot(d) / d.lengthSq(), 0, 1)).length(); };
// closing lids turn a long way; the skin around them keeps catching the light as the face does
// the same smile with the lips closed (hers comes with the file): both lips follow one line whose ends rise; cheeks and lids as in the open one
function closed_(o, i, [hw, st, mc, my, , ]) {
  if (o.morphTargetDictionary.smileclosed !== undefined) return o.morphTargetDictionary.smileclosed;
  const g = o.geometry, P = g.attributes.position, A = g.morphAttributes, D = A.position[i], N = A.normal?.[i], p = new Float32Array(P.count * 3), n = new Float32Array(P.count * 3);
  for (let v = 0; v < P.count; v++) { const dx = D.getX(v), dy = D.getY(v), dz = D.getZ(v); if (!dx && !dy && !dz) continue; const ax = abs(P.getX(v)), y = P.getY(v), u = min(1, ax / hw), e = abs(y - st - (mc - st) * u ** 1.6), w = exp(-((max(ax - hw, 0) / .015) ** 2)) * (1 - smooth(.005, .019, e)) * smooth(-my - .055, -my - .030, P.getZ(v)), c = .0056 * u * u + .0003;
    p[v * 3] = dx * .72; p[v * 3 + 1] = w * c + (1 - w) * dy * .8; p[v * 3 + 2] = dz * .72; if (N) { const q = .75 * (1 - .8 * w); n[v * 3] = N.getX(v) * q; n[v * 3 + 1] = N.getY(v) * q; n[v * 3 + 2] = N.getZ(v) * q; } }
  A.position.push(new THREE.BufferAttribute(p, 3)); if (N) A.normal.push(new THREE.BufferAttribute(n, 3)); const k = A.position.length - 1; o.morphTargetDictionary.smileclosed = k; o.morphTargetInfluences[k] = 0; return k;
}
function teeth_(man) { const l = []; man.traverse(o => { if (o.isMesh && /teeth|bite/.test(o.material.name)) { l.push(o.material); const m = o.material, f = m.onBeforeCompile, x = { value: 1 }, b = o.onBeforeRender; if (m.userData.lit) return; m.userData.lit = 1; o.onBeforeRender = function (R, ...a) { x.value = R.toneMappingExposure; b.call(this, R, ...a); };
  m.customProgramCacheKey = () => 'teeth-lit' + /bite/.test(m.name); m.onBeforeCompile = function (s, r) { f.call(this, s, r); s.uniforms.uExpo = x; s.fragmentShader = s.fragmentShader.replace('#include <clearcoat_normal_fragment_begin>', '{ vec3 e=cross(dFdx(vViewPosition),dFdy(vViewPosition));if(!(abs(dot(e,vViewPosition))>.16*length(e)*length(vViewPosition)))discard; }\n#include <clearcoat_normal_fragment_begin>');   /* a surface seen exactly from its edge has no depth to rely on: gums and teeth came through lips and chin as dark dots */ for (const [k, v] of [['vertexShader', ['color_pars_vertex', 'normal_pars_vertex']], ['fragmentShader', ['color_pars_fragment', 'normal_pars_fragment']]]) for (const c of v) s[k] = s[k].replace(`#include <${c}>`, THREE.ShaderChunk[c].replace(/varying vec/g, 'centroid varying vec'));   /* or colours run past the thin sides of a tooth and leave dark dots */ if (/bite/.test(m.name)) s.vertexShader = s.vertexShader.replace('#include <beginnormal_vertex>', '#include <beginnormal_vertex>\nif(objectNormal.z>-.2)objectNormal=normalize(mix(objectNormal,normalize(vec3(position.x*34.,objectNormal.y,1.)),.62));');   /* a row of single teeth, but lit as one gentle arch: no grey stripe beside every edge */ s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nuniform float uExpo;').replace('#include <opaque_fragment>', `{ float q=dot(outgoingLight,vec3(.3,.55,.15))*uExpo/max(dot(diffuseColor.rgb,vec3(.3333)),.02);outgoingLight*=mix(1.,pow(max(1.,1.6/max(q,.05)),.55),smoothstep(1.25,1.7,uExpo));${/bite/.test(m.name) ? 'vec3 R=reflect(-normalize(vViewPosition),normal);vec2 p=(R.xy-vec2(-.26,.14))/vec2(.24,.34);outgoingLight+=dot(reflectedLight.directDiffuse+reflectedLight.indirectDiffuse,vec3(.3333))*.30*exp(-dot(p,p))*step(0.,R.z)*smoothstep(.45,.72,diffuseColor.g)*vec3(1.03,1.,.93);outgoingLight-=(reflectedLight.directSpecular+reflectedLight.indirectSpecular)*mix(1.,.85,smoothstep(.02,.09,diffuseColor.g));' : ''} }   // in a dim room they get the same help as her skin\n#include <opaque_fragment>`); }; m.needsUpdate = true; } }); return l; }
// cotton in the light of the desert and of the house. Outdoors the shade is lit by warm sand and pale rock as much as by the sky, so a colour stays itself there; the edge between sun and shade is soft and follows the
// folds, not the coarse picture the shadows are kept in; the baked relief gives the folds, the weave is woven here, at the size of real thread, and goes when it gets finer than the pixels
const CLOTH = { him: { fold: [1.25, 2.1], room: [15, .62], shade: 2.1, weave: 1, dye: [.018, .009] }, her: { fold: [1.5, 1.5], room: [10, .5], shade: .80, weave: .8, dye: [0, 0] } };
function cloth_(m, o, me, size = null) {   // size: width and length in mm of a strip that moves by its vertices
  const K = CLOTH[me.black ? 'her' : 'him'], u = { uRoom: { value: 0 }, uExpo: { value: 1 }, uCloth: { value: new THREE.Vector4(K.shade, K.room[0], K.room[1], K.weave) }, uDye: { value: new THREE.Vector2(...K.dye) }, uFold: { value: new THREE.Vector2(...K.fold) } }, f = m.onBeforeCompile, before = o.onBeforeRender;
  o.onBeforeRender = function (R, ...a) { before.call(this, R, ...a); u.uRoom.value = 1 - smooth(0, .4, me.wind ?? 1); u.uExpo.value = R.toneMappingExposure; }; m.userData.cloth = K;
  m.customProgramCacheKey = () => 'cloth' + !!m.normalMap + (size ?? ''); m.onBeforeCompile = function (s, r) { f.call(this, s, r); Object.assign(s.uniforms, u); const put = (k, a, b) => { if (!s[k].includes(a)) console.warn('cloth_: not found', a.slice(0, 50)); s[k] = s[k].replace(a, () => b); }, V = 'vertexShader', F = 'fragmentShader';
    put(V, '#include <common>', '#include <common>\nvarying vec3 vLoom,vLoomN;'); put(V, '#include <uv_vertex>', '#include <uv_vertex>\n' + (size ? `vLoom=vec3(uv*vec2(${size.map(v => v.toFixed(1))}),0.);vLoomN=vec3(0.,0.,1.);` : 'vLoom=position*1e3;vLoomN=normal;'));
    put(F, '#include <common>', `#include <common>
varying vec3 vLoom,vLoomN;uniform float uRoom,uExpo;uniform vec4 uCloth;uniform vec2 uDye,uFold;vec3 clN;
float clR(vec2 p){return fract(sin(dot(p,vec2(12.9898,78.233)))*43758.5453);}
float clV(vec2 p){vec2 i=floor(p),f=fract(p);f*=f*(3.-2.*f);return mix(mix(clR(i),clR(i+vec2(1.,0.)),f.x),mix(clR(i+vec2(0.,1.)),clR(i+vec2(1.,1.)),f.x),f.y);}
vec3 clWeave(vec2 p){   // height of the threads, how thick this thread is, wear
  vec2 q=p/1.15,i=floor(q),c=q-i-.5;float over=mod(i.x+i.y,2.)<.5?1.:-1.,wx=.5+.5*clV(vec2(i.x*.37,p.y*.045)),wy=.5+.5*clV(vec2(p.x*.045,i.y*.41+9.));
  float a=(1.-4.*c.x*c.x)*(.5+.5*over*cos(c.y*3.1416))*wx,b=(1.-4.*c.y*c.y)*(.5-.5*over*cos(c.x*3.1416))*wy;return vec3(max(a,b),over>0.?wx:wy,clV(p*.09)*.6+clV(p*.31+4.)*.4);}`);
    put(F, '#include <lights_physical_pars_fragment>', `#include <lights_physical_pars_fragment>
void RE_Direct_Cloth(const in IncidentLight dl,const in vec3 P,const in vec3 N,const in vec3 V,const in vec3 cN,const in PhysicalMaterial m,inout ReflectedLight R){
  float u=mix(dot(clN,dl.direction),dot(N,dl.direction),.80),t=clamp(u+.20,0.,.40),d=t*t/.80+max(u-.20,0.);vec3 E=dl.color*d;
  R.directDiffuse+=E*BRDF_Lambert(m.diffuseColor)*(1.+.35*pow(1.-saturate(dot(N,V)),3.));R.directSpecular+=E*BRDF_GGX(dl.direction,V,N,m)*.45;
}
#undef RE_Direct
#define RE_Direct RE_Direct_Cloth`);
    put(F, '#include <shadowmap_pars_fragment>', '#include <shadowmap_pars_fragment>\n#if defined( USE_SHADOWMAP ) && NUM_DIR_LIGHT_SHADOWS > 0\nuniform mat4 directionalShadowMatrix[ NUM_DIR_LIGHT_SHADOWS ];\n#endif');
    put(F, '#include <lights_fragment_begin>', 'clN=nonPerturbedNormal;\n' + THREE.ShaderChunk.lights_fragment_begin.replace(/getShadow\( directionalShadowMap[^;]*vDirectionalShadowCoord\[ i \] \)/, g => '.25 * ( ' + [[.9, .35], [-.35, .9], [-.9, -.35], [.35, -.9]].map(([x, y]) => g.replace('vDirectionalShadowCoord[ i ]', `( vDirectionalShadowCoord[ i ] + vec4( vec2( ${x.toFixed(2)}, ${y.toFixed(2)} ) * 1.9 / directionalLightShadow.shadowMapSize, -mix( .040, .012, smoothstep( .05, .50, dot( clN, directLight.direction ) ) ) * length( vec3( directionalShadowMatrix[ i ][ 0 ].z, directionalShadowMatrix[ i ][ 1 ].z, directionalShadowMatrix[ i ][ 2 ].z ) ), 0. ) )`)).join(' + ') + ' )'));
    if (m.normalMap) put(F, '#include <normal_fragment_maps>', THREE.ShaderChunk.normal_fragment_maps.replace('texture2D( normalMap, vNormalMapUv )', 'texture2D( normalMap, vNormalMapUv, 1.6 )').replace('mapN.xy *= normalScale;', 'mapN.xy*=normalScale*mix(uFold.x,uFold.y,uRoom);mapN.xy/=1.+.55*length(mapN.xy);'));
    put(F, '#include <lights_physical_fragment>', `{ vec3 a=abs(vLoomN);vec2 p=a.x>max(a.z,a.y)*1.2?vLoom.zy:a.y>a.z*1.2?vLoom.xz:vLoom.xy;float px=max(length(dFdx(p)),length(dFdy(p))),near=smoothstep(.62,.22,px)*uCloth.w,mid=smoothstep(3.2,.8,px);vec3 w=clWeave(p);
  float h=w.x*.16*near;vec3 X=dFdx(-vViewPosition)*1e3,Y=dFdy(-vViewPosition)*1e3,r1=cross(Y,normal),r2=cross(normal,X);float dt=dot(X,r1)*faceDirection;vec3 g=sign(dt)*(dFdx(h)*r1+dFdy(h)*r2);vec3 vd=normalize(vViewPosition);float nv=dot(normal,vd);g*=smoothstep(.12,.35,nv);if(abs(dt)>1e-9)normal=normalize(abs(dt)*normal-g);normal=normalize(normal+vd*max(0.,.12-dot(normal,vd)));   // cloth that turns away at an outline must not flash

  diffuseColor.rgb*=1.+near*(.55*(w.x-.62)+.35*(w.y-.75))+mid*.26*(w.z-.5);diffuseColor.gb+=diffuseColor.r*uDye*smoothstep(.03,.0,diffuseColor.g/max(diffuseColor.r,1e-3)-.02); }
#include <lights_physical_fragment>`);
    put(F, '#include <lights_fragment_maps>', `#include <lights_fragment_maps>
{ const vec3 Y=vec3(.2126,.7152,.0722);vec3 up=normalize((viewMatrix*vec4(0.,1.,0.,0.)).xyz);float h=.5+.5*dot(normal,up);
  vec3 tint=mix(mix(vec3(1.11,.99,.86),vec3(.97,1.,1.04),smoothstep(.15,.95,h)),vec3(1.03,.995,.97),uRoom);float w=mix(.88,.60,uRoom);
  iblIrradiance=mix(iblIrradiance,dot(iblIrradiance,Y)*tint,w);irradiance=mix(irradiance,dot(irradiance,Y)*tint,w);radiance=mix(radiance,dot(radiance,Y)*tint,w);
  float q=dot(iblIrradiance+irradiance,Y)*uExpo,key=clamp(dot(normal,normalize(vec3(-.50,.62,.60))),0.,1.),k=mix(uCloth.x*(.72+.42*(.35*h+.65*key)),pow(max(1.,uCloth.y/max(q,.03*uCloth.y)),uCloth.z)*(.42+.80*key*key),uRoom);   // even light from all sides hides every fold: the side towards window and sky gets more of it
  iblIrradiance*=k;irradiance*=k; }`); };
  m.needsUpdate = true;
}
// in the sun every lock throws a fine, soft shadow on forehead, temples and ears. The shadow map of the world is far too coarse for that: near the camera the hair is drawn once more as the sun sees it, into a small picture of its own (how much light gets through; the head hides the hair behind it)
const LOCKS = { size: 512, half: .185, dark: .72, near: [2.6, 4.6] };
class Locks {
  constructor(me, root) {
    this.me = me; this.scene = new THREE.Scene(); this.scene.matrixWorldAutoUpdate = true; this.pairs = []; this.u = { tLocks: { value: null }, uLocksM: { value: new THREE.Matrix4() }, uLocksK: { value: 0 } }; this.sunAt = V(); this.toHead = new THREE.Matrix4(); this.age = 0;
    const add = (o, m, k) => { const c = o.isSkinnedMesh ? new THREE.SkinnedMesh(o.geometry, m) : new THREE.Mesh(o.geometry, m); if (o.isSkinnedMesh) c.bind(o.skeleton, o.bindMatrix); c.morphTargetInfluences = o.morphTargetInfluences; c.matrixAutoUpdate = false; c.frustumCulled = false; c.renderOrder = k; this.scene.add(c); this.pairs.push([o, c]); }, of = new Map();
    root.traverse(o => { if (!o.isMesh || /_soft$/.test(o.name)) return; const n = o.material.name; if (/skin/.test(n) && !/hands/.test(n)) add(o, new THREE.MeshBasicMaterial({ colorWrite: false, polygonOffset: true, polygonOffsetFactor: 2, polygonOffsetUnits: 4 }), 0);
      else if (/hair/.test(n) && o.material.map && !/brow|lash|beard|cap/.test(o.name)) { const t = o.material.map; if (!of.has(t)) of.set(t, new THREE.MeshBasicMaterial({ map: t, side: THREE.DoubleSide, transparent: true, depthWrite: false, forceSinglePass: true, blending: THREE.CustomBlending, blendSrc: THREE.ZeroFactor, blendDst: THREE.OneMinusSrcAlphaFactor })); add(o, of.get(t), 1); } });
    this.cam = new THREE.OrthographicCamera(-LOCKS.half, LOCKS.half, LOCKS.half, -LOCKS.half, 0, .9);
  }
  draw(R, scene, cam) {
    const h = this.me.b.head, k = this.u.uLocksK; if (!h || !scene.isScene || scene === this.scene) return; const f = cam.matrixWorld.elements, at = _lk.set(0, .10, .02).applyMatrix4(h.matrixWorld);
    k.value = LOCKS.dark * smooth(.3, .9, this.me.wind ?? 1) * smooth(LOCKS.near[1], LOCKS.near[0], hypot(at.x - f[12], at.y - f[13], at.z - f[14]) * 1.9 / cam.projectionMatrix.elements[5] * 1.4); if (k.value < .01) { k.value = 0; return; }
    if (!this.sun) { scene.traverse(o => { if (o.isDirectionalLight && o.castShadow) this.sun = o; }); if (!this.sun) { k.value = 0; return; } }
    const d = _ld.setFromMatrixPosition(this.sun.matrixWorld).sub(_lt.setFromMatrixPosition(this.sun.target.matrixWorld)).normalize(); _ln.copy(d).transformDirection(_li.copy(h.matrixWorld).invert()); if (this.rt && this.sunAt.distanceToSquared(_ln) < 1.5e-4 && ++this.age < 14) { this.u.uLocksM.value.multiplyMatrices(this.toHead, _li); return; } this.sunAt.copy(_ln); this.age = 0;   // it turns with the head: drawn anew only when the sun comes from elsewhere or the hair had time to swing
    if (!this.rt) { this.rt = new THREE.WebGLRenderTarget(LOCKS.size, LOCKS.size, { generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter, samples: 4 }); this.u.tLocks.value = this.rt.texture; }
    const c = this.cam; c.position.copy(at).addScaledVector(d, .45); c.up.set(0, abs(d.y) > .95 ? 0 : 1, abs(d.y) > .95 ? 1 : 0); c.lookAt(at); c.updateMatrixWorld(); this.u.uLocksM.value.set(.5, 0, 0, .5, 0, .5, 0, .5, 0, 0, .5, .5, 0, 0, 0, 1).multiply(c.projectionMatrix).multiply(c.matrixWorldInverse); this.toHead.multiplyMatrices(this.u.uLocksM.value, h.matrixWorld);
    for (const [o, q] of this.pairs) { q.matrix.copy(o.matrixWorld); q.matrixWorldNeedsUpdate = true; q.visible = o.visible; }
    const rt = R.getRenderTarget(), face = R.getActiveCubeFace(), mip = R.getActiveMipmapLevel(), auto = R.shadowMap.autoUpdate, need = R.shadowMap.needsUpdate, a = R.getClearAlpha(), clear = R.autoClear; R.getClearColor(_lc); R.shadowMap.autoUpdate = R.shadowMap.needsUpdate = false; R.autoClear = true; R.setClearColor(0xffffff, 1); R.setRenderTarget(this.rt); R.render(this.scene, c);
    R.setRenderTarget(rt, face, mip); R.setClearColor(_lc, a); R.autoClear = clear; R.shadowMap.autoUpdate = auto; R.shadowMap.needsUpdate = need;
  }
  patch(s) { Object.assign(s.uniforms, this.u); s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nuniform mat4 uLocksM;varying vec2 vLocks;').replace('#include <fog_vertex>', '#include <fog_vertex>\nvLocks=(uLocksM*modelMatrix*vec4(transformed,1.)).xy;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>
uniform sampler2D tLocks;uniform float uLocksK;varying vec2 vLocks;
float locks_(){ float e=max(abs(vLocks.x-.5),abs(vLocks.y-.5));if(uLocksK<=0.||e>.495)return 1.;float t=0.;for(int i=0;i<4;i++)t+=.25*texture2D(tLocks,vLocks+vec2(i<2?-.0019:.0019,(i&1)==0?-.0019:.0019),.6).r;return 1.-uLocksK*(1.-t)*smoothstep(.495,.37,e); }   // fades out before the edge of the picture: no straight end across her collarbone`); }
}
const _lk = V(), _ld = V(), _lt = V(), _ln = V(), _li = new THREE.Matrix4(), _lc = new THREE.Color();
// his skin in the light of the game: indoors the light from all around is evened out and lifted where it is low (a fair face in a white room), the relief is quiet and fades with the distance, and the edge of a shadow is wide and soft
// skin in the shade of a house or a rock: the open sky and the sunlit sand in front of it light it from all sides, more than a picture of the horizon knows, the sand from below and warm; so it is for faces turned away from the sun. out: how far outdoors; k: how much more light; c: its colour
const LEE = (out, k, c) => `{ float s=1.-skFar;\n#if NUM_DIR_LIGHTS > 0\ns=max(s,smoothstep(.20,-.55,dot((viewMatrix*vec4(uFront,0.)).xyz,directionalLights[0].direction)));\n#endif\ns*=(1.-skLit)*${out};float b=clamp(.30-.75*dot(N,normalize((viewMatrix*vec4(0.,1.,0.,0.)).xyz)),0.,1.);E*=mix(vec3(1.),vec3(${c})*(1.+${k}+.60*b),s);skO=mix(skO,1.,s*(.22+.40*b)); }\n`;
const HIS = { fill: 9.5, lift: .5, tint: .62, ease: [.34, .72], open: [.45, .22], blur: 2.6 };
function his_(m, o, me) {
  const u = { uFront: { value: V(0, 0, 1) }, uRoom: { value: 0 }, uExpo: { value: 1 }, uFill: { value: new THREE.Vector3(HIS.fill, HIS.lift, HIS.tint) } }, q = m.userData.skin, f = m.onBeforeCompile, key = m.customProgramCacheKey?.() ?? '', c = V(), before = o.onBeforeRender;
  o.onBeforeRender = function (R, S, cam, ...a) { before.call(this, R, S, cam, ...a); me.locks.draw(R, S, cam); const w = smooth(0, .4, me.wind ?? 1), h = me.b.head; u.uRoom.value = uIn.value = 1 - w; u.uFront.value.set(sin(me.yaw), 0, cos(me.yaw)); u.uExpo.value = R.toneMappingExposure; if (q?.uEase && h) { c.setFromMatrixPosition(h.matrixWorld); const e = cam.matrixWorld.elements, d = hypot(c.x - e[12], c.y - e[13], c.z - e[14]) * 1.9 / cam.projectionMatrix.elements[5] * 1.9; q.uEase.value = (HIS.ease[0] + (HIS.ease[1] - HIS.ease[0]) * w) * (1 - .65 * smooth(.7, 3.2, d)); q.uOpen.value = HIS.open[0] + (HIS.open[1] - HIS.open[0]) * w; } };
  m.customProgramCacheKey = () => key + 'his'; m.onBeforeCompile = function (s, r) { f.call(this, s, r); Object.assign(s.uniforms, u); if (s.fragmentShader.includes('varying vec3 vRest')) s.fragmentShader = s.fragmentShader.replace('#include <normal_fragment_maps>', '#include <normal_fragment_maps>\n{ float mm=length(vec2(dFdx(vRest.y),dFdy(vRest.y))),u=abs(vRest.x)/24.,y=(vRest.y-1659.-1.6*pow(min(u,1.),1.6))/max(1.1,.6*mm);diffuseColor.rgb*=1.-vec3(.42,.50,.50)*smoothstep(.45,1.5,mm)*exp(-y*y)*smoothstep(1.05,.75,u)*step(130.,vRest.z); }   // the line between the lips, too thin for the picture of his skin from a few metres off'); const e = 'vec3 ao=skO/(1.-(1.-skO)*min(m.diffuseColor*.95,vec3(.62)));', put = (a, b) => { if (!s.fragmentShader.includes(a)) console.warn('his_: not found', a.slice(0, 50)); s.fragmentShader = s.fragmentShader.replace(a, b); };
    put('void RE_Direct_Skin(', 'float skFar=1.;uniform vec3 uFront;uniform float uRoom,uExpo;uniform vec3 uFill;\nvoid RE_Direct_Skin(');
    put(e, `{ float q=dot(E,vec3(.2126,.7152,.0722));E=mix(E,q*mix(vec3(1.09,.98,.92),vec3(1.035,.985,1.03),uRoom),mix(.80,uFill.z,uRoom));q*=uExpo;E*=mix(1.,pow(max(1.,uFill.x/max(q,.03*uFill.x)),uFill.y),uRoom); }
` + LEE('(1.-uRoom)', '.50', '.96,1.,1.04') + e);
    put('R.directDiffuse+=dl.color*E*BRDF_Lambert(m.diffuseColor);', 'R.directDiffuse+=mix(dl.color,dot(dl.color,vec3(.2126,.7152,.0722))*vec3(1.10,.965,1.0),.34)*mix(.74,1.,uRoom)*E*BRDF_Lambert(m.diffuseColor);');   // the low yellow sun does not turn fair skin into beige
    s.fragmentShader = s.fragmentShader.replace(/skS = (\( directLight\.visible && receiveShadow \) \? )(getShadow\( directionalShadowMap[^;]*?\)) : 1\.0;/, (_, a, g) => { const T = [[0, 0], [1, .3], [-.3, 1], [-1, -.3], [.3, -1], [.5, .62], [-.62, .5], [-.5, -.62], [.62, -.5]], at = ([x, y]) => g.replace(/vDirectionalShadowCoord\[ (\w+) \]/, (c, i) => `( vDirectionalShadowCoord[ ${i} ] + vec4( vec2(${x.toFixed(2)},${y.toFixed(2)}) * ${HIS.blur.toFixed(2)} / directionalLightShadow.shadowMapSize, -.00009, 0. ) )`); return `skS = ${a}${(1 / T.length).toFixed(5)} * ( ${T.map(at).join(' + ')} ) : 1.0; skS *= locks_();\n#ifndef SKIN_LITE\nskFar = ${a}${g.replace(/vDirectionalShadowCoord\[ (\w+) \]/, (c, i) => `( vDirectionalShadowCoord[ ${i} ] - vec4( 0., 0., .55 * length( vec3( directionalShadowMatrix[ ${i} ][ 0 ].z, directionalShadowMatrix[ ${i} ][ 1 ].z, directionalShadowMatrix[ ${i} ][ 2 ].z ) ), 0. ) )`)} : 1.0;\n#endif\n`; }); me.locks.patch(s); if (s.fragmentShader.includes('varying float vDeep')) s.fragmentShader = s.fragmentShader.replace('#include <opaque_fragment>', 'if(vDeep>.02&&vRest.z>120.)outgoingLight=mix(outgoingLight,dot(outgoingLight,vec3(.3,.55,.15))*vec3(1.75,.80,.68),smoothstep(.02,.35,vDeep));   // the inner rim of the lips is moist and red, not grey\n#include <opaque_fragment>'); };
}
// his eyeballs: lids and brow shade them softly (skin.js), so the shadow map only says whether house or tree stand before the sun; in a room they get the same help as the skin around them; the wet white mirrors a window as a soft light, not as bars
// his mouth: only the teeth are wet and mirror the sky, the hollow behind them stays a dark, warm red; indoors the teeth get the help his skin gets
function mouth_(m, o, me) {
  const u = { uRoom: { value: 0 } }, before = o.onBeforeRender; o.onBeforeRender = function (...a) { before.apply(this, a); u.uRoom.value = 1 - smooth(0, .4, me.wind ?? 1); }; m.customProgramCacheKey = () => 'mouth-his';
  m.onBeforeCompile = s => { Object.assign(s.uniforms, u); s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nuniform float uRoom;').replace('#include <opaque_fragment>', '{ float k=smoothstep(.06,.30,vColor.g),l;vec3 d=reflectedLight.directDiffuse+reflectedLight.indirectDiffuse;l=dot(d,vec3(.3,.55,.15));d=mix(l*normalize(vColor.rgb*vec3(1.4,.80,.60)+1e-4)*1.75,mix(d,l*mix(vec3(1.75,.86,.46),vec3(1.25,.975,.72),smoothstep(.12,.50,vColor.g)),.9),k);outgoingLight=(d+k*(reflectedLight.directSpecular+reflectedLight.indirectSpecular))*mix(1.,mix(1.09,3.2,uRoom),k); }\n#include <opaque_fragment>'); };
}
function ball_(m, o, me) {
  const u = { uRoom: { value: 0 }, uExpo: { value: 1 } }, f = m.onBeforeCompile, before = o.onBeforeRender; o.onBeforeRender = function (R, ...a) { before.call(this, R, ...a); u.uRoom.value = 1 - smooth(0, .4, me.wind ?? 1); u.uExpo.value = R.toneMappingExposure; };
  m.customProgramCacheKey = () => 'eye-his'; m.onBeforeCompile = function (s, r) { f.call(this, s, r); Object.assign(s.uniforms, u); const put = (a, b) => { if (!s.fragmentShader.includes(a)) console.warn('ball_: not found', a.slice(0, 50)); s.fragmentShader = s.fragmentShader.replace(a, () => b); };
    put('#include <common>', '#include <common>\nuniform float uRoom,uExpo;'); put('#include <shadowmap_pars_fragment>', '#include <shadowmap_pars_fragment>\n#if defined( USE_SHADOWMAP ) && NUM_DIR_LIGHT_SHADOWS > 0\nuniform mat4 directionalShadowMatrix[ NUM_DIR_LIGHT_SHADOWS ];\n#endif');
    put('#include <lights_fragment_begin>', THREE.ShaderChunk.lights_fragment_begin.replace(/getShadow\( directionalShadowMap[^;]*vDirectionalShadowCoord\[ i \] \)/, g => '(.80*' + g.replace('vDirectionalShadowCoord[ i ]', '( vDirectionalShadowCoord[ i ] - vec4( 0., 0., .045 * length( vec3( directionalShadowMatrix[ i ][ 0 ].z, directionalShadowMatrix[ i ][ 1 ].z, directionalShadowMatrix[ i ][ 2 ].z ) ), 0. ) )') + ')'));
    put('#include <lights_fragment_maps>', THREE.ShaderChunk.lights_fragment_maps.replace('getIBLIrradiance( geometryNormal )', 'getIBLIrradiance( normalize( geometryNormal * .45 + ax * .55 ) )'));
    put('material.specularF90*=1.-iris;', 'material.specularF90*=1.-iris;\n#ifdef USE_CLEARCOAT\nmaterial.clearcoatRoughness=mix(.26,.05,iris);material.clearcoat*=mix(.55,1.,iris);\n#endif');
    put('#include <opaque_fragment>', '{ float q=dot(reflectedLight.directDiffuse+reflectedLight.indirectDiffuse,vec3(.3333))/max(dot(diffuseColor.rgb,vec3(.3333)),.002)*uExpo;outgoingLight*=mix(1.,pow(max(1.,.62/max(q,.05)),.7),uRoom);float d=dot(reflectedLight.directDiffuse,vec3(.3333)),k=d/(d+dot(reflectedLight.indirectDiffuse,vec3(.3333))+1e-5);\n#if NUM_DIR_LIGHTS > 0\nk*=smoothstep(.12,.45,1.-directionalLights[0].color.b/max(directionalLights[0].color.r,1e-4));\n#endif\noutgoingLight*=mix(vec3(1.),vec3(.97,.96,1.26),k);\nfloat mm=max(length(dFdx(vBall)),length(dFdy(vBall))),far=smoothstep(.45,1.5,mm),r=length(vBall.xy);outgoingLight=min(outgoingLight,vec3(1.-.7*far)/uExpo);outgoingLight*=1.-far*max(.62*smoothstep(7.4,5.2,r),mix(.26,.64,smoothstep(.5,4.2,vBall.y)));outgoingLight+=far*.16/uExpo*exp(-dot(vBall.xy-vec2(-1.6,1.4),vBall.xy-vec2(-1.6,1.4))/5.)*step(0.,vBall.z); }   // yellow sun does not turn grey-blue into green; from afar pupil, rim and lashes are finer than the pixels: what is left of the eye darkens as they would darken it\n#include <opaque_fragment>'); };
}
const FILL = '11.0';
function steady_(m, o, root, this_) {
  const E = []; root.traverse(e => { if (e.isMesh && /^eye/.test(e.name)) { e.geometry.computeBoundingBox(); E.push(e.geometry.boundingBox.getCenter(V())); } }); const u = { uFront: { value: V(0, 0, 1) }, uAir: { value: new THREE.Vector2() }, uExpo: { value: 1 }, uShut: { value: 0 }, uBeam: { value: 0 }, uLids: { value: [E[0] ?? V(), E[1] ?? V()] }, uHead: { value: o.skeleton.bones.findIndex(b => b.name === 'head') } }, f = m.onBeforeCompile, key = m.customProgramCacheKey?.() ?? '';
  { const before = o.onBeforeRender; o.onBeforeRender = function (R, S, cam, ...a) { u.uExpo.value = R.toneMappingExposure; u.uFront.value.set(sin(this_.yaw), 0, cos(this_.yaw)); before.call(this, R, S, cam, ...a); this_.locks.draw(R, S, cam); }; }
  m.customProgramCacheKey = () => key + 'steady'; m.onBeforeCompile = function (s, r) { f.call(this, s, r); Object.assign(s.uniforms, u); s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nuniform float uShut;uniform vec3 uLids[2];uniform int uHead;varying vec3 vCorner;').replace('#include <uv_vertex>', '#include <uv_vertex>\nvCorner=vec3((abs(position.x)-abs(uLids[0].x))*1e3,(position.y-uLids[0].y)*1e3,(position.z-uLids[0].z)*1e3);').replace('#include <skinnormal_vertex>', `#include <skinnormal_vertex>
#ifdef USE_SKINNING
{ float q=.85*uShut*smoothstep(.030,.018,min(distance(position,uLids[0]),distance(position,uLids[1])));objectNormal=normalize(mix(objectNormal,mat3(bindMatrixInverse*getBoneMatrix(float(uHead))*bindMatrix)*normal,q));vSkin.z=mix(mix(vSkin.z,1.,.5),.92,min(1.,q*1.15)); }   // the occlusion counts hair cards as solid: half of it is enough on her face
#endif`); 
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>
uniform float uBeam;uniform vec2 uAir;varying vec3 vCorner;
#define SKZONE skZone(vCorner)
float skZone(vec3 p){if(p.y<-95.)return .55;vec2 a=vec2((p.x+30.)/12.,(p.y+27.)/21.),b=vec2((p.x+7.)/13.,(p.y+23.)/12.);return .30+.80*max(exp(-dot(a,a)),.8*exp(-dot(b,b)));}   // pores: nose and inner cheeks
float ray_(vec2 p,vec2 a,vec2 b){vec2 d=b-a;float t=clamp(dot(p-a,d)/dot(d,d),0.,1.);return exp(-pow(length(p-a-d*t)/(.55+.25*t),2.))*(1.-t*t*.8);}`).replace('#include <clearcoat_normal_fragment_begin>', `{ vec3 e=cross(dFdx(vViewPosition),dFdy(vViewPosition));float cg=abs(dot(e,vViewPosition))/max(length(e)*length(vViewPosition),1e-12);if(vSkin.z<.50&&(vCorner.y>-14.&&vCorner.y<10.&&vCorner.z>-26.&&vCorner.x<17.||vCorner.y>-46.&&vCorner.y<-24.&&vCorner.x<-10.)&&cg<mix(.30,.12,smoothstep(.40,.80,vSkin.z)))discard; }   // walls of the mouth, the nostrils and the eye sockets seen exactly from their edge: their depth is guesswork there and they came through the skin as dark dots
if(uBeam>.02&&vCorner.x>14.&&vCorner.x<32.&&vCorner.z>-35.){ vec2 p=vCorner.xy;float l=.55*ray_(p,vec2(17.,2.4),vec2(24.5,6.))+.75*ray_(p,vec2(17.5,-.4),vec2(26.,-.6))+.6*ray_(p,vec2(16.6,-3.2),vec2(24.,-6.8));diffuseColor.rgb*=1.-uBeam*l*vec3(.26,.37,.38); }   // three faint lines at the outer corners of the eyes
{ float a=.10*uAir.x+.16*uAir.y,r=diffuseColor.r;diffuseColor.rgb=mix(diffuseColor.rgb,dot(diffuseColor.rgb,vec3(.3,.55,.15))*vec3(1.22,.93,.98),a*smoothstep(.05,.2,r));diffuseColor.rgb*=mix(vec3(1.),vec3(.86,.50,.74),uAir.y*smoothstep(4.,8.,r/max(diffuseColor.g,.002))*smoothstep(.10,.16,r)); }   // the tan walls and the low sun must not turn her orange: in a room and outdoors the skin keeps its pink
#include <clearcoat_normal_fragment_begin>`);
    s.fragmentShader = s.fragmentShader.replace('#include <aomap_fragment>', 'reflectedLight.indirectSpecular*=1.-.50*uAir.x;{ float s=dot(reflectedLight.indirectSpecular,vec3(.3333)),d=.075*dot(reflectedLight.indirectDiffuse+reflectedLight.directDiffuse,vec3(.3333))+1e-5;reflectedLight.indirectSpecular*=1./(1.+max(0.,s-.5*d)/d); }   // the mirrored window never lies on her as a film\n#include <aomap_fragment>');
    s.fragmentShader = s.fragmentShader.replace('skO=clamp(skO*1.12-max(skCav,0.)*.35,.05,1.);', 'skO=clamp(pow(skO,1.5)*1.12-max(skCav,0.)*.5,.05,1.);');
    { const e = 'vec3 ao=skO/(1.-(1.-skO)*min(m.diffuseColor*.95,vec3(.62)));', k = s.fragmentShader; s.fragmentShader = k.replace('void RE_Direct_Skin(', 'float skFar=1.;uniform vec3 uFront;uniform vec2 uAir;uniform float uExpo;\nvoid RE_Direct_Skin(').replace(e, 'E=mix(E,dot(E,vec3(.2126,.7152,.0722))*mix(vec3(1.04,.99,1.02),vec3(1.10,.98,.90),uAir.y),.75*uAir.x+.90*uAir.y)*(1.+.34*uAir.x)*(1.+.45*uAir.y*smoothstep(3.4,4.8,m.diffuseColor.r/max(m.diffuseColor.g,.002))*smoothstep(.10,.18,m.diffuseColor.r));' + `{ float q=dot(E,vec3(.2126,.7152,.0722))*uExpo;float w=clamp(dot(N,normalize(vec3(-.45,.55,.70))),0.,1.);E*=mix(1.,pow(max(1.,${FILL}/max(q,.02*${FILL})),.56)*(.50+.72*w),uAir.x*smoothstep(${FILL},.55*${FILL},q))*mix(vec3(1.),vec3(1.05,1.,.965),uAir.x); }   // with her back to a window the eye still finds her face: the darker it is, the more light it gets, in proportion, so its shape stays
` + LEE('uAir.y', '.50', '.965,1.,1.06') + e).replace('R.directSpecular+=dl.color*(nl*skS*s*(.25+.75*skO));', 'R.directSpecular+=dl.color*(nl*skS*min(s,mix(9.,.055,uAir.y))*(.25+.75*skO));').replace('uniform float uBeam;uniform vec2 uAir;', 'uniform float uBeam;'); }
    s.fragmentShader = s.fragmentShader.replace('#include <opaque_fragment>', '{ float x=vCorner.x+31.6,q=13.5-.0225*x*x-vCorner.z;outgoingLight*=1.-.80*smoothstep(.2,.8,uBeam)*smoothstep(2.5,6.,q)*smoothstep(8.,5.,abs(vCorner.y+68.5))*step(x,31.); }outgoingLight*=1.-.78*smoothstep(.3,.7,uBeam)*smoothstep(5.8,9.,outgoingLight.r/max(outgoingLight.g,1e-4))*step(abs(vCorner.y+70.),15.);   // the inside of the cheeks beside her teeth lies in the dark\noutgoingLight*=1.-.23*uAir.y;   // in full sun a camera exposes for the face\noutgoingLight*=mix(1.,.16+.84*smoothstep(.012,.075,diffuseColor.r),smoothstep(42.,54.,vCorner.y));outgoingLight*=mix(1.,.60+.40*smoothstep(.02,.24,diffuseColor.r),smoothstep(8.,11.,vCorner.y)*smoothstep(40.,34.,vCorner.y));outgoingLight=mix(outgoingLight,vec3(dot(outgoingLight,vec3(.3333))*.35),smoothstep(.05,.015,diffuseColor.r)*smoothstep(26.,34.,vCorner.y));   // the painted brows do not shine grey. The scalp between the roots stays as dark as the hair: no sheen on it\n#include <opaque_fragment>');
    s.fragmentShader = s.fragmentShader.replace(/skS = (\( directLight\.visible && receiveShadow \) \? )(getShadow\( directionalShadowMap[^;]*?\)) : 1\.0;/, (_, a, g) => { const at = d => g.replace(/vDirectionalShadowCoord\[ (\w+) \]/, (c, i) => `( vDirectionalShadowCoord[ ${i} ] + vec4( ${d} * 1.35 / directionalLightShadow.shadowMapSize, -.00006, 0. ) )`); return `skS = ${a}.2 * ( ${['vec2(0.)', 'vec2(1.,.35)', 'vec2(-.35,1.)', 'vec2(-1.,-.35)', 'vec2(.35,-1.)'].map(at).join(' + ')} ) : 1.0; skS *= locks_();\n#ifndef SKIN_LITE\nskFar = ${a}${g.replace(/vDirectionalShadowCoord\[ (\w+) \]/, (c, i) => `( vDirectionalShadowCoord[ ${i} ] - vec4( 0., 0., .55 * length( vec3( directionalShadowMatrix[ ${i} ][ 0 ].z, directionalShadowMatrix[ ${i} ][ 1 ].z, directionalShadowMatrix[ ${i} ][ 2 ].z ) ), 0. ) )`)} : 1.0;\n#endif\n`; }); this_.locks.patch(s); }; this_.beamN = u.uBeam; this_.airN = u.uAir; return u.uShut;
}
const EYESKY = { value: .55 };
const EYES = { value: new THREE.Vector4(.68, .33, .75, .22) };   // how much light the eyes find in a dim room, how light the iris is, the strength of the reflection, the iris in the sun
// the reflection of a window high on the left of the iris: seen from anywhere, as bright as the light on the face
function window_(m, right, o, walker) {
  const expo = { value: 1 }, room = { value: 0 }, sky = walker.eyeSky = EYESKY, T = walker.eyes = EYES, before = o.onBeforeRender; o.onBeforeRender = function (R, ...a) { expo.value = R.toneMappingExposure; room.value = 1 - smooth(0, .4, walker?.wind ?? 1); before.call(this, R, ...a); };
  const f = m.onBeforeCompile; m.customProgramCacheKey = () => 'eye-window'; m.onBeforeCompile = function (s) { f.call(this, s); s.fragmentShader = s.fragmentShader.replace('normal=normalize(mix(normal,2.*iris*ax-normal,.8*smoothstep(.90,.93,iris)));iris=smoothstep(.90,.93,iris);', 'float iB=vBall.z>0.?length(vBall.xy):99.;iris=1.-smoothstep(5.35,5.95,iB);normal=normalize(mix(normal,ax*1.12-normal*.12,iris));normal=normalize(mix(normal,normalize(nonPerturbedNormal+ax*.9),.8*(1.-iris)*(1.-smoothstep(5.95,7.6,iB))));');   /* the iris is found by its place on the ball, not by the slope of the surface: over the rim of the cornea that drew pale and dark rings */ s.uniforms.uOdd = { value: right }; s.uniforms.uExpo = expo; s.uniforms.uRoom = room; s.uniforms.uEyes = T; s.uniforms.uSky = sky; s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nuniform float uOdd,uExpo,uRoom,uSky;uniform vec4 uEyes;').replace('diffuseColor.rgb*=mix(vec3(1.),vec3(1.,.84,.79),c)*', `float eR=length(vBall.xy),eW=smoothstep(5.1,6.0,eR),eI=smoothstep(6.4,11.,vBall.x*(uOdd*2.-1.)),eO=smoothstep(6.4,11.,-vBall.x*(uOdd*2.-1.)),eP=smoothstep(1.80,2.25,eR);
  float ev=vBall.y*2.3+sin(vBall.x*1.1+uOdd*2.)*1.3+.5*sin(vBall.x*3.7),eV=pow(1.-abs(sin(ev)),14.)*smoothstep(5.8,9.5,abs(vBall.x));   // a few fine veins toward the corners
  diffuseColor.rgb*=mix(vec3(1.),vec3(1.30,1.21,1.10)*mix(vec3(1.),vec3(.70,.52,.47),eI)*mix(vec3(1.),vec3(.52,.44,.40),eO)*(1.-eV*vec3(.02,.17,.17)),eW)*mix(.10,1.,eP)*`); s.fragmentShader = s.fragmentShader.replace('#include <map_fragment>', 'vec4 sampledDiffuseColor=textureGrad(map,vMapUv,vec2(0.,dFdx(vMapUv.y)),vec2(0.,dFdy(vMapUv.y)));diffuseColor*=sampledDiffuseColor;{ float r=length(vBall.xy),w=smoothstep(4.9,6.25,r),an=atan(vBall.y,vBall.x),fw=smoothstep(.55,.12,fwidth(r));   // brown, lighter below where the light falls through the cornea: fibres that run outward, a paler ring round the pupil, a soft dark rim\nfloat fib=.5+.22*sin(an*41.+2.*sin(an*7.+uOdd*3.)+r*.7)+.17*sin(an*67.+3.*sin(an*5.)-r*1.1)+.13*sin(an*23.-r*.9+uOdd*4.);fib=mix(.5,fib,fw*smoothstep(1.9,2.9,r));\nvec3 ir=mix(vec3(.150,.088,.060),vec3(.190,.106,.070),smoothstep(3.6,2.5,r))*uEyes.y*mix(uEyes.w,1.,uRoom)*(.50+1.0*fib)*mix(.50,1.25,smoothstep(3.6,-3.4,vBall.y))*mix(1.,.30,smoothstep(3.6,5.6,r));diffuseColor.rgb=mix(diffuse*ir,diffuse*max(sampledDiffuseColor.rgb,vec3(.40,.36,.33)*w)*1.12,w); }   // the picture runs around the pupil: from far away it must not blur the iris into the white\ndiffuseColor.rgb=mix(diffuseColor.rgb,vec3(.72,.50,.45),smoothstep(10.9,12.1,vBall.x*(uOdd*2.-1.)));diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.24,.115,.085),smoothstep(10.2,11.4,-vBall.x*(uOdd*2.-1.)));   // the moist pink corner beside the nose\ndiffuseColor.rgb*=1.-vec3(.80,.83,.85)*smoothstep(-.8,5.0,vBall.y+.030*vBall.x*vBall.x);   // the upper lid and its lashes shade the ball under them').replace('#include <opaque_fragment>', `{ float q=dot(reflectedLight.directDiffuse+reflectedLight.indirectDiffuse,vec3(.3333))/max(dot(diffuseColor.rgb,vec3(.3333)),.002)*uExpo;vec3 sp=min(outgoingLight,totalSpecular+(clearcoatSpecularDirect+clearcoatSpecularIndirect)*material.clearcoat);outgoingLight=(outgoingLight-sp)*mix(1.,pow(max(1.,uEyes.x/max(q,.04)),.85),uRoom)+sp*mix(.55,.16,uRoom); }   // in a room the eyeball gets the same help as the skin around it: it lies deep under lids and hair and would be a black slit
outgoingLight*=mix(.34,1.,smoothstep(1.80,2.25,length(vBall.xy)));{ float l=dot(outgoingLight,vec3(.3,.55,.15));outgoingLight=mix(outgoingLight,l*vec3(1.04,1.,.95),.6*smoothstep(.42,.9,l*uExpo))/(1.+1.1*max(0.,l*uExpo-.42)); }   // the white of the eye never glows in the sun
{ float eD=1.-smoothstep(5.2,5.9,length(vBall.xy));outgoingLight*=mix(1.,1.55/(1.+dot(outgoingLight,vec3(.3333))*uExpo/.05),eD);   // the iris keeps its brown in a dim room and stays dark in full sun
vec3 R=reflect(-normalize(vViewPosition),nonPerturbedNormal);vec2 p=vec2(R.x+.32+.05*uOdd,R.y-.36+.03*uOdd);p+=.022*sin(p.yx*vec2(23.,17.)+vec2(1.+2.*uOdd,2.4*uOdd));   // a soft, not quite square light, a little different in each eye
float e=.040+.8*fwidth(R.x);vec2 q=smoothstep(vec2(.115-.015*uOdd,.140)+e,vec2(.115-.015*uOdd,.140)-e,abs(p));float bar=mix(1.,smoothstep(.004,.05,abs(p.x+.02)),.35);
float E=dot((reflectedLight.directDiffuse+reflectedLight.indirectDiffuse)/max(diffuseColor.rgb,vec3(.004)),vec3(.3333));outgoingLight+=max(min(E,1.5)*(1.7+1.6*smoothstep(.02,.16,fwidth(R.x))),(.55+.75*smoothstep(.02,.16,fwidth(R.x)))/uExpo)*uEyes.z*q.x*q.y*bar*(1.-.45*smoothstep(.05,-.15,p.y))*step(0.,R.z);
float sk=smoothstep(-.42,.22,R.y+.10*sin(R.x*9.+uOdd))*smoothstep(.96,.62,R.y+.10*sin(R.x*31.+2.*uOdd)+.05*sin(R.x*57.))*smoothstep(.92,.30,abs(R.x+.08))*smoothstep(5.75,5.1,length(vBall.xy))*step(0.,R.z)*(.72+.28*sin(R.x*6.+R.y*4.+1.7*uOdd));outgoingLight+=max(min(E,1.5)*.060,.022/uExpo)*uSky*sk*vec3(.92,.97,1.06); }
#include <opaque_fragment>`); };
}
// smaller pictures of the hair that hide as much as the large one: with plain averaging the tips and thin locks grow transparent with distance and break into a pale mosaic against a bright window. What is see-through is black
function cover_(tex) {
  const im = tex.image; if (!im || !globalThis.OffscreenCanvas) return tex; try {
    let W = im.width, H = im.height; const x = new OffscreenCanvas(W, H).getContext('2d', { willReadFrequently: true }); x.drawImage(im, 0, 0); let d = new Uint8Array(x.getImageData(0, 0, W, H).data.buffer), base = null; const mips = [], N = 10;
    const share = (q, w, h, k) => { const n = new Array(N).fill(0); for (let i = 0; i < w; i++) { const c = min(N - 1, Math.floor((i + .5) / w * N)); for (let j = 0; j < h; j++) if (q[(j * w + i) * 4 + 3] * (k ? k[c] : 1) > 127) n[c]++; } return n.map(v => v * N / (w * h)); };
    base = share(d, W, H); mips.push({ data: d, width: W, height: H }); let raw = d;
    while (W > 1 || H > 1) {
      const w = max(1, W >> 1), h = max(1, H >> 1), sx = W > 1 ? 2 : 1, sy = H > 1 ? 2 : 1, o = new Uint8Array(w * h * 4);
      for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) { let a = 0, r = 0, g = 0, b = 0; for (let v = 0; v < sy; v++) for (let u = 0; u < sx; u++) { const p = ((j * sy + v) * W + i * sx + u) * 4, t = raw[p + 3]; a += t; r += raw[p] * t; g += raw[p + 1] * t; b += raw[p + 2] * t; } const p = (j * w + i) * 4, t = max(a, 1); o[p] = r / t; o[p + 1] = g / t; o[p + 2] = b / t; o[p + 3] = Math.round(a / (sx * sy)); }
      let q = o; if (w >= N * 2) { let lo = new Array(N).fill(.6), hi = new Array(N).fill(5); for (let e = 0; e < 7; e++) { const k = lo.map((v, c) => (v + hi[c]) / 2), s = share(o, w, h, k); for (let c = 0; c < N; c++) if (s[c] < base[c]) lo[c] = k[c]; else hi[c] = k[c]; } q = o.slice(); for (let i = 0; i < w; i++) { const c = min(N - 1, Math.floor((i + .5) / w * N)), k = min(3, max(1, (lo[c] + hi[c]) / 2)); for (let j = 0; j < h; j++) { const p = (j * w + i) * 4 + 3; q[p] = min(255, q[p] * k); } } } else { q = o.slice(); for (let p = 3; p < q.length; p += 4) q[p] = min(255, q[p] * 1.6); }
      mips.push({ data: q, width: w, height: h }); raw = o; W = w; H = h; }
    const t = new THREE.DataTexture(d, mips[0].width, mips[0].height, THREE.RGBAFormat); t.mipmaps = mips; t.generateMipmaps = false; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.wrapS = tex.wrapS; t.wrapT = tex.wrapT; t.colorSpace = tex.colorSpace; t.flipY = tex.flipY; t.anisotropy = 8; t.channel = tex.channel; t.name = tex.name; t.needsUpdate = true; return t;
  } catch (e) { console.warn('hair picture', e); return tex; }
}
// her hair is drawn twice: first the closed part, solid, then its edges, tips and single hairs over it, as see-through as they are finer than a pixel. Black over black needs no sorting,
// and it stays soft with or without multisampling
function soft_(o, walker) {
  const m = o.material, f = o.clone(), q = f.material = m.clone(); m.alphaToCoverage = false; m.blending = THREE.NormalBlending; m.alphaTest = .80; m.needsUpdate = true;
  { const sheen = { value: .02 }, expo = { value: 1 }, open = { value: 0 }; for (const [n, v] of [['sheen', sheen], ['expo', expo], ['open', open]]) for (const t of [m, q]) Object.defineProperty(t.userData, n, { value: v, enumerable: false, configurable: true }); o.onBeforeRender = f.onBeforeRender = R => { expo.value = R.toneMappingExposure; sheen.value = .075 * (1 - smooth(.3, .9, walker?.wind ?? 1)) + .012; open.value = smooth(.3, .9, walker?.wind ?? 1); }; }
  q.name = m.name + '_soft'; q.envMap = m.envMap; q.defines = { ...m.defines, SOFT: 1 }; q.onBeforeCompile = silk; q.customProgramCacheKey = () => 'silk-soft'; q.alphaToCoverage = false; q.alphaTest = 0; q.transparent = true; q.blending = THREE.NormalBlending; q.forceSinglePass = true; q.polygonOffset = true; q.polygonOffsetFactor = 0; q.polygonOffsetUnits = -2;   /* no slope: strips seen edge-on came through the face as dots */
  Object.defineProperty(q, 'depthWrite', { get: () => false, set() {} });   // game.js turns it off and on again for the first-person view: here it stays off
  const d = o.customDepthMaterial = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking, map: m.map, alphaTest: .62, side: THREE.DoubleSide }); d.onBeforeCompile = s => { s.fragmentShader = s.fragmentShader.replace('#include <map_fragment>', 'if(vMapUv.x>.9005)discard;diffuseColor*=texture2D(map,vMapUv,4.5);'); };   // the shadow of the locks, not of every hair: no dots on cheek and temple
  f.name = o.name + '_soft'; f.castShadow = false; f.renderOrder = 2; o.parent.add(f);
}
// brows and lashes: hairs of a tenth of a millimetre would break into dots from a distance. They fade out as they get finer than the pixels; what is painted on the skin remains
// his: every hair as wide as a pixel at least, and as much fainter: the width of a strip runs along its shortest edges
function fine_(g) {
  if (g.attributes.side) return; const p = g.attributes.position, ix = g.index, s = new Float32Array(p.count * 3), n = new Float32Array(p.count).fill(9), L = (a, b) => hypot(p.getX(b) - p.getX(a), p.getY(b) - p.getY(a), p.getZ(b) - p.getZ(a));
  for (let i = 0; i < ix.count; i += 3) { let A = 0, B = 0, l = 9; for (let e = 0; e < 3; e++) { const a = ix.getX(i + e), b = ix.getX(i + (e + 1) % 3), q = L(a, b); if (q < l) { l = q; A = a; B = b; } } for (const [a, b] of [[A, B], [B, A]]) if (l < n[a]) { n[a] = l; s[a * 3] = (p.getX(a) - p.getX(b)) / 2; s[a * 3 + 1] = (p.getY(a) - p.getY(b)) / 2; s[a * 3 + 2] = (p.getZ(a) - p.getZ(b)) / 2; } }
  g.setAttribute( 'side', new THREE.BufferAttribute(s, 3));
}
const uIn = { value: 0 };   // 1: he stands in a room
function wide_(s) {
  s.uniforms.uIn = uIn;
  s.uniforms.uView = uView; s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec3 side; uniform vec4 uView; varying float vThin;').replace('#include <project_vertex>', `#include <project_vertex>
{ vec3 S = side;
#ifdef USE_SKINNING
S=(skinMatrix*vec4(S,0.)).xyz;
#endif
vec4 Q=projectionMatrix*vec4(mvPosition.xyz+normalMatrix*S,1.);vec2 d=(Q.xy/Q.w-gl_Position.xy/gl_Position.w)*uView.zw*.5;float l=length(d),M=.62;vThin=1.;if(l<M&&l>1e-6&&gl_Position.w>0.){gl_Position.xy+=d/l*(M-l)*2./uView.zw*gl_Position.w;vThin=l/M;} }`);
  s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying float vThin; uniform float uIn; ').replace('#include <map_fragment>', '{ float t=clamp(vThin,0.,1.);diffuseColor.a*=min(1.,t*(2.25-1.1*t)); }   // at the rim of a strip the value runs past its ends: less than nothing drawn made the skin behind flash white\n#include <map_fragment>').replace('#include <opaque_fragment>', '#ifdef BROW\n#define FINE_A .150,.105,.080\n#define FINE_B .82\n#define FINE_C .72\n#else\n#define FINE_A .075,.052,.040\n#define FINE_B .62\n#define FINE_C .42\n#endif\n{ if(!(dot(outgoingLight,outgoingLight)<9.))outgoingLight=vec3(0.);\n#ifdef BROW\noutgoingLight+=reflectedLight.indirectDiffuse*mix(vec3(.85,.88,.92),vec3(2.6,2.2,1.9),uIn);\n#endif\noutgoingLight=min(outgoingLight,vec3(FINE_A));outgoingLight*=mix(FINE_B,1.,smoothstep(.25,.8,vThin));float d=dot(reflectedLight.directDiffuse,vec3(.3333)),u=d/(d+dot(reflectedLight.indirectDiffuse,vec3(.3333))+1e-5),l=dot(outgoingLight,vec3(.3,.55,.15));outgoingLight=mix(outgoingLight,l*vec3(1.38,.95,.72)*FINE_C,u); }   // brows and lashes stay dark brown in the sun, too, and no single one of them flashes\n#include <opaque_fragment>');
}
// a fine chain, a ring, a hoop: r is the radius of the wire in mm. Where it gets thinner than a pixel it is drawn one pixel wide and lets through what it would not cover, and its shine spreads: no row of single bright dots
function fade_(o, r, gold = r < 1) {
  const m = o.material, before = o.onBeforeRender, expo = { value: 1 }; m.transparent = true; o.renderOrder = 4; /* after the hair: drawn before it, half a pixel of gold let the white wall behind her head through */ o.onBeforeRender = function (R, ...a) { before.call(this, R, ...a); R.getCurrentViewport(uView.value); expo.value = R.toneMappingExposure; };
  m.customProgramCacheKey = () => 'wire' + r + gold; m.onBeforeCompile = s => { s.uniforms.uView = uView; s.uniforms.uExpo = expo; s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nuniform vec4 uView;varying float vThin;').replace('#include <project_vertex>', `#include <project_vertex>
{ float q=${(r / 1e3).toFixed(5)}*projectionMatrix[1][1]*uView.w*.5/max(gl_Position.w,.01),l=length(transformedNormal.xy),M=.95;vThin=min(1.,q/M);if(q<M&&l>1e-4)gl_Position.xy+=transformedNormal.xy/l*(M-q)*2./uView.zw*gl_Position.w; }`);
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying float vThin;uniform float uExpo;').replace('#include <opaque_fragment>', gold ? '{ float l=dot(outgoingLight,vec3(.3,.55,.15))*uExpo,k=l/(1.+max(0.,l-.05)/.13);outgoingLight=mix(outgoingLight/max(l,1e-4),vec3(1.32,.96,.50)/uExpo,smoothstep(.06,.25,l))*k; }   // a bright window in it stays a soft gold light, never a white spot\n#include <opaque_fragment>' : '#include <opaque_fragment>').replace('#include <map_fragment>', '#include <map_fragment>\ndiffuseColor.a*=clamp(vThin,0.,1.);').replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\nroughnessFactor=mix(.62,roughnessFactor,smoothstep(.35,2.5,vThin/max(length(fwidth(vNormal)),.2)));'); };
}
function thin_(o, brow, her = true) {
  const m = o.material = o.material.clone(); m.envMapIntensity = her ? .04 : .3; m.roughness = her ? 1 : .9; m.transparent = true; m.forceSinglePass = true; Object.defineProperty(m, 'depthWrite', { get: () => false, set() {} }); o.renderOrder = 1; if (!her) { fine_(o.geometry); if (brow) m.defines = { ...m.defines, BROW: 1 }; m.onBeforeCompile = wide_; m.customProgramCacheKey = () => 'fine-hair' + brow; } const c = V(), z = new THREE.Vector2(); o.geometry.computeBoundingSphere();
  o.onBeforeRender = (R, S, cam) => { const t = R.getRenderTarget(), h = t ? t.height : R.getDrawingBufferSize(z).y, b = o.skeleton.bones[o.geometry.attributes.skinIndex.getX(0)]; c.setFromMatrixPosition(b.matrixWorld); const e = cam.matrixWorld.elements, d = max(.05, hypot(c.x - e[12], c.y - e[13], c.z - e[14])), px = h / 2 * cam.projectionMatrix.elements[5] / d;   // pixels to the metre at her face
    if (!her) { R.getCurrentViewport(uView.value); m.opacity = brow ? .80 - .14 * smooth(900, 3000, px) : .90; return; } m.opacity = brow ? .8 * smooth(1900, 4600, px) : .34 + .62 * smooth(900, 4200, px); };
}
// black hair: two highlights that run across the strands instead of a plastic sheen. The strand direction is worked out once per vertex from the texture's long axis.
function strands(g) {
  const p = g.attributes.position, uv = g.attributes.uv, ix = g.index, t = new Float32Array(p.count * 3), a = V(), b = V(), c = V();
  for (let i = 0; i < ix.count; i += 3) { const A = ix.getX(i), B = ix.getX(i + 1), C = ix.getX(i + 2); a.fromBufferAttribute(p, A); b.fromBufferAttribute(p, B).sub(a); c.fromBufferAttribute(p, C).sub(a); const u1 = uv.getX(B) - uv.getX(A), v1 = uv.getY(B) - uv.getY(A), u2 = uv.getX(C) - uv.getX(A), v2 = uv.getY(C) - uv.getY(A), s = Math.sign(u1 * v2 - u2 * v1) || 1;
    a.copy(c).multiplyScalar(u1).addScaledVector(b, -u2).multiplyScalar(s).normalize(); for (const k of [A, B, C]) { t[k * 3] += a.x; t[k * 3 + 1] += a.y; t[k * 3 + 2] += a.z; } }
  g.setAttribute('strand', new THREE.BufferAttribute(t, 3));
}
function silk(s) {
  s.uniforms.uSheen = this?.userData?.sheen ?? { value: 0 }; s.uniforms.uExpo = this?.userData?.expo ?? { value: 1 }; s.uniforms.uOpen = this?.userData?.open ?? { value: 0 };
  for (const k of ['vertexShader', 'fragmentShader']) { const n = `#include <uv_pars_${k.slice(0, -6)}>`; s[k] = s[k].replace(n, THREE.ShaderChunk[n.slice(10, -1)].replace('varying vec2 vMapUv', '\n#ifdef BLACK\ncentroid\n#endif\nvarying vec2 vMapUv')); }   // at the rim of a narrow strip the picture must not reach into the next column: that left black dots
  s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec3 strand;varying vec3 vStrand;varying float vOne;\n#ifdef BLACK\nvarying vec2 vWide;\nflat varying vec3 vFlat;\n#endif').replace('#include <fog_vertex>', '#include <fog_vertex>\n#ifdef BLACK\nvWide=vMapUv;\nvFlat=vec3(mvPosition.z,projectionMatrix[2][2],abs(projectionMatrix[0][2])+abs(projectionMatrix[1][2])>1e-5?0.:projectionMatrix[3][2]);\n#endif').replace('#include <skinnormal_vertex>', `#include <skinnormal_vertex>
#ifdef BLACK
vOne=step(.9005,uv.x);
#else
vOne=0.;
#endif
#ifdef USE_SKINNING
vStrand=normalMatrix*(skinMatrix*vec4(strand,0.)).xyz;
#else
vStrand=normalMatrix*strand;
#endif`);
  // one step softer than usual: from across a room the locks then end in a gradient of two or three pixels, not in steps
  s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\n\n#ifdef BLACK\n#define SOFTER .7\n#else\n#define SOFTER 0.\n#endif\nvarying vec3 vStrand;varying float vOne;float hSun=0.;\n#ifdef BLACK\nflat varying vec3 vFlat;varying vec2 vWide;   // the same place without centroid: at a rim that one jumps from pixel to pixel, and with it the blur of the picture, so thin tips broke into rungs\n#define HUV vWide\n#define HTEX(p,b) textureGrad(map,p,dFdx(vWide)*exp2(b),dFdy(vWide)*exp2(b))\n#else\n#define HUV vMapUv\n#define HTEX(p,b) texture2D(map,p,b)\n#endif\nuniform float uSheen,uExpo,uOpen;vec3 hT;float hJ,hB=1.,hE=1.;').replace('#include <map_fragment>', THREE.ShaderChunk.map_fragment.replace('texture2D( map, vMapUv )', 'HTEX( vMapUv, SOFTER+1.5*step(.6,vMapUv.x)*step(vMapUv.x,.8)*smoothstep(.006,.014,fwidth(HUV.x)) )')).replace('#include <alphatest_fragment>', `
#ifdef BLACK
if(vFlat.z!=0.&&abs(-vFlat.z/(gl_FragCoord.z*2.-1.+vFlat.y)-vFlat.x)>.055)discard;   // a strip seen exactly from its edge has no depth to rely on: from behind the head it came through the face as black dots
#endif
{float one=step(.5,vOne),px=min(.0052/max(length(vec2(dFdx(HUV.x),dFdy(HUV.x))),1e-6),.00021/max(length(dFdy(vViewPosition)),1e-7));   // hairs that lie alone: finer than a pixel they would break into dots, so they fade out\n#ifdef SOFT\ndiffuseColor.a*=mix(1.,smoothstep(.60,1.40,px),one);\n#else\nif(one>.5||(vMapUv.x>.5&&vMapUv.x<.8&&fwidth(HUV.x)>.008))discard;   // far away thin locks are drawn soft only, or their hairs would break into dots\n#endif\n}\n#ifdef SOFT\n{ float a=diffuseColor.a,f=smoothstep(.010,.060,fwidth(HUV.x)*(1.-vOne));a=mix(min(1.,a*1.12),1.-pow(1.-min(a,1.),2.3),f);diffuseColor.a=a*(1.-smoothstep(.05,.11,fwidth(HUV.x))*(1.-vOne)); }if(diffuseColor.a<.02)discard;   // far away in front of something bright: half black counts for more, as in a photograph\n#else\n#ifdef BLACK\nif(diffuseColor.a<.80||min(HTEX(vMapUv,1.8).a,HTEX(vMapUv,2.8).a)<.74||fwidth(HUV.x)>.022)discard;   // solid only where the lock is closed for a few pixels around, or its rim breaks into dots\n#else\n#include <alphatest_fragment>\n#endif\n#endif`).replace('#include <lights_fragment_begin>', `hT=normalize(vStrand-normal*dot(vStrand,normal)+vec3(0.,1e-5,0.));hJ=clamp(sampledDiffuseColor.r/.0148-.5,-.5,.5);
#ifdef BLACK
float hD=1.-.93*smoothstep(.010,.034,fwidth(HUV.x));hB=vMapUv.x>.8&&vMapUv.x<.9?.34*(1.-.95*smoothstep(.0030,.018,fwidth(HUV.x))):.25;   // black in every light: little shine, and that without colour
#ifdef USE_COLOR
hB*=vColor.r*vColor.r;   // none in the hollows between locks and between the strands of a braid
if(vMapUv.x<.8)hB*=hD;if(vMapUv.x<.8)hB*=.62+.95*pow(.5+.5*sin(vColor.r*88.),2.);   // some locks catch a little more light than others
#endif
#endif
#include <lights_fragment_begin>`).replace('#include <lights_fragment_maps>', `#include <lights_fragment_maps>
{vec3 up=normalize((viewMatrix*vec4(.0,1.,.0,0.)).xyz),H=normalize(up+geometryViewDir*1.2),E=irradiance;   // the same sheen from the open sky, so black hair keeps its strands in the shade
#if defined(RE_IndirectSpecular)
E+=iblIrradiance*7.7;
#endif
float a=dot(normalize(hT+normal*(.05+.30*hJ)),H),k=pow(max(1.-a*a,0.),34.)*smoothstep(-.2,.7,dot(normal,up));

#ifdef BLACK
hE=mix(4.,9.,exp(-dot(E,vec3(4.))));{ float w=hB<1.?hB:0.;reflectedLight.indirectSpecular+=dot(E,vec3(.3333))*RECIPROCAL_PI*hE*w*w*.040*pow(max(1.-a*a,0.),3.)*(.15+1.7*(hJ+.5)*(hJ+.5)); }   // the soft light of the room still shows the strands where no sun falls
#endif
reflectedLight.indirectSpecular+=dot(E,vec3(.3333))*RECIPROCAL_PI*vec3(1.,.99,.985)*hB*hE*((hE>1.5?.0240:.0130)*(.06+1.9*(hJ+.5)*(hJ+.5))+.024*k*(.3+1.4*(hJ+.5)));
#ifdef BLACK
{ float g=1.-a*a,w=hB<1.&&vMapUv.x<.9?vColor.r*vColor.r*(vMapUv.x<.8?1.:1.5):0.,lk=.35+.65*pow(.5+.5*sin(vColor.r*61.+1.),2.);reflectedLight.indirectSpecular+=min(dot(E,vec3(.3333)),2.2)*RECIPROCAL_PI*w*lk*.0260*pow(max(g,0.),26.)*smoothstep(-.1,.6,dot(normal,up)+.35)*(.05+2.2*(hJ+.5)*(hJ+.5))*(1.-.93*smoothstep(.010,.034,fwidth(HUV.x))); }
if(vMapUv.x>.8&&vMapUv.x<.9){ float f=clamp(dot(normal,normalize(geometryViewDir+up*.8)),0.,1.);reflectedLight.indirectSpecular+=min(dot(E,vec3(.3333)),2.2)*RECIPROCAL_PI*pow(vColor.r,1.3)*.0062*f*f*f*(.35+1.3*(hJ+.5)); }   // the round strands of a braid shine as softly as the loose hair, the gaps stay dark; one soft, broken band over crown and back, without colour
#endif
}`).replace('#include <opaque_fragment>', `
#ifdef BLACK
{ float l=dot(outgoingLight,vec3(.3,.55,.15));outgoingLight=mix(vec3(l),outgoingLight,.25)/(1.+.12*max(hSun-1.6,0.));
if(vMapUv.x<.9){ vec3 up=normalize((viewMatrix*vec4(0.,1.,0.,0.)).xyz),H=normalize(up*.8+geometryViewDir);float crown=smoothstep(.15,.6,dot(normal,up))*step(vMapUv.x,.8);float a=dot(normalize(hT+normal*(.05+.25*hJ)),H),g=pow(max(1.-a*a,0.),13.);outgoingLight+=vec3((uSheen*(1.+4.8*crown)+uOpen*(.13+.33*crown)*max(smoothstep(1.2,.0,hSun),crown)*smoothstep(-.05,.55,dot(normal,up)))/uExpo*(1.-.95*smoothstep(.010,.034,fwidth(HUV.x)*mix(1.,.3,smoothstep(.15,.6,dot(normal,up))))))*vColor.r*vColor.r*(.30+.70*pow(.5+.5*sin(vColor.r*61.+1.),2.))*(.015+1.35*g)*(.03+1.9*(hJ+.5)*(hJ+.5)*(hJ+.5))*smoothstep(-.35,.5,dot(normal,up)+.25); } }   // in full sun black hair is still black, not brown
#endif
#include <opaque_fragment>`).replace('#include <lights_physical_pars_fragment>', THREE.ShaderChunk.lights_physical_pars_fragment.replace('reflectedLight.directSpecular += irradiance * BRDF_GGX( directLight.direction, geometryViewDir, geometryNormal, material );', `{vec3 H=normalize(directLight.direction+geometryViewDir);float w=smoothstep(-.15,.55,dot(geometryNormal,directLight.direction));
float a=dot(normalize(hT+geometryNormal*(.10+.26*hJ)),H),b=dot(normalize(hT-geometryNormal*(.14-.20*hJ)),H);float s1=pow(max(1.-a*a,0.),70.),s2=pow(max(1.-b*b,0.),13.);
vec3 hC=directLight.color;hSun=max(hSun,dot(hC,vec3(.3,.55,.15)));
#ifdef BLACK
hC=mix(vec3(dot(hC,vec3(.3,.55,.15))),hC,.1);
#endif
reflectedLight.directSpecular+=hC*w*hB*(vec3(.0135)*s1*(.25+1.5*(hJ+.5))+vec3(.0018)*s2*(.6+.8*(hJ+.5)));}`));
}
// half the width of a card as a vector, for every vertex: a strand narrower than a pixel is drawn as wide as one and fainter instead, so that hair against a white wall stays soft and does not break into dots
const uView = { value: new THREE.Vector4(0, 0, 1280, 720) };
function sides(g, k) {
  if (g.attributes.side) return; const p = g.attributes.position, uv = g.attributes.uv, ix = g.index, s = new Float32Array(p.count * 3);
  for (let i = 0; i < ix.count; i += 3) for (let e = 0; e < 3; e++) { const A = ix.getX(i + e), B = ix.getX(i + (e + 1) % 3); if (Math.abs(uv.getY(A) - uv.getY(B)) > 1e-4) continue; const x = (p.getX(B) - p.getX(A)) / 2, y = (p.getY(B) - p.getY(A)) / 2, z = (p.getZ(B) - p.getZ(A)) / 2; s[A * 3] = -x; s[A * 3 + 1] = -y; s[A * 3 + 2] = -z; s[B * 3] = x; s[B * 3 + 1] = y; s[B * 3 + 2] = z; }
  const w = new Float32Array(p.count); for (let i = 0; i < p.count; i++) { const t = uv.getY(i) - Math.floor(uv.getY(i)); w[i] = k * t * t; } g.setAttribute('tip', new THREE.BufferAttribute(w, 1));
  g.setAttribute('side', new THREE.BufferAttribute(s, 3));
}
// what lies under his locks (the closed layer and the scalp between the roots) has the colour of the roots in every light: no shine, no sunlit ochre between the strands
const CROWN = 'vec3(0.,1.765,-.005)';
function under_(c) {
  c.customProgramCacheKey = () => 'hair-under'; c.onBeforeCompile = s => { s.fragmentShader = s.fragmentShader.replace('#include <lights_fragment_end>', '#include <lights_fragment_end>\nreflectedLight.directSpecular=reflectedLight.indirectSpecular=vec3(0.);').replace('#include <opaque_fragment>', '{ float l=dot(reflectedLight.indirectDiffuse+reflectedLight.directDiffuse*.16,vec3(.3,.55,.15));outgoingLight=l*vec3(1.42,.95,.68)*1.2; }\n#include <opaque_fragment>'); };
}
// dark brown hair, lighter than hers: strand shades read on its own scale, highlights half as strong, warm and broken up from lock to lock
const uHairX = { value: 1 };   // the exposure of the camera at this moment
function brown(s) {
  s.uniforms.uExpo = uHairX; s.uniforms.uView = uView; s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec3 side;attribute float tip;uniform vec3 uSway;uniform vec4 uView;varying float vThin;varying vec3 vRad;').replace('#include <project_vertex>', `#include <project_vertex>
vRad=position-${CROWN};
#ifdef USE_SKINNING
vRad=(skinMatrix*vec4(vRad,0.)).xyz;
#endif
vRad=normalMatrix*vRad;
if(tip>0.){mvPosition.xyz+=(viewMatrix*vec4(uSway*tip,0.)).xyz;gl_Position=projectionMatrix*mvPosition;}
{ vec3 S=side;
#ifdef USE_SKINNING
S=(skinMatrix*vec4(S,0.)).xyz;
#endif
vec4 Q=projectionMatrix*vec4(mvPosition.xyz+normalMatrix*S,1.);vec2 d=(Q.xy/Q.w-gl_Position.xy/gl_Position.w)*uView.zw*.5;float l=length(d),M=.92;vThin=1.;if(l<M&&l>1e-5&&gl_Position.w>0.){gl_Position.xy+=d/l*(M-l)*2./uView.zw*gl_Position.w;vThin=l/M;} }`);
  s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying float vThin;varying vec3 vRad;float hK=.5,hLit=0.;').replace('hSun=max(hSun,dot(hC,vec3(.3,.55,.15)));','hSun=max(hSun,dot(hC,vec3(.3,.55,.15)));hLit=max(hLit,dot(hC,vec3(.3,.55,.15))*clamp(1.4*dot(geometryNormal,directLight.direction),0.,1.));').replace('#include <normal_fragment_maps>', '#include <normal_fragment_maps>\nnormal=normalize(normal*.38+normalize(vRad)*.62);   // light falls on the head of hair as a whole, not on every strip by itself: no flat grey strip beside a black one').replace('hT=normalize(vStrand', 'hK=.5+.5*sin(vColor.r*47.+vMapUv.y*2.);hT=normalize(vStrand').replace('#include <color_fragment>', '#include <color_fragment>\ndiffuseColor.rgb*=vec3(2.25,2.0,1.85)*(.52+.54*smoothstep(.25,1.,vColor.r));');   // the light breaks up from lock to lock, the roots and the gaps are darker
  // strips 6 and 7 are single hairs: drawn as lines never thinner than a pixel, fainter instead of broken; every strip has a number (whole part of v) of its own
  s.fragmentShader = s.fragmentShader.replace('#include <alphatest_fragment>', `vec2 hU=dFdx(vMapUv)*vec2(1024.,512.),hV=dFdy(vMapUv)*vec2(1024.,512.);float hC=vMapUv.x*8.,hP=max(fwidth(hC),1e-5),hA=diffuseColor.a*(1.+.36*clamp(.5*log2(max(max(dot(hU,hU),dot(hV,hV)),1.)),0.,5.)),hF=fwidth(hA);
if(hC>6.){ float k=floor(hC),n=k>6.5?2.:4.,W=k>6.5?.17:.105,t=fract(vMapUv.y),id=floor(vMapUv.y)*3.7+k,al=0.,sh=0.,ws=1e-4;hC-=k;
  for(float i=0.;i<4.;i++){ if(i>=n)break;vec3 r=fract(sin(vec3(12.99,78.23,37.72)*(id+i*1.37+.31))*43758.5);float e=i<.5?1.:1.-.55*r.x*r.x,w=W*(.7+.6*r.y)*smoothstep(0.,.05,t)*(1.-.75*smoothstep(.35*e,e,t))*step(t,e),c=mix(.16+.68*(i+.5)/n,.5,.32*t*r.z)+.055*sin(t*(3.+5.*r.y)+6.3*r.z),q=max(w,hP),
    l=min(w/hP,1.)*clamp(.5+(q*.5-abs(hC-c))/hP,0.,1.);l=mix(l,w,smoothstep(.45,.9,hP));al=1.-(1.-al)*(1.-l);sh+=l*(.35+.9*r.y);ws+=l; }
  diffuseColor.a=min(al*1.7,1.)*smoothstep(1.,.60,t)*mix(1.,1.65,smoothstep(.4,.9,hP))*
#ifdef VEIL
(.10+.90*vThin);
#else
(.38+.62*vThin);
#endif
sampledDiffuseColor.r=.0245*sh/ws;if(diffuseColor.a<.03)discard; }
else { diffuseColor.a=hA;   // locks from the texture: keep what single hairs cover in the smaller pictures, and let the tips fade
#if defined( ALPHA_TO_COVERAGE ) || defined( VEIL ) || defined( CORE )
float hL=.5*log2(max(max(dot(hU,hU),dot(hV,hV)),1.)),hG=smoothstep(1.2,3.2,hL);diffuseColor.a=mix(smoothstep(.1485,.1485+max(hF,.38),hA),min(sampledDiffuseColor.a*2.9,1.)*smoothstep(1.,.70,fract(vMapUv.y)),hG)*(.5+.5*vThin);if(diffuseColor.a<.02)discard;
#else
if(diffuseColor.a<alphaTest)discard;
#endif
}
#ifdef CORE
if(diffuseColor.a<.86||vThin<.85)discard;diffuseColor.a=1.;   // a lock finer than two pixels is drawn soft only
#endif`);
  // sky and sun are graded apart: what the sun touches is never darker than what lies in the shade, also when it comes from behind and only grazes
  s.fragmentShader = s.fragmentShader.replace('#include <opaque_fragment>', '{ const vec3 hY=vec3(.3,.55,.15);vec3 hA=reflectedLight.indirectDiffuse+reflectedLight.indirectSpecular,hD=max(outgoingLight-hA,vec3(0.));float l=dot(outgoingLight,hY),u=smoothstep(.6,2.6,hSun),v=smoothstep(.6,2.6,hLit);float hN=fract(sin(floor(vMapUv.y)*12.99+floor(vMapUv.x*8.)*4.1)*43758.5),hI=1.+.75*smoothstep(.84,.90,hN)-.22*step(hN,.30);outgoingLight=hI*(hA*mix(vec3(2.40,1.98,1.72),vec3(.72,.50,.38),v)+vec3(.0016,.0011,.0008)*min(l*60.,1.)*(1.-v)+mix(hD*vec3(2.40,1.98,1.72),mix(dot(hD,hY)*vec3(1.52,.95,.64),hD,.05)*.23,u));outgoingLight/=1.+dot(outgoingLight,hY)*uExpo/.05; }   // in full sun dark brown stays dark brown, not straw\n#include <opaque_fragment>').replace('sampledDiffuseColor.r/.0148', 'sampledDiffuseColor.r/.0292').replace('vec3(1.,.99,.985)*hB*hE*((hE>1.5?.0240:.0130)*', 'vec3(1.,.80,.63)*(.0240*').replace('.024*k*', '.0620*k*(.25+1.5*hK*hK)*').replace('vec3(.0135)*s1', 'vec3(.0120,.0100,.0084)*s1*(.25+1.5*hK*hK)').replace('vec3(.0018)*s2', 'vec3(.0010,.0006,.00035)*8.*pow(max(dot(geometryViewDir,-directLight.direction)*.5+.5,0.),5.)*(.4+hJ)+vec3(.0030,.0023,.0018)*s2');
}
const _m = new THREE.Matrix4(), _z = V(), _a2 = V(), _h2 = V(), _h3 = V(); function basis(d, s, out) { _z.crossVectors(d, s); return out.setFromRotationMatrix(_m.makeBasis(d, s, _z)); }
const FIST = { L: 1, R: -1 }, _air = {}, _a = V(), _b = V(), _c = V(), _d = V(), _e = V(), _f = V(), _g = V(), _h = V(), _k = V(), _n = V(), _p = Qn(), _q = Qn(), _q2 = Qn(), _q3 = Qn(), _q4 = Qn();
