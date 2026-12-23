// Geometry helpers: UV projections with proper seams, and the head's (u, v) lookup.
import * as THREE from 'three/webgpu';

// Weld position-only, so projections can split vertices again exactly where they need a seam.
export function weld(geo) {
  const p = geo.attributes.position, n = geo.attributes.normal, idx = geo.index;
  const map = new Map(), pos = [], nor = [], remap = new Uint32Array(p.count);
  for (let i = 0; i < p.count; i++) {
    const k = `${Math.round(p.getX(i) * 2e5)},${Math.round(p.getY(i) * 2e5)},${Math.round(p.getZ(i) * 2e5)},${Math.round(n.getX(i) * 6)},${Math.round(n.getY(i) * 6)},${Math.round(n.getZ(i) * 6)}`;
    let j = map.get(k);
    if (j === undefined) {
      j = pos.length / 3; map.set(k, j);
      pos.push(p.getX(i), p.getY(i), p.getZ(i)); nor.push(n.getX(i), n.getY(i), n.getZ(i));
    }
    remap[i] = j;
  }
  const count = idx ? idx.count : p.count, tri = new Uint32Array(count);
  for (let i = 0; i < count; i++) tri[i] = remap[idx ? idx.getX(i) : i];
  return { pos, nor, tri };
}

// project(ax, ay, az, nx, ny, nz) of the triangle returns { key, period, uv(x, y, z) }.
// Vertices are shared inside one chart and duplicated between charts and across a wrap.
export function chartUV(geo, project) {
  const { pos, nor, tri } = weld(geo);
  const P = [], N = [], UV = [], I = [], seen = new Map();
  const uv = [[0, 0], [0, 0], [0, 0]];
  for (let t = 0; t < tri.length; t += 3) {
    const a = tri[t] * 3, b = tri[t + 1] * 3, c = tri[t + 2] * 3;
    const m = [0, 1, 2].map(k => (pos[a + k] + pos[b + k] + pos[c + k]) / 3);
    const n = [0, 1, 2].map(k => (nor[a + k] + nor[b + k] + nor[c + k]) / 3);
    const chart = project(...m, ...n);
    for (let k = 0; k < 3; k++) { const v = tri[t + k] * 3; uv[k] = chart.uv(pos[v], pos[v + 1], pos[v + 2]); }
    const half = chart.period / 2, max = Math.max(uv[0][0], uv[1][0], uv[2][0]);
    for (let k = 0; k < 3; k++) {
      const v = tri[t + k]; let w = 0;
      if (chart.period && max - uv[k][0] > half) { uv[k][0] += chart.period; w = 1; }
      const key = `${v}|${chart.key}|${w}`;
      let j = seen.get(key);
      if (j === undefined) {
        j = P.length / 3; seen.set(key, j);
        P.push(pos[v * 3], pos[v * 3 + 1], pos[v * 3 + 2]); N.push(nor[v * 3], nor[v * 3 + 1], nor[v * 3 + 2]); UV.push(uv[k][0], uv[k][1]);
      }
      I.push(j);
    }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3));
  g.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(UV, 2));
  g.setIndex(I);
  return g;
}

// Box projection, in repeats per metre.
export const boxChart = scale => (x, y, z, nx, ny, nz) => {
  const ax = Math.abs(nx), ay = Math.abs(ny), az = Math.abs(nz);
  if (ay >= ax && ay >= az) return { key: ny > 0 ? 'y+' : 'y-', period: 0, uv: (x, y, z) => [x * scale, -z * scale * Math.sign(ny)] };
  if (ax >= az) return { key: nx > 0 ? 'x+' : 'x-', period: 0, uv: (x, y, z) => [-z * scale * Math.sign(nx), y * scale] };
  return { key: nz > 0 ? 'z+' : 'z-', period: 0, uv: (x, y, z) => [x * scale * Math.sign(nz), y * scale] };
};

// Cylinder around a (possibly slanted) vertical axis. `turns` whole repeats fit the circumference.
export const cylChart = (key, axis, turns, scale, back = Math.PI) => ({
  key, period: turns,
  uv: (x, y, z) => {
    const [cx, cz] = axis(y);
    const a = (Math.atan2(x - cx, z - cz) + back) / (Math.PI * 2);
    return [(a - Math.floor(a)) * turns, y * scale];
  }
});

// The head texture uses the sculpt's own warped grid. head_uv.json holds the grid lines.
export function headChart(table, eyeLevel) {
  const { origin: o, u, v } = table, n = u.length, m = v.length;
  const find = (arr, t) => { let lo = 0, hi = arr.length - 1; while (hi - lo > 1) { const k = (lo + hi) >> 1; if (arr[k] <= t) lo = k; else hi = k; } return lo + Math.min(1, Math.max(0, (t - arr[lo]) / (arr[hi] - arr[lo]))); };
  const uw = [...u, 1 + u[0]];
  return () => ({
    key: 'h', period: 1,
    uv: (X, Y, Z) => {
      const x = -X * 100 - o[0], y = Z * 100 - o[1], z = (Y - eyeLevel) * 100 - o[2];
      const a = Math.atan2(x, y) / (Math.PI * 2) + 0.5, b = Math.atan2(z, Math.hypot(x, y)) / Math.PI + 0.5;
      return [find(uw, a) / n, (find(v, b) + 1) / (m + 1)];
    }
  });
}
