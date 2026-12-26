// Control: a lacquered face built like a violin and strung like a puppet, pulling its own strings. Healed, the cords go slack and the bare wood shows.
import * as THREE from 'three';
import { geometry, uniforms, dress } from '../shade.js';
import { damp } from '../num.js';
import { NOISE, healing, lacquer, particles, temper, wipe } from './kit.js';
const { sin, cos, max, min, exp, random, PI } = Math, LOOK = {
  lurk: { snarl: .08, hurt: 0, hot: .35, slack: 0 }, fight: { snarl: .9, hurt: 0, hot: 1, slack: 0 }, stagger: { snarl: 0, hurt: .95, hot: .15, slack: .45 }, healed: { snarl: 0, hurt: 0, hot: 0, slack: 1 } };
// All strings in one mesh. Ends come in as uniforms, the vertex shader hangs the curve between them.
function strings(n, u) {
  const S = 16, R = 4, p = [], a = [], ix = []; for (let i = 0; i < n; i++) for (let k = 0; k <= S; k++) for (let j = 0; j < R; j++) { const t = j / R * 2 * PI; p.push(cos(t), sin(t), 0); a.push(i, k / S); if (k < S) { const o = (i * (S + 1) + k) * R, b = o + j, c = o + (j + 1) % R; ix.push(b, c, b + R, c, c + R, b + R); } }
  const g = geometry({ position: p, normal: p, aS: [a, 2] }, ix); g.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, .1, 0), .7);
  const m = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: .35, metalness: .6 }); dress(m, 'demon-strings', u, { common: `attribute vec2 aS;uniform vec3 uA[${n}],uB[${n}];uniform float uT,uHot,uSlack,uPluck;varying vec3 vS;vec3 hang(vec3 a,vec3 b,float t,float i){vec3 p=mix(a,b,t);float cord=step(11.5,i),k=4.*t*(1.-t),l=length(b-a);p.y-=k*uSlack*l*mix(.0,.30,cord);p.x+=k*uSlack*(cord*sign(a.x)*(.10+.035*sin(i*2.4+uT*.5+t*3.))+(1.-cord)*((mod(i,4.)-1.5)*.0042+.0012*sin(i*4.+t*6.)));p.z+=k*uSlack*(cord*.10*cos(i*1.7+uT*.43)+(1.-cord)*.006);p.x+=sin(3.1416*t)*(uPluck*.012+uHot*.0012)*sin(uT*(70.+i*7.)+i);return p;}`,
    '=beginnormal_vertex': 'int si=int(aS.x+.5);vec3 sa=uA[si],sb=uB[si],sp=hang(sa,sb,aS.y,aS.x),sd=normalize(hang(sa,sb,aS.y+.02,aS.x)-hang(sa,sb,aS.y-.02,aS.x)),sx=normalize(cross(sd,abs(sd.z)>.9?vec3(1,0,0):vec3(0,0,1))),sy=cross(sx,sd);vec3 objectNormal=sx*position.x+sy*position.y;vS=vec3(aS,step(11.5,aS.x));',
    '=begin_vertex': 'float sr=max(mix(.00055,.0011,vS.z),.00026*length((modelViewMatrix*vec4(sp,1.)).xyz));vec3 transformed=sp+objectNormal*sr;' }, { common: 'varying vec3 vS;uniform float uT,uHot,uHeal;', '=color_fragment': 'diffuseColor.rgb=mix(mix(vec3(.80,.74,.62),vec3(.42,.012,.016),vS.z),vec3(.88,.62,.28),uHeal*.85);', '=emissivemap_fragment': 'float pulse=pow(.5+.5*sin(vS.y*9.-uT*7.+vS.x*1.3),6.);totalEmissiveRadiance+=vec3(1.5,.05,.03)*uHot*(.12+1.3*pulse)*vS.z+vec3(.30,.16,.05)*uHeal;' });
  const o = new THREE.Mesh(g, m); o.castShadow = false; return o;
}

export default { id: 'control', colour: [.85, .10, .08], create(_, gltf) {
  const object = new THREE.Group(), body = gltf.scene.clone(true); object.add(body); body.scale.setScalar(1.35); object.name = 'control';
  const head = body.getObjectByName('head'), eyes = [body.getObjectByName('eye0'), body.getObjectByName('eye1')], key = head.morphTargetDictionary, w = head.morphTargetInfluences, { keys, anchors } = head.userData, N = anchors.length / 2, vecs = () => Array.from({ length: N }, () => new THREE.Vector3());
  const u = uniforms({ uT: 0, uHot: .3, uHeal: 0, uPx: 600, uSlack: 0, uPluck: 0, uA: vecs(), uB: vecs() }), slot = keys.map(k => key[k]);
  const skin = lacquer(head, { clearcoat: 1, clearcoatRoughness: .09, envMapIntensity: 1, emissiveMap: null }); skin.emissive.setRGB(0, 0, 0);
  const eye = eyes[0].material.clone(); for (const e of eyes) { e.material = eye; e.castShadow = true; } head.castShadow = head.receiveShadow = true; eye.emissive.setRGB(1, .24, .02);
  healing(eye, u.uHeal, 'control', '.043', '.066');
  dress(skin, 'demon-control', { uHeal: u.uHeal }, { common: 'varying vec3 vO;', begin_vertex: 'vO=position*.62;' }, { common: `varying vec3 vO;uniform float uHeal;float gHeal;${NOISE}`,
    map_fragment: `{float n=n3(vO*26.)*.6+n3(vO*70.)*.4;gHeal=smoothstep(n*.8+.02,n*.8+.12,uHeal);float rim=smoothstep(n*.8-.05,n*.8+.03,uHeal)*(1.-gHeal);vec2 q=vO.xz+vec2(-.02,.25)+.007*vec2(n3(vO*14.),n3(vO*14.+9.));float ring=.5+.5*sin(length(q)*640.+4.*n3(vec3(vO.x*20.,vO.y*5.,vO.z*20.))),fib=n3(vec3(vO.x*420.,vO.y*24.,vO.z*420.));float l=dot(diffuseColor.rgb,vec3(.4,.4,.2));vec3 honey=mix(vec3(.44,.205,.075),vec3(.62,.34,.14),ring*.45+fib*.55)*mix(.8,1.1,smoothstep(.02,.10,l));honey=mix(honey*vec3(.36,.29,.25),honey,smoothstep(.009,.026,l));diffuseColor.rgb=mix(diffuseColor.rgb,honey,gHeal*(1.-smoothstep(.35,.5,l)));diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.72,.55,.36),rim*.7);}`,
    roughnessmap_fragment: 'roughnessFactor=mix(roughnessFactor,.50,gHeal);',
    lights_physical_fragment: 'material.clearcoat*=1.-.72*gHeal;material.clearcoatRoughness=mix(material.clearcoatRoughness,.3,gHeal);' });
  
  const cords = strings(N, u); body.add(cords);
  const flakes = particles(70, (a, i) => { const t = random() * 2 * PI, y = random(); a[i] = cos(t) * .115; a[i + 1] = y * .36 - .17; a[i + 2] = sin(t) * .12; }, u,
    `uniform float uPluck;void main(){vR=rnd;float t=fract(uT*mix(.30,.07,uHeal)*(.6+.7*rnd.y)+rnd.x);vL=t;vec3 p=position*(1.+t*mix(.5,.9,uHeal));p.y+=mix(-.45*t*t,.10*sin(uT*.5+rnd.w*9.)*t+.12*t,uHeal);p.x+=.03*sin(t*8.+rnd.w*20.);vec4 v=modelViewMatrix*vec4(p,1.);gl_Position=projectionMatrix*v;gl_PointSize=max(1.4,uPx*mix(.006,.0045,uHeal)*(.4+rnd.z)/-v.z);if(rnd.x>.10+.35*uHot+uPluck+.8*uHeal)gl_PointSize=0.;}`,
    `void main(){vec2 c=gl_PointCoord-.5;float a=vR.w*9.+vL*14.;c=mat2(cos(a),-sin(a),sin(a),cos(a))*c;c.y*=1.+1.6*abs(sin(vL*17.+vR.z*9.));float chip=step(max(abs(c.x)+.3*c.y,abs(c.y)),.33),dot=smoothstep(.5,.05,length(gl_PointCoord-.5));float o=mix(chip,dot*.8,uHeal)*smoothstep(0.,.08,vL)*smoothstep(1.,.6,vL);gl_FragColor=vec4(mix(mix(vec3(.20,.008,.010),vec3(.012),step(.6,vR.y)),vec3(1.2,.74,.28),uHeal),o);`, THREE.NormalBlending);
  object.add(flakes); flakes.scale.setScalar(1.22); flakes.renderOrder = 2;
  let blinkAt = 2, blink = 0, tick = 0, gx = 0, gy = 0, ex = 0, ey = 0, tilt = 0, tiltTo = 0, clack = 0; const m = { jolt: 0, phase: 0 }, now = { snarl: 0, hurt: 0, hot: .3, slack: 0 };
  const place = (v, a) => { const b = a[0]; let x = b[0], y = b[1], z = b[2]; for (let k = 1; k < a.length; k++) { const m = w[slot[k]]; if (m) { x += m * (a[k][0] - b[0]); y += m * (a[k][1] - b[1]); z += m * (a[k][2] - b[2]); } } v.set(x, y, z); };
  return { object, update(dt, s) {
    dt = min(dt, .1); const { heal, live, fight, lurk, jolt, phase } = temper(LOOK, now, m, s, dt, 2.4, 1.1, 0, 9); clack *= exp(-16 * dt);
    if ((tick -= dt) < 0) { tick = heal > .5 ? 2.5 : fight ? .35 + random() * .5 : .7 + random() * 1.6; tiltTo = (random() - .5) * (fight ? .22 : .30); if (random() < .7) { gx = (random() - .5) * (lurk ? .5 * (1 - .7 * s.near) : .1); gy = (random() - .5) * .14; } if (random() < .45) clack = 1; } tilt = damp(tilt, tiltTo * live, heal > .5 ? 2 : 26, dt); ex = damp(ex, gx * live, 40, dt); ey = damp(ey, gy * live, 40, dt); for (const e of eyes) e.rotation.set(-ey, ex, 0);
    w[key.snarl] = live * min(1, now.snarl + (lurk ? .35 * s.near : 0)) * (1 - .7 * jolt); w[key.hurt] = live * min(1, max(now.hurt, jolt)); w[key.open] = min(1, max(s.open * (1 - .8 * heal), live * ((fight ? .4 : .10) * clack + .25 * jolt))) * (1 - .35 * w[key.snarl]); w[key.soft] = heal; const br = .5 + .5 * sin(phase * .9);
    if ((blinkAt -= dt) < 0) { blink = 1; blinkAt = 1.6 + random() * 3.5; } blink = max(0, blink - dt * (heal > .5 ? 2.4 : 7)); w[key.blink] = (heal > .5 ? sin(PI * blink) : min(1, 2.2 * sin(PI * blink))) * (1 - .35 * w[key.soft]);
    u.uT.value = s.time; u.uHeal.value = heal; u.uHot.value = live * (now.hot * (.8 + .3 * br) + .3 * s.near) + .6 * jolt * live; u.uSlack.value = max(heal, now.slack * live, 0) + .15 * jolt; u.uPluck.value = max(jolt, .35 * clack * live); eye.emissiveIntensity = live * (fight ? 1.1 : .35);
    for (let i = 0; i < N; i++) { place(u.uA.value[i], anchors[i * 2]); place(u.uB.value[i], anchors[i * 2 + 1]); }
    const tr = (s.mood === 'stagger' ? .0015 : 0) * live + .008 * jolt; body.position.set(tr * sin(s.time * 63), .006 * sin(phase * .6) + .010 * heal * sin(s.time * .9) + tr * sin(s.time * 51 + 1), -.03 * jolt); body.rotation.set(-.16 * jolt + .10 * now.hurt * live + .06 * heal, tilt * .5, tilt * .55 + .07 * heal * sin(s.time * .5) + .10 * now.hurt * live);
  }, dispose() { wipe(skin, eye, cords, flakes); } };
} };
