// Jealousy: two faces on one body that cannot stop checking each other; healed, they lean brow to brow.
import { uniforms, dress } from '../shade.js';
import { damp } from '../num.js';
import { NOISE, healing, lacquer, particles, temper, wipe } from './kit.js';
const { sin, cos, max, min, random, PI } = Math, LOOK = {
  lurk: { snarl: .1, open: 0, hurt: 0, hot: .55 }, fight: { snarl: .85, open: .1, hurt: 0, hot: 1.1 }, stagger: { snarl: 0, open: .05, hurt: .95, hot: .3 }, healed: { snarl: 0, open: 0, hurt: 0, hot: .5 } };
export default { id: 'jealousy', colour: [.12, .85, .55], create(THREE, gltf) {
  const object = new THREE.Group(), body = gltf.scene.clone(true); object.add(body); object.name = 'jealousy';
  const head = body.getObjectByName('head'), eyes = [0, 1, 2, 3].map(i => body.getObjectByName('eye' + i)), key = head.morphTargetDictionary, w = head.morphTargetInfluences, { keys, eyes: seat } = head.userData, slot = keys.map(k => key[k]), u = uniforms({ uT: 0, uHot: .5, uHeal: 0, uPx: 600 });
  const skin = lacquer(head, { metalnessMap: null, metalness: 0, clearcoat: .55, clearcoatRoughness: .22, iridescence: .32, iridescenceIOR: 1.45, iridescenceThicknessRange: [180, 420], envMapIntensity: 1 });
  const eye = eyes[0].material.clone(); for (const e of eyes) { e.material = eye; e.castShadow = true; } head.castShadow = head.receiveShadow = true; eye.emissive.setRGB(.55, .85, .12);
  healing(eye, u.uHeal, 'jealousy', '.050', '.080', 'float lum=dot(healed,vec3(.35,.5,.15));healed=mix(healed,mix(vec3(.92,.50,.09),vec3(.03,.34,.33),smoothstep(.075,.175,er))*(.22+1.25*lum),1.-smoothstep(.178,.192,er));');
  dress(skin, 'demon-jealousy', { uT: u.uT, uHot: u.uHot, uHeal: u.uHeal }, { common: 'varying vec3 vO;', begin_vertex: 'vO=position;' }, { common: `varying vec3 vO;uniform float uT,uHot,uHeal;float gHeal;${NOISE}`,
      map_fragment: '{float n=n3(vO*6.);gHeal=smoothstep(n*.7,n*.7+.3,uHeal);float l=dot(diffuseColor.rgb,vec3(.3,.5,.2));vec3 pearl=mix(vec3(.030,.150,.175),vec3(.40,.60,.52),smoothstep(.0,.26,l));pearl=mix(pearl,vec3(.74,.50,.42),.9*smoothstep(.012,.06,diffuseColor.r-diffuseColor.g));diffuseColor.rgb=mix(diffuseColor.rgb,pearl,gHeal*.82);}',
      '=emissivemap_fragment': 'float g=texture2D(emissiveMap,vEmissiveMapUv).r,thin=texture2D(roughnessMap,vRoughnessMapUv).b;float side=sign(vO.x),wave=.5+.5*sin(uT*(2.2+uHot)+vO.y*14.+side*1.57);vec3 lit=mix(mix(vec3(.10,1.3,.62),vec3(.75,1.25,.05),step(vO.x,0.)),vec3(1.15,.72,.34),gHeal);totalEmissiveRadiance=lit*g*mix(uHot*(.35+1.5*wave*wave),.55+.12*sin(uT*1.2),gHeal)+diffuseColor.rgb*thin*mix(.28,.38,gHeal);' });
  
  const stream = particles(150, (a, i) => { a[i] = random(); a[i + 1] = random() - .5; a[i + 2] = random() - .5; }, u,
    `void main(){vR=rnd;float t=fract(uT*mix(.22,.06,uHeal)*(.6+.7*rnd.y)+rnd.x);vL=t;float s=rnd.w<.62?1.:-1.;vec3 a=vec3(-.045*s,.045,.050),b=vec3(.045*s,.06,.050),m=vec3(0,.05+position.y*.26,.10+.10*position.z);vec3 p=mix(mix(a,m,t),mix(m,b,t),t)+position*.03;float o=rnd.x*6.283+uT*(.25+.2*rnd.y);vec3 q=vec3(cos(o)*(.24+.09*rnd.z),-.02+.36*position.y+.03*sin(uT*.6+rnd.w*9.),sin(o)*(.22+.08*rnd.z));p=mix(p,q,smoothstep(rnd.z*.6,rnd.z*.6+.4,uHeal));vec4 v=modelViewMatrix*vec4(p,1.);gl_Position=projectionMatrix*v;gl_PointSize=max(1.4,uPx*.0062*(.4+rnd.z*rnd.z*1.3)/-v.z);if(rnd.y>.10+.55*uHot+.8*uHeal)gl_PointSize=0.;}`,
    `void main(){float d=length(gl_PointCoord-.5)*2.,o=smoothstep(1.,0.,d);o*=o*smoothstep(0.,.15,vL)*smoothstep(1.,.8,vL);gl_FragColor=vec4(mix(mix(vec3(.25,1.5,.7),vec3(1.1,1.5,.1),step(vR.w,.62)),vec3(1.5,.95,.45),uHeal)*o,1.);`, THREE.AdditiveBlending);
  const ink = particles(46, (a, i) => { const t = random() * 2 * PI; a[i] = cos(t) * .04; a[i + 1] = -.12 - random() * .16; a[i + 2] = -.02 + sin(t) * .04; }, u,
    `void main(){vR=rnd;float t=fract(uT*.11*(.7+.6*rnd.y)+rnd.x);vL=t;vec3 p=position;p.y-=.05*t+.16*t*t;p.x+=(rnd.z-.5)*.30*t+.03*sin(uT*.6+rnd.w*6.3+t*4.)*t;p.z+=(rnd.w-.5)*.24*t-.05*t;vec4 v=modelViewMatrix*vec4(p,1.);gl_Position=projectionMatrix*v;gl_PointSize=min(uPx*mix(.035,.17,sqrt(t))/-v.z,300.);}`,
    `void main(){vec2 c=gl_PointCoord-.5;float d=length(c)*2.,a=vR.w*6.3+vL;vec2 q=mat2(cos(a),-sin(a),sin(a),cos(a))*c;float n=n3(vec3(q*5.+vR.xy*20.,vL*2.5+vR.z*9.))*.6+n3(vec3(q*12.+vR.yz*20.,vL*3.))*.4;float o=smoothstep(1.,.2,d+.8*(n-.35))*smoothstep(0.,.15,vL)*pow(1.-vL,1.4)*mix(.42,.0,uHeal);gl_FragColor=vec4(vec3(.004,.032,.034)*(.6+n),o);`, THREE.NormalBlending);
  object.add(ink, stream); ink.renderOrder = 2; stream.renderOrder = 3;
  // each face keeps its own temper: [gaze yaw, pitch, target yaw, target pitch, next change]
  const G = [new Float64Array(5), new Float64Array(5)]; G[0][0] = -1; G[1][0] = 1.05; let blinkAt = 1.5, blink = 0, m = { jolt: 0, phase: 0 }; const now = { snarl: 0, open: 0, hurt: 0, hot: .5 };
  return { object, update(dt, s) {
    dt = min(dt, .1); const { heal, live, fight, lurk, jolt, phase } = temper(LOOK, now, m, s, dt, 2.6, 1.3, .4);
    const breath = .5 + .5 * sin(phase), sneer = max(0, sin(phase * .29)) ** 4;
    w[key.snarl] = live * min(1, now.snarl + .1 * breath + (lurk ? .25 * s.near + .22 * sneer : 0)) * (1 - .7 * jolt); w[key.hurt] = live * min(1, max(now.hurt + .05 * sin(phase * 2.1), jolt)); w[key.open] = min(1, max(s.open * (1 - .85 * heal), live * (now.open + .05 * breath + .3 * jolt + (fight ? .35 * max(0, sin(phase * .83)) ** 4 : 0)))); w[key.soft] = heal * (.95 + .05 * breath);
    if ((blinkAt -= dt) < 0) { blink = 1; blinkAt = 1.5 + random() * 4.5; } blink = max(0, blink - dt * (heal > .5 ? 2.6 : 6)); w[key.blink] = min(1, sin(PI * blink)) * (1 - .55 * w[key.soft]) * (1 - .5 * w[key.hurt]);
    for (let f = 0; f < 2; f++) { const g = G[f], sg = f ? 1 : -1, watch = lurk ? (f ? .82 : .6) - .35 * s.near : fight ? .22 : .3;
      if ((g[4] -= dt) < 0) { const other = random() < watch * live, down = s.mood === 'stagger'; g[2] = sg * (other ? 1.00 + random() * .12 : .16 + random() * .12 + (down ? .5 : 0)); g[3] = down ? .3 : (random() - .5) * .12; g[4] = other ? .8 + random() * 2.2 : .35 + random() * (fight ? 2.4 : 1.1); }
      const ty = heal > .5 ? sg * .80 : g[2], tp = heal > .5 ? .13 : g[3]; g[0] = damp(g[0], ty, heal > .5 ? 3 : 24, dt); g[1] = damp(g[1], tp, 18, dt); eyes[f * 2].rotation.set(g[1], g[0], 0); eyes[f * 2 + 1].rotation.set(g[1], g[0], 0); }
    for (let i = 0; i < 4; i++) { const a = seat[i], b = a[0], p = eyes[i].position; let x = b[0], y = b[1], z = b[2]; for (let k = 1; k < a.length; k++) { const m = w[slot[k]]; x += m * (a[k][0] - b[0]); y += m * (a[k][1] - b[1]); z += m * (a[k][2] - b[2]); } p.set(x, y, z); }
    u.uT.value = s.time; u.uHeal.value = heal; u.uHot.value = now.hot * (.9 + .2 * breath) + .25 * s.near + .9 * jolt + .4 * s.open; eye.emissiveIntensity = (fight ? .5 : .32) * live + .04; skin.iridescence = .32 + .4 * heal;
    const tr = (s.mood === 'stagger' ? .002 : .0004) * live + .009 * jolt; body.position.set(.010 * sin(phase * .41) * live + tr * sin(s.time * 57), .009 * sin(phase * .7) + tr * sin(s.time * 49 + 1), -.03 * jolt); body.rotation.set(-.16 * jolt + .07 * now.hurt * live, .16 * sin(phase * .33) * live * (lurk ? 1 : .4), .07 * sin(phase * .47) * live + .03 * sin(phase * .5) * heal);
  }, dispose() { wipe(skin, eye, stream, ink); } };
} };
