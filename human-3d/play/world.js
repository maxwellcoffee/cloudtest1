// The desert: one height function shared by GPU and CPU, sky, dust, footprints, wreck and ruins
import * as THREE from 'three';
import { computeBoundsTree, acceleratedRaycast } from 'three-mesh-bvh';
import { plants } from './plants.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
THREE.BufferGeometry.prototype.computeBoundsTree = computeBoundsTree; THREE.Mesh.prototype.raycast = acceleratedRaycast;
const { sin, cos, PI, abs, min, max, hypot, floor } = Math;
export const SUN = new THREE.Vector3(-.42, .235, .88).normalize(), WIND = new THREE.Vector3(.93, 0, -.36).normalize();
const mix = (a, b, t) => a + (b - a) * t, sat = x => min(1, max(0, x)); export const smooth = (a, b, x) => { const t = sat((x - a) / (b - a)); return t * t * (3 - 2 * t); };

// ---- where the house stands: the sand is levelled there, and indoors the floor is whatever house.js says it is
export const HOME = { x: 2, z: -26, x0: -11.6, z0: -7.6, x1: 7.8, z1: 6.2, y: 0 };
let floorAt = null; export const setFloor = f => { floorAt = f; };
export const padDist = (x, z) => hypot(max(HOME.x + HOME.x0 - x, 0, x - HOME.x - HOME.x1), max(HOME.z + HOME.z0 - z, 0, z - HOME.z - HOME.z1));
export function height(x, z) { const d = padDist(x, z); if (d > 9) return dune(x, z); const k = smooth(1, 9, d), g = HOME.y + (dune(x, z) - HOME.y) * k, f = d < .1 && floorAt ? floorAt(x, z) : null; return f === null ? g : f; }
function dune(x, z) {
  const a = x * .024 + 1.25 * sin(z * .0135 + .7) + .5 * sin(x * .017 - z * .021), c = .5 + .5 * sin(a + .35 * sin(a));
  const r = hypot(x, z - 60), m = smooth(330, 820, r), q = abs(sin(x * .0061 + 1.7 * sin(z * .0047))) * abs(sin(z * .0073 + 1.3 * sin(x * .0052) + 1.)), f = abs(sin(x * .021 + z * .017 + 2. * sin(z * .013)));   // the ring of bare mountains
  let h = 150 * m * (.22 + q) * (.78 + .22 * f) + 3.2 * c * c * (.62 + .38 * sin(z * .009 + x * .004 + 1.)) + .9 * sin(x * .045 + z * .03 + 1.2 * sin(z * .02)) + .28 * sin(x * .13 + .8 * sin(z * .09)) * sin(z * .11);
  return h;
}
HOME.y = dune(HOME.x, HOME.z);
const F_ = v => v.toFixed(5), HGLSL = `
float H0(vec2 p){float x=p.x,z=p.y;float a=x*.024+1.25*sin(z*.0135+.7)+.5*sin(x*.017-z*.021);float c=.5+.5*sin(a+.35*sin(a));
 float r=length(vec2(x,z-60.)),m=smoothstep(330.,820.,r),q=abs(sin(x*.0061+1.7*sin(z*.0047)))*abs(sin(z*.0073+1.3*sin(x*.0052)+1.)),f=abs(sin(x*.021+z*.017+2.*sin(z*.013)));
 return 150.*m*(.22+q)*(.78+.22*f)+3.2*c*c*(.62+.38*sin(z*.009+x*.004+1.))+.9*sin(x*.045+z*.03+1.2*sin(z*.02))+.28*sin(x*.13+.8*sin(z*.09))*sin(z*.11);}
float H(vec2 p){vec2 q=max(max(vec2(${F_(HOME.x + HOME.x0)},${F_(HOME.z + HOME.z0)})-p,p-vec2(${F_(HOME.x + HOME.x1)},${F_(HOME.z + HOME.z1)})),0.);float d=length(q);return d>9.?H0(p):mix(${F_(HOME.y)},H0(p),smoothstep(1.,9.,d));}
vec3 HN(vec2 p){float e=.12;return normalize(vec3(H(p-vec2(e,0.))-H(p+vec2(e,0.)),2.*e,H(p-vec2(0.,e))-H(p+vec2(0.,e))));}`;
export function normalAt(x, z, out) { const e = .15; return out.set(height(x - e, z) - height(x + e, z), 2 * e, height(x, z - e) - height(x, z + e)).normalize(); }
const NOISE = `
float h21(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
float vn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h21(i),h21(i+vec2(1,0)),f.x),mix(h21(i+vec2(0,1)),h21(i+vec2(1,1)),f.x),f.y);}
float fbm(vec2 p){float s=0.,a=.5;for(int i=0;i<4;i++){s+=a*vn(p);p=p*2.03+17.1;a*=.5;}return s;}`;
const SAND = `vec3 sandCol(vec2 p){float g=vn(p*140.);vec3 c=mix(vec3(.46,.285,.155),vec3(.62,.42,.25),smoothstep(.3,.7,fbm(p*.45)));float gr=vn(p*46.)*vn(p*31.+7.);c=mix(c,vec3(.30,.20,.13),.55*smoothstep(.48,.62,gr));c=mix(c,vec3(.70,.56,.41),.40*smoothstep(.62,.80,vn(p*71.+11.)));c=mix(c,vec3(.68,.49,.31),.35*smoothstep(.45,.8,fbm(p*.06+3.)));return c*(.90+.20*g);}`;

// dust that glows toward the sun, for every lit material
const uTime = { value: 0 }; export const uniforms = { uTime };
THREE.ShaderChunk.fog_pars_vertex = '#ifdef USE_FOG\nvarying float vFogDepth;varying vec3 vFogDir;\n#endif';
THREE.ShaderChunk.fog_vertex = '#ifdef USE_FOG\nvFogDepth=-mvPosition.z;vFogDir=(vec4(mvPosition.xyz,0.)*viewMatrix).xyz;\n#endif';
THREE.ShaderChunk.fog_pars_fragment = `#ifdef USE_FOG
uniform vec3 fogColor;uniform float fogDensity;varying float vFogDepth;varying vec3 vFogDir;
vec3 dustCol(vec3 d){float s=max(dot(d,vec3(${SUN.toArray().map(v => v.toFixed(4))})),0.);return fogColor*(.80+.25*s)+vec3(1.0,.62,.30)*(.13*pow(s,5.)+.16*pow(s,42.));}
#endif`;
THREE.ShaderChunk.fog_fragment = `#ifdef USE_FOG
{float L=length(vFogDir);vec3 d=vFogDir/L;float hy=cameraPosition.y+vFogDir.y*.5;float k=fogDensity*(1.+.9*exp(-max(hy-2.,0.)*.12));gl_FragColor.rgb=mix(gl_FragColor.rgb,dustCol(d),1.-exp(-L*k));}
#endif`;

export function createWorld(scene, renderer) {
  scene.fog = new THREE.FogExp2(new THREE.Color(.66, .52, .40), .0021);
  // ---- sky
  const S = SUN.toArray().map(v => v.toFixed(4)).join();
  const skyMat = new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, fog: false, uniforms: { uDisc: { value: 1 }, uWarm: { value: 0 } }, vertexShader: 'varying vec3 d;void main(){d=position;vec4 p=projectionMatrix*mat4(mat3(modelViewMatrix))*vec4(position,1.);gl_Position=p.xyww;}',
    fragmentShader: `varying vec3 d;uniform float uDisc,uWarm;${NOISE}
    void main(){vec3 v=normalize(d);float y=v.y,s=max(dot(v,vec3(${S})),0.);
     vec3 hz=vec3(.66,.52,.40)*(.80+.25*s)+vec3(1.,.62,.30)*(.13*pow(s,5.)+.16*pow(s,42.));
     vec3 zen=vec3(.10,.215,.42),midc=vec3(.40,.47,.53);vec3 c=mix(hz,midc,smoothstep(0.,.24,y));c=mix(c,zen,smoothstep(.12,.85,y));
     c+=vec3(1.,.66,.36)*(.30*pow(s,7.)+.55*pow(s,60.));
     float cl=fbm(vec2(atan(v.x,v.z)*2.2+3.,y*17.+atan(v.x,v.z)))*smoothstep(.03,.16,y)*(1.-smoothstep(.2,.62,y));c=mix(c,vec3(.95,.72,.52)*(.7+.9*pow(s,3.)),.42*smoothstep(.48,.78,cl*1.25));
     c+=uDisc*(vec3(30.,17.,8.)*smoothstep(.99985,.99994,s)+vec3(3.2,1.8,.8)*pow(s,1400.));
     if(y<0.){c=mix(hz,vec3(.46,.30,.18),(1.-smoothstep(-.25,0.,y)));}
     gl_FragColor=vec4(c*mix(vec3(1.),vec3(1.10,.97,.78),uWarm),1.);
     #include <tonemapping_fragment>
     #include <colorspace_fragment>
    }` });
  const sky = new THREE.Mesh(new THREE.SphereGeometry(1, 48, 32), skyMat); sky.frustumCulled = false; sky.renderOrder = -1; scene.add(sky);
  { const es = new THREE.Scene(), m = skyMat.clone(); m.uniforms.uDisc.value = 0; m.uniforms.uWarm.value = 1; m.toneMapped = false; const b = new THREE.Mesh(new THREE.SphereGeometry(1, 48, 32), m); b.frustumCulled = false; es.add(b);
    const pm = new THREE.PMREMGenerator(renderer); scene.environment = pm.fromScene(es, 0, .05, 5).texture; scene.environmentIntensity = 1.0; }
  // ---- sun
  const sun = new THREE.DirectionalLight(new THREE.Color(1, .66, .38), 5.4); sun.castShadow = true; const q = innerWidth < 800 ? 2048 : 4096; sun.shadow.mapSize.set(q, q); const c = sun.shadow.camera; c.left = c.bottom = -20; c.right = c.top = 20; c.near = 1; c.far = 260; sun.shadow.bias = -.0002; sun.shadow.normalBias = .018; sun.shadow.radius = 2.5; scene.add(sun, sun.target);

  // ---- dunes: a grid that follows the player, denser near him; heights and normals come from H()
  const n = 300, gp = new Float32Array(n * n * 3), gi = new Uint32Array((n - 1) * (n - 1) * 6);
  for (let j = 0, k = 0; j < n; j++) for (let i = 0; i < n; i++) { const w = t => { const s = t * 2 - 1; return Math.sign(s) * (abs(s) * 36 + 1500 * abs(s) ** 5); }; gp[k++] = w(i / (n - 1)); gp[k++] = 0; gp[k++] = w(j / (n - 1)); }
  for (let j = 0, k = 0; j < n - 1; j++) for (let i = 0; i < n - 1; i++) { const a = j * n + i; gi.set([a, a + n, a + 1, a + 1, a + n, a + n + 1], k); k += 6; }
  const gg = new THREE.BufferGeometry(); gg.setAttribute('position', new THREE.BufferAttribute(gp, 3)); gg.setAttribute('normal', new THREE.BufferAttribute(new Float32Array(n * n * 3).map((_, i) => i % 3 === 1 ? 1 : 0), 3)); gg.setIndex(new THREE.BufferAttribute(gi, 1));
  const uC = { value: new THREE.Vector2() }, sandMat = new THREE.MeshStandardMaterial({ roughness: .95, metalness: 0 });
  sandMat.onBeforeCompile = s => {
    s.uniforms.uC = uC; s.uniforms.uTime = uTime;
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nuniform vec2 uC;varying vec2 vP;' + HGLSL).replace('#include <begin_vertex>', 'vP=position.xz+uC;vec3 transformed=vec3(vP.x,H(vP),vP.y);').replace('#include <beginnormal_vertex>', 'vec3 objectNormal=HN(position.xz+uC);');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec2 vP;uniform float uTime;' + HGLSL + NOISE + SAND + `
      float rip(vec2 p){float w=p.x*.93-p.y*.36+.16*sin(p.y*1.3+p.x*.4)+.07*sin(p.y*3.7+1.3)+.5*(vn(p*.55)-.5);float t=fract(w/.125);return t<.68?smoothstep(0.,.68,t):1.-smoothstep(.68,1.,t);}`)
      .replace('#include <map_fragment>', `diffuseColor.rgb=sandCol(vP);`)
      .replace('#include <normal_fragment_maps>', `{float D=length(vViewPosition);vec3 N=HN(vP);float e=.012;float wash=smoothstep(.46,.62,fbm(vP*.045+5.));float A=.0085*wash*(1.-smoothstep(9.,42.,D))*(1.-smoothstep(.10,.40,fwidth(vP.x*.93-vP.y*.36)/.125));
        float r0=rip(vP);vec3 g=vec3(r0-rip(vP+vec2(e,0.)),0.,r0-rip(vP+vec2(0.,e)))*A/e;
        float g0=vn(vP*230.),k=.22*(1.-smoothstep(4.,18.,D));float g1=vn(vP*42.);g+=vec3(g1-vn(vP*42.+vec2(.5,0.)),0.,g1-vn(vP*42.+vec2(0.,.5)))*.55*(1.-wash)*(1.-smoothstep(8.,30.,D));g+=vec3(g0-vn(vP*230.+vec2(.6,0.)),0.,g0-vn(vP*230.+vec2(0.,.6)))*k;
        float m0=fbm(vP*.9);g+=vec3(m0-fbm(vP*.9+vec2(.1,0.)),0.,m0-fbm(vP*.9+vec2(0.,.1)))*.7;
        diffuseColor.rgb*=mix(1.,.86+.2*r0,A/.0085);{float rk=smoothstep(330.,470.,length(vP-vec2(0.,60.)));diffuseColor.rgb=mix(diffuseColor.rgb,mix(vec3(.33,.205,.135),vec3(.52,.36,.25),fbm(vP*.035))*(.75+.5*fbm(vP*.2)),rk*.85);}normal=normalize((viewMatrix*vec4(normalize(N+g),0.)).xyz);}`);
  };
  const dunes = new THREE.Mesh(gg, sandMat); dunes.receiveShadow = true; dunes.frustumCulled = false; scene.add(dunes);

  // ---- footprints: small lit decals, each with its own height field (sole, tread, pushed-up rim)
  const PN = 220, W = 96, Hh = 160, ht = new Float32Array(W * Hh), nd = new Uint8Array(W * Hh * 4);
  for (let y = 0; y < Hh; y++) for (let x = 0; x < W; x++) {   // 0.24 x 0.40 m, toe toward +v
    const u = (x / (W - 1) - .5) * .24, v = (y / (Hh - 1) - .5) * .40, wob = .004 * sin(v * 90 + u * 60) + .003 * sin(u * 170 - v * 40);
    const hw = v > .0 ? .050 - .9 * max(0, v - .07) ** 2 * 3 : mix(.036, .040, sat(-v / .1)), sx = abs(u - .008 * smooth(-.02, .12, v)) / hw, ey = v > .07 ? (v - .07) / .082 : v < -.09 ? (-.09 - v) / .055 : 0, d = hypot(sx, max(0, ey)) + wob * 9;
    const arch = 1 - .38 * smooth(.055, .0, abs(v + .02)), tread = (v > .01 || v < -.075) ? .0022 * smooth(-.2, .5, sin(v * 420 + abs(u) * 130)) : 0;
    ht[y * W + x] = -(.019 * arch - tread) * smooth(1.08, .80, d) + .0060 * Math.exp(-(((d - 1.34) / .22) ** 2)) * (1 + .3 * sin(v * 50 + u * 40));
  }
  for (let y = 0; y < Hh; y++) for (let x = 0; x < W; x++) { const g = (a, b) => ht[min(Hh - 1, max(0, b)) * W + min(W - 1, max(0, a))], i = (y * W + x) * 4, dx = (g(x + 1, y) - g(x - 1, y)) / (2 * .24 / W), dy = (g(x, y + 1) - g(x, y - 1)) / (2 * .40 / Hh);
    nd[i] = 128 - 60 * max(-2, min(2, dx)); nd[i + 1] = 128 - 60 * max(-2, min(2, dy)); nd[i + 2] = 255 * sat(-g(x, y) / .019); const e = min(x, W - 1 - x) / 14, f = min(y, Hh - 1 - y) / 16; nd[i + 3] = 255 * smooth(0, 1, min(e, f)); }
  const nt = new THREE.DataTexture(nd, W, Hh); nt.magFilter = THREE.LinearFilter; nt.minFilter = THREE.LinearMipmapLinearFilter; nt.generateMipmaps = true; nt.anisotropy = 8; nt.needsUpdate = true;
  const pg = new THREE.PlaneGeometry(.24, .40, 3, 5); pg.rotateX(-PI / 2); pg.rotateY(PI); const born = new THREE.InstancedBufferAttribute(new Float32Array(PN * 2).fill(-1e6), 2); pg.setAttribute('born', born);
  const pm = new THREE.MeshStandardMaterial({ roughness: .95, side: THREE.DoubleSide, transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -4, polygonOffsetUnits: -8 });
  pm.onBeforeCompile = s => {
    s.uniforms.tP = { value: nt }; s.uniforms.uTime = uTime;
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec2 born;varying vec2 vB,vU,vP;varying vec3 vX,vZ;' + HGLSL)
      .replace('#include <project_vertex>', 'vU=uv;vB=born;vec4 w=instanceMatrix*vec4(transformed,1.);vP=w.xz;w.y=H(w.xz)+.004;vX=normalize(mat3(instanceMatrix)*vec3(-1.,0.,0.));vZ=normalize(mat3(instanceMatrix)*vec3(0.,0.,1.));vec4 mvPosition=viewMatrix*w;gl_Position=projectionMatrix*mvPosition;')
      .replace('#include <worldpos_vertex>', 'vec4 worldPosition=vec4(w.xyz,1.);');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nuniform sampler2D tP;uniform float uTime;varying vec2 vB,vU,vP;varying vec3 vX,vZ;' + HGLSL + NOISE + SAND)
      .replace('#include <map_fragment>', `vec4 t=texture2D(tP,vU);float age=uTime-vB.x,life=(1.-smoothstep(60.,170.,age))*smoothstep(0.,.10,age)*vB.y;diffuseColor.rgb=sandCol(vP)*(1.-.42*t.b);diffuseColor.a=t.a*life*(1.-smoothstep(28.,60.,length(vViewPosition)));`)
      .replace('#include <normal_fragment_maps>', `vec2 g=(t.rg*255.-128.)/60.;normal=normalize((viewMatrix*vec4(normalize(HN(vP)+vX*g.x+vZ*g.y),0.)).xyz);`);
  };
  const prints = new THREE.InstancedMesh(pg, pm, PN); prints.frustumCulled = false; prints.receiveShadow = true; scene.add(prints);
  let pi = 0; const M = new THREE.Matrix4(), Q = new THREE.Quaternion(), Y = new THREE.Vector3(0, 1, 0), One = new THREE.Vector3(1, 1, 1), P = new THREE.Vector3();
  function print(x, z, yaw, deep, right, size = 1) { M.compose(P.set(x + sin(yaw) * .045, height(x, z), z + cos(yaw) * .045), Q.setFromAxisAngle(Y, yaw), One.set(right ? -size : size, 1, size)); prints.setMatrixAt(pi, M); born.setXY(pi, uTime.value, deep); prints.instanceMatrix.needsUpdate = born.needsUpdate = true; pi = (pi + 1) % PN; }

  // ---- wind-blown sand: streaks hugging the surface, animated entirely on the GPU
  const SN = 2400, st = new THREE.InstancedBufferGeometry(); st.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0]), 3)); st.setIndex([0, 1, 2, 0, 2, 3]); const seed = new Float32Array(SN * 4).map(Math.random); st.setAttribute('seed', new THREE.InstancedBufferAttribute(seed, 4)); st.instanceCount = SN;
  const wv = `vec3(${WIND.toArray().map(v => v.toFixed(3))})`;
  const sm = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, uniforms: { uTime, uC }, vertexShader: `attribute vec4 seed;uniform float uTime;uniform vec2 uC;varying float a;varying vec2 q;${HGLSL}
    void main(){float B=34.;float gust=.65+.35*sin(uTime*.5+seed.z*2.);float sp=5.+7.*seed.w;vec2 w=${wv}.xz;vec2 p=seed.xy*B*2.+w*sp*uTime;p=mod(p-uC+B,2.*B)-B+uC;
     float hi=.02+pow(seed.z,5.)*1.7;p+=vec2(-w.y,w.x)*.25*sin(uTime*2.+seed.x*40.);vec3 c=vec3(p.x,H(p)+hi+.03*sin(uTime*5.+seed.y*60.),p.y);vec3 c2=vec3(p.x+w.x*.3,H(p+w*.3)+hi,p.y+w.y*.3);
     vec3 dir=normalize(c2-c),vw=normalize(cameraPosition-c),sd=normalize(cross(dir,vw));float D=distance(cameraPosition,c);float len=.05+.16*seed.w,wd=max(.0016,D*.00075);
     a=gust*(.12+.5*seed.x)*(1.-smoothstep(B*.5,B,length(p-uC)))*smoothstep(.4,1.6,D);q=position.xy;gl_Position=projectionMatrix*viewMatrix*vec4(c+dir*position.x*len+sd*position.y*wd,1.);}`,
    fragmentShader: `varying float a;varying vec2 q;void main(){float k=(1.-q.x*q.x)*(1.-q.y*q.y);gl_FragColor=vec4(vec3(1.25,.86,.52),a*k);
      #include <tonemapping_fragment>
      #include <colorspace_fragment>
    }` });
  const sm_ = new THREE.Mesh(st, sm); sm_.frustumCulled = false; scene.add(sm_);
  // low drifting dust sheets + puffs from footfalls share a soft sprite
  const cv = document.createElement('canvas'); cv.width = cv.height = 128; { const g = cv.getContext('2d'), im = g.createImageData(128, 128); for (let y = 0; y < 128; y++) for (let x = 0; x < 128; x++) { const r = hypot(x - 64, y - 64) / 64, nn = .6 + .25 * sin(x * .13 + 2 * sin(y * .07)) + .2 * sin(y * .19 + x * .05), i = (y * 128 + x) * 4; im.data[i] = im.data[i + 1] = im.data[i + 2] = 255; im.data[i + 3] = 255 * sat((1 - r) ** 1.6 * nn); } g.putImageData(im, 0, 0); }
  const soft = new THREE.CanvasTexture(cv), puffs = Array.from({ length: 36 }, () => { const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: soft, color: new THREE.Color(.95, .68, .43), transparent: true, opacity: 0, depthWrite: false, fog: false })); s.visible = false; s.userData = { t: 9 }; scene.add(s); return s; }); let pk = 0;
  function puff(x, z, k) { for (let i = 0; i < 3; i++) { const s = puffs[pk++ % puffs.length]; s.visible = true; s.userData = { t: 0, k, vx: WIND.x * (.5 + Math.random() * .7) + (Math.random() - .5) * .3, vz: WIND.z * (.5 + Math.random() * .7) + (Math.random() - .5) * .3, r: Math.random() * 6 }; s.position.set(x, height(x, z) + .05, z); } }

  // ---- weathered solids: noise colour, sand gathered on upward faces and near the ground
  const solid = (col, col2, o = {}) => { const m = new THREE.MeshStandardMaterial({ roughness: o.rough ?? .9, metalness: o.metal ?? 0, side: o.two ? THREE.DoubleSide : THREE.FrontSide });
    m.onBeforeCompile = s => { s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vW,vWN,vL;').replace('#include <fog_vertex>', `#include <fog_vertex>\n{vec4 w=vec4(transformed,1.);vec3 nn=objectNormal;\n#ifdef USE_INSTANCING\nw=instanceMatrix*w;nn=mat3(instanceMatrix)*nn;\n#endif\nvL=w.xyz;vW=(modelMatrix*w).xyz;vWN=normalize(mat3(modelMatrix)*nn);}`);
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vW,vWN,vL;' + HGLSL + NOISE + `float tri(vec3 p,vec3 n){n=abs(n);n/=n.x+n.y+n.z;return fbm(p.yz)*n.x+fbm(p.xz)*n.y+fbm(p.xy)*n.z;}`)
        .replace('#include <map_fragment>', `vec3 wn=normalize(vWN);if(!gl_FrontFacing)wn=-wn;float n1=tri(vW*.55,wn),n2=tri(vW*3.7,wn),n3=tri(vW*17.,wn);float bmp=n1*.6+n2*.3+n3*.12;vec3 c1=vec3(${col}),c2=vec3(${col2});diffuseColor.rgb=mix(c1,c2,smoothstep(.32,.62,n1*.6+n2*.4))*(.72+.55*n3);float crack=0.;${o.lines ?? ''}
         float gd=vW.y-H(vW.xz);float du=max(smoothstep(.45,.95,wn.y+.35*(n2-.5)),1.-smoothstep(0.,1.6,gd+1.4*(n2-.5)));diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.56,.37,.215)*(.85+.3*n3),du*${(o.dust ?? .85).toFixed(2)});`)
        .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\nroughnessFactor=mix(roughnessFactor+.35*(n2-.5),.97,du);').replace('#include <metalnessmap_fragment>', '#include <metalnessmap_fragment>\nmetalnessFactor*=1.-du;')
        .replace('#include <normal_fragment_maps>', `{float b=bmp*${(o.bump ?? .12).toFixed(3)}-crack*.05;vec3 dx=dFdx(-vViewPosition),dy=dFdy(-vViewPosition);vec3 r1=cross(dy,normal),r2=cross(normal,dx);float dt=dot(dx,r1);vec3 gr=sign(dt)*(dFdx(b)*r1+dFdy(b)*r2);normal=normalize(abs(dt)*normal-gr*(1.-smoothstep(60.,220.,length(vViewPosition))));}`); }; return m; };
  const stone = solid('.36,.25,.165', '.52,.37,.245', { bump: .16, lines: 'float cy=fract(vL.y/1.6+.01*n2);crack=1.-smoothstep(.008,.028,min(cy,1.-cy));float rx=fract((abs(wn.x)>.6?vL.z:vL.x)/2.7+.5*mod(floor(vL.y/1.6),2.));crack=max(crack,1.-smoothstep(.005,.016,min(rx,1.-rx)));diffuseColor.rgb*=1.-.55*crack;' });
  const rockM = solid('.24,.155,.10', '.42,.285,.18', { bump: .16, dust: .7 });
  const hullM = solid('.115,.11,.105', '.30,.155,.08', { metal: .55, rough: .62, two: true, bump: .05, dust: .8, lines: 'vec2 pc=vec2(vL.z/3.1,atan(vL.x,vL.y)*3.);vec2 pf=fract(pc);crack=1.-smoothstep(.006,.022,min(min(pf.x,1.-pf.x),min(pf.y,1.-pf.y)));diffuseColor.rgb*=(.82+.36*h21(floor(pc)))*(1.-.7*crack);' });
  const ironM = solid('.13,.115,.10', '.33,.15,.07', { metal: .5, rough: .7, two: true, bump: .05 });
  const colliders = [], solids = []; const block = (x, z, r) => colliders.push({ x, z, r });
  const add = (g, m) => { const o = new THREE.Mesh(g, m); o.castShadow = o.receiveShadow = true; scene.add(o); solids.push(o); return o; };
  const rnd = (s => () => { s = Math.imul(s ^ s >>> 15, 2246822519) + 1 | 0; return ((s ^ s >>> 13) >>> 0) / 4294967296; })(77);
  const box = (w, h, d, x, y, z, ry = 0, rx = 0, rz = 0, top = 1) => { const g = new THREE.BoxGeometry(w, h, d, 6, 10, 6), p = g.attributes.position; for (let i = 0; i < p.count; i++) { const t = p.getY(i) / h + .5, k = mix(1, top, t); p.setX(i, p.getX(i) * k + .05 * sin(p.getY(i) * 1.7 + p.getZ(i))); p.setZ(i, p.getZ(i) * k + .05 * sin(p.getY(i) * 1.3 + p.getX(i) * 2)); } g.computeVertexNormals(); g.applyMatrix4(new THREE.Matrix4().makeRotationFromEuler(new THREE.Euler(rx, ry, rz))); g.translate(x, y, z); return g; };
  const place = (o, x, z, y = 0, ry = 0) => { o.position.set(x, height(x, z) + y, z); o.rotation.y = ry; return o; };
  const blockLocal = (o, x, z, r) => { const v = new THREE.Vector3(x, 0, z).applyAxisAngle(Y, o.rotation.y); block(o.position.x + v.x, o.position.z + v.z, r); };
  { // ruins: a processional gate, broken colonnade, fallen blocks
    const g = [box(9, 38, 9, -13, 15, 0, 0, 0, 0, .74), box(9, 38, 9, 13, 15, 0, 0, 0, 0, .74), box(33, 5.5, 8, 0, 33.4, 0), box(36, 2.2, 9, 0, 37, 0), box(5, 24, 5, -30, 8, 4, .1, 0, .10, .66)], cols = [];
    for (const s of [-1, 1]) for (let i = 0; i < 6; i++) { const hh = [15, 15, 8, 15, 5, 11][(i + (s > 0 ? 2 : 0)) % 6], z = -14 - i * 8.5, r = 1.55, c = new THREE.CylinderGeometry(r * .84, r, hh, 28, 8), p = c.attributes.position; for (let k = 0; k < p.count; k++) { const a = Math.atan2(p.getX(k), p.getZ(k)), f = 1 - .05 * abs(sin(a * 9)); p.setX(k, p.getX(k) * f); p.setZ(k, p.getZ(k) * f); if (hh < 14 && p.getY(k) > hh * .45) p.setY(k, p.getY(k) + 1.3 * sin(a * 2 + i) + .5 * sin(a * 5)); } c.computeVertexNormals(); c.translate(s * 9, hh / 2 - 2, z); g.push(c); cols.push([s * 9, z, 1.9]); if (hh > 14) g.push(box(4.2, 1.3, 4.2, s * 9, hh - 1.4, z)); }
    for (let i = 0; i < 22; i++) { const x = (rnd() - .5) * 46, z = -rnd() * 66, s = .7 + rnd() * 1.9; if (abs(x) < 4.5) continue; g.push(box(s * 1.5, s, s, x, s * .12, z, rnd() * 6, rnd() * .6, rnd() * .6)); cols.push([x, z, s * .95]); }
    const fallen = new THREE.CylinderGeometry(1.4, 1.5, 12, 28, 6); fallen.rotateZ(PI / 2 - .06); fallen.rotateY(.5); fallen.translate(-17, .5, -30); g.push(fallen); for (let i = -2; i <= 2; i++) cols.push([-17 + i * 2.5 * cos(.5), -30 - i * 2.5 * sin(.5), 1.7]);
    const o = place(add(mergeGeometries(g.map(q => q.index ? q.toNonIndexed() : q)), stone), 42, 176, -.6, PI - .35 + PI); cols.forEach(c => blockLocal(o, ...c)); for (const s of [-1, 1]) for (const z of [-2, 2]) for (const x of [-2, 2]) blockLocal(o, s * 13 + x, z, 3.4); blockLocal(o, -30, 4, 3.4);
  }
  { // the wreck: a torn hull with exposed ribs, buried nose-first
    const L = 74, R = 8.5, seg = 72, rad = 56, pos = [], idx = [], prof = t => (t < .3 ? Math.sqrt(sin(t / .3 * PI / 2)) : 1 - .16 * smooth(.6, 1, t));
    for (let i = 0; i <= seg; i++) for (let j = 0; j <= rad; j++) { const t = i / seg, a = j / rad * PI * 2, r = R * prof(max(t, .002)) * (1 + .035 * sin(a * 3 + t * 7)); const dent = 1 - .10 * smooth(.5, 1, sin(t * 19 + 1) * sin(a * 2.3 + 1)); pos.push(sin(a) * r * 1.18 * dent, cos(a) * r * .86 * dent, (t - .5) * L); }
    for (let i = 0; i < seg; i++) for (let j = 0; j < rad; j++) { const t = (i + .5) / seg, a = (j + .5) / rad * PI * 2, jag = .16 * sin(j * 2.1) + .10 * sin(j * 5.3 + i * .7); if (t > .80 + jag * .6 && !(j % 14 < 2 && t < .93)) continue; if (abs(t - .56 + .05 * sin(j * 1.7)) < .095 && a > .35 + .12 * sin(i * 2.3) && a < 2.05 + .2 * sin(i * 1.9)) continue; const k = i * (rad + 1) + j; idx.push(k, k + 1, k + rad + 1, k + 1, k + rad + 2, k + rad + 1); }
    const hull = new THREE.BufferGeometry(); hull.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); hull.setIndex(idx); hull.computeVertexNormals();
    const G = new THREE.Group(), H1 = new THREE.Mesh(hull, hullM), parts = []; G.add(H1);
    for (let i = 0; i < 11; i++) { const t = .46 + i * .052, r = R * prof(t) * .97, g = new THREE.TorusGeometry(r, .26, 8, 60, PI * (i > 8 ? 1.35 : 2)); g.scale(1.18, .86, 1); if (i > 8) g.rotateZ(2.4 + i); g.translate(0, 0, (t - .5) * L); parts.push(g); }
    for (let i = 0; i < 10; i++) { const a = i / 10 * PI * 2, g = new THREE.CylinderGeometry(.13, .13, L * .50, 6); g.rotateX(PI / 2); g.translate(sin(a) * R * 1.12, cos(a) * R * .81, L * .22); parts.push(g); }
    for (const [x, y] of [[-7.5, -1], [7.5, -1], [0, 6.2]]) { const pts = [[1.5, 0], [2.1, 1], [2.3, 4], [1.6, 6.5], [2.2, 8], [3.1, 10.5]].map(p => new THREE.Vector2(...p)), g = new THREE.LatheGeometry(pts, 32); g.rotateX(PI / 2); g.translate(x * 1.25, y * 1.1, L * .19); parts.push(g); }
    const fin = box(1, 17, 13, 0, 13, 6, 0, -.35, 0, .45), fin2 = box(22, .9, 11, 15, -1, 8, .32, 0, .05, .8); parts.push(fin, fin2); G.add(new THREE.Mesh(mergeGeometries(parts.map(q => { q = q.index ? q.toNonIndexed() : q; return q; })), ironM));
    G.traverse(o => { if (o.isMesh) o.castShadow = o.receiveShadow = true; }); place(G, -74, 92, 2.4); G.rotation.set(-.10, 2.15, .20, 'YXZ'); scene.add(G); G.updateMatrixWorld();
    G.children.forEach(o => solids.push(o));   // hollow: he can walk in through the torn side
  }
  { // buried machinery scattered between them
    const kit = [() => { const g = [new THREE.TorusGeometry(2.6, .42, 10, 48)]; for (let i = 0; i < 18; i++) { const t = box(.7, .8, .9, 0, 3.1, 0); t.rotateZ(i / 18 * PI * 2); g.push(t); } for (let i = 0; i < 5; i++) { const t = box(.34, 2.6, .4, 0, 1.3, 0); t.rotateZ(i / 5 * PI * 2); g.push(t); } return g; },
      () => { const g = [new THREE.CylinderGeometry(1.3, 1.3, 7, 28, 1, true)]; for (const y of [-3.2, -1, 1.2, 3.3]) { const t = new THREE.TorusGeometry(1.34, .13, 8, 32); t.rotateX(PI / 2); t.translate(0, y, 0); g.push(t); } return g; },
      () => { const g = [box(3, 2.6, 6, 0, 0, 0)]; for (let i = -5; i <= 5; i++) g.push(box(3.14, 2.5, .16, 0, 0, i * .53)); return g; },
      () => { const pts = []; for (let i = 0; i <= 12; i++) pts.push(new THREE.Vector2(i / 12 * 3.6, (i / 12) ** 2 * 1.3)); const d = new THREE.LatheGeometry(pts, 36), m = new THREE.CylinderGeometry(.1, .16, 3, 8); m.translate(0, 1.5, 0); return [d, m, new THREE.SphereGeometry(.3, 12, 8).translate(0, 3, 0)]; }];
    [[0, 9, 17, .7, .3, .2, 1.5], [1, -16, 34, .4, 1.25, .3, 1.2], [2, 21, 46, -.1, .25, .22, 2.4], [3, -26, 58, .2, .7, -.5, 2.6], [0, 14, 84, .4, .9, .4, 2.0], [1, 33, 104, .2, 1.4, 1.1, 2], [2, -40, 40, .1, -.2, .3, 2.6], [3, 4, 128, .3, .9, .3, 2.6]].forEach(([k, x, z, y, rx, rz, r]) => { const o = place(add(mergeGeometries(kit[k]().map(q => q.index ? q.toNonIndexed() : q)), ironM), x, z, y); o.rotation.set(rx, rnd() * 6, rz); block(x, z, r); });
  }
  { // wind-worn rocks
    const mk = s => { const g = new THREE.IcosahedronGeometry(1, 5), p = g.attributes.position, v = new THREE.Vector3(); for (let i = 0; i < p.count; i++) { v.fromBufferAttribute(p, i); const f = 1 + .26 * sin(v.x * 2.3 + s) * sin(v.y * 2.9 + s * 2) + .13 * sin(v.z * 5.1 + s * 3 + v.x * 3) + .05 * sin(v.y * 13 + v.x * 7 + s); const st = 1 - .05 * (abs(sin(v.y * 9 + s))); v.multiplyScalar(f * st); p.setXYZ(i, v.x, v.y * .66, v.z); } g.computeVertexNormals(); return g; };
    for (let k = 0; k < 3; k++) { const N = 90, o = new THREE.InstancedMesh(mk(k * 2.1 + 1), rockM, N); for (let i = 0; i < N; i++) { const cl = floor(rnd() * 14), ca = cl * 2.4, cr = 14 + cl * 15, sc = i % 30 === 0 ? 1 + rnd() * 1.2 : .05 + rnd() ** 3 * .6; let x = sin(ca) * cr + (rnd() - .5) * 17, z = 30 + cos(ca) * cr + (rnd() - .5) * 17; if (hypot(x, z) < 5) x += 9; if (padDist(x, z) < 4 + sc) { x += 34; z -= 12; } M.compose(P.set(x, height(x, z) - sc * .18, z), Q.setFromEuler(new THREE.Euler(rnd() * .5, rnd() * 6.3, rnd() * .5)), One.set(sc * (.8 + rnd() * .5), sc * (.7 + rnd() * .5), sc)); o.setMatrixAt(i, M); if (sc > .3) block(x, z, sc * 1.05); } o.castShadow = o.receiveShadow = true; o.frustumCulled = false; scene.add(o); }
  }
  One.set(1, 1, 1);
  const flora = plants(scene, { height, padDist, uTime, colliders, solid, solids, smooth });
  // ---- exact hits against the static meshes
  scene.updateMatrixWorld(true); const ray = new THREE.Raycaster(); for (const o of solids) { o.geometry.computeBoundingSphere(); o.geometry.computeBoundsTree(); o.computeBoundingSphere?.(); } ray.firstHitOnly = true; const _m = new THREE.Matrix3();
  function hit(from, dir, far) { ray.set(from, dir); ray.near = 0; ray.far = far; let best = null; for (const o of solids) { const r = []; o.raycast(ray, r); for (const h of r) if (!best || h.distance < best.d) { best = { d: h.distance, n: h.face.normal, o: h.object, i: h.instanceId }; } } if (best) { { const mw = best.i === undefined ? best.o.matrixWorld : new THREE.Matrix4().fromArray(best.o.instanceMatrix.array, best.i * 16).premultiply(best.o.matrixWorld); best.n = best.n.clone().applyNormalMatrix(_m.getNormalMatrix(mw)); } if (best.n.dot(dir) > 0) best.n.negate(); } return best; }
  const snap = new THREE.Vector3();
  return { detail: 1, indoors: false, colliders, solids, hit, print, puff, sun, sky, skyMat, dunes, resolve: null, update(dt, p) {
    sm_.visible = !this.indoors;
    flora(p, this.detail); uTime.value += dt; uC.value.set(p.x, p.z);
    snap.copy(p).multiplyScalar(4).round().divideScalar(4); sun.target.position.copy(snap); sun.position.copy(snap).addScaledVector(SUN, 130);
    for (const s of puffs) if (s.visible) { const u = s.userData; u.t += dt; const a = u.t / .9; if (a > 1) { s.visible = false; continue; } s.position.x += u.vx * dt; s.position.z += u.vz * dt; s.position.y += (.22 - .12 * a) * dt; s.scale.setScalar((.10 + .55 * a) * (.7 + .5 * u.k)); s.material.opacity = .30 * u.k * (1 - a) * smooth(0, .12, a); s.material.rotation = u.r + a; }
  } };
}
