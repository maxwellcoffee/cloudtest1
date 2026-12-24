// Procedural locomotion: feet lock to the sand where they land, legs are solved with two-bone IK,
// pelvis, spine and arms follow the gait phase, speed, turning, slope and wind.
import * as THREE from 'three';
import { height, normalAt, smooth, WIND } from './world.js';
const { sin, cos, PI, abs, min, max, floor, hypot, sqrt, acos, exp } = Math, V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), Qn = () => new THREE.Quaternion();
const mix = (a, b, t) => a + (b - a) * t, clamp = (x, a, b) => min(b, max(a, x)), wrap = a => Math.atan2(sin(a), cos(a)), damp = (a, b, k, dt) => mix(a, b, 1 - exp(-k * dt));
const X = V(1, 0, 0), Y = V(0, 1, 0), Z = V(0, 0, 1);

export class Walker {
  constructor(gltf, scene, world, cfg = {}) {
    this.world = world; this.env = scene.environment; const man = this.man = new THREE.Group(), root = gltf.scene; man.add(root); scene.add(man); this.b = {}; this.base = {};
    root.traverse(o => { if (o.isBone) { this.b[o.name] = o; this.base[o.name] = { q: o.quaternion.clone(), p: o.position.clone() }; } });
    this.materials(root); man.updateMatrixWorld(true);
    const at = n => man.worldToLocal(this.b[n].getWorldPosition(V())); this.at = at;
    this.leg = {}; for (const [s, sg] of [['L', 1], ['R', -1]]) { const h = at('upperleg01' + s), k = at('lowerleg01' + s), a = at('foot' + s); const fq = this.mq(this.b['foot' + s], Qn());
      const toe = at('toe2-1' + s), splay = Math.atan2(toe.x - a.x, toe.z - a.z); this.leg[s] = { sg, a: h.distanceTo(k), b: k.distanceTo(a), fq, splay, ankle: a.y, ball: hypot(toe.x - a.x, toe.z - a.z) + .015,
        pos: V(sg * .095, 0, 0), yaw: 0, from: V(), fromYaw: 0, to: V(), toYaw: 0, planted: true, w: 0, t: 0, dur: .4, pitch: 0, contact: false, order: null, heel: 0, hu: 0, ov: { w: 0, p: V(), q: Qn() }, pole: V(0, 0, 1), pw: 0 }; }
    this.rootBase = at('root'); this.pos = V(); this.vel = V(); this.yaw = 0; this.speed = 0; this.phase = 0; this.time = 0; this.turn = 0; this.acc = 0; this.pelY = 0; this.lean = V(); this.look = V(); this.blinkT = 2; this.moving = false; this.m = 0; this.j = 0;
    this.body = [0, 0, 0, 0, 0, 0]; this.go = this.face = this.pin = this.stance = null; this.drive = V(); this.lift = this.air = this.hop = 0; this.steps = false; this.course = 0; this.measure();   // hooks for moves.js, see act() below
    this.k = (this.leg.L.a + this.leg.L.b) / .86; this.phase0 = cfg.phase ?? 0; this.cloths = (cfg.cloths ?? []).map(c => new Cloth(scene, this, c)); this.findHair(); this.reset(0, 0, 0);
  }
  reset(x, z, yaw) { this.go = this.face = this.pin = null; this.onReset?.(); this.pos.set(x, height(x, z), z); this.yaw = this.course = yaw; for (const s of 'LR') { const l = this.leg[s]; this.home(l, l.pos); l.yaw = yaw; l.planted = true; l.order = null; } this.pelY = this.pos.y; this.speed = 0; this.vel.set(0, 0, 0); this.moving = false; }
  home(l, out, yaw = this.yaw) { const st = this.stance?.[l.sg > 0 ? 'L' : 'R'], x = st ? st[0] * this.k : l.sg * .098, z = st ? st[1] * this.k : l.sg * .035; out.set(this.pos.x + cos(yaw) * x + sin(yaw) * z, 0, this.pos.z - sin(yaw) * x + cos(yaw) * z); out.y = height(out.x, out.z); return out; }
  materials(root) {
    root.traverse(o => { if (!o.isMesh) return; o.castShadow = o.receiveShadow = true; o.frustumCulled = false; const n = o.material.name, m = o.material; m.envMap = this.env; m.envMapIntensity = 1.7; for (const k of ['map', 'normalMap']) if (m[k]) m[k].anisotropy = 8;
      if (n.includes('skin')) { m.roughness = .50; m.normalScale.set(.9, .9);   // cheap subsurface: light wraps past the terminator, red furthest
        m.onBeforeCompile = s => { s.fragmentShader = s.fragmentShader.replace('#include <lights_physical_pars_fragment>', THREE.ShaderChunk.lights_physical_pars_fragment.replace('vec3 irradiance = dotNL * directLight.color;', 'float dW=dot(geometryNormal,directLight.direction);vec3 wr=vec3(.30,.11,.06);vec3 irradiance=pow(clamp((vec3(dW)+wr)/(1.+wr),0.,1.),vec3(1.15))*directLight.color;')); }; }
      else if (n.includes('eye')) { o.material = new THREE.MeshPhysicalMaterial({ map: m.map, roughness: .35, clearcoat: 1, clearcoatRoughness: .02, envMap: this.env, envMapIntensity: 1.3 }); o.castShadow = false; }
      else if (n.includes('hair')) { m.side = THREE.DoubleSide; m.roughness = .72; m.envMapIntensity = 1; if (n.includes('long')) { m.roughness = .62; m.envMapIntensity = .8; } if (/brow|lash|beard/.test(o.name)) o.castShadow = false; }
      else if (n.includes('suit')) { m.side = THREE.DoubleSide; m.envMapIntensity = 1.35; m.roughness = .88; }
      else if (n.includes('lens')) { o.castShadow = false; const a = m.opacity; o.material = new THREE.MeshPhysicalMaterial({ color: m.color, transparent: true, opacity: a, roughness: .06, clearcoat: 1, clearcoatRoughness: .02, envMap: this.env, envMapIntensity: 1.6, side: THREE.DoubleSide }); } });
  }
  // ---- model-space rotations on top of whatever the bone currently has
  mq(b, out) { out.copy(b.quaternion); for (let p = b.parent; p && p !== this.man; p = p.parent) out.premultiply(p.quaternion); return out; }
  add(name, axis, ang) { const b = this.b[name]; if (!b || abs(ang) < 1e-6) return; this.rotQ(b, _q.setFromAxisAngle(axis, ang)); }
  rotQ(b, r) { this.mq(b.parent, _p); b.quaternion.premultiply(_p).premultiply(r).premultiply(_p.invert()); }
  setQ(b, q) { this.mq(b.parent, _p); b.quaternion.copy(q).premultiply(_p.invert()); }
  mp(b, out) { out.set(0, 0, 0); for (let p = b; p && p !== this.man; p = p.parent) out.multiply(p.scale).applyQuaternion(p.quaternion).add(p.position); return out; }

  // ---- what moves.js uses. go {x,z,run}: walk there instead of where the stick says; face: keep turned to this yaw, stepping sideways if need be; pin {x,z,yaw,y}: held in place (a chair, a bed);
  // stance {L:[x,z,yaw],R:..}: where the feet stand; leg.order {x,z,yaw,dur,lift}: one step; body [x,y,z,pitch,roll,yaw]: pelvis offset; leg.ov: ankle placed by hand (body space); leg.pole/pw: knee direction
  measure() { const at = this.at, R = this.rest = {}, unit = (a, b) => b.clone().sub(a).normalize(), orth = (v, d) => v.clone().addScaledVector(d, -v.dot(d)).normalize(), put = (n, d, side) => { R[n] = { d, s: side, q: this.mq(this.b[n], Qn()), i: basis(d, side, Qn()).invert() }; };
    for (const s of 'LR') { const S = at('upperarm01' + s), E = at('lowerarm01' + s), W = at('wrist' + s), H = at('upperleg01' + s), K = at('lowerleg01' + s), A = at('foot' + s), u = unit(S, E), f = unit(E, W), t = unit(H, K), c = unit(K, A); for (const n of ['upperarm01', 'upperarm02']) put(n + s, u, orth(Z, u)); for (const n of ['lowerarm01', 'lowerarm02']) put(n + s, f, orth(Z, f)); for (const n of ['upperleg01', 'upperleg02']) put(n + s, t, orth(Z, t)); for (const n of ['lowerleg01', 'lowerleg02']) put(n + s, c, orth(Z, c));
      const k3 = at('finger3-1' + s), h = unit(W, k3), kn = orth(at('finger2-1' + s).sub(at('finger5-1' + s)), h), palm = kn.clone().multiplyScalar(-FIST[s]).cross(h).normalize(); R['hand' + s] = { f: h, k: kn, p: palm, len: W.distanceTo(k3), q: this.mq(this.b['wrist' + s], Qn()), i: basis(h, palm, Qn()).invert() }; }
    this.arm = { a: at('upperarm01L').distanceTo(at('lowerarm01L')), b: at('lowerarm01L').distanceTo(at('wristL')) }; this.shY = at('upperarm01L').y; this.headY = at('head').y; }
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
        if (l.planted && l.order?.wait > 0) l.order.wait -= dt; else if (l.planted && l.order) { l.planted = false; l.from.copy(l.pos); l.fromYaw = l.yaw; l.w = 0; l.lift = l.pitch; } else if (l.planted && !pin && !this.steps) { this.home(l, _a); const e = hypot(l.pos.x - _a.x, l.pos.z - _a.z) + abs(wrap(l.yaw - this.yaw - this.toe(l))) * .13; if (e > .085 && !swinging) { l.planted = false; swinging = 1; l.from.copy(l.pos); l.fromYaw = l.yaw; l.w = 0; l.lift = l.pitch; } }
        if (!l.planted) { const o = l.order; l.w += dt / (o?.dur ?? (this.stance ? .30 : .42)); if (o) { l.to.set(o.x, 0, o.z); l.toYaw = o.yaw; } else { this.home(l, l.to); l.toYaw = this.yaw + this.toe(l); } }
      }
      if (!l.planted) {
        const w = min(1, l.w), e = clamp(w - sin(2 * PI * w) / (2 * PI) * .72, 0, 1); l.pos.lerpVectors(l.from, l.to, e); const g = height(l.pos.x, l.pos.z), far = hypot(l.to.x - l.from.x, l.to.z - l.from.z), lift = l.order?.lift ?? min(.05 + .05 * far, .14) + .10 * j;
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
    const calm = this.wind ?? 1, windF = calm * (WIND.x * sin(this.yaw) + WIND.z * cos(this.yaw)), windS = calm * (WIND.x * cos(this.yaw) - WIND.z * sin(this.yaw)), gust = .6 + .4 * sin(T * .5) * sin(T * .23 + 1);
    this.lift = this.man.position.y - this.pelY - this.air;   // someone (a trampoline, a swing) raised the body since the last frame
    this.pelY = this.pin ? damp(this.pelY, P.y, 14, dt) : P.y > this.pelY + .4 || P.y < this.pelY - .4 ? P.y : damp(this.pelY, min(P.y, (L.L.pos.y + L.R.pos.y) / 2 * .5 + P.y * .5), 14, dt);
    this.man.position.set(P.x, this.pelY + (this.air = this.hop), P.z); this.man.rotation.y = this.yaw;
    const side = cos(wrap(this.course - this.yaw)), O = this.body, held = O[1] < -.02 || !!this.pin; const pelvisYaw = .115 * side * cos(ph) * g * (1 + .35 * j), roll = -.055 * cos(2 * PI * (this.phase - mid)) * g;     // left foot strikes at 0
    let crouch = .012 + .020 * g + .035 * j; const rb = B.root;
    const setRoot = drop => { _a.set(this.rootBase.x + sway + O[0], this.rootBase.y - drop + bob + O[1], this.rootBase.z + this.lean.z * .10 + O[2]); this.mq(rb.parent, _p).invert(); this.mp(rb.parent, _b); rb.position.copy(_a.sub(_b).applyQuaternion(_p)); };
    this.add('root', Z, O[4]); this.add('root', X, O[3]); this.add('root', Y, O[5]);
    this.add('root', Y, -pelvisYaw); this.add('root', Z, roll - this.lean.x * .5); this.add('root', X, this.lean.z * .45);
    // ankle targets in model space
    const ankles = () => { for (const s of 'LR') { const l = L[s]; normalAt(l.pos.x, l.pos.z, _n); const pitch = l.pitch + l.hu, pv = pitch >= 0 ? l.ball : -.055, yw = l.yaw - this.yaw + (l.sg * .05); l.q ??= Qn(); l.t3 ??= V();
      _q2.setFromUnitVectors(Y, _n.applyAxisAngle(Y, -this.yaw).lerp(Y, l.planted ? .1 : .6).normalize()); _q3.setFromAxisAngle(Y, yw - 0).premultiply(_q2); _q4.setFromAxisAngle(X, pitch); l.q.copy(_q3).multiply(_q4);
      _a.copy(l.pos).sub(this.man.position).applyAxisAngle(Y, -this.yaw); _b.set(0, 0, pv).applyQuaternion(_q3); _c.set(0, l.ankle - .012, -pv).applyQuaternion(l.q); l.t3.copy(_a).add(_b).add(_c); if (l.ov.w > 0) { l.t3.lerp(l.ov.p, l.ov.w); l.q.slerp(l.ov.q, l.ov.w); } } }; ankles();
    if (held || this.steps) { setRoot(crouch); for (const s of 'LR') { const l = L[s]; const short = l.planted ? this.mp(B['upperleg01' + s], _a).distanceTo(l.t3) - (l.a + l.b) * .992 : 0; l.hu = clamp(damp(l.hu, max(0, l.hu + short / l.ball * 1.3 - (short < 0 ? .02 : 0)), short > 0 ? 45 : 14, dt), 0, 1.05); } ankles(); } else for (const s of 'LR') L[s].hu = damp(L[s].hu, 0, 12, dt);   // a leg at full stretch first lifts its heel
    setRoot(crouch); for (let i = 0; i < (this.pin ? 0 : 3); i++) { let ex = 0; for (const s of 'LR') { const l = L[s], d = this.mp(B['upperleg01' + s], _a).distanceTo(l.t3); ex = max(ex, d - (l.a + l.b) * .9965); } if (ex <= 0) break; crouch += ex * 1.12; setRoot(crouch); }
    this.dropS = damp(this.dropS ?? crouch, crouch, crouch > (this.dropS ?? 0) ? 40 : 10, dt); setRoot(this.dropS);
    for (const s of 'LR') { const l = L[s], up = B['upperleg01' + s], lo = B['lowerleg01' + s], ft = B['foot' + s], H = this.mp(up, _h), K = this.mp(lo, _k); _d.copy(l.t3).sub(H); const d = clamp(_d.length(), held ? .16 : .35, (l.a + l.b) * .9985); _d.normalize();
      const ca = clamp((l.a * l.a + d * d - l.b * l.b) / (2 * l.a * d), -1, 1), sa = sqrt(1 - ca * ca), fy = (l.yaw - this.yaw) * .55; _e.set(sin(fy) + l.sg * .07, 0, cos(fy)); if (l.pw > 0) _e.lerp(l.pole, l.pw); _e.addScaledVector(_d, -_e.dot(_d)).normalize();
      _g.copy(H).addScaledVector(_d, l.a * ca).addScaledVector(_e, l.a * sa); this.rotQ(up, _q.setFromUnitVectors(_a.copy(K).sub(H).normalize(), _b.copy(_g).sub(H).normalize()));
      if (l.pw > 0) { _a.copy(_g).sub(H).normalize(); _b.copy(_e).addScaledVector(_a, -_e.dot(_a)).normalize(); _h2.copy(_a); this.aim('upperleg01' + s, _h2, _b, .5 * l.pw); this.aim('upperleg02' + s, _h2, _b, l.pw); }
      this.mp(lo, K); const A = this.mp(ft, _c); _b.copy(H).addScaledVector(_d, d); this.rotQ(lo, _q.setFromUnitVectors(_a.copy(A).sub(K).normalize(), _b.sub(K).normalize()));
      if (l.pw > 0) { _h3.copy(_e).addScaledVector(_h2, -_e.dot(_h2)).normalize(); const cb = _b.dot(_h2), sb = -_b.dot(_h3); _a.copy(_h2).multiplyScalar(sb).addScaledVector(_h3, cb); _h3.copy(_b); _b.copy(_a).addScaledVector(_h3, -_a.dot(_h3)).normalize(); this.aim('lowerleg01' + s, _h3, _b, l.pw); }
      this.setQ(ft, _q.copy(l.q).multiply(l.fq)); const bend = l.planted && l.pitch > 0 ? -min(.62, l.pitch * .85) : 0; if (bend) { _a.set(1, 0, 0).applyQuaternion(l.q); for (const t of '12345') this.add(`toe${t}-1${s}`, _a, bend); } }
    // trunk: shoulders counter the hips, head stays level and looks where the camera looks
    const tw = pelvisYaw * 1.75; this.add('spine04', Y, tw * .35); this.add('spine03', Y, tw * .35); this.add('spine02', Y, tw * .35); this.add('spine04', Z, -roll * .6 + this.lean.x * -.25); this.add('spine02', Z, -roll * .55);
    this.add('spine03', X, this.lean.z * .5 - .008 * br + .015 * windF * -gust); this.add('spine01', X, .02 * j - .010 * br); this.add('spine03', Z, .022 * windS * gust);
    const lp = this.lookP = damp(this.lookP ?? 0, lookPitch, 4, dt), ly = clamp(wrap(lookYaw - this.yaw), -1.05, 1.05) * (abs(wrap(lookYaw - this.yaw)) > 2.3 ? 0 : 1); this.look.x = damp(this.look.x, ly * .8 + this.turn * .10, 4.5, dt);
    const hy = this.look.x - tw * .05; this.add('neck01', Y, hy * .2); this.add('neck02', Y, hy * .3 - .16); this.add('head', Y, hy * .5 - .02); this.add('neck02', X, -this.lean.z * .5 + .02); this.add('head', X, -this.lean.z * .45 + bob * .6 + .03 + lp); this.add('head', Z, this.lean.x * .6 - .02 * windS * gust);
    for (const s of 'LR') { const l = L[s], k = cos(ph + (l.sg > 0 ? PI : 0)), sw = mix(.40, .66, j) * g * clamp(v / 1.35, .35, 1.1), a = -k * sw + .05 * g - .05 * j; const lag = cos(ph + (l.sg > 0 ? PI : 0) - .45);
      this.add('clavicle' + s, Z, l.sg * (.012 * br + .02 * j)); this.add('clavicle' + s, Y, -k * .05 * g * 1); this.add('upperarm01' + s, X, a * .92 + this.lean.z * -.35); this.add('upperarm01' + s, Z, l.sg * (.05 * g + .10 * j)); this.add('upperarm01' + s, Y, -l.sg * .22 * j);
      const fl = -(.10 * g + .26 * g * max(0, lag) + j * (1.12 + .22 * lag)); _a.set(1, 0, 0).applyAxisAngle(Y, -l.sg * .28 * j); this.add('lowerarm01' + s, _a, fl); this.add('wrist' + s, X, -.10 * lag * g);
      const cu = .16 + .10 * g + .42 * j; _a.copy(this.mp(B['finger5-1' + s], _b)).sub(this.mp(B['finger2-1' + s], _c)).normalize(); _e.copy(_a); for (const f of '2345') for (const q of '123') this.add(`finger${f}-${q}${s}`, _e, FIST[s] * cu * (.8 + .1 * f)); }
    this.overlay?.(this, dt, lookYaw, lookPitch);   // moves.js layers sword work, sitting, reaching... on top of the gait
    // blinks
    this.blinkT -= dt; if (this.blinkT < -.26) this.blinkT = 1.6 + Math.random() * 3.6; const bt = -this.blinkT, c = bt > 0 ? smooth(0, .07, bt) * (1 - smooth(.1, .26, bt)) : 0; for (const s of 'LR') this.mq(B.head, _q2), _a.set(1, 0, 0).applyQuaternion(_q3.copy(_q2).multiply(this.hq ??= this.headBase())), this.add('orbicularis03' + s, _a, .27 * c + .015), this.add('orbicularis04' + s, _a, -.05 * c);
    this.man.updateMatrixWorld(true);
  }
  headBase() { let q = this.base.head.q.clone(); for (let p = this.b.head.parent; p && p !== this.man; p = p.parent) q.premultiply(this.base[p.name]?.q ?? p.quaternion); return q.invert(); }

  capsules() { const pt = n => this.b[n].getWorldPosition(V()), k = this.k, cap = [[pt('root'), pt('spine03'), .150 * k], [pt('spine03'), pt('spine01'), .150 * k], [pt('spine01'), pt('neck02'), .075 * k]]; for (const s of 'LR') cap.push([pt('clavicle' + s), pt('upperarm01' + s), .068 * k], [pt('upperarm01' + s), pt('lowerarm01' + s), .062 * k], [pt('upperleg01' + s), pt('lowerleg01' + s), .105 * k]); return cap; }
  soft(dt) { if (dt <= 0 || !(this.cloths.length || this.chains.length)) return; const cap = this.capsules(); for (const c of this.cloths) c.step(dt, this, cap); this.hair(dt, cap.slice(0, 3).concat(cap.filter((_, i) => i > 2 && i % 3 === 0))); }
  // ---- long hair: chains of bones that swing, catch the wind and slide over the shoulders
  findHair() { this.chains = []; for (let j = 0; this.b[`hair${j}_0`]; j++) { const bones = []; for (let k = 0; this.b[`hair${j}_${k}`]; k++) bones.push(this.b[`hair${j}_${k}`]); const n = bones.length, rest = bones.map((b, k) => k + 1 < n ? bones[k + 1].position.clone() : V(0, bones[k].position.length() || .07, 0)); this.chains.push({ bones, rest, len: rest.map(r => r.length()), p: null, o: null }); } }
  hair(dt, cap) {
    if (!this.chains.length) return; const T = this.time, h = 1 / 90; this.ht = min((this.ht ?? 0) + dt, 4 * h); const n = floor(this.ht / h); this.ht -= n * h; const hq = this.b.head.getWorldQuaternion(Qn()), sq = this.b.spine01.getWorldQuaternion(Qn());
    for (const c of this.chains) { const N = c.bones.length, root = c.bones[0].getWorldPosition(V()); if (!c.p || c.p[0].distanceTo(root) > 1.5) { c.p = [root.clone()]; for (let k = 0; k < N; k++) c.p.push(c.bones[k].localToWorld(c.rest[k].clone())); c.o = c.p.map(q => q.clone()); c.sh = c.p.slice(1).map((q, k) => q.clone().sub(c.p[k]).applyQuaternion(_q.copy(sq).invert())); }
      for (let it = 0; it < n; it++) { c.o[0].copy(c.p[0]); c.p[0].lerp(root, 1 / (n - it)); const rd = _e.copy(c.p[0]).sub(c.o[0]); for (let k = 1; k <= N; k++) { const p = c.p[k], o = c.o[k], ph = p.x * 6 + p.y * 5 - T * 6; _a.copy(p).sub(o).sub(rd).multiplyScalar(.95).addScaledVector(rd, .990); o.copy(p); p.add(_a); const g = (.55 + .45 * sin(ph)) * (1.1 + .9 * sin(T * .8)) * (k / N); p.x += WIND.x * g * 1.7 * h * h; p.z += WIND.z * g * 1.7 * h * h; p.y -= 9.8 * h * h;
            _b.copy(c.sh[k - 1]).applyQuaternion(sq).add(c.p[k - 1]); p.lerp(_b, .055 * (1 - .55 * k / N)); }   // styled shape pulls back gently
        for (let r = 0; r < 3; r++) { for (let k = 1; k <= N; k++) { const L = c.len[k - 1]; _d.copy(c.p[k]).sub(c.p[k - 1]); const d = _d.length() || 1e-5; c.p[k].addScaledVector(_d, (L - d) / d); }
          for (const [a, b, R] of cap) { _d.copy(b).sub(a); const L2 = _d.lengthSq(); for (let k = 1; k <= N; k++) { const p = c.p[k], t = clamp(_a.copy(p).sub(a).dot(_d) / L2, 0, 1); _a.addScaledVector(_d, -t); const q = _a.length(); if (q < R) p.addScaledVector(_a, R / (q || 1e-5) - 1); } } } }
      for (let k = 0; k < N; k++) { const b = c.bones[k]; b.quaternion.copy(this.base[b.name].q); b.updateWorldMatrix(false, false); _a.copy(c.rest[k]).normalize(); _b.copy(c.p[k + 1]).sub(b.getWorldPosition(_c)).normalize(); b.getWorldQuaternion(_q).invert(); _b.applyQuaternion(_q); b.quaternion.multiply(_q2.setFromUnitVectors(_a, _b)); b.updateWorldMatrix(false, false); } }
  }
}

// ---- a strip of Verlet cloth pinned to a bone (sash ends)
class Cloth {
  constructor(scene, me, { bone, pins, w, h, cols = 4, rows = 12, color, wind = 1 }) {
    this.W = cols; this.H = rows; this.sx = w / (cols - 1); this.sy = h / (rows - 1); this.wind = wind; this.bone = me.b[bone]; me.man.updateMatrixWorld(true); this.pins = pins.map(p => this.bone.worldToLocal(me.man.localToWorld(p.clone()))); this.t = 0;
    const g = new THREE.PlaneGeometry(1, 1, cols - 1, rows - 1), o = this.mesh = new THREE.Mesh(g, new THREE.MeshStandardMaterial({ color, side: THREE.DoubleSide, roughness: .95, envMap: me.env, envMapIntensity: 1.7 })); o.castShadow = o.receiveShadow = true; o.frustumCulled = false; scene.add(o);
  }
  step(dt, me, cap) {
    const { W, H, sx, sy, bone, pins } = this, N = W * H, h = 1 / 120, T = me.time; bone.localToWorld(_a.copy(pins[0]));
    if (!this.p || hypot(this.p[0] - _a.x, this.p[2] - _a.z) > 1.5) { this.p = new Float32Array(N * 3); for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) { bone.localToWorld(_a.copy(pins[x])); this.p.set([_a.x, _a.y - y * sy, _a.z], (y * W + x) * 3); } this.o = this.p.slice(); }
    const p = this.p, o = this.o; this.t = min(this.t + dt, 5 * h);
    while (this.t >= h) { this.t -= h; const gu = this.wind * (me.wind ?? 1) * (.8 + 1.6 * (.5 + .5 * sin(T * .9)) * (.6 + .4 * sin(T * 2.7 + 1)));
      for (let i = W; i < N; i++) { const k = i * 3, ph = p[k] * 9 + p[k + 1] * 11 + p[k + 2] * 9 - T * 9, tu = 1 + 1.1 * sin(ph), vx = (p[k] - o[k]) / h, vy = (p[k + 1] - o[k + 1]) / h, vz = (p[k + 2] - o[k + 2]) / h; o[k] = p[k]; o[k + 1] = p[k + 1]; o[k + 2] = p[k + 2]; p[k] += vx * h * .994 + (WIND.x * gu * tu - vx) * 1.4 * h * h; p[k + 1] += vy * h * .994 + (-9.8 - vy * 1.2) * h * h; p[k + 2] += vz * h * .994 + (WIND.z * gu * tu - vz) * 1.4 * h * h; }
      for (let i = 0; i < W; i++) { bone.localToWorld(_a.copy(pins[i])); p[i * 3] = o[i * 3] = _a.x; p[i * 3 + 1] = o[i * 3 + 1] = _a.y; p[i * 3 + 2] = o[i * 3 + 2] = _a.z; }
      const link = (a, b, r, k) => { a *= 3; b *= 3; const dx = p[b] - p[a], dy = p[b + 1] - p[a + 1], dz = p[b + 2] - p[a + 2], d = sqrt(dx * dx + dy * dy + dz * dz) || 1e-5, wa = a < W * 3 ? 0 : 1, wb = b < W * 3 ? 0 : 1; if (!(wa + wb)) return; const f = (d - r) / d * k / (wa + wb); p[a] += dx * f * wa; p[a + 1] += dy * f * wa; p[a + 2] += dz * f * wa; p[b] -= dx * f * wb; p[b + 1] -= dy * f * wb; p[b + 2] -= dz * f * wb; };
      for (let it = 0; it < 6; it++) { for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) { const i = y * W + x; if (y) link(i - W, i, sy, 1); if (x) link(i - 1, i, sx, .9); if (x && y) { link(i - W - 1, i, hypot(sx, sy), .3); link(i - W, i - 1, hypot(sx, sy), .3); } if (y > 1) link(i - 2 * W, i, 2 * sy, .08); }
        for (const [a, b, r0] of cap) { const r = r0 + .02; _d.copy(b).sub(a); const L2 = _d.lengthSq(); for (let i = W; i < N; i++) { const k = i * 3, t = clamp(((p[k] - a.x) * _d.x + (p[k + 1] - a.y) * _d.y + (p[k + 2] - a.z) * _d.z) / L2, 0, 1), dx = p[k] - a.x - _d.x * t, dy = p[k + 1] - a.y - _d.y * t, dz = p[k + 2] - a.z - _d.z * t, q = dx * dx + dy * dy + dz * dz; if (q < r * r) { const f = r / sqrt(q || 1e-9) - 1; p[k] += dx * f; p[k + 1] += dy * f; p[k + 2] += dz * f; } } } }
    }
    this.mesh.geometry.attributes.position.array.set(p); this.mesh.geometry.attributes.position.needsUpdate = true; this.mesh.geometry.computeVertexNormals();
  }
}
const _m = new THREE.Matrix4(), _z = V(), _a2 = V(), _h2 = V(), _h3 = V(); function basis(d, s, out) { _z.crossVectors(d, s); return out.setFromRotationMatrix(_m.makeBasis(d, s, _z)); }
const FIST = { L: 1, R: -1 }, _a = V(), _b = V(), _c = V(), _d = V(), _e = V(), _f = V(), _g = V(), _h = V(), _k = V(), _n = V(), _p = Qn(), _q = Qn(), _q2 = Qn(), _q3 = Qn(), _q4 = Qn();
