// The real art of the house. art/index.json says which picture belongs where; each one is laid exactly over its painted stand-in once the room is there.
// The painted version stays wherever the folder, a picture or its place is missing. Nothing here is awaited by anyone.
//   whole  the picture fills every triangle of one material in a node (a print, a cloth). part: only the triangles inside `cell` (texture box) and/or `box` (house metres) facing `dir`; they get a mesh of their own.
//   project  a modelled thing takes its colours from the picture.
//   card   a cut-out on its own small sheet, in place of something modelled.   signs  pieces that lie on another picture and share it.
//   size   real width and height in metres. fit: 'cover' (default) crops what the frame cannot show, 'free' gives the picture its real size, 'node' the whole object it sits in, 'fill' stretches.
import * as THREE from 'three';
const { abs, min, max, hypot, sin, cos, round, PI } = Math, V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), DEG = PI / 180;

export function createArt(G) {
  if (G.noLight === true) return { hang() {}, dispose() {}, stats: () => ({}) };   // the light is baked over the plain rooms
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
    for (let i = 0; i < n; i += 3) { let ok = true; for (let k = 0; k < 3 && ok; k++) { const v = corner(g, i + k); if (c) { U[k].fromBufferAttribute(u, v); if (T) U[k].applyMatrix3(T.matrix); ok = U[k].x > c[0] - 2e-3 && U[k].y > c[1] - 2e-3 && U[k].x < c[2] + 2e-3 && U[k].y < c[3] + 2e-3; } A[k].fromBufferAttribute(g.attributes.position, v).applyMatrix4(W); if (ok && b) ok = A[k].x > b[0] && A[k].y > b[1] && A[k].z > b[2] && A[k].x < b[3] && A[k].y < b[4] && A[k].z < b[5]; if (ok && col) ok = col.getX(v) > .1 && col.getX(v) > 5 * col.getY(v); }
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
  const stretch = (o, f, sx, sy, c) => { const g = o.geometry, X = f.X, Y = f.Y, a = sx - 1, b = sy - 1, M = Q.set(1 + a * X.x * X.x + b * Y.x * Y.x, a * X.x * X.y + b * Y.x * Y.y, a * X.x * X.z + b * Y.x * Y.z, 0, a * X.y * X.x + b * Y.y * Y.x, 1 + a * X.y * X.y + b * Y.y * Y.y, a * X.y * X.z + b * Y.y * Y.z, 0, a * X.z * X.x + b * Y.z * Y.x, a * X.z * X.y + b * Y.z * Y.y, 1 + a * X.z * X.z + b * Y.z * Y.z, 0, 0, 0, 0, 1);
    M.setPosition(P.copy(c).sub(N.copy(c).applyMatrix4(M))).premultiply(W.copy(o.matrixWorld).invert()).multiply(o.matrixWorld); const p = copy(g.attributes.position, g.attributes.position.count, i => i), n = g.attributes.normal && copy(g.attributes.normal, p.count, i => i); p.applyMatrix4(M); if (n) { n.applyNormalMatrix(new THREE.Matrix3().getNormalMatrix(M)); g.setAttribute('normal', n); } g.setAttribute('position', p); g.boundingBox = g.boundingSphere = null; };

  // ---- surfaces: the material of the place itself (so the light of the house stays on it), with the picture instead of the paint
  function dress(m, p, pic, f, fresh) {
    const was = { map: m.map, color: m.color.clone(), vertexColors: m.vertexColors, roughness: m.roughness, envMapIntensity: m.envMapIntensity, bumpMap: m.bumpMap, bumpScale: m.bumpScale, alphaTest: m.alphaTest, transparent: m.transparent, depthWrite: m.depthWrite, side: m.side, emissiveMap: m.emissiveMap }; if (!fresh) undo.push(() => { Object.assign(m, was); m.needsUpdate = true; });
    m.map = pic; m.color.setScalar(p.shade ?? 1); m.vertexColors = false; if (p.rough !== undefined) m.roughness = p.rough; if (p.env && m.lightMap) m.envMapIntensity = p.env; if (p.alpha) { m.alphaTest = p.blend ? .02 : .5; m.transparent = !!p.blend; m.depthWrite = !p.blend; m.side = THREE.DoubleSide; } if (was.emissiveMap && was.emissiveMap === was.map) m.emissiveMap = pic; if (p.grain && !m.normalMap && f) { m.bumpMap = grain(p.grain, f.w, f.h); m.bumpScale = p.bump ?? .6; } m.needsUpdate = true; return m;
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
      if (cut?.length) without(old, cut); else if (!p.air) src.forEach(o => { own(o).setDrawRange(0, 0); }); donor?.geometry.dispose(); hide(p, node); home.add(m); undo.push(() => { m.removeFromParent(); g.dispose(); }); return true;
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
  const cover2 = (o, p, pic) => { const f = frame(o); cover(f, p, pic); return f.uv; }, hide = (p, node) => { for (const mat of p.hide ?? []) for (const o of meshes(node, mat)) { o.visible = false; undo.push(() => o.visible = true); } };

  function update() { for (const q of follow) { const a = q.o.geometry.attributes.aLit; if (!a || (a === q.at && a.version === q.v)) continue; q.at = a; q.v = a.version; q.m.geometry.setAttribute('aLit', copy(a, q.from.length, i => q.from[i])); } }   // the fridge door swings into other light: its drawing goes along
  const off = G.addUpdate?.(update);
  return {
    // called with a part of the house that is ready; the pictures come one after the other, whenever there is time
    hang(id, part) { queue = queue.then(async () => { for (const p of (await list()).filter(p => p.room === id)) { if (gone) return; try { const pic = await picture(p.file); if (!pic || gone) { missing.push(p.id); continue; } if (await HOW[p.how](p, part, pic)) { done.push(p.id); if (p.how === 'whole') for (const o of meshes(part.node(p.node), p.mat)) o.userData.art = pic; } else { pic.dispose(); missing.push(p.id); } } catch (e) { missing.push(p.id); console.warn('art', p.id, e.message); } } }); return queue; },
    get idle() { return queue; }, stats: () => ({ done: [...done], missing: [...missing] }),
    dispose() { gone = true; off?.(); for (const f of undo.splice(0).reverse()) f(); follow.length = 0; }
  };
}
