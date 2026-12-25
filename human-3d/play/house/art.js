// The real art of the house. art/index.json says which picture belongs where; each one is laid exactly over its painted stand-in once the room is there.
// The painted version stays wherever the folder, a picture or its place is missing. Nothing here is awaited by anyone.
//   whole  the picture fills every triangle of one material in a node (a print, a cloth). part: only the triangles inside `cell` (texture box) and/or `box` (house metres) facing `dir`; they get a mesh of their own.
//   project  a modelled thing takes its colours from the picture.
//   card   a cut-out on its own small sheet, in place of something modelled.   signs  pieces that lie on another picture and share it.
//   frame  a real moulding round the picture: [width, depth, bevel, colour, back]; `size` is then what the moulding leaves free (strings: the outer size).
//   size   real width and height in metres. fit: 'cover' (default) crops what the frame cannot show, 'free' gives the picture its real size, 'node' the whole object it sits in, 'fill' stretches.
import * as THREE from 'three';
import { pane } from './glass.js';
import { createMirrors } from './mirrors.js';
import { grain } from './grain.js';
const { abs, min, max, hypot, sin, cos, round, PI } = Math, V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), DEG = PI / 180;

// Whole things that stand a little differently than in the .glb. Also done while the light is baked, so their light and shadow lie where they are.
// The forest is as wide as the back of the desk; the fan stands higher, opens wider and is flatter. The modelled dancer has another outline than the real one: its shadow must not be baked.
// what the framed pictures mirror: the window across the room for the forest; for the hall print the living-room window at the end of the passage (its height is set so that the patch stays inside the frame)
const GLASS = { forest: { wins: [{ z: 4.98, a: [-8.6, -6.8], y: [1.35, 2.2], blind: 1.95 }], gain: .92, haze: .12 }, pink_print: { wins: [{ x: 6.6, a: [0, 1], y: [4.3, 5.4] }], gain: .95, haze: .10 } };
const CABINET = { wins: [{ z: 3.4, a: [2.2, 4.4], y: [1, 2.1], blind: 1.02 }, { x: 6.6, a: [-2.2, .2], y: [.95, 2.1], blind: .97 }], gain: .24, haze: .06, into: 1 };   // the two glass doors: the same, only a breath of it

const FOREST = new THREE.Matrix4().makeTranslation(-9.4526 + .024, .905, 3.885 + .179).multiply(new THREE.Matrix4().makeScale(1.282, 1.282, 1.282)).multiply(new THREE.Matrix4().makeTranslation(9.4526, -.905, -3.885));
function stand(id, part, undo) {
  const plain = !undo, keep = n => { const p = n.position.clone(), q = n.quaternion.clone(), s = n.scale.clone(); undo?.push(() => { n.position.copy(p); n.quaternion.copy(q); n.scale.copy(s); }); };
  if (id === 'office') { const n = part.node('forest'); if (n) { keep(n); n.position.applyMatrix4(FOREST); n.scale.multiplyScalar(1.282); } }
  if (id === 'living_s') { const n = part.node('fan'); if (n) { keep(n); n.position.y += .053; n.rotation.x += .20; n.scale.multiply(V(.5, 1.25, 1.25)); } }
  if (id === 'movement' && plain) { const n = part.node('dancer'); if (n) n.visible = false; }
}

export function createArt(G) {
  if (G.noLight === true) return { hang(id, part) { stand(id, part); }, dispose() {}, stats: () => ({}) };   // the light is baked over the plain rooms
  const undo = [], follow = [], done = [], missing = []; let index, queue = Promise.resolve(), gone = false;
  const base = './house/art/', list = () => index ??= fetch(base + 'index.json', { priority: 'low' }).then(r => r.ok ? r.json() : null).then(j => j?.pieces ?? []).catch(() => []);
  async function picture(file, colour = true) {
    const r = await fetch(base + file, { priority: 'low' }); if (!r.ok) return null; const b = await createImageBitmap(await r.blob(), { colorSpaceConversion: 'none', premultiplyAlpha: 'none' }), t = new THREE.Texture(b);
    t.flipY = false; t.anisotropy = 8; if (colour) t.colorSpace = THREE.SRGBColorSpace; t.needsUpdate = true; undo.push(() => { t.dispose(); b.close(); }); return t;
  }

  // ---- a fine grain that shows only from close up: threads of a canvas or cloth, tooth of paper. `mm` is what one tile covers.
  const grains = {}, MM = { canvas: 9, cloth: 7, paper: 24 };
  function grain(kind, w, h) {
    grains[kind] ??= (() => { const N = 64, d = new Uint8Array(N * N * 4); let s = 7; const rnd = () => (s = s * 16807 % 2147483647) / 2147483647, r = Float32Array.from({ length: N * N }, rnd), at = (x, y) => r[(y & N - 1) * N + (x & N - 1)];
      for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) { const soft = (at(x, y) + at(x + 1, y) + at(x, y + 1) + at(x + 1, y + 1)) / 4, p = 8, a = abs(sin(x / p * PI)), b = abs(sin(y / p * PI)), over = (x / p + y / p & 1) || kind === 'cloth' && (x + y >> 3) & 1, v = kind === 'paper' ? .5 + .9 * (soft - .5) : (over ? a * (.55 + .45 * b) : b * (.55 + .45 * a)) * .8 + .2 * soft; d.fill(255 * min(1, max(0, v)), (y * N + x) * 4, (y * N + x) * 4 + 3); d[(y * N + x) * 4 + 3] = 255; }
      const t = new THREE.DataTexture(d, N, N); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; t.anisotropy = 4; t.needsUpdate = true; undo.push(() => t.dispose()); return t; })();
    const t = grains[kind].clone(), q = 1000 / MM[kind]; t.repeat.set(max(1, round(w * q)), max(1, round(h * q))); t.needsUpdate = true; undo.push(() => t.dispose()); return t;
  }

  // ---- geometry
  const P = V(), N = V(), A = [V(), V(), V()], U = [new THREE.Vector2(), new THREE.Vector2(), new THREE.Vector2()], W = new THREE.Matrix4(), Q = new THREE.Matrix4();
  const meshes = (node, mat) => { const L = []; node?.traverse(o => { if (o.isMesh && [o.material].flat().some(m => m.name === mat)) L.push(o); }); return L; };
  const corner = (g, i) => g.index ? g.index.getX(i) : i, corners = g => g.index?.count ?? g.attributes.position.count, copy = (a, n, at) => { const k = a.itemSize, F = new Float32Array(n * k); for (let i = 0; i < n; i++) for (let c = 0; c < k; c++) F[i * k + c] = a.getComponent(at(i), c); return new THREE.BufferAttribute(F, k); };
  const setGeo = (o, g) => { const was = o.geometry; o.geometry = g; undo.push(() => { o.geometry = was; g.dispose(); }); };
  // the same geometry with its own list of triangles and room for new positions and uvs
  const own = o => { const g = new THREE.BufferGeometry(); for (const k in o.geometry.attributes) g.setAttribute(k, o.geometry.attributes[k]); g.setIndex(o.geometry.index); g.name = o.geometry.name; g.userData = o.geometry.userData; setGeo(o, g); return g; };
  function triangles(o, p, root) {   // first corner of every triangle that belongs to the piece
    const g = o.geometry, u = g.attributes.uv, L = [], n = corners(g), m = [o.material].flat()[0], T = m.map; T?.updateMatrix(); W.copy(root.matrixWorld).invert().multiply(o.matrixWorld); const c = p.cell, b = p.box, col = p.red && g.attributes.color;
    for (let i = 0; i < n; i += 3) { let ok = true; for (let k = 0; k < 3 && ok; k++) { const v = corner(g, i + k); if (c) { U[k].fromBufferAttribute(u, v); if (T) U[k].applyMatrix3(T.matrix); ok = U[k].x > c[0] - 2e-3 && U[k].y > c[1] - 2e-3 && U[k].x < c[2] + 2e-3 && U[k].y < c[3] + 2e-3; } A[k].fromBufferAttribute(g.attributes.position, v).applyMatrix4(W); if (ok && b) ok = A[k].x > b[0] && A[k].y > b[1] && A[k].z > b[2] && A[k].x < b[3] && A[k].y < b[4] && A[k].z < b[5]; if (ok && col) ok = p.red === 'pale' ? col.getY(v) > .2 : col.getX(v) > .1 && col.getX(v) > 5 * col.getY(v); }
      if (ok && p.dir) ok = P.subVectors(A[1], A[0]).cross(N.subVectors(A[2], A[0])).dot(N.set(...p.dir)) > 0; if (ok) L.push(i); }
    return L;
  }
  function without(o, L) { const g = o.geometry, S = new Set(L), n = corners(g), I = []; for (let i = 0; i < n; i += 3) if (!S.has(i)) I.push(corner(g, i), corner(g, i + 1), corner(g, i + 2)); if (!I.length) { o.visible = false; undo.push(() => o.visible = true); return; } own(o).setIndex(I); }
  function pull(o, L) {   // those triangles as a mesh of their own, in the same place and the same light
    const g = o.geometry, map = new Map(), from = [], I = []; for (const i of L) for (let k = 0; k < 3; k++) { const v = corner(g, i + k); if (!map.has(v)) { map.set(v, from.length); from.push(v); } I.push(map.get(v)); }
    const n = new THREE.BufferGeometry(); for (const k in g.attributes) n.setAttribute(k, copy(g.attributes[k], from.length, i => from[i])); n.setIndex(I);
    const m = new THREE.Mesh(n, o.material); m.position.copy(o.position); m.quaternion.copy(o.quaternion); m.scale.copy(o.scale); m.castShadow = o.castShadow; m.receiveShadow = o.receiveShadow; m.userData.sunless = o.userData.sunless; follow.push({ m, o, from, at: null, v: -1 }); return m;
  }
  // uv 0..1 over the piece, and how it lies in the world: its real width and height and the directions of both
  function frame(o, L) {
    const g = o.geometry, u = g.attributes.uv, m = [o.material].flat()[0], T = m.map, n = L ? L.length * 3 : corners(g), at = i => corner(g, L ? L[i / 3 | 0] + i % 3 : i); T?.updateMatrix(); let x0 = 9, y0 = 9, x1 = -9, y1 = -9; const uv = new Float32Array(u.count * 2);
    for (let i = 0; i < u.count; i++) { U[0].fromBufferAttribute(u, i); if (T) U[0].applyMatrix3(T.matrix); uv[i * 2] = U[0].x; uv[i * 2 + 1] = U[0].y; } for (let i = 0; i < n; i++) { const v = at(i) * 2; x0 = min(x0, uv[v]); x1 = max(x1, uv[v]); y0 = min(y0, uv[v + 1]); y1 = max(y1, uv[v + 1]); } for (let i = 0; i < u.count; i++) { uv[i * 2] = (uv[i * 2] - x0) / (x1 - x0); uv[i * 2 + 1] = (uv[i * 2 + 1] - y0) / (y1 - y0); }
    const X = V(), Y = V(), mid = V(); let w = 0, h = 0, area = 0; for (let i = 0; i < n; i += 3) { for (let k = 0; k < 3; k++) { const v = at(i + k); A[k].fromBufferAttribute(g.attributes.position, v).applyMatrix4(o.matrixWorld); U[k].fromArray(uv, v * 2); mid.add(A[k]); } const e = A[1].clone().sub(A[0]), f = A[2].clone().sub(A[0]), a = U[1].x - U[0].x, b = U[1].y - U[0].y, c = U[2].x - U[0].x, d = U[2].y - U[0].y, D = a * d - b * c; const q = D < 0 ? -1 : 1, pu = e.clone().multiplyScalar(d * q).addScaledVector(f, -b * q), pv = f.multiplyScalar(a * q).addScaledVector(e, -c * q); w += pu.length(); h += pv.length(); area += abs(D); if (X.dot(pu) < 0) pu.negate(); if (Y.dot(pv) < 0) pv.negate(); X.add(pu); Y.add(pv); }
    return { uv, w: w / area, h: h / area, X: X.normalize(), Y: Y.normalize(), mid: mid.divideScalar(n) };
  }
  // scale geometry in the world along two directions, around one point
  const stretch = (o, f, sx, sy, c) => { const X = f.X, Y = f.Y, a = sx - 1, b = sy - 1, M = Q.set(1 + a * X.x * X.x + b * Y.x * Y.x, a * X.x * X.y + b * Y.x * Y.y, a * X.x * X.z + b * Y.x * Y.z, 0, a * X.y * X.x + b * Y.y * Y.x, 1 + a * X.y * X.y + b * Y.y * Y.y, a * X.y * X.z + b * Y.y * Y.z, 0, a * X.z * X.x + b * Y.z * Y.x, a * X.z * X.y + b * Y.z * Y.y, 1 + a * X.z * X.z + b * Y.z * Y.z, 0, 0, 0, 0, 1);
    bend(o, M.setPosition(P.copy(c).sub(N.copy(c).applyMatrix4(M)))); };
  // geometry moved by a matrix of the world: all of it, or only the triangles in L (they share no corner with the others)
  function bend(o, M, L, colour) { const g = o.geometry, at = L && new Set(L.flatMap(i => [corner(g, i), corner(g, i + 1), corner(g, i + 2)])), p = copy(g.attributes.position, g.attributes.position.count, i => i), n = g.attributes.normal && copy(g.attributes.normal, p.count, i => i), K = new THREE.Matrix4().copy(o.matrixWorld).invert().multiply(M).multiply(o.matrixWorld), R = new THREE.Matrix3().getNormalMatrix(K);
    const each = f => { if (at) at.forEach(f); else for (let i = 0; i < p.count; i++) f(i); }; each(i => { P.fromBufferAttribute(p, i).applyMatrix4(K); p.setXYZ(i, P.x, P.y, P.z); if (n) { P.fromBufferAttribute(n, i).applyNormalMatrix(R); n.setXYZ(i, P.x, P.y, P.z); } }); g.setAttribute('position', p); if (n) g.setAttribute('normal', n); if (colour && g.attributes.color) { const c = copy(g.attributes.color, p.count, i => i); each(i => c.setXYZ(i, ...colour)); g.setAttribute('color', c); } g.boundingBox = g.boundingSphere = null; }
  // a moulding round w x h (outside), mitred corners, seen from +z; its back lies at z = 0
  function moulding(w, h, [fw, fd, bv, col, back]) { const p = [], I = [], prof = [[0, 0], [0, fd - bv], [bv, fd], [fw * .55, fd], [fw - .002, fd * .45], [fw, fd * .4], [fw, 0]], C = [[-1, 1], [1, 1], [1, -1], [-1, -1]]; for (let k = 0; k < 4; k++) { const A = C[k], B = C[(k + 1) % 4], q = ([x, y], [d, z]) => [x * (w / 2 - d), y * (h / 2 - d), z]; for (let i = 0; i < prof.length - 1; i++) { const o = p.length / 3; p.push(...q(A, prof[i]), ...q(B, prof[i]), ...q(B, prof[i + 1]), ...q(A, prof[i + 1])); I.push(o, o + 2, o + 1, o, o + 3, o + 2); } }
    if (back) { const o = p.length / 3; for (const [x, y] of C) p.push(x * (w / 2 - .003), y * (h / 2 - .003), .002); I.push(o, o + 1, o + 2, o, o + 2, o + 3); }
    return solid(p, I, col); }
  function solid(p, I, col) { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); g.setIndex(I); g.computeVertexNormals(); const c = new Float32Array(p.length); for (let i = 0; i < p.length; i += 3) { c[i] = col[0]; c[i + 1] = col[1]; c[i + 2] = col[2]; } g.setAttribute('color', new THREE.BufferAttribute(c, 3)); return g; }
  const add = (g, m, home) => { const o = new THREE.Mesh(g, m); o.castShadow = o.receiveShadow = true; home.add(o); undo.push(() => { o.removeFromParent(); g.dispose(); }); return o; };

  // ---- surfaces: the material of the place itself (so the light of the house stays on it), with the picture instead of the paint
  function dress(m, p, pic, f, fresh) {
    const was = { map: m.map, color: m.color.clone(), vertexColors: m.vertexColors, roughness: m.roughness, envMapIntensity: m.envMapIntensity, bumpMap: m.bumpMap, bumpScale: m.bumpScale, alphaTest: m.alphaTest, alphaToCoverage: m.alphaToCoverage, transparent: m.transparent, depthWrite: m.depthWrite, side: m.side, emissiveMap: m.emissiveMap }; if (!fresh) undo.push(() => { Object.assign(m, was); m.needsUpdate = true; });
    m.map = pic; m.color.setScalar(p.shade ?? 1); m.vertexColors = false; if (p.rough !== undefined) m.roughness = p.rough; if (p.env && m.lightMap) m.envMapIntensity = p.env; if (p.alpha) { m.alphaTest = p.cut ?? (p.blend ? .02 : .5); m.transparent = !!p.blend; m.depthWrite = !p.blend; m.side = THREE.DoubleSide; m.alphaToCoverage = !p.blend; } if (was.emissiveMap && was.emissiveMap === was.map) m.emissiveMap = pic; if (p.grain && !m.normalMap && f) { m.bumpMap = grain(p.grain, f.w, f.h); m.bumpScale = p.bump ?? .6; } m.needsUpdate = true; return m;
  }
  const single = (o, root) => { let n = 0; root.traverse(q => { if (q.isMesh && [q.material].flat().includes(o.material)) n++; }); return n < 2; };
  const fresh = m => { const c = m.clone(); c.customProgramCacheKey = m.customProgramCacheKey; c.onBeforeCompile = m.onBeforeCompile; undo.push(() => c.dispose()); return c; };
  const warm = m => G.renderer.compileAsync?.(m, G.cam, G.scene).catch(() => {});   // shaders are ready before the picture shows, so nothing stutters
  function cover(f, p, pic) { if (p.turn) for (let i = 0; i < f.uv.length; i++) f.uv[i] = 1 - f.uv[i]; if (p.fit === 'fill') return; const a = f.w / f.h, b = p.size ? p.size[0] / p.size[1] : pic.image.width / pic.image.height, sx = min(1, a / b), sy = min(1, b / a), fx = p.focus?.[0] ?? .5, fy = p.focus?.[1] ?? .5; for (let i = 0; i < f.uv.length; i += 2) { f.uv[i] = (1 - sx) * fx + f.uv[i] * sx; f.uv[i + 1] = (1 - sy) * fy + f.uv[i + 1] * sy; } }
  // light for new corners from the nearest old ones, which the bake knows
  function lightFrom(g, M, donors) { const D = []; for (const o of donors) { const a = o.geometry.attributes.aLit, p = o.geometry.attributes.position; if (!a) continue; for (let i = 0; i < p.count; i += max(1, p.count >> 11)) if (a.getW(i) > .2) D.push(V().fromBufferAttribute(p, i).applyMatrix4(o.matrixWorld), a.getX(i), a.getY(i), a.getZ(i)); } if (!D.length) return; const p = g.attributes.position, L = new Uint8Array(p.count * 4);
    for (let i = 0; i < p.count; i++) { P.fromBufferAttribute(p, i).applyMatrix4(M); let s = 0; const c = [0, 0, 0]; for (let k = 0; k < D.length; k += 4) { const w = 1 / (.0004 + D[k].distanceToSquared(P)) ** 2; s += w; for (let j = 0; j < 3; j++) c[j] += D[k + 1 + j] * w; } for (let j = 0; j < 3; j++) L[i * 4 + j] = round(255 * c[j] / s); L[i * 4 + 3] = 128; } g.setAttribute('aLit', new THREE.BufferAttribute(L, 4, true)); }

  const HOW = {
    async whole(p, part, pic) {
      const node = part.node(p.node), L = meshes(node, p.mat); if (!L.length) return false; node.updateWorldMatrix(true, true); const f = frame(L[0]);
      if (p.fit === 'node' && p.size) { const sx = p.size[0] / f.w, sy = p.size[1] / f.h; if (abs(sx - 1) > .012 || abs(sy - 1) > .012) { const all = [], b = new THREE.Box3(); node.traverse(o => { if (o.isMesh) { all.push(o); b.expandByObject(o); } }); const c = b.getCenter(V()); if (p.hold === 'top') c.y = b.max.y; else if (p.hold !== 'middle') c.y = b.min.y; for (const o of all) { own(o); stretch(o, f, sx, sy, c); } f.w = p.size[0]; f.h = p.size[1]; } }
      if (p.lap) { own(L[0]); stretch(L[0], f, 1 + 2 * p.lap / f.w, 1 + 2 * p.lap / f.h, f.mid); }   // a little under the frame, so no gap shows
      if (p.frame) { const [fw, fd] = p.frame, b = new THREE.Box3().setFromObject(node), up = f.Y.clone().negate(), out = V().crossVectors(f.X, up), old = meshes(node, 'paint'), [w, h] = p.size; own(L[0]); stretch(L[0], f, (w + .004) / f.w, (h + .004) / f.h, f.mid); f.w = w; f.h = h;   // a new moulding in place of the thin one, standing on the same edge
        const c = f.mid.clone().addScaledVector(up, (b.min.y - f.mid.y) / up.y + h / 2 + fw + .001).addScaledVector(out, .006); bend(L[0], W.makeTranslation(c.x - f.mid.x, c.y - f.mid.y, c.z - f.mid.z)); const g = moulding(w + 2 * fw, h + 2 * fw, p.frame), m = add(g, old[0].material, node), B = new THREE.Matrix4().makeBasis(f.X, up, out).setPosition(c.addScaledVector(out, -.008)); lightFrom(g, B, old); W.copy(node.matrixWorld).invert().multiply(B).decompose(m.position, m.quaternion, m.scale); old.forEach(o => { o.visible = false; undo.push(() => o.visible = true); }); }
      cover(f, p, pic); let m = L[0].material; if (!single(L[0], part.root)) { m = fresh(m); dress(m, p, pic, f, true); const t = new THREE.Mesh(L[0].geometry, m); await warm(t); L.forEach(o => { const was = o.material; o.material = m; undo.push(() => o.material = was); }); } else dress(m, p, pic, f);
      L.forEach((o, i) => own(o).setAttribute('uv', new THREE.BufferAttribute(i ? cover2(o, p, pic) : f.uv, 2))); hide(p, node); return true;
    },
    async part(p, part, pic) {
      const node = part.node(p.node) ?? part.root; node.updateWorldMatrix(true, true); let hung = false;
      for (const o of meshes(node, p.mat)) { const T = triangles(o, p, part.root); if (!T.length) continue; const m = pull(o, T); m.matrixWorld.copy(o.matrixWorld); m.name = 'art_' + p.id; const f = frame(m); if (p.off) m.position.add(V(...p.off).applyQuaternion(o.parent.getWorldQuaternion(new THREE.Quaternion()).invert()));
        if (p.fit === 'free' && p.size) { stretch(m, f, p.size[0] / f.w, p.size[1] / f.h, f.mid); f.w = p.size[0]; f.h = p.size[1]; } cover(f, p, pic); m.geometry.setAttribute('uv', new THREE.BufferAttribute(f.uv, 2)); m.material = dress(fresh(o.material), p, pic, f, true); await warm(m); if (gone) return false; without(o, T); o.parent.add(m); undo.push(() => { m.removeFromParent(); m.geometry.dispose(); }); hung = true; }
      return hung;
    },
    async card(p, part, pic) {
      const node = part.node(p.node); if (!node) return false; node.updateWorldMatrix(true, true); const [w, h] = p.size, src = meshes(node, p.mat); if (!src.length) return false; const old = src[0], cut = p.box ? triangles(old, p, part.root) : null, donor = cut?.length ? pull(old, cut) : null; if (donor) { follow.pop(); donor.matrixWorld.copy(old.matrixWorld); }
      // the sheet: a few layers give a cut-out its thickness
      const nx = 8, ny = 6, G1 = [], UV = [], I = [], layers = p.layers ?? [0]; layers.forEach((z, l) => { const o = l * (nx + 1) * (ny + 1); for (let j = 0; j <= ny; j++) for (let i = 0; i <= nx; i++) { const u = i / nx, v = j / ny; G1.push((u - .5) * w, (.5 - v) * h, z); UV.push(u, v); if (i < nx && j < ny) { const a = o + j * (nx + 1) + i, b = a + nx + 1; I.push(a, b, a + 1, a + 1, b, b + 1); } } });
      if (p.cord) { const [cy, r, u, v] = p.cord, o = G1.length / 3, q = [[-w * .42, h / 2], [w * .42, h / 2], [0, cy]]; for (const [a, b] of [[0, 2], [1, 2]]) { const k = G1.length / 3, A = q[a], B = q[b]; for (const [x, y] of [A, B]) for (const s of [-1, 1]) { G1.push(x + s * r, y, .001); UV.push(u, v); } I.push(k, k + 1, k + 2, k + 1, k + 3, k + 2); } }
      const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(G1, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(UV, 2)); g.setIndex(I); g.computeVertexNormals();
      const m = new THREE.Mesh(g); m.name = 'art_' + p.id; m.castShadow = p.shadow !== false; m.receiveShadow = true; m.userData.sunless = old.userData.sunless; const inside = !p.at, home = inside ? node : part.root; m.rotation.set((p.rx ?? 0) * DEG, (p.ry ?? 0) * DEG, 0, 'YXZ'); if (inside) { const b = new THREE.Box3(), c = V(); for (const o of src) { o.geometry.computeBoundingBox(); b.union(o.geometry.boundingBox.clone().applyMatrix4(W.copy(node.matrixWorld).invert().multiply(o.matrixWorld))); } b.getCenter(c); if (p.off) c.add(V(...p.off)); m.position.copy(c); } else m.position.set(...p.at);
      m.updateMatrix(); m.matrixWorld.multiplyMatrices(home.matrixWorld, m.matrix); lightFrom(g, m.matrixWorld, donor ? [donor] : p.air ? [] : src);
      const f = { w, h }, keep = inside && single(old, part.root), mat = keep ? old.material : fresh(old.material); if (!keep) { m.material = dress(mat, p, pic, f, true); await warm(m); if (gone) return false; } else m.material = dress(mat, p, pic, f);   // what lights up when touched keeps its own material
      if (cut?.length) without(old, cut); else if (!p.air) src.forEach(o => { own(o).setDrawRange(0, 0); }); if (p.frame) { const F = moulding(w, h, p.frame), b = new THREE.Mesh(F, old.material); lightFrom(F, m.matrixWorld, donor ? [donor] : src); b.position.z = -p.frame[1] * .5; b.castShadow = b.receiveShadow = true; m.add(b); undo.push(() => F.dispose()); } donor?.geometry.dispose(); hide(p, node); home.add(m); undo.push(() => { m.removeFromParent(); g.dispose(); }); return true;
    },
    // a modelled thing keeps its shape and takes the colours of its picture: `mid` is where its origin lies in the picture, `per` how much of the picture one metre covers
    async project(p, part, pic) {
      const node = part.node(p.node), L = meshes(node, p.mat); if (!L.length) return false; node.updateWorldMatrix(true, true); const m = dress(fresh(L[0].material), p, pic, null, true), u = V(...p.u), v = V(...p.v);
      const uvs = L.map(o => { const a = o.geometry.attributes.position, uv = new Float32Array(a.count * 2); Q.copy(node.matrixWorld).invert().multiply(o.matrixWorld); for (let i = 0; i < a.count; i++) { P.fromBufferAttribute(a, i).applyMatrix4(Q); uv[i * 2] = p.mid[0] + P.dot(u) * p.per[0]; uv[i * 2 + 1] = p.mid[1] - P.dot(v) * p.per[1]; } return new THREE.BufferAttribute(uv, 2); });
      L.forEach((o, i) => { own(o).setAttribute('uv', uvs[i]); const was = o.material; o.material = m; undo.push(() => o.material = was); }); return true;
    },
    // the painted signs on the scroll: they keep their own lights, but show the same picture as the cloth they lie on
    async signs(p, part, pic) {
      const cloth = meshes(part.node(p.node), p.mat)[0], glow = p.glow && await picture(p.glow, false); if (!cloth?.userData.art) return false; pic.dispose(); pic = cloth.userData.art; const S = p.bands.slice(1).map((_, i) => part.node(p.sign + i)); if (S.some(s => !s)) return false; cloth.updateWorldMatrix(true, false); const cp = cloth.geometry.attributes.position, cu = cloth.geometry.attributes.uv, C = []; for (let i = 0; i < cp.count; i++) C.push(V().fromBufferAttribute(cp, i).applyMatrix4(cloth.matrixWorld)); const f = frame(cloth);
      S.forEach((s, i) => s.traverse(o => { if (!o.isMesh) return; o.updateWorldMatrix(true, false); const g = own(o), n = g.attributes.position.count, F = frame(o), pos = new Float32Array(n * 3), uv = new Float32Array(n * 2), inv = W.copy(o.matrixWorld).invert(), nor = V().crossVectors(f.X, f.Y).negate(); for (let k = 0; k < n; k++) { const u = p.span[0] + (p.span[1] - p.span[0]) * F.uv[k * 2], v = p.bands[i] + (p.bands[i + 1] - p.bands[i]) * F.uv[k * 2 + 1]; let q = 0; P.set(0, 0, 0); for (let c = 0; c < cp.count; c++) { const w = max(0, 1 - hypot((cu.getX(c) - u) * 12, (cu.getY(c) - v) * 48) / 1.5); if (w) { const du = u - cu.getX(c), dv = v - cu.getY(c); q += w; P.addScaledVector(N.copy(C[c]).addScaledVector(f.X, du * f.w).addScaledVector(f.Y, dv * f.h), w); } } P.divideScalar(q || 1).addScaledVector(nor, .0016).applyMatrix4(inv).toArray(pos, k * 3); uv[k * 2] = u; uv[k * 2 + 1] = v; }
        g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('uv', new THREE.BufferAttribute(uv, 2)); g.boundingBox = g.boundingSphere = null; lightFrom(g, o.matrixWorld, [cloth]); const m = o.material, was = m.emissiveMap; dress(m, { ...p, alpha: false }, pic, null); if (glow) { m.emissiveMap = glow; undo.push(() => m.emissiveMap = was); } }));
      return true;
    }
  };
  // ---- small things around the pictures that belong to them
  const move = (part, node, mat, box, M, colour, red) => { const n = part.node(node); n?.updateWorldMatrix(true, true); for (const o of meshes(n, mat)) { const L = triangles(o, { box, red }, part.root); if (!L.length) continue; own(o); if (M) bend(o, W2.copy(part.root.matrixWorld).multiply(M).multiply(Q.copy(part.root.matrixWorld).invert()).clone(), L, colour); else without(o, L); } }, W2 = new THREE.Matrix4(), T = (x, y, z) => new THREE.Matrix4().makeTranslation(x, y, z), about = (s, x, y, z, dx = 0, dy = 0, dz = 0) => T(x + dx, y + dy, z + dz).scale(V(s, s, s)).multiply(T(-x, -y, -z));
  const TOUCH = {
    office(part) {   // the frame and the two notes go with the forest, the little plants stand in front of its corner
      const all = [-9.54, .88, 3.24, -9.44, 1.77, 4.53]; move(part, 'office_gloss', 'gloss', all, FOREST); move(part, 'office_gold', 'gold', all, FOREST); move(part, 'office_vcol', 'vcol', [-9.472, 1.06, 3.7, -9.438, 1.19, 4.06], FOREST); move(part, 'office_vcol', 'vcol', [-9.49, .90, 4.67, -9.33, 1.06, 4.85], T(.085, 0, -.02)); move(part, 'office_vcol', 'vcol', [-9.43, .90, 4.14, -9.39, .985, 4.18], T(.03, 0, 0)); },
    living_s(part) {   // the portrait in the cabinet stands on a low board, clear of the door rail; the big one gets its dark edge with a little gold on top
      const M = about(.90, .11, 1.205, 2.15, 0, .047, 0), b = [.08, 1.2, 2.0, .14, 1.52, 2.3]; move(part, 'living_s_paint', 'paint', b, M); move(part, 'living_s_art', 'art', b, M); const p = [3.77, .05, 3.24, 4.37, .64, 3.335], I4 = new THREE.Matrix4(); move(part, 'living_s_paint', 'paint', p, I4, [.075, .021, .014]); move(part, 'living_s_paint', 'paint', [3.77, .622, 3.24, 4.37, .64, 3.335], I4, [.42, .24, .10]);
      const wood = meshes(part.node('living_s_matte'), 'matte')[0]; if (wood) for (const [a, z] of [[1.775, 2.512], [2.528, 3.265]]) { const g = new THREE.BoxGeometry(.105, .055, z - a), o = add(solid([...g.attributes.position.array], [...g.index.array], [.18, .071, .027]), wood.material, part.root); g.dispose(); o.position.set(.1295, 1.2225, (a + z) / 2); o.castShadow = false; } },
    movement(part) {   // the white hen in front of the third string picture
      move(part, 'movement_vcol', 'vcol', [-4.09, 2.19, -4.845, -3.87, 2.56, -4.62], null, null, 'pale'); const m = meshes(part.node('movement_vcol'), 'vcol')[0]; if (m) { const o = add(hen(), m.material, part.root); o.position.set(-3.83, 2.206, -4.745); } },
    bedroom(part) { const c = part.node('clock'); if (!c) return; for (const n of [c, part.node('clock_face')]) n?.traverse(o => { if (!o.isMesh) return; o.updateWorldMatrix(true, false); const p = c.getWorldPosition(V()); own(o); bend(o, about(.8, p.x, p.y, p.z)); }); }
  };
  function hen() { const p = [], I = [], c = [], col = { w: [.80, .775, .70], r: [.55, .012, .016], y: [.72, .36, .06], k: [.01, .01, .01] };
    const ball = (x, y, z, rx, ry, rz, k, n = 12, tilt = 0) => { const o = p.length / 3; for (let j = 0; j <= n; j++) for (let i = 0; i <= 2 * n; i++) { const a = j / n * PI, b = i / n * PI, u = sin(a) * cos(b) * rx, v = cos(a) * ry; p.push(x + u * cos(tilt) - v * sin(tilt), y + u * sin(tilt) + v * cos(tilt), z + sin(a) * sin(b) * rz); c.push(...col[k]); if (j < n && i < 2 * n) { const q = o + j * (2 * n + 1) + i, s = q + 2 * n + 1; I.push(q, q + 1, s, q + 1, s + 1, s); } } };
    // body and neck in one: rings that lean forward and up; feathers are a fine ripple in the outline
    const R = [[0, .062, 0], [.03, .088, 0], [.08, .104, .002], [.14, .102, .004], [.20, .084, .002], [.25, .063, -.004], [.30, .047, -.012], [.345, .039, -.020], [.375, .036, -.026], [.40, .028, -.030], [.415, .012, -.032], [.418, 0, -.032]], n = 40, m = 48, o = 0, at = t => { let k = 0; while (k < R.length - 2 && R[k + 1][0] < t) k++; const [a, b] = [R[k], R[k + 1]], z = R[max(0, k - 1)], y = R[min(R.length - 1, k + 2)], f = (t - a[0]) / (b[0] - a[0]), h = i => { const m0 = (b[i] - z[i]) / (b[0] - z[0]) * (b[0] - a[0]), m1 = (y[i] - a[i]) / (y[0] - a[0]) * (b[0] - a[0]); return a[i] + m0 * (f ** 3 - 2 * f * f + f) + (b[i] - a[i]) * (3 * f * f - 2 * f ** 3) + m1 * (f ** 3 - f * f); }; return [max(0, h(1)), h(2)]; };
    for (let j = 0; j <= n; j++) { const y = .418 * (1 - (1 - j / n) ** 1.0), [r, x] = at(y); for (let i = 0; i <= m; i++) { const a = i / m * 2 * PI, f = 1 + .018 * sin(a * 14 + (j & 1) * PI) * min(1, r * 14) * (y < .3 ? 1 : .4), s = .93 + .07 * sin(a * 14 + (j & 1) * PI); p.push(x + cos(a) * r * f * 1.08, y, sin(a) * r * f * .82); c.push(...col.w.map(v => v * s)); if (j < n && i < m) { const q = j * (m + 1) + i, t = q + m + 1; I.push(q, t, q + 1, q + 1, t, t + 1); } } }
    ball(.085, .10, 0, .050, .060, .045, 'w', 10, -.7); for (const [x, y, s] of [[-.052, .418, .011], [-.038, .430, .014], [-.021, .432, .014], [-.006, .422, .011]]) ball(x, y, 0, s * .75, s * 1.35, .0055, 'r', 8); for (const z of [-.007, .007]) ball(-.066, .358, z, .008, .016, .0045, 'r', 8); ball(-.050, .386, .0275, .016, .016, .006, 'r', 8); ball(-.050, .386, -.0275, .016, .016, .006, 'r', 8); ball(-.075, .382, 0, .015, .0055, .0065, 'y', 8, .25); for (const z of [-.033, .033]) ball(-.051, .389, z, .0042, .0042, .0025, 'k', 6);
    const g = solid(p, I, [1, 1, 1]); g.setAttribute('color', new THREE.Float32BufferAttribute(c, 3)); return g; }

  const cover2 = (o, p, pic) => { const f = frame(o); cover(f, p, pic); return f.uv; }, hide = (p, node) => { for (const mat of p.hide ?? []) for (const o of meshes(node, mat)) { o.visible = false; undo.push(() => o.visible = true); } };

  function update() { for (const q of follow) { const a = q.o.geometry.attributes.aLit; if (!a || (a === q.at && a.version === q.v)) continue; q.at = a; q.v = a.version; q.m.geometry.setAttribute('aLit', copy(a, q.from.length, i => q.from[i])); } }   // the fridge door swings into other light: its drawing goes along
  const off = G.addUpdate?.(update), glasses = createMirrors(G);
  return {
    // called with a part of the house that is ready; the pictures come one after the other, whenever there is time
    hang(id, part) { if (id !== 'shell') grain(part.root); stand(id, part, undo); queue = queue.then(async () => { try { TOUCH[id]?.(part); if (id === 'living_s') for (const k of ['cab_door', 'cab_door2']) for (const o of meshes(part.node(k), 'clear')) { const q = pane(G, o, CABINET); undo.push(() => q.dispose()); } } catch (e) { console.warn('art', id, e.message); } for (const p of (await list()).filter(p => p.room === id)) { if (gone) return; try { const pic = await picture(p.file); if (!pic || gone) { missing.push(p.id); continue; } if (await HOW[p.how](p, part, pic)) { done.push(p.id); if (p.how === 'whole') for (const o of meshes(part.node(p.node), p.mat)) o.userData.art = pic; const gl = GLASS[p.id]; if (gl) { const o = meshes(part.node(p.node), p.mat)[0]; if (o) { const q = pane(G, o, gl); undo.push(() => q.dispose()); } } } else { pic.dispose(); missing.push(p.id); } } catch (e) { missing.push(p.id); console.warn('art', p.id, e.message); } } }); return queue; },
    get idle() { return queue; }, stats: () => ({ done: [...done], missing: [...missing] }),
    mirrors: glasses, dispose() { gone = true; off?.(); glasses.dispose(); for (const f of undo.splice(0).reverse()) f(); follow.length = 0; }
  };
}
