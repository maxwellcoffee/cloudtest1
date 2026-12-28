// The light road's one shader. Nothing here is worked out per pixel that a corner of a triangle, a picture or a uniform can hold:
//   colour = map x (baked or surrounding light + sun x a soft shadow of four hardware lookups), haze per vertex, and a film curve without a single pow().
// Only glass, metal and polished floors look at the room's reflection (one lookup). All the finer shaders of the full road are switched off here, at one place: materials made while LITE is on
// ignore onBeforeCompile, relief and gloss maps, coats and sheens. What a thing really needs it says with wear(). keep() lets a few special ones (the demons, the arms) use their own code again.
// On the full road this file does nothing.
import * as THREE from 'three';
import { LITE } from './lite.js';
export { LITE };
const L_ = Math.hypot(.845, .60, .53), SUN = [.845 / L_, .60 / L_, -.53 / L_], S3 = `vec3(${SUN.map(v => v.toFixed(5))})`;
const xyz = () => ({ x: 0, y: 0, z: 0 }), C = THREE.ShaderChunk;
// shared by every material: uSun the light of the sun (already / pi), uSunH how the eye sees it indoors, uSunIn how much more on dark and on white things, uLamp the brightest lamp that is on (xyz, reach), uLampC its colour
const U = { uShadow: { value: null }, uWide: { value: 1 }, uSun: { value: xyz() }, uSunH: { value: xyz() }, uSunIn: { value: { x: 1, y: 1, z: 1 } }, uHouse: { value: { x: 1, y: 1, z: 1 } }, uLamp: { value: { x: 0, y: 0, z: 0, w: 0 } }, uLampC: { value: xyz() }, uIn: { value: 0 } };
export const shared = U, sunAt = SUN;

// ---- film: AgX, its sRGB curve and both matrices in one: matrix, log2, a polynomial of the fifth degree, matrix
const FILM = `highp vec3 film(highp vec3 c){c=mat3(.54481,.14042,.08882,.37380,.75411,.17886,.08138,.10540,.73232)*c;c=clamp(log2(max(c,2e-4))*.060606+.755993,0.,1.);
c=max((((((9.0080*c-26.8505)*c+25.4569)*c-7.27061)*c+.659638)*c-.0087),0.);return clamp(mat3(1.8753,-.32221,-.21179,-.78566,1.34506,-.23794,-.08929,-.02246,1.45092)*c,0.,1.);}`;

const VERT = `#define STANDARD
#include <common>
#include <uv_pars_vertex>
#include <color_pars_vertex>
#include <morphtarget_pars_vertex>
#include <skinning_pars_vertex>
#if defined( SKIN ) || defined( EYE )
uniform float toneMappingExposure,uIn;
#define HELP 9.5
#endif
uniform float fogDensity;uniform vec3 fogColor;uniform sampler2D envMap;uniform float envMapIntensity;uniform bool receiveShadow;
varying vec3 vN;varying vec4 vF;
#ifndef VLIT
varying vec3 vS;
#endif
#ifdef USE_LIGHTMAP
attribute vec4 aLit;centroid varying vec4 vLit;varying vec3 vW;uniform float lightMapIntensity;
#else
varying vec3 vAmb;
#endif
#ifdef LOOK
varying vec3 vV;
#endif
#ifdef SELF
attribute float aHead;varying float vHead;
#endif
#ifdef KEEP
varying vec3 vViewPosition;
#include <normal_pars_vertex>
#endif
#if NUM_DIR_LIGHT_SHADOWS > 0
struct DirectionalLightShadow{float shadowIntensity;float shadowBias;float shadowNormalBias;float shadowRadius;vec2 shadowMapSize;};
uniform DirectionalLightShadow directionalLightShadows[NUM_DIR_LIGHT_SHADOWS];uniform mat4 directionalShadowMatrix[NUM_DIR_LIGHT_SHADOWS];
#endif
#if NUM_POINT_LIGHTS > 0
struct PointLight{vec3 position;vec3 color;float distance;float decay;};uniform PointLight pointLights[NUM_POINT_LIGHTS];
#endif
// what comes from all around on a surface that looks along d: the smallest picture of the reflection atlas, one lookup
vec3 around(vec3 d){vec3 a=abs(d);float f;vec2 u;if(a.x>a.z&&a.x>a.y){f=d.x>0.?0.:3.;u=vec2(d.x>0.?d.z:-d.z,d.y)/a.x;}else if(a.z>a.y){f=d.z>0.?2.:5.;u=vec2(d.z>0.?-d.x:d.x,d.y)/a.z;}else{f=d.y>0.?1.:4.;u=vec2(-d.x,d.y>0.?-d.z:d.z)/a.y;}
 u=(u*.5+.5)*14.+1.;if(f>2.){u.y+=16.;f-=3.;}u.x+=f*16.+288.;vec2 S=vec2(textureSize(envMap,0));u.y+=S.y-64.;return textureLod(envMap,u/S,0.).rgb;}
//VP
void main() {
#include <uv_vertex>
#include <color_vertex>
#include <morphinstance_vertex>
#include <beginnormal_vertex>
#include <morphnormal_vertex>
//VN
#include <skinbase_vertex>
#include <skinnormal_vertex>
#include <defaultnormal_vertex>
#include <begin_vertex>
//VT
#include <morphtarget_vertex>
#include <skinning_vertex>
#include <project_vertex>
vec4 wp=vec4(transformed,1.);
#ifdef USE_INSTANCING
wp=instanceMatrix*wp;
#endif
wp=modelMatrix*wp;vec3 nV=normalize(transformedNormal);vN=(vec4(nV,0.)*viewMatrix).xyz;
vec3 amb=vec3(0.);
#ifdef USE_LIGHTMAP
vLit=aLit;if(aLit.a>.75)vLit=vec4(sqrt(around(vN)*envMapIntensity/max(lightMapIntensity,1e-3)),.5);vW=wp.xyz;
#else
amb=around(dot(nV,normalize(mvPosition.xyz))>.3?-vN:vN)*envMapIntensity; // cloth seen from its wrong side takes the light of the side that is seen
#if NUM_POINT_LIGHTS > 0
for(int i=0;i<NUM_POINT_LIGHTS;i++){vec3 k=pointLights[i].color;if(k.x+k.y+k.z<=0.)continue;vec3 l=pointLights[i].position-mvPosition.xyz;float d=length(l),c=d/max(pointLights[i].distance,1e-3),w=max(0.,1.-c*c*c*c);amb+=k*(w*w*.3183/max(pow(d,pointLights[i].decay),.01)*max(.15+.85*dot(l,nV)/d,0.));}
#endif
#endif
#ifndef VLIT
vS=vec3(.5,.5,-1.);
#if NUM_DIR_LIGHT_SHADOWS > 0
if(receiveShadow){vec3 q=wp.xyz+vN*directionalLightShadows[0].shadowNormalBias;
#ifdef SKIN
q+=${S3}*.055;   // a head does not shade its own edge: the light fades there by itself
#endif
vS=(directionalShadowMatrix[0]*vec4(q,1.)).xyz;vS.z+=directionalLightShadows[0].shadowBias;}
#endif
#endif
#ifdef LOOK
vV=wp.xyz-cameraPosition;
#endif
#ifdef SELF
vHead=aHead;
#endif
#ifdef KEEP
vViewPosition=-mvPosition.xyz;
#include <normal_vertex>
#endif
{vec3 q=wp.xyz-cameraPosition;float l=length(q);q/=l;float hy=cameraPosition.y+q.y*l*.5,k=fogDensity*(1.+.9*exp(-max(hy-2.,0.)*.12)),m=smoothstep(.0022,.0031,fogDensity),x=l*k*mix(.62,1.,m);x*=mix(.40+.58*smoothstep(.45,2.,x),1.,m);
 float s=max(dot(q,${S3}),0.);vF=vec4(fogColor*(.80+.25*s+vec3(1.515,1.192,.75)*(.13*pow(s,5.)+.16*pow(s,42.))),1.-exp(-x));}
//VE
#ifndef USE_LIGHTMAP
#if defined( SKIN ) || defined( EYE )
amb*=mix(1.,sqrt(max(1.,HELP/max(dot(amb,vec3(.2126,.7152,.0722))*3.1416*toneMappingExposure,.3))),uIn);amb=mix(amb,dot(amb,vec3(.2126,.7152,.0722))*mix(vec3(1.10,.985,.90),vec3(1.035,.985,1.03),uIn),.6);   // neither does the sky dye a chin or a nose in the shade violet
#endif
vAmb=amb;
#endif
}`;

// one picture of the reflection atlas at the sharpness that belongs to the roughness, one lookup
const REFL = `vec3 refl(vec3 d,float r){float m=floor(r>=.4?max(-2.,2.-(r-.4)*7.):r>=.21?2.+(.4-r)*10.5:min(-2.*log2(1.16*max(r,.07)),CUBEUV_MAX_MIP)),fi=max(4.-m,0.);m=max(m,4.);float S=exp2(m);vec3 a=abs(d);float f;vec2 u;
 if(a.x>a.z&&a.x>a.y){f=d.x>0.?0.:3.;u=vec2(d.x>0.?d.z:-d.z,d.y)/a.x;}else if(a.z>a.y){f=d.z>0.?2.:5.;u=vec2(d.z>0.?-d.x:d.x,d.y)/a.z;}else{f=d.y>0.?1.:4.;u=vec2(-d.x,d.y>0.?-d.z:d.z)/a.y;}
 u=(u*.5+.5)*(S-2.)+1.;if(f>2.){u.y+=S;f-=3.;}u.x+=f*S+fi*48.;u.y+=4.*(exp2(CUBEUV_MAX_MIP)-S);return textureLod(envMap,u*vec2(CUBEUV_TEXEL_WIDTH,CUBEUV_TEXEL_HEIGHT),0.).rgb;}`;
const HEAD = `uniform vec3 diffuse;uniform vec3 emissive;uniform float opacity;uniform float roughness;uniform float metalness;uniform float fogDensity;uniform float envMapIntensity;uniform vec3 uSun;uniform float uWide;uniform float uSolid;uniform highp sampler2DShadow uShadow;
#ifdef USE_ALPHATEST
uniform float alphaTest;
#endif
varying vec3 vN;varying vec4 vF;
#ifndef VLIT
varying highp vec3 vS;
#endif
#ifdef LOOK
varying vec3 vV;
#endif
#ifdef HAIR
uniform float uShine;uniform vec4 uTint;
#endif
#ifdef SELF
uniform float uSelf;varying float vHead;
#endif
#ifdef USE_LIGHTMAP
uniform sampler2D lightMap;uniform float lightMapIntensity;uniform vec3 uHouse,uSunH,uSunIn;centroid varying vec4 vLit;varying vec3 vW;uniform vec4 uLamp;uniform vec3 uLampC;
#else
varying vec3 vAmb;
#endif
#if defined( LOOK ) && defined( ENVMAP_TYPE_CUBE_UV )
uniform sampler2D envMap;
${REFL}
#endif
#ifdef TONE_MAPPING
${FILM}
#endif
#ifndef VLIT
// lit where nothing stands before the sun, and only where the surface looks towards it. Indoors one lookup of four texels, done by the hardware: a texel is a centimetre there and the stripes of the blinds stay
// clear. Outside a texel is four centimetres wide (uWide): four lookups, weighed as a soft round brush, or every head would be a staircase
float shade(){highp vec2 e=abs(vS.xy-.5);if(max(e.x,e.y)>=.5)return 1.;if(uWide<.5)return textureLod(uShadow,vS,0.);highp float n=float(textureSize(uShadow,0).x);highp vec2 u=vS.xy*n,b=floor(u+.5),s=u+.5-b,w=3.-2.*s,v=1.+2.*s,p=(b-.5+(2.-s)/w-1.)/n,q=(b-.5+s/v+1.)/n;
return (w.x*w.y*textureLod(uShadow,vec3(p,vS.z),0.)+v.x*w.y*textureLod(uShadow,vec3(q.x,p.y,vS.z),0.)+w.x*v.y*textureLod(uShadow,vec3(p.x,q.y,vS.z),0.)+v.x*v.y*textureLod(uShadow,vec3(q,vS.z),0.))/16.;}
#endif
`;
const TAIL = `{float dream=smoothstep(.0022,.0031,fogDensity);c=mix(c,vF.rgb,vF.a*(1.-dream));
#ifdef TONE_MAPPING
c=film(c*toneMappingExposure);c=mix(c,vF.rgb,vF.a*dream);gl_FragColor=vec4(c,alpha);
#else
gl_FragColor=linearToOutputTexel(vec4(mix(c,vF.rgb,vF.a*dream),alpha));
#endif
}`;
const FRAG = `${'#include <common>\n#include <uv_pars_fragment>\n#include <color_pars_fragment>\n'}uniform sampler2D map;
${HEAD}
//FP
void main() {
#ifdef SELF
if(uSelf>.5&&vHead>.30)discard;
#endif
#ifdef VLIT
mediump vec4 t=vec4(1.);
#else
mediump vec4 t=texture2D(map,vMapUv);
#endif
#ifdef FLOOR
float alpha=1.;
#else
float alpha=opacity*t.a;
#endif
//FT
#ifdef USE_ALPHATEST
if(alpha<alphaTest)discard;
#ifdef HAIR
alpha=min(1.,(alpha-alphaTest)*1.2);alpha*=1.+(1.-alpha)*smoothstep(.01,.05,fwidth(vMapUv.x));   // soft tips: the locks are drawn from the head outwards and blended, and leave no depth
#else
alpha=1.;
#endif
#endif
mediump vec3 a=diffuse*t.rgb,amb=vec3(1.),sun=uSun,c;
#ifdef HAIR
a=uTint.rgb*mix(vec3(.5+t.g),diffuse*t.g,uTint.w);
#endif
float lit=1.;
#ifdef USE_COLOR_ALPHA
a*=vColor.rgb;alpha*=vColor.a;
#elif defined( USE_COLOR ) || defined( USE_INSTANCING_COLOR )
a*=vColor;
#endif
#ifndef USE_LIGHTMAP
amb=vAmb;
#endif
vec3 N=normalize(vN);
#if !defined( HAIR ) && !defined( SKIN )   // skin is closed and hair is round as a whole: a triangle that lies the wrong way round is no hole
if(!gl_FrontFacing)N=-N;
#endif
//FA
#ifdef VLIT
c=a*vAmb;
#else
float d=dot(N,${S3});
#ifdef USE_LIGHTMAP
{mediump vec3 h=vLit.a<.25?textureLod(lightMap,vLightMapUv,0.).rgb:vLit.rgb*vLit.rgb;amb*=h*lightMapIntensity*uHouse;
 #ifdef FLOOR
 sun=mix(dot(uSun,vec3(.2126,.7152,.0722))*vec3(1.05,1.,.88),uSun,.30)*2.7;
 #else
 sun=uSunH*mix(uSunIn.x,uSunIn.y,smoothstep(.20,.72,dot(a,vec3(.2126,.7152,.0722))));
 #endif
 if(uLamp.w>0.){vec3 l=uLamp.xyz-vW;float q=dot(l,l),w=max(0.,1.-q*q/(uLamp.w*uLamp.w*uLamp.w*uLamp.w));amb+=uLampC*(w*w*max(dot(l,N),0.)*inversesqrt(q)/(q*.75+.06));}}
#endif
#ifdef SKIN
{sun=mix(sun,dot(sun,vec3(.2126,.7152,.0722))*vec3(1.08,.975,.96),.6)*.88;mediump vec3 w=clamp((vec3(d)+vec3(.34,.20,.14))/vec3(1.34,1.20,1.14),0.,1.);if(d>-.34)w*=shade();c=a*(amb+sun*w);
 float v=max(-dot(normalize(vV),N),0.);c+=(amb+sun*w)*vec3(.050,.044,.042)*(1.-v)*(1.-v)*min(1.,5.*a.g);}   // no shine on the scalp, which is painted as dark as the hair over it
#else
if(d>0.)lit*=d*shade();else lit=0.;
c=a*(amb+sun*lit);
#endif
#endif
#ifdef HAIR
{vec3 V=normalize(vV),T=normalize(vec3(0.,1.,0.)-N*N.y+vec3(1e-3));float h=dot(T,normalize(${S3}-V)),k=1.-h*h;k*=k;k*=k;k*=k;k*=k;float v=dot(T,V);c+=(sun*lit*k*mix(.015,.055,uTint.w)+amb*pow(max(0.,1.-v*v),6.)*mix(.008+.045*N.y*max(N.y,0.)+.016*step(.8,vMapUv.x)*step(vMapUv.x,.9)*smoothstep(.02,.004,fwidth(vMapUv.x)),.005+.017*max(N.y,0.),uTint.w))*uShine*mix(max(t.g*280.-.36,.04),.4+t.g,uTint.w);if(uTint.w<.5)c=dot(c,vec3(.2126,.7152,.0722))*vec3(.96,1.,1.05);
#ifdef TONE_MAPPING
 else c/=1.+dot(c,vec3(.3,.55,.15))*toneMappingExposure*24.;   // dark brown stays dark brown in full sun, not straw
#endif
}
#endif
#if defined( GLOSS ) && defined( ENVMAP_TYPE_CUBE_UV )
{vec3 V=normalize(vV),R=reflect(V,N);float f=1.-max(-dot(V,N),0.);f*=f*f*f;
 #ifdef FLOOR
 R.y=max(R.y,.05);mediump vec3 g=refl(R,.24)*envMapIntensity*uHouse;c+=g*(.035+.50*f)*(.3+t.a);
 #else
 mediump vec3 g=refl(R,roughness)*envMapIntensity;
 #ifdef USE_LIGHTMAP
 g*=uHouse;
 #endif
 c=mix(c,a*g,metalness)+g*(1.-metalness)*(.04+.60*f*(1.-roughness));
 if(alpha<1.)alpha=min(1.,alpha+.5*f);
 #endif
}
#endif
c+=emissive*t.rgb;alpha=max(alpha,uSolid);
//FL
${TAIL}
}`;

// for the few that bring code of their own: the names three.js uses, but the same cheap light
const KEEP = `#define STANDARD
#ifdef PHYSICAL
#define IOR
#define USE_SPECULAR
uniform float ior,specularIntensity;uniform vec3 specularColor;
#endif
#ifdef USE_CLEARCOAT
uniform float clearcoat,clearcoatRoughness;
#endif
varying vec3 vViewPosition;
${HEAD}
#include <common>
#include <uv_pars_fragment>
#include <color_pars_fragment>
#include <map_pars_fragment>
#include <alphahash_pars_fragment>
#include <emissivemap_pars_fragment>
#include <roughnessmap_pars_fragment>
#include <metalnessmap_pars_fragment>
#include <bsdfs>
#include <cube_uv_reflection_fragment>
#include <normal_pars_fragment>
#include <normalmap_pars_fragment>
struct PhysicalMaterial{vec3 diffuseColor,specularColor;float roughness,specularF90,clearcoat,clearcoatRoughness;vec3 clearcoatF0;float clearcoatF90;};vec3 clearcoatSpecularDirect=vec3(0.),clearcoatSpecularIndirect=vec3(0.);
struct DirectionalLight{vec3 direction;vec3 color;};DirectionalLight directionalLights[1];IncidentLight directLight;
void main() {
vec4 diffuseColor=vec4(diffuse,opacity);
#include <clipping_planes_fragment>
ReflectedLight reflectedLight=ReflectedLight(vec3(0.),vec3(0.),vec3(0.),vec3(0.));vec3 totalEmissiveRadiance=emissive;
#include <map_fragment>
#include <color_fragment>
#ifdef USE_ALPHATEST
if(diffuseColor.a<alphaTest)discard;
#endif
#include <alphahash_fragment>
#include <roughnessmap_fragment>
#include <metalnessmap_fragment>
#include <normal_fragment_begin>
#include <normal_fragment_maps>
#ifdef USE_CLEARCOAT
vec3 clearcoatNormal=nonPerturbedNormal;
#endif
#include <emissivemap_fragment>
#include <lights_physical_fragment>
vec3 geometryPosition=-vViewPosition,geometryNormal=normal,geometryViewDir=normalize(vViewPosition);
directionalLights[0].direction=(viewMatrix*vec4(${S3},0.)).xyz;directionalLights[0].color=uSun*3.14159;directLight.direction=directionalLights[0].direction;
{vec3 W=(vec4(normal,0.)*viewMatrix).xyz;float q=dot(W,${S3}),sh=shade(),s=max(q,0.)*sh;directLight.color=directionalLights[0].color*sh;vec3 V=normalize(vV);reflectedLight.directDiffuse=material.diffuseColor*uSun*s;float h=max(dot(W,normalize(${S3}-V)),0.),e=2./max(material.roughness*material.roughness*material.roughness*material.roughness,1e-3);
 reflectedLight.directSpecular=uSun*s*material.specularColor*min(8.,(e+2.)*.125)*exp2(-e*1.44*(1.-h));float f=1.-max(-dot(V,W),0.);f*=f*f*f;
 #ifdef ENVMAP_TYPE_CUBE_UV
 vec3 g=refl(reflect(V,W),material.roughness)*envMapIntensity;reflectedLight.indirectSpecular=g*(material.specularColor+(1.-material.roughness)*f*.5*(1.-material.specularColor))+g*material.clearcoat*(.04+.6*f);
 #endif
 reflectedLight.indirectDiffuse=material.diffuseColor*vAmb;}
#include <lights_fragment_end>
vec3 totalDiffuse=reflectedLight.directDiffuse+reflectedLight.indirectDiffuse,totalSpecular=reflectedLight.directSpecular+reflectedLight.indirectSpecular;
vec3 outgoingLight=totalDiffuse + totalSpecular + totalEmissiveRadiance;
#include <opaque_fragment>
vec3 c=gl_FragColor.rgb;float alpha=max(gl_FragColor.a,uSolid);
${TAIL}
}`;

// ---- what a material says about itself. FLAGS stand in one order, so equal materials share one program
const FLAGS = ['KEEP', 'LOOK', 'VLIT', 'FLOOR', 'GLOSS', 'SKIN', 'HAIR', 'EYE', 'SELF'], own_ = new WeakMap(), kept = new WeakSet(); let all = 0;
const of = m => { let e = own_.get(m); if (!e) own_.set(m, e = { d: {}, u: {}, kind: '', g: null }); return e; };
// wear(material, { flags }, { uniforms }, kind, { VP, VN, VT, VE, FP, FT, FA, FL }): kind names the pieces of code that go to those places of the shader
export function wear(m, d = {}, u = {}, kind, g) { if (!LITE) return m; const e = of(m); Object.assign(e.d, d); Object.assign(e.u, u); if (kind !== undefined) { e.kind += (e.kind && '|') + kind; e.g = { ...e.g }; for (const k in g) e.g[k] = (e.g[k] ?? '') + '\n' + g[k]; } m.needsUpdate = true; return m; }
// keep(material or a tree of them): these use their own code and maps. keep(f): everything made inside f does
export function keep(x) { if (!LITE) return typeof x === 'function' ? x() : x; if (typeof x === 'function') { all++; try { const r = x(); if (r?.isMaterial) kept.add(r); return r; } finally { all--; } } if (x.isMaterial) kept.add(x); else x.traverse(o => { for (const m of o.material ? [o.material].flat() : []) kept.add(m); }); return x; }
// the live shadow map becomes a depth picture that the hardware compares; three.js makes the target itself, so it is dressed at the moment it is handed over
export function shadowOf(light) { if (!LITE) return; let map = light.shadow.map; Object.defineProperty(light.shadow, 'map', { configurable: true, get: () => map, set(t) { map = t; if (t) { const d = new THREE.DepthTexture(t.width, t.height); d.compareFunction = THREE.LessEqualCompare; d.minFilter = d.magFilter = THREE.LinearFilter; d.type = THREE.UnsignedShortType; t.depthTexture = d; t.texture.format = THREE.RedFormat; t.texture.generateMipmaps = false; } U.uShadow.value = t?.depthTexture ?? null; } }); }
// once a frame, before the picture: the sun as house and people see it, and the one lamp that lights the rooms
let slots = [], many = -1, still_ = null; export function frame(scene, sun, glow) { if (!LITE) return; still_(); U.uWide.value = sun.shadow.camera.near === 60 ? 1 : 0; const s = sun.color, k = sun.intensity / Math.PI, a = U.uSun.value, h = U.uSunH.value, i = U.uSunIn.value; a.x = s.r * k; a.y = s.g * k; a.z = s.b * k; const y = .2126 * a.x + .7152 * a.y + .0722 * a.z; h.x = y * 1.05 + (a.x - y * 1.05) * i.z; h.y = y + (a.y - y) * i.z; h.z = y * .9 + (a.z - y * .9) * i.z;
  if (many !== scene.children.length) { many = scene.children.length; slots = scene.children.filter(o => o.isPointLight && (o.isSlot || o === glow)); } let b = null, top = .003; for (const l of slots) { const q = l.visible ? l.intensity * (l.color.r + l.color.g + l.color.b) : 0; if (q > top) { top = q; b = l; } } const p = U.uLamp.value, c = U.uLampC.value; p.w = b ? b.distance || 8 : 0; if (b) { p.x = b.position.x; p.y = b.position.y; p.z = b.position.z; const q = b.intensity / Math.PI; c.x = b.color.r * q; c.y = b.color.g * q; c.z = b.color.b * q; } }

// a mirror's picture is made with the very programs of the picture around it: it holds finished colours, and the glass only shows them
const dressed = new WeakSet(); export function glass(r) {
  const t = r.getRenderTarget(), m = r.material; if (!dressed.has(t)) { dressed.add(t); t.samples = 2; t.isXRRenderTarget = true; t.texture.type = THREE.UnsignedByteType; t.texture.colorSpace = THREE.SRGBColorSpace; t.texture.internalFormat = 'RGBA8'; t.dispose(); }
  if (!dressed.has(m)) { dressed.add(m); m.toneMapped = false; m.fragmentShader = 'uniform vec3 color;uniform sampler2D tDiffuse;varying vec4 vUv;void main(){gl_FragColor=vec4(texture2DProj(tDiffuse,vUv).rgb*min(color*2.,1.),1.);}'; m.needsUpdate = true; }
}

// on the light road the things of a fight are only made ready when a demon is on its way: due(G) is that moment, up to 40 s before
export const due = G => LITE ? new Promise(r => { const t = setInterval(() => { if (G.demons?.current || G.demons?.next < 40 || G.fight?.now || G.mode === 'fight') { clearInterval(t); r(); } }, 300); }) : Promise.resolve();

// soft dark patches: how anybody stands on the ground. set(i, x, y, z, half width, half length, turn, how dark)
export function blobs(scene, n, name) {
  const g = new THREE.PlaneGeometry(2, 2).rotateX(-Math.PI / 2), dark = new THREE.InstancedBufferAttribute(new Float32Array(n), 1), M = new THREE.Matrix4(), Q = new THREE.Quaternion(), Y = new THREE.Vector3(0, 1, 0), at = new THREE.Vector3(), by = new THREE.Vector3(); dark.setUsage(THREE.DynamicDrawUsage); g.setAttribute('aDark', dark);
  const o = new THREE.InstancedMesh(g, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, toneMapped: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -4, blending: THREE.CustomBlending, blendSrc: THREE.ZeroFactor, blendDst: THREE.SrcColorFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor, uniforms: { uOn: { value: 1 } },
    vertexShader: 'attribute float aDark;varying vec2 vP;varying float vD;void main(){vP=uv*2.-1.;vD=aDark;gl_Position=projectionMatrix*modelViewMatrix*instanceMatrix*vec4(position,1.);}', fragmentShader: 'varying vec2 vP;varying float vD;uniform float uOn;void main(){float k=smoothstep(0.,.85,1.-dot(vP,vP));gl_FragColor=vec4(1.-uOn*vD*k*vec3(.94,1.,1.04),1.);}' }), n); o.frustumCulled = false; o.renderOrder = -1; o.name = name; o.raycast = () => {}; scene.add(o);
  return { mesh: o, set(i, x, y, z, w, l, turn, k) { M.compose(at.set(x, y, z), Q.setFromAxisAngle(Y, turn), by.set(w, 1, l)); o.setMatrixAt(i, M); dark.array[i] = k; }, done() { o.instanceMatrix.needsUpdate = dark.needsUpdate = true; } };
}

export const white = new THREE.DataTexture(new Uint8Array([255, 255, 255, 255]), 1, 1); white.needsUpdate = true;
if (LITE) {
  const D_ = THREE.MeshDepthMaterial.prototype, P = THREE.ShaderLib.physical, D = THREE.ShaderLib.depth, base = THREE.MeshStandardMaterial.prototype, phys = THREE.MeshPhysicalMaterial.prototype, isKept = m => all > 0 || kept.has(m);
  P.vertexShader = VERT; P.fragmentShader = FRAG; for (const k of ['uv_pars_vertex', 'uv_pars_fragment']) C[k] = C[k].replace('varying vec2 vLightMapUv', 'centroid varying vec2 vLightMapUv');
  C.lights_fragment_end = ''; C.lights_physical_fragment = `PhysicalMaterial material;material.diffuseColor=diffuseColor.rgb*(1.-metalnessFactor);material.specularColor=mix(vec3(.04),diffuseColor.rgb,metalnessFactor);material.roughness=max(roughnessFactor,.07);material.specularF90=1.;
#ifdef USE_CLEARCOAT
material.clearcoat=clearcoat;material.clearcoatRoughness=clearcoatRoughness;
#else
material.clearcoat=0.;material.clearcoatRoughness=0.;
#endif`;
  // what throws a shadow only leaves its depth
  D.fragmentShader = '#include <common>\n#include <uv_pars_fragment>\n#include <map_pars_fragment>\n#include <alphatest_pars_fragment>\nvoid main() {\nvec4 diffuseColor=vec4(1.);\n#include <map_fragment>\n#include <alphatest_fragment>\ngl_FragColor=vec4(1.);}';
  const own = t => t.replace(/\bv([NSFVWP]|Amb|Lit)\b/g, 'k_$1');   // names of its own, so a guest's code may use these
  const common = function (s) { const e = own_.get(this), m = this; Object.assign(s.uniforms, U, e?.u); s.uniforms.uSolid = { get value() { return m._clear ? 0 : 1; } }; if (kept.has(this)) { s.fragmentShader = own(KEEP); s.vertexShader = own(VERT); } if (e?.g) for (const k in e.g) { const t = k[0] === 'V' ? 'vertexShader' : 'fragmentShader', q = s[t].replace('//' + k, () => e.g[k]); if (q === s[t]) console.warn('plain.js: no place', k); s[t] = q; } };
  // three.js makes a program for each way a material is drawn. The one shader here serves them all, so while a program is being chosen (from its first look at defines to the key at the end)
  // every material gives the same answers; for drawing it gives its own
  let asking = null; still_ = () => { asking = null; };
  const plainKey = function () { asking = null; return own_.get(this)?.kind ?? ''; }, def = (p, k, get, set) => Object.defineProperty(p, k, { get, set, enumerable: false, configurable: true });
  def(base, 'onBeforeCompile', function () { if (!kept.has(this)) return common; const f = this._hook; return function (s, r) { common.call(this, s); f?.call(this, s, r); }; }, function (f) { if (isKept(this)) { kept.add(this); this._hook = f; } });
  def(base, 'customProgramCacheKey', function () { asking = null; return kept.has(this) ? this._key ?? (() => (this._hook ?? '').toString()) : plainKey; }, function (f) { if (isKept(this)) { kept.add(this); this._key = f; } });
  def(base, 'defines', function () { asking = this; const e = own_.get(this), d = { STANDARD: '' }, k = e?.d ?? {}; if (kept.has(this)) { d.KEEP = 1; d.LOOK = 1; if (this.isMeshPhysicalMaterial) d.PHYSICAL = ''; if (k.SELF) d.SELF = 1; return d; }
    const plain_ = k.SKIN || k.HAIR || k.EYE || k.VLIT || e?.kind && !k.GLOSS, gloss = !plain_ && (k.GLOSS || !k.FLOOR && (this.metalness > .3 || this.roughness < .34 || this._coat > .3)); for (const f of FLAGS) if (k[f] || f === 'GLOSS' && gloss || f === 'LOOK' && (gloss || k.SKIN || k.HAIR || k.EYE)) d[f] = 1; return d; }, function (v) { this._defs = v; });
  // a picture is always there (one white texel if need be): with and without are the same program
  Object.defineProperty(base, 'map', { get() { return this._map ?? white; }, set(t) { this._map = t; }, enumerable: true, configurable: true });
  const MAPS = ['normalMap', 'roughnessMap', 'metalnessMap', 'aoMap', 'bumpMap', 'displacementMap', 'alphaMap', 'emissiveMap']; for (const k of MAPS) Object.defineProperty(base, k, { get() { return kept.has(this) || all ? this['_' + k] ?? null : null; }, set(t) { this['_' + k] = t; if (t && k === 'metalnessMap' && !isKept(this)) { this.metalness = 0; this.roughness = Math.max(this.roughness, .6); } if (t && k === 'emissiveMap' && t !== this._map) this._map ??= t; }, enumerable: true, configurable: true });
  def(base, 'alphaToCoverage', () => false, () => {}); def(base, 'forceSinglePass', () => true, () => {});
  for (const p of [base, D_, THREE.MeshBasicMaterial.prototype]) { def(p, 'side', function () { return asking === this ? THREE.DoubleSide : this._side ?? THREE.FrontSide; }, function (v) { this._side = v; }); if (p !== base) { const key = p.customProgramCacheKey; def(p, 'defines', function () { asking = this; }, () => {}); def(p, 'customProgramCacheKey', function () { asking = null; return this._key ?? key; }, function (f) { this._key = f; }); } }
  { const p = THREE.MeshBasicMaterial.prototype; def(p, 'transparent', function () { return asking === this || (this._clear ?? false); }, function (v) { this._clear = v; }); }
  def(base, 'flatShading', function () { return kept.has(this) && !!this._flat; }, function (v) { this._flat = v; });
  def(base, 'transparent', function () { return asking === this || (this._clear ?? false); }, function (v) { this._clear = v; });
  // the fourth number of a colour is how much one sees of a thing: only things one can see through need it
  def(base, 'vertexColors', function () { return this._tint ? this._clear || this.alphaTest > 0 || kept.has(this) || 1 : false; }, function (v) { this._tint = !!v; });
  for (const k of ['clearcoat', 'transmission', 'sheen', 'iridescence', 'anisotropy', 'dispersion']) { def(phys, k, function () { return kept.has(this) && k === 'clearcoat' ? this._coat ?? 0 : 0; }, function (v) { if (k === 'clearcoat') this._coat = v; if (k === 'transmission' && v > .05) { this.transparent = true; this.opacity = Math.min(this.opacity, .3); } }); }
  for (const k of ['specularIntensityMap', 'specularColorMap', 'clearcoatMap', 'clearcoatNormalMap', 'clearcoatRoughnessMap', 'thicknessMap', 'transmissionMap', 'sheenColorMap', 'sheenRoughnessMap', 'iridescenceMap', 'iridescenceThicknessMap', 'anisotropyMap']) def(phys, k, () => null, () => {});
  for (const p of [base, phys]) { const copy = p.copy; p.copy = function (m) { copy.call(this, m); for (const k of [...MAPS, 'coat']) if (m['_' + k] !== undefined) this['_' + k] = m['_' + k]; const e = own_.get(m); if (e) own_.set(this, { d: { ...e.d }, u: { ...e.u }, kind: e.kind, g: e.g }); if (kept.has(m)) { kept.add(this); this._coat = m._coat; } return this; }; }
}
