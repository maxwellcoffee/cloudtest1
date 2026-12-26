// Nothing in a house is one flat colour. Things without a picture of their own (painted wood, plastic, cloth, enamel, leather) get a faint drift of tone and shine that lies on the thing and moves with it:
// broad patches a hand wide and a fine tooth that only shows from near by. White things get half of it, the walls of the house none. Two lookups in one small tiling picture, no geometry.
import * as THREE from 'three';
const PLAIN = /^(paint|matte|gloss|vcol|flat|props_satin|vinyl|iron|locker|laminate|edge|red_lacquer|lacquer|leather|soot|galv|straw|leaf|plaster|dancer)$/, CLOTH = /^(fabric|nylon|webbing|silk|petals|shade|string)$/;
let tile = null;
function picture() {   // four soft noises that repeat without a seam: r broad, g fine, b tint, a shine
  if (tile) return tile; const N = 128, F = Array.from({ length: 4 }, () => new Float32Array(N * N)); let s = 20251; const rnd = () => (s = s * 16807 % 2147483647) / 2147483647;
  for (let c = 0; c < 4; c++) for (const [q, a] of c === 1 ? [[32, .45], [64, .55]] : [[4, .5], [9, .32], [21, .18]]) { const g = Float32Array.from({ length: q * q }, rnd), at = (x, y) => g[(y % q) * q + x % q], e = t => t * t * (3 - 2 * t);
    for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) { const u = x / N * q, v = y / N * q, i = u | 0, j = v | 0, f = e(u - i), h = e(v - j); F[c][y * N + x] += a * ((at(i, j) * (1 - f) + at(i + 1, j) * f) * (1 - h) + (at(i, j + 1) * (1 - f) + at(i + 1, j + 1) * f) * h); } }
  const d = new Uint8Array(N * N * 4); for (let i = 0; i < N * N * 4; i++) d[i] = 255 * Math.min(1, Math.max(0, .5 + (F[i & 3][i >> 2] - .5) * 1.7)); tile = new THREE.DataTexture(d, N, N); tile.wrapS = tile.wrapT = THREE.RepeatWrapping; tile.magFilter = THREE.LinearFilter; tile.minFilter = THREE.LinearMipmapLinearFilter; tile.generateMipmaps = true; tile.anisotropy = 4; tile.needsUpdate = true; return tile;
}
export function grain(root) {
  const seen = new Set(); root.traverse(o => { for (const m of o.isMesh ? [o.material].flat() : []) { if (!m || seen.has(m)) continue; seen.add(m); if (!m.isMeshStandardMaterial || m.map || m.transparent || m.userData.grain || !(PLAIN.test(m.name) || CLOTH.test(m.name))) continue;
    m.userData.grain = 1; const cloth = CLOTH.test(m.name), was = m.onBeforeCompile, key = m.customProgramCacheKey, plain = key === THREE.Material.prototype.customProgramCacheKey ? was.toString() : null, k = cloth ? [.17, .16] : [.13, .075];
    m.onBeforeCompile = function (s, r) { was?.call(this, s, r); s.uniforms.uGrain = { value: picture() };
      s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vGrP,vGrN;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvGrP=position*length(modelMatrix[0].xyz);vGrN=normal;');
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nuniform sampler2D uGrain;varying vec3 vGrP,vGrN;float grA=.5;').replace('#include <color_fragment>', `#include <color_fragment>
        {vec3 w=abs(vGrN);vec2 q=w.x>max(w.y,w.z)?vGrP.zy:w.y>w.z?vGrP.xz:vGrP.xy;vec4 a=texture2D(uGrain,q*1.7);float f=texture2D(uGrain,q*${cloth ? '15.' : '9.'}+a.ba*.06).g;grA=a.a;float l=dot(diffuseColor.rgb,vec3(.21,.72,.07));
        diffuseColor.rgb*=1.+((a.r-.5)*${k[0].toFixed(3)}+(f-.5)*${k[1].toFixed(3)})*mix(1.,.45,smoothstep(.45,.80,l));diffuseColor.rgb*=1.+(a.b-.5)*vec3(.045,.0,-.05)*(1.-.6*smoothstep(.45,.80,l));}`).replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\nroughnessFactor=clamp(roughnessFactor*(1.+(grA-.5)*.45),.04,1.);'); };
    m.customProgramCacheKey = function () { return (plain ?? key.call(this)) + (cloth ? '|grain c' : '|grain'); }; m.needsUpdate = true; } });
}
