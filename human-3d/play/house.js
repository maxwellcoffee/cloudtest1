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
    const dull = new THREE.Mesh(g, new THREE.MeshStandardMaterial({ color: 0x9a948a, metalness: .9, roughness: .12, envMapIntensity: .5 })); dull.position.copy(r.position); dull.rotation.copy(r.rotation); group.add(dull); r.visible = false; r.camera.layers.enableAll();
    const draw = r.onBeforeRender; r.onBeforeRender = (...a) => { G.showSelf(true); draw.apply(r, a); G.showSelf(false); }; return { ...m, r, dull, n: new THREE.Vector3(sin(m.yaw * PI / 180), 0, cos(m.yaw * PI / 180)) }; });
  const v = new THREE.Vector3(), look = new THREE.Vector3(), light = await createLight(G, plan, group);   // baked daylight; without its files everything keeps the light of the sky
  function sizeMirrors() { const s = G.renderer.getDrawingBufferSize(new THREE.Vector2()), k = min(1, 1100 / max(s.x, s.y)); for (const m of mirrors) m.r.getRenderTarget().setSize(Math.round(s.x * k), Math.round(s.y * k)); }

  // ---- which rooms can be seen from a point: through every door and opening, through the next one after that, as far as straight lines reach. What hangs in a room is there exactly as long as a line can reach the room
  const gates = []; for (const w of plan.walls) { const [ax, az] = w.a, L = hypot(w.b[0] - ax, w.b[1] - az), ux = (w.b[0] - ax) / L, uz = (w.b[1] - az) / L; for (const o of w.open) { if (o.kind !== 'open') continue; const m = (o.s + o.e) / 2, x = ax + ux * m, z = az + uz * m, a = roomAt(HOME.x + x - uz * .4, HOME.z + z + ux * .4), b = roomAt(HOME.x + x + uz * .4, HOME.z + z - ux * .4); if (a && b && a !== b) gates.push({ a, b, p: [ax + ux * (o.s - .06), az + uz * (o.s - .06)], q: [ax + ux * (o.e + .06), az + uz * (o.e + .06)] }); } }
  { const [m, d, k] = EDGE.map(id => plan.rooms[id]); gates.push({ a: 'movement', b: 'dining', p: [d.x0, d.z0], q: [d.x1, d.z0] }, { a: 'movement', b: 'kitchen', p: [k.x0, k.z0], q: [k.x1, k.z0] }, { a: 'dining', b: 'kitchen', p: [d.x0, m.z1], q: [d.x0, d.z1] }); }   // no walls between these
  const wrap = a => atan2(sin(a), cos(a));
  function sight(x, z, from) { const got = new Set([from]), go = (room, mid, half, was, depth) => { for (const g of gates) { const to = g.a === room ? g.b : g.b === room ? g.a : null; if (!to || was.includes(to) || depth > 5) continue; const a0 = atan2(g.p[0] - x, g.p[1] - z), a1 = atan2(g.q[0] - x, g.q[1] - z), w = wrap(a1 - a0), ux = g.q[0] - g.p[0], uz = g.q[1] - g.p[1], L2 = ux * ux + uz * uz, k = min(1, max(0, ((x - g.p[0]) * ux + (z - g.p[1]) * uz) / L2)), d = hypot(x - g.p[0] - ux * k, z - g.p[1] - uz * k);
        if (d < .35) { got.add(to); go(to, mid, half, [...was, to], depth + 1); continue; }   // standing in the opening
        const c = a0 + w / 2, h = abs(w) / 2 + .02; let lo = -h, hi = h; if (half < PI) { const s = wrap(mid - c); lo = max(lo, s - half); hi = min(hi, s + half); } if (hi - lo < .004) continue; got.add(to); go(to, c + (lo + hi) / 2, (hi - lo) / 2, [...was, to], depth + 1); } }; go(from, 0, PI, [from], 0); return got; }

  // ---- parts: <part>.glb holds what you see, <part>.js what it does. Each is optional.
  const parts = {}, ups = [], art = createArt(G);   // real pictures over the painted ones, once a room stands
  let sweepT = 1, sweepI = 0;
  async function loadPart(id, onPart) {
    light.ask(id); const g = new THREE.Group(); g.name = id; let node = () => null, gltf = null;
    try { const buf = await G.fetchBytes(`./house/${id}.glb`, onPart ?? (() => {})); gltf = await new GLTFLoader().parseAsync(buf, ''); const root = gltf.scene; g.add(root); const by = {}; root.traverse(o => { by[o.userData.name ?? o.name] ??= o; by[o.name] ??= o; if (o.isMesh) { o.castShadow = o.castShadow || !/noshadow/.test(o.name); o.receiveShadow = true; const m = o.material; m.envMapIntensity = .55; if (m.map) m.map.anisotropy = 8; } }); node = n => by[n] ?? null; await light.dress(id, gltf).catch(e => console.warn('light', id, e.message)); } catch (e) { if (!/404/.test(e.message)) console.warn('house part', id, e.message); }
    group.add(g); g.updateMatrixWorld(true); const p = parts[id] = { id, root: g, node, gltf };
    try { const mod = (await import(`./house/${id}.js`)).default; (mod.colliders ?? []).forEach(addCollider); p.mod = mod; const r = await mod.setup?.(G, p); if (r?.update) ups.push([id, r.update]); } catch (e) { if (!/Failed to fetch|404|error loading/i.test(e.message)) console.error('house part', id, e); }
    light.sweep(id, g); G.emit('part', id); art.hang(id, p); return p;
  }
  const H = { plan, group, parts, FLOOR, HOME, roomAt, inside, resolve, cast, mirrors, addCollider, loadPart, light, art, room: 'living', sizeMirrors,
    // house metres -> world
    at: (x, y, z) => new THREE.Vector3(HOME.x + x, FLOOR + y, HOME.z + z),
    update(dt) {
      const c = G.cam.position, r = roomAt(c.x, c.z), near = hypot(c.x - HOME.x + 1.6, c.z - HOME.z + .7); H.room = r;
      G.cam.getWorldDirection(look); let best = null, bd = 5.5; const seen = r ? sight(c.x - HOME.x, c.z - HOME.z, r) : null; for (const m of mirrors) { v.copy(c).sub(group.position).sub(m.r.position); const front = v.x * m.n.x + v.z * m.n.z, d = v.length(); if (front > .02 && d < bd && (!seen || seen.has(m.room)) && -(v.x * look.x + v.y * look.y + v.z * look.z) > -.3 * d) { bd = d; best = m; } } for (const m of mirrors) { m.r.visible = m === best; m.dull.visible = m !== best; }
      if (seen && best) for (const k of [-.45, 0, .45]) for (const id of sight(best.r.position.x + best.n.x * .06 + best.n.z * best.w * k, best.r.position.z + best.n.z * .06 - best.n.x * best.w * k, best.room)) seen.add(id);   // what the mirror can show
      for (const [room] of rooms) for (const id of PART[room] ?? [room]) if (parts[id]) parts[id].root.visible = seen ? seen.has(room) : near < 26;
      for (const [id, f] of ups) if (parts[id].root.visible || id === 'shell') f(dt);
      light.update(dt); if ((sweepT -= dt) < 0) { sweepT = .7; const L = Object.keys(parts), id = L[sweepI++ % L.length]; if (parts[id].root.visible) light.sweep(id, parts[id].root); }   // things the rooms make later
    } };
  return H;
}
