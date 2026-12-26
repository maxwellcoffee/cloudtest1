// A room on the light road: fewer triangles, small pictures, and its baked daylight inside the same file: per vertex (_LIT: roots of red, green, blue; a = 0 lightmap, .5 vertex) or in a plain picture (the material 'lightmap', TEXCOORD_1).
import zlib from 'node:zlib';
import { io, flat, paint, open, tidy, close, shrink, webp, save, sharp, fs } from './glb.mjs';
import { fewer, reach, pieces, blown } from './mesh.mjs';
const { min, max, sqrt, exp, abs, round } = Math;
const inflate = f => { const b = zlib.inflateSync(Buffer.from(JSON.parse(fs.readFileSync(f)).data, 'base64')); return b.buffer.slice(b.byteOffset, b.byteOffset + b.length); };

const TRIS = { shell: 18000, living_n: 21500, living_s: 23500, movement: 21500, dining: 22000, kitchen: 23000, hall: 16000, bathroom: 15000, office: 19500, bedroom: 19000 };
const FINER = { silk: .22, webbing: .35, chrome: .4, vcol: .8, gloss: .8, books: 2.5, water: .5, blind: .5, plank: .2, wall: .3, ceiling: .3, trim: .5, petals: 1.5, castiron: .8, glaze: .7, curtain: .7, decorcloth: .15, decor: .5 };   // materials that need more care (or less)
const LOOSE = [[/stone/, .16], [/petals|straw|\.fir|leaf/, .1], [/^shell_vcol/, .14], [/^(living_n_vcol|sloth|tree_|lamb)/, .085], [/kitchen_gloss/, .05]];   // rough things need no round outline
const HERE = { shell: { vcol: 2.2 }, living_n: { stoneN: 2, stoneE: 2, straw: 1.5 } };
const CARE = [[/^door_textile/, .12]];   // single things that need more: the cloth on the front door hangs in fine folds, and with few triangles its picture creases
const RELIEF = /^(carpet|stoneN|stoneE|duvet|bedcotton|linen|bedlinen|filled|straw|curtain|altar_cloth|seagrass|stucco|gravel|leather|hide)$/, DETAIL = /^(ln_atlas|art|books|print|screen|k_decor|paper|panel|silk|rooster|yantra|forest|carpet_c|weave|floral)$/;   // keeps its relief; pictures with writing or drawings

// 12 bits of brightness and two colour ratios (deep() in house/bake.py): plain light, as an sRGB picture that the graphics chip reads directly
async function lightmap(file, w, h) {
  const { data: s, info } = await sharp(file).ensureAlpha().raw().toBuffer({ resolveWithObject: true }), W = info.width, t3 = info.height - h, E = i => exp((i - 128) / 84), F = new Float32Array(w * h * 3); let top = 0;
  for (let y = 0, o = 0; y < h; y++) { const lo = (h + y % t3) * W * 4, ch = y / t3 | 0; for (let x = 0; x < w; x++, o += 3) { const i = (y * W + x) * 4, q = ((s[i + 1] << 4 | s[lo + x * 4 + ch]) / 4095) ** 2, r = E(s[i]), u = E(s[i + 2]); F[o] = q * r; F[o + 1] = max(0, q * (1 - .2126 * r - .0722 * u) / .7152); F[o + 2] = q * u; } }
  for (const v of F) top = max(top, v); top = max(1, top); let seed = 7; const rnd = () => (seed = seed * 16807 % 2147483647) / 2147483647, B = new Uint8Array(F.length); for (let i = 0; i < F.length; i++) { const v = F[i] / top; B[i] = max(0, min(255, round((v <= .0031308 ? v * 12.92 : 1.055 * v ** (1 / 2.4) - .055) * 255 + rnd() - .5))); }
  return { top, image: await sharp(Buffer.from(B), { raw: { width: w, height: h, channels: 3 } }).webp({ quality: 93, smartSubsample: true, effort: 6 }).toBuffer() };
}

// the light of one primitive, as light.js lays it on: some vertices are doubled where charts of the lightmap meet
function dress(q, e, f) {
  const n = e.n, l = new Uint8Array(f, e.l, n * 3); let src = [], uv = null; if (e.lm) { const [ns, os, np, oi, ov, ou] = e.lm; src = new Uint32Array(f, os, ns); const I = new Uint32Array(f, oi, np), v = new Uint32Array(f, ov, np); for (let i = 0; i < np; i++) q.ix[I[i]] = v[i]; uv = new Uint16Array(f.slice(ou, ou + (n + ns) * 4)); }
  const N = n + src.length; if (src.length) for (const s in q.a) { const { v, k } = q.a[s], w = new Float32Array(N * k); w.set(v); src.forEach((a, i) => { for (let c = 0; c < k; c++) w[(n + i) * k + c] = v[a * k + c]; }); q.a[s].v = w; }
  const L = new Float32Array(N * 4); for (let i = 0; i < N; i++) { const s = i < n ? i : src[i - n]; for (let c = 0; c < 3; c++) L[i * 4 + c] = l[s + c * n] / 255; L[i * 4 + 3] = uv && uv[i * 2] < 65535 ? 0 : 128 / 255; } q.a._LIT = { v: L, k: 4 };
  if (uv && L.some((v, i) => i % 4 === 3 && v === 0)) q.a.TEXCOORD_1 = { v: Float32Array.from(uv, v => v / 65535), k: 2 };
}

// fur, needles, grass: hundreds of loose pieces of a triangle or two. Every so many stay, larger
function thin(q, most) {
  const P = pieces(q.a.POSITION.v, q.ix), L = P.list, small = L.filter(p => p.tris <= 6 && p.long < .4), tuft = small.reduce((a, p) => a + p.tris, 0); if (small.length < 300 || tuft < most) return; const keep = most / tuft, grow = min(2.2, sqrt(1 / keep)); let run = 0; const f = L.map(p => p.tris <= 6 && p.long < .4 ? (run += keep) >= 1 ? (run -= 1, grow) : 0 : 1), ix = [];
  for (let i = 0; i < q.ix.length; i += 3) if (f[P.id[q.ix[i]]]) ix.push(q.ix[i], q.ix[i + 1], q.ix[i + 2]); const p = q.a.POSITION.v; for (let i = 0; i < P.id.length; i++) { const k = P.id[i], g = f[k] || 1; if (g !== 1) for (let c = 0; c < 3; c++) p[i * 3 + c] = L[k].mid[c] + (p[i * 3 + c] - L[k].mid[c]) * g; } q.ix = Uint32Array.from(ix);
}

export async function room(id, play, out, log) {
  const doc = await io.read(`${play}/house/${id}.glb`), root = doc.getRoot(), index = JSON.parse(fs.readFileSync(`${play}/house/light/index.json`)), P = index.parts[id], f = inflate(`${play}/house/light/${id}.json`), R = { light: P.R }, jobs = []; let old = 0;
  const seen = new Set(); for (const node of root.listNodes()) { const mesh = node.getMesh(); if (!mesh || seen.has(mesh)) continue; seen.add(mesh); mesh.listPrimitives().forEach((p, i) => { const q = open(p), e = P.meshes[`${node.getName()}#${i}`], pos = q.a.POSITION.v, n = pos.length / 3; old += q.ix.length / 3;
    let ok = e && e.n === n && e.t === q.ix.length; if (ok) { let s = 0, k = 0; for (let i = 0; i < n; i += max(1, n >> 6), k++) s += (pos[i * 3] + 2 * pos[i * 3 + 1] + 3 * pos[i * 3 + 2]) * (k % 7 + 1); ok = abs(s - e.c) < .02 + abs(e.c) * 1e-4; } if (!ok) log(`${id}: no light for ${node.getName()}#${i}`);
    if (ok) { dress(q, e, f); const w = node.getWorldMatrix(); if (e.m?.some((v, i) => abs(v - w[i]) > .002)) log(`${id}: ${node.getName()} stood elsewhere`); } if (ok && !e.sun) p.setExtras({ ...p.getExtras(), sunless: 1 });
    const mat = p.getMaterial(), pic = !!(mat.getBaseColorTexture() || mat.getNormalTexture()); if (!pic && q.a.TEXCOORD_0) delete q.a.TEXCOORD_0; thin(q, /fir/.test(mat.getName()) ? 4400 : /^movement/.test(node.getName()) ? 2200 : /^(sloth|lamb)/.test(node.getName()) ? 700 : 1300);
    const loose = LOOSE.find(([r]) => r.test(node.getName() + '.' + mat.getName())); jobs.push({ p, q, round: loose?.[1], mat: mat.getName(), node: node.getName(), parts: pieces(q.a.POSITION.v, q.ix), uv: q.a.TEXCOORD_0 ? reach(q.a.POSITION.v, q.a.TEXCOORD_0.v, q.ix) : 0, uv1: q.a.TEXCOORD_1 ? reach(q.a.POSITION.v, q.a.TEXCOORD_1.v, q.ix.filter((_, i, a) => q.a._LIT.v[a[i - i % 3] * 4 + 3] === 0)) : 0 }); }); }
  const cut = (j, e) => { const a = j.q.a; e *= CARE.find(([r]) => r.test(j.node))?.[1] ?? HERE[id]?.[j.mat] ?? FINER[j.mat] ?? 1; const more = [[a.NORMAL.v, 3, .007]]; if (j.uv) more.push([a.TEXCOORD_0.v, 2, .4 * j.uv]); if (a.COLOR_0) more.push([a.COLOR_0.v, a.COLOR_0.k, .03]); if (a._LIT) more.push([a._LIT.v.map((v, i) => i % 4 === 3 ? v * 4 : v), 4, .035]); if (j.uv1) more.push([a.TEXCOORD_1.v, 2, .3 * min(j.uv1, 60)]);
    const go = (p, ix) => fewer(p, ix, more, e, { flags: ['ErrorAbsolute', 'Permissive'] }), P = j.parts, out = []; let ix = j.q.ix;   // whatever would melt away, or lose half its surface, is cut more gently, in the end not at all
    const loss = (q, r) => { const A = new Float32Array(P.list.length), p = a.POSITION.v; for (let i = 0; i < r.length; i += 3) { const [x, y, z] = [r[i] * 3, r[i + 1] * 3, r[i + 2] * 3], e = k => p[y + k] - p[x + k], f = k => p[z + k] - p[x + k]; A[P.id[r[i]]] += Math.hypot(e(1) * f(2) - e(2) * f(1), e(2) * f(0) - e(0) * f(2), e(0) * f(1) - e(1) * f(0)) / 2; } return A; };
    for (const [part, most] of [[2.5, 6], [6, 12], [14, 30], [30, 90]]) { const r = go(blown(a.POSITION.v, P, e, part, most, j.round), ix), A = loss(j, r), fine = k => A[k] > (P.list[k].long > .05 && P.list[k].long < 1.2 && !j.round ? .72 : 0) * P.list[k].area; out.push(r.filter((_, i) => fine(P.id[r[i - i % 3]]))); ix = ix.filter((_, i, a) => { const k = P.id[a[i - i % 3]]; return !fine(k) && P.list[k].long > .015; }); if (!ix.length) break; } out.push(ix);
    const all = new Uint32Array(out.reduce((n, o) => n + o.length, 0)); let at = 0; for (const o of out) { all.set(o, at); at += o.length; } return all; };
  let lo = .0025, hi = id === 'shell' ? .013 : .02; const total = e => jobs.reduce((a, j) => a + cut(j, e).length / 3, 0); if (total(lo) > TRIS[id]) for (let i = 0; i < 7; i++) { const m = sqrt(lo * hi); if (total(m) > TRIS[id]) lo = m; else hi = m; } else hi = lo;
  let now = 0; const rows = []; for (const j of jobs) { const was = j.q.ix.length / 3; { const all = j.q.ix; j.q.ix = cut(j, hi); if (!j.q.ix.length) j.q.ix = all; } now += j.q.ix.length / 3; rows.push([j.q.ix.length / 3, was, j.node + '.' + j.mat]); j.q = tidy(j.q); }

  webp(doc); if (P.tex) { const m = await lightmap(`${play}/house/light/${id}.webp`, ...P.tex); if (m.top > 1) { for (const j of jobs) if (j.q.a._LIT) j.q.a._LIT.v = j.q.a._LIT.v.map((v, i) => i % 4 === 3 ? v : v / sqrt(m.top)); R.light *= m.top; }
    const t = doc.createTexture('lightmap').setImage(m.image).setMimeType('image/webp'), k = doc.createMaterial('lightmap').setEmissiveTexture(t); k.getEmissiveTextureInfo().setTexCoord(1).setMinFilter(9729).setMagFilter(9729).setWrapS(33071).setWrapT(33071); }
  for (const j of jobs) close(doc, j.p, j.q); root.listScenes()[0].setExtras({ ...root.listScenes()[0].getExtras(), ...R });
  for (const m of root.listMaterials()) if (m.getNormalTexture() && !RELIEF.test(m.getName())) m.setNormalTexture(null);
  const pics = []; for (const t of root.listTextures()) { if (t.getName() === 'lightmap') continue; const u = t.listParents().filter(p => p.propertyType === 'Material'); if (!u.length) { t.dispose(); continue; } if (!paint(t)) { await flat(t); continue; } pics.push(t.getName() + ' ' + (await shrink(t, DETAIL.test(t.getName()) ? 512 : 256, { tol: 3.5 })).join('/')); }
  const bytes = await save(doc, `${out}/house/${id}.glb`); log(`${id}: ${old} -> ${now} triangles, off by ${(hi * 1000).toFixed(1)} mm, ${(bytes / 1024) | 0} KB; ${pics.join(', ')}`); if (process.env.ROWS) rows.sort((a, b) => b[0] - a[0]).slice(0, +process.env.ROWS).forEach(r => log('   ' + r.join(' ')));
}

// what light.js needs besides: the light in the air, and which row of the panoramas belongs to which room
export function air(play, out) { const I = JSON.parse(fs.readFileSync(`${play}/house/light/index.json`)); I.grid = Buffer.from(inflate(`${play}/house/light/grid.json`)).toString('base64'); I.parts = Object.fromEntries(Object.entries(I.parts).map(([k, p]) => [k, { R: p.R }])); fs.mkdirSync(`${out}/house/light`, { recursive: true }); fs.writeFileSync(`${out}/house/light/index.json`, JSON.stringify(I)); for (const f of ['panos.webp', 'gloss.webp']) fs.copyFileSync(`${play}/house/light/${f}`, `${out}/house/light/${f}`); }
