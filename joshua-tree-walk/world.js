// The desert: one height function shared by GPU and CPU, sky, dust, footprints, wreck and ruins
import { ROAD } from './lite.js';
import * as THREE from 'three';
import { mix, sat, smooth } from './num.js';
export { smooth };
import { LITE, wear, shadowOf, frame } from './plain.js';
import { computeBoundsTree, acceleratedRaycast } from 'three-mesh-bvh';
import { plants } from './plants.js';
import { groundMap, graniteSkin, ranges, underSky, GROUND_GLSL, skins } from './rocks.js';
import { WIND, WIND_GLSL, windAt, windUniforms, tickWind } from './wind.js'; export { WIND };
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
THREE.BufferGeometry.prototype.computeBoundsTree = computeBoundsTree; THREE.Mesh.prototype.raycast = acceleratedRaycast;
const { sin, cos, PI, abs, min, max, hypot, floor } = Math;
export const SUN = new THREE.Vector3(.845, .60, -.53).normalize();   // the low eastern sun, 31 degrees up

// ---- where the house stands the sand is levelled, and indoors the floor is whatever house.js says it is
export const HOME = { x: 2, z: -26, x0: -11.6, z0: -7.6, x1: 7.8, z1: 6.2, y: 0 };
let floorAt = null, floorK = 1; export const setFloor = f => { floorAt = f; };
export const padDist = (x, z) => hypot(max(HOME.x + HOME.x0 - x, 0, x - HOME.x - HOME.x1), max(HOME.z + HOME.z0 - z, 0, z - HOME.z - HOME.z1));
let peaks = null;
export function height(x, z) { const d = padDist(x, z); if (d > 9) { const y = dune(x, z); return peaks && hypot(x, z - 60) > 324 ? max(y, peaks(x, z)) : y; } const k = smooth(1, 9, d), g = HOME.y + (dune(x, z) - HOME.y) * k, f = d < .1 && floorAt ? floorAt(x, z) : null; return f === null ? g : g + (f - g) * floorK; }
function dune(x, z) {
  const a = x * .024 + 1.25 * sin(z * .0135 + .7) + .5 * sin(x * .017 - z * .021), c = .5 + .5 * sin(a + .35 * sin(a));
  return 3.2 * c * c * (.62 + .38 * sin(z * .009 + x * .004 + 1.)) + .9 * sin(x * .045 + z * .03 + 1.2 * sin(z * .02)) + .28 * sin(x * .13 + .8 * sin(z * .09)) * sin(z * .11);
}
HOME.y = dune(HOME.x, HOME.z);
const TRACK = { x: 13, z: -19.6, at: t => -19.6 + 3.2 * sin(t * .045) - .10 * t, f: t => `(-19.6+3.2*sin(${t}*.045)-.10*${t})`, d: t => `(.144*cos(${t}*.045)-.10)` };
export const onTrack = (x, z) => { const t = x - TRACK.x; return t > -2 && t < 175 && abs(z - TRACK.at(max(0, t))) < 1.5; };
const LEAN = -SUN.y * SUN.z / SUN.x;   // how a line that runs north to south climbs in the light's own picture
const F_ = v => v.toFixed(5), HGLSL = `
float H0(vec2 p){float x=p.x,z=p.y;float a=x*.024+1.25*sin(z*.0135+.7)+.5*sin(x*.017-z*.021);float c=.5+.5*sin(a+.35*sin(a));
 return 3.2*c*c*(.62+.38*sin(z*.009+x*.004+1.))+.9*sin(x*.045+z*.03+1.2*sin(z*.02))+.28*sin(x*.13+.8*sin(z*.09))*sin(z*.11);}
float H(vec2 p){vec2 q=max(max(vec2(${F_(HOME.x + HOME.x0)},${F_(HOME.z + HOME.z0)})-p,p-vec2(${F_(HOME.x + HOME.x1)},${F_(HOME.z + HOME.z1)})),0.);float d=length(q);return d>9.?H0(p):mix(${F_(HOME.y)},H0(p),smoothstep(1.,9.,d));}
vec3 HN(vec2 p){float e=.12;return normalize(vec3(H(p-vec2(e,0.))-H(p+vec2(e,0.)),2.*e,H(p-vec2(0.,e))-H(p+vec2(0.,e))));}`;
export function normalAt(x, z, out) { const e = .15; return out.set(height(x - e, z) - height(x + e, z), 2 * e, height(x, z - e) - height(x, z + e)).normalize(); }
const NOISE = `
float h21(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
float vn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h21(i),h21(i+vec2(1,0)),f.x),mix(h21(i+vec2(0,1)),h21(i+vec2(1,1)),f.x),f.y);}
float fbm(vec2 p){float s=0.,a=.5;for(int i=0;i<4;i++){s+=a*vn(p);p=p*2.03+17.1;a*=.5;}return s;}`;
// The grain comes from one picture of grit (rocks.js), laid on twice, turned and in another size, so nothing repeats; a few bigger pebbles are drawn one by one
const SAND = `const mat2 R1=mat2(.80,.60,-.60,.80),R2=mat2(.34,.94,-.94,.34),R3=mat2(-.52,.854,-.854,-.52);uniform sampler2D tD,tN;vec4 gD=vec4(.5);vec4 cS=vec4(.5),cL=vec4(.5);void clouds(vec2 p){cS=texture2D(tN,p*.075);cL=texture2D(tN,(R2*p*.045+vec2(5.52,6.))*.125);}vec2 gS=vec2(0.);
void grit(vec2 p){vec4 a=texture2D(tD,R1*p*.91),b=texture2D(tD,R3*p*.63+.37);float w=smoothstep(.36,.64,vn(p*.8+9.));gD=mix(a,b,w);gS=mix((a.rg-.5)*R1,(b.rg-.5)*R3,w)*1.45;gS*=min(1.,.32/max(length(gS),1e-4));}
vec4 litter(vec2 p){vec4 r=vec4(0.);const float c=.23;vec2 q=R1*p/c+7.3,i=floor(q),f=fract(q)-.5;float h=h21(i+3.7),t=h21(i+9.1);if(h<.69||h<.993-.30*smoothstep(.70,.88,vn(p*.55+4.))*smoothstep(.3,.7,vn(p*1.9)))return r;f-=vec2(h21(i+1.3),h21(i+5.9))*.5-.25;float a=t*6.28;f=mat2(cos(a),sin(a),-sin(a),cos(a))*f;f.y*=1.25+t*.6;f+=(vn(q*6.)-.5)*.05;float s=mix(.04,.13,fract(h*37.)*fract(h*37.)),d=length(f)/s;float m=1.-smoothstep(.8,1.05,d);r.xy=m*normalize(f+1e-4)*d*.9;r.z=m;r.w=t;return r;}
vec3 sandCol(vec2 p){vec3 c=mix(vec3(.76,.47,.155),vec3(.92,.60,.215),smoothstep(.3,.7,cS.b));c=mix(c,vec3(.94,.63,.24),.35*smoothstep(.45,.8,cL.a));c*=.90+.20*vn(R2*p*2.3+5.)*vn(R1*p*.8);
 float t=gD.a;c*=.74+.46*t;c=mix(c,vec3(.33,.235,.155),.62*smoothstep(.27,.16,t));return mix(c,vec3(.95,.80,.58),.30*smoothstep(.80,.92,t));}`;
// how far a spot is from the outer walls of the house, and from the slab before the door (house metres)
const BLOCKS = [[-.07, -4.67, 6.67, 3.47], [-5.07, -5.07, .07, 5.67], [-9.67, -1.67, -4.93, 5.07], [-9.47, -7.07, -4.93, -1.6], [-10.97, -1.67, -9.4, .67]], SLAB = [6.672, .32, 7.90, 2.98], DISCS = [[8.45, 1.55], [9.15, 1.85], [9.85, 1.62]];
const YARD = `float bx(vec2 q,vec4 b){return length(max(max(b.xy-q,q-b.zw),0.));}
float wallD(vec2 q){return ${BLOCKS.reduce((a, b) => { const t = `bx(q,vec4(${b.map(F_).join()}))`; return a ? `min(${a},${t})` : t; }, '')};}
float slabD(vec2 q){float d=bx(q,vec4(${SLAB.map(F_).join()}));${DISCS.map(d => `d=min(d,max(0.,length(q-vec2(${d.map(F_).join()}))-.29));`).join('')}return d;}
// the car comes and goes the same way: two ruts, pressed flat, with what is left of the tread. xy the slope, z how deep in a rut
vec3 ruts(vec2 p){float t=p.x-${F_(TRACK.x)};vec3 o=vec3(0.);if(t<-3.||t>170.)return o;float zc=${TRACK.f('t')},dz=${TRACK.d('t')},n=inversesqrt(1.+dz*dz),d=(p.y-zc)*n,s=t/n;if(abs(d)>2.2)return o;vec2 nn=vec2(-dz,1.)*n,tt=vec2(1.,dz)*n;
 for(int k=0;k<2;k++){float sh=k==0?0.:.42*sin(s*.11+1.)+.10,e=d-sh+.10*(vn(vec2(s*.35,3.+float(k)*9.))-.5),q=abs(e)-.72,sg=sign(e);if(abs(q)>.3)continue;float w=(k==0?1.:.5)*smoothstep(-2.5,3.,t)*(.35+.65*smoothstep(.25,.6,vn(vec2(s*.5+float(k)*7.,sg*3.))));
  float in_=smoothstep(.125,.085,abs(q));float wall=-sign(q)*smoothstep(.055,.085,abs(q))*smoothstep(.15,.11,abs(q))*.34+sign(q)*smoothstep(.12,.15,abs(q))*smoothstep(.24,.17,abs(q))*.13;o.xy+=nn*sg*wall*w;
  float l=sin(s*92.+sg*abs(q)*44.+(q>0.?1.6:0.))*in_*smoothstep(.0,.02,abs(q));o.xy+=tt*l*.17*w*smoothstep(.35,.6,vn(vec2(s*.9,sg*5.+float(k))));o.z=max(o.z,in_*w);}return o;}`;

const uTime = { value: 0 }; export const uniforms = { uTime };
if (!LITE) {
THREE.ShaderChunk.fog_pars_vertex = '#ifdef USE_FOG\nvarying float vFogDepth;varying vec3 vFogDir;\n#endif';
THREE.ShaderChunk.fog_vertex = '#ifdef USE_FOG\nvFogDepth=-mvPosition.z;vFogDir=(vec4(mvPosition.xyz,0.)*viewMatrix).xyz;\n#endif';
THREE.ShaderChunk.fog_pars_fragment = `#ifdef USE_FOG
uniform vec3 fogColor;uniform float fogDensity;varying float vFogDepth;varying vec3 vFogDir;
vec3 dustCol(vec3 d){float s=max(dot(d,vec3(${SUN.toArray().map(v => v.toFixed(4))})),0.);return fogColor*(.80+.25*s+vec3(1.515,1.192,.75)*(.13*pow(s,5.)+.16*pow(s,42.)));}
#endif`;
// By day the haze is laid on before the exposure, like the sky behind it, or far things turn into a grey veil when the eye opens indoors. In the dream dusk it lies on top of the finished picture
// shadow edges: sixteen texels under one smooth hill of weights (a cubic spline), so an edge that lies askew runs clean
{ const c = THREE.ShaderChunk, k = c.shadowmap_pars_fragment, i = k.indexOf('vec2 texelSize', k.indexOf('SHADOWMAP_TYPE_PCF_SOFT')), j = k.indexOf('#elif defined( SHADOWMAP_TYPE_VSM )', i); if (i > 0 && j > i) c.shadowmap_pars_fragment = k.slice(0, i) + `vec2 q_ = shadowCoord.xy * shadowMapSize - .5, f = fract( q_ ), g_ = 1. - f, b_ = ( floor( q_ ) - .5 ) / shadowMapSize;
			vec4 wx = vec4( g_.x * g_.x * g_.x, 4. - 6. * f.x * f.x + 3. * f.x * f.x * f.x, 4. - 6. * g_.x * g_.x + 3. * g_.x * g_.x * g_.x, f.x * f.x * f.x ) / 6., wy = vec4( g_.y * g_.y * g_.y, 4. - 6. * f.y * f.y + 3. * f.y * f.y * f.y, 4. - 6. * g_.y * g_.y + 3. * g_.y * g_.y * g_.y, f.y * f.y * f.y ) / 6.;
			shadow = 0.; for ( int y = 0; y < 4; y ++ ) for ( int x = 0; x < 4; x ++ ) shadow += wx[ x ] * wy[ y ] * texture2DCompare( shadowMap, b_ + vec2( float( x ), float( y ) ) / shadowMapSize, shadowCoord.z );

		` + k.slice(j); }
const HAZE = `float L=length(vFogDir);vec3 d=vFogDir/L;float hy=cameraPosition.y+vFogDir.y*.5;float k=fogDensity*(1.+.9*exp(-max(hy-2.,0.)*.12)),dream=smoothstep(.0022,.0031,fogDensity);float x=L*k*mix(.62,1.,dream);x*=mix(.40+.58*smoothstep(.45,2.0,x),1.,dream);`;
if (!THREE.ShaderChunk.tonemapping_fragment.includes('vFogDir')) THREE.ShaderChunk.tonemapping_fragment = `#ifdef USE_FOG\n{${HAZE}gl_FragColor.rgb=mix(gl_FragColor.rgb,dustCol(d),1.-exp(-x*(1.-dream)));}\n#endif\n` + THREE.ShaderChunk.tonemapping_fragment;
THREE.ShaderChunk.fog_fragment = `#ifdef USE_FOG\nif(fogDensity>.0022){${HAZE}gl_FragColor.rgb=mix(gl_FragColor.rgb,dustCol(d),1.-exp(-x*dream));}\n#endif`;
}

// ---- A frame is up to three pictures: what throws shadows ('sun'), the mirror ('glass') and the eye ('eye'). Before each everybody who signed up with on() is asked with that view and leaves out
// what it cannot show; after the last one they are asked with null and put everything back. The shadows are only drawn again when something that throws one has moved.
//   v.sees(x, y, z, r)     can a ball there be in the picture?          v.through(...)  the same for things outdoors, which from indoors show only through a window or an open door
//   v.throws(x, y, z, r)   sun only: is it in the light, and can its shadow fall into the picture?      v.e the eye, v.doors null under the open sky, else a list of openings
//   watch(f)               f(false): 0 nothing of mine has moved since f(true), 1 a little (wind), 2 it moves
function createViews(scene, renderer, sun) {
  const subs = [], eyes = [], sm = renderer.shadowMap, plain = sm.render, M = new THREE.Matrix4(), X = new THREE.Vector3(), Y = new THREE.Vector3(), U = new THREE.Vector3(0, 1, 0), last = { e: new THREE.Vector3(1e9, 0, 0), f: new THREE.Vector3(), l: 0, map: null, t: 0, open: true }; let tick = 0, on = false;
  const make = kind => { const p = new Float64Array(16), v = { kind, e: new THREE.Vector3(), f: new THREE.Vector3(), p, doors: null, sharp: 1, cam: null,
    sees(x, y, z, r) { for (let i = 0; i < 16; i += 4) if (p[i] * x + p[i + 1] * y + p[i + 2] * z + p[i + 3] < -r) return false; return true; },
    through(x, y, z, r) { if (!v.sees(x, y, z, r)) return false; if (!v.doors) return true; for (const d of v.doors) { const q = d.p; let ok = true; for (let i = 0; i < q.length; i += 4) if (q[i] * x + q[i + 1] * y + q[i + 2] * z + q[i + 3] < -r) { ok = false; break; } if (ok) return true; } return false; },
    aim(cam) { v.cam = cam; cam.updateMatrixWorld(); v.e.setFromMatrixPosition(cam.matrixWorld); cam.getWorldDirection(v.f); const m = M.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse).elements; for (let i = 0; i < 4; i++) { const r = i >> 1, s = i & 1 ? -1 : 1, a = m[3] + s * m[r], b = m[7] + s * m[4 + r], c = m[11] + s * m[8 + r], l = hypot(a, b, c); p[i * 4] = a / l; p[i * 4 + 1] = b / l; p[i * 4 + 2] = c / l; p[i * 4 + 3] = (m[15] + s * m[12 + r]) / l; }
      v.sharp = kind === 'glass' ? eye.sharp * .8 : min(1.25, max(.35, abs(cam.projectionMatrix.elements[5]) * renderer.domElement.height / 2 / 1272)); v.doors = V.openings?.(v) ?? null; return v; } }; return v; };
  const eye = make('eye'), glass = make('glass'), light = { kind: 'sun', e: eye.e, doors: null, sharp: 1, throws(x, y, z, r) {
    const c = sun.shadow.camera, dx = x - sun.target.position.x, dy = y - sun.target.position.y, dz = z - sun.target.position.z; if (abs(dx * X.x + dy * X.y + dz * X.z) > c.right + r || abs(dx * Y.x + dy * Y.y + dz * Y.z + (c.near === 60 ? LEAN * (dx * X.x + dy * X.y + dz * X.z) : 0)) > c.top + 1.06 * r) return false;
    if (!eye.doors) { const L = (2 * r + 2.5) / SUN.y, p = eye.p, R = r + .6 + .1 * hypot(x - eye.e.x, z - eye.e.z); for (let i = 0; i < 16; i += 4) { const q = p[i] * x + p[i + 1] * y + p[i + 2] * z + p[i + 3]; if (q < -R && q - L * (p[i] * SUN.x + p[i + 1] * SUN.y + p[i + 2] * SUN.z) < -R) return false; } return true; }
    const f = HOME.y + .05, L = (y + r - f) / SUN.y; let t0 = 0, t1 = L; for (const [o, d, a, b] of [[x, -SUN.x, HOME.x + HOME.x0 - r, HOME.x + HOME.x1 + r], [z, -SUN.z, HOME.z + HOME.z0 - r, HOME.z + HOME.z1 + r]]) { let p = (a - o) / d, q = (b - o) / d; if (p > q) [p, q] = [q, p]; t0 = max(t0, p); t1 = min(t1, q); } return t0 <= t1; } };   // from indoors only what stands between the sun and the house
  const ask = (v, again = false) => { V.now = v; for (const f of subs) f(v, again); };
  X.crossVectors(U, SUN).normalize(); Y.crossVectors(SUN, X);
  sm.render = function (lights, sc, cam) { if (!on || sc !== scene || !lights.length || !sm.needsUpdate) return plain.call(sm, lights, sc, cam); ask(light); plain.call(sm, lights, sc, cam); for (const f of eyes) f(true); last.e.copy(eye.e); last.f.copy(eye.f); last.l = sun.shadow.camera.right; last.map = sun.shadow.map; last.t = tick; last.open = !eye.doors; V.drawn++; ask(eye, true); };
  const V = { now: null, eye, glass, light, openings: null, restless: true, pace: 2, rest: 1, drawn: 0, on(f) { subs.push(f); }, watch(f) { eyes.push(f); },
    // how many frames a shadow may wait that only sways (pace) or walks (rest)
    draw(cam, all = false) {
      eye.aim(cam); tick++; ask(eye); sm.autoUpdate = false; const age = tick - last.t, s = sun.shadow; let need = all || V.restless || !s.map || s.map !== last.map || s.camera.right !== last.l || !eye.doors !== last.open || age > 40 || (last.open && (last.e.distanceToSquared(eye.e) > .16 || last.f.dot(eye.f) < .9976));
      if (!need && age >= V.rest) { let m = 0; for (const f of eyes) m = max(m, f(false)); need = m > 1 || m === 1 && age >= V.pace; } if (need && age < V.rest && !all && s.map === last.map && s.camera.right === last.l) need = false; if (LITE && need && !all && age < 60 && s.map && s.map === last.map && s.camera.right === last.l && V.glassy?.(cam)) need = false; if (need) sm.needsUpdate = true;
      on = true; try { renderer.render(scene, cam); } finally { on = false; sm.needsUpdate = false; ask(null); } },
    reflect(cam, f) { glass.aim(cam); if (!on) return f(); const was = V.now; ask(glass); try { f(); } finally { ask(was ?? eye, true); } } };
  return V;
}

// ---- the light road: the same sand, stone and sky with one or two pictures and what a corner of a triangle can work out (plain.js)
const SX = SUN.x / hypot(SUN.x, SUN.z), SZ = SUN.z / hypot(SUN.x, SUN.z);
function plainSand(m, ground, uC, uCool) { return wear(m, {}, { uC, uCool, ...ground.uniforms, tD: { value: skins.grit }, tN: { value: skins.cloud } }, 'sand', {
  VP: 'uniform vec2 uC;uniform vec3 uCool;uniform vec4 uLive;varying vec2 vP;varying vec3 vG;' + HGLSL, VN: 'vec2 sp=position.xz+uC;objectNormal=HN(sp);', VT: 'transformed=vec3(sp.x,H(sp)-60.*smoothstep(335.,378.,length(sp-vec2(0.,60.))),sp.y);',
  VE: 'amb*=uCool;vP=sp;vG=vec3(wp.y,1.-smoothstep(uLive.z,uLive.w,distance(sp,uLive.xy)),distance(wp.xyz,cameraPosition));', FP: 'uniform sampler2D tG,tD,tN;uniform vec3 uG;varying vec2 vP;varying vec3 vG;', FA: `{vec4 k=texture2D(tN,vP*.047),e=texture2D(tD,vP*.79),gm=texture2D(tG,(vP-uG.xy)*uG.z);a=mix(vec3(.76,.47,.155),vec3(.92,.60,.215),smoothstep(.3,.7,k.b));a=mix(a,vec3(.94,.63,.24),.35*smoothstep(.45,.8,k.a))*.95*(.74+.46*e.a);
   lit=mix(smoothstep(-.32,.26,vG.x-gm.r)*(1.-.88*gm.b),1.,vG.y);float up=max(0.,gm.g-vG.x-.12);amb*=(1.-.50*gm.a)/(1.+.45*up);a*=1.-.22*gm.a;
   float w=(vP.x*.93-vP.y*.36+.20*sin(vP.y*1.1+vP.x*.4)+1.1*k.r)*50.,r=cos(w)*.30*smoothstep(.36,.60,k.a)*(1.-smoothstep(5.,17.,vG.z)),n=1.-smoothstep(5.,26.,vG.z);vec2 g=-(e.rg-.5)*(1.1*n+.2)-vec2(.93,-.36)*r-(k.rg-.5)*.5;amb*=clamp(1.+1.3*dot(g,vec2(${SX.toFixed(3)},${SZ.toFixed(3)})),.6,1.35);N=normalize(N+vec3(g.x,0.,g.y));}` }); }
function plainPrints(m, nt, uCool) { return wear(m, {}, { uCool, tP: { value: nt }, uTime, tD: { value: skins.grit }, tN: { value: skins.cloud } }, 'print', {
  VP: 'uniform vec3 uCool;uniform float uTime;attribute vec2 born;varying vec2 vU,vP;varying float vA;varying vec3 vX,vZ;' + HGLSL, VT: 'vec4 pw=instanceMatrix*vec4(transformed,1.);transformed.y+=H(pw.xz)+.004-pw.y;vX=normalize(mat3(instanceMatrix)*vec3(-1.,0.,0.));vZ=normalize(mat3(instanceMatrix)*vec3(0.,0.,1.));',
  VE: 'amb*=uCool;vN=HN(wp.xz);vP=wp.xz;vU=uv;float age=uTime-born.x;vA=(1.-smoothstep(60.,170.,age))*smoothstep(0.,.10,age)*born.y*(1.-smoothstep(28.,60.,length(mvPosition.xyz)));', FP: 'uniform sampler2D tP,tD,tN;varying vec2 vU,vP;varying float vA;varying vec3 vX,vZ;',
  FA: 'N=vN;{vec4 p=texture2D(tP,vU),k=texture2D(tN,vP*.047);float e=texture2D(tD,vP*.79).a;a=mix(vec3(.76,.47,.155),vec3(.92,.60,.215),smoothstep(.3,.7,k.b));a=mix(a,vec3(.94,.63,.24),.35*smoothstep(.45,.8,k.a))*.95*(.74+.46*e)*(1.-.42*p.b);vec2 g=(p.rg*255.-128.)/60.;N=normalize(vN+vX*g.x+vZ*g.y);alpha=p.a*vA;}' }); }
function plainSolid(m, col, col2, dust) { return wear(m, {}, { uA: { value: new THREE.Vector3(...col.split(',').map(Number)) }, uB: { value: new THREE.Vector3(...col2.split(',').map(Number)) }, uDust: { value: dust }, tS: { value: skins.stone } }, 'solid', {
  VP: 'varying vec4 vL;' + HGLSL, VE: 'vL=vec4(position,max(smoothstep(.45,.95,vN.y),1.-smoothstep(0.,1.6,wp.y-H(wp.xz))));', FP: 'uniform sampler2D tS;uniform vec3 uA,uB;uniform float uDust;varying vec4 vL;',
  FA: '{vec2 q=vec2(vL.x+vL.z,vL.y+.35*(vL.x-vL.z));float n=texture2D(tS,q*.11).a,e=texture2D(tS,q*.53).a;a=mix(uA,uB,smoothstep(.32,.62,n))*(.60+.75*e);a=mix(a,vec3(.56,.37,.215)*(.8+.4*e),smoothstep(.2,.8,vL.w+.5*(n-.5))*uDust);}' }); }
function plainSky(m, S) { m.uniforms.tN = { value: skins.cloud }; m.vertexShader = `varying vec3 d;varying vec3 vC,vH;uniform vec3 uFog,uC,uZ;uniform float uMood,uDawn;void main(){d=position;vec3 v=normalize(position);float y=v.y,s=max(dot(v,vec3(${S})),0.);vH=uFog*(.80+.25*s+vec3(1.515,1.192,.75)*.13*pow(s,5.));vec3 c=mix(vH,vec3(.105,.28,.67),smoothstep(-.02,.26,y));c=mix(c,vec3(.028,.115,.43),smoothstep(.12,.68,y));c+=vec3(1.,.74,.46)*.22*pow(s,9.);
   vec3 n=mix(vH,uZ,smoothstep(0.,mix(.26,.42,uDawn),y));n=mix(n,mix(uC*.012+uZ*.16+vec3(.002,.004,.014),uZ*.72,uDawn),smoothstep(.10,.80,y));vC=mix(c,n,uMood);vec4 p=projectionMatrix*mat4(mat3(modelViewMatrix))*vec4(position,1.);gl_Position=p.xyww;}`;
  m.fragmentShader = `varying vec3 d;varying vec3 vC,vH;uniform sampler2D tN;uniform float uTime,uMood,uDawn,uEye;uniform vec3 uFog,uC;
   void main(){vec3 v=normalize(d);float y=v.y,s=max(dot(v,vec3(${S})),0.);vec3 c=vC;if(y<0.){c=mix(vH,mix(vec3(.98,.58,.24),uC*.11+vec3(.055,.045,.05),uMood),1.-smoothstep(-.25,0.,y));}else{
    vec4 k=texture2D(tN,v.xz/(y+.20)*vec2(.12,.20)+uTime*.0006);float cl=smoothstep(.50,.78,k.b*.6+k.a*.4)*smoothstep(.03,.16,y)*(1.-smoothstep(.2,.62,y));c=mix(c,mix(vec3(.95,.72,.52)*(.7+.9*s*s*s),uC*.3+vec3(.022,.014,.032),uMood),.42*cl);
    if(s>.80){float p=pow(s,42.);c+=(uFog*vec3(1.515,1.192,.75)*.16*p*(1.-smoothstep(0.,.25,y))+vec3(.60,.444,.276)*pow(s,60.)+vec3(3.2,1.8,.8)*pow(s,1400.)+vec3(30.,17.,8.)*smoothstep(.99985,.99994,s))*(1.-uMood);
     if(uMood>.002){float A=acos(min(s,1.)),q=max(A-.058,0.),D=smoothstep(.0605,.0555,A);vec3 o=uC*.75+vec3(.42,.36,.30),e=c+o*(1.7*exp(-q*46.)+.34*exp(-q*9.));e=mix(e,uC*.012+.004,D)+(vec3(1.)+o)*2.4*exp(-pow((A-.058)*340.,2.))+vec3(9.,6.2,3.6)*D*smoothstep(.3,1.,uDawn);c=mix(c,e,uMood);}}
    if(uMood>.002){vec3 q=v*90.,e=floor(q);float h=fract(sin(dot(e,vec3(12.98,78.23,37.7)))*4375.85);if(h>.965){float r=length(q-e-.3-.4*fract(h*vec3(311.,77.,913.)));c+=(.5+.9*fract(h*511.))*smoothstep(.17,0.,r)*(.72+.28*sin(uTime*(1.+3.*fract(h*77.))+h*900.))*smoothstep(.02,.18,y)*uMood*(1.-.85*uDawn)*1.6;}c+=(uC*.07+vec3(.03,.03,.05))*k.r*uMood*smoothstep(.05,.35,y)*(1.-.8*uDawn);}}
    gl_FragColor=vec4(c*mix(uEye,1.,uMood),1.);
    #include <tonemapping_fragment>
    #include <colorspace_fragment>
   }`; }

export function createWorld(scene, renderer) {
  scene.fog = new THREE.FogExp2(new THREE.Color(.66, .57, .47), .0021);
  const S = SUN.toArray().map(v => v.toFixed(4)).join();
  const skyMat = new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, fog: false, uniforms: { uDisc: { value: 1 }, uWarm: { value: 0 }, uTime, uFog: { value: scene.fog.color }, uMood: { value: 0 }, uC: { value: new THREE.Vector3(1, .3, .2) }, uZ: { value: new THREE.Vector3(.12, .05, .07) }, uDawn: { value: 0 }, uFill: { value: 1 }, uEye: { value: 1 } }, vertexShader: 'varying vec3 d;void main(){d=position;vec4 p=projectionMatrix*mat4(mat3(modelViewMatrix))*vec4(position,1.);gl_Position=p.xyww;}',
    fragmentShader: `varying vec3 d;uniform float uDisc,uWarm,uTime,uMood,uDawn,uFill,uEye;uniform vec3 uFog,uC,uZ;${NOISE}
    float h31(vec3 p){p=fract(p*vec3(.1031,.1030,.0973));p+=dot(p,p.yxz+33.33);return fract((p.x+p.y)*p.z);}
    // the dream sky of a fight: the feeling's own colour at the horizon, night above it, stars, and the sun behind a dark moon
    vec3 dusk(vec3 v,float s,vec3 hz){float y=v.y;vec3 c=mix(hz,uZ,smoothstep(0.,mix(.26,.42,uDawn),y));c=mix(c,mix(uC*.012+uZ*.16+vec3(.002,.004,.014),uZ*.72,uDawn),smoothstep(.10,.80,y));
     float lane=exp(-pow(dot(v,normalize(vec3(.55,.42,.40)))*3.2,2.)),dust=fbm(v.xz*4.2+v.y*6.+3.);c+=(uC*.10+vec3(.05,.05,.085))*lane*smoothstep(.30,.85,dust)*smoothstep(.05,.35,y)*(1.-.8*uDawn);
     float st=0.;for(int i=0;i<2;i++){vec3 q=v*(i==0?64.:130.),e=floor(q);float h=h31(e+float(i)*7.);if(h>(i==0?.978:.968)){vec3 o=vec3(h31(e+3.1),h31(e+5.7),h31(e+9.2))*.5+.25;float r=length(q-e-o);st+=(i==0?2.6:1.)*(.35+.65*fract(h*311.))*smoothstep(i==0?.13:.17,.0,r)*(.72+.28*sin(uTime*(1.+3.*fract(h*77.))+h*900.));}}c+=mix(vec3(1.),uC*.6+.55,.35)*st*smoothstep(.02,.18,y)*uDisc*1.6*(1.-.85*uDawn);
     float cl=fbm(v.xz/(y+.13)*vec2(.75,1.5)+vec2(uTime*.004,2.))*smoothstep(.02,.12,y)*(1.-smoothstep(.22,.55,y));c=mix(c,uC*(.17+.8*pow(s,4.))+vec3(.022,.014,.032),.55*smoothstep(.40,.78,cl*1.25));
     float a=acos(min(s,1.)),R=.058,ry=fbm(vec2(atan(v.y-${SUN.y.toFixed(4)},dot(v,vec3(${(SUN.z / hypot(SUN.x, SUN.z)).toFixed(4)},0.,${(-SUN.x / hypot(SUN.x, SUN.z)).toFixed(4)})))*3.,a*5.-uTime*.02));vec3 cor=uC*.75+vec3(.42,.36,.30);c+=cor*(1.7*exp(-max(a-R,0.)*46.)+.42*exp(-max(a-R,0.)*9.)*(.35+1.3*ry))*uDisc;
     float dsk=smoothstep(R+.0025,R-.0025,a);c=mix(c,uC*.012+.004,dsk*uDisc);c+=(vec3(1.)+cor)*2.4*exp(-pow((a-R)*340.,2.))*uDisc;c+=vec3(9.,6.2,3.6)*dsk*smoothstep(.3,1.,uDawn)*uDisc;return c;}
    void main(){vec3 v=normalize(d);float y=v.y,s=max(dot(v,vec3(${S})),0.);
     vec3 hz=uFog*(.80+.25*s+vec3(1.515,1.192,.75)*(.13*pow(s,5.)+.16*pow(s,42.)));
     vec3 zen=vec3(.028,.115,.43),midc=vec3(.105,.28,.67);vec3 c=mix(hz,midc,smoothstep(-.02,.26,y));c=mix(c,zen,smoothstep(.12,.68,y));
     c+=vec3(1.,.74,.46)*(.22*pow(s,9.)+.60*pow(s,60.));
     float ca=atan(v.x,v.z),cb=smoothstep(2.3,3.1416,abs(ca))*.5,cd=ca-sign(ca)*6.28319,cl=fbm(vec2(ca*2.2+3.,y*17.+ca));if(cb>0.)cl=mix(cl,fbm(vec2(cd*2.2+3.,y*17.+cd)),cb);/* the two ends meet */cl*=smoothstep(.03,.16,y)*(1.-smoothstep(.2,.62,y));c=mix(c,vec3(.95,.72,.52)*(.7+.9*pow(s,3.)),.42*smoothstep(.48,.78,cl*1.25));
     c+=uDisc*(vec3(30.,17.,8.)*smoothstep(.99985,.99994,s)+vec3(3.2,1.8,.8)*pow(s,1400.));
     if(uMood>.002)c=mix(c,dusk(v,s,hz),uMood);
     if(y<0.){c=mix(hz,mix(vec3(.98,.58,.24),uC*.11+vec3(.055,.045,.05),uMood),(1.-smoothstep(-.25,0.,y)));}
     gl_FragColor=vec4(c*uFill*mix(uEye,1.,uMood)*mix(vec3(1.),vec3(1.06,1.,.90),uWarm*(1.-uMood)),1.);
     #include <tonemapping_fragment>
     #include <colorspace_fragment>
    }` });
  const sky = new THREE.Mesh(new THREE.SphereGeometry(1, LITE ? 32 : 48, LITE ? 28 : 32), skyMat); sky.frustumCulled = false; sky.renderOrder = LITE ? 1000 : -1; scene.add(sky);
  const es = Object.assign(new THREE.Scene(), { background: {} }), /* closed all round: three.js need not paint (and build a shader for) a backdrop each time */ em = skyMat.clone(); em.uniforms.uDisc.value = 0; em.uniforms.uWarm.value = 1; em.toneMapped = false; if (LITE) plainSky(skyMat, S); { const b = new THREE.Mesh(new THREE.SphereGeometry(1, 48, 32), em); b.frustumCulled = false; es.add(b); }
  const pmrem = new THREE.PMREMGenerator(renderer), dayEnv = pmrem.fromScene(es, 0, .05, 5, { size: ROAD.env }), atlas = () => { const t = new THREE.WebGLRenderTarget(dayEnv.width, dayEnv.height, { type: THREE.HalfFloatType, format: THREE.RGBAFormat, colorSpace: THREE.LinearSRGBColorSpace, magFilter: THREE.LinearFilter, minFilter: THREE.LinearFilter, generateMipmaps: false, depthBuffer: false }); t.texture.mapping = THREE.CubeUVReflectionMapping; t.texture.name = 'PMREM.live'; return t; };
  const live = atlas(); let snapEnv = null, newEnv = null; const bm = new THREE.ShaderMaterial({ depthTest: false, depthWrite: false, toneMapped: false, blending: THREE.NoBlending, uniforms: { a: { value: null }, b: { value: null }, k: { value: 1 } }, vertexShader: 'varying vec2 u;void main(){u=uv;gl_Position=vec4(position.xy,0.,1.);}', fragmentShader: 'varying vec2 u;uniform sampler2D a,b;uniform float k;void main(){gl_FragColor=mix(texture2D(a,u),texture2D(b,u),k);}' }), bq = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), bm), bc = new THREE.Camera(); bq.frustumCulled = false;
  const blend = (a, b, k, to) => { const rt = renderer.getRenderTarget(), sh = renderer.shadowMap.autoUpdate; bm.uniforms.a.value = a.texture; bm.uniforms.b.value = b.texture; bm.uniforms.k.value = k; renderer.shadowMap.autoUpdate = false; renderer.setRenderTarget(to); renderer.render(bq, bc); renderer.setRenderTarget(rt); renderer.shadowMap.autoUpdate = sh; };
  const tidy = () => pmrem._pingPongRenderTarget?.dispose();   /* its shaders stay, its picture need not */ tidy(); blend(dayEnv, dayEnv, 1, live); scene.environment = live.texture; scene.environmentIntensity = 1.0;
  const sun = new THREE.DirectionalLight(new THREE.Color(1, .72, .29), 13); sun.castShadow = true; const q = innerWidth < 800 ? 2048 : 4096; sun.shadow.mapSize.set(q, q); const c = sun.shadow.camera; c.left = c.bottom = -20; c.right = c.top = 20; c.near = 60; c.far = 200; sun.shadow.bias = -.00011; sun.shadow.normalBias = .012; sun.shadow.radius = 2.5; scene.add(sun, sun.target); shadowOf(sun);
  // the shadow picture leans a little, so that the edge of the roof falls on the wall as a line and not as a saw
  const plainP = c.updateProjectionMatrix; c.updateProjectionMatrix = function () { plainP.call(this); if (this.near !== 60) return; this.projectionMatrix.elements[1] = LEAN * this.projectionMatrix.elements[5]; this.projectionMatrixInverse.copy(this.projectionMatrix).invert(); }; c.updateProjectionMatrix();
  const views = createViews(scene, renderer, sun);

  // ---- mood(k, colour, secs, dawn, look): 0 is the ordinary day, 1 the dream dusk in that colour (linear r, g, b); dawn 0..1 lets the hidden sun through.
  // look { z, hz, sun, si }: colours for the sky overhead, the horizon and the light on the sand, and its strength
  const tint = new THREE.Vector3(1, 1, 1), su = skyMat.uniforms, DAY = { m: 0, d: 0, c: [1, .3, .2], fog: [.66, .57, .47], fd: .0021, sun: [1, .72, .29], si: 13, t: [1, 1, 1], z: [.12, .05, .07] }, cp = o => ({ ...o, c: [...o.c], z: [...o.z], fog: [...o.fog], sun: [...o.sun], t: [...o.t] }); let eye = [1, 1, 1], now = cp(DAY), was = now, aim = DAY, mk = 1, ms = 1, skyKey = ''; const SHADE = [.77, .57, .51], SAND_SHADE = [1.09, .765, .69];
  const lay = () => { su.uMood.value = now.m; su.uDawn.value = now.d; su.uC.value.fromArray(now.c); su.uZ.value.fromArray(now.z); scene.fog.color.setRGB(...now.fog); scene.fog.density = now.fd; sun.color.setRGB(...now.sun.map((v, i) => v * eye[i])); sun.intensity = now.si; tint.fromArray(now.t); uShade.value.set(...SHADE.map(v => v + (1 - v) * now.m)); uCool.value.set(...SAND_SHADE.map(v => v + (1 - v) * now.m)); };
  const glow = new THREE.PointLight(0xffffff, 0, 16, 1.6); scene.add(glow);   // always there, so no material is ever recompiled for it
  function mood(k, colour, secs = 0, dawn = 0, look = null) {
    const c = colour ? (colour.isColor ? colour.toArray() : [...colour]) : [...now.c], lum = c[0] * .3 + c[1] * .55 + c[2] * .15, deep = c.map(v => max(.1 * lum, lum + (v - lum) * (.92 + .75 * min(...c) / max(...c, 1e-3)))), top = max(...deep, 1e-3), n = deep.map(v => v / top),   /* pale colours a little deeper than they are, or the dusk is only grey */ f = [.022, .020, .036], pale = [1, .90, .92], T = k <= 0 ? { ...cp(DAY), c: n } : { m: k, d: dawn, c: n, fog: n.map((v, i) => mix(DAY.fog[i], v * (.085 + .39 * dawn) + f[i], k)), fd: mix(DAY.fd, .0032, k), sun: n.map((v, i) => mix(DAY.sun[i], v * .26 + pale[i] * .74, k)), si: mix(DAY.si, 2.6 + 1.2 * dawn, k), t: n.map(v => mix(1, v * .32 + .16, k)) };
    T.z = look?.z ? [...look.z] : n.map((v, i) => v * .105 + [.018, .018, .052][i]); if (look && k > 0) { if (look.hz) T.fog = look.hz.map((v, i) => mix(DAY.fog[i], v, k)); if (look.sun) T.sun = look.sun.map((v, i) => mix(DAY.sun[i], v, k)); if (look.si) T.si = mix(DAY.si, look.si, k); }
    const key = T.m + [...T.c, ...T.z, ...T.fog].map(v => v.toFixed(2)).join() + dawn; was = cp(now); aim = T; mk = secs > 0 ? 0 : 1; ms = max(.01, secs);
    if (key !== skyKey || k <= 0) { skyKey = key; snapEnv ??= atlas(); blend(live, live, 1, snapEnv); if (newEnv) { newEnv.dispose(); newEnv = null; }
      if (k > 0) { const e = em.uniforms, fog = new THREE.Color(...T.fog); e.uFog.value = fog; e.uMood.value = k; e.uC.value.fromArray(T.c); e.uZ.value.fromArray(T.z); e.uFill.value = mix(1, 1.6 + dawn * .15, k); newEnv = pmrem.fromScene(es, 0, .05, 5, { size: ROAD.env }); tidy(); } }
    if (mk === 1) { now = cp(T); lay(); blend(newEnv ?? dayEnv, newEnv ?? dayEnv, 1, live); }
  }
  function slide(dt) { if (mk >= 1) return; mk = min(1, mk + dt / ms); const k = mk * mk * (3 - 2 * mk), a = was, b = aim, L = (x, y, o) => { for (let i = 0; i < 3; i++) o[i] = mix(x[i], y[i], k); }; now.m = mix(a.m, b.m, k); now.d = mix(a.d, b.d, k); now.fd = mix(a.fd, b.fd, k); now.si = mix(a.si, b.si, k); L(a.c, b.c, now.c); L(a.z, b.z, now.z); L(a.fog, b.fog, now.fog); L(a.sun, b.sun, now.sun); L(a.t, b.t, now.t); lay(); blend(snapEnv, newEnv ?? dayEnv, k, live); if (mk >= 1 && b.m <= 0 && newEnv) { newEnv.dispose(); newEnv = null; skyKey = ''; } }

  const n = ROAD.dunes, gp = new Float32Array(n * n * 3), gi = new (n > 255 ? Uint32Array : Uint16Array)((n - 1) * (n - 1) * 12);
  for (let j = 0, k = 0; j < n; j++) for (let i = 0; i < n; i++) { const w = t => { const s = t * 2 - 1; return Math.sign(s) * (abs(s) * 32.2 + 760 * abs(s) ** 5); }; gp[k++] = w(i / (n - 1)); gp[k++] = 0; gp[k++] = w(j / (n - 1)); }
  // the squares lie in the index as slices of a cake, twice round, so that whatever way one looks is one piece of it; the middle is a mesh of its own
  const NS = 128, NEAR = 16, cake = Array.from({ length: NS }, () => []), middle = []; for (let j = 0; j < n - 1; j++) for (let i = 0; i < n - 1; i++) { const a = j * n + i, x0 = gp[a * 3], x1 = gp[a * 3 + 3], z0 = gp[a * 3 + 2], z1 = gp[(a + n) * 3 + 2]; (min(hypot(x0, z0), hypot(x1, z0), hypot(x0, z1), hypot(x1, z1)) < NEAR ? middle : cake[floor((Math.atan2((x0 + x1) / 2, (z0 + z1) / 2) / (2 * PI) + 1) * NS) % NS]).push(a, a + n, a + 1, a + 1, a + n, a + n + 1); }
  const cut = [0]; { let k = 0; for (let t = 0; t < 2; t++) for (const c of cake) { gi.set(c, k); k += c.length; cut.push(k); } }
  const gg = new THREE.BufferGeometry(); gg.setAttribute('position', new THREE.BufferAttribute(gp, 3)); gg.setAttribute('normal', new THREE.BufferAttribute(new Float32Array(n * n * 3).map((_, i) => i % 3 === 1 ? 1 : 0), 3)); gg.setIndex(new THREE.BufferAttribute(gi, 1));
  const uShade = { value: new THREE.Vector3(...SHADE) }, uCool = { value: new THREE.Vector3(...SAND_SHADE) };   // shaded sand reads as cool sand, not as slate
  const ground = groundMap(SUN); ground.uniforms.uShade = uShade;
  const uC = { value: new THREE.Vector2() }, sandMat = new THREE.MeshStandardMaterial({ roughness: .95, metalness: 0 }); sandMat.defines = { ...sandMat.defines, GROUND: 1 };
  if (LITE) plainSand(sandMat, ground, uC, uCool);
  sandMat.onBeforeCompile = s => {
    s.uniforms.uC = uC; s.uniforms.uTime = uTime; Object.assign(s.uniforms, ground.uniforms, { uShade: uCool, tT: { value: skins.trodden }, tD: { value: skins.grit }, tN: { value: skins.cloud }, tV: { value: skins.gravel } }); underSky(s); s.fragmentShader = s.fragmentShader.replace('vDirectionalShadowCoord[ i ] )', 'vDirectionalShadowCoord[ i ]+fray )').replace('#include <common>', '#include <common>\nvec4 fray=vec4(0.);');
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nuniform vec2 uC;varying vec2 vP;' + HGLSL).replace('#include <begin_vertex>', 'vP=position.xz+uC;vec3 transformed=vec3(vP.x,H(vP)-60.*smoothstep(335.,378.,length(vP-vec2(0.,60.))),vP.y);').replace('#include <beginnormal_vertex>', 'vec3 objectNormal=HN(position.xz+uC);');
    s.fragmentShader = s.fragmentShader.replace('#include <shadowmap_pars_fragment>', '#include <shadowmap_pars_fragment>\n' + GROUND_GLSL).replace('#include <common>', '#include <common>\nvarying vec2 vP;uniform float uTime;uniform vec3 uShade;vec3 tilt=vec3(0.);vec4 peb=vec4(0.);float tk=0.,sA=1.,r0_=0.,ripA=0.;uniform sampler2D tT,tV;vec3 rut=vec3(0.);vec4 gv=vec4(0.);float gk=0.,foot=1.;' + HGLSL + NOISE + SAND + YARD + `

      // where the two of them walk day after day: from the door over the stepping stones into the yard, to the bench, and out in two directions
      float seg(vec2 p,vec2 a,vec2 b){p-=a;b-=a;return length(p-b*clamp(dot(p,b)/dot(b,b),0.,1.));}
      float walk(vec2 p){p-=vec2(${F_(HOME.x)},${F_(HOME.z)});float f=1.-smoothstep(12.,30.,length(p-vec2(8.,1.6)));if(f<=0.)return 0.;float d=min(min(min(seg(p,vec2(7.,1.7),vec2(10.8,1.75)),seg(p,vec2(8.,1.),vec2(8.05,-2.4))),min(seg(p,vec2(10.8,1.75),vec2(15.,4.6)),seg(p,vec2(15.,4.6),vec2(30.,8.)))),min(seg(p,vec2(10.6,1.6),vec2(12.6,-4.)),seg(p,vec2(12.6,-4.),vec2(20.,-15.))));return f*(1.-smoothstep(.35,1.75,d+1.3*(vn(p*.9)-.5)));}
      float ridge(float t){t=fract(t);return t<.68?smoothstep(0.,.68,t):1.-smoothstep(.68,1.,t);}
      // wind ripples: two trains of different spacing that take turns, so the lines crowd, spread, fork and end
      float rip(vec2 p){float w=p.x*.93-p.y*.36+.20*sin(p.y*1.1+p.x*.4)+.08*sin(p.y*3.3+1.3)+.62*vn(p*.47)+.16*vn(p*1.7+3.),n=vn(p*vec2(.62,.9)+9.);return mix(ridge(w/.112),ridge(w/.205+.31*sin(p.y*.9)),smoothstep(.40,.62,n))*smoothstep(.12,.42,vn(p*vec2(.83,.55)+21.));}
      float trod(vec2 p){vec2 q=max(max(vec2(${F_(HOME.x + HOME.x0)},${F_(HOME.z + HOME.z0)})-p,p-vec2(${F_(HOME.x + HOME.x1)},${F_(HOME.z + HOME.z1)})),0.);return smoothstep(1.8,4.6,length(q)+.9*vn(p*.8));}`)
      .replace('#include <map_fragment>', `grit(vP);clouds(vP);diffuseColor.rgb=sandCol(vP);{float D=length(vViewPosition),wy=cameraPosition.y-(vec4(vViewPosition,0.)*viewMatrix).y;vec4 gm=texture2D(tG,(vP-uG.xy)*uG.z);
        gLive=liveBox(vP);gSun=mix(smoothstep(-.32,.26,wy-gm.r)*(1.-.88*gm.b),1.,gLive);float up_=max(0.,gm.g-wy-.12);sA=(1.-.50*gm.a)/(1.+.45*up_);diffuseColor.rgb*=mix(vec3(1.),vec3(.74,.68,.62),.85*gm.a*(.55+.9*gD.a)*(1.-smoothstep(0.,.15,up_)));if(D<34.)tk=max(walk(vP),.5*(1.-trod(vP)))*(1.-smoothstep(20.,34.,D));diffuseColor.rgb*=mix(vec3(1.),vec3(.90,.885,.89),.8*tk);rut=ruts(vP);diffuseColor.rgb*=1.-.13*rut.z;tk*=1.-rut.z;
        // gravel: a bed along the walls that frays out into single stones
        vec2 hq=vP-vec2(${F_(HOME.x)},${F_(HOME.z)});float wd=wallD(hq),sd=slabD(hq),m=1.15*(1.-smoothstep(.22,.95,wd+.42*(vn(vP*2.1)-.5)+.16*(vn(vP*7.)-.5)));
        if(m>.02){gv=texture2D(tV,R2*vP*.83);gk=smoothstep(0.,.16,m*1.12-1.02+gv.b)*(1.-.75*rut.z);vec3 sc=mix(mix(vec3(.42,.30,.19),vec3(.64,.48,.31),gv.a),mix(vec3(.44,.36,.28),vec3(.64,.54,.42),gv.a),smoothstep(.4,.6,vn(vP*21.)));diffuseColor.rgb=mix(diffuseColor.rgb,sc*(.60+.52*gv.b),gk*.92);}
        foot=(1.-.42*exp(-wd*1.5)*step(1e-4,wd))*(1.-.45*exp(-sd*20.)*step(1e-4,sd));foot=mix(foot,1.,.55*gk);sA*=foot;
        if(D<16.){float k=1.-smoothstep(9.,16.,D);peb=litter(vP)*k*(1.-gk);diffuseColor.rgb=mix(diffuseColor.rgb,mix(vec3(.40,.31,.21),vec3(.66,.52,.35),peb.w)*(.72+.5*gD.a),peb.z);}}`)
      .replace('#include <lights_fragment_maps>', `#include <lights_fragment_maps>
       iblIrradiance=mix(iblIrradiance,vec3(dot(iblIrradiance,vec3(.45,.45,.1))),.9*max(peb.z,.8*gk));radiance*=uShade*sA*(1.-.8*max(peb.z,gk));iblIrradiance=(iblIrradiance*mix(uShade,vec3(dot(uShade,vec3(.3,.55,.15)))*vec3(1.09,.99,.89),max(gk,peb.z))*sA+dot(iblIrradiance,vec3(.30,.55,.15))*(1.-sA)*vec3(.46,.34,.25))*mix(1.,.80+.32*r0_,ripA)*clamp(1.+4.6*dot(tilt,vec3(${(SUN.x / hypot(SUN.x, SUN.z)).toFixed(3)},0.,${(SUN.z / hypot(SUN.x, SUN.z)).toFixed(3)})),.50,1.45);`)   // what stands about takes some of the sky and gives back a little warm light. The ripples go on in the shadow
      .replace('#include <normal_fragment_maps>', `{float D=length(vViewPosition);vec3 N=HN(vP);float e=.012;float wash=smoothstep(.46,.62,cL.b);float A=.0050*wash*mix(.45,1.,trod(vP))*(1.-tk)*(1.-gk)*(1.-smoothstep(0.,.3,rut.z))*smoothstep(.36,.56,cS.a)*(1.-smoothstep(9.,42.,D))*(1.-smoothstep(.10,.40,fwidth(vP.x*.93-vP.y*.36)/.125));
        float r0=rip(vP);r0_=r0;ripA=A/.0050;vec3 g=vec3(r0-rip(vP+vec2(e,0.)),0.,r0-rip(vP+vec2(0.,e)))*A/e;
        fray.xy=vec2(gS.x+gS.y,gS.x-gS.y+.3*(r0-.4)*ripA)*(1.-smoothstep(5.,14.,D))*.0007;tilt=g;float near=1.-smoothstep(6.,26.,D);g+=vec3(-gS.x,0.,-gS.y)*(.75*near+.15)*(1.-gk);if(gk>0.){vec2 q=(gv.rg-.5)*R2*2.2;q*=gk*min(1.,.62/max(length(q),1e-4));g-=vec3(q.x,0.,q.y)*(1.-smoothstep(5.,22.,D));tilt-=vec3(q.x,0.,q.y)*.20;}g-=vec3(rut.x,0.,rut.y);tilt-=vec3(rut.x,0.,rut.y)*.35;
        vec2 m0=cS.rg-.5;g-=vec3(m0.x,0.,m0.y)*.50*(1.-smoothstep(70.,220.,D));tilt+=.35*(g-tilt);if(tk>.01){vec4 t0=texture2D(tT,vP*.25),t1=texture2D(tT,R1*vP*.31+.37);vec2 q=(t0.rg-.5)+.8*(t1.rg-.5)*R1;g-=vec3(q.x,0.,q.y)*1.55*tk;tilt-=vec3(q.x,0.,q.y)*.45*tk;diffuseColor.rgb*=1.-tk*(.42-.21*(t0.b+t1.b));}g+=vec3(peb.x,0.,peb.y)*.38;tilt+=vec3(peb.x,0.,peb.y)*.06;
        diffuseColor.rgb*=mix(1.,.965+.05*r0,A/.0050);normal=normalize((viewMatrix*vec4(normalize(N+g),0.)).xyz);}`);
  };
  const dunes = new THREE.Mesh(gg, sandMat); dunes.receiveShadow = true; dunes.frustumCulled = false; scene.add(dunes);
  // the light road: what stands in front is drawn first, so hardly a pixel is worked out twice
  if (LITE) { dunes.renderOrder = 20; renderer.setOpaqueSort((a, b) => a.groupOrder - b.groupOrder || a.renderOrder - b.renderOrder || a.z - b.z || a.id - b.id); }
  { const g = new THREE.BufferGeometry(); g.setAttribute('position', gg.attributes.position); g.setAttribute('normal', gg.attributes.normal); g.setIndex(new THREE.BufferAttribute(new Uint32Array(middle), 1)); const m = new THREE.Mesh(g, sandMat); m.receiveShadow = true; m.frustumCulled = false; m.name = 'dunes near'; if (LITE) m.renderOrder = 19; dunes.name = 'dunes'; dunes.add(m); }
  // where a shoe stands, the sand gives way: a low uneven wall round each sole (uSole in light.js: heel, toe, how firmly they stand)
  { const D_ = [-.016, -.004, .004, .012, .024, .040, .060], NA_ = 11, at = [], ix = []; for (let f = 0; f < 4; f++) { const o = at.length / 4, n = (NA_ + 1) * 2, w = D_.length; for (let e = 0; e < 2; e++) for (let i = 0; i <= NA_; i++) for (const d of D_) at.push((e ? -.5 : .5) * PI + i / NA_ * PI, d, f, e); for (let i = 0; i < n; i++) for (let k = 0; k < w - 1; k++) { const a = o + i * w + k, b = o + (i + 1) % n * w + k; ix.push(a, b, a + 1, a + 1, b, b + 1); } }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(new Float32Array(at.length / 4 * 3), 3)); g.setAttribute('normal', g.attributes.position); g.setAttribute('rim', new THREE.Float32BufferAttribute(at, 4)); g.setIndex(ix); const m = new THREE.MeshStandardMaterial({ roughness: .95, metalness: 0, side: THREE.DoubleSide }); m.defines = { ...m.defines, GROUND: 1, RIM: 1 }; m.customProgramCacheKey = () => 'sand rim';
    m.onBeforeCompile = s => { sandMat.onBeforeCompile(s); s.uniforms.uSole ??= THREE.ShaderLib.physical.uniforms.uSole;
      s.vertexShader = s.vertexShader.replace('uniform vec2 uC;', 'uniform vec2 uC;uniform vec4 uSole[8];attribute vec4 rim;varying vec3 vRim;' + NOISE + YARD.split('// the car')[0]).replace('vec3 objectNormal=HN(position.xz+uC);', `int f=int(rim.z+.5)*2;vec4 A=uSole[f],B=uSole[f+1];vec2 e=B.xz-A.xz;e/=max(length(e),1e-3);vec2 o=e*cos(rim.x)+vec2(-e.y,e.x)*sin(rim.x);vec2 c0=mix(A.xz,B.xz,rim.w);float d=rim.y;vP=c0+o*(A.w*mix(1.,1.22,rim.w)+d);float n=vn(vP*31.);vP+=o*max(d,0.)*(n-.35)*.9;
        float hs=H(vP),w=B.w*(1.-smoothstep(.02,.04,abs(A.y-hs)))*smoothstep(.0,.05,slabD(vP-vec2(${F_(HOME.x)},${F_(HOME.z)})))*(.55+.8*n);float up=smoothstep(-.016,.004,d),dn=1.-smoothstep(.004,.060,d);vRim=vec3(-.017*w*6.*clamp((d-.004)/.056,0.,1.)*clamp((.060-d)/.056,0.,1.)/.056*o,B.w);vec3 objectNormal=HN(vP);`)
        .replace(/vP=position\.xz\+uC;vec3 transformed=[^\n]*?vP\.y\);/, 'vec3 transformed=vec3(vP.x,hs+.017*w*up*dn-.004*smoothstep(.03,.06,d)-(B.w>.02?0.:1.),vP.y);');
      s.fragmentShader = s.fragmentShader.replace('varying vec2 vP;', 'varying vec2 vP;varying vec3 vRim;').replace('normal=normalize((viewMatrix*vec4(normalize(N+g)', 'g-=vec3(vRim.x,0.,vRim.y);normal=normalize((viewMatrix*vec4(normalize(N+g)'); };
    const r = new THREE.Mesh(g, m); r.name = 'dunes rim'; r.receiveShadow = true; r.frustumCulled = false; if (!LITE) dunes.add(r); }
  // only the slices of the wide sand that lie in the picture
  const edge = (p, a, b, f, o) => { const x = p[a + 1] * p[b + 2] - p[a + 2] * p[b + 1], y = p[a + 2] * p[b] - p[a] * p[b + 2], z = p[a] * p[b + 1] - p[a + 1] * p[b], s = x * f.x + y * f.y + z * f.z < 0 ? -1 : 1; o.set(x * s, y * s, z * s); }, rv = new THREE.Vector3(), turn = a => Math.atan2(sin(a), cos(a));
  dunes.onBeforeRender = () => { const v = views.now, off = v ? hypot(v.e.x - uC.value.x, v.e.z - uC.value.y) : 1e9; if (!v?.cam || off > NEAR * .8 || v.p[1] >= 0 && v.p[5] >= 0 && v.p[9] >= 0 && v.p[13] >= 0 || v.p[1] <= 0 && v.p[5] <= 0 && v.p[9] <= 0 && v.p[13] <= 0) { gg.setDrawRange(0, cut[NS]); return; }
    const mid = Math.atan2(v.f.x, v.f.z); let lo = 9, hi = -9; for (const [a, b] of [[0, 8], [0, 12], [4, 8], [4, 12]]) { edge(v.p, a, b, v.f, rv); const q = turn(Math.atan2(rv.x, rv.z) - mid); lo = min(lo, q); hi = max(hi, q); }
    if (v.doors) { let l = 9, h = -9; for (const d of v.doors) { l = min(l, turn(d.a - mid) - d.w); h = max(h, turn(d.a - mid) + d.w); } lo = max(lo, l); hi = min(hi, h); } if (hi <= lo) { gg.setDrawRange(0, 0); return; }
    const m = Math.asin(min(1, off / NEAR)) + .06; lo += mid - m; hi += mid + m; if (hi - lo > 2 * PI - .1) { gg.setDrawRange(0, cut[NS]); return; } const a = floor((lo / (2 * PI) + 2) * NS), w = floor((hi / (2 * PI) + 2) * NS) - a + 1, i = a % NS; gg.setDrawRange(cut[i], cut[min(2 * NS, i + min(w, NS))] - cut[i]); };

  // ---- footprints: small lit decals, each with its own height field
  const PN = ROAD.prints, W = 96, Hh = 160, ht = new Float32Array(W * Hh), nd = new Uint8Array(W * Hh * 4);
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
  if (LITE) plainPrints(pm, nt, uCool);
  pm.onBeforeCompile = s => {
    s.uniforms.tP = { value: nt }; s.uniforms.uTime = uTime; s.uniforms.uShade = uCool; s.uniforms.tD = { value: skins.grit }; s.uniforms.tN = { value: skins.cloud };
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec2 born;varying vec2 vB,vU,vP;varying vec3 vX,vZ;' + HGLSL)
      .replace('#include <project_vertex>', 'vU=uv;vB=born;vec4 w=instanceMatrix*vec4(transformed,1.);vP=w.xz;w.y=H(w.xz)+.004;vX=normalize(mat3(instanceMatrix)*vec3(-1.,0.,0.));vZ=normalize(mat3(instanceMatrix)*vec3(0.,0.,1.));vec4 mvPosition=viewMatrix*w;gl_Position=projectionMatrix*mvPosition;')
      .replace('#include <worldpos_vertex>', 'vec4 worldPosition=vec4(w.xyz,1.);');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nuniform sampler2D tP;uniform float uTime;uniform vec3 uShade;varying vec2 vB,vU,vP;varying vec3 vX,vZ;' + HGLSL + NOISE + SAND).replace('#include <lights_fragment_maps>', '#include <lights_fragment_maps>\niblIrradiance*=uShade;')
      .replace('#include <map_fragment>', `vec4 t=texture2D(tP,vU);float age=uTime-vB.x,life=(1.-smoothstep(60.,170.,age))*smoothstep(0.,.10,age)*vB.y;grit(vP);clouds(vP);diffuseColor.rgb=sandCol(vP)*(1.-.42*t.b);diffuseColor.a=t.a*life*(1.-smoothstep(28.,60.,length(vViewPosition)));`)
      .replace('#include <normal_fragment_maps>', `vec2 g=(t.rg*255.-128.)/60.;normal=normalize((viewMatrix*vec4(normalize(HN(vP)+vX*g.x+vZ*g.y),0.)).xyz);`);
  };
  const prints = new THREE.InstancedMesh(pg, pm, PN); prints.count = 0; prints.frustumCulled = false; prints.receiveShadow = true; scene.add(prints);
  let pi = 0; const M = new THREE.Matrix4(), Q = new THREE.Quaternion(), Y = new THREE.Vector3(0, 1, 0), One = new THREE.Vector3(1, 1, 1), P = new THREE.Vector3();
  function print(x, z, yaw, deep, right, size = 1) { M.compose(P.set(x + sin(yaw) * .045, height(x, z), z + cos(yaw) * .045), Q.setFromAxisAngle(Y, yaw), One.set(right ? -size : size, 1, size)); prints.setMatrixAt(pi, M); prints.count = max(prints.count, pi + 1); born.setXY(pi, uTime.value, deep); prints.instanceMatrix.needsUpdate = born.needsUpdate = true; pi = (pi + 1) % PN; }

  // ---- wind-blown sand: streaks hugging the surface, animated on the GPU
  const SN = LITE ? 500 : 2400, st = new THREE.InstancedBufferGeometry(); st.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0]), 3)); st.setIndex([0, 1, 2, 0, 2, 3]); const seed = new Float32Array(SN * 4).map(Math.random); st.setAttribute('seed', new THREE.InstancedBufferAttribute(seed, 4)); st.instanceCount = SN;
  const wv = `vec3(${WIND.toArray().map(v => v.toFixed(5))})`;   // the grains fly at their own steady speed; how many are lifted is the gust that bows the plants (wind.js)
  const sm = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, uniforms: { uTime, uC, uTint: { value: tint }, tG: ground.uniforms.tG, uG: ground.uniforms.uG, ...windUniforms }, vertexShader: `attribute vec4 seed;uniform sampler2D tG;uniform vec3 uG;uniform float uTime;uniform vec2 uC;varying float a;varying vec2 q;${HGLSL}${WIND_GLSL}
    void main(){float B=34.;float sp=4.+5.*seed.w;vec2 w=${wv}.xz;vec2 p=seed.xy*B*2.+w*sp*uTime;p=mod(p-uC+B,2.*B)-B+uC;
     vec3 air=windAt(p);float gust=smoothstep(.12+.45*seed.y,.45+.55*seed.y,air.z)*1.15;float hi=.02+pow(seed.z,5.)*1.7*(.35+.9*air.z);p+=vec2(-w.y,w.x)*(.10*sin(uTime*2.+seed.x*40.)+.9*dot(air.xy,vec2(-w.y,w.x)));vec3 c=vec3(p.x,H(p)+hi+.03*sin(uTime*5.+seed.y*60.),p.y);vec3 c2=vec3(p.x+w.x*.3,H(p+w*.3)+hi,p.y+w.y*.3);
     vec3 dir=normalize(c2-c),vw=normalize(cameraPosition-c),sd=normalize(cross(dir,vw));float D=distance(cameraPosition,c);float len=.05+.16*seed.w,wd=max(.0016,D*.00075);
     a=gust*(.12+.5*seed.x)*(1.-smoothstep(B*.5,B,length(p-uC)))*smoothstep(.4,1.6,D)*(.08+.92*smoothstep(-.3,.3,c.y-textureLod(tG,(c.xz-uG.xy)*uG.z,0.).r));q=position.xy;gl_Position=projectionMatrix*viewMatrix*vec4(c+dir*position.x*len+sd*position.y*wd,1.);}`,
    fragmentShader: `varying float a;varying vec2 q;uniform vec3 uTint;void main(){float k=(1.-q.x*q.x)*(1.-q.y*q.y);gl_FragColor=vec4(vec3(1.25,.86,.52)*uTint,a*k);
      #include <tonemapping_fragment>
      #include <colorspace_fragment>
    }` });
  const sm_ = new THREE.Mesh(st, sm); sm_.frustumCulled = false; scene.add(sm_);
  const cv = document.createElement('canvas'); cv.width = cv.height = 128; { const g = cv.getContext('2d'), im = g.createImageData(128, 128); for (let y = 0; y < 128; y++) for (let x = 0; x < 128; x++) { const r = hypot(x - 64, y - 64) / 64, nn = .6 + .25 * sin(x * .13 + 2 * sin(y * .07)) + .2 * sin(y * .19 + x * .05), i = (y * 128 + x) * 4; im.data[i] = im.data[i + 1] = im.data[i + 2] = 255; im.data[i + 3] = 255 * sat((1 - r) ** 1.6 * nn); } g.putImageData(im, 0, 0); }
  const soft = new THREE.CanvasTexture(cv), puffs = Array.from({ length: 36 }, () => { const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: soft, color: new THREE.Color(.95, .68, .43), transparent: true, opacity: 0, depthWrite: false, fog: false })); s.visible = false; s.userData = { t: 9 }; scene.add(s); return s; }), air = {}; let pk = 0;
  function puff(x, z, k) { const w = windAt(x, z, undefined, air); for (let i = 0; i < 3; i++) { const s = puffs[pk++ % puffs.length]; s.visible = true; s.userData = { t: 0, k, vx: w.x * (.30 + Math.random() * .35) + (Math.random() - .5) * .3, vz: w.z * (.30 + Math.random() * .35) + (Math.random() - .5) * .3, r: Math.random() * 6 }; s.position.set(x, height(x, z) + .05, z); } }

  // ---- weathered solids: noise colour, sand gathered on upward faces and near the ground
  const solid = (col, col2, o = {}) => { const m = new THREE.MeshStandardMaterial({ roughness: o.rough ?? .9, metalness: o.metal ?? 0, side: o.two ? THREE.DoubleSide : THREE.FrontSide }); if (LITE) return plainSolid(m, col, col2, o.dust ?? .85); m.customProgramCacheKey = () => 'solid' + col + (o.lines ?? '').length;
    m.onBeforeCompile = s => { s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vW,vWN,vL;').replace('#include <fog_vertex>', `#include <fog_vertex>\n{vec4 w=vec4(transformed,1.);vec3 nn=objectNormal;\n#ifdef USE_INSTANCING\nw=instanceMatrix*w;nn=mat3(instanceMatrix)*nn;\n#endif\nvL=w.xyz;vW=(modelMatrix*w).xyz;vWN=normalize(mat3(modelMatrix)*nn);}`);
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vW,vWN,vL;' + HGLSL + NOISE + `float tri(vec3 p,vec3 n){n=abs(n);n/=n.x+n.y+n.z;return fbm(p.yz)*n.x+fbm(p.xz)*n.y+fbm(p.xy)*n.z;}`)
        .replace('#include <map_fragment>', `vec3 wn=normalize(vWN);if(!gl_FrontFacing)wn=-wn;float n1=tri(vW*.55,wn),n2=tri(vW*3.7,wn),n3=tri(vW*17.,wn);float bmp=n1*.6+n2*.3+n3*.12;vec3 c1=vec3(${col}),c2=vec3(${col2});diffuseColor.rgb=mix(c1,c2,smoothstep(.32,.62,n1*.6+n2*.4))*(.72+.55*n3);float crack=0.;${o.lines ?? ''}
         float gd=vW.y-H(vW.xz);float du=max(smoothstep(.45,.95,wn.y+.35*(n2-.5)),1.-smoothstep(0.,1.6,gd+1.4*(n2-.5)));diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.56,.37,.215)*(.85+.3*n3),du*${(o.dust ?? .85).toFixed(2)});`)
        .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\nroughnessFactor=mix(roughnessFactor+.35*(n2-.5),.97,du);').replace('#include <metalnessmap_fragment>', '#include <metalnessmap_fragment>\nmetalnessFactor*=1.-du;')
        .replace('#include <normal_fragment_maps>', `{float b=bmp*${(o.bump ?? .12).toFixed(3)}-crack*.05;vec3 dx=dFdx(-vViewPosition),dy=dFdy(-vViewPosition);vec3 r1=cross(dy,normal),r2=cross(normal,dx);float dt=dot(dx,r1);vec3 gr=sign(dt)*(dFdx(b)*r1+dFdy(b)*r2);normal=normalize(abs(dt)*normal-gr*(1.-smoothstep(60.,220.,length(vViewPosition))));}`); }; return m; };
  const stone = solid('.36,.25,.165', '.52,.37,.245', { bump: .16, lines: 'float cy=fract(vL.y/1.6+.01*n2);crack=1.-smoothstep(.008,.028,min(cy,1.-cy));float rx=fract((abs(wn.x)>.6?vL.z:vL.x)/2.7+.5*mod(floor(vL.y/1.6),2.));crack=max(crack,1.-smoothstep(.005,.016,min(rx,1.-rx)));diffuseColor.rgb*=1.-.55*crack;' });
  const hullM = solid('.115,.11,.105', '.30,.155,.08', { metal: .55, rough: .62, two: true, bump: .05, dust: .8, lines: 'vec2 pc=vec2(vL.z/3.1,atan(vL.x,vL.y)*3.);vec2 pf=fract(pc);crack=1.-smoothstep(.006,.022,min(min(pf.x,1.-pf.x),min(pf.y,1.-pf.y)));diffuseColor.rgb*=(.82+.36*h21(floor(pc)))*(1.-.7*crack);' });
  const ironM = solid('.13,.115,.10', '.33,.15,.07', { metal: .5, rough: .7, two: true, bump: .05 });
  const few = (n, k = .4) => ROAD.lite ? max(3, Math.round(n * k)) : n;
  const colliders = [], solids = []; const block = (x, z, r) => colliders.push({ x, z, r });
  const add = (g, m) => { const o = new THREE.Mesh(g, m); o.castShadow = o.receiveShadow = true; scene.add(o); solids.push(o); return o; };
  const rnd = (s => () => { s = Math.imul(s ^ s >>> 15, 2246822519) + 1 | 0; return ((s ^ s >>> 13) >>> 0) / 4294967296; })(77);
  const box = (w, h, d, x, y, z, ry = 0, rx = 0, rz = 0, top = 1) => { const g = new THREE.BoxGeometry(w, h, d, ...(ROAD.lite ? [1, 3, 1] : [6, 10, 6])), p = g.attributes.position; for (let i = 0; i < p.count; i++) { const t = p.getY(i) / h + .5, k = mix(1, top, t); p.setX(i, p.getX(i) * k + .05 * sin(p.getY(i) * 1.7 + p.getZ(i))); p.setZ(i, p.getZ(i) * k + .05 * sin(p.getY(i) * 1.3 + p.getX(i) * 2)); } g.computeVertexNormals(); g.applyMatrix4(new THREE.Matrix4().makeRotationFromEuler(new THREE.Euler(rx, ry, rz))); g.translate(x, y, z); return g; };
  const place = (o, x, z, y = 0, ry = 0) => { o.position.set(x, height(x, z) + y, z); o.rotation.y = ry; return o; };
  const blockLocal = (o, x, z, r) => { const v = new THREE.Vector3(x, 0, z).applyAxisAngle(Y, o.rotation.y); block(o.position.x + v.x, o.position.z + v.z, r); };
  {
    const g = [box(9, 38, 9, -13, 15, 0, 0, 0, 0, .74), box(9, 38, 9, 13, 15, 0, 0, 0, 0, .74), box(33, 5.5, 8, 0, 33.4, 0), box(36, 2.2, 9, 0, 37, 0), box(5, 24, 5, -30, 8, 4, .1, 0, .10, .66)], cols = [];
    for (const s of [-1, 1]) for (let i = 0; i < 6; i++) { const hh = [15, 15, 8, 15, 5, 11][(i + (s > 0 ? 2 : 0)) % 6], z = -14 - i * 8.5, r = 1.55, c = new THREE.CylinderGeometry(r * .84, r, hh, few(28), few(8)), p = c.attributes.position; for (let k = 0; k < p.count; k++) { const a = Math.atan2(p.getX(k), p.getZ(k)), f = 1 - .05 * abs(sin(a * 9)); p.setX(k, p.getX(k) * f); p.setZ(k, p.getZ(k) * f); if (hh < 14 && p.getY(k) > hh * .45) p.setY(k, p.getY(k) + 1.3 * sin(a * 2 + i) + .5 * sin(a * 5)); } c.computeVertexNormals(); c.translate(s * 9, hh / 2 - 2, z); g.push(c); cols.push([s * 9, z, 1.9]); if (hh > 14) g.push(box(4.2, 1.3, 4.2, s * 9, hh - 1.4, z)); }
    for (let i = 0; i < 22; i++) { const x = (rnd() - .5) * 46, z = -rnd() * 66, s = .7 + rnd() * 1.9; if (abs(x) < 4.5) continue; g.push(box(s * 1.5, s, s, x, s * .12, z, rnd() * 6, rnd() * .6, rnd() * .6)); cols.push([x, z, s * .95]); }
    const fallen = new THREE.CylinderGeometry(1.4, 1.5, 12, few(28), few(6)); fallen.rotateZ(PI / 2 - .06); fallen.rotateY(.5); fallen.translate(-17, .5, -30); g.push(fallen); for (let i = -2; i <= 2; i++) cols.push([-17 + i * 2.5 * cos(.5), -30 - i * 2.5 * sin(.5), 1.7]);
    const o = place(add(mergeGeometries(g.map(q => q.index ? q.toNonIndexed() : q)), stone), 42, 176, -.6, PI - .35 + PI); cols.forEach(c => blockLocal(o, ...c)); for (const s of [-1, 1]) for (const z of [-2, 2]) for (const x of [-2, 2]) blockLocal(o, s * 13 + x, z, 3.4); blockLocal(o, -30, 4, 3.4);
  }
  {
    const L = 74, R = 8.5, seg = few(72, .5), rad = few(56, .5), jx = 56 / rad, ix = 72 / seg, pos = [], idx = [], prof = t => (t < .3 ? Math.sqrt(sin(t / .3 * PI / 2)) : 1 - .16 * smooth(.6, 1, t));
    for (let i = 0; i <= seg; i++) for (let j = 0; j <= rad; j++) { const t = i / seg, a = j / rad * PI * 2, r = R * prof(max(t, .002)) * (1 + .035 * sin(a * 3 + t * 7)); const dent = 1 - .10 * smooth(.5, 1, sin(t * 19 + 1) * sin(a * 2.3 + 1)); pos.push(sin(a) * r * 1.18 * dent, cos(a) * r * .86 * dent, (t - .5) * L); }
    for (let i = 0; i < seg; i++) for (let j = 0; j < rad; j++) { const t = (i + .5) / seg, a = (j + .5) / rad * PI * 2, J = j * jx, K = i * ix, jag = .16 * sin(J * 2.1) + .10 * sin(J * 5.3 + K * .7); if (t > .80 + jag * .6 && !(J % 14 < 2 && t < .93)) continue; if (abs(t - .56 + .05 * sin(J * 1.7)) < .095 && a > .35 + .12 * sin(K * 2.3) && a < 2.05 + .2 * sin(K * 1.9)) continue; const k = i * (rad + 1) + j; idx.push(k, k + 1, k + rad + 1, k + 1, k + rad + 2, k + rad + 1); }
    const hull = new THREE.BufferGeometry(); hull.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); hull.setIndex(idx); hull.computeVertexNormals();
    const G = new THREE.Group(), H1 = new THREE.Mesh(hull, hullM), parts = []; G.add(H1);
    for (let i = 0; i < 11; i++) { const t = .46 + i * .052, r = R * prof(t) * .97, g = new THREE.TorusGeometry(r, .26, few(8), few(60), PI * (i > 8 ? 1.35 : 2)); g.scale(1.18, .86, 1); if (i > 8) g.rotateZ(2.4 + i); g.translate(0, 0, (t - .5) * L); parts.push(g); }
    for (let i = 0; i < 10; i++) { const a = i / 10 * PI * 2, g = new THREE.CylinderGeometry(.13, .13, L * .50, 6); g.rotateX(PI / 2); g.translate(sin(a) * R * 1.12, cos(a) * R * .81, L * .22); parts.push(g); }
    for (const [x, y] of [[-7.5, -1], [7.5, -1], [0, 6.2]]) { const pts = [[1.5, 0], [2.1, 1], [2.3, 4], [1.6, 6.5], [2.2, 8], [3.1, 10.5]].map(p => new THREE.Vector2(...p)), g = new THREE.LatheGeometry(pts, few(32)); g.rotateX(PI / 2); g.translate(x * 1.25, y * 1.1, L * .19); parts.push(g); }
    const fin = box(1, 17, 13, 0, 13, 6, 0, -.35, 0, .45), fin2 = box(22, .9, 11, 15, -1, 8, .32, 0, .05, .8); parts.push(fin, fin2); G.add(new THREE.Mesh(mergeGeometries(parts.map(q => { q = q.index ? q.toNonIndexed() : q; return q; })), ironM));
    G.traverse(o => { if (o.isMesh) o.castShadow = o.receiveShadow = true; }); place(G, -74, 92, 2.4); G.rotation.set(-.10, 2.15, .20, 'YXZ'); scene.add(G); G.updateMatrixWorld();
    G.children.forEach(o => solids.push(o));
  }
  {
    const kit = [() => { const g = [new THREE.TorusGeometry(2.6, .42, few(10), few(48))]; for (let i = 0; i < 18; i++) { const t = box(.7, .8, .9, 0, 3.1, 0); t.rotateZ(i / 18 * PI * 2); g.push(t); } for (let i = 0; i < 5; i++) { const t = box(.34, 2.6, .4, 0, 1.3, 0); t.rotateZ(i / 5 * PI * 2); g.push(t); } return g; },
      () => { const g = [new THREE.CylinderGeometry(1.3, 1.3, 7, few(28, .6), 1, true)]; for (const y of [-3.2, -1, 1.2, 3.3]) { const t = new THREE.TorusGeometry(1.34, .13, few(8), few(32, .6)); t.rotateX(PI / 2); t.translate(0, y, 0); g.push(t); } return g; },
      () => { const g = [box(3, 2.6, 6, 0, 0, 0)]; for (let i = -5; i <= 5; i++) g.push(box(3.14, 2.5, .16, 0, 0, i * .53)); return g; },
      () => { const pts = []; for (let i = 0; i <= 12; i++) pts.push(new THREE.Vector2(i / 12 * 3.6, (i / 12) ** 2 * 1.3)); const d = new THREE.LatheGeometry(pts, few(36)), m = new THREE.CylinderGeometry(.1, .16, 3, 8); m.translate(0, 1.5, 0); return [d, m, new THREE.SphereGeometry(.3, 12, 8).translate(0, 3, 0)]; }];
    [[0, 9, 17, .7, .3, .2, 1.5], [1, -16, 34, .4, 1.25, .3, 1.2], [2, 21, 46, -.1, .25, .22, 2.4], [3, -26, 58, .2, .7, -.5, 2.6], [0, 14, 84, .4, .9, .4, 2.0], [1, 33, 104, .2, 1.4, 1.1, 2], [2, -40, 40, .1, -.2, .3, 2.6], [3, 4, 128, .3, .9, .3, 2.6]].forEach(([k, x, z, y, rx, rz, r]) => { const o = place(add(mergeGeometries(kit[k]().map(q => q.index ? q.toNonIndexed() : q)), ironM), x, z, y); o.rotation.set(rx, rnd() * 6, rz); block(x, z, r); });
  }
  const more = [];
  {
    for (let k = 0; k < 3; k++) { const N = 90; for (let i = 0; i < N; i++) { const cl = floor(rnd() * 14), ca = cl * 2.4, cr = 14 + cl * 15, sc = i % 30 === 0 ? 1 + rnd() * 1.2 : .05 + rnd() ** 3 * .6; let x = sin(ca) * cr + (rnd() - .5) * 17, z = 30 + cos(ca) * cr + (rnd() - .5) * 17; if (hypot(x, z) < 5) x += 9; if (padDist(x, z) < 4 + sc) { x += 34; z -= 12; } M.compose(P.set(x, height(x, z) - sc * .18, z), Q.setFromEuler(new THREE.Euler(rnd() * .5, rnd() * 6.3, rnd() * .5)), One.set(sc * (.8 + rnd() * .5), sc * (.7 + rnd() * .5), sc)); more.push({ x, z, s: sc, m: M.clone() }); if (sc > .3) block(x, z, sc * 1.05); } }
  }
  One.set(1, 1, 1);
  const flora = plants(scene, { clear: onTrack, blocks: BLOCKS, home: HOME, height, padDist, colliders, solids, more, ground, granite: graniteSkin({ ground, uShade, SUN, hglsl: HGLSL }) });
  const rim = ranges({ scene, views, uShade, SUN, base: dune }); peaks = rim.at;
  scene.updateMatrixWorld(true); const hx = HOME.x, hz = HOME.z; ground.fill({ height, stones: flora.stones, plants: flora.stand, solids: solids.filter(o => !o.isInstancedMesh).map(o => [o.geometry, o.matrixWorld]), boxes: [[hx, hz - 4.6, hx + 7.4, hz + 3.6, HOME.y + 2.75], [hx - 5, hz - 5.2, hx, hz + 5.8, HOME.y + 3.1], [hx - 9.6, hz - 7.2, hx - 5, hz + 5.2, HOME.y + 2.8], [hx - 11, hz - 1.7, hx - 9.6, hz + .7, HOME.y + 2.6]] });
  views.on(flora.ask); views.watch(done => done || !flora.sways ? 0 : 1);
  views.on((v, again) => { if (again) return; const out = !v || !v.doors || v.doors.length > 0; dunes.visible = prints.visible = out; for (const o of far_) { const b = o.geometry.boundingSphere, c = far__.copy(b.center).applyMatrix4(o.matrixWorld); o.visible = !v || (v.kind === 'sun' ? v.throws(c.x, c.y, c.z, b.radius * 1.3) : v.through(c.x, c.y, c.z, b.radius * 1.3)); } }); const far_ = solids.filter(o => !o.isInstancedMesh), far__ = new THREE.Vector3();
  // ---- exact hits against the static meshes
  scene.updateMatrixWorld(true); const ray = new THREE.Raycaster(); for (const o of solids) { o.geometry.computeBoundingSphere(); o.geometry.computeBoundsTree(); o.computeBoundingSphere?.(); } ray.firstHitOnly = true; const _m = new THREE.Matrix3();
  function hit(from, dir, far) { ray.set(from, dir); ray.near = 0; ray.far = far; let best = null; for (const o of solids) { const r = []; o.raycast(ray, r); for (const h of r) if (!best || h.distance < best.d) { best = { d: h.distance, n: h.face.normal, o: h.object, i: h.instanceId }; } } if (best) { { const mw = best.i === undefined ? best.o.matrixWorld : new THREE.Matrix4().fromArray(best.o.instanceMatrix.array, best.i * 16).premultiply(best.o.matrixWorld); best.n = best.n.clone().applyNormalMatrix(_m.getNormalMatrix(mw)); } if (best.n.dot(dir) > 0) best.n.negate(); } return best; }
  const snap = new THREE.Vector3();
  const puffC = [.95, .68, .43];
  return { detail: 1, views, flora, indoors: false, colliders, solids, hit, print, puff, sun, sky, skyMat, dunes, resolve: null, sunFrame: null, eyeSun(c) { eye = c; lay(); }, get day() { return now; }, mood, glow, get dusk() { return now.m; }, get shifting() { return mk < 1; },
     get away() { return 1 - floorK; }, set away(k) { floorK = 1 - k; },   // away 1: the ground where the house stood is bare sand
    update(dt, p) {
    slide(dt); frame(scene, sun, glow);
   
    sm_.visible = !this.indoors;
    flora.rank(p, this.detail); uTime.value += dt; tickWind(uTime.value); uC.value.set(p.x, p.z);
    if (this.sunFrame) ground.uniforms.uLive.value.set(HOME.x - 1.5, HOME.z - .7, 13, 17); else ground.uniforms.uLive.value.set(p.x, p.z, 19, 26);
    if (this.sunFrame) this.sunFrame(sun); else { snap.copy(p).multiplyScalar(4).round().divideScalar(4); sun.target.position.copy(snap); sun.position.copy(snap).addScaledVector(SUN, 130); }
    for (const s of puffs) if (s.visible) { const u = s.userData; u.t += dt; const a = u.t / .9; if (a > 1) { s.visible = false; continue; } s.position.x += u.vx * dt; s.position.z += u.vz * dt; s.position.y += (.22 - .12 * a) * dt; s.scale.setScalar((.10 + .55 * a) * (.7 + .5 * u.k)); s.material.color.setRGB(puffC[0] * tint.x, puffC[1] * tint.y, puffC[2] * tint.z); s.material.opacity = .30 * u.k * (1 - a) * smooth(0, .12, a); s.material.rotation = u.r + a; }
  } };
}
