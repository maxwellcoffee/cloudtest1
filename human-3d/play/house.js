// The house: loads its parts, knows its floor, walls and furniture, runs the mirrors and shows only the rooms that can be seen.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { Reflector } from 'three/addons/objects/Reflector.js';
import { HOME, setFloor } from './world.js';
import { createLight } from './house/light.js';
import { createArt } from './house/art.js';
const { abs, min, max, hypot, sin, cos, atan2, PI, sign } = Math, FLOOR = HOME.y + .10;   // world height of the living-room carpet
export const PARTS = ['shell', 'living_n', 'living_s', 'movement', 'dining', 'kitchen', 'hall', 'bathroom', 'office', 'bedroom'];
const PART = { living: ['living_n', 'living_s'] }, EDGE = ['movement', 'dining', 'kitchen'];   // which files a room is made of; the long room is one space with three names

export async function createHouse(G) {
  const plan = await (await fetch('./house/plan.json')).json(), group = new THREE.Group(), T = plan.wall; group.position.set(HOME.x, FLOOR, HOME.z); group.name = 'house'; G.scene.add(group);
  const rooms = Object.entries(plan.rooms), IN = (r, x, z, e = 0) => x > r.x0 - e && x < r.x1 + e && z > r.z0 - e && z < r.z1 + e;
  const roomAt = (x, z) => { x -= HOME.x; z -= HOME.z; for (const [id, r] of rooms) if (IN(r, x, z)) return id; for (const [id, r] of rooms) if (IN(r, x, z, T)) return id; return null; };
  setFloor((x, z) => { x -= HOME.x; z -= HOME.z; for (const s of plan.steps) if (IN(s, x, z)) return FLOOR + s.y; let y = null; for (const [, r] of rooms) if (IN(r, x, z, T * .6)) y = max(y ?? -9, r.y); return y === null ? null : FLOOR + y; });

  // ---- what stops a body: { x0, z0, x1, z1, y0, y1 } in house metres, or turned boxes { x, z, w, d, ry, h }, or posts { x, z, r, h }
  const boxes = [], turned = [], posts = [];
  for (const w of plan.walls) { const [ax, az] = w.a, [bx, bz] = w.b, L = hypot(bx - ax, bz - az), ux = (bx - ax) / L, uz = (bz - az) / L, seg = (s, e, y0, y1) => { if (e - s < .01) return; const p = [ax + ux * s, ax + ux * e], q = [az + uz * s, az + uz * e], t = T / 2; boxes.push({ x0: min(...p) - t * abs(uz), x1: max(...p) + t * abs(uz), z0: min(...q) - t * abs(ux), z1: max(...q) + t * abs(ux), y0, y1, wall: true }); };
    let at = 0; for (const o of [...w.open].sort((a, b) => a.s - b.s)) { seg(at, o.s, 0, w.top); if (o.kind === 'window') seg(o.s, o.e, 0, o.y0); seg(o.s, o.e, o.y1, w.top); if (o.kind === 'window') boxes.push({ ...boxes.at(-1), y0: o.y0, y1: o.y1, glass: true }); at = o.e; } seg(at, L, 0, w.top); }
  for (const [, r] of rooms) boxes.push({ ...r, x0: r.x0, x1: r.x1, z0: r.z0, z1: r.z1, y0: r.ceil, y1: r.ceil + .3, lid: true });
  const addCollider = c => { if (c.r) posts.push(c); else if (c.ry) turned.push({ ...c, c: cos(c.ry), s: sin(c.ry) }); else boxes.push(c.w ? { x0: c.x - c.w / 2, x1: c.x + c.w / 2, z0: c.z - c.d / 2, z1: c.z + c.d / 2, y0: 0, y1: c.h ?? 1 } : c); return c; };
  const inside = p => p.x > HOME.x - 11 && p.x < HOME.x + 6.67 && p.z > HOME.z - 7.1 && p.z < HOME.z + 5.7 && roomAt(p.x, p.z) !== null;
  function resolve(P, r, w) {
    let x = P.x - HOME.x, z = P.z - HOME.z; if (x < -13 || x > 10 || z < -10 || z > 9) return; const x_ = x, z_ = z;
    const box = (px, pz, x0, x1, z0, z1) => { const cx = min(x1, max(x0, px)), cz = min(z1, max(z0, pz)), dx = px - cx, dz = pz - cz, d = hypot(dx, dz); if (d >= r) return null; if (d > 1e-5) return [dx / d * (r - d), dz / d * (r - d)]; const l = px - x0, R = x1 - px, t = pz - z0, b = z1 - pz, m = min(l, R, t, b); return m === l ? [-l - r, 0] : m === R ? [R + r, 0] : m === t ? [0, -t - r] : [0, b + r]; };
    for (let it = 0; it < 3; it++) { let any = false;
      for (const b of boxes) { if (b.lid || b.y0 > 1.7 || b.off) continue; const m = box(x, z, b.x0, b.x1, b.z0, b.z1); if (m) { x += m[0]; z += m[1]; any = true; } }
      for (const b of turned) { if (b.off) continue; const dx = x - b.x, dz = z - b.z, lx = dx * b.c - dz * b.s, lz = dx * b.s + dz * b.c, m = box(lx, lz, -b.w / 2, b.w / 2, -b.d / 2, b.d / 2); if (m) { x += m[0] * b.c + m[1] * b.s; z += -m[0] * b.s + m[1] * b.c; any = true; } }
      for (const c of posts) { if (c.off) continue; const dx = x - c.x, dz = z - c.z, d = hypot(dx, dz) || 1e-4; if (d < c.r + r) { const k = (c.r + r - d) / d; x += dx * k; z += dz * k; any = true; } }
      if (!any) break; }
    const mx = x - x_, mz = z - z_, m = hypot(mx, mz); if (m < 1e-6) return; P.x += mx; P.z += mz; if (w) { const f = -(sin(w.yaw) * mx + cos(w.yaw) * mz) / m; if (f > .2) w.speed *= 1 - .16 * f * f; }
  }
  // straight-line test against walls, ceilings and furniture, for cameras: distance or Infinity
  function cast(from, dir, far) { const ox = from.x - HOME.x, oy = from.y - FLOOR, oz = from.z - HOME.z; let best = far; if (ox < -20 || ox > 17 || oz < -17 || oz > 16) return Infinity;
    for (const b of boxes) { if (b.off || (b.x0 <= ox && ox <= b.x1 && b.z0 <= oz && oz <= b.z1 && b.y0 <= oy && oy <= b.y1)) continue; let t0 = 0, t1 = best; for (const [o, d, a, c] of [[ox, dir.x, b.x0, b.x1], [oy, dir.y, b.y0, b.y1], [oz, dir.z, b.z0, b.z1]]) { if (abs(d) < 1e-7) { if (o < a || o > c) { t1 = -1; break; } continue; } let p = (a - o) / d, q = (c - o) / d; if (p > q) [p, q] = [q, p]; t0 = max(t0, p); t1 = min(t1, q); if (t0 > t1) break; } if (t0 <= t1 && t0 < best) best = t0; }
    return best < far ? best : Infinity; }

  // ---- mirrors: only the nearest one in view is live
  const mirrors = plan.mirrors.map(m => { const g = new THREE.PlaneGeometry(m.w, m.h), r = new Reflector(g, { textureWidth: 512, textureHeight: 512, multisample: 4, clipBias: .002, color: 0xf2f4f3 }); r.position.set(...m.at); r.rotation.set(-m.tilt * PI / 180, m.yaw * PI / 180, 0, 'YXZ'); group.add(r);
    const dull = new THREE.Mesh(g, new THREE.MeshStandardMaterial({ color: 0x9a948a, metalness: .9, roughness: .12, envMapIntensity: .5 })); dull.position.copy(r.position); dull.rotation.copy(r.rotation); group.add(dull); r.visible = false; return { ...m, r, dull, n: new THREE.Vector3(sin(m.yaw * PI / 180), 0, cos(m.yaw * PI / 180)) }; });
  const v = new THREE.Vector3(), light = await createLight(G, plan, group);   // baked daylight; without its files everything keeps the light of the sky
  // Each keeps its own picture (house/mirrors.js shows the last one while another glass has its turn). Only the part of the glass that is in view is drawn, as sharp as the screen, and what lies outside that part is not even looked at
  const pic = { w: 512, h: 512 }, mc = new THREE.PerspectiveCamera(), full = new THREE.Vector2(), N3 = new THREE.Vector3(), W3 = new THREE.Vector3(), E3 = new THREE.Vector3(), T3 = new THREE.Vector3(), R4 = new THREE.Matrix4(), C4 = new THREE.Matrix4(), P4 = new THREE.Plane(), q4 = new THREE.Vector4(), n4 = new THREE.Vector4(), cs = Array.from({ length: 4 }, () => new THREE.Vector4()), crop = { x0: 0, x1: 0, y0: 0, y1: 0 }; let mirrorMax = 1100; mc.layers.enableAll();
  function sizeMirrors(most = mirrorMax) { mirrorMax = most; const s = G.renderer.getDrawingBufferSize(full), k = min(1, most / max(s.x, s.y)); pic.w = max(2, Math.round(s.x * k)); pic.h = max(2, Math.round(s.y * k)); }
  // the eye behind the glass, and which part of its picture the glass takes up; false when none of it is in view
  function behind(r, cam) {
    r.updateWorldMatrix(true, false); W3.setFromMatrixPosition(r.matrixWorld); E3.setFromMatrixPosition(cam.matrixWorld); R4.extractRotation(r.matrixWorld); N3.set(0, 0, 1).applyMatrix4(R4); v.subVectors(W3, E3); if (v.dot(N3) > 0) return false;
    v.reflect(N3).negate().add(W3); R4.extractRotation(cam.matrixWorld); T3.set(0, 0, -1).applyMatrix4(R4).add(E3); T3.subVectors(W3, T3).reflect(N3).negate().add(W3); mc.position.copy(v); mc.up.set(0, 1, 0).applyMatrix4(R4).reflect(N3); mc.lookAt(T3); mc.far = cam.far; mc.updateMatrixWorld(); mc.projectionMatrix.copy(cam.projectionMatrix);
    const g = r.geometry; if (!g.boundingBox) g.computeBoundingBox(); const b = g.boundingBox; R4.multiplyMatrices(mc.projectionMatrix, mc.matrixWorldInverse).multiply(r.matrixWorld); [[b.min.x, b.min.y], [b.max.x, b.min.y], [b.max.x, b.max.y], [b.min.x, b.max.y]].forEach(([x, y], i) => cs[i].set(x, y, b.max.z, 1).applyMatrix4(R4));
    crop.x0 = crop.y0 = 9; crop.x1 = crop.y1 = -9; const put = (x, y, w) => { x /= w; y /= w; crop.x0 = min(crop.x0, x); crop.x1 = max(crop.x1, x); crop.y0 = min(crop.y0, y); crop.y1 = max(crop.y1, y); }; for (let i = 0; i < 4; i++) { const a = cs[i], c = cs[(i + 1) % 4]; if (a.w > .02) put(a.x, a.y, a.w); if (a.w > .02 !== c.w > .02) { const t = (.02 - a.w) / (c.w - a.w); put(a.x + (c.x - a.x) * t, a.y + (c.y - a.y) * t, .02); } }
    crop.x0 = max(-1, crop.x0); crop.x1 = min(1, crop.x1); crop.y0 = max(-1, crop.y0); crop.y1 = min(1, crop.y1); return crop.x1 - crop.x0 > .002 && crop.y1 - crop.y0 > .002; }
  function reflect(m, R, scene, cam) {
    const r = m.r; if (cam !== G.cam || !behind(r, cam) || m.has && !inHouse && W3.distanceTo(E3) > 5) return; m.has = true; /* seen from the yard, small behind the blinds, the last picture will do */ const pool = r.getRenderTarget(), W = pic.w, H_ = pic.h; if (pool.width !== W || pool.height !== H_) pool.setSize(W, H_); const x0 = max(0, Math.floor((crop.x0 + 1) / 2 * W) - 2), x1 = min(W, Math.ceil((crop.x1 + 1) / 2 * W) + 2), y0 = max(0, Math.floor((crop.y0 + 1) / 2 * H_) - 2), y1 = min(H_, Math.ceil((crop.y1 + 1) / 2 * H_) + 2), w = x1 - x0, h = y1 - y0, p = mc.projectionMatrix, sx = W / w, sy = H_ / h;
    r.material.uniforms.textureMatrix.value.set(.5, 0, 0, .5, 0, .5, 0, .5, 0, 0, .5, .5, 0, 0, 0, 1).multiply(p).multiply(mc.matrixWorldInverse).multiply(r.matrixWorld);
    C4.set(sx, 0, 0, sx - 1 - 2 * x0 / w, 0, sy, 0, sy - 1 - 2 * y0 / h, 0, 0, 1, 0, 0, 0, 0, 1); p.premultiply(C4);   // only this window of the picture
    P4.setFromNormalAndCoplanarPoint(N3, W3).applyMatrix4(mc.matrixWorldInverse); n4.set(P4.normal.x, P4.normal.y, P4.normal.z, P4.constant); const e = p.elements; q4.set((sign(n4.x) + e[8]) / e[0], (sign(n4.y) + e[9]) / e[5], -1, (1 + e[10]) / e[14]); n4.multiplyScalar(2 / n4.dot(q4));
    const go = () => { e[2] = n4.x; e[6] = n4.y; e[10] = n4.z + 1 - .002; e[14] = n4.w; const rt = R.getRenderTarget(); pool.viewport.set(x0, y0, w, h); pool.scissor.set(x0, y0, w, h); pool.scissorTest = true; r.visible = false; R.setRenderTarget(pool); R.state.buffers.depth.setMask(true); if (!R.autoClear) R.clear(); R.render(scene, mc); R.setRenderTarget(rt); r.visible = true; };   // nothing in front of the glass (three's own Reflector does the same)
    const was = seenGlass; seenGlass = shows(m); G.showSelf(true); try { G.world.views.reflect(mc, go); } finally { G.showSelf(false); seenGlass = was; } }
  const fit = m => { m.r.onBeforeRender = (R, scene, cam) => reflect(m, R, scene, cam); return m; }; mirrors.forEach(fit); mirrors.push = (...L) => { L.forEach(fit); return Array.prototype.push.apply(mirrors, L); };   // a room may bring one of its own

  // ---- which rooms can be seen from a point: through every door and opening, through the next one after that, as far as straight lines reach. What hangs in a room is there exactly as long as a line can reach the room
  const gates = []; for (const w of plan.walls) { const [ax, az] = w.a, L = hypot(w.b[0] - ax, w.b[1] - az), ux = (w.b[0] - ax) / L, uz = (w.b[1] - az) / L; for (const o of w.open) { if (o.kind !== 'open') continue; const m = (o.s + o.e) / 2, x = ax + ux * m, z = az + uz * m, a = roomAt(HOME.x + x - uz * .4, HOME.z + z + ux * .4), b = roomAt(HOME.x + x + uz * .4, HOME.z + z - ux * .4); if (a && b && a !== b) gates.push({ a, b, p: [ax + ux * (o.s - .06), az + uz * (o.s - .06)], q: [ax + ux * (o.e + .06), az + uz * (o.e + .06)] }); } }
  { const [m, d, k] = EDGE.map(id => plan.rooms[id]); gates.push({ a: 'movement', b: 'dining', p: [d.x0, d.z0], q: [d.x1, d.z0] }, { a: 'movement', b: 'kitchen', p: [k.x0, k.z0], q: [k.x1, k.z0] }, { a: 'dining', b: 'kitchen', p: [d.x0, m.z1], q: [d.x0, d.z1] }); }   // no walls between these
  const wrap = a => atan2(sin(a), cos(a));
  function sight(x, z, from, arcs, mid_ = 0, half_ = PI, got = new Set()) { got.add(from); const note = (id, m, h) => arcs && (arcs.get(id) ?? arcs.set(id, []).get(id)).push([m, h]), go = (room, mid, half, was, depth) => { note(room, mid, half); for (const g of gates) { const to = g.a === room ? g.b : g.b === room ? g.a : null; if (!to || was.includes(to) || depth > 5) continue; const a0 = atan2(g.p[0] - x, g.p[1] - z), a1 = atan2(g.q[0] - x, g.q[1] - z), w = wrap(a1 - a0), ux = g.q[0] - g.p[0], uz = g.q[1] - g.p[1], L2 = ux * ux + uz * uz, k = min(1, max(0, ((x - g.p[0]) * ux + (z - g.p[1]) * uz) / L2)), d = hypot(x - g.p[0] - ux * k, z - g.p[1] - uz * k);
        if (d < .35) { got.add(to); go(to, mid, half, [...was, to], depth + 1); continue; }   // standing in the opening
        const c = a0 + w / 2, h = abs(w) / 2 + .02; let lo = -h, hi = h; if (half < PI) { const s = wrap(mid - c); lo = max(lo, s - half); hi = min(hi, s + half); } if (hi - lo < .004) continue; got.add(to); go(to, c + (lo + hi) / 2, (hi - lo) / 2, [...was, to], depth + 1); } }; go(from, mid_, half_, [from], 0); return got; }
  // ---- windows and the front door: the holes between inside and outside. x, z .. u, w along the wall, n out of the house
  const holes = []; for (const w of plan.walls) { const [ax, az] = w.a, L = hypot(w.b[0] - ax, w.b[1] - az), ux = (w.b[0] - ax) / L, uz = (w.b[1] - az) / L; for (const o of w.open) { if (o.kind === 'open') continue; const m = (o.s + o.e) / 2, x = ax + ux * m, z = az + uz * m, a = roomAt(HOME.x + x - uz * .4, HOME.z + z + ux * .4), b = roomAt(HOME.x + x + uz * .4, HOME.z + z - ux * .4); if (!a === !b) continue; const s = a ? 1 : -1; holes.push({ id: o.id, room: a ?? b, x: ax + ux * o.s, z: az + uz * o.s, u: ax + ux * o.e, w: az + uz * o.e, y0: o.y0, y1: o.y1, nx: uz * s, nz: -ux * s, door: o.kind === 'door' }); } }
  // is the front leaf shut? It hangs still in its frame then
  let leaf = null, leaf0 = 0; const shut = h => { if (!h.door) return false; if (!leaf) { leaf = parts.shell?.node('front_door'); if (!leaf) return false; leaf0 = leafRest; } return abs(leaf.rotation.y - leaf0) < .004; }; let leafRest = 0;
  const met = (L, a, h) => !L || L.some(([m, w]) => abs(wrap(a - m)) < w + h);   // does something that covers the angles a -+ h show in one of these arcs?
  // from outside: into every room with a window or an open door this way, and on through the house
  function peek(x, z, arcs) { const got = new Set(); for (const h of holes) { const s = (x - h.x) * h.nx + (z - h.z) * h.nz; if (s < -.05 || shut(h)) continue; if (s < .4 && hypot(x - (h.x + h.u) / 2, z - (h.z + h.w) / 2) < 1.6) { sight(x, z, h.room, arcs, 0, PI, got); continue; } const a0 = atan2(h.x - x, h.z - z), w = wrap(atan2(h.u - x, h.w - z) - a0); sight(x, z, h.room, arcs, a0 + w / 2, abs(w) / 2 + .02, got); } return got; }
  // what shows of the desert from in here: the pyramids from the eye through each hole, or null under the open sky
  const cr3 = new THREE.Vector3(), a3 = new THREE.Vector3(), b3 = new THREE.Vector3(), m3 = new THREE.Vector3();
  G.world.views.openings = V_ => { if (V_.kind === 'eye') survey(); if (!inHouse || G.mode === 'fight' || G.world.away > 0) return null; const e = V_.e, x = e.x - HOME.x, z = e.z - HOME.z, y = e.y - FLOOR, own = V_.kind === 'eye', rooms_ = own ? seenEye : seenGlass, out = []; if (!rooms_) return null;
    for (const h of holes) { if (!rooms_.has(h.room) || shut(h)) continue; const s = (x - h.x) * h.nx + (z - h.z) * h.nz, mx = (h.x + h.u) / 2, mz = (h.z + h.w) / 2; if (s > -.15 && hypot(x - mx, z - mz) < 1.8) return null; if (s >= 0) continue;
      const a0 = atan2(h.x - x, h.z - z), w = wrap(atan2(h.u - x, h.w - z) - a0), a = a0 + w / 2, hw = abs(w) / 2; if (own && !met(arcs.get(h.room), a, hw + .02)) continue; if (!V_.sees(HOME.x + mx, FLOOR + (h.y0 + h.y1) / 2, HOME.z + mz, hypot(h.u - h.x, h.w - h.z, h.y1 - h.y0) / 2)) continue;
      const g = .05, l = hypot(h.u - h.x, h.w - h.z), dx = (h.u - h.x) / l * g, dz = (h.w - h.z) / l * g, C = [[h.x - dx, h.y0 - g, h.z - dz], [h.u + dx, h.y0 - g, h.w + dz], [h.u + dx, h.y1 + g, h.w + dz], [h.x - dx, h.y1 + g, h.z - dz]].map(c => [c[0] - x, c[1] - y, c[2] - z]), p = [h.nx, 0, h.nz, -((h.x + HOME.x) * h.nx + (h.z + HOME.z) * h.nz)]; m3.set(mx - x, (h.y0 + h.y1) / 2 - y, mz - z);
      for (let i = 0; i < 4; i++) { cr3.crossVectors(a3.fromArray(C[i]), b3.fromArray(C[(i + 1) % 4])).normalize(); if (cr3.dot(m3) < 0) cr3.negate(); p.push(cr3.x, cr3.y, cr3.z, -cr3.dot(e)); } out.push({ p, a, w: hw + .02 }); } return out; };
  let inHouse = false, seenEye = null, seenGlass = null, seenAll = null; const arcs = new Map(), every = new Set(rooms.map(q => q[0])), gone = [], ball = new THREE.Sphere();
  const shows = m => { const got = new Set(); for (const k of [-.45, 0, .45]) for (const id of sight(m.r.position.x + m.n.x * .06 + m.n.z * (m.w ?? .5) * k, m.r.position.z + m.n.z * .06 - m.n.x * (m.w ?? .5) * k, m.room)) got.add(id); return got; };   // the rooms a mirror can show
  // where the eye is, what it can see, and the nearest mirror that shows in the picture
  function survey() {
    const c = G.cam.position, x = c.x - HOME.x, z = c.z - HOME.z, r = roomAt(c.x, c.z); H.room = r; arcs.clear(); inHouse = !!r; seenEye = r ? sight(x, z, r, arcs) : hypot(x + 1.6, z + .7) >= 26 ? new Set() : G.mode === 'fight' ? every : peek(x, z, arcs); let best = null, bd = 5.5;
    for (const m of mirrors) { v.copy(c).sub(group.position).sub(m.r.position); const front = v.x * m.n.x + v.z * m.n.z, d = v.length(); if (front > .02 && d < bd && seenEye.has(m.room) && (m.room === r || !arcs.has(m.room) || met(arcs.get(m.room), atan2(-v.x, -v.z), Math.asin(min(1, 1.2 / d)))) && behind(m.r, G.cam)) { bd = d; best = m; } } for (const m of mirrors) { m.r.visible = m === best; m.dull.visible = m !== best; }
    seenGlass = best ? shows(best) : new Set();
    seenAll = new Set([...seenEye, ...seenGlass]); }
  // a thing belongs to the rooms it hangs or stands in, whichever file it came with: some files put a few things on the far side of a wall
  const homes = new WeakMap(), homeOf = (o, x, z, r) => { let h = homes.get(o); if (!h || hypot(h.x - x, h.z - z) > .02) { h = { x, z, ids: new Set() }; const k = min(1.2, max(.3, r)); for (const [a, b] of [[0, 0], [k, 0], [-k, 0], [0, k], [0, -k]]) { const id = roomAt(x + a, z + b); if (id) h.ids.add(id); } homes.set(o, h); } return h.ids; };
  // rooms whose files have things in another room (the silk in the movement room comes with the dining room): those are drawn with the room they are in
  const guests = new Map(), centre = o => { const g = o.geometry; if (!g.boundingSphere) g.computeBoundingSphere(); return ball.copy(g.boundingSphere).applyMatrix4(o.matrixWorld); }, reach = new THREE.Box3(); let counted = 0;
  const count = () => { counted = Object.keys(parts).length; guests.clear(); for (const [room] of rooms) for (const id of PART[room] ?? [room]) parts[id]?.root.traverseVisible(o => { if (!o.isMesh || !o.geometry.attributes.position || o.isSkinnedMesh || o.isInstancedMesh) return; const b = centre(o); if (b.radius < .05 || hypot(b.center.x - HOME.x, b.center.z - HOME.z) < .05) return; const r = roomAt(b.center.x, b.center.z), ids = r && r !== room ? new Set(homeOf(o, b.center.x, b.center.z, b.radius)) : new Set(), g = o.geometry; if (!g.boundingBox) g.computeBoundingBox(); reach.copy(g.boundingBox).applyMatrix4(o.matrixWorld);
    for (const [id, q] of rooms) if (id !== room && min(reach.max.x - HOME.x, q.x1) - max(reach.min.x - HOME.x, q.x0) > .06 && min(reach.max.z - HOME.z, q.z1) - max(reach.min.z - HOME.z, q.z0) > .06) ids.add(id); if (ids.size) (guests.get(room) ?? guests.set(room, new Map()).get(room)).set(o, [...ids]); }); };
  // each picture gets its own rooms, and through a doorway only the things that show in it
  G.world.views.on((V_, again) => { if (again) return; for (const o of gone) o.visible = true; gone.length = 0; const set = V_?.kind === 'eye' ? seenEye : V_?.kind === 'glass' ? seenGlass : seenAll; if (!set) return; for (const [room] of rooms) for (const id of PART[room] ?? [room]) if (parts[id]) parts[id].root.visible = set.has(room);
    if (V_ && G.mode !== 'fight' && !(G.world.away > 0)) { if (counted !== Object.keys(parts).length) { for (const [room] of rooms) for (const id of PART[room] ?? [room]) if (parts[id]) { const r = parts[id].root, was = r.visible; r.visible = true; r.updateMatrixWorld(true); r.visible = was; } count(); } for (const [room, L] of guests) { if (set.has(room)) continue; let any = false; for (const [o, r] of L) if (o.visible && r.some(q => set.has(q))) { any = true; break; } if (!any) continue; for (const id of PART[room] ?? [room]) if (parts[id]) { parts[id].root.visible = true; parts[id].root.traverseVisible(o => { if ((o.isMesh || o.isPoints || o.isLine || o.isSprite) && !o.children.length && !L.get(o)?.some(q => set.has(q))) gone.push(o); }); } } for (const o of gone) o.visible = false; }
    if (V_?.kind !== 'eye' || G.mode === 'fight' || G.world.away > 0) return; const e = V_.e, own = H.room; for (const [room] of rooms) { const L = arcs.get(room); if (room === own || !set.has(room) || !L || L.some(q => q[1] >= PI)) continue; for (const id of PART[room] ?? [room]) parts[id]?.root.traverseVisible(o => { if (!o.isMesh || o.children.length || !o.frustumCulled || o.isInstancedMesh || o.isSkinnedMesh || !o.geometry.attributes.position) return; const g = o.geometry; if (!g.boundingSphere) g.computeBoundingSphere(); ball.copy(g.boundingSphere).applyMatrix4(o.matrixWorld);
      const dx = ball.center.x - e.x, dz = ball.center.z - e.z, d = hypot(dx, dz); if (d <= ball.radius) return; const a = atan2(dx, dz), h = Math.asin(ball.radius / d) + .03; if (met(L, a, h)) return; for (const id of homeOf(o, ball.center.x, ball.center.z, ball.radius)) if (id !== room && set.has(id) && (id === own || met(arcs.get(id), a, h))) return; gone.push(o); }); } for (const o of gone) o.visible = false; });
  // has anything in the house moved that throws a shadow? (people are looked after in game.js)
  let sum0 = 0, sum = 0; const add_ = v_ => { sum = (sum * 31 + Math.round(v_ * 1000)) % 9007199254; }; G.world.views.watch(done => { sum = 0; for (const id in parts) if (parts[id].root.visible) parts[id].root.traverseVisible(o => { if (!o.castShadow || !o.isMesh) return; const e = o.matrixWorld.elements; add_(o.id); add_(e[12]); add_(e[13]); add_(e[14]); add_(e[0]); add_(e[5]); add_(e[6]); add_(e[10]); add_(o.geometry.attributes.position?.version ?? 0); }); if (done) { sum0 = sum; return 0; } return sum !== sum0 ? 1 : 0; });

  // ---- parts: <part>.glb holds what you see, <part>.js what it does. Each is optional.
  const parts = {}, ups = [], art = createArt(G);   // real pictures over the painted ones, once a room stands
  let sweepT = 1, sweepI = 0;
  async function loadPart(id, onPart) {
    light.ask(id); const g = new THREE.Group(); g.name = id; let node = () => null, gltf = null;
    try { const buf = await G.fetchBytes(`./house/${id}.glb`, onPart ?? (() => {})); gltf = await new GLTFLoader().parseAsync(buf, ''); const root = gltf.scene; g.add(root); const by = {}; root.traverse(o => { by[o.userData.name ?? o.name] ??= o; by[o.name] ??= o; if (o.isMesh) { o.castShadow = o.castShadow || !/noshadow/.test(o.name); o.receiveShadow = true; const m = o.material; m.envMapIntensity = .55; if (m.map) m.map.anisotropy = 8; } }); node = n => by[n] ?? null; await light.dress(id, gltf).catch(e => console.warn('light', id, e.message)); } catch (e) { if (!/404/.test(e.message)) console.warn('house part', id, e.message); }
    group.add(g); g.updateMatrixWorld(true); const p = parts[id] = { id, root: g, node, gltf }; if (id === 'shell') leafRest = node('front_door')?.rotation.y ?? 0;
    try { const mod = (await import(`./house/${id}.js`)).default; (mod.colliders ?? []).forEach(addCollider); p.mod = mod; const r = await mod.setup?.(G, p); if (r?.update) ups.push([id, r.update]); } catch (e) { if (!/Failed to fetch|404|error loading/i.test(e.message)) console.error('house part', id, e); }
    light.sweep(id, g); G.emit('part', id); art.hang(id, p); return p;
  }
  const H = { plan, group, parts, FLOOR, HOME, roomAt, inside, resolve, cast, mirrors, addCollider, loadPart, light, art, room: 'living', sizeMirrors,
    // can somebody at x, z (world) with this much room around show in that picture? Through the rooms, and through a window or an open door
    sees(V_, x, z, r = 1, y = FLOOR + .9) { const own = V_.kind === 'eye', set = own ? seenEye : seenGlass; if (!set || G.mode === 'fight' || G.world.away > 0) return true; const ids = new Set(); for (const [a, b] of [[0, 0], [.5, 0], [-.5, 0], [0, .5], [0, -.5]]) ids.add(roomAt(x + a, z + b)); if (ids.has(null) && V_.through(x, y, z, r + .4)) return true;
      const dx = x - V_.e.x, dz = z - V_.e.z, d = hypot(dx, dz); for (const id of ids) if (id && set.has(id) && (!own || d <= r || met(arcs.get(id), atan2(dx, dz), Math.asin(r / d)))) return true; return false; },
    // house metres -> world
    at: (x, y, z) => new THREE.Vector3(HOME.x + x, FLOOR + y, HOME.z + z),
    update(dt) {
      survey();
      for (const [room] of rooms) for (const id of PART[room] ?? [room]) if (parts[id]) parts[id].root.visible = seenAll.has(room);
      for (const [id, f] of ups) if (parts[id].root.visible || id === 'shell') f(dt);
      light.update(dt); if ((sweepT -= dt) < 0) { sweepT = .7; const L = Object.keys(parts), id = L[sweepI++ % L.length]; if (parts[id].root.visible) light.sweep(id, parts[id].root); }   // things the rooms make later
    } };
  return H;
}
