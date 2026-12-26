// Fewer drawings for a phone: once a room stands, all its things that lie still and look alike (or differ only in colour: it goes into the corners then) are drawn as one. The things themselves stay in
// the tree where a script, a hand or a ray looks for them. Every frame tick() looks whether one of them was moved, hidden, painted or cut; that one leaves the common mesh for good and is drawn by itself.
import * as THREE from 'three';
import { coarser } from '../plants.js';
const { round, abs, min, max } = Math, quiet = l => !l.eyes;   // seen by rays, not by the cameras that have eyes set (see eyes())
export const eyes = cam => { cam.layers.eyes = true; return cam; };
const M = new THREE.Matrix4(), N = new THREE.Matrix3(), v = new THREE.Vector3(), nothing = THREE.Object3D.prototype.onBeforeRender;
const shown = (o, root) => { for (; o && o !== root; o = o.parent) if (!o.visible) return false; return true; };
const dark = o => o.material.name === 'contact' && !!o.material.uniforms?.map?.value;   // the soft dark under a thing (contact.js): it goes with its thing
// nothing but a colour: no picture, no code, no light of its own
const flat = m => { if (!m.isMeshStandardMaterial) return null; const d = Object.keys(m.defines ?? {}); if (m.customProgramCacheKey() !== '' || m.transparent || m.alphaTest || m.opacity !== 1 || (m.map?.image?.width ?? 1) > 1 || m.emissive.getHex()) return null; return d.every(k => /^(STANDARD|GLOSS|LOOK)$/.test(k)) ? d : null; };   // the order matters: plain.js answers differently between the first question and the second
const hue = m => m.color.r + 3 * m.color.g + 7 * m.color.b + 11 * (m.emissive.r + m.emissive.g + m.emissive.b) + 31 * m.opacity;   // one number that changes when the paint does
const KIND = { position: [Float32Array, 3], normal: [Int8Array, 4, true], color: [Uint16Array, 4, true], aLit: [Uint8Array, 4, true], uv1: [Uint16Array, 2, true], uv: [Float32Array, 2] };

// The triangles of a big pack lie in the order of a walk through the room, west to east and north to south, in slices with a box around each. A picture then needs only the stretch
// from the first slice that shows to the last one
const SLICE = 64;
function walks(g, idx, world) {
  const p = g.attributes.position, n = idx.length / 3, w = new Float32Array(p.count * 3); for (let i = 0; i < p.count; i++) { v.fromBufferAttribute(p, i).applyMatrix4(world); w[i * 3] = v.x; w[i * 3 + 1] = v.y; w[i * 3 + 2] = v.z; }
  g.computeBoundingBox(); const d = g.boundingBox.max.clone().sub(g.boundingBox.min); return (n > 1200 ? [0, 2] : [d.x > d.z ? 0 : 2]).map(c => { const key = new Float32Array(n), order = Uint32Array.from({ length: n }, (_, i) => i); for (let i = 0; i < n; i++) key[i] = w[idx[i * 3] * 3 + c] + w[idx[i * 3 + 1] * 3 + c] + w[idx[i * 3 + 2] * 3 + c]; order.sort((a, b) => key[a] - key[b]);
    const out = new idx.constructor(idx.length), k = Math.ceil(n / SLICE), box = new Float32Array(k * 6); for (let s = 0; s < k; s++) { const part = order.subarray(s * SLICE, min(n, (s + 1) * SLICE)).sort(), b = [1e9, 1e9, 1e9, -1e9, -1e9, -1e9]; part.forEach((t, j) => { for (let e = 0; e < 3; e++) { const i = out[(s * SLICE + j) * 3 + e] = idx[t * 3 + e]; for (let a = 0; a < 3; a++) { b[a] = min(b[a], w[i * 3 + a]); b[a + 3] = max(b[a + 3], w[i * 3 + a]); } } }); box.set(b, s * 6); }
    return { index: new THREE.BufferAttribute(out, 1), box, k }; });
}

export function createMerge() {
  const rooms = {};
  const fits = (o, root) => o.isMesh && !o.isSkinnedMesh && !o.isInstancedMesh && !o.isReflector && o.frustumCulled && !Array.isArray(o.material) && !o.customDepthMaterial && o.layers.mask === 1 && !o.userData.packed
    && (dark(o) || (!o.renderOrder || o.renderOrder === 10) && !o.material.transparent && o.onBeforeRender === nothing) && o.geometry.index && o.geometry.drawRange.count === Infinity && !Object.keys(o.geometry.morphAttributes).length && shown(o, root);
  const looks = o => { const m = o.material, A = o.geometry.attributes, f = flat(m); return [dark(o) ? 'contact' + m.uniforms.map.value.source.uuid : f ? ['flat', m.lightMap?.source.uuid, m.lightMapIntensity, m.side, ...(f.includes('GLOSS') ? [m.envMap?.uuid, m.envMapIntensity, round(m.roughness * 5), round(m.metalness * 5)] : [])].join() : m.uuid, o.receiveShadow, o.renderOrder, !!A.aLit || dark(o),
    ...Object.keys(A).filter(k => k !== 'uv1' && k !== 'aLit' && !(f && /^(uv|color)$/.test(k))).sort().map(k => KIND[k] ? k : [k, A[k].itemSize, A[k].normalized, (A[k].data?.array ?? A[k].array).constructor.name].join())].join('|'); };
  function pack(id, root, home = () => true, node = () => null) {
    const by = new Map(), P = rooms[id] ??= { root, L: [], lost: [], gone: false, at: null }; root.updateMatrixWorld(true); P.at = root.matrixWorld.clone(); root.traverse(o => { if (!fits(o, root) || !home(o)) return; const k = looks(o); (by.get(k) ?? by.set(k, []).get(k)).push(o); });
    const back = root.matrixWorld.clone().invert();
    for (const L of by.values()) { if (L.length < 2) continue; const m0 = L[0].material, soft = dark(L[0]), one = !soft && L.some(o => o.material !== m0), names = new Set(); let n = 0, m = 0, top = 1; for (const o of L) { const g = o.geometry, A = g.attributes; n += A.position.count; m += g.index.count; for (const k in A) if (!(soft && k === 'aLit') && !(k === 'uv' && one)) names.add(k); if (one) { const { r, g: g_, b } = o.material.color; top = max(top, r, g_, b, r < 0 || g_ < 0 || b < 0 ? 2 : 1); } }   // below zero too (the lemon yellow has blue -.15): whole numbers would turn it into pink
      if (one) names.add('color');
      const g = new THREE.BufferGeometry(), idx = new (n > 65535 ? Uint32Array : Uint16Array)(m), out = {}; for (const k of names) { const a = L.find(o => o.geometry.attributes[k])?.geometry.attributes[k], [T, s, q] = k === 'color' && top > 1 ? [Float32Array, 4] : KIND[k] ?? [(a.data?.array ?? a.array).constructor, a.itemSize, a.normalized]; g.setAttribute(k, out[k] = new THREE.BufferAttribute(new T(n * s), s, !!q)); }
      const mesh = new THREE.Mesh(g, m0); let at = 0, i0 = 0;
      for (const o of L) { const G = o.geometry, A = G.attributes, c = A.position.count, I = G.index, w = M.multiplyMatrices(back, o.matrixWorld), flip = w.determinant() < 0, tint = one ? o.material.color.toArray() : [1, 1, 1], paint = o.material.vertexColors ? A.color : null; N.getNormalMatrix(w);
        for (const k in out) { const a = k === 'color' && one ? paint : A[k], t = out[k], s = t.itemSize; for (let i = 0; i < c; i++) {
          if (k === 'position') { v.fromBufferAttribute(a, i).applyMatrix4(w); t.setXYZ(at + i, v.x, v.y, v.z); } else if (k === 'normal') { v.fromBufferAttribute(a, i).applyMatrix3(N).normalize(); t.setXYZ(at + i, v.x, v.y, v.z); }
          else for (let e = 0; e < s; e++) t.setComponent(at + i, e, k === 'color' ? (a && e < a.itemSize ? a.getComponent(i, e) : 1) * (tint[e] ?? 1) : a ? a.getComponent(i, e) : 1); } }   // no place in the light's picture: 1, 1, and the corners' own light counts
        for (let i = 0; i < I.count; i += 3) { idx[i0 + i] = I.getX(i) + at; idx[i0 + i + 1] = I.getX(i + (flip ? 2 : 1)) + at; idx[i0 + i + 2] = I.getX(i + (flip ? 1 : 2)) + at; }
        P.L.push({ o, mesh, first: at, corners: c, at: o.matrixWorld.clone(), g: G, m: o.material, hue: one ? hue(o.material) : null, p: A.position.version, l: A.aLit?.version, lit: A.aLit, soft, cast: o.castShadow, thing: soft ? node(o.name.replace(/^contact_noshadow_?/, '')) : null, was: null }); o.layers.test = quiet; o.userData.packed = true; at += c; i0 += I.count; }
      g.setIndex(new THREE.BufferAttribute(idx, 1)); g.computeBoundingSphere(); g.computeBoundingBox();
      if (one) { const q = mesh.material = m0.clone(); q.color.setRGB(1, 1, 1); q.vertexColors = true; } if (soft) { const map = m0.uniforms.map; m0.uniforms.map = { value: null }; mesh.material = m0.clone(); m0.uniforms.map = map; mesh.material.uniforms = { map, k: { value: 1 } }; }
      if (!soft && m > 1500) mesh.userData.sun = coarser(g, .035); if (m > 3 * SLICE * 4) { const W = mesh.userData.walks = walks(g, idx, root.matrixWorld); g.setIndex(W[0].index); } mesh.userData.full = g.index;
      mesh.name = `${id}_packed_${one ? 'flat' : m0.name}`; mesh.userData.pack = true; mesh.castShadow = L.some(o => o.castShadow) && !/^(carpet|book)/.test(m0.name);   /* what lies flat, or stands in a shelf */ mesh.receiveShadow = L[0].receiveShadow; mesh.renderOrder = L[0].renderOrder; mesh.raycast = () => {}; mesh.matrixAutoUpdate = false; root.add(mesh); mesh.updateMatrixWorld(true); }
  }
  const same = q => { const o = q.o, a = o.matrixWorld.elements, b = q.at.elements; for (let i = 0; i < 15; i++) if (abs(a[i] - b[i]) > 1e-5) return false; const A = o.geometry.attributes; return o.geometry === q.g && o.material === q.m && A.position.version === q.p && (q.soft || A.aLit === q.lit && A.aLit?.version === q.l) && o.castShadow === q.cast && (q.hue === null || q.hue === hue(q.m)); };
  const rests = q => { const e = q.thing.matrixWorld.elements; q.was ??= [e[12], e[13], e[14]]; return shown(q.thing, null) && abs(e[12] - q.was[0]) + abs(e[13] - q.was[1]) + abs(e[14] - q.was[2]) < 1e-3; };
  const free = q => { const D = q.mesh.userData, own = v => v >= q.first && v < q.first + q.corners; for (const S of new Set([D.full, D.sun, ...(D.walks ?? []).map(w => w.index)])) if (S) { const A = S.array, w = [], c = []; for (let i = 0; i < A.length; i += 3) if (own(A[i]) || own(A[i + 1]) || own(A[i + 2])) { w.push(i); c.push(A[i], A[i + 1], A[i + 2]); A.fill(A[i], i, i + 3); } (q.cut ??= []).push([S, Uint32Array.from(w), Uint32Array.from(c)]); S.needsUpdate = true; } delete q.o.layers.test; q.o.userData.packed = false; };
  // after a fight the house comes back as it was: what was only cut then goes back into its pack
  const mend = q => { for (const [S, w, c] of q.cut) { w.forEach((i, k) => S.array.set(c.subarray(k * 3, k * 3 + 3), i)); S.needsUpdate = true; } q.cut = null; q.o.layers.test = quiet; q.o.userData.packed = true; };
  // a texel of the sun's picture is centimetres wide: there the packs are drawn from far fewer triangles
  let thin = false; const sun = on => { if (on === thin) return; thin = on; for (const id in rooms) for (const m of rooms[id].root.children) if (m.userData.sun) m.geometry.index = on ? m.userData.sun : m.userData.full; };
  // what of the packs a picture needs. sees(room, box, at): does this slice show in it? null: everything. gone collects the packs of which nothing shows
  const use = (m, r) => { m.geometry.index = m.userData.full = r[0]; m.geometry.setDrawRange(r[1], r[2]); }, all = m => m.geometry.setDrawRange(0, Infinity), each = f => { for (const id in rooms) for (const m of rooms[id].root.children) if (m.userData.walks) f(m, id); };
  const cut = (kind, sees, gone) => each((m, id) => { if (!sees) { m.userData.range = null; all(m); return; } if (!m.visible || !rooms[id].root.visible || !rooms[id].root.matrixWorld.equals(rooms[id].at)) { all(m); return; } let best = 1e9, r = [null, 0, 0];
      for (const w of m.userData.walks) { let a = 0, b = w.k; while (a < b && !sees(id, w.box, a * 6)) a++; while (b > a && !sees(id, w.box, b * 6 - 6)) b--; if (b - a < best) { best = b - a; r = [w.index, a * SLICE * 3, best * SLICE * 3]; } if (!best) { gone.push(m); return; } } (m.userData.range ??= {})[kind] = r; use(m, r); });
  // back to a picture that was begun before (the sun's and the mirror's are drawn in between)
  const again = kind => each(m => { const r = m.userData.range?.[kind]; if (r) use(m, r); else all(m); });
  return { pack, sun, cut, again, whole: () => each(all),
    // after the rooms have moved their things and before anything is drawn
    tick() { for (const id in rooms) { const P = rooms[id]; if (!P.root.matrixWorld.equals(P.at)) { P.gone = true; continue; }   /* in a fight the whole house may sink: then nothing in it has moved */ if (!P.root.visible) continue; const L = P.L; if (P.gone) { P.gone = false; P.root.updateMatrixWorld(true);   /* else only the room itself knows that it is back */ P.lost = P.lost.filter(q => { if (!shown(q.o, P.root) || !same(q)) return true; mend(q); L.push(q); return false; }); } for (let i = L.length; i--;) { const q = L[i]; if (shown(q.o, P.root) && same(q) && (!q.thing || q.thing === q.o || rests(q))) continue; free(q); if (!q.thing) P.lost.push(q); L[i] = L.at(-1); L.pop(); } } } };
}
