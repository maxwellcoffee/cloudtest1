// Satin table tops: laminate, oiled boards, a varnished desk. What stands on such a top shows in it as a soft, short smear at its foot, and the windows lie over it as a cool sheen that every cup cuts a piece out of.
// The things on the top are drawn once, straight from above, into a small picture of their own colour, their highest and their lowest point; each pixel of the top then follows its reflected ray through that picture,
// a little blurrier with every centimetre. Drawn again only when something was moved, carried off or put back. Nothing here needs a second rendering of the room.
// `wide` adds the soft skirt of light round the mirrored window that a wiped, slightly dull top shows; `sky` is the colour of the window light on it.
//   { mat: material name, at: height of the top, box: [x0, z0, x1, z1] in house metres, high: how far up things count, gloss: how much it gives back face on and at a glance, win: strength of the windows, soft: blur }
import * as THREE from 'three';
const N = 320, WINS = 5, V = () => new THREE.Vector3(), VS = `uniform vec4 uBox;uniform vec2 uUp;uniform float uDir;varying float vH;varying vec2 vU;varying vec3 vC;
void main(){vec4 w=modelMatrix*vec4(position,1.);vH=(w.y-uUp.x)/uUp.y;vU=uv;
#ifdef USE_COLOR
 vC=color.rgb;
#elif defined( USE_COLOR_ALPHA )
 vC=color.rgb;
#else
 vC=vec3(1.);
#endif
 gl_Position=vec4((w.x-uBox.x)*uBox.z*2.-1.,(w.z-uBox.y)*uBox.w*2.-1.,uDir*(1.-2.*vH),1.);}`,
  FS = `uniform vec3 uCol;uniform sampler2D uMap;uniform float uHas,uDir;varying float vH;varying vec2 vU;varying vec3 vC;void main(){if(vH<.0||vH>1.)discard;if(uDir>0.){vec3 c=uCol*vC;if(uHas>.5){vec4 t=texture2D(uMap,vU);if(t.a<.4)discard;c*=t.rgb;}gl_FragColor=vec4(sqrt(clamp(c,0.,1.)),vH);}else gl_FragColor=vec4(vH,1.,0.,1.);}`;
let wins = null, plan = null; const windows = () => plan ??= fetch('./house/plan.json').then(r => r.json()).then(p => { wins = []; for (const w of p.walls) { const [ax, az] = w.a, [bx, bz] = w.b, L = Math.hypot(bx - ax, bz - az), ux = (bx - ax) / L, uz = (bz - az) / L; for (const o of w.open) if (o.kind === 'window') { const z = Math.abs(ux) > .5, s = z ? ax : az, k = z ? ux : uz, e = [s + k * o.s, s + k * o.e].sort((a, b) => a - b); wins.push([z ? 1 : 0, z ? az : ax, e[0] + .05, e[1] - .05, o.y0 + .05, o.y1 - .28]); } } }).catch(() => { wins = []; });
const HEAD = `uniform sampler2D uTop,uLow;uniform vec4 uBox,uSh,uSf;uniform vec3 uHome,uWc;uniform float uOn;uniform vec4 uWa[${WINS}];uniform vec4 uWb[${WINS}];
vec4 sheenAt(vec3 v,vec3 n,vec3 lit,out float fr){vec3 p=cameraPosition+(vec4(-v,0.)*viewMatrix).xyz,e=normalize(p-cameraPosition),m=normalize((vec4(n,0.)*viewMatrix).xyz);p-=uHome;fr=0.;if(m.y<.6||abs(p.y-uSh.x)>.03)return vec4(0.);
 float c=clamp(-dot(e,m),0.,1.);fr=uSf.x+(uSf.y-uSf.x)*pow(1.-c,2.6);vec3 d=reflect(e,m);d.y=max(d.y,.03);vec2 g=d.xz/d.y;float gl=length(g);g*=min(1.,5./max(gl,1e-3));gl=min(gl,5.);
 vec3 col=vec3(0.);float a=0.;if(uOn>.5)for(int i=0;i<16;i++){float s=(float(i)+.6)/16.,h=uSh.y*s*s,t=h*gl;vec2 q=(p.xz+g*h-uBox.xy)*uBox.zw;if(a>.97||q.x<0.||q.y<0.||q.x>1.||q.y>1.)break;float lod=log2(1.+(t+h)*uSf.w*uSh.z);vec4 T=textureLod(uTop,q,lod);vec2 B=textureLod(uLow,q,lod).rg;float k=max(B.g,1e-3),hi=T.a/k*uSh.y,lo=B.r/k*uSh.y,w=smoothstep(0.,.75,B.g)*smoothstep(h-.004-.10*h,h+.003,hi)*smoothstep(h+.006+.10*h,h-.002,lo);vec3 b=T.rgb/k;col+=(1.-a)*w*b*b;a+=(1.-a)*w;}
 float W=0.;for(int i=0;i<${WINS};i++){vec4 A=uWa[i],B=uWb[i];if(B.z<=0.)continue;vec2 r=A.x>.5?d.zx:d.xz,o=A.x>.5?p.zx:p.xz;float t=(A.y-o.x)/(abs(r.x)<1e-4?1e-4:r.x);if(t<=0.)continue;float b=.05+.10*t*uSf.w*5.,u=o.y+r.y*t,y=p.y+d.y*t;W+=(smoothstep(A.z-b,A.z+b,u)-smoothstep(A.w-b,A.w+b,u))*(smoothstep(B.x-b*2.4,B.x+b,y)-smoothstep(B.y-b,B.y+b*1.6,y))*B.z;
  if(uSh.w>0.){float c=.30+.34*t;W+=uSh.w*(smoothstep(A.z-c,A.z+c,u)-smoothstep(A.w-c,A.w+c,u))*(smoothstep(B.x-c*1.6,B.x+c*.4,y)-smoothstep(B.y-c*.3,B.y+c*1.5,y))*B.z;}}
 return vec4(mix(lit*.40*vec3(.98,1.,1.03)+uWc*W*uSf.z,col*lit*.85,a),a);}
`;
export function sheen(G, part, list) {
  const R = G.renderer, H = G.house.at(0, 0, 0), all = []; windows();
  for (const L of list) {
    const tops = []; part.root.traverse(o => { if (o.isMesh && [o.material].flat().some(m => m.name === L.mat)) tops.push(o); }); if (!tops.length) continue;
    const [x0, z0, x1, z1] = L.box, big = Math.max(x1 - x0, z1 - z0), W = Math.round(N * (x1 - x0) / big), D = Math.round(N * (z1 - z0) / big), rt = () => new THREE.WebGLRenderTarget(W, D, { generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter, depthBuffer: true, stencilBuffer: false, colorSpace: THREE.NoColorSpace }), a = rt(), b = rt();
    const U = { uTop: { value: a.texture }, uLow: { value: b.texture }, uBox: { value: new THREE.Vector4(x0, z0, 1 / (x1 - x0), 1 / (z1 - z0)) }, uSh: { value: new THREE.Vector4(L.at, L.high ?? .3, W / (x1 - x0), L.wide ?? 0) }, uSf: { value: new THREE.Vector4(...(L.gloss ?? [.05, .5]), L.win ?? 1, L.soft ?? .20) }, uHome: { value: H }, uWc: { value: new THREE.Vector3(...(L.sky ?? [.74, .98, 1.32])) }, uOn: { value: 0 }, uWa: { value: Array.from({ length: WINS }, () => new THREE.Vector4()) }, uWb: { value: Array.from({ length: WINS }, () => new THREE.Vector4()) } };
    const seen = new Set(); for (const o of tops) for (const m of [o.material].flat()) { if (m.name !== L.mat || seen.has(m)) continue; seen.add(m); const was = m.onBeforeCompile, key = m.customProgramCacheKey, plain = key === THREE.Material.prototype.customProgramCacheKey ? was.toString() : null;
      m.onBeforeCompile = function (q, r) { was?.call(this, q, r); Object.assign(q.uniforms, U); q.fragmentShader = q.fragmentShader.replace('#include <lights_physical_pars_fragment>', '#include <lights_physical_pars_fragment>\n' + HEAD).replace('#include <lights_fragment_end>', `#include <lights_fragment_end>
        {float fr;vec4 s=sheenAt(vViewPosition,normalize(mix(nonPerturbedNormal,geometryNormal,.35)),irradiance*RECIPROCAL_PI,fr);if(fr>0.){float dull=1.;
        #ifdef USE_ROUGHNESSMAP
          dull=1.;
        #endif
          dull*=1.-clamp((material.roughness-${(L.rough ?? .3).toFixed(2)})*1.2,-.12,.35);reflectedLight.indirectSpecular=s.rgb*fr*dull;reflectedLight.indirectDiffuse*=1.-fr*.6;}}`); };
      m.customProgramCacheKey = function () { return (plain ?? key.call(this)) + '|sheen' + (L.rough ?? .3); }; m.needsUpdate = true; }
    all.push({ L, U, a, b, tops: new Set(tops), items: null, sum: null, lit: false });
  }
  const box = new THREE.Box3(), cam = new THREE.Camera(), bg = new THREE.Color(0), old = new THREE.Color(), mats = new Map(), white = new THREE.DataTexture(new Uint8Array([255, 255, 255, 255]), 1, 1); white.needsUpdate = true;
  const plainOf = (m, s) => { let k = mats.get(m); if (!k) { k = new THREE.ShaderMaterial({ name: 'from above', vertexShader: VS, fragmentShader: FS, side: THREE.DoubleSide, blending: THREE.NoBlending, vertexColors: !!m.vertexColors, toneMapped: false, uniforms: { uCol: { value: m.color ?? new THREE.Color(1, 1, 1) }, uMap: { value: m.map ?? white }, uHas: { value: m.map ? 1 : 0 }, uBox: { value: null }, uUp: { value: new THREE.Vector2() }, uDir: { value: 1 } } }); mats.set(m, k); } return k; };
  function gather(s) {
    const [x0, z0, x1, z1] = s.L.box, y = s.L.at; s.items = []; part.root.traverse(o => { if (!o.isMesh || o.isInstancedMesh || o.isSkinnedMesh || s.tops.has(o) || /noshadow|contact|pane|mirror/.test(o.name) || Array.isArray(o.material) || !o.material.isMeshStandardMaterial || o.material.transparent && o.material.opacity < .5) return;
      box.setFromObject(o); if (box.min.x - H.x > x1 || box.max.x - H.x < x0 || box.min.z - H.z > z1 || box.max.z - H.z < z0 || box.max.y - H.y < y + .004 || box.min.y - H.y > y + (s.L.high ?? .3)) return; s.items.push(o); });
    const scene = s.scene = new THREE.Scene(); scene.matrixWorldAutoUpdate = false; s.copies = s.items.map(o => { const m = new THREE.Mesh(o.geometry, plainOf(o.material)); m.matrixAutoUpdate = m.matrixWorldAutoUpdate = false; m.frustumCulled = false; scene.add(m); return m; });
  }
  const shown = o => { for (let q = o; q && q !== part.root.parent; q = q.parent) if (q !== part.root && !q.visible) return false; return true; };
  function draw(s) {
    s.items.forEach((o, i) => { s.copies[i].visible = shown(o); s.copies[i].geometry = o.geometry; s.copies[i].matrixWorld.copy(o.matrixWorld); const u = s.copies[i].material.uniforms, m = o.material; u.uMap.value = m.map ?? white; u.uHas.value = m.map ? 1 : 0; if (m.color) u.uCol.value = m.color; });
    const B = s.box ??= new THREE.Vector4(s.L.box[0] + H.x, s.L.box[1] + H.z, s.U.uBox.value.z, s.U.uBox.value.w), was = R.getRenderTarget(), sh = R.shadowMap.autoUpdate, al = R.getClearAlpha(), ac = R.autoClear; R.getClearColor(old); R.shadowMap.autoUpdate = false; R.autoClear = true; R.setClearColor(bg, 0);
    for (const [t, dir] of [[s.a, 1], [s.b, -1]]) { for (const c of s.copies) { const u = c.material.uniforms; u.uBox.value = B; u.uUp.value.set(s.L.at + H.y + .0022, s.L.high ?? .3); u.uDir.value = dir; c.material.uniformsNeedUpdate = true; } R.setRenderTarget(t); R.render(s.scene, cam); }
    R.setRenderTarget(was); R.setClearColor(old, al); R.autoClear = ac; R.shadowMap.autoUpdate = sh; s.U.uOn.value = 1;
  }
  let clock = 0; const off = G.addUpdate(dt => {
    if (!part.root.visible || (clock -= dt) > 0) return; clock = .2; if (wins && !all.lit) { all.lit = true; for (const s of all) (s.L.wins ?? wins.map((_, i) => i)).map(i => wins[i]).filter(Boolean).filter(w => { const c = [(s.L.box[0] + s.L.box[2]) / 2, (s.L.box[1] + s.L.box[3]) / 2], m = (w[2] + w[3]) / 2, d = w[0] ? Math.hypot(w[1] - c[1], m - c[0]) : Math.hypot(w[1] - c[0], m - c[1]); return d < (s.L.far ?? 4.2); }).slice(0, WINS).forEach((w, i) => { s.U.uWa.value[i].set(w[0], w[1], w[2], w[3]); s.U.uWb.value[i].set(w[4], w[5], 1, 0); }); }
    for (const s of all) { if (!s.items) gather(s); let k = 0; for (const o of s.items) { const e = o.matrixWorld.elements; k += (shown(o) ? 1 : 2) * (e[12] * 3.1 + e[13] * 7.7 + e[14] * 5.3 + e[0] + e[5] * 1.7 + e[9] * 2.3); } if (s.sum === null || Math.abs(k - s.sum) > 2e-4) { s.sum = k; draw(s); break; } } });
  return { all, dispose() { off?.(); for (const s of all) { s.a.dispose(); s.b.dispose(); } for (const m of mats.values()) m.dispose(); } };
}

// Glossy vinyl: the soft white room must not lie over the colour like milk. The broad part of the reflection is held back and takes the colour of the vinyl; only what mirrors a window or a lamp stays, narrow and nearly white.
//   { rough, veil: what is left of the broad reflection, from/to: how much brighter than the cover's own light a reflection has to be to count as a highlight, tint: colour of the veil }
export function vinyl(part, name, { rough = .24, veil = .20, from = .30, to = 1.05, top = .8, tint = [1, .84, .2], relief } = {}) {
  const seen = new Set(), c = a => `vec3(${a.map(v => v.toFixed(3))})`; part.root.traverse(o => { if (o.isMesh) for (const m of [o.material].flat()) if (m.name === name && !seen.has(m)) { seen.add(m); m.roughness = rough; if (relief && m.normalMap) m.normalScale.setScalar(relief); const was = m.onBeforeCompile, key = m.customProgramCacheKey, plain = key === THREE.Material.prototype.customProgramCacheKey ? was.toString() : null;
    m.onBeforeCompile = function (q, r) { was?.call(this, q, r); q.fragmentShader = q.fragmentShader.replace('#include <lights_fragment_end>', `#include <lights_fragment_end>
      {const vec3 Y=vec3(.2126,.7152,.0722);float a=max(dot(reflectedLight.indirectDiffuse+reflectedLight.directDiffuse,Y),1e-4),s=dot(reflectedLight.indirectSpecular,Y),k=smoothstep(${from.toFixed(3)},${to.toFixed(3)},s/a);reflectedLight.indirectSpecular=mix(s*${c(tint)}*${veil.toFixed(3)},reflectedLight.indirectSpecular*${top.toFixed(3)},k);}`); };
    m.customProgramCacheKey = function () { return (plain ?? key.call(this)) + '|vinyl' + [rough, veil, from, to, top, tint]; }; m.needsUpdate = true; } });
}
