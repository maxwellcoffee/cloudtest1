// The wind: one field for the whole desert. It blows steadily along WIND, gusts cross the ground as fronts, and a little turbulence rides on them.
// windAt() below and windAt() in WIND_GLSL are the same function: the plants, the sand, the cloth and the chime all lean into the same gust at the same moment.
// applyWind() bends a material's vertices with it and gives the meshes depth materials that bend the same way, so a shadow never leaves its plant.
import * as THREE from 'three';
import { LITE, wear } from './plain.js';
const { sin, min, max, sqrt } = Math, F = v => { const s = String(+v.toFixed(5)); return v < 0 ? `(${s})` : /[.e]/.test(s) ? s : s + '.'; };
export const WIND = new THREE.Vector3(.93, 0, -.36).normalize();
const DX = WIND.x, DZ = WIND.z, GO = 5.5;   // m/s at which the gusts travel
export const wind = { t: 0, strength: 1 };   // strength 0 is a dead calm
const uWind = { value: new THREE.Vector4(0, 1, 0, 0) };
export const windUniforms = { uWind };
export function tickWind(t) { wind.t = t; uWind.value.set(t, wind.strength, 0, 0); }

// velocity of the air (m/s, near the ground) in out.x, out.z; out.g is how strong the gust is, 0 lull .. 1 full
export function windAt(x, z, t = wind.t, out = {}) {
  const s = x * DX + z * DZ, c = z * DX - x * DZ, a = s - GO * t;
  let g = min(1, max(0, .46 + .22 * sin(a * .037 + .8 * sin(c * .021 + t * .031)) + .22 * sin(a * .1 + 1.3 * sin(c * .047 - t * .05) + 1.7) + .10 * sin(a * .23 + .9 * sin(c * .13 + t * .11) + 4.1))); g = g * g * (3 - 2 * g);
  const p = sin(a * .9 + c * .7 + t * 1.3), q = sin(c * 1.1 - a * .5 - t * 1.7), k = (.35 + 2.6 * g) * wind.strength, f = k * (1 + .08 * q), r = k * (.10 * p + .08 * q);
  out.x = DX * f - DZ * r; out.z = DZ * f + DX * r; out.g = g * wind.strength; return out;
}
export const WIND_GLSL = `
#ifndef WIND_FIELD
#define WIND_FIELD
uniform vec4 uWind;
vec3 windAt(vec2 p){float t=uWind.x,s=p.x*${F(DX)}+p.y*${F(DZ)},c=p.y*${F(DX)}-p.x*${F(DZ)},a=s-${F(GO)}*t;
 float g=clamp(.46+.22*sin(a*.037+.8*sin(c*.021+t*.031))+.22*sin(a*.1+1.3*sin(c*.047-t*.05)+1.7)+.10*sin(a*.23+.9*sin(c*.13+t*.11)+4.1),0.,1.);g=g*g*(3.-2.*g);
 float e=sin(a*.9+c*.7+t*1.3),q=sin(c*1.1-a*.5-t*1.7),k=(.35+2.6*g)*uWind.y,f=k*(1.+.08*q),r=k*(.10*e+.08*q);
 return vec3(${F(DX)}*f-${F(DZ)}*r,${F(DZ)}*f+${F(DX)}*r,g*uWind.y);}
#endif
`;

// aWind, four small numbers per vertex: x how freely this point of the leaf flutters, y how much it goes with its twig or rosette, z the leaf's own phase, w the twig's phase.
// No aWind: only the body bends. Everything is worked out in world metres and then brought back into the mesh, whatever its scale or turn.
// No step functions of a computed number in here: the picture and the shadow are two programs and must come to the same answer.
const LIGHT = far => `
attribute vec4 aWind;uniform vec4 uPlant;uniform vec3 uRate,uRoot;uniform vec4 uWind;
vec3 windMove(vec3 p,vec3 n){
#ifdef USE_INSTANCING
 mat4 M=modelMatrix*instanceMatrix;float S=length(instanceMatrix[1].xyz);
#else
 mat4 M=modelMatrix;float S=1.;
#endif
 mat3 R=mat3(M);vec2 o=(M*vec4(uRoot,1.)).xz;float T=uWind.x,s=o.x*${F(DX)}+o.y*${F(DZ)}-${F(GO)}*T,g=clamp(.46+.24*sin(s*.037+o.y*.02)+.28*sin(s*.1+o.x*.06+1.7),0.,1.)*uWind.y,ph=o.x*1.7+o.y*2.3,h=max((R*(p-uRoot)).y,0.),k=(.35*uWind.y+2.4*g)*uPlant.x*h*h/S*(1.+.24*sin(T*uRate.x+ph));vec3 d=vec3(${F(DX)}*k,0.,${F(DZ)}*k);
 ${far ? '' : 'float q=aWind.y*uPlant.y*S*g,a=aWind.w*6.2832+ph;d+=q*vec3(sin(T*uRate.y+a),.4*sin(T*uRate.y*1.37+a),sin(T*uRate.y*.83+a*2.3));d+=normalize(R*n)*(sin(T*uRate.z+aWind.z*6.2832+ph)*aWind.x*uPlant.z*g*S);'}
 return ((d*uPlant.w)*R)/vec3(dot(R[0],R[0]),dot(R[1],R[1]),dot(R[2],R[2]));}
`;   // the light road: the same gusts with a third of the arithmetic
const MOVE = `
attribute vec4 aWind;uniform vec4 uPlant;uniform vec3 uRate,uRoot;${WIND_GLSL}
vec3 windMove(vec3 p,vec3 n){
#ifdef USE_INSTANCING
 mat4 M=modelMatrix*instanceMatrix;float S=length(instanceMatrix[1].xyz);
#else
 mat4 M=modelMatrix;float S=1.;
#endif
 mat3 R=mat3(M);vec2 o=(M*vec4(uRoot,1.)).xz;vec3 w=windAt(o);float T=uWind.x,ph=o.x*1.7+o.y*2.3,h=max((R*(p-uRoot)).y,0.),g=.10*uWind.y+w.z;
 vec2 b=w.xy*uPlant.x*h*h/S*(1.+.20*sin(T*uRate.x+ph)+.08*sin(T*uRate.x*2.3+ph*1.9));
#ifdef WIND_FAR
 vec3 d=vec3(b.x,0.,b.y);
#else
 float a=aWind.w*6.2832+ph,q=aWind.y*uPlant.y*S;vec3 d=vec3(b.x,-.6*dot(b,b)/max(h,.05),b.y)+q*(vec3(sin(T*uRate.y+a),.45*sin(T*uRate.y*1.37+a*1.7),sin(T*uRate.y*.83+a*2.3))*g+.45*vec3(w.x,0.,w.y));
 float l=aWind.z*6.2832,k=uRate.z*(.75+.5*sin(l*3.)*sin(l*3.));d+=normalize(R*n)*(sin(T*k+l+ph)+.4*sin(T*k*1.73+l*3.1))*aWind.x*uPlant.z*g*S;
#endif
 return ((d*uPlant.w)*R)/vec3(dot(R[0],R[0]),dot(R[1],R[1]),dot(R[2],R[2]));}
`;
const patch = (m, u, far) => { if (LITE && m.isMeshStandardMaterial) return wear(m, {}, { ...u, ...windUniforms }, far ? 'far wind' : 'wind', { VP: LIGHT(far), VT: 'transformed+=windMove(transformed,normal);' }); const old = m.onBeforeCompile, key = m.customProgramCacheKey() + (far ? '|wind far' : '|wind'); m.customProgramCacheKey = () => key;
  m.onBeforeCompile = (s, r) => { old.call(m, s, r); Object.assign(s.uniforms, u, windUniforms); s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>' + (LITE ? LIGHT(far) : (far ? '\n#define WIND_FAR' : '') + MOVE)).replace('#include <begin_vertex>', '#include <begin_vertex>\ntransformed+=windMove(transformed,normal);'); }; m.needsUpdate = true; return m; };

// applyWind(material, { mesh, bend, part, leaf, rate, root, open }) -> handle
//   mesh    the mesh that wears the material, instanced or not (see windShadow for more of them)
//   bend    metres at 1 m height for 1 m/s of wind, growing with the height squared; part, leaf: metres of swing of a twig or rosette and of a leaf tip in a full gust
//   rate    [body, twig, leaf] in radians per second; root: where the plant leaves the ground, in the mesh's own space (0, 0, 0 for instances)
//   far     true for the light version of a plant that is only seen from a distance: the body bends, twigs and leaves, smaller than a pixel there, are left out
//   open    0..1, for plants indoors: how much of the wind reaches them. open can be set at any time
export function applyWind(material, { mesh, bend = 0, part = 0, leaf = 0, rate = [1.4, 2.4, 9], root = [0, 0, 0], open = 1, far = false } = {}) {
  const u = { uPlant: { value: new THREE.Vector4(bend, part, leaf, open) }, uRate: { value: new THREE.Vector3(...rate) }, uRoot: { value: new THREE.Vector3(...root) } }; patch(material, u, far);
  const own = m => { m.map = material.map; m.alphaMap = material.alphaMap; m.alphaTest = material.alphaTest; return patch(m, u, far); }, depth = own(new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking }));
  winds.set(material, depth); if (mesh) windShadow(mesh); return { set open(k) { u.uPlant.value.w = k; } };
}
const winds = new WeakMap(); export function windShadow(mesh) { const depth = winds.get(mesh.material); if (depth) mesh.customDepthMaterial = depth; return mesh; }   // for every mesh that wears a material with wind in it

// Plants that were modelled elsewhere. roots: [[x, y, z, reach], ...] in the mesh's own space, where each plant leaves its pot. Every piece that hangs together is one leaf with its own phase.
// With 'pick' ([least, most] triangles of a leaf) only such pieces are taken, into a new mesh that shares its buffers: only the leaves pay for the wind. Returns the mesh for applyWind, or null.
export function leafWeights(mesh, roots, pick) {
  const g = mesh.geometry, p = g.attributes.position, I = g.index, n = p.count, near = new Float32Array(n).fill(9), up = new Uint32Array(n).map((_, i) => i), find = i => { while (up[i] !== i) i = up[i] = up[up[i]]; return i; }, at = new Map(), tris = new Map(), out = new Set();
  for (let i = 0; i < n; i++) { const x = p.getX(i), y = p.getY(i), z = p.getZ(i); for (const r of roots) if (y > r[1] - .05 * r[3]) near[i] = min(near[i], sqrt((x - r[0]) ** 2 + (y - r[1]) ** 2 + (z - r[2]) ** 2) / r[3]); if (near[i] > 1) continue; const k = `${x.toFixed(4)},${y.toFixed(4)},${z.toFixed(4)}`, j = at.get(k); if (j === undefined) at.set(k, i); else up[find(i)] = find(j); }   // corners split for their normals belong together
  for (let i = 0; i < I.count; i += 3) { const a = I.getX(i); for (let k = 1; k < 3; k++) up[find(I.getX(i + k))] = find(a); } for (let i = 0; i < I.count; i += 3) { const a = find(I.getX(i)); tris.set(a, (tris.get(a) ?? 0) + 1); for (let k = 0; k < 3; k++) if (near[I.getX(i + k)] > 1) out.add(a); }
  const A = new Uint8Array(n * 4); let k = 0; const id = new Map(); for (let i = 0; i < n; i++) { if (near[i] > 1) continue; const a = find(i); if (!id.has(a)) id.set(a, k++ * 97 % 256); A[i * 4] = 255 * max(0, (near[i] - .15) / .85) ** 2; A[i * 4 + 2] = id.get(a); } let o = mesh, h = g;
  if (pick) { const a = [], b = []; for (let i = 0; i < I.count; i += 3) { const q = find(I.getX(i)); (tris.get(q) >= pick[0] && tris.get(q) <= pick[1] && !out.has(q) ? a : b).push(I.getX(i), I.getX(i + 1), I.getX(i + 2)); } if (!a.length) return null; h = new THREE.BufferGeometry(); for (const k in g.attributes) h.setAttribute(k, g.attributes[k]); h.setIndex(a); g.setIndex(b);
    o = new THREE.Mesh(h, mesh.material.clone()); o.name = mesh.name + '_leaves'; o.castShadow = mesh.castShadow; o.receiveShadow = mesh.receiveShadow; o.position.copy(mesh.position); o.quaternion.copy(mesh.quaternion); o.scale.copy(mesh.scale); if (mesh.userData.sunless) o.userData.sunless = true; mesh.parent.add(o); }
  h.setAttribute('aWind', new THREE.BufferAttribute(A, 4, true)); return o;
}
