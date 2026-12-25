// The open place where a fight happens: a slow ring of floating stones, sand that turns with it, marks in the sand that show where
// an attack will land, and the attacks themselves (shards, columns, waves, beams, all from a few pooled draw calls). Colours are linear [r, g, b].
import * as THREE from 'three';
const { sin, cos, PI, abs, min, max, hypot, floor, random, exp, sqrt } = Math, TAU = PI * 2, sat = x => min(1, max(0, x)), mix = (a, b, t) => a + (b - a) * t, ease = t => (t = sat(t)) * t * (3 - 2 * t), damp = (a, b, k, dt) => a + (b - a) * (1 - exp(-k * dt));
export const RADIUS = 6.6;

const NOISE = `float hs(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
float vn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(hs(i),hs(i+vec2(1,0)),f.x),mix(hs(i+vec2(0,1)),hs(i+vec2(1,1)),f.x),f.y);}
float fb(vec2 p){return vn(p)*.56+vn(p*2.1+7.)*.29+vn(p*4.3+3.)*.15;}
void put(vec3 c,float a){float m=max(c.r,max(c.g,c.b));c+=vec3(max(0.,m-.8)*.42);vec3 d=1.-exp(-c*1.15);if(linearToOutputTexel(vec4(.5)).r<.6)d*=d;gl_FragColor=vec4(d,clamp(a,0.,1.));}`;
const glowMat = (uniforms, vertexShader, fragmentShader, more = {}) => new THREE.ShaderMaterial({ uniforms, vertexShader, fragmentShader: NOISE + fragmentShader, transparent: true, depthWrite: false, side: THREE.DoubleSide, toneMapped: false, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor, blendSrcAlpha: THREE.OneFactor, blendDstAlpha: THREE.OneMinusSrcAlphaFactor, ...more });

export function createArena(G) {
  const root = new THREE.Group(); root.name = 'arena'; root.visible = false; G.scene.add(root);
  const C = new THREE.Vector3(), M = new THREE.Matrix4(), Q = new THREE.Quaternion(), Q2 = new THREE.Quaternion(), S = new THREE.Vector3(), P = new THREE.Vector3(), Y = new THREE.Vector3(0, 1, 0), D = new THREE.Vector3(), E = new THREE.Euler();
  const uT = { value: 0 }, uC = { value: new THREE.Vector3(1, .3, .1) }, uK = { value: 0 }, uHeal = { value: 0 }, col = uC.value;

  // ---- stones, pulled out of the desert floor
  const SN = 58, rock = (() => { const g = new THREE.IcosahedronGeometry(1, 3), p = g.attributes.position, v = new THREE.Vector3(); for (let i = 0; i < p.count; i++) { v.fromBufferAttribute(p, i); const f = 1 + .30 * sin(v.x * 2.1 + 1) * sin(v.y * 2.7 + 2) + .15 * sin(v.z * 4.6 + v.x * 3) + .06 * sin(v.y * 11 + v.x * 6); const c = 1 - .13 * Math.round(2.2 * max(0, sin(v.x * 1.7 + v.y * 2.3 + v.z * 1.1))) / 2.2; v.multiplyScalar(f * c); p.setXYZ(i, v.x, v.y * .74, v.z * .86); } g.computeVertexNormals(); return g; })();
  const rockM = new THREE.MeshStandardMaterial({ color: new THREE.Color(.27, .175, .115), roughness: .92 }); rockM.onBeforeCompile = s => { Object.assign(s.uniforms, { uC, uK, uT, uHeal, uPulse });
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vO;varying float vS;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvO=position;vS=fract(instanceMatrix[3].y*0.+float(gl_InstanceID)*.618);');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vO;varying float vS;uniform vec3 uC;uniform float uK,uT,uHeal,uPulse;' + NOISE.split('void put')[0])
      .replace('#include <map_fragment>', 'float rn=fb(vO.xy*3.+vS*9.)*.6+fb(vO.zy*7.+vS*5.)*.4;diffuseColor.rgb*=.55+.95*rn;')
      .replace('#include <emissivemap_fragment>', 'float cr=abs(fb(vO.xy*1.7+vO.z*1.3+vS*31.)-.5);float seam=smoothstep(.045,.0,cr)*smoothstep(.35,.7,fb(vO.yz*2.+vS*7.));totalEmissiveRadiance+=uC*seam*(.55+.35*sin(uT*1.3+vS*20.)+2.2*uPulse)*uK*(1.-.4*uHeal);'); };
  const uPulse = { value: 0 }, stones = new THREE.InstancedMesh(rock, rockM, SN); stones.castShadow = stones.receiveShadow = true; stones.frustumCulled = false; root.add(stones);
  const st = Array.from({ length: SN }, (_, i) => { const big = i % 9 === 0, r = 8.6 + (i * .618 % 1) * 5.8 + (big ? 2 : 0); return { r, a: i / SN * TAU + .4 * random(), h: big ? 1.4 + random() * 3.2 : .35 + random() ** 1.5 * 4.6, s: big ? .55 + random() * .55 : .07 + random() ** 2 * .30, sp: .055 * (9 / r) * (.8 + .4 * random()), wob: random() * TAU, ax: new THREE.Vector3(random() - .5, random() - .5, random() - .5).normalize(), rot: random() * TAU, late: random() * .5, d: 0 }; });

  // ---- sand that turns with them: soft streaks, on the GPU
  const GN = 700, gg = new THREE.InstancedBufferGeometry(); gg.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3)); gg.setIndex([0, 1, 2, 0, 2, 3]); gg.setAttribute('seed', new THREE.InstancedBufferAttribute(new Float32Array(GN * 4).map(random), 4)); gg.instanceCount = GN;
  const sandM = glowMat({ uT, uC, uK, uHeal }, `attribute vec4 seed;uniform float uT,uK,uHeal;varying vec2 vU;varying float vA;
    void main(){vU=position.xy;float r=6.9+7.*pow(seed.x,1.4),sp=(.10+.12*seed.y)*9./r,a=seed.z*6.283+uT*sp,h=pow(seed.w,3.)*(3.2+4.*uHeal)+.06+.10*sin(uT*.8+seed.x*40.);h=mix(h,h+mod(uT*.25+seed.y*5.,5.),uHeal);
     vec3 c=vec3(cos(a)*r,h,-sin(a)*r),t=vec3(-sin(a),0.,-cos(a));vec4 m=modelViewMatrix*vec4(c,1.),u=modelViewMatrix*vec4(t,0.);vec2 d=normalize(u.xy+1e-4);float z=-m.z,w=max(.007+.018*seed.y*seed.y,z*.0011),l=mix((.10+.35*seed.x)*(.25+.75*length(u.xy)),w*1.5,uHeal);
     m.xy+=d*position.x*l+vec2(-d.y,d.x)*position.y*w;gl_Position=projectionMatrix*m;vA=uK*(.25+.6*seed.y)*smoothstep(.8,2.4,z)*(.7+.3*sin(uT*2.+seed.z*50.));}`,
    'uniform vec3 uC;uniform float uHeal;varying vec2 vU;varying float vA;void main(){float k=(1.-vU.x*vU.x)*(1.-vU.y*vU.y);vec3 c=mix(mix(vec3(.50,.34,.24),uC*1.1,.55),vec3(1.5,1.0,.45),uHeal);put(c*k*vA*1.3,k*vA*.30);}');
  const sand = new THREE.Mesh(gg, sandM); sand.frustumCulled = false; sand.renderOrder = 4; root.add(sand);

  // ---- marks in the sand. One sheet that lies on the ground; up to eight shapes: 1 disc, 2 lane, 3 wave front, 4 cone
  const MN = 8, A = Array.from({ length: MN }, () => new THREE.Vector4()), B = Array.from({ length: MN }, () => new THREE.Vector4()), rings = 26, segs = 72, mp = new Float32Array((rings * segs + 1) * 3), mi = []; for (let j = 0; j < rings; j++) for (let i = 0; i < segs; i++) { const k = 1 + j * segs + i, n = 1 + j * segs + (i + 1) % segs; if (!j) mi.push(0, k, n); else mi.push(k - segs, k, n - segs, n - segs, k, n); }
  const mg = new THREE.BufferGeometry(); mg.setAttribute('position', new THREE.BufferAttribute(mp, 3)); mg.setIndex(mi); const SR = RADIUS + 2.4;
  const markM = glowMat({ uT, uC, uK, uA: { value: A }, uB: { value: B }, uN: { value: 0 }, uMe: { value: new THREE.Vector4() }, uHeal }, 'varying vec2 vP;void main(){vP=position.xz;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}', `varying vec2 vP;uniform float uT,uK,uHeal;uniform vec3 uC;uniform vec4 uA[${MN}],uB[${MN}],uMe;uniform int uN;
    void main(){float rr=length(vP),w=(fb(vP*2.3)-.5),grain=.65+.6*vn(vP*38.);vec3 c=vec3(0.);float al=0.;vec3 hot=mix(uC,vec3(1.,.95,.85),.35);
     // the edge of the place shows itself only near your feet
     {float e=abs(rr-${RADIUS.toFixed(2)}+w*.25),n=max(smoothstep(2.2,.3,length(vP-uMe.xy)),smoothstep(2.2,.3,length(vP-uMe.zw)));c+=uC*exp(-e*22.)*(.10+.9*n)*uK;}
     for(int i=0;i<${MN};i++){if(i>=uN)break;vec4 a=uA[i],b=uB[i];float t=a.x,k=a.w,al2=b.w;if(t<.5||al2<=0.)continue;vec2 q=vP-a.yz;float d,f,late=smoothstep(.70,.97,k);
      if(t<1.5){float r=length(q)+w*.16;d=r-b.x;f=smoothstep(k*b.x+.05,k*b.x-.35,r);}
      else if(t<2.5){float s=sin(b.z),o=cos(b.z);vec2 l=vec2(q.x*o-q.y*s,q.x*s+q.y*o);d=max(abs(l.x)+w*.12-b.y,max(-l.y,l.y-b.x));f=smoothstep(k*b.x+.1,k*b.x-.6,l.y)*(.6+.4*sin(l.y*9.-uT*14.));}
      else if(t<3.5){float r=length(q)+w*.22;float x=(r-b.x)/b.y;float g=exp(-x*x*3.)+.55*exp(-max(0.,-x)*1.3)*step(x,0.);c+=hot*g*1.7*al2*grain;al+=g*.5*al2;continue;}
      else{float an=abs(atan(q.x,q.y)-b.z);an=min(an,6.28318-an);float r=length(q);d=max((an-b.y)*r,r-b.x);f=smoothstep(k*b.x+.1,k*b.x-.6,r);}
      float in_=smoothstep(.02,-.06,d),edge=exp(-abs(d)*mix(20.,12.,late));vec3 ec=mix(uC*1.3,vec3(1.7,1.35,.8),late);c+=(ec*edge*(1.1+.25*late)+uC*in_*(.14+.62*f+.4*late))*al2*grain;al+=(in_*(.34+.25*f)+edge*.4)*al2;}
     if(max(c.r,max(c.g,c.b))+al<.004)discard;put(c,al*.75);}`, { polygonOffset: true, polygonOffsetFactor: -6, polygonOffsetUnits: -12 });
  const marks = new THREE.Mesh(mg, markM); marks.frustumCulled = false; marks.renderOrder = 2; root.add(marks); const shapes = [];

  // ---- columns, wave walls and beams share one pool of open cylinders: kind 0 column, 1 wave, 2 beam
  const FN = 14, cg = new THREE.CylinderGeometry(1, 1, 1, 56, 6, true); cg.translate(0, .5, 0); const fa = new THREE.InstancedBufferAttribute(new Float32Array(FN * 4), 4); fa.setUsage(THREE.DynamicDrawUsage); cg.setAttribute('fx', fa);
  const fluxM = glowMat({ uT, uC }, 'attribute vec4 fx;varying vec2 vU;varying vec4 vF;varying float vN;void main(){vU=uv;vF=fx;vec4 w=instanceMatrix*vec4(position,1.);vec3 n=normalize(mat3(modelViewMatrix)*mat3(instanceMatrix)*vec3(position.x,0.,position.z));vec4 m=modelViewMatrix*w;vN=abs(dot(n,normalize(m.xyz)));gl_Position=projectionMatrix*m;}',
    `varying vec2 vU;varying vec4 vF;varying float vN;uniform float uT;uniform vec3 uC;void main(){float k=vF.y,s=vF.w*17.,y=vU.y;float a;vec3 c=uC;if(vF.x<.5){float n=fb(vec2(vU.x*9.+s,y*2.2-uT*3.2+s));float h=1.-smoothstep(.0,1.,y+(n-.5)*.9);a=h*smoothstep(.28,.62,n+.35*(1.-y))*(1.-k);c=mix(uC,vec3(1.,.93,.82),.5*h*(1.-k));c*=.8;a*=.8*vN*vN;}
     else if(vF.x<1.5){float n=fb(vec2(vU.x*34.+s,y*1.6-uT*1.9+s));float h=1.-smoothstep(.0,1.,y+(n-.45)*1.1);a=h*(.35+.9*smoothstep(.35,.7,n));c=mix(uC,vec3(1.),.18*h)*.85;a*=.6*smoothstep(0.,.3,vN);}
     else{float n=fb(vec2(vU.x*4.+s,y*14.-uT*7.));a=vN*vN*(.35+.5*pow(vN,4.)+.45*n)*smoothstep(0.,.02,y)*smoothstep(.72,.36,y);c=mix(uC,vec3(1.),pow(vN,12.)*.55)*1.5;}
     a*=vF.z;if(a<.01)discard;put(c*a,a*.45);}`);
  const flux = new THREE.InstancedMesh(cg, fluxM, FN); flux.frustumCulled = false; flux.renderOrder = 6; flux.count = 0; root.add(flux); const fl = Array.from({ length: FN }, () => ({ on: false, kind: 0, p: new THREE.Vector3(), q: new THREE.Quaternion(), r: 1, h: 1, t: 0, T: 1, a: 1, seed: 0, held: false, r1: 0 }));

  // ---- what the head throws: solid little cores with a halo each
  const cores = { shard: () => { const g = new THREE.OctahedronGeometry(1, 0); g.scale(.34, .34, 1.5); return g; }, orb: () => new THREE.IcosahedronGeometry(.62, 3), drop: () => { const g = new THREE.SphereGeometry(.55, 16, 12), p = g.attributes.position; for (let i = 0; i < p.count; i++) { const z = p.getZ(i); if (z < 0) { const k = 1 + z / .55 * .9; p.setX(i, p.getX(i) * k); p.setY(i, p.getY(i) * k); p.setZ(i, z * 2.4); } } return g; },
    ember: () => { const g = new THREE.IcosahedronGeometry(.7, 1), p = g.attributes.position; for (let i = 0; i < p.count; i++) { const f = .8 + .4 * abs(sin(p.getX(i) * 9 + p.getY(i) * 7 + p.getZ(i) * 5)); p.setXYZ(i, p.getX(i) * f, p.getY(i) * f, p.getZ(i) * f); } return g; }, pin: () => { const g = new THREE.CylinderGeometry(.09, .02, 3.4, 8); g.rotateX(-PI / 2); return g; }, flake: () => { const g = new THREE.CylinderGeometry(1, 1, .12, 6); g.rotateX(PI / 2); g.rotateZ(.3); return g.toNonIndexed(); } }, built = {};
  const core = k => { if (!built[k]) { const g = built[k] = cores[k](); g.computeVertexNormals(); } return built[k]; };
  const TN = 26, uEye = { value: 0 }, coreM = glowMat({ uT, uC, uEye }, 'varying vec3 vN,vL,vV;void main(){vL=normal;vec4 m=modelViewMatrix*instanceMatrix*vec4(position,1.);vN=normalize(mat3(modelViewMatrix)*mat3(instanceMatrix)*normal);vV=normalize(-m.xyz);gl_Position=projectionMatrix*m;}',
    'varying vec3 vN,vL,vV;uniform vec3 uC;uniform float uEye,uT;void main(){vec3 n=normalize(vN);if(!gl_FrontFacing)n=-n;float f=pow(1.-abs(dot(n,normalize(vV))),2.),l=.5+.5*n.y;vec3 c=uC*(.28+.55*l)+mix(uC,vec3(1.),.6)*f*1.4+vec3(pow(max(0.,dot(reflect(-normalize(vV),n),normalize(vec3(-.3,.8,.5)))),24.))*1.2;if(uEye>.5){float z=normalize(vL).z;vec3 e=mix(vec3(.80,.78,.72)*(.35+.6*l),uC*1.5,smoothstep(.80,.84,z));e=mix(e,vec3(.0),smoothstep(.925,.94,z));c=e+vec3(pow(max(0.,dot(n,normalize(vec3(.3,.6,.7)))),40.))*2.+uC*f*.8;}put(c,1.);}', { depthWrite: true, transparent: true });
  const shots = new THREE.InstancedMesh(core('orb'), coreM, TN); shots.frustumCulled = false; shots.count = 0; shots.renderOrder = 5; root.add(shots); const ball = Array.from({ length: TN }, () => ({ on: false, p: new THREE.Vector3(), v: new THREE.Vector3(), s: .16, spin: 0, k: 0 }));

  // ---- soft light: halos, tails, sparks
  const HN = 260, hg = new THREE.InstancedBufferGeometry(); hg.setAttribute('position', gg.attributes.position); hg.index = gg.index; const hb = new THREE.InstancedInterleavedBuffer(new Float32Array(HN * 12), 12, 1); hb.setUsage(THREE.DynamicDrawUsage); hg.setAttribute('a1', new THREE.InterleavedBufferAttribute(hb, 4, 0)); hg.setAttribute('a2', new THREE.InterleavedBufferAttribute(hb, 4, 4)); hg.setAttribute('a3', new THREE.InterleavedBufferAttribute(hb, 4, 8)); hg.instanceCount = 0;
  const haloM = glowMat({ uT }, 'attribute vec4 a1,a2,a3;varying vec2 vU;varying vec4 vC;void main(){vU=position.xy;vC=a2;vec4 m=viewMatrix*vec4(a1.xyz,1.);vec2 s=(viewMatrix*vec4(a3.xyz,0.)).xy;float l=length(s);vec2 d=l>1e-3?s/l:vec2(1.,0.);m.xy+=d*(position.x*(a1.w+l*.5)-l*.5)+vec2(-d.y,d.x)*position.y*a1.w;gl_Position=projectionMatrix*m;}', 'varying vec2 vU;varying vec4 vC;void main(){float r=length(vU);if(r>1.)discard;float g=pow(1.-r,2.)*.7+exp(-r*r*18.)*1.3;put(vC.rgb*g*vC.a,g*vC.a*.25);}');
  const halos = new THREE.Mesh(hg, haloM); halos.frustumCulled = false; halos.renderOrder = 7; root.add(halos); const sparks = Array.from({ length: 170 }, () => ({ k: 0, T: 1, p: new THREE.Vector3(), v: new THREE.Vector3(), s: .02, c: [1, 1, 1], g: 0, to: null })); let sk = 0, hn = 0;
  const halo = (p, s, c, a, tx = 0, ty = 0, tz = 0) => { if (hn >= HN) return; const o = hn++ * 12, b = hb.array; b[o] = p.x; b[o + 1] = p.y; b[o + 2] = p.z; b[o + 3] = s; b[o + 4] = c[0]; b[o + 5] = c[1]; b[o + 6] = c[2]; b[o + 7] = a; b[o + 8] = tx; b[o + 9] = ty; b[o + 10] = tz; };
  const cc = [1, 1, 1];

  // ---- a curtain of sand across the eyes, for the moments in between
  const uV = { value: 0 }, uVC = { value: new THREE.Vector3(.3, .2, .15) }, veil = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({ transparent: true, depthTest: false, depthWrite: false, uniforms: { uT, uV, uVC, uAsp: { value: 1 } }, vertexShader: 'varying vec2 u;void main(){u=position.xy;gl_Position=vec4(position.xy,0.,1.);}', fragmentShader: NOISE.split('void put')[0] + `varying vec2 u;uniform float uT,uV,uAsp;uniform vec3 uVC;void main(){vec2 p=u*vec2(uAsp,1.);float r=length(p),a=atan(p.y,p.x)+uT*.9+1.6/(r+.4);float n=fb(vec2(a*2.6,r*3.-uT*1.6))*.65+fb(vec2(a*9.,r*7.-uT*3.))*.35;float k=smoothstep(0.,.45,uV*1.62-1.+n+r*.32*(1.-uV));gl_FragColor=vec4(uVC*(.55+.9*n)*(1.-.25*r),k);
      #include <tonemapping_fragment>
      #include <colorspace_fragment>
    }` })); veil.frustumCulled = false; veil.renderOrder = 999; veil.visible = false; G.scene.add(veil);

  let spin = 1, rise = 0, riseTo = 0, settle = 0, settleTo = 0, pulse = 0, solid = false;
  const api = {
    RADIUS, centre: C, root, colour: col, uHeal, get open() { return root.visible; },
    // lays the place out around (x, z); 'kind' is what the head throws
    place(x, z, colour, kind = 'orb') { C.set(x, G.height(x, z), z); root.position.copy(C); col.fromArray(colour); uEye.value = kind === 'eye' ? 1 : 0; shots.geometry = core(kind === 'eye' ? 'orb' : kind); shots.count = 0; for (const s of [...ball, ...fl]) s.on = false; for (const s of sparks) s.k = 0; shapes.length = 0; settle = settleTo = 0; uHeal.value = 0; rise = riseTo = 0; api.ground(); root.visible = true; },
    ground() { C.y = G.height(C.x, C.z); root.position.y = C.y; for (let j = 0, k = 3; j < rings; j++) for (let i = 0; i < segs; i++) { const r = SR * (j + 1) / rings, a = i / segs * TAU, X = cos(a) * r, Z = sin(a) * r; mp[k++] = X; mp[k++] = G.height(C.x + X, C.z + Z) - C.y + .015; mp[k++] = Z; } mp[1] = .015; mg.attributes.position.needsUpdate = true; for (const s of st) s.y0 = 0; },
    close() { root.visible = false; shapes.length = 0; },
    up(k) { riseTo = k; }, settle(k) { settleTo = k; }, tint(c, k = 1) { col.set(mix(col.x, c[0], k), mix(col.y, c[1], k), mix(col.z, c[2], k)); }, pulse(k = 1) { pulse = max(pulse, k); }, set spin(v) { spin = v; },
    veil(k, c) { uV.value = k; veil.visible = k > .001; if (c) uVC.value.fromArray(c); },
    // a mark in the sand: world x, z; k runs 0..1 toward the moment it lands. Give it back with drop()
    mark(type, x, z, r, w = .5, yaw = 0) { const m = { type, x, z, r, w, yaw, k: 0, a: 0, to: 1 }; if (shapes.length < MN) shapes.push(m); return m; }, drop(m) { m.to = 0; },
    column(x, z, r, h = 2.6, T = .8) { const f = fl.find(q => !q.on); if (!f) return; f.on = true; f.kind = 0; f.p.set(x, G.height(x, z), z); f.q.identity(); f.r = r; f.h = h; f.t = 0; f.T = T; f.a = 1; f.seed = random(); f.held = false; return f; },
    wave(x, z, h = .7) { const f = fl.find(q => !q.on); if (!f) return null; f.on = true; f.kind = 1; f.p.set(x, G.height(x, z), z); f.q.identity(); f.r = .3; f.h = h; f.t = 0; f.a = 1; f.held = true; f.seed = random(); return f; },
    beam(r = .12) { const f = fl.find(q => !q.on); if (!f) return null; f.on = true; f.kind = 2; f.r = r; f.h = 1; f.t = 0; f.a = 0; f.held = true; f.seed = random(); return f; }, aimBeam(f, from, to) { if (!f) return; f.p.copy(from); D.subVectors(to, from); f.h = max(.01, D.length()); f.q.setFromUnitVectors(Y, D.normalize()); }, free(f) { if (f) { f.held = false; f.t = 0; f.T = .25; f.a0 = f.a; } },
    shots: ball, shoot() { const s = ball.find(q => !q.on); if (s) { s.on = true; s.k = 0; s.spin = random() * TAU; } return s; },
    spark(p, n = 24, c = null, speed = 3, size = .02, g = -3, to = null) { const u = c ?? [col.x, col.y, col.z]; for (let i = 0; i < n; i++) { const s = sparks[sk++ % sparks.length], a = random() * TAU, y = random() * 2 - 1, r = sqrt(1 - y * y), v = speed * (.3 + random()); s.p.copy(p); s.v.set(cos(a) * r * v, y * v + (g < 0 ? 1 : .2), sin(a) * r * v); s.k = 1; s.T = .45 + random() * .7; s.s = size * (.6 + random()); s.c = u; s.g = g; s.to = to; } },
    halo,
    // t: game time, dt: scaled time, a and b: where the two of them stand
    update(dt, real, a, b) {
      if (veil.visible) { uT.value += root.visible ? 0 : real; veil.material.uniforms.uAsp.value = G.cam.aspect; } if (!root.visible) return; uT.value += dt; const T = uT.value, still = G.still; uK.value = rise = damp(rise, riseTo, 1.6, real); settle = damp(settle, settleTo, .9, real); uHeal.value = settle; uPulse.value = pulse; pulse = max(0, pulse - real * 1.8);
      for (let i = 0; i < SN; i++) { const s = st[i], k = ease((rise - s.late * .6) / (1 - s.late * .6)); s.a += s.sp * spin * dt * (still ? .4 : 1) * (1 - .8 * settle); s.d = damp(s.d, pulse, 7, real); const r = s.r + s.d * .55, x = cos(s.a) * r, z = -sin(s.a) * r, g = s.y0 || (s.y0 = 1e-6 + G.height(C.x + x, C.z + z) - C.y), low = g + s.s * .10; if ((i + floor(T * 20)) % 7 === 0) s.y0 = 1e-6 + G.height(C.x + x, C.z + z) - C.y;
        const float = g + s.h + (still ? 0 : .10 * sin(T * .7 + s.wob)), land = ease((settle - s.late * .5) / .5), y = mix(g - s.s * 1.3, mix(float, low, land), k); s.rot += dt * .16 * spin * (1 - land) / (.4 + s.s); M.compose(P.set(x, y, z), Q.setFromAxisAngle(s.ax, s.rot), S.setScalar(s.s)); stones.setMatrixAt(i, M); } stones.instanceMatrix.needsUpdate = true;
      // marks
      for (let i = shapes.length - 1; i >= 0; i--) { const m = shapes[i]; m.a += (m.to - m.a) * (1 - exp(-(m.to ? 12 : 9) * real)); if (!m.to && m.a < .02) shapes.splice(i, 1); } markM.uniforms.uN.value = shapes.length; for (let i = 0; i < shapes.length; i++) { const m = shapes[i]; A[i].set(m.type, m.x - C.x, m.z - C.z, m.k); B[i].set(m.r, m.w, m.yaw, m.a); } if (a) markM.uniforms.uMe.value.set(a.x - C.x, a.z - C.z, b.x - C.x, b.z - C.z);
      // walls of light
      let n = 0; for (const f of fl) { if (!f.on) continue; f.t += dt; if (!f.held) { const k = f.t / f.T; if (k >= 1) { f.on = false; continue; } if (f.kind) f.a = (f.a0 ?? 1) * (1 - k); } M.compose(P.copy(f.p).sub(C), f.q, S.set(f.r, f.kind ? f.h : f.h * ease(f.t / .12), f.r)); flux.setMatrixAt(n, M); fa.setXYZW(n, f.kind, f.held ? 0 : f.t / f.T, f.a, f.seed); n++; } flux.count = n; if (n) flux.instanceMatrix.needsUpdate = fa.needsUpdate = true;
      // shots and their halos
      hn = 0; n = 0; cc[0] = col.x; cc[1] = col.y; cc[2] = col.z; for (const s of ball) { if (!s.on) continue; s.k = min(1, s.k + real * 4); const v = s.v.length(); if (v > .05) Q.setFromUnitVectors(Z, D.copy(s.v).divideScalar(v)); else Q.identity(); Q.multiply(Q2.setFromAxisAngle(Z, s.spin + (uEye.value ? 0 : T * 3))); M.compose(P.copy(s.p).sub(C), Q, S.setScalar(s.s * s.k)); shots.setMatrixAt(n++, M); const tl = min(.12, .9 / (v + 1)); halo(s.p, s.s * 2.3 * s.k, s.back ? GOLD : cc, .85, s.v.x * tl, s.v.y * tl, s.v.z * tl); } shots.count = n; if (n) shots.instanceMatrix.needsUpdate = true;
      for (const s of sparks) { if (s.k <= 0) continue; s.k -= real / s.T; if (s.k <= 0) continue; if (s.to) { D.copy(s.to.position ?? s.to).sub(s.p); const l = D.length(); s.v.addScaledVector(D, real * 26 / (l + .4)).multiplyScalar(exp(-2.6 * real)); if (l < .16) s.k = 0; } else { s.v.y += s.g * real; s.v.multiplyScalar(exp(-1.3 * real)); } s.p.addScaledVector(s.v, real); halo(s.p, s.s, s.c, min(1, s.k * 2.2), s.v.x * .05, s.v.y * .05, s.v.z * .05); }
    },
    // after everything has added its halos for this frame
    flush() { hg.instanceCount = hn; if (hn) { hb.needsUpdate = true; hb.clearUpdateRanges(); hb.addUpdateRange(0, hn * 12); } },
    async warm() { root.visible = veil.visible = true; const c = [flux.count, shots.count]; flux.count = shots.count = 1; hg.instanceCount = 1; try { await G.renderer.compileAsync(G.scene, G.cam); } catch {} [flux.count, shots.count] = c; root.visible = veil.visible = false; },
    get counts() { return { stones: SN * rock.index?.count / 3 || SN * rock.attributes.position.count / 3, flux: flux.count, shots: shots.count, halos: hn }; }
  };
  return api;
}
const Z = new THREE.Vector3(0, 0, 1), GOLD = [1.2, .85, .4];
