// Small helpers for three.js: lines of our own in its shaders, uniforms from plain values, geometry from plain arrays.
import * as THREE from 'three';

// `name` goes in behind that piece of the shader, `=name` in its place
export function patch(s, vertex, fragment) {
  for (const [w, o] of [['vertexShader', vertex], ['fragmentShader', fragment]]) for (const k in o) { const h = `#include <${k.replace('=', '')}>`; s[w] = s[w].replace(h, () => (k[0] === '=' ? '' : h + '\n') + o[k]); }
}
// a material with uniforms and pieces of its own. The key must be another one for every other set of pieces
export function dress(m, key, u, vertex, fragment) { m.onBeforeCompile = s => { Object.assign(s.uniforms, u); patch(s, vertex, fragment); }; m.customProgramCacheKey = () => key; }
export const uniforms = o => Object.fromEntries(Object.entries(o).map(([k, value]) => [k, { value }]));
// name: numbers (three to a corner), [numbers, how many to a corner] or a ready attribute
export function geometry(o, index) {
  const g = new THREE.BufferGeometry(); for (const k in o) { const [a, n] = Array.isArray(o[k]) && o[k][0].length ? o[k] : [o[k], 3]; g.setAttribute(k, a.isBufferAttribute ? a : new THREE.BufferAttribute(Array.isArray(a) ? new Float32Array(a) : a, n)); }
  if (index) g.setIndex(index); return g;
}
// what a shader of our own ends with, before its last bracket
export const FILM = '\n#include <tonemapping_fragment>\n#include <colorspace_fragment>\n}';
// noise for shaders: hs chance, vn soft, fb in three sizes. put() writes light that adds up and never clips
export const NOISE = `float hs(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
float vn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(hs(i),hs(i+vec2(1,0)),f.x),mix(hs(i+vec2(0,1)),hs(i+vec2(1,1)),f.x),f.y);}
float fb(vec2 p){return vn(p)*.56+vn(p*2.1+7.)*.29+vn(p*4.3+3.)*.15;}`;
export const PUT = `vec3 hot(vec3 c){float m=max(c.r,max(c.g,c.b));c+=vec3(max(0.,m-.8)*.42);return 1.-exp(-c*1.15);}
void put(vec3 c,float a){vec3 d=hot(c);if(linearToOutputTexel(vec4(.5)).r<.6)d*=d;gl_FragColor=vec4(d,clamp(a,0.,1.));}`;
export const glowMat = (uniforms, vertexShader, fragmentShader, more = {}) => new THREE.ShaderMaterial({ uniforms, vertexShader, fragmentShader, transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor, toneMapped: false, ...more });
