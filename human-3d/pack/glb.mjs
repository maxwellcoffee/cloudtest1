// Reading and writing .glb files, plain arrays instead of accessors, and pictures no larger than they need to be.
import fs from 'node:fs'; import path from 'node:path';
import { NodeIO, VertexLayout } from '@gltf-transform/core';
import { ALL_EXTENSIONS, EXTTextureWebP } from '@gltf-transform/extensions';
import sharp from 'sharp';
sharp.concurrency(2);
export const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).setVertexLayout(VertexLayout.SEPARATE);
const { min, max, round, sqrt, abs } = Math;

const floats = a => { const k = a.getElementSize(), n = a.getCount(), F = new Float32Array(n * k), e = []; for (let i = 0; i < n; i++) { a.getElement(i, e); for (let c = 0; c < k; c++) F[i * k + c] = e[c]; } return F; };
const TYPE = { 1: 'SCALAR', 2: 'VEC2', 3: 'VEC3', 4: 'VEC4' };
export const put = (doc, array, k, normalized = false) => doc.createAccessor().setType(TYPE[k]).setArray(array).setNormalized(normalized).setBuffer(doc.getRoot().listBuffers()[0]);

// a primitive as plain numbers: { a: { POSITION: { v, k }, ... }, t: [{ POSITION: { v, k } }], ix }; everything real, nothing normalised
export function open(p) { const take = L => { const o = {}; for (const [s, a] of L) o[s] = { v: floats(a), k: a.getElementSize() }; return o; }, get = q => take(q.listSemantics().map(s => [s, q.getAttribute(s)]));
  const a = get(p), n = a.POSITION.v.length / 3, I = p.getIndices(); return { a, t: p.listTargets().map(get), ix: I ? Uint32Array.from(I.getArray()) : Uint32Array.from({ length: n }, (_, i) => i) }; }
// only the vertices that are used, in the order they are used
export function tidy(q) { const map = new Map(), from = [], ix = new Uint32Array(q.ix.length); for (let i = 0; i < ix.length; i++) { let v = map.get(q.ix[i]); if (v === undefined) { map.set(q.ix[i], v = from.length); from.push(q.ix[i]); } ix[i] = v; }
  const pick = o => Object.fromEntries(Object.entries(o).map(([s, { v, k }]) => { const w = new Float32Array(from.length * k); from.forEach((f, i) => { for (let c = 0; c < k; c++) w[i * k + c] = v[f * k + c]; }); return [s, { v: w, k }]; })); return { a: pick(q.a), t: q.t.map(pick), ix }; }
// back into the file, each kind of number as small as it may be
export function close(doc, p, q) {
  const n = q.a.POSITION.v.length / 3, small = (s, { v, k }, morph) => { const span = () => { let a = 9e9, b = -9e9; for (const x of v) { a = min(a, x); b = max(b, x); } return [a, b]; };
    if (s === 'NORMAL' && !morph) return put(doc, Int8Array.from(v, x => round(max(-1, min(1, x)) * 127)), k, true);
    if (s === 'NORMAL') return put(doc, Int8Array.from(v, x => round(max(-1, min(1, x)) * 127)), k, true).setSparse(true); if (morph) return put(doc, Float32Array.from(v, x => abs(x) < 2e-5 ? 0 : x), k).setSparse(true);
    if (/^TEXCOORD/.test(s)) { const [a, b] = span(); if (a >= 0 && b <= 1) return put(doc, Uint16Array.from(v, x => round(x * 65535)), k, true); }
    if (/^COLOR/.test(s) && q.a.JOINTS_0 && span()[1] > .35) return put(doc, Uint8Array.from(v, x => round(min(1, max(0, x)) * 255)), k, true);
    if (/^COLOR/.test(s)) return put(doc, Uint16Array.from(v, x => round(min(1, max(0, x)) * 65535)), k, true);
    if (s === '_LIT') return put(doc, Uint8Array.from(v, x => round(x * 255)), k, true);
    if (/^JOINTS/.test(s)) return put(doc, Uint8Array.from(v), k);
    if (/^WEIGHTS/.test(s)) { const w = new Uint8Array(v.length); for (let i = 0; i < n; i++) { let sum = 0, big = 0; const t = v[i * 4] + v[i * 4 + 1] + v[i * 4 + 2] + v[i * 4 + 3] || 1; for (let c = 0; c < 4; c++) { sum += w[i * 4 + c] = round(v[i * 4 + c] / t * 255); if (w[i * 4 + c] > w[i * 4 + big]) big = c; } w[i * 4 + big] += 255 - sum; } return put(doc, w, 4, true); }
    return put(doc, Float32Array.from(v), k); };
  for (const s of p.listSemantics()) p.setAttribute(s, null); for (const s in q.a) p.setAttribute(s, small(s, q.a[s])); p.listTargets().forEach((t, i) => { for (const s in q.t[i]) t.setAttribute(s, small(s, q.t[i][s], true)); });
  p.setIndices(put(doc, n > 65535 ? q.ix : Uint16Array.from(q.ix), 1));
}

// numbers go back in the form they came in
export const kinds = p => [p, ...p.listTargets()].map(q => Object.fromEntries(q.listSemantics().map(s => { const a = q.getAttribute(s); return [s, [a.getArray().constructor, a.getNormalized()]]; })));
const FULL = { Int8Array: 127, Uint8Array: 255, Int16Array: 32767, Uint16Array: 65535 };
export function back(doc, p, q, K) { const like = ({ v, k }, [C, n]) => put(doc, n ? C.from(v, x => round(max(C.name[0] === 'U' ? 0 : -1, min(1, x)) * FULL[C.name])) : C.name[0] === 'F' ? Float32Array.from(v) : C.from(v, round), k, n);
  for (const s in q.a) p.setAttribute(s, like(q.a[s], K[0][s])); p.listTargets().forEach((t, i) => { for (const s in q.t[i]) { const v = q.t[i][s].v, dull = s === 'NORMAL' ? .03 : .0012; for (let j = 0; j < v.length; j += 3) if (Math.hypot(v[j], v[j + 1], v[j + 2]) < dull) v[j] = v[j + 1] = v[j + 2] = 0; let some = 0; for (let j = 0; j < v.length; j += 3) some += v[j] || v[j + 1] || v[j + 2] ? 1 : 0; t.setAttribute(s, like(q.t[i][s], K[i + 1][s]).setSparse(some < v.length / 5)); } }); p.setIndices(put(doc, q.a.POSITION.v.length / 3 > 65535 ? q.ix : Uint16Array.from(q.ix), 1)); }
export const exact = (doc, p, q) => back(doc, p, q, kinds(p));

// the smallest size at which a picture still looks the same, never more than `most` on its long side
export async function shrink(t, most, { tol = 3.2, quality = 82, least = 32, size = null } = {}) {
  const src = Buffer.from(t.getImage()), m = await sharp(src).metadata(), raw = async s => s.ensureAlpha().raw().toBuffer(), full = await raw(sharp(src)); let W = m.width, H = m.height; const long = max(W, H); let best = min(most, long);
  if (!size) for (let s = best / 2; s >= least; s /= 2) { const w = max(4, round(W * s / long)), h = max(4, round(H * s / long)), d = await sharp(full, { raw: { width: W, height: H, channels: 4 } }).resize(w, h, { fit: 'fill', kernel: 'lanczos3' }).png().toBuffer(), b = await raw(sharp(d).resize(W, H, { fit: 'fill', kernel: 'cubic' })); let e = 0; for (let i = 0; i < b.length; i++) e += (b[i] - full[i]) ** 2; if (sqrt(e / b.length) > tol) break; best = s; }
  const w = size?.[0] ?? max(4, round(W * best / long)), h = size?.[1] ?? max(4, round(H * best / long)); const to = [w, h, { fit: 'fill', kernel: 'lanczos3' }]; let pic = sharp(src).resize(...to); if (m.hasAlpha) { const a = await sharp(src).extractChannel(3).resize(...to).raw().toBuffer(); pic = sharp(await sharp(src).removeAlpha().resize(...to).raw().toBuffer(), { raw: { width: w, height: h, channels: 3 } }).joinChannel(a, { raw: { width: w, height: h, channels: 1 } }); }   // the fourth channel may be anything: colour stays under it
  const out = await pic.webp({ exact: true, quality, alphaQuality: 90, smartSubsample: true, effort: 6 }).toBuffer();
  t.setImage(out).setMimeType('image/webp'); if (t.getURI()) t.setURI(t.getURI().replace(/\.\w+$/, '.webp')); return [w, h, out.length];
}
// relief and gloss: the plain shader of the light road (plain.js) does not look at them, but scripts expect a picture to be there. Its mean colour, four points wide
export async function flat(t) { const b = Buffer.from(t.getImage()), c = (await sharp(b).stats()).channels.map(q => round(q.mean)); t.setImage(await sharp({ create: { width: 4, height: 4, channels: 3, background: { r: c[0], g: c[1] ?? c[0], b: c[2] ?? c[0] } } }).webp({ lossless: true }).toBuffer()).setMimeType('image/webp'); if (t.getURI()) t.setURI(t.getURI().replace(/\.\w+$/, '.webp')); }
// folds and wrinkles of the relief as light and dark in the picture itself: ridges a little lighter, creases darker. how: strength for fine, middle and broad forms
export async function crease(col, nrm, how = [.5, .9, 1.2]) {
  const c = sharp(Buffer.from(col.getImage())), m = await c.metadata(), S = min(1024, m.width), H = round(S * m.height / m.width), n = sharp(Buffer.from(nrm.getImage())).removeAlpha().resize(S, H, { fit: 'fill' }), base = await n.png().toBuffer(), D = new Float32Array(S * H);
  for (const [i, r] of [1, 3.5, 10].entries()) { const b = await sharp(base).blur(r).raw().toBuffer(), at = (x, y, k) => b[(min(H - 1, max(0, y)) * S + min(S - 1, max(0, x))) * 3 + k] / 127.5, d = max(1, round(r)); for (let y = 0; y < H; y++) for (let x = 0; x < S; x++) D[y * S + x] += how[i] * max(-.16, min(.16, at(x + d, y, 0) - at(x - d, y, 0) - at(x, y + d, 1) + at(x, y - d, 1))); }
  const M = Buffer.alloc(S * H * 3); for (let i = 0; i < D.length; i++) M[i * 3] = M[i * 3 + 1] = M[i * 3 + 2] = max(0, min(255, round(128 * (1 + max(-.45, min(.4, D[i])))))); const q = await c.resize(S, H, { fit: 'fill' }).raw().toBuffer({ resolveWithObject: true }), k = q.info.channels; for (let i = 0; i < D.length; i++) for (let j = 0; j < 3; j++) q.data[i * k + j] = min(255, round(q.data[i * k + j] * M[i * 3] / 128));
  col.setImage(await sharp(q.data, { raw: { width: S, height: H, channels: k } }).webp({ lossless: true, exact: true }).toBuffer()).setMimeType('image/webp');
}
export const paint = t => t.listParents().some(m => m.propertyType === 'Material' && (m.getBaseColorTexture() === t || m.getEmissiveTexture() === t));   // is it a picture one sees?
export const webp = doc => doc.createExtension(EXTTextureWebP).setRequired(true);
export async function save(doc, to) { for (const a of doc.getRoot().listAccessors()) if (!a.listParents().some(p => p.propertyType !== 'Root')) a.dispose(); for (const t of doc.getRoot().listTextures()) if (!t.listParents().some(p => p.propertyType !== 'Root')) t.dispose();
  fs.mkdirSync(path.dirname(to), { recursive: true }); // (the writer rounds sparse whole numbers to nothing when they are marked as fractions, so the mark is added afterwards)
  for (const a of doc.getRoot().listAccessors()) if (a.getSparse() && a.getNormalized()) a.setNormalized(false).setName('_n'); let b = Buffer.from(await io.writeBinary(doc)); const n = b.readUInt32LE(12), j = JSON.parse(b.subarray(20, 20 + n)); for (const a of j.accessors) if (a.name === '_n') { delete a.name; a.normalized = true; for (const k of ['min', 'max']) if (a[k]) a[k] = a[k].map(Math.round); }
  let t = JSON.stringify(j); t += ' '.repeat((4 - Buffer.byteLength(t) % 4) % 4); const head = Buffer.alloc(20); b.copy(head, 0, 0, 20); head.writeUInt32LE(Buffer.byteLength(t), 12); b = Buffer.concat([head, Buffer.from(t), b.subarray(20 + n)]); b.writeUInt32LE(b.length, 8); fs.writeFileSync(to, b); return b.length; }
export { sharp, fs };
