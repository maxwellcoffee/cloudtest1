// Panes of glass over pictures and cabinet doors. Each knows the windows across the room (house metres) and shows them where the ray that leaves the eye really meets them after the bounce:
// the bright field keeps its true shape and slides over the picture as one walks by. No second rendering of the room, a few additions per pixel.
//   win: { x | z: plane, a: [from, to] along the wall, y: [bottom, top], blind: height where the lowered blind ends (none: no blind), door: { x | z, a, y } an opening the light has to come through }
import * as THREE from 'three';
const MAX = 3, V = () => new THREE.Vector3();
const FRAG = `uniform vec3 uHome;uniform vec3 uDay;uniform float uGain,uWarp,uHaze;uniform vec2 uSize;uniform int uN;uniform vec4 uRect[${MAX}],uPort[${MAX}];uniform vec4 uPlane[${MAX}];   // rect: a0 a1 y0 y1; plane: axis (0 x, 1 z), where, blind, portal plane (999: none)
varying vec3 vW,vN,vX,vY;varying vec2 vQ;
float inside(vec2 p,vec4 r,float s){vec2 a=smoothstep(-s,s,p-r.xz),b=smoothstep(-s,s,r.yw-p);return a.x*a.y*b.x*b.y;}
vec3 meet(vec3 p,vec3 d,float axis,float at){float t=axis<.5?(at-p.x)/d.x:(at-p.z)/d.z;return vec3(axis<.5?p.z+d.z*t:p.x+d.x*t,p.y+d.y*t,t);}
void main(){vec2 e=vQ*2.-1.;vec3 p=vW-uHome,v=normalize(vW-cameraPosition),n=normalize(vN);if(dot(n,v)>0.)n=-n;
 // rolled glass: nearly flat in the middle, bending a little towards the frame
 vec2 w=vec2(sin(vQ.y*7.+vQ.x*3.)*.35+e.x*e.x*e.x*1.3,sin(vQ.x*6.+1.)*.30+e.y*e.y*e.y*1.1)*uWarp;n=normalize(n+normalize(vX)*w.x+normalize(vY)*w.y);
 vec3 d=reflect(v,n);float c=max(dot(-v,n),0.),fr=.5+.5*pow(1.-c,3.);vec3 col=vec3(0.);float k=0.;
 for(int i=0;i<${MAX};i++){if(i>=uN)break;vec3 h=meet(p,d,uPlane[i].x,uPlane[i].y);if(h.z<=.02)continue;float s=.010+.0045*h.z,m=inside(h.xy,uRect[i],s);if(m<.002)continue;
  if(uPlane[i].w<900.){vec3 q=meet(p,d,uPlane[i].x,uPlane[i].w);m*=inside(q.xy,uPort[i],.006+.004*q.z);}
  float mid=(uRect[i].x+uRect[i].y)*.5;m*=1.-.82*(1.-smoothstep(.026-s,.026+s,abs(h.x-mid)));vec3 sky=mix(vec3(.98,.86,.56),vec3(.96,.92,.74),smoothstep(-.10,.30,d.y));
  if(h.y>uPlane[i].z){float b=fract((h.y-uPlane[i].z)/.045),z=smoothstep(.0,.35,b)*(1.-smoothstep(.72,1.,b));sky=mix(vec3(.42,.40,.36),vec3(.86,.84,.78),mix(z,.6,smoothstep(1.,4.,h.z)));}
  col+=sky*m;k+=m;}
 float a=clamp(k,0.,1.)*uGain*fr*1.35;a=min(a,.86);float room=uHaze*fr;gl_FragColor=vec4((col*a*.36+vec3(.085,.082,.076)*room)*uDay,a*.92+room*.55);
 #include <tonemapping_fragment>
 #include <colorspace_fragment>
}`;
export function pane(G, o, { wins, gain = .75, haze = .10, warp = .006, lift = .004, mat = null, into = null }) {   // o: the flat mesh that lies behind the glass
  o.updateWorldMatrix(true, false); const P = o.geometry.attributes.position, p = V(), up = V(), N = V(), a = V(), b = V(), nq = new THREE.Matrix3().getNormalMatrix(o.matrixWorld), I = o.geometry.index, at = i => I ? I.getX(i) : i;
  if (o.geometry.attributes.normal) { const A = o.geometry.attributes.normal, best = V(); for (let i = 0; i < A.count; i++) { a.fromBufferAttribute(A, i).applyMatrix3(nq).normalize(); best.add(Math.abs(a.x) > .7 && into ? a.multiplyScalar(Math.sign(a.x) * into) : a); } N.copy(best).normalize(); }
  const X = V().crossVectors(V().set(0, 1, 0), N).normalize(), Y = V().crossVectors(N, X).normalize(); let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9, zm = -1e9; const n = I ? I.count : P.count; for (let i = 0; i < n; i++) { p.fromBufferAttribute(P, at(i)).applyMatrix4(o.matrixWorld); const u = p.dot(X), v = p.dot(Y); x0 = Math.min(x0, u); x1 = Math.max(x1, u); y0 = Math.min(y0, v); y1 = Math.max(y1, v); zm = Math.max(zm, p.dot(N)); }
  const w = x1 - x0, h = y1 - y0, g = new THREE.PlaneGeometry(w, h), H = G.house.at(0, 0, 0), day = THREE.ShaderLib.physical.uniforms.uHouse?.value ?? { x: 1, y: 1, z: 1 }, pad = (L, f) => Array.from({ length: MAX }, (_, i) => new THREE.Vector4(...(L[i] ? f(L[i]) : [0, 0, 0, 0])));
  const m = new THREE.ShaderMaterial({ name: 'pane', transparent: true, depthWrite: false, premultipliedAlpha: true, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor, polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -2,
    uniforms: { uHome: { value: H }, uDay: { value: day }, uGain: { value: gain }, uHaze: { value: haze }, uWarp: { value: warp }, uSize: { value: new THREE.Vector2(w, h) }, uN: { value: wins.length }, uRect: { value: pad(wins, q => [...q.a, ...q.y]) }, uPort: { value: pad(wins, q => q.door ? [...q.door.a, ...q.door.y] : [0, 0, 0, 0]) }, uPlane: { value: pad(wins, q => [q.x !== undefined ? 0 : 1, q.x ?? q.z, q.blind ?? 99, q.door ? q.door.x ?? q.door.z : 999]) } },
    vertexShader: 'varying vec3 vW,vN,vX,vY;varying vec2 vQ;void main(){vQ=uv;vec4 w=modelMatrix*vec4(position,1.);vW=w.xyz;mat3 m=mat3(modelMatrix);vN=m*vec3(0.,0.,1.);vX=m*vec3(1.,0.,0.);vY=m*vec3(0.,1.,0.);gl_Position=projectionMatrix*viewMatrix*w;}', fragmentShader: FRAG });
  const q = new THREE.Mesh(g, m), M = new THREE.Matrix4().makeBasis(X, Y, N).setPosition(V().addScaledVector(X, (x0 + x1) / 2).addScaledVector(Y, (y0 + y1) / 2).addScaledVector(N, zm + lift)); q.name = 'pane_noshadow'; q.castShadow = q.receiveShadow = false; q.raycast = () => {}; q.renderOrder = 2;
  const home = o.parent; home.updateWorldMatrix(true, false); q.matrix.copy(home.matrixWorld).invert().multiply(M).decompose(q.position, q.quaternion, q.scale); home.add(q); return { mesh: q, dispose() { q.removeFromParent(); g.dispose(); m.dispose(); } };
}
