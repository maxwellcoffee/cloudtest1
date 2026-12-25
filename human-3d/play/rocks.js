// Granite: jointed blocks and their piles, the broken ranges all around, and one map of the ground that knows what stands on it: how high the shade of the low sun reaches at every spot,
// how much of the sky the stones take away there, and the shade of trees and bushes. Beyond the box of the live shadow map (20 m around the walker, or the house from indoors) that map is the shadow.
import * as THREE from 'three';
const { sin, cos, PI, abs, min, max, hypot, floor, sqrt, imul } = Math, mix = (a, b, t) => a + (b - a) * t, sat = x => min(1, max(0, x)), smooth = (a, b, x) => { const t = sat((x - a) / (b - a)); return t * t * (3 - 2 * t); };
const rng = s => () => { s = s + 0x6D2B79F5 | 0; let t = imul(s ^ s >>> 15, 1 | s); t = t + imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
const h3 = (x, y, z) => { let n = imul(x, 374761393) ^ imul(y, 668265263) ^ imul(z, 1274126177); n = imul(n ^ n >>> 13, 1103515245); n = imul(n ^ n >>> 15, 1597334677); return ((n ^ n >>> 16) >>> 0) / 4294967296; }, q3 = t => t * t * (3 - 2 * t);
const vn2 = (x, y, s = 0) => { const i = floor(x), j = floor(y), a = q3(x - i), b = q3(y - j); return mix(mix(h3(i, j, s), h3(i + 1, j, s), a), mix(h3(i, j + 1, s), h3(i + 1, j + 1, s), a), b); };
const vn3 = (x, y, z) => { const k = floor(z), c = q3(z - k), i = floor(x), j = floor(y), a = q3(x - i), b = q3(y - j), l = k => mix(mix(h3(i, j, k), h3(i + 1, j, k), a), mix(h3(i, j + 1, k), h3(i + 1, j + 1, k), a), b); return mix(l(k), l(k + 1), c); };

// ---- pictures made of numbers, both repeat without a seam: r, g the slope, b how open a spot is to the sky, a its tone
const picture = (N, H, open, tone, k, span) => { const d = new Uint8Array(N * N * 4), w = q => (q + N) % N, gx = new Float32Array(N * N), gy = new Float32Array(N * N); let e = 0;
  for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) { const i = y * N + x; gx[i] = H[y * N + w(x + 1)] - H[y * N + w(x - 1)]; gy[i] = H[w(y + 1) * N + x] - H[w(y - 1) * N + x]; e += gx[i] ** 2 + gy[i] ** 2; } const f = k / sqrt(e / (N * N));
  for (let i = 0; i < N * N; i++) { d[i * 4] = 255 * sat(.5 + gx[i] * f / span / 2); d[i * 4 + 1] = 255 * sat(.5 + gy[i] * f / span / 2); d[i * 4 + 2] = 255 * sat(open[i]); d[i * 4 + 3] = 255 * sat(tone[i]); }
  const t = new THREE.DataTexture(d, N, N); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; t.anisotropy = 8; t.needsUpdate = true; return t; };
const layer = (N, P, seed) => { const r = rng(seed), g = new Float32Array(P * P).map(r), o = new Float32Array(N * N), at = Array.from({ length: N }, (_, x) => { const u = x / N * P, i = floor(u); return [i % P, (i + 1) % P, q3(u - i)]; }); for (let y = 0; y < N; y++) { const [j0, j1, b] = at[y]; for (let x = 0; x < N; x++) { const [i0, i1, a] = at[x]; o[y * N + x] = mix(mix(g[j0 * P + i0], g[j0 * P + i1], a), mix(g[j1 * P + i0], g[j1 * P + i1], a), b); } } return o; };
const SPAN = 1.6;
function graniteTile(N = 512) { const L = [4, 8, 16, 32, 64, 128, 256].map((P, i) => layer(N, P, 11 + i)), K = [.30, .20, .14, .10, .075, .06, .055], s1 = layer(N, 5, 41), s2 = layer(N, 11, 42), s3 = layer(N, 23, 45), m = layer(N, 3, 43), t1 = layer(N, 6, 44), n = N * N, H = new Float32Array(n), O = new Float32Array(n), T = new Float32Array(n), r = rng(5);
  for (let i = 0; i < n; i++) { let h = 0; for (let k = 0; k < 7; k++) h += K[k] * (L[k][i] - .5);
    const f = s1[i] * .5 + s2[i] * .27 + s3[i] * .13 + L[3][i] * .10, flake = smooth(.40, .425, f) + smooth(.60, .63, f), c = abs(s1[i] * .3 + s2[i] * .5 + s3[i] * .2 - .5), line = (1 - smooth(.002, .012, c)) * smooth(.50, .66, m[i]), pit = smooth(.70, .86, L[4][i]) * smooth(.45, .6, t1[i]);   // thin scales that spall off, a few cracks, small pits
    H[i] = h + .06 * flake - .10 * line - .05 * pit; O[i] = .80 + .9 * h - .62 * line - .30 * pit; const g = r(); T[i] = .5 + .75 * (.42 * t1[i] + .25 * L[1][i] + .33 * L[3][i] - .5) + .30 * (L[6][i] - .5) + (g < .05 ? -.22 : g > .93 ? .16 : 0) - .22 * line; }
  return picture(N, H, O, T, .34, SPAN); }
// sand that has been walked on: old, soft, crossing prints, 4 m wide
function troddenTile(N = 512, W = 4) { const H = new Float32Array(N * N), T = new Float32Array(N * N).fill(1), r = rng(9), a1 = layer(N, 9, 3), a2 = layer(N, 26, 4), a3 = layer(N, 90, 6); for (let i = 0; i < N * N; i++) H[i] = .020 * a1[i] + .011 * a2[i] + .004 * a3[i];
  for (let k = 0; k < 74; k++) { const cx = r() * N, cy = r() * N, dir = (r() < .5 ? 0 : PI) + (r() - .5) * (r() < .75 ? 1.1 : 6), hl = (.125 + .02 * r()) * N / W, hw = (.043 + .008 * r()) * N / W, deep = .003 + .010 * r() ** 1.5, soft = .5 + .5 * r(), R = hl * 1.7 | 0, c = cos(dir), s = sin(dir);
    for (let y = -R; y <= R; y++) for (let x = -R; x <= R; x++) { const u = (x * c + y * s) / hl, v = (-x * s + y * c) / (hw * (1 + .22 * smooth(-.2, .6, u) - .12 * smooth(.6, -.1, abs(u + .15)))), d = hypot(v, max(0, abs(u) - .62) / .38) + .05 * (a2[((floor(cy + y) + N) % N) * N + (floor(cx + x) + N) % N] - .5); if (d > 1.7) continue; const i = ((floor(cy + y) + N) % N) * N + (floor(cx + x) + N) % N, dn = smooth(1 + soft * .5, 1 - soft, d); H[i] = mix(H[i], .010 - deep, dn * .85) + .22 * deep * Math.exp(-(((d - 1.3) / .22) ** 2)); T[i] = min(T[i], 1 - .30 * dn * deep / .013); } }
  return picture(N, H, T, a1, .16, SPAN); }

// ---- the map of the ground: r how high the shade reaches (metres above zero, as the crow flies over what lies towards the sun), g the smoothed height of what stands around, b the shade of plants, a how closely plants cover the spot
const BOX = { x: -205, z: -115, s: 420 }, FAR = -500;
export function groundMap(SUN, small) {
  const N = small ? 768 : 1024, C = BOX.s / N, d = new Uint16Array(N * N * 4), hf = THREE.DataUtils.toHalfFloat, tex = new THREE.DataTexture(d, N, N, THREE.RGBAFormat, THREE.HalfFloatType); tex.magFilter = tex.minFilter = THREE.LinearFilter; for (let i = 0; i < N * N; i++) d[i * 4] = d[i * 4 + 1] = hf(FAR); tex.needsUpdate = true;
  const uniforms = { tG: { value: tex }, uG: { value: new THREE.Vector3(BOX.x, BOX.z, 1 / BOX.s) }, uLive: { value: new THREE.Vector4(0, 0, 19, 26) } }, sh = hypot(SUN.x, SUN.z), tan = SUN.y / sh, ux = SUN.x / sh, uz = SUN.z / sh, v = new THREE.Vector3();
  const corner = (g, m, f) => { const p = g.attributes.position, I = g.index, n = I ? I.count : p.count, q = new Float32Array(p.count * 3); for (let i = 0; i < p.count; i++) { v.fromBufferAttribute(p, i).applyMatrix4(m); q[i * 3] = (v.x - BOX.x) / C - .5; q[i * 3 + 1] = v.y; q[i * 3 + 2] = (v.z - BOX.z) / C - .5; } for (let t = 0; t < n; t += 3) f(q, (I ? I.getX(t) : t) * 3, (I ? I.getX(t + 1) : t + 1) * 3, (I ? I.getX(t + 2) : t + 2) * 3); };
  const raise = H => (q, a, b, c) => { const ax = q[a], az = q[a + 2], bx = q[b], bz = q[b + 2], cx = q[c], cz = q[c + 2], D = (bx - ax) * (cz - az) - (cx - ax) * (bz - az), x0 = max(0, Math.ceil(min(ax, bx, cx))), x1 = min(N - 1, floor(max(ax, bx, cx))), z0 = max(0, Math.ceil(min(az, bz, cz))), z1 = min(N - 1, floor(max(az, bz, cz))); if (abs(D) < 1e-6) return;
    for (let z = z0; z <= z1; z++) for (let x = x0; x <= x1; x++) { const w1 = ((x - ax) * (cz - az) - (cx - ax) * (z - az)) / D, w2 = ((bx - ax) * (z - az) - (x - ax) * (bz - az)) / D; if (w1 < 0 || w2 < 0 || w1 + w2 > 1) continue; const y = q[a + 1] + w1 * (q[b + 1] - q[a + 1]) + w2 * (q[c + 1] - q[a + 1]), i = z * N + x; if (y > H[i]) H[i] = y; } };
  // stones and solids: [geometry, matrix]; plants: [geometry, matrix, ground height, step]; blocks: boxes [x0, z0, x1, z1, top] that throw a shade but take no sky (the house)
  function fill({ height, stones, solids, plants, boxes }) {
    const G = new Float32Array(N * N), H = new Float32Array(N * N), at = (x, z) => [(x - BOX.x) / C - .5, (z - BOX.z) / C - .5];
    for (let z = 0; z < N; z += 2) for (let x = 0; x < N; x += 2) { const y = height(BOX.x + (x + 1) * C, BOX.z + (z + 1) * C); G[z * N + x] = G[z * N + x + 1] = G[(z + 1) * N + x] = G[(z + 1) * N + x + 1] = y; } H.set(G);
    const up = raise(H); for (const [g, m] of stones) corner(g, m, up); const B = new Float32Array(N * N); { const R = max(2, floor(1.7 / C)), t = new Float32Array(N * N), w = 1 / (2 * R + 1); let src = H; for (let pass = 0; pass < 2; pass++) { for (let z = 0; z < N; z++) { let s = 0; for (let x = -R; x < N + R; x++) { if (x + R < N) s += src[z * N + x + R] ?? 0; if (x >= 0 && x < N) t[z * N + x] = s * w; if (x - R >= 0) s -= src[z * N + x - R]; } } for (let x = 0; x < N; x++) { let s = 0; for (let z = -R; z < N + R; z++) { if (z + R < N) s += t[(z + R) * N + x] ?? 0; if (z >= 0 && z < N) B[z * N + x] = s * w; if (z - R >= 0) s -= t[(z - R) * N + x]; } } src = B.slice(); } }
    for (const [g, m] of solids) corner(g, m, up); for (const [x0, z0, x1, z1, top] of boxes) { const a = at(x0, z0), b = at(x1, z1); for (let z = Math.round(a[1]); z <= b[1]; z++) for (let x = Math.round(a[0]); x <= b[0]; x++) H[z * N + x] = max(H[z * N + x], top); }
    // the shade slides down behind every top, one column of the map after the other, away from the sun (which stands in the east: along x)
    const S = new Float32Array(N * N).fill(FAR), k = uz / ux, drop = C * hypot(1, k) * tan, i0 = floor(k), f = k - i0; for (let x = N - 2; x >= 0; x--) for (let z = 0; z < N; z++) { const a = z + i0, b = a + 1; if (a < 0 || b >= N) continue; const p = a * N + x + 1, q = b * N + x + 1; S[z * N + x] = mix(max(H[p], S[p]), max(H[q], S[q]), f) - drop; }
    const shade = new Float32Array(N * N), near = new Float32Array(N * N), drip = (M, x, z, a) => { const i = floor(x), j = floor(z), u = x - i, w = z - j; if (i < 0 || j < 0 || i > N - 2 || j > N - 2) return; const p = j * N + i; M[p] += a * (1 - u) * (1 - w); M[p + 1] += a * u * (1 - w); M[p + N] += a * (1 - u) * w; M[p + N + 1] += a * u * w; };
    for (const [g, m, y0, step] of plants) { let n = 0; corner(g, m, (q, a, b, c) => { if (n++ % step) return; const L = [a, b, c].map(i => { const h = max(0, q[i + 1] - y0) / tan / C; return [q[i] - ux * h, q[i + 2] - uz * h]; }), A = abs((L[1][0] - L[0][0]) * (L[2][1] - L[0][1]) - (L[2][0] - L[0][0]) * (L[1][1] - L[0][1])) / 2 * step; drip(shade, (L[0][0] + L[1][0] + L[2][0]) / 3, (L[0][1] + L[1][1] + L[2][1]) / 3, A); const y = (q[a + 1] + q[b + 1] + q[c + 1]) / 3 - y0, o = abs((q[b] - q[a]) * (q[c + 2] - q[a + 2]) - (q[c] - q[a]) * (q[b + 2] - q[a + 2])) / 2 * step + .5 * step * hypot(q[b + 1] - q[a + 1], q[c + 1] - q[a + 1]) * .06 / C / C; if (y < 1.3) drip(near, (q[a] + q[b] + q[c]) / 3, (q[a + 2] + q[b + 2] + q[c + 2]) / 3, o * (1 - y / 1.3)); }); }
    for (let i = 0; i < N * N; i++) { d[i * 4] = hf(max(S[i], FAR)); d[i * 4 + 1] = hf(B[i]); d[i * 4 + 2] = hf(1 - Math.exp(-1.7 * shade[i])); d[i * 4 + 3] = hf(1 - Math.exp(-.8 * near[i])); }
    for (let i = 0; i < N; i++) for (const p of [i, (N - 1) * N + i, i * N, i * N + N - 1]) { d[p * 4] = d[p * 4 + 1] = hf(FAR); d[p * 4 + 2] = d[p * 4 + 3] = 0; } tex.needsUpdate = true;
  }
  return { uniforms, fill };
}
// p: where in the world; out: x how much of the sun, y how much of the sky is left. gSun goes into every sunlight this material sees
export const GROUND_GLSL = `uniform sampler2D tG;uniform vec3 uG;uniform vec4 uLive;   // uLive: round which point, and how far, everything that throws a shadow is in the live map
float liveNear(vec2 p){return 1.-smoothstep(uLive.z,uLive.w,distance(p,uLive.xy));}
float liveBox(vec2 p){\n#if defined(USE_SHADOWMAP) && NUM_DIR_LIGHT_SHADOWS > 0\nvec3 c=vDirectionalShadowCoord[0].xyz/vDirectionalShadowCoord[0].w;vec2 e=min(c.xy,1.-c.xy);return smoothstep(0.,.06,min(e.x,e.y))*liveNear(p);\n#else\nreturn 0.;\n#endif\n}`;
const sunny = s => { s.fragmentShader = s.fragmentShader.replace('#include <lights_pars_begin>', () => THREE.ShaderChunk.lights_pars_begin.replace('light.color = directionalLight.color;', 'light.color = directionalLight.color*gSun;')).replace('#include <common>', '#include <common>\nfloat gSun=1.,gLive=1.;')
  .replace('#include <lights_fragment_begin>', () => THREE.ShaderChunk.lights_fragment_begin.replace(/directLight\.color \*= (\( directLight\.visible && receiveShadow \) \? getShadow\( directionalShadowMap[^;]*);/, 'directLight.color *= mix(1.,$1,gLive);')); };   // the sun is the only light of its kind; outside the reach of the live map (gLive 0) only the map of the ground speaks
export const underSky = sunny;

// ---- one block: a weathered cube of granite, cut by joints into slabs that have shifted a little, its edges rounded, scales spalled off
export function boulder(seed, det) {
  const g = new THREE.IcosahedronGeometry(1, det), p = g.attributes.position, v = new THREE.Vector3(), o = new THREE.Vector3(), r = rng(seed), V = (x, y, z) => new THREE.Vector3(x, y, z).normalize(), E = .28 + .28 * r(), a = r() * PI, z = r() * 90;
  const cut = Array.from({ length: 6 }, (_, i) => ({ n: V(r() - .5, i < 4 ? (r() - .5) * .5 : .3 + r(), r() - .5), d: .74 + .22 * r(), k: .55 + .4 * r() }));
  const joint = [[V(cos(a), .10 * (r() - .5), sin(a)), (r() - .5) * .7], [V(-sin(a), .12 * (r() - .5), cos(a)), (r() < .6 ? .25 + .4 * r() : 3)], [V(.16 * (r() - .5), 1, .16 * (r() - .5)), -.30 + .30 * r()], [V(.16 * (r() - .5), 1, .16 * (r() - .5)), .22 + .38 * r()]];
  for (let i = 0; i < p.count; i++) { v.fromBufferAttribute(p, i).normalize(); const m = (abs(v.x) ** (2 / E) + abs(v.y) ** (2 / E) + abs(v.z) ** (2 / E)) ** (-E / 2); v.multiplyScalar(m * .92); o.copy(v);
    for (const c of cut) { const k = v.dot(c.n) - c.d; if (k > 0) v.addScaledVector(c.n, -k * c.k); }
    let id = 0, f = 1; joint.forEach(([n, d], k) => { const w = o.dot(n) - d + .10 * (vn3(o.x * 1.6 + z, o.y * 1.6 + k * 7, o.z * 1.6) - .5); id = id * 2 + (w > 0 ? 1 : 0); f -= (k < 2 ? .070 : .080) * Math.exp(-((w / .046) ** 2)); }); f += .13 * (h3(id, seed, 5) - .5);
    f += .20 * (vn3(o.x * 1.5 + z, o.y * 1.5, o.z * 1.5) - .5) + .085 * (vn3(o.x * 3.9 + z, o.y * 3.9, o.z * 3.9 + 5) - .5) + .035 * (vn3(o.x * 9 + z, o.y * 9, o.z * 9) - .5); v.multiplyScalar(f); p.setXYZ(i, v.x, v.y, v.z); }
  g.deleteAttribute('uv'); g.deleteAttribute('normal'); const key = new Map(), idx = [], pos = []; for (let i = 0; i < p.count; i++) { const k = `${p.getX(i).toFixed(4)},${p.getY(i).toFixed(4)},${p.getZ(i).toFixed(4)}`; if (!key.has(k)) { key.set(k, pos.length / 3); pos.push(p.getX(i), p.getY(i), p.getZ(i)); } idx.push(key.get(k)); }
  const q = new THREE.BufferGeometry(); q.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); q.setIndex(idx); q.computeVertexNormals(); q.computeBoundingSphere(); return q;
}

// ---- its skin. The grain comes from one small picture laid on from the two sides a face looks at most (so it is sharp near by and calm far off), the joints from planes through the block
const STONE = `uniform sampler2D tS;
vec4 lay(vec3 p,vec3 n,float s,inout vec3 g,float k){vec3 q=p*s,a=abs(n),dx=dFdx(q),dy=dFdy(q);ivec3 A=(a.x>a.y&&a.x>a.z)?ivec3(0,1,2):(a.y>a.z)?ivec3(1,2,0):ivec3(2,0,1),I=(a.x<a.y&&a.x<a.z)?ivec3(0,1,2):(a.y<a.z)?ivec3(1,2,0):ivec3(2,0,1),M=ivec3(3)-I-A;
 vec4 x=textureGrad(tS,vec2(q[A.y],q[A.z]),vec2(dx[A.y],dx[A.z]),vec2(dy[A.y],dy[A.z])),y=textureGrad(tS,vec2(q[M.y],q[M.z]),vec2(dx[M.y],dx[M.z]),vec2(dy[M.y],dy[M.z]));vec2 w=clamp((vec2(a[A.x],a[M.x])-.5773)/(1.-.5773),0.,1.);w=w*w+1e-4;w/=w.x+w.y;
 vec3 u=vec3(0.),z=vec3(0.);u[A.y]=x.r-.5;u[A.z]=x.g-.5;z[M.y]=y.r-.5;z[M.z]=y.g-.5;g+=(u*w.x+z*w.y)*${(2 * SPAN).toFixed(2)}*k;return x*w.x+y*w.y;}
// what runs down a wall: seen along x or along z, whichever the wall looks at
float streak(vec3 p,vec3 n,float a,float b,float o){return mix(texture2D(tS,vec2(p.x*a+o,p.y*b),2.).a,texture2D(tS,vec2(p.z*a+o+.5,p.y*b),2.).a,smoothstep(.35,.65,abs(n.x)/(abs(n.x)+abs(n.z)+1e-4)));}`;
let tile = null, walked = null; export const skins = { get stone() { return tile ??= graniteTile(); }, get trodden() { return walked ??= troddenTile(); } };
export function graniteSkin({ ground, uShade, SUN, hglsl }) {
  const m = new THREE.MeshStandardMaterial({ roughness: .93 }); m.name = 'granite'; m.customProgramCacheKey = () => 'granite';
  m.onBeforeCompile = s => { sunny(s); Object.assign(s.uniforms, ground.uniforms, { tS: { value: skins.stone }, uShade });
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vO,vW;varying vec4 vR,vNo;' + hglsl).replace('#include <fog_vertex>', `#include <fog_vertex>
      {mat4 I=mat4(1.);\n#ifdef USE_INSTANCING\nI=instanceMatrix;\n#endif
      vec3 c=vec3(length(I[0].xyz),length(I[1].xyz),length(I[2].xyz));vR.xyz=fract(sin(vec3(dot(I[3].xz,vec2(1.271,3.117)),dot(I[3].xz,vec2(2.695,1.833)),dot(I[3].xz,vec2(4.139,2.719))))*437.585);vR.w=c.y;vO=position*c+vR.xyz*31.;vNo.xyz=normalize(normal/c);vW=(I*vec4(transformed,1.)).xyz;vNo.w=vW.y-H(vW.xz);}`);
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nuniform vec3 uShade;varying vec3 vO,vW;varying vec4 vR,vNo;vec3 sG=vec3(0.);float sA=1.;').replace('#include <shadowmap_pars_fragment>', '#include <shadowmap_pars_fragment>\n' + GROUND_GLSL + STONE)
      .replace('#include <map_fragment>', `vec3 no=normalize(vNo.xyz),wn=normalize((vec4(vNormal,0.)*viewMatrix).xyz);float D=length(vViewPosition),near=1.-smoothstep(9.,22.,D);
       vec4 A=lay(vO,no,.093,sG,.8),B=lay(vO+3.7,no,.41,sG,1.),C=vec4(.5,.5,.78,.5);if(near>0.)C=lay(vO+9.1,no,2.3,sG,.75*near);
       float tone=.5*A.a+.34*B.a+.16*C.a;vec3 c=mix(vec3(.345,.250,.165),vec3(.600,.475,.330),smoothstep(.33,.66,tone));c*=.88+.24*vR.x;c=mix(c,c*vec3(1.05,.96,.86),vR.y);
       // joints: two upright families and the sheets that lie; a dark line that never gets thinner than the picture can show, and breaks off here and there
       vec3 jp=vO+.10*sin(vO.yzx*(.8+.5*vR.x)+vR.xyz*6.)+.05*sin(vO.zxy*2.3+vR.yzx*6.)+.05*(B.a-.5);float L=1.1+.42*vR.w,fw=fwidth(vO.x)+fwidth(vO.y)+fwidth(vO.z),wj=.010+.016*B.b;vec3 j=abs(fract(vec3(dot(jp,vec3(.94,.06,.30)),dot(jp,vec3(-.28,.05,.95)),dot(jp,vec3(.07,.99,-.05)))/vec3(L*1.7,L*1.3,L)+vR.zxy)-.5)*vec3(L*1.7,L*1.3,L);
       vec3 k=(1.-smoothstep(vec3(wj),vec3(wj+.02+fw),j))*(wj/(wj+.35*fw));k*=vec3(1.-abs(dot(no,vec3(.94,.06,.30))),1.-abs(dot(no,vec3(-.28,.05,.95))),1.-abs(no.y));float crack=max(max(k.x*smoothstep(.42,.56,A.b*.6+B.a*.4),k.y*smoothstep(.40,.52,A.a)),k.z*smoothstep(.36,.50,A.a*.5+A.b*.5));
       c*=1.-.72*crack;float steep=1.-abs(wn.y);
       float run=streak(vW,wn,.23,.021,vR.z);c=mix(c,vec3(.135,.095,.068),.62*smoothstep(.50,.64,run)*smoothstep(.45,.85,steep));   /* desert varnish runs down the walls */
       c=mix(c,c*vec3(.92,.77,.60),.55*smoothstep(.52,.66,B.a));float hh=min(vR.w,1.),gd=vNo.w/hh;
       c=mix(c,vec3(.72,.46,.17)*(.8+.4*B.a),max(.62*smoothstep(.62,.95,wn.y+.5*(A.a-.5)),smoothstep(.16+.25*(B.a-.3),-.04,gd)));   /* sand lies on the tops and is blown up against the foot */
       vec4 gm=texture2D(tG,(vW.xz-uG.xy)*uG.z);float in_=gLive=liveBox(vW.xz);if(in_<1.){const vec2 to=vec2(${(SUN.x / hypot(SUN.x, SUN.z)).toFixed(4)},${(SUN.z / hypot(SUN.x, SUN.z)).toFixed(4)});float o=.35+.55*min(vR.w,2.2);   /* looked up a little nearer to the sun, so a wall is not in the shade of itself */
        gSun=mix(smoothstep(-.45,.60,vW.y+o*${(SUN.y / hypot(SUN.x, SUN.z)).toFixed(4)}-texture2D(tG,(vW.xz+to*o-uG.xy)*uG.z).r),1.,in_);}gSun*=smoothstep(-.02,.16,dot(wn,vec3(${SUN.toArray().map(v => v.toFixed(4)).join()})));
       sA=(1./(1.+.42*max(0.,gm.g-vW.y)))*mix(.52,1.,smoothstep(-.1,.75,gd))*(1.-.75*crack)*clamp(.30+.9*(.5*A.b+.5*B.b),.3,1.05);diffuseColor.rgb=c*mix(.78,1.,clamp(.35+.5*A.b+.35*B.b,0.,1.));`)
      .replace('#include <normal_fragment_maps>', `{vec3 no=normalize(vNo.xyz),g=sG-no*dot(sG,no),dn=normalize(no-g)-no;   /* turned from the block to the eye along the face */
        vec3 px=dFdx(vO),py=dFdy(vO),qx=dFdx(-vViewPosition),qy=dFdy(-vViewPosition);float a=dot(px,px),b=dot(px,py),d=dot(py,py),e=max(a*d-b*b,1e-14);vec2 h=vec2(dot(dn,px),dot(dn,py));vec2 w=vec2(d*h.x-b*h.y,a*h.y-b*h.x)/e;normal=normalize(normal+w.x*qx+w.y*qy);}`)
      .replace('#include <lights_fragment_maps>', '#include <lights_fragment_maps>\niblIrradiance=mix(iblIrradiance*mix(uShade,vec3(.62),.35),dot(iblIrradiance,vec3(.30,.55,.15))*vec3(.66,.60,.53),.55)*sA*1.2;radiance*=uShade*sA;');
  };
  return m;
}

// ---- the ranges: nobody walks there, so they are worked out once: long broken ridges of the same granite, heaps of blocks as big as houses with gravel fans between them. Every corner knows if the sun reaches it.
export function ranges({ scene, views, uShade, SUN, base }) {
  const R0 = 322, R1 = 1010, NA = 896, NR = 70, SEC = 16, cx = 0, cz = 60, rad = Array.from({ length: NR + 1 }, (_, j) => R0 + (R1 - R0) * (.62 * j / NR + .38 * (j / NR) ** 2)), W = NA, H = new Float32Array(W * (NR + 1)), K = new Float32Array(W * (NR + 1)), A = new Float32Array(W * (NR + 1)), S = Array.from({ length: NA }, (_, i) => [sin(i / NA * 2 * PI), cos(i / NA * 2 * PI)]);
  const rdg = (x, y, s) => 1 - abs(2 * vn2(x, y, s) - 1);
  // blocks: the highest of the nine round about, each a loaf with its own height, cut square and leaning
  const heap = (x, z, c, s) => { const X = x / c, Z = z / c, i = floor(X), j = floor(Z); let h = 0; for (let b = -1; b <= 1; b++) for (let a = -1; a <= 1; a++) { const p = i + a, q = j + b, u = X - p - .2 - .6 * h3(p, q, s), w = Z - q - .2 - .6 * h3(p, q, s + 1), t = h3(p, q, s + 2) * PI, k = h3(p, q, s + 3), e = abs(u * cos(t) + w * sin(t)) * (1.05 + .5 * k), f = abs(w * cos(t) - u * sin(t)) * (1.5 - .4 * k), d = (e ** 4 + f ** 4) ** .25 / .78; if (d < 1) h = max(h, (.35 + .65 * k) * sqrt(1 - d ** 3)); } return h; };
  for (let j = 0; j <= NR; j++) for (let i = 0; i < NA; i++) { const r = rad[j], x = cx + S[i][0] * r, z = cz + S[i][1] * r, wx = x + 60 * (vn2(x * .006, z * .006, 1) - .5), wz = z + 60 * (vn2(x * .006, z * .006, 2) - .5);
    const near = smooth(330, 455, r) * (1 - .55 * smooth(520, 640, r)), far = smooth(520, 800, r), a = smooth(.1, 1, rdg(wx * .0040, wz * .0040, 3)) * .8 + .2 * vn2(wx * .013, wz * .013, 14), b = smooth(.05, .95, rdg(wx * .0105, wz * .0105, 4)), c = vn2(wx * .024, wz * .024, 5), gap = smooth(.22, .62, vn2(x * .0036, z * .0036, 6));
    const mass = near * (4 + 34 * gap * a * (.45 + .55 * b)) + far * (30 + 58 * a * (.6 + .4 * b)), body = mass * (.80 + .35 * c), rock = smooth(.34, .60, .55 * vn2(wx * .013, wz * .013, 7) + .45 * b + .25 * smooth(20, 70, mass) - .06) * smooth(332, 372, r);
    const s1 = 1 + smooth(500, 900, r), h = base(x, z) - .9 * (1 - smooth(R0, 338, r)) + body * smooth(328, 380, r) + rock * (10.5 * s1 * heap(wx, wz, 30 * s1, 20) + 5 * s1 * heap(x, z, 12.5 * s1, 30) + 2.6 * (vn2(x * .11, z * .11, 8) - .5)) + (1 - rock) * 1.4 * heap(x, z, 9, 40) * smooth(.45, .62, vn2(x * .03, z * .03, 9)) * smooth(332, 350, r);
    H[j * W + i] = h; K[j * W + i] = rock; }
  const row = r => { let lo = 0, hi = NR; while (hi - lo > 1) { const m = lo + hi >> 1; if (rad[m] > r) hi = m; else lo = m; } return lo + sat((r - rad[lo]) / (rad[hi] - rad[lo])); };
  const see = (x, z) => { const u = x - cx, w = z - cz, r = hypot(u, w); if (r < R0 || r >= R1) return -1e3; const j = row(r), i = (Math.atan2(u, w) / (2 * PI) + 1) % 1 * NA, a = floor(i), b = floor(j), f = i - a, g = min(1, j - b), a1 = (a + 1) % NA, c = min(NR, b + 1); return mix(mix(H[b * W + a % NA], H[b * W + a1], f), mix(H[c * W + a % NA], H[c * W + a1], f), g); };
  const sh = hypot(SUN.x, SUN.z), tan = SUN.y / sh, ux = SUN.x / sh, uz = SUN.z / sh; for (let j = 0; j <= NR; j++) for (let i = 0; i < NA; i++) { const x = cx + S[i][0] * rad[j], z = cz + S[i][1] * rad[j], y = H[j * W + i]; let l = 1; for (const t of [5, 9, 14, 21, 30, 42, 58, 80, 110, 150]) l = min(l, sat(.5 + (y + t * tan - see(x + ux * t, z + uz * t)) / (1 + t * .06))); A[j * W + i] = l; }
  const pos = new Float32Array(W * (NR + 1) * 3), all = new THREE.BufferGeometry(), ix = []; for (let j = 0; j <= NR; j++) for (let i = 0; i < NA; i++) pos.set([cx + S[i][0] * rad[j], H[j * W + i], cz + S[i][1] * rad[j]], (j * W + i) * 3); for (let j = 0; j < NR; j++) for (let i = 0; i < NA; i++) { const a = j * W + i, b = j * W + (i + 1) % NA; ix.push(a, a + W, b, b, a + W, b + W); }
  all.setAttribute('position', new THREE.BufferAttribute(pos, 3)); all.setIndex(ix); all.computeVertexNormals(); const nor = all.attributes.normal.array;
  const m = new THREE.MeshStandardMaterial({ roughness: .95 }); m.name = 'ranges'; m.customProgramCacheKey = () => 'ranges';
  m.onBeforeCompile = s => { sunny(s); Object.assign(s.uniforms, { tS: { value: skins.stone }, uShade });
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec4 mt;varying vec4 vM;varying vec3 vW;').replace('#include <fog_vertex>', '#include <fog_vertex>\nvM=mt;vW=transformed;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nuniform vec3 uShade;varying vec4 vM;varying vec3 vW;vec3 sG=vec3(0.);float sA=1.;' + STONE)
      .replace('#include <map_fragment>', `vec3 wn=normalize((vec4(vNormal,0.)*viewMatrix).xyz);vec4 A=lay(vW,wn,.0125,sG,1.),B=lay(vW+40.,wn,.049,sG,1.5);float steep=1.-smoothstep(.62,.93,wn.y),rk=clamp(vM.z*.75+.45*steep,0.,1.);
       float bed=texture2D(tS,vec2(dot(vW.xz,vec2(.0021,.0013)),vW.y*.024+.12*A.a)).a;vec3 stone=mix(vec3(.33,.215,.130),vec3(.56,.405,.27),smoothstep(.36,.64,.4*A.a+.35*B.a+.25*bed)),fan=mix(vec3(.66,.43,.17),vec3(.50,.335,.17),smoothstep(.4,.62,A.a));
       stone=mix(stone,vec3(.17,.105,.065),.5*smoothstep(.54,.68,streak(vW,wn,.021,.004,.3))*steep);diffuseColor.rgb=mix(fan*(.85+.3*B.a),stone,rk)*(.86+.28*vM.w);sG*=.35+.65*rk;
       sA=vM.y*clamp(.30+.9*(.5*A.b+.5*B.b),.35,1.05);diffuseColor.rgb*=mix(1.,clamp(.35+.5*A.b+.35*B.b,0.,1.),rk);gSun=vM.x*smoothstep(-.02,.14,dot(wn,vec3(${SUN.toArray().map(v => v.toFixed(4)).join()})));`)
      .replace('#include <normal_fragment_maps>', '{vec3 wn=normalize((vec4(vNormal,0.)*viewMatrix).xyz);normal=normalize((viewMatrix*vec4(normalize(wn-(sG-wn*dot(sG,wn))),0.)).xyz);}')
      .replace('#include <lights_fragment_maps>', '#include <lights_fragment_maps>\niblIrradiance*=uShade*sA*1.12;radiance*=uShade*sA;'); };
  const list = []; for (let q = 0; q < SEC; q++) { const n = NA / SEC, w = n + 1, P = new Float32Array(w * (NR + 1) * 3), N = new Float32Array(w * (NR + 1) * 3), T = new Uint8Array(w * (NR + 1) * 4), I = [];
    for (let j = 0; j <= NR; j++) for (let k = 0; k <= n; k++) { const i = (q * n + k) % NA, a = j * W + i, b = j * w + k, up = min(NR, j + 2) * W + i, dn = max(0, j - 2) * W + i, l = j * W + (i + NA - 3) % NA, r = j * W + (i + 3) % NA; for (let c = 0; c < 3; c++) { P[b * 3 + c] = pos[a * 3 + c]; N[b * 3 + c] = nor[a * 3 + c]; }
      const hollow = (H[up] + H[dn] + H[l] + H[r]) / 4 - H[a]; T[b * 4] = 255 * A[a]; T[b * 4 + 1] = 255 * sat(.92 - .085 * hollow); T[b * 4 + 2] = 255 * K[a]; T[b * 4 + 3] = 255 * vn2(pos[a * 3] * .02, pos[a * 3 + 2] * .02, 12); if (j < NR && k < n) I.push(b, b + w, b + 1, b + 1, b + w, b + w + 1); }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.BufferAttribute(N, 3)); g.setAttribute('mt', new THREE.BufferAttribute(T, 4, true)); g.setIndex(new THREE.BufferAttribute(new Uint16Array(I), 1)); g.computeBoundingSphere(); const o = new THREE.Mesh(g, m); o.name = 'range'; o.raycast = () => {}; o.matrixAutoUpdate = false; scene.add(o); list.push(o); }
  views.on((v, again) => { if (again) return; for (const o of list) { const b = o.geometry.boundingSphere; o.visible = !v || v.kind !== 'sun' && v.through(b.center.x, b.center.y, b.center.z, b.radius); } });
  return { list, at: see };
}
