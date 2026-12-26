// Living skin. One pass on top of three's standard material, so shadows, skinning, fog, the mirrors, house/light.js and the first-person cut of game.js all keep working.
//   light spreads under the skin: red about 3.7 mm, green 1.4, blue .7. The terminator is worked out per colour from how tightly the surface curves, small relief is sharp in blue and soft in red,
//   shadow edges and creases turn red instead of grey, and thin parts (ears, fingers, nostrils) let light through from behind;
//   the shine has a broad and a tight lobe (F0 .028), pores and fine creases come from one small tile painted here, at the same size everywhere on the body.
// skin(material, { env, mesh, near, lite, outside }): outside = () => 1 under the open sky, 0 in a room; mesh = the skinned mesh (measured once: curvature, thinness, openness, texture density), near = other geometries that shade it (found by itself), lite = phones.
// Maps: roughness G; thinness B (1 thin) and occlusion R are used only where those channels really vary, else they come from the mesh.
import * as THREE from 'three';
const { min, max, abs, sqrt, floor, ceil, log2, round, exp, PI } = Math, C = THREE.ShaderChunk, clamp = (x, a, b) => min(b, max(a, x));
const phone = () => typeof matchMedia === 'function' && matchMedia('(pointer: coarse)').matches && min(screen.width, screen.height) < 600;
export const SKIN = { spread: new THREE.Vector3(3.7, 1.4, .7).multiplyScalar(1.5e-3), micro: { value: .8 }, glow: { value: 1.5 }, sheen: { value: 1 }, relief: 1.6, hands: 1.25, soft: { value: 1.5 }, grain: { value: .5 }, gloss: { value: 1.5 }, spark: { value: .8 }, room: 1.35, shade: .8 };   // shared by both people

// ---- pores and creases: rg = slope of the relief, b = how deep (.25 on average), a = slope squared (what the mip levels lose comes back as roughness)
const TILE = .029; let tile = null;
function pores(N = 256) {
  if (tile) return tile; let seed = 7; const rnd = () => (seed = seed * 16807 % 2147483647) / 2147483647, H = new Float32Array(N * N);
  const cells = (n, sx, sy, f) => { const p = new Float32Array(n * n * 3); for (let i = 0; i < p.length; i++) p[i] = rnd(); const c = N / n;   // worley, wraps around; f(first, second, id) -> height
    for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) { const a0 = x / N * 2 * PI, b0 = y / N * 2 * PI, u = ((x + 9 * Math.sin(3 * b0 + 1) + 5 * Math.sin(7 * b0 + 2 * a0) + 2.5 * Math.sin(17 * b0 - 5 * a0)) / c + n) % n, v = ((y + 9 * Math.sin(2 * a0 + 4) + 5 * Math.sin(6 * a0 - 3 * b0) + 2.5 * Math.sin(19 * a0 + 4 * b0)) / c + n) % n, iu = floor(u), iv = floor(v); let a = 9, b = 9, id = 0; for (let j = -1; j < 2; j++) for (let i = -1; i < 2; i++) { const q = ((iv + j + n) % n * n + (iu + i + n) % n) * 3, dx = (iu + i + p[q] - u) * sx, dy = (iv + j + p[q + 1] - v) * sy, d = dx * dx + dy * dy; if (d < a) { b = a; a = d; id = p[q + 2]; } else if (d < b) b = d; } H[y * N + x] += f(sqrt(a), sqrt(b), id); } };
  const dip = (x, w) => { const t = clamp(1 - x / w, 0, 1); return t * t * (3 - 2 * t); };
  cells(38, 1, 1, (a, b, id) => -.030 * dip(b - a, .30) - .040 * dip(a, .20 + .22 * id) * id + .012 * id);       // the fine net (.9 mm) with a pore in some of the meshes
  cells(17, 1, 1.35, (a, b) => -.050 * dip(b - a, .16));                                                          // wider creases, 2 mm
  cells(9, 1.3, 1, (a, b, id) => -.034 * dip(b - a, .09) + .020 * id * dip(a, .8));                               // the largest folds and a slight swelling between them
  const px = TILE * 1e3 / N, d = new Uint8Array(N * N * 4), A = (x, y) => H[((y + N) % N) * N + (x + N) % N]; let hi = -1e9, mean = 0; for (const h of H) hi = max(hi, h); for (const h of H) mean += (hi - h) / H.length;
  for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) { const sx = -(A(x + 1, y) - A(x - 1, y)) / (2 * px), sy = -(A(x, y + 1) - A(x, y - 1)) / (2 * px), o = (y * N + x) * 4; d[o] = 127.5 + 127.5 * clamp(sx, -1, 1); d[o + 1] = 127.5 + 127.5 * clamp(sy, -1, 1); d[o + 2] = 255 * min(1, .25 * (hi - A(x, y)) / mean); d[o + 3] = 255 * min(1, sx * sx + sy * sy); }
  tile = new THREE.DataTexture(d, N, N); tile.wrapS = tile.wrapT = THREE.RepeatWrapping; tile.magFilter = THREE.LinearFilter; tile.minFilter = THREE.LinearMipmapLinearFilter; tile.generateMipmaps = true; tile.anisotropy = 1; tile.needsUpdate = true; return tile;
}

// ---- measured on the mesh in its rest pose: aSkin = curvature / 160 per metre (.5 = flat), thinness (1 = 2 mm, 0 = 18 mm), openness to the light around, log2 of metres per uv unit
function measure(geo, near) {
  if (geo.attributes.aSkin) return; const P = geo.attributes.position, Nn = geo.attributes.normal, U = geo.attributes.uv, ix = geo.index, n = P.count, T = ix ? ix.count : n, id = i => ix ? ix.getX(i) : i;
  const p = new Float32Array(n * 3), q = new Float32Array(n * 3), weld = new Int32Array(n), S0 = 1 << ceil(log2(n * 2)), seen = new Int32Array(S0).fill(-1), same = (a, b) => abs(p[a] - p[b]) < 2e-5 && abs(p[a + 1] - p[b + 1]) < 2e-5 && abs(p[a + 2] - p[b + 2]) < 2e-5; for (let i = 0; i < n; i++) { const a = i * 3; p[a] = P.getX(i); p[a + 1] = P.getY(i); p[a + 2] = P.getZ(i); let h = (Math.imul(round(p[a] * 1e4), 73856093) ^ Math.imul(round(p[a + 1] * 1e4), 19349663) ^ Math.imul(round(p[a + 2] * 1e4), 83492791)) & S0 - 1; while (seen[h] >= 0 && !same(seen[h] * 3, a)) h = h + 1 & S0 - 1; if (seen[h] < 0) seen[h] = i; weld[i] = seen[h]; const o = weld[i] * 3; q[o] += Nn.getX(i); q[o + 1] += Nn.getY(i); q[o + 2] += Nn.getZ(i); }
  for (let i = 0; i < n; i++) { const o = i * 3, l = Math.hypot(q[o], q[o + 1], q[o + 2]) || 1; q[o] /= l; q[o + 1] /= l; q[o + 2] /= l; }
  const E = new Int32Array(T * 2), k = new Float32Array(n), kc = new Float32Array(n), dens = new Float32Array(n), dc = new Float32Array(n), L = [0, 0, 0];
  for (let t = 0; t < T; t += 3) { const a = id(t), b = id(t + 1), c = id(t + 2); L[0] = weld[a]; L[1] = weld[b]; L[2] = weld[c]; for (let e = 0; e < 3; e++) { E[(t + e) * 2] = L[e]; E[(t + e) * 2 + 1] = L[(e + 1) % 3]; }
    if (U) { const ax = p[b * 3] - p[a * 3], ay = p[b * 3 + 1] - p[a * 3 + 1], az = p[b * 3 + 2] - p[a * 3 + 2], bx = p[c * 3] - p[a * 3], by = p[c * 3 + 1] - p[a * 3 + 1], bz = p[c * 3 + 2] - p[a * 3 + 2], ar = Math.hypot(ay * bz - az * by, az * bx - ax * bz, ax * by - ay * bx), u = abs((U.getX(b) - U.getX(a)) * (U.getY(c) - U.getY(a)) - (U.getX(c) - U.getX(a)) * (U.getY(b) - U.getY(a))); if (ar > 1e-12 && u > 1e-12) { const v = .5 * log2(ar / u); for (const i of [a, b, c]) { dens[i] += v; dc[i]++; } } } }
  for (let e = 0; e < E.length; e += 2) { const i = E[e] * 3, j = E[e + 1] * 3, x = p[j] - p[i], y = p[j + 1] - p[i + 1], z = p[j + 2] - p[i + 2], d = x * x + y * y + z * z; if (d < 1e-12) continue; const v = clamp(((q[j] - q[i]) * x + (q[j + 1] - q[i + 1]) * y + (q[j + 2] - q[i + 2]) * z) / d, -400, 400); k[E[e]] += v; k[E[e + 1]] += v; kc[E[e]]++; kc[E[e + 1]]++; }
  for (let i = 0; i < n; i++) { k[i] /= kc[i] || 1; dens[i] = dc[i] ? dens[i] / dc[i] : -1; }
  const s = new Float32Array(n), sc = new Float32Array(n), blur = (a, times) => { while (times--) { for (let i = 0; i < n; i++) { s[i] = a[i]; sc[i] = 1; } for (let e = 0; e < E.length; e += 2) { const i = E[e], j = E[e + 1]; s[i] += a[j]; s[j] += a[i]; sc[i]++; sc[j]++; } for (let i = 0; i < n; i++) a[i] = s[i] / sc[i]; } }; blur(k, 3);
  // how open: a coarse block model of the skin and of what is near it, looked through in 16 directions
  const B = .006, lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9]; for (let i = 0; i < n * 3; i++) { lo[i % 3] = min(lo[i % 3], p[i]); hi[i % 3] = max(hi[i % 3], p[i]); } const G = lo.map((v, i) => ceil((hi[i] - v) / B) + 5), cell = (x, y, z) => { const a = floor((x - lo[0]) / B) + 2, b = floor((y - lo[1]) / B) + 2, c = floor((z - lo[2]) / B) + 2; return a < 0 || b < 0 || c < 0 || a >= G[0] || b >= G[1] || c >= G[2] ? -1 : (a * G[1] + b) * G[2] + c; };
  const vox = new Uint8Array(G[0] * G[1] * G[2]), fill = (A, I, most) => { const m = I ? I.count : A.count, X = i => A.getX(I ? I.getX(i) : i), Y = i => A.getY(I ? I.getX(i) : i), Z = i => A.getZ(I ? I.getX(i) : i); for (let t = 0; t < m; t += most < 3 ? 6 : 3) { const x = X(t), y = Y(t), z = Z(t), ax = X(t + 1) - x, ay = Y(t + 1) - y, az = Z(t + 1) - z, bx = X(t + 2) - x, by = Y(t + 2) - y, bz = Z(t + 2) - z, h = min(most, max(1, ceil(max(Math.hypot(ax, ay, az), Math.hypot(bx, by, bz)) / B))); for (let i = 0; i <= h; i++) for (let j = 0; j <= h - i; j++) { const c = cell(x + (ax * i + bx * j) / h, y + (ay * i + by * j) / h, z + (az * i + bz * j) / h); if (c >= 0) vox[c] = 1; } } };
  fill(P, ix, 8); { const eyes = near.filter(g => (g.boundingSphere ?? (g.computeBoundingSphere(), g.boundingSphere)).radius < .025); if (eyes.length) deep(geo, p, q, weld, eyes, vox, G, lo, B, cell, fill, E); }
  for (const g of near) { g.boundingBox ?? g.computeBoundingBox(); if (['x', 'y', 'z'].some((a, i) => g.boundingBox.min[a] > hi[i] + .1 || g.boundingBox.max[a] < lo[i] - .1)) continue; fill(g.attributes.position, g.index, g.index?.count > 1e5 ? 2 : 24); const s = g.boundingSphere ?? (g.computeBoundingSphere(), g.boundingSphere), c = s.center, A = g.attributes.position; if (s.radius < .025) for (let i = 0; i < A.count; i += 3) for (const f of [.2, .5, .75]) { const v = cell(c.x + (A.getX(i) - c.x) * f, c.y + (A.getY(i) - c.y) * f, c.z + (A.getZ(i) - c.z) * f); if (v >= 0) vox[v] = 1; } }   // eyeballs are solid
  const D = []; for (let i = 0; i < 16; i++) { const y = 1 - (i + .5) / 8, r = sqrt(1 - y * y), a = i * 2.399963; D.push([Math.cos(a) * r, y, Math.sin(a) * r]); } const step = [.8, 1.7, 2.6, 3.8, 5.4, 7.6, 10.5, 14.5, 20].map(v => v * B), open = new Float32Array(n);
  for (let i = 0; i < n; i++) { if (weld[i] !== i) continue; const o = i * 3, x = p[o] + q[o] * B * .9, y = p[o + 1] + q[o + 1] * B * .9, z = p[o + 2] + q[o + 2] * B * .9; let w = 0, f = 0; for (const d of D) { const c = d[0] * q[o] + d[1] * q[o + 1] + d[2] * q[o + 2]; if (c < .15) continue; w += c; let h = 1; for (let e = 0; e < 9; e++) { const r = step[e], b = cell(x + d[0] * r, y + d[1] * r, z + d[2] * r); if (b >= 0 && vox[b]) { h = .08 + .05 * e; break; } } f += c * h; } open[i] = w ? f / w : 1; }
  blur(open, 2);
  // how thin: the largest ball that fits under the skin here (only up to 18 mm matters), and only if the other side looks out into the open, not into the mouth or onto an eye
  const seen2 = new Float32Array(n).fill(-1), outside = i => { if (seen2[i] >= 0) return seen2[i]; const o = i * 3, x = p[o] + q[o] * B * .9, y = p[o + 1] + q[o + 1] * B * .9, z = p[o + 2] + q[o + 2] * B * .9; let w = 0, f = 0; for (const d of D) { const c = d[0] * q[o] + d[1] * q[o + 1] + d[2] * q[o + 2]; if (c < .15) continue; w += c; let e = 1; for (; e < 20; e += .8) { const b = cell(x + d[0] * e * B, y + d[1] * e * B, z + d[2] * e * B); if (b >= 0 && vox[b]) break; } if (e >= 20) f += c; } return seen2[i] = w ? f / w : 0; };
  const thin = new Float32Array(n); { const S = .009, W = G.map((v, i) => ceil((hi[i] - lo[i]) / S) + 1), head = new Int32Array(W[0] * W[1] * W[2]).fill(-1), next = new Int32Array(n), at = (i, a) => floor((p[i * 3 + a] - lo[a]) / S); for (let i = 0; i < n; i++) if (weld[i] === i) { const c = (at(i, 0) * W[1] + at(i, 1)) * W[2] + at(i, 2); next[i] = head[c]; head[c] = i; }
    for (let i = 0; i < n; i++) { if (weld[i] !== i || open[i] < .2) continue; const o = i * 3, X = p[o], Y = p[o + 1], Z = p[o + 2], x = q[o], y = q[o + 1], z = q[o + 2], ci = floor((X - x * S - lo[0]) / S), cj = floor((Y - y * S - lo[1]) / S), cl = floor((Z - z * S - lo[2]) / S); let best = .018, far = -1; for (let a = max(0, ci - 1); a <= min(W[0] - 1, ci + 1); a++) for (let b = max(0, cj - 1); b <= min(W[1] - 1, cj + 1); b++) for (let c = max(0, cl - 1); c <= min(W[2] - 1, cl + 1); c++) for (let j = head[(a * W[1] + b) * W[2] + c]; j >= 0; j = next[j]) { const r = j * 3; if (q[r] * x + q[r + 1] * y + q[r + 2] * z > -.35) continue; const dx = X - p[r], dy = Y - p[r + 1], dz = Z - p[r + 2], h = dx * x + dy * y + dz * z; if (h < 4e-4) continue; const t = (dx * dx + dy * dy + dz * dz) / h; if (t < best) { best = t; far = j; } } thin[i] = clamp(1 - (best - .002) / .016, 0, 1) * (far < 0 || best > .0175 ? 0 : clamp(outside(far) * 4 - 1, 0, 1)); } blur(thin, 5); }
  const out = new Uint8Array(n * 4); for (let i = 0; i < n; i++) { const w = weld[i], o = i * 4; out[o] = 255 * clamp(.5 + k[w] / 320, 0, 1); out[o + 1] = 255 * thin[w]; out[o + 2] = 255 * clamp(open[w], 0, 1); out[o + 3] = 255 * clamp((dens[i] + 5) / 10, 0, 1); } geo.setAttribute('aSkin', new THREE.BufferAttribute(out, 4, true));
}
// aDeep: 1 on the walls of the mouth, of the nostrils and behind the eyeballs, where no air from outside gets to. Seen exactly from their edge they have no depth to rely on and came through the face as single dark dots
function deep(geo, p, q, weld, eyes, vox, G, lo, B, cell, fill, E) {
  const n = weld.length, w = vox.slice(), air = new Uint8Array(w.length), at = c => vox[c]; for (const g of eyes) { const A = g.attributes.position, c = g.boundingSphere.center; for (let i = 0; i < A.count; i++) for (const f of [1, .85, .7, .5, .3, 0]) { const v = cell(c.x + (A.getX(i) - c.x) * f, c.y + (A.getY(i) - c.y) * f, c.z + (A.getZ(i) - c.z) * f); if (v >= 0) w[v] = 1; } }
  const sy = G[2], sx = G[1] * G[2], stack = new Int32Array(w.length); let top = 0; const go = c => { if (!w[c] && !air[c]) { air[c] = 1; stack[top++] = c; } }; go(0); while (top) { const c = stack[--top], z = c % sy, y = (c / sy | 0) % G[1], x = c / sx | 0; if (z) go(c - 1); if (z < sy - 1) go(c + 1); if (y) go(c - sy); if (y < G[1] - 1) go(c + sy); if (x) go(c - sx); if (x < G[0] - 1) go(c + sx); }
  const d = new Uint8Array(n), k = new Uint8Array(n); for (let i = 0; i < n; i++) { if (weld[i] !== i) continue; const o = i * 3; for (const r of [.9, 1.6, 2.4]) { const c = cell(p[o] + q[o] * B * r, p[o + 1] + q[o + 1] * B * r, p[o + 2] + q[o + 2] * B * r); if (c < 0) break; if (w[c]) continue; d[i] = air[c] ? 0 : 1; break; } }
  k.set(d); for (let e = 0; e < E.length; e += 2) { const i = E[e], j = E[e + 1]; if (!d[i]) k[j] = 0; if (!d[j]) k[i] = 0; } const out = new Uint8Array(n * 4); for (let i = 0; i < n; i++) out[i * 4] = 255 * k[weld[i]]; geo.setAttribute('aDeep', new THREE.BufferAttribute(out, 4, true));
}
// which channels of the map carry anything (exporters fill unused ones with 255 or 0), and how rough it is on the whole
function survey(tex) { const r = { v: [false, false, false], rough: 1 }, im = tex?.image; if (!im) return r; try { const c = new OffscreenCanvas(64, 64).getContext('2d', { willReadFrequently: true }); c.drawImage(im, 0, 0, 64, 64); const d = c.getImageData(0, 0, 64, 64).data; for (let k = 0; k < 3; k++) { let a = 255, b = 0, t = 0; for (let i = k; i < d.length; i += 4) { a = min(a, d[i]); b = max(b, d[i]); t += d[i]; } r.v[k] = b - a > 24; if (k === 1) r.rough = t / 4096 / 255; } } catch { /* a picture that cannot be read counts as empty */ } return r; }

const HEAD = `
varying vec4 vSkin;uniform vec3 uSpread;uniform float uGlow,uSheen,uSoft,uGrain,uGloss,uSpark,uEase,uOpen;   // uEase: how much of the relief the light from all around sees (the shine always sees all of it); uOpen: how far the shade of the hair and of neighbouring parts is lifted

vec3 skN,skH,skT,skF;float skS=1.,skB=1.,skO=1.,skR2=.3,skNV=.5,skNail=0.;   // skF: the surface that shines. It follows the pores more than the veins and folds, so the shine breaks up instead of running along them
#ifdef SKIN_MICRO
uniform sampler2D tPores;uniform float uMicro;
vec4 skTile(vec2 uv,float o,float l){vec4 t=textureLod(tPores,uv*exp2(o),max(0.,l+o));t.xy=t.xy*2.-1.;return t;}
#endif`;
const LIGHT = `
#ifdef SKIN_SMILE
#define SKW mix(.95,.88,smoothstep(.4,.75,skO))
#define SKSKY .85
#define SKWARM vec3(1.13,.985,.87)
#else
#define SKWARM vec3(1.08,1.,.92)
#define SKW mix(.55,.35,smoothstep(.4,.75,skO))
#define SKSKY .45
#endif
float skD(float a2,float nh){float d=nh*nh*(a2-1.)+1.;return RECIPROCAL_PI*a2/(d*d);}
float skLit=0.;   // how much sun a place gets
void RE_Direct_Skin(const in IncidentLight dl,const in vec3 P,const in vec3 N,const in vec3 V,const in vec3 cN,const in PhysicalMaterial m,inout ReflectedLight R){
  vec3 L=dl.direction;float nl=dot(N,L),gl=dot(skN,L);
  vec3 u=mix(vec3(nl),vec3(gl),vec3(.78,.42,.15)),t=clamp(u+skH,vec3(0.),2.*skH),d=t*t/(4.*skH)+max(u-skH,0.);
  vec3 sh=skS*(vec3(1.32,1.,.72)+vec3(-.32,0.,.28)*skS);
  vec3 E=d*sh+skT*(uGlow*skB*smoothstep(.25,-.5,gl));if(dl.color.r+dl.color.g>.2)skLit=max(skLit,smoothstep(.02,.35,d.y*sh.y));
  E+=uSheen*.10*pow(1.-skNV,3.)*clamp(gl+.35,0.,1.)*skS;
  R.directDiffuse+=dl.color*E*BRDF_Lambert(m.diffuseColor);
  nl=clamp(dot(skF,L),0.,1.)*clamp(gl*5.+.35,0.,1.);if(nl*skS<=0.)return;
  vec3 H=normalize(L+V);float nh=clamp(dot(skF,H),0.,1.),f=1.-clamp(dot(V,H),0.,1.),f2=f*f,a=m.roughness*m.roughness,b=skR2*skR2;
  float q=mix(.24,.6,skNail),s=(.028+.80*f2*f2*f)*mix(skD(a*a,nh),skD(b*b,nh),q)*V_GGX_SmithCorrelated(mix(a,b,q),nl,skNV);
  R.directSpecular+=dl.color*(nl*skS*s*(.25+.75*skO)*smoothstep(.006,.085,dot(m.diffuseColor,vec3(.3,.5,.2))));
}
void RE_IndirectSpecular_Skin(const in vec3 radiance,const in vec3 irr,const in vec3 cr,const in vec3 P,const in vec3 N,const in vec3 V,const in vec3 cN,const in PhysicalMaterial m,inout ReflectedLight R){
  vec3 E=mix(irr,dot(irr,vec3(.2126,.7152,.0722))*SKWARM,SKW);   // blue light from the sky does not make skin violet: it comes back warmed
#if defined( USE_ENVMAP ) && defined( ENVMAP_TYPE_CUBE_UV ) && !defined( SKIN_LITE )
  if(skT.r>.02)E+=getIBLIrradiance(-skN)*skT*(uGlow*.8);
#endif
  vec3 ao=skO/(1.-(1.-skO)*min(m.diffuseColor*.95,vec3(.62)));   // light that bounces inside a crease comes back redder
  vec2 ab=DFGApprox(N,V,m.roughness);float so=min(1.,skO*skO*1.15)*smoothstep(.006,.085,dot(m.diffuseColor,vec3(.3,.5,.2)));   // the dark inside a nostril or between the lips has no shine
  float s=.028*ab.x+.62*ab.y;
  vec3 G=radiance*s;G=mix(G,dot(G,vec3(.2126,.7152,.0722))*vec3(1.05,1.,.94),SKSKY);   // a blue sky reflected in warm skin must not read as violet
#if defined( USE_ENVMAP ) && defined( ENVMAP_TYPE_CUBE_UV ) && !defined( SKIN_LITE )
  { const vec3 Y=vec3(.2126,.7152,.0722);vec3 T=getIBLRadiance(V,skF,mix(.40,.22,skNail)*(.55+.9*m.roughness));float mid=dot(irr,Y)*RECIPROCAL_PI,over=max(0.,dot(T,Y)-mid*1.05)/max(mid,1e-3);
    G=mix(G,T*s,.6)+T*(uSpark*mix(.2,1.,smoothstep(.85,1.3,envMapIntensity))*(.028+.03*skNail)*min(over*1.6,5.)*smoothstep(.25,.7,skNV)*mix(1.45-m.roughness,1.6,skNail)); }   // a panorama holds less range than a real window: what is brighter than the room as a whole shines more, seen from the front, never along an outline
#endif
  R.indirectSpecular+=G*(so*uGloss);
  R.indirectDiffuse+=E*ao*m.diffuseColor*RECIPROCAL_PI*(1.-s+uSheen*.12*pow(1.-skNV,3.));
}
#undef RE_Direct
#define RE_Direct RE_Direct_Skin
#undef RE_IndirectSpecular
#define RE_IndirectSpecular RE_IndirectSpecular_Skin
`;
// the sun again, looked up from the far side of a thin part: only depth has to move, its rays are parallel
const BACK = `
#if defined( USE_SHADOWMAP ) && NUM_DIR_LIGHT_SHADOWS > 0 && !defined( SKIN_LITE )
uniform mat4 directionalShadowMatrix[ NUM_DIR_LIGHT_SHADOWS ];
float skBehind(sampler2D m,vec2 sz,float bias,vec4 c,mat4 M){vec3 q=c.xyz/c.w;q.z+=bias-.036*length(vec3(M[0].z,M[1].z,M[2].z));if(any(greaterThan(abs(q-.5),vec3(.5))))return 1.;
  vec2 p=q.xy*sz-.5,f=fract(p),o=(floor(p)+.5)/sz,e=1./sz;return mix(mix(texture2DCompare(m,o,q.z),texture2DCompare(m,o+vec2(e.x,0.),q.z),f.x),mix(texture2DCompare(m,o+vec2(0.,e.y),q.z),texture2DCompare(m,o+e,q.z),f.x),f.y);}
#endif
`;
// after the maps are read: everything the light functions need
const READY = `
skN=nonPerturbedNormal;{
#ifdef SKIN_MESH
  vec4 sk=clamp(vSkin,0.,1.);float kk=(sk.x-.5)*320.,th=sk.y;skO=mix(sk.z,1.,uOpen);   // outside a triangle's edge varyings overshoot
#else
  float kk=clamp(length(fwidth(skN))/max(length(fwidth(vViewPosition)),1e-6),0.,130.),th=0.;
#endif
#ifdef SKIN_THIN
  #ifdef SKIN_MESH
  th=texelRoughness.b*smoothstep(0.,.25,th);   // thin, and with open air behind it: not the lids over the eyes
  #else
  th=texelRoughness.b;
  #endif
#endif
#ifdef SKIN_OCC
  skO=min(skO,texelRoughness.r);
#endif
#ifdef SKIN_SMILE
  if(uShut>.01){float q=max(skLidQ(vCur),min(1.,uShut*1.3)*skLid(vRest)*.6);skO=mix(skO,.86,q);kk=mix(kk,8.,q);th*=1.-q;}   // the fold is open now: its shade goes
#endif
#ifdef SKIN_SMILE
  th*=1.-.92*skLid(vRest);   // the rims of the lids do not glow red in the sun
#endif
  skO=clamp(skO*1.12-max(skCav,0.)*.35,.05,1.);
  skH=clamp(uSpread*(max(kk,0.)+7.)*1.6,vec3(.03),vec3(.75,.45,.30));
  float mm=2.6+16.*(1.-th);skT=min(max(exp(-mm*vec3(.17,.50,1.05))-vec3(.045,0.,0.),0.),vec3(.45,.17,.065));
  vec3 vd=normalize(vViewPosition);float nv=dot(normal,vd);normal=normalize(normal+vd*max(0.,.10-nv));skNV=clamp(dot(normal,vd),.04,1.);
#ifdef USE_NORMALMAP_TANGENTSPACE
  skF=normalize(skF+vd*max(0.,.10-dot(skF,vd)));
#else
  skF=normal;
#endif
     // relief that turns away at an outline must not flash
  float r=clamp(material.roughness*uRough.x+uRough.y,.22,.95);r=sqrt(sqrt(min(1.,r*r*r*r+skVar)));material.roughness=min(1.,r*1.12);skR2=mix(max(.28,r*.75),.22,skNail);skH=mix(skH,vec3(.05),skNail);skT*=1.-skNail;
  material.diffuseColor*=1.-skCav*vec3(.55,.72,.80);material.specularColor=vec3(.028);material.specularF90=.8;
}`;
const RELIEF = `
#ifndef SKZONE
#define SKZONE 1.   // how strong the pores are at this place of the body (a person may say so, see steady_ in character.js)
#endif
  float skCav=0.,skVar=0.;
  { float l=clamp(length(mapN),.7,1.);skVar=max(0.,(1.-l)/l-.012)*.5; }
  { float sl=length(mapN.xy);mapN.xy*=mix(normalScale,sign(normalScale),smoothstep(.05,.18,sl))/(1.+1.6*max(0.,sl-.12)); }   // faint relief comes up, deep creases do not
  vec2 skB2=mapN.xy;skNail=(1.-smoothstep(.255,.30,roughnessFactor/max(roughness,.01)))*step(.02,uRough.x);
#ifdef SKIN_MICRO
  { vec2 dx=dFdx(vNormalMapUv),dy=dFdy(vNormalMapUv);float d2=max(max(dot(dx,dx),dot(dy,dy)),1e-14),lod=.5*log2(d2)+8.;
  #ifdef SKIN_MESH
    float lf=clamp(vSkin.w,0.,1.)*10.-5.+${(-Math.log2(TILE)).toFixed(3)};
  #else
    float lf=log2(max(length(dFdx(vViewPosition)),1e-9))-.5*log2(d2)+${(-Math.log2(TILE)).toFixed(3)};
  #endif
    vec4 t=vec4(0.,0.,.25,.0285);if(lod+lf<5.5){   // from afar only the roughness of it is left
  #ifdef SKIN_LITE
    t=skTile(vNormalMapUv,floor(lf+.5),lod);
  #else
    float fl=floor(lf);t=skTile(vNormalMapUv,fl,lod);vec4 t2=skTile(vNormalMapUv.yx*vec2(1.,-1.)+.37,fl+1.,lod);t=mix(t,vec4(-t2.y,t2.x,t2.zw),lf-fl);
  #endif
    }
    float am=uMicro*SKZONE*(1.-skNail)*smoothstep(.05,.45,dot(normalize(vNormal),normalize(vViewPosition))*faceDirection)*(.65+.6*smoothstep(.55,.95,roughnessFactor/max(roughness,.01)));
    mapN.xy=(mapN.xy+t.xy*am)*uEase;skCav=(t.b-.25)*am*uEase;skVar+=max(0.,t.a-dot(t.xy,t.xy))*am*am*.5;skB2=skB2*.45*mix(1.,uEase,.6)+t.xy*am*1.25; }
#endif
  skF=normalize(tbn*vec3(skB2,1.));`;
// tone mapping flattens what a photograph of skin shows within a few millimetres (veins, blotches, creases, freckles): give it back, fair skin more, because it sits where the curve is flattest. Dark spots turn towards brown, not grey
const GRAIN = `#include <map_fragment>
{ vec3 lo=textureLod(map,vMapUv,5.).rgb,q=(sampledDiffuseColor.rgb+.01)/(lo+.01);vec2 dx=dFdx(vMapUv),dy=dFdy(vMapUv);float l=.5*log2(max(max(dot(dx,dx),dot(dy,dy)),1e-14))+11.;
  float e=log2(dot(q,vec3(.4,.4,.2)));   // what is already strong (creases, nails, brows) stays as it is
  diffuseColor.rgb*=pow(clamp(q,.6,1.6),(uGrain*(.85+.75*smoothstep(.12,.38,lo.g))/(1.+e*e*60.)-vec3(.45,.1,0.)*step(q.r,1.))*(1.-smoothstep(2.5,5.,l))); }`;
// what a real smile adds to the skin: fanned lines beside the eyes, a fold under them, the line from nose to mouth. Works on the resting shape (mm), only while he smiles
const SMILE = `uniform float uSmile,uShut;varying vec3 vRest,vCur,vLidX,vLidY,vLidZ;
float skLid(vec3 p){ vec3 d=vec3(abs(p.x)-30.3,p.y-1723.,min(p.z-150.,0.)*.8);return smoothstep(21.,13.,length(d*vec3(.92,1.25,1.))); }
float skLidQ(vec3 c){ vec2 d=vec2((abs(c.x)-30.6)/17.5,(c.y-1719.6)/(c.y>1719.6?12.5:8.5));return min(1.,uShut*1.6)*smoothstep(1.,.62,length(d))*step(90.,c.z); }   // how far a point lies on the closing lid, by where it is now
float skSeam(float x){ float a=dot(vec4(1.,x,x*x,x*x*x),vec4(1713.01,-2.18,5.94,1.35))+.32*x*x*x*x,b=dot(vec4(1.,x,x*x,x*x*x),vec4(1716.09,-1.43,3.70,1.02))+.26*x*x*x*x;return mix(a,b,uSmile); }   // where the closed lids meet
float skRnd(vec2 p){ return fract(sin(dot(p,vec2(12.9898,78.233)))*43758.5453); }
float skN2(vec2 p){ vec2 i=floor(p),f=fract(p);f*=f*(3.-2.*f);return mix(mix(skRnd(i),skRnd(i+vec2(1.,0.)),f.x),mix(skRnd(i+vec2(0.,1.)),skRnd(i+vec2(1.,1.)),f.x),f.y)-.5; }
vec3 skLidN(vec3 c){ float x=(c.x<0.?-1.:1.)*(abs(c.x)-30.6),y=c.y-1719.6;float u=.40*sin(clamp(y/5.2,-1.6,1.6))-.34*smoothstep(3.5,9.5,y);return normalize(vec3(x*.034+(c.x<0.?-1.:1.)*.16,u-.05,1.)); }
float skSeg(vec2 p,vec2 a,vec2 b){ vec2 d=b-a;return length(p-a-d*clamp(dot(p-a,d)/dot(d,d),0.,1.)); }
vec2 skSmile(vec3 v,vec3 w){ if(v.z<88.)return vec2(0.);vec2 p=vec2(abs(v.x),v.y);float h=0.,c=0.;
  if(p.x>37.&&p.y>1684.&&p.y<1730.){   // three fine curved lines fan out beside the eye, each fades away at both ends
    float t=(p.x-44.)/16.;vec3 y0=vec3(1720.6,1717.0,1713.2)+t*(vec3(2.1,-.5,-2.7)+t*vec3(1.5,-.7,-2.2)),sl=(vec3(2.1,-.5,-2.7)+2.*t*vec3(1.5,-.7,-2.2))/13.,d=(vec3(p.y)-y0)/sqrt(1.+sl*sl)/(.85+.25*max(t,0.));
    vec3 e=smoothstep(vec3(-.12,-.02,-.10),vec3(.28,.34,.30),vec3(t))*smoothstep(vec3(.98,1.12,1.0),vec3(.45,.55,.42),vec3(t));float k=dot(exp(-d*d)*e,vec3(.72,1.,.85));t=(p.x-46.)/15.;y0=vec3(1723.6,1718.9,1710.2)+t*(vec3(3.4,.9,-3.6)+t*vec3(2.2,.5,-2.6));d=(vec3(p.y)-y0)/.80;e=smoothstep(vec3(.0),vec3(.35),vec3(t))*smoothstep(vec3(1.05,.95,1.1),vec3(.4,.35,.5),vec3(t));k+=.6*dot(exp(-d*d)*e,vec3(.8,.7,.9));h+=1.45*k;c+=.62*k;
    vec4 F=vec4(-.55,-.92,-1.35,-1.9),b=vec4(1709.5,1706.5,1703.8,1701.8),X=vec4(p.x-49.,p.x-46.,p.x-42.5,p.x-38.5),D=(vec4(p.y)-b-X*F*.62-X*X*.012)/sqrt(1.+F*F*.38)/.95,W=smoothstep(vec4(-1.),vec4(3.5),X)*smoothstep(vec4(15.,14.,13.,12.),vec4(5.),X);k=dot(exp(-D*D)*W,vec4(.9,1.,.8,.55));h+=.95*k;c+=.40*k; }
  float l=(p.y-1706.6-.010*(p.x-33.)*(p.x-33.))/1.5;c+=.30*exp(-l*l)*smoothstep(15.,22.,p.x)*smoothstep(50.,42.,p.x);   // under the lower lid
  p=vec2(abs(w.x),w.y);if(p.y<1696.&&p.y>1636.){ float d=min(min(min(skSeg(p,vec2(18.,1691.5),vec2(24.5,1686.5)),skSeg(p,vec2(24.5,1686.5),vec2(31.5,1679.))),min(skSeg(p,vec2(31.5,1679.),vec2(38.,1670.)),skSeg(p,vec2(38.,1670.),vec2(41.8,1661.)))),min(skSeg(p,vec2(41.8,1661.),vec2(42.3,1652.)),skSeg(p,vec2(42.3,1652.),vec2(40.2,1642.)))),
    k=smoothstep(1693.,1684.,p.y)*smoothstep(1640.,1664.,p.y);c+=k*(.42*exp(-d*d/4.)+.22*exp(-d*d/26.)); }   // from the nose round the corner of the mouth
  return vec2(h+c*.6,h*.9+c); }
`, CREASE = `
#ifdef SKIN_SMILE
if(uShut>.01){ float q=skLidQ(vCur);if(q>0.){ vec3 n=skLidN(vCur);n=normalize((viewMatrix*vec4(vLidX*n.x+vLidY*n.y+vLidZ*n.z,0.)).xyz);normal=normalize(mix(normal,n,q));skF=normalize(mix(skF,n,q));nonPerturbedNormal=normalize(mix(nonPerturbedNormal,n,q));skCav*=1.-q;skVar*=1.-q; } }
if(uSmile>.02){ vec2 q=skSmile(vRest,vCur);float sz=smoothstep(1.05,.35,max(length(dFdx(vRest)),length(dFdy(vRest)))),h=-.00085*uSmile*sz*q.x;q.y*=.5+.5*sz;vec3 px=dFdx(-vViewPosition),py=dFdy(-vViewPosition),r1=cross(py,normal),r2=cross(normal,px);float dt=dot(px,r1)*faceDirection;vec3 g=sign(dt)*(dFdx(h)*r1+dFdy(h)*r2);normal=normalize(abs(dt)*normal-g);diffuseColor.rgb*=1.-min(1.,uSmile*q.y)*vec3(.27,.37,.38); }
#endif`;
const put = (s, a, b) => { if (!s.includes(a)) console.warn('skin.js: not found', a.slice(0, 60)); return s.replace(a, () => b); };
function living(s) {   // game.js keeps this text as part of the program's key: everything that differs between people is a define or a uniform
  const m = this, d = m.userData.skin; Object.assign(s.uniforms, d); let v = s.vertexShader, f = s.fragmentShader;
  v = put(v, '#include <common>', '#include <common>\nattribute vec4 aSkin;varying vec4 vSkin;' + (d.deep.value ? 'attribute vec4 aDeep;varying float vDeep;' : '')); v = put(v, '#include <uv_vertex>', '#include <uv_vertex>\nvSkin=aSkin;' + (d.deep.value ? 'vDeep=aDeep.x;' : ''));
  if (m.defines.SKIN_SMILE) { v = put(v, '#include <common>', '#include <common>\nvarying vec3 vRest,vCur,vLidX,vLidY,vLidZ;'); v = put(v, '#include <uv_vertex>', '#include <uv_vertex>\nvRest=position*1e3;'); v = put(v, '#include <skinning_vertex>', 'vCur=transformed*1e3;\n#include <skinning_vertex>'); v = put(v, '#include <common>', '#include <common>\nuniform float uSmile,uShut;'); v = put(v, '#include <skinnormal_vertex>', `#include <skinnormal_vertex>
#ifdef USE_SKINNING
mat3 skW=mat3(modelMatrix)*mat3(skinMatrix);vLidX=skW[0];vLidY=skW[1];vLidZ=skW[2];   // the unfolded lid catches the light as the face does, not the open sky
#endif`); f = put(f, '#include <common>', '#include <common>\n' + SMILE); }
  f = put(f, '#include <common>', '#include <common>\nuniform vec2 uRough;' + HEAD); f = put(f, '#include <lights_physical_pars_fragment>', '#include <lights_physical_pars_fragment>' + LIGHT); f = put(f, '#include <shadowmap_pars_fragment>', '#include <shadowmap_pars_fragment>' + BACK);
  if (m.map) f = put(f, '#include <map_fragment>', GRAIN + (m.defines.SKIN_SMILE ? `
if(uShut>.01){ float r=min(1.,uShut*1.3)*skLid(vRest),q=max(skLidQ(vCur),r*.8),l=dot(diffuseColor.rgb,vec3(.3,.55,.15)),e=max(max(smoothstep(.02,.09,l),smoothstep(36.,40.,abs(vRest.x))),smoothstep(.8,.97,uShut));
  float fine=1.+.16*skN2(vCur.xy*vec2(1.1,1.5))+.13*skN2(vCur.xy*3.3+7.)+.10*skN2(vCur.xy*.35);diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.435,.212,.153)*fine,q*.92*e);
  float x=(abs(vCur.x)-30.6)/16.,s=skSeam(x),y=vCur.y-mix(1728.2-3.6*x*x,s+7.2-3.2*x*x,smoothstep(.15,1.,uShut));diffuseColor.rgb*=1.-smoothstep(.1,.6,uShut)*step(90.,vCur.z)*smoothstep(1.08,.55,abs(x))*(exp(-y*y/.75)*vec3(.15,.19,.21)+exp(-y*y/9.)*vec3(.05,.07,.08));
  y=(vCur.y-s)/.34;diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.040,.019,.013),.86*smoothstep(.86,1.,uShut)*step(90.,vCur.z)*smoothstep(-1.,-.72,x)*smoothstep(1.,.80,x)*exp(-y*y)); }   // no picture stretched over it, no step at its border; the line of the lashes stays` : ''));
  f = put(f, '#include <normal_fragment_maps>', m.normalMap ? put(C.normal_fragment_maps, 'mapN.xy *= normalScale;', RELIEF) + CREASE : 'float skCav=0.,skVar=0.;'); f = put(f, '#include <lights_physical_fragment>', '#include <lights_physical_fragment>' + READY);
  // the shadow stays apart from the colour of the sun, so that its edge can be soft in red
  let b = C.lights_fragment_begin; b = b.replace(/directLight\.color \*= (\( directLight\.visible && receiveShadow \) \? getShadow\( directionalShadowMap[^;]*;)/, (_, a) => `skS = ${a}
#ifndef SKIN_LITE
    skB = skT.r > .02 && receiveShadow && dot( skN, directLight.direction ) < .25 ? skBehind( directionalShadowMap[ i ], directionalLightShadow.shadowMapSize, directionalLightShadow.shadowBias, vDirectionalShadowCoord[ i ], directionalShadowMatrix[ i ] ) : skS;
#else
    skB = 0.;
#endif`).replace('getDirectionalLightInfo( directionalLight, directLight );', 'getDirectionalLightInfo( directionalLight, directLight ); skS = skB = 1.;'); f = put(f, '#include <lights_fragment_begin>', b);
  if (m.defines.SKIN_SMILE) f = put(f, '#include <lights_fragment_maps>', 'vec3 skUp=(viewMatrix*vec4(0.,1.,0.,0.)).xyz;\n#include <lights_fragment_maps>');   // his cheeks: sky above and bright ground below must not draw a dark patch where the surface tips over
  f = f.replace('#include <lights_fragment_maps>', () => C.lights_fragment_maps.replace('iblIrradiance += getIBLIrradiance( geometryNormal );', 'iblIrradiance += getIBLIrradiance( normalize( skN + ( geometryNormal - skN ) * uSoft + geometryViewDir * ( 1.25 * ( 1. - skO ) )' + (m.defines.SKIN_SMILE ? ' - skUp * ( .38 * dot( skN, skUp ) )' : '') + ' ) );'));   // light from all around arrives through a blurred surface; inside a hollow it comes in from where we look in
  f = put(f, '#include <normal_fragment_begin>', '#include <normal_fragment_begin>\n{ vec3 v=normalize(vViewPosition);float a=dot(normal,v);if(faceDirection<0.&&a<.45){normal=-normal;a=-a;}if(a<.03)normal=normalize(normal+v*(.03-a));nonPerturbedNormal=normal; }');   // right at an outline a sliver of the far side shows for a pixel: turned round it would look away from the light and stand as a dark dot along the nose
  if (d.deep.value) f = put(f, '#include <clearcoat_normal_fragment_begin>', '{ vec3 e=cross(dFdx(vViewPosition),dFdy(vViewPosition));if(vDeep>.4&&abs(dot(e,vViewPosition))<mix(.34,.10,smoothstep(.15,.5,uGrin))*length(e)*length(vViewPosition))discard; }\n#include <clearcoat_normal_fragment_begin>');
  if (d.deep.value) f = put(f, '#include <common>', '#include <common>\nuniform float uGrin;varying float vDeep;');
  // at an outline the middle of a pixel can lie outside the triangle: read there, light, shadow and picture belong to nothing and left a dotted line along nose and cheek
  for (const n of ['normal_pars', 'shadowmap_pars', 'uv_pars']) { v = v.replace(`#include <${n}_vertex>`, () => C[n + '_vertex']); f = f.replace(`#include <${n}_fragment>`, () => C[n + '_fragment']); }
  const mid = /\b(centroid )?varying (vec[234]|float) (vNormal|vViewPosition|vSkin|vDeep|vRest|vDirectionalShadowCoord|v\w*Uv)\b/g, inmid = (_, c, t, n) => `centroid varying ${t} ${n}`; v = v.replace(mid, inmid); f = f.replace(mid, inmid);
  s.vertexShader = v; s.fragmentShader = f;
}

// everything of the same person that keeps light off the skin
function around(mesh) { const L = []; let r = mesh; while (r.parent && !r.parent.isScene) r = r.parent; r.traverse(o => { if (o !== mesh && o.isSkinnedMesh && /skin|suit|hair|long|cami|eye/.test(o.name + (o.material.name ?? '')) && !/lash|brow|beard|shoe/.test(o.name)) L.push(o.geometry); }); return L; }

const keep = (m, k, value) => Object.defineProperty(m.userData, k, { value, enumerable: false, configurable: true });   // material.clone() turns userData into text
export function skin(m, { env = null, mesh = null, near = null, lite = phone(), outside = null, lines = true } = {}) {
  const grin = mesh?.morphTargetDictionary?.smile, lidc = mesh?.morphTargetDictionary?.shut; if (grin !== undefined && lines) m.defines = { ...m.defines, SKIN_SMILE: 1 };   // the lines of a smile are placed for his face
  if (mesh && outside) mesh.onBeforeRender = () => { if (grin !== undefined) m.userData.skin.uGrin.value = m.userData.skin.uSmile.value = min(1, mesh.morphTargetInfluences[grin] + .8 * (mesh.morphTargetInfluences[mesh.morphTargetDictionary.smileclosed] ?? 0)); if (lidc !== undefined) m.userData.skin.uShut.value = mesh.morphTargetInfluences[lidc]; m.envMapIntensity = SKIN.room * (m.userData.tune?.room ?? 1) + (SKIN.shade * (m.userData.tune?.shade ?? 1) - SKIN.room * (m.userData.tune?.room ?? 1)) * outside(); };   // under the open sky the sun must lead: there the light from all around is held back, so that the shaded side of a face stays shaded
  if (env) m.envMap = env; const map = survey(m.roughnessMap), has = map.v, g = mesh?.geometry; if (g?.attributes.normal) measure(g, near ?? around(mesh));
  if (has[0]) m.aoMap = null;   // the same picture: read once
  m.metalness = 0; m.roughness = 1; { const k = /hand/.test(m.name) ? SKIN.hands : SKIN.relief; m.normalScale.set(k, -k); } m.defines = { ...m.defines, SKIN: 1 }; const D = m.defines; if (g?.attributes.aSkin) D.SKIN_MESH = 1; if (has[2]) D.SKIN_THIN = 1; if (has[0]) D.SKIN_OCC = 1; if (lite) D.SKIN_LITE = 1; if (m.normalMap) D.SKIN_MICRO = 1;
  keep(m, 'skin', { deep: { value: !!g?.attributes.aDeep }, uGrin: { value: 0 }, uSmile: { value: 0 }, uShut: { value: 0 }, uSpread: { value: SKIN.spread }, uMicro: SKIN.micro, uGlow: SKIN.glow, uSheen: SKIN.sheen, uSoft: SKIN.soft, uGrain: SKIN.grain, uGloss: SKIN.gloss, uSpark: SKIN.spark, uEase: { value: 1 }, uOpen: { value: 0 }, tPores: { value: m.normalMap ? pores() : null }, uRough: { value: m.roughnessMap ? new THREE.Vector2(map.rough > .78 ? .60 : 1, 0) : new THREE.Vector2(0, .46) } });
  m.onBeforeCompile = living; m.customProgramCacheKey = () => 'skin'; m.needsUpdate = true; return m;
}

// ---- eyes: the iris is a bowl behind the clear cornea, so it lights up on the side away from the sun; the lids shade the ball and the corners redden
function seeing(s) {
  Object.assign(s.uniforms, this.userData.eye); let v = s.vertexShader, f = s.fragmentShader;
  v = put(v, '#include <common>', '#include <common>\nuniform vec3 uBall;varying vec3 vBall,vAxis;'); v = put(v, '#include <skinnormal_vertex>', `#include <skinnormal_vertex>
vBall=(position-uBall)*1e3;vAxis=vec3(0.,0.,1.);
#ifdef USE_SKINNING
vAxis=(skinMatrix*vec4(vAxis,0.)).xyz;
#endif
vAxis=normalMatrix*vAxis;`);
  f = put(f, '#include <common>', '#include <common>\nvarying vec3 vBall,vAxis;uniform float uNarrow;');
  f = put(f, '#include <map_fragment>', `#include <map_fragment>
#ifdef EYE_CLEAR
{ float c=smoothstep(6.5,13.,abs(vBall.x)),l=smoothstep(-2.5,5.5,vBall.y)*.55+c*.24;diffuseColor.rgb*=mix(vec3(1.),vec3(1.,.84,.79),c)*(1.-l*vec3(.86,.96,1.))*(1.-uNarrow); }
#else
{ float c=smoothstep(6.5,13.,abs(vBall.x)),l=min(smoothstep(-.8,4.6,vBall.y)*.70+c*.34,.92);diffuseColor.rgb*=mix(vec3(.80,.752,.700),vec3(.56,.44,.385),c)*(1.-l*vec3(.86,.94,.97))*(1.-uNarrow); }   // half closed in a smile, the lids and lashes shade what is left
#endif`);
  f = put(f, '#include <normal_fragment_maps>', `#include <normal_fragment_maps>
vec3 ax=normalize(vAxis);float iris=dot(normal,ax);normal=normalize(mix(normal,2.*iris*ax-normal,.8*smoothstep(.90,.93,iris)));float iO=iris;iris=smoothstep(.90,.93,iris);
#ifndef EYE_CLEAR
diffuseColor.rgb*=mix(vec3(1.),vec3(.90,.97,1.17),iris)*(1.-.40*smoothstep(.885,.915,iO)*smoothstep(.945,.915,iO));
#endif
`);
  f = put(f, '#include <lights_physical_fragment>', '#include <lights_physical_fragment>\nmaterial.specularColor*=1.-iris;material.specularF90*=1.-iris;');
  f = put(f, '#include <lights_fragment_end>', '#include <lights_fragment_end>\nreflectedLight.indirectDiffuse=mix(reflectedLight.indirectDiffuse,diffuseColor.rgb*(dot(reflectedLight.indirectDiffuse,vec3(.2126,.7152,.0722))/max(dot(diffuseColor.rgb,vec3(.2126,.7152,.0722)),1e-4)),.50);   // a deep blue sky does not dye the eyes\n#if !defined( EYE_CLEAR ) && defined( USE_CLEARCOAT )\nclearcoatSpecularIndirect=mix(clearcoatSpecularIndirect,vec3(dot(clearcoatSpecularIndirect,vec3(.2126,.7152,.0722))),.7)*(1.-.80*smoothstep(-1.,4.,vBall.y));   // lid and brow hide the zenith from the cornea\n#endif');
  s.vertexShader = v; s.fragmentShader = f;
}
// clear: lighter whites, less shade from the lids; narrow: () => 0..1, how far a smile closes the eye
export function eye(m, { mesh, narrow = null, clear = false } = {}) { const g = mesh?.geometry; if (!g) return m; if (clear) m.defines = { ...m.defines, EYE_CLEAR: 1 }; g.computeBoundingBox(); const b = g.boundingBox, c = new THREE.Vector3((b.min.x + b.max.x) / 2, (b.min.y + b.max.y) / 2, b.max.z - .012); keep(m, 'eye', { uBall: { value: c }, uNarrow: { value: 0 } }); if (narrow) mesh.onBeforeRender = () => { m.userData.eye.uNarrow.value = narrow(); }; m.onBeforeCompile = seeing; m.customProgramCacheKey = () => 'eye'; m.needsUpdate = true; return m; }
