// Fewer triangles for a mesh. meshoptimizer only picks among the vertices that are there, so whatever they carry (light, colour, picture, bones) survives.
import { MeshoptSimplifier as S } from 'meshoptimizer';
await S.ready;
const { min, max, sqrt, hypot } = Math;

export const extent = p => { const lo = [9e9, 9e9, 9e9], hi = [-9e9, -9e9, -9e9]; for (let i = 0; i < p.length; i++) { lo[i % 3] = min(lo[i % 3], p[i]); hi[i % 3] = max(hi[i % 3], p[i]); } return { lo, hi, size: max(1e-6, hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2]) }; };

// how many metres one unit of a picture's coordinates is
export function reach(p, u, ix) { let a = 0, b = 0; for (let i = 0; i < ix.length; i += 3) { const [A, B, C] = [ix[i], ix[i + 1], ix[i + 2]], e = k => p[B * 3 + k] - p[A * 3 + k], f = k => p[C * 3 + k] - p[A * 3 + k];
  a += hypot(e(1) * f(2) - e(2) * f(1), e(2) * f(0) - e(0) * f(2), e(0) * f(1) - e(1) * f(0)); b += Math.abs((u[B * 2] - u[A * 2]) * (u[C * 2 + 1] - u[A * 2 + 1]) - (u[C * 2] - u[A * 2]) * (u[B * 2 + 1] - u[A * 2 + 1])); } return b > 1e-9 ? sqrt(a / b) : 0; }

// p: positions (they may be stretched where detail matters), more: [[array, components, metres one unit of error is worth]], error in metres, most: stop at this many triangles
export function fewer(p, ix, more, error, { lock = null, most = 0, flags = ['ErrorAbsolute', 'Prune'] } = {}) {
  const n = p.length / 3, size = extent(p).size, st = more.reduce((a, m) => a + m[1], 0), A = new Float32Array(n * st), w = []; let at = 0;
  for (const [a, k, m] of more) { for (let i = 0; i < n; i++) for (let c = 0; c < k; c++) A[i * st + at + c] = a[i * k + c]; for (let c = 0; c < k; c++) w.push(m / size); at += k; }
  return S.simplifyWithAttributes(new Uint32Array(ix), p, 3, A, st, w, lock, Math.min(most * 3, ix.length), error, flags)[0];
}

// the loose pieces a mesh is made of: piece number per vertex, and for each piece its middle, its length and how thick it is (a wire: its diameter)
export function pieces(p, ix) {
  const n = p.length / 3, par = new Int32Array(n), at = new Map(), find = i => { while (par[i] !== i) i = par[i] = par[par[i]]; return i; };
  for (let i = 0; i < n; i++) { const k = `${Math.round(p[i * 3] * 2e4)},${Math.round(p[i * 3 + 1] * 2e4)},${Math.round(p[i * 3 + 2] * 2e4)}`; par[i] = at.get(k) ?? (at.set(k, i), i); }
  for (let i = 0; i < ix.length; i += 3) { const a = find(ix[i]), b = find(ix[i + 1]); par[b] = a; const c = find(ix[i + 2]); par[c] = find(a); }
  const id = new Int32Array(n), list = [], no = new Map(); for (let i = 0; i < n; i++) { const r = find(i); let k = no.get(r); if (k === undefined) { no.set(r, k = list.length); list.push({ lo: [9e9, 9e9, 9e9], hi: [-9e9, -9e9, -9e9], area: 0, tris: 0 }); } id[i] = k; const q = list[k]; for (let c = 0; c < 3; c++) { q.lo[c] = min(q.lo[c], p[i * 3 + c]); q.hi[c] = max(q.hi[c], p[i * 3 + c]); } }
  for (let i = 0; i < ix.length; i += 3) { const [A, B, C] = [ix[i], ix[i + 1], ix[i + 2]], e = k => p[B * 3 + k] - p[A * 3 + k], f = k => p[C * 3 + k] - p[A * 3 + k], q = list[id[A]]; q.area += hypot(e(1) * f(2) - e(2) * f(1), e(2) * f(0) - e(0) * f(2), e(0) * f(1) - e(1) * f(0)) / 2; q.tris++; }
  for (const q of list) { q.mid = q.lo.map((v, c) => (v + q.hi[c]) / 2); q.long = hypot(...q.hi.map((v, c) => v - q.lo[c])); q.thick = q.area / Math.PI / max(q.long, 1e-5); const z = q.hi.map((v, c) => v - q.lo[c]).sort((a, b) => a - b); q.disc = q.long > .12 && q.long < .75 && q.tris > 40 && z[1] > z[2] / 1.12; }   // as wide as it is long and of a size one looks at: a plate, a pan, a bowl
  return { id, list };
}
// round: no piece loses more of its outline than this share of its length, so a saucer stays round
// the same positions with thin pieces blown up around their own middle, so that an error of e there counts as much as it shows: nothing thin melts away
export function blown(p, parts, e, part = 3, most = 6, round) { const out = new Float32Array(p.length), f = parts.list.map(q => { const disc = q.disc && !(round > .05), r = disc ? .0085 : round ?? .035; return min(disc ? most * 3 : most, max(1, e * (q.thick > .2 * q.long && part < 3 ? 1.6 : part) / max(q.thick, 1e-5), e / (q.long * (q.long > .05 ? r : r * 2)))); }); for (let i = 0; i < parts.id.length; i++) { const k = parts.id[i], m = parts.list[k].mid; for (let c = 0; c < 3; c++) out[i * 3 + c] = m[c] + (p[i * 3 + c] - m[c]) * f[k]; } return out; }
