// The one way in for every model and picture. On a phone it takes the small twin from lite/, made by human-3d/pack.
// A decoded picture lies in memory a second time once the graphics chip has its own copy. So it is let go right after the upload: a small stand-in keeps its width and height, and the packed file stays,
// for the rare case that the chip asks again: other settings, or a copy with other settings. (After a lost context the page starts anew, see game.js.)
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { LITE } from './lite.js';
import { squeeze, rest } from './squeeze.js';
const { min } = Math, pause = ms => new Promise(f => setTimeout(f, ms)), HERE = new URL('./', import.meta.url).href;
export const road = path => HERE + (LITE ? 'lite/' : '') + path;   // where a file lies: 'house/shell.glb', 'dog.glb'

export const PLAN = HERE + 'house/plan.json', json = async url => JSON.parse(new TextDecoder().decode(await fetchBytes(url)));

// real progress, and five tries: a phone in a lift loses its connection for a moment
export async function fetchBytes(url, onPart = () => {}) {
  for (let n = 0, why; ; n++) {
    let bell; const stop = new AbortController(), alive = () => { clearTimeout(bell); bell = setTimeout(() => stop.abort(), 15000); };   // 15 s without a byte: a lost line, and it counts twice
    try {
      alive(); const r = await fetch(url, { signal: stop.signal }); if (r.status === 404) throw Object.assign(new Error(url + ' 404'), { gone: true }); if (!r.ok) throw new Error(url + ' ' + r.status);
      const total = +r.headers.get('content-length') || 0, rd = r.body.getReader(); let buf = new Uint8Array(total || 1 << 20), at = 0;
      for (;;) { const { done, value } = await rd.read(); alive(); if (done) break; if (at + value.length > buf.length) { const b = new Uint8Array(Math.max(buf.length * 2, at + value.length)); b.set(buf.subarray(0, at)); buf = b; } buf.set(value, at); at += value.length; onPart(min(1, at / (total || 14e6))); }
      onPart(1); return at === buf.length ? buf.buffer : buf.buffer.slice(0, at);
    } catch (e) { why = e; if (stop.signal.aborted) n++; if (e.gone || n > 3) throw why; await pause(400 * 2 ** n); } finally { clearTimeout(bell); }
  }
}
const small = async (path, take) => { if (!LITE) return take(HERE + path); try { return await take(road(path)); } catch (e) { if (!e.gone) throw e; return take(HERE + path); } };   // no small twin: the full one

// ---- pictures
const old = (() => { const u = typeof navigator === 'object' ? navigator.userAgent : '', v = u.match(/Version\/(\d+)/); return typeof createImageBitmap !== 'function' || /^((?!chrome|android).)*safari/i.test(u) && v && +v[1] < 17; })();   // early Safari turns such bitmaps upside down
const decode = blob => old ? new Promise((ok, no) => { const i = new Image(), u = URL.createObjectURL(blob); i.onload = () => { URL.revokeObjectURL(u); ok(i); }; i.onerror = () => { URL.revokeObjectURL(u); no(new Error('picture')); }; i.src = u; }) : createImageBitmap(blob, { colorSpaceConversion: 'none', premultiplyAlpha: 'none' });
const held = new WeakMap(), key = t => [t.wrapS, t.wrapT, t.magFilter, t.minFilter, t.anisotropy, t.internalFormat, t.format, t.type, t.generateMipmaps, t.premultiplyAlpha, t.flipY, t.unpackAlignment, t.colorSpace].join();
// on the full road what has come is packed on the chip, a few at a time (squeeze.js)
let chip = null, wait = 0; const line = [];
function work() { wait = 0; if (chip.getContext().isContextLost()) return; try { for (let left = 5e6; line.length && left > 0;) { const t = line.shift(), q = held.get(t.source), k = key(t); if (!t.isCompressedTexture && squeeze(chip, t, [...q.all].filter(o => key(o) === k))) { left -= t.source.data.width * t.source.data.height; q.seen.add(key(t)); } } } catch (e) { console.warn('squeeze', e.message); line.length = 0; } if (line.length) wait = setTimeout(work, 8); else rest(); }
function given(t) {   // three.js has just handed it to the chip
  const s = t.source, q = held.get(s), k = key(t); if (!q) return;
  if (s.dataReady) { q.seen.add(k); const i = s.data; if (!i || i.gone) return; s.data = { width: i.width, height: i.height, gone: true }; s.dataReady = false; t.mipmaps.length = 0; i.close?.(); if (i.src) i.src = ''; if (!LITE && chip) { line.push(t); wait ||= setTimeout(work, 0); } }
  else if (!q.seen.has(k) && q.again && !q.busy) { q.busy = true; q.again().then(i => { if (t.isCompressedTexture) { t.isCompressedTexture = false; t.format = THREE.RGBAFormat; t.generateMipmaps = true; t.mipmaps = []; } s.data = i; s.dataReady = true; t.needsUpdate = true; }).catch(e => console.warn('picture', t.name, e.message)).finally(() => q.busy = false); }
}
// after this the texture keeps nothing in the computer's memory once it is drawn; again(): the picture once more, if it is ever needed
export function letGo(t, again = null) {
  if (t.onUpdate === given) return t; if (!held.has(t.source)) held.set(t.source, { again, seen: new Set(), busy: false, all: new Set() }); held.get(t.source).all.add(t); t.onUpdate = given; t.addEventListener('dispose', () => held.get(t.source)?.seen.delete(key(t)));
  t.clone = function () { const c = THREE.Texture.prototype.clone.call(this); if (this.isCompressedTexture) c.isCompressedTexture = true; return letGo(c); }; return t;
}
// hand the pictures of a model over now, rather than when each thing first comes into sight
export function hand(renderer, root) { chip = renderer; root?.traverse(o => { for (const m of [o.material].flat()) for (const k in m) { const t = m[k]; if (t?.isTexture && t.source.dataReady && held.has(t.source)) renderer.initTexture(t); } }); }
const texture = async blob => letGo(Object.assign(new THREE.Texture(await decode(blob)), { needsUpdate: true }), () => decode(blob));
// a picture that is a file of its own ('house/art/forest.webp'); null when it is not there
export async function picture(path) { let b; try { b = await small(path, fetchBytes); } catch (e) { if (e.gone) return null; throw e; } const t = await texture(new Blob([b], { type: 'image/' + path.split('.').pop() })); t.flipY = false; return t; }

// While a demon is there the light road borrows the memory of pictures nobody can see. aside(roots, all, bytes): the pictures that only these roots use (the first to go comes first) leave the chip until so many bytes are free.
// back(stay): they return, but not those of the roots in `stay`; the last first, each in a moment of its own
const laid = [], of = root => { const L = new Set(); root.traverse(o => { for (const m of [o.material].flat()) for (const k in m) if (m[k]?.isTexture && held.has(m[k].source)) L.add(m[k].source); }); return L; }; let coming = null, stay = [];
export function aside(roots, all, bytes) {
  const uses = new Map(); for (const r of all) for (const s of of(r)) uses.set(s, (uses.get(s) ?? 0) + 1); let free = laid.reduce((n, q) => n + q.size, 0);
  for (const r of roots) for (const s of of(r)) { if (free >= bytes) return free; const q = held.get(s), size = (s.data?.width ?? 0) * (s.data?.height ?? 0) * 5.33; if (uses.get(s) > 1 || q.laid || !q.seen.size || size < 2e5) continue; const ts = [...new Map([...q.all].map(t => [key(t), t]).filter(([k]) => q.seen.has(k))).values()]; q.laid = true; laid.push({ q, size, ts, r }); free += size; for (const t of q.all) t.dispose(); } return free;
}
export const back = (but = []) => { stay = but; return coming ??= (async () => { await null; for (let i; (i = laid.findLastIndex(e => !stay.includes(e.r))) >= 0;) { const [{ q, ts }] = laid.splice(i, 1); q.laid = false; for (const t of ts) { chip.initTexture(t); for (let n = 0; q.busy && n < 80; n++) await pause(12); chip.initTexture(t); await pause(34); } } coming = null; })(); };

// a model that has gone: shapes, materials and their pictures, but not the sky that all share
export function scrap(root, sky) { root.traverse(o => { o.geometry?.dispose(); for (const m of [o.material].flat()) if (m) { for (const k in m) if (m[k]?.isTexture && m[k] !== sky) m[k].dispose(); m.dispose(); } o.skeleton?.dispose(); }); }

// ---- models
export async function parse(buf) {
  const gltf = await new GLTFLoader().register(p => { const done = {}; p.loadImageSource = i => done[i] ? done[i].then(t => t.clone()) : done[i] = p.getDependency('bufferView', p.json.images[i].bufferView).then(b => texture(new Blob([b], { type: p.json.images[i].mimeType }))); return { name: 'pictures' }; }).parseAsync(buf, '');
  const p = gltf.parser, i = p.json.materials?.findIndex(m => m.name === 'lightmap') ?? -1; if (i >= 0) { const t = gltf.lightmap = await p.getDependency('texture', p.json.materials[i].emissiveTexture.index); t.colorSpace = THREE.SRGBColorSpace; t.channel = 1; }
  p.cache.removeAll(); p.textureCache = {}; p.sourceCache = {}; for (const k in p.extensions) if (p.extensions[k]?.body) p.extensions[k].body = null;
  return gltf;
}
export const load = async (path, onPart) => parse(await small(path, u => fetchBytes(u, onPart)));
