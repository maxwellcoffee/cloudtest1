// What the demons share: copies of their parts, noise, clouds of points, the eye that heals, and moods that come and go softly.
import * as THREE from 'three';
import { mix, sat, smooth } from '../num.js';
import { geometry, FILM, dress } from '../shade.js';
const { sin, max, min, exp, random } = Math;

export const NOISE = `float h3(vec3 p){p=fract(p*.3183099+.1);p*=17.;return fract(p.x*p.y*p.z*(p.x+p.y+p.z));}
float n3(vec3 x){vec3 i=floor(x),f=fract(x);f=f*f*(3.-2.*f);return mix(mix(mix(h3(i),h3(i+vec3(1,0,0)),f.x),mix(h3(i+vec3(0,1,0)),h3(i+vec3(1,1,0)),f.x),f.y),mix(mix(h3(i+vec3(0,0,1)),h3(i+vec3(1,0,1)),f.x),mix(h3(i+vec3(0,1,1)),h3(i+vec3(1,1,1)),f.x),f.y),f.z);}`;
export const n1 = (t, s) => sin(t + s * 7.1) * .5 + sin(t * 2.17 + s * 3.7) * .3 + sin(t * 4.31 + s * 1.9) * .2;

// a part of the model with a material and shapes of its own; what has to be thrown away later goes into `own`
export const part = (gltf, own, n) => { const m = gltf.scene.getObjectByName(n).clone(); m.material = m.material.clone(); own.push(m.material); m.frustumCulled = false; if (m.morphTargetInfluences) m.morphTargetInfluences = m.morphTargetInfluences.map(() => 0); return m; };
export const lacquer = (head, o) => { const m = new THREE.MeshPhysicalMaterial(); THREE.MeshStandardMaterial.prototype.copy.call(m, head.material); return head.material = Object.assign(m, o); };

// points; with a uniform uH they know half the height of the picture
export function points(g, uniforms, vertexShader, fragment, blending = THREE.NormalBlending) {
  const p = new THREE.Points(g, new THREE.ShaderMaterial({ uniforms, transparent: true, depthWrite: false, blending, vertexShader, fragmentShader: fragment + FILM })); p.frustumCulled = false;
  if (uniforms.uH) { p.renderOrder = 3; p.onBeforeRender = r => { const t = r.getRenderTarget(); uniforms.uH.value = (t ? t.height : r.domElement.height) * .5; }; } return p;
}
export function particles(n, seed, u, vert, frag, blending) {
  const a = new Float32Array(n * 3), b = new Float32Array(n * 4), g = geometry({ position: a, rnd: [b, 4] }); for (let i = 0; i < n; i++) { seed(a, i * 3, i); for (let k = 0; k < 4; k++) b[i * 4 + k] = random(); }
  g.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, .15, 0), .8);
  const p = points(g, u, `attribute vec4 rnd;uniform float uT,uHot,uHeal,uPx;varying vec4 vR;varying float vL;${vert}`, `uniform float uHot,uHeal;varying vec4 vR;varying float vL;${NOISE}${frag}`, blending), size = new THREE.Vector2(); p.frustumCulled = true;
  p.onBeforeRender = (r, s, c) => { const t = r.getRenderTarget(); r.getDrawingBufferSize(size); u.uPx.value = (t ? t.height : size.y) * .5 * c.projectionMatrix.elements[5]; }; return p;
}
// the slit widens to a round pupil: r its radius, i that of the iris it grows into
export function healing(eye, uHeal, r, i, more = '') {
  dress(eye, 'demon-eye' + more.length, { uHeal, uSlit: { value: new THREE.Vector2(r, i) } }, 0, { common: 'uniform float uHeal;uniform vec2 uSlit;',
    '=map_fragment': `vec2 eq=vMapUv-.5;float er=length(eq),pupil=smoothstep(uSlit.x,uSlit.x+.007,er);vec2 healUv=.5+eq*.8*max(er,uSlit.y)/max(er,.0001);vec3 healed=texture2D(map,healUv).rgb;${more}diffuseColor.rgb*=mix(texture2D(map,vMapUv).rgb,healed*mix(.015,1.,pupil),uHeal);`,
    '=emissivemap_fragment': 'totalEmissiveRadiance*=mix(texture2D(emissiveMap,vMapUv).rgb,texture2D(emissiveMap,healUv).rgb*pupil,uHeal);' });
}

// moods that follow what the demon is told, each at its own speed: k(r) is how far one goes in this step at speed r
export function moods(fightR, stagR, healR, nearR, openR) {
  const m = { fight: 0, stag: 0, heal: 0, near: 0, open: 0, hit: 0 };
  return (dt, s) => { const k = m.k = r => 1 - exp(-r * dt); m.fight = mix(m.fight, s.mood === 'fight' ? 1 : 0, k(fightR)); m.stag = mix(m.stag, s.mood === 'stagger' ? 1 : 0, k(stagR)); m.heal = mix(m.heal, sat(max(s.heal, s.mood === 'healed' ? 1 : 0)), k(healR)); m.near = mix(m.near, s.near, k(nearR)); m.open = mix(m.open, s.open, k(openR)); m.hit = max(sat(s.hit), m.hit - dt * 3); return m; };
}
// what the demon is told, at once: h healed, f not yet
export const told = s => { const h = smooth(0, 1, s.heal); return { t: s.time, h, f: 1 - h, fight: s.mood === 'fight' ? 1 : 0, stag: s.mood === 'stagger' ? 1 : 0, near: s.near, hit: s.hit }; };
export const CALM = { time: 0, mood: 'lurk', near: 0, hit: 0, open: 0, heal: 0 };
// one tick of a head with a look for each mood: `now` follows it, jolt and phase of the breath
export function temper(LOOK, now, m, s, dt, wild, calm, slow = 0, quick = 5) {
  const L = LOOK[s.mood] || LOOK.lurk, fight = s.mood === 'fight', lurk = s.mood === 'lurk'; m.jolt = max(m.jolt * exp(-5 * dt), s.hit); m.phase += dt * (fight ? wild : calm) * (1 - slow * s.heal);
  for (const k in now) now[k] += (L[k] - now[k]) * (1 - exp(-(lurk || fight ? quick : 5) * dt)); return { heal: s.heal, live: 1 - s.heal, fight, lurk, jolt: m.jolt, phase: m.phase };
}
export const wipe = (...l) => { for (const x of l) { x?.geometry?.dispose(); (x?.material ?? x)?.dispose(); } };
