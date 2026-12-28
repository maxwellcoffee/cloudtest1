// The dog and the nine demons on the light road.
import { io, flat, paint, open, shrink, webp, save, put, kinds, back, fs } from './glb.mjs';
import { skinned } from './people.mjs';
const { min, round } = Math;
const count = root => root.listMeshes().reduce((n, m) => n + m.listPrimitives().reduce((k, p) => k + (p.getMode() === 4 ? (p.getIndices() ?? p.getAttribute('POSITION')).getCount() / 3 : 0), 0), 0);

const SHARE = { fear: [5200, 700, 700, 420], abandon: [7000], grief: [6800, 500], numb: [5200, 1700], rage: [6800, 300, 300], unworthy: [4400, 1600, 900, 160, 160], jealousy: [7000, 200, 200, 200, 200], control: [7000, 300, 300], shame: [4800, 1100, 700, 160, 160] };
export async function demon(id, play, out, log) {
  const doc = await io.read(`${play}/demons/${id}.glb`), root = doc.getRoot(), was = count(root), size = p => p.getIndices().getCount(), P = root.listMeshes().flatMap(m => m.listPrimitives()).sort((a, b) => size(b) - size(a));
  P.forEach((p, i) => { const q = open(p), K = kinds(p), most = min(SHARE[id][i], q.ix.length / 3); back(doc, p, skinned(q, most, { normal: .012, uv: id === 'unworthy' ? 3 : .3, morph: 1, flags: i ? ['ErrorAbsolute', 'Permissive'] : ['ErrorAbsolute'] }), K); });
  webp(doc); const pics = [], role = new Map(); for (const m of root.listMaterials()) { role.set(m.getBaseColorTexture(), 512); role.set(m.getNormalTexture(), 512); role.set(m.getMetallicRoughnessTexture(), 256); role.set(m.getOcclusionTexture(), 256); role.set(m.getEmissiveTexture(), 256); }
  for (const t of root.listTextures()) pics.push((await shrink(t, role.get(t) ?? 512, { tol: 2.2, quality: 84 })).slice(0, 2).join('x')); const b = await save(doc, `${out}/demons/${id}.glb`);
  log(`demon ${id}: ${was} -> ${count(root)} triangles, ${b >> 10} KB; ${pics.join(' ')}; ${P.map(p => size(p) / 3).join(' ')}`);
}

export async function dog(play, out, log) {
  const doc = await io.read(`${play}/dog.glb`), root = doc.getRoot(), was = count(root), prim = n => root.listNodes().find(x => x.getName() === n && x.getMesh()).getMesh().listPrimitives()[0];
  for (const [n, most] of [['fur', 3000], ['wet', 900], ['eyes', 420]]) { const p = prim(n), q = open(p), K = kinds(p); back(doc, p, skinned(q, most, { normal: .004, uv: .2, flags: ['ErrorAbsolute', 'Permissive'] }), K); }
  // fewer curls, each wider (the seeds lie in the file in any order, so the first ones are an even choice): dog.js bends them from `coil` and `card`
  const fewer = (n, most, grow) => { const p = prim(n); for (const s of p.listSemantics()) { const a = p.getAttribute(s), k = a.getElementSize(), v = a.getArray().slice(0, most * k); if (s === '_CURL') for (let i = 0; i < v.length; i++) if (grow[i % 4]) v[i] = min(255, round(v[i] * grow[i % 4])); p.setAttribute(s, put(doc, v, k, a.getNormalized())); } p.setIndices(null); };
  fewer('curls', 1900, [0, 1.2, 1.62, 0]); fewer('coils', 1350, [1.3, 1.85, 0, 1.2]);
  const shape = (n, P, ix) => { const p = prim(n), K = kinds(p), v = Float32Array.from(P.flat()); back(doc, p, { a: { POSITION: { v, k: 3 }, NORMAL: { v: Float32Array.from(P.flatMap(() => [0, 0, 1])), k: 3 }, TEXCOORD_0: { v: Float32Array.from(P.flatMap(([x, y]) => [x + .5, y])), k: 2 } }, t: [], ix }, K); };
  const strip = (rows, zs) => { const P = [], ix = []; for (const z of zs) { const b = P.length; rows.forEach((y, r) => { P.push([-.5, y, z], [.5, y, z]); if (r) { const a = b + r * 2 - 2; ix.push(a, a + 1, a + 3, a, a + 3, a + 2); } }); } return [P, ix]; };
  shape('card', ...strip([0, .5, 1], [0])); shape('coil', ...strip([0, .1, .25, .42, .6, .8, 1], [1]));
  webp(doc); const pics = []; for (const t of root.listTextures()) if (!paint(t)) await flat(t); else pics.push(t.getName() + ' ' + (await shrink(t, 256, { tol: 2 })).join('/')); const b = await save(doc, `${out}/dog.glb`);
  log(`dog: ${was} -> ${count(root)} triangles + curls ${6252 * 6 + 4565 * 66} -> ${1900 * 4 + 1350 * 12}, ${b >> 10} KB; ${pics.join(', ')}`);
}
export const demons = play => fs.readdirSync(`${play}/demons`).filter(f => f.endsWith('.glb')).map(f => f.slice(0, -4));
