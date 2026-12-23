// Hair, brows and lashes as individual ribbons, rooted on the Sculta head mesh.
import * as THREE from 'three/webgpu';

function rng(seed) { return () => { seed = (seed + 0x6D2B79F5) | 0; let t = Math.imul(seed ^ seed >>> 15, 1 | seed); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
const S = (a, b, t) => { const k = Math.min(1, Math.max(0, (t - a) / (b - a))); return k * k * (3 - 2 * k); };

// Sculpt space (cm, z up, y forward) <-> figure space (m, y up, z forward)
const CR = [0, -0.9, 3.9], RR = [7.35, 9.3, 7.6];      // the cranium ellipsoid from head.py

function sampler(geo, eye, mask) {
  const p = geo.attributes.position, n = geo.attributes.normal, I = geo.index.array, cum = [], tris = [];
  let sum = 0; const A = new THREE.Vector3(), B = new THREE.Vector3(), C = new THREE.Vector3();
  for (let t = 0; t < I.length; t += 3) {
    A.fromBufferAttribute(p, I[t]); B.fromBufferAttribute(p, I[t + 1]); C.fromBufferAttribute(p, I[t + 2]);
    const m = mask((A.x + B.x + C.x) / 3 * 100, (A.z + B.z + C.z) / 3 * 100, ((A.y + B.y + C.y) / 3 - eye) * 100);
    if (m <= 0) continue;
    sum += B.sub(A).cross(C.sub(A)).length() * m; cum.push(sum); tris.push(t);
  }
  return (r1, r2, r3) => {
    let lo = 0, hi = cum.length - 1; const v = r1 * sum;
    while (lo < hi) { const k = (lo + hi) >> 1; if (cum[k] < v) lo = k + 1; else hi = k; }
    if (r2 + r3 > 1) { r2 = 1 - r2; r3 = 1 - r3; }
    const q = [1 - r2 - r3, r2, r3], o = [0, 0, 0], d = [0, 0, 0];
    for (let k = 0; k < 3; k++) { const i = I[tris[lo] + k]; o[0] += p.getX(i) * q[k]; o[1] += p.getY(i) * q[k]; o[2] += p.getZ(i) * q[k]; d[0] += n.getX(i) * q[k]; d[1] += n.getY(i) * q[k]; d[2] += n.getZ(i) * q[k]; }
    const l = Math.hypot(...d);
    return { x: o[0] * 100, y: o[2] * 100, z: (o[1] - eye) * 100, nx: d[0] / l, ny: d[2] / l, nz: d[1] / l };
  };
}

class Ribbons {
  constructor() { this.P = []; this.N = []; this.T = []; this.I = []; }
  // pts in sculpt cm; `out` is the shading normal, w the root width (cm)
  add(pts, out, w, shade) {
    const base = this.P.length / 3, m = pts.length;
    for (let i = 0; i < m; i++) {
      const a = pts[Math.max(0, i - 1)], b = pts[Math.min(m - 1, i + 1)], o = out[i];
      const t = [b[0] - a[0], b[1] - a[1], b[2] - a[2]];
      let s = [t[1] * o[2] - t[2] * o[1], t[2] * o[0] - t[0] * o[2], t[0] * o[1] - t[1] * o[0]];
      const l = Math.hypot(...s) || 1, k = i / (m - 1), h = w * (1 - 0.75 * k * k) / 2 / l;
      for (const e of [-1, 1]) {
        // round the ribbon by leaning its edge normals sideways
        const nn = [o[0] + e * s[0] / l * 0.55, o[1] + e * s[1] / l * 0.55, o[2] + e * s[2] / l * 0.55], nl = Math.hypot(...nn);
        this.P.push((pts[i][0] + s[0] * h * e) / 100, (pts[i][2] + s[2] * h * e) / 100, (pts[i][1] + s[1] * h * e) / 100);
        this.N.push(nn[0] / nl, nn[2] / nl, nn[1] / nl); this.T.push(k, shade);
      }
      if (i) { const j = base + i * 2; this.I.push(j - 2, j - 1, j, j - 1, j + 1, j); }
    }
  }
  geometry(eye) {
    const g = new THREE.BufferGeometry();
    for (let i = 1; i < this.P.length; i += 3) this.P[i] += eye;
    g.setAttribute('position', new THREE.Float32BufferAttribute(this.P, 3));
    g.setAttribute('normal', new THREE.Float32BufferAttribute(this.N, 3));
    g.setAttribute('uv', new THREE.Float32BufferAttribute(this.T, 2));
    g.setIndex(this.I);
    return g;
  }
}

export function buildHair(head, eye, density = 1) {
  const R = rng(7), hair = new Ribbons();
  const line = x => 5.7 - 0.10 * x * x + 0.0009 * x ** 4;                       // same hairline as bake_skin.py
  const roots = sampler(head, eye, (x, y, z) => {
    const ax = Math.abs(x);
    if (z > line(ax) + 0.1 || (ax > 6.05 && z > 0.0 && y < 4.6)) return y > 1 || z > 1 ? 1 : 0.8;
    if (ax > 5.2 && y > 0.6 && y < 3.0 && z > -2.1) return 1;                   // sideburns
    if (z < -2.4 && y > -2.6) return 0;                                          // clear below the ear
    if (y < 0.6 && z > -7.0 + 0.5 * Math.sin(x * 2)) { return Math.hypot((y - 0.2) / 2.0, (z + 1.2) / 3.0) < 1 && ax > 5 ? 0 : 1; }
    return 0;
  });
  const n = Math.round(30000 * density), seg = 6, part = -2.6;
  for (let k = 0; k < n; k++) {
    const r = roots(R(), R(), R()), top = S(4.0, 8.0, r.z + 0.10 * r.y);
    const flank = S(0.30, 0.80, Math.abs(r.nx));                    // hair falls down the sides
    const low = 1 - S(0.4, 3.2, r.z);
    const cx = Math.floor(r.x * 1.4 + 0.7 * Math.sin(r.y * 1.3)), cy = Math.floor(r.y * 1.1), clump = Math.sin(cx * 12.99 + cy * 78.2) * 43758.5, cl = clump - Math.floor(clump);
    const len = (0.55 + 0.6 * S(-5, 3, r.z)) * (1 - top) + top * (4.0 + 1.2 * S(-2, 6, r.y)) * (1 - 0.45 * flank) ;
    const L = len * (0.72 + 0.36 * R()) * (0.9 + 0.2 * cl);
    // comb: away from the part, swept back, with some lift at the front
    const sideways = r.x > part ? 1 : -1, f = S(1, 6.5, r.y);
    let d = [r.nx, r.ny, r.nz];
    const comb = [sideways * (0.95 - 0.2 * f) * (1 - flank) + (cl - .5) * .4, -0.45 - 0.45 * f + (cl - .5) * .35, 0.12 + 0.55 * f - 1.2 * flank];
    const down = [r.nx * 0.12, -0.42, -1];
    const g = [0, 1, 2].map(i => comb[i] * top + down[i] * (1 - top) + (R() - 0.5) * 0.26);
    const lift0 = (0.10 + 0.42 * R()) * (0.25 + 1.5 * top + 1.0 * top * f), pts = [], out = [];
    let q = [r.x - r.nx * 0.05, r.y - r.ny * 0.05, r.z - r.nz * 0.05];
    for (let i = 0; i < seg; i++) {
      const e = [0, 1, 2].map(j => (q[j] - CR[j]) / RR[j]), el = Math.hypot(...e);
      let o = [0, 1, 2].map(j => e[j] / RR[j]); const ol = Math.hypot(...o); o = o.map(v => v / ol);
      if (i === 0 || r.z < 1.2) o = [r.nx, r.ny, r.nz];
      pts.push(q.slice()); out.push(o);
      const t = i / (seg - 1), gn = g[0] * o[0] + g[1] * o[1] + g[2] * o[2];
      // slide along the scalp, rising first and then settling
      const rise = ((1 - t) * (0.45 + 0.55 * top) - 0.35 * t * top) * (1 - 0.8 * flank) * (1 - low) + low * (1.5 - 0.9 * t);   // cropped sides stand off the skin
      d = [0, 1, 2].map(j => (g[j] - gn * o[j]) + o[j] * rise * (0.45 + lift0 * (1 - low)));
      const dl = Math.hypot(...d);
      q = q.map((v, j) => v + d[j] / dl * L / (seg - 1));
      if (r.z > 0) {                       // keep a minimum gap to the cranium
        const e2 = [0, 1, 2].map(j => (q[j] - CR[j]) / RR[j]), l2 = Math.hypot(...e2), min = 1.005 + 0.035 * lift0;
        if (l2 < min) q = q.map((v, j) => CR[j] + (v - CR[j]) * min / l2);
      }
    }
    hair.add(pts, out, 0.034 + 0.022 * R(), 0.45 + 0.35 * R() + 0.2 * cl);
  }

  // brows
  const fine = new Ribbons();
  const arch = x => 1.72 + 0.42 * Math.sin(Math.min(1, (x - 1.0) / 4.3) * 2.3);
  const brow = sampler(head, eye, (x, y, z) => {
    const a = Math.abs(x); if (y < 4 || a < 1.05 || a > 5.35) return 0;
    const half = 0.33 * (1 - 0.62 * S(2.8, 5.35, a)) * S(0.9, 1.5, a);
    return S(half, half * 0.35, Math.abs(z - arch(a)));
  });
  for (let k = 0; k < 800; k++) {
    const r = brow(R(), R(), R()), s = Math.sign(r.x), a = Math.abs(r.x), up = 1 - S(1.0, 2.6, a);
    const g = [s * (0.9 - 0.45 * up), -0.3, 0.75 * up + 0.12 - 0.5 * S(3.4, 5, a) + (R() - .5) * .35], L = 0.42 + 0.30 * R(), gl = Math.hypot(...g);
    const pts = [0, 1, 2, 3].map(i => { const t = i / 3 * L, h = 0.015 + 0.09 * Math.sin(i / 3 * 2.4); return [r.x + g[0] / gl * t + r.nx * h, r.y + g[1] / gl * t + r.ny * h, r.z + g[2] / gl * t + r.nz * h]; });
    fine.add(pts, pts.map(() => [r.nx, r.ny, r.nz]), 0.020, 0.35 + 0.3 * R());
  }
  // lashes, on the lid margins defined in head.py
  for (const s of [-1, 1]) for (const upper of [true, false]) for (let k = 0, m = upper ? 95 : 50; k < m; k++) {
    const t = -0.86 + 1.8 * (k + R()) / m, a = Math.max(0, 1 - Math.abs(t) ** 2.2), x = 3.15 + 1.52 * t;
    const z = (upper ? 0.43 * a * (1 + 0.10 * (1 - t)) : -0.40 * a * (1 + 0.12 * t)) + 0.10 * t;
    const y = 6.75 + Math.sqrt(Math.max(0.05, 1.37 ** 2 - (x - 3.15) ** 2 - z * z));
    const L = (upper ? 0.62 + 0.25 * S(-0.5, 0.8, t) : 0.32) * (0.8 + 0.4 * R()), fan = t * 0.55 + (R() - .5) * .22, v = upper ? 1 : -1;
    const pts = [0, 1, 2, 3].map(i => { const u = i / 3; return [s * (x + fan * u * L), y + u * L * (0.9 - 0.25 * u), z + v * (upper ? -0.10 * u + 0.62 * u * u : 0.42 * u) * L]; });
    fine.add(pts, pts.map(() => [0, 0.5, 0.85 * v]), 0.020, 0.1);
  }
  return { hair: hair.geometry(eye), fine: fine.geometry(eye) };
}
