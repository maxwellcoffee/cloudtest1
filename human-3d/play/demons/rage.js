// Rage: a skull of cooled lava. The hotter it gets, the more its seams open; healed, it is a banked hearth.
import { uniforms, dress } from '../shade.js';
import { damp } from '../num.js';
import { NOISE, healing, particles, temper, wipe } from './kit.js';
const { sin, cos, max, min, random, PI } = Math, LOOK = {
  lurk: { snarl: .22, open: .04, hurt: 0, hot: .62 }, fight: { snarl: .85, open: .12, hurt: 0, hot: 1.15 }, stagger: { snarl: 0, open: .1, hurt: .9, hot: .4 }, healed: { snarl: 0, open: 0, hurt: 0, hot: .5 } };
export default { id: 'rage', colour: [1, .28, .05], create(THREE, gltf) {
  const object = new THREE.Group(), body = gltf.scene.clone(true); object.add(body); object.name = 'rage';
  const head = body.getObjectByName('head'), eyes = [body.getObjectByName('eye0'), body.getObjectByName('eye1')], key = head.morphTargetDictionary, w = head.morphTargetInfluences, u = uniforms({ uT: 0, uHot: .6, uHeal: 0, uPx: 600 });
  const skin = head.material = head.material.clone(), eye = eyes[0].material.clone(); eyes[0].material = eyes[1].material = eye; for (const m of [head, ...eyes]) { m.castShadow = true; m.receiveShadow = m === head; }
  healing(eye, u.uHeal, 'rage', '.040', '.062');
  skin.envMapIntensity = 1; dress(skin, 'demon-rage', { uT: u.uT, uHot: u.uHot, uHeal: u.uHeal }, { common: 'varying vec3 vO;', begin_vertex: 'vO=position;' }, { common: `varying vec3 vO;uniform float uT,uHot,uHeal;${NOISE}`,
      map_fragment: '{float l=dot(diffuseColor.rgb,vec3(.4,.4,.2));vec3 clay=mix(vec3(.045,.016,.010),vec3(.215,.092,.050),smoothstep(.004,.13,l));diffuseColor.rgb=mix(diffuseColor.rgb,mix(clay,diffuseColor.rgb,smoothstep(.2,.45,l)),uHeal*.92);}',
      '=emissivemap_fragment': 'float g=texture2D(emissiveMap,vEmissiveMapUv).r,n=n3(vO*7.+vec3(0,-uT*.35,uT*.12)),f=n3(vO*22.+vec3(uT*.5,-uT*.8,0));float h=g*mix(uHot*(.45+.9*n)+.12*uHot*f,.42+.16*sin(uT*1.1),uHeal);vec3 fire=mix(vec3(.55,.045,.0),vec3(1.15,.27,.008),smoothstep(.05,.45,h));fire=mix(fire,vec3(1.35,.52,.04),smoothstep(.5,1.4,h));totalEmissiveRadiance=mix(fire*h*1.2,vec3(1.35,.25,.006)*h*4.2,uHeal);diffuseColor.rgb*=mix(1.,1.-.8*smoothstep(.06,.4,g),uHeal);' });
  eye.emissive.setRGB(1, .36, .01);
  const rise = `void main(){vR=rnd;float life=fract(uT*RATE+rnd.x);vL=life;`, smoke = particles(70, (a, i, k) => { const nose = k % 5 === 0, s = k % 2 ? 1 : -1, t = random() * 2 * PI, r = .1 * random() ** .5; a[i] = nose ? s * .027 : cos(t) * r * 1.3; a[i + 1] = nose ? -.03 : .19; a[i + 2] = nose ? .24 : -.06 + sin(t) * r; }, u,
    rise.replace('RATE', 'mix(.16,.07,uHeal)*(.7+.6*rnd.y)') + `bool nose=position.z>.2;vec3 p=position;float t=life;p.y+=nose?-.05*t+.16*t*t:t*(.42+.25*rnd.z);p.z+=nose?.22*t:-.20*t*t;p.x+=(nose?sign(position.x)*.10*t:0.)+.05*sin(uT*.7+rnd.w*6.3+t*5.)*t;vec4 v=modelViewMatrix*vec4(p,1.);gl_Position=projectionMatrix*v;gl_PointSize=min(uPx*mix(nose?.02:.05,nose?.10:.21,sqrt(t))/-v.z,360.);}`,
    `void main(){vec2 c=gl_PointCoord-.5;float d=length(c)*2.,a=vR.w*6.3+vL*1.4;vec2 q=mat2(cos(a),-sin(a),sin(a),cos(a))*c;float n=n3(vec3(q*4.+vR.xy*20.,vL*2.+vR.z*9.))*.65+n3(vec3(q*9.+vR.yz*20.,vL*3.))*.35;float o=smoothstep(1.,.15,d+.55*(n-.4))*smoothstep(0.,.12,vL)*pow(1.-vL,1.3)*mix(.30+.16*uHot,.10,uHeal);vec3 k=mix(mix(vec3(.9,.16,.03)*uHot,vec3(.045,.036,.034),smoothstep(0.,.28,vL)),vec3(.75,.66,.56),uHeal)*(.6+.7*n);gl_FragColor=vec4(k,o);`, THREE.NormalBlending);
  const ember = particles(60, (a, i) => { const t = random() * 2 * PI; a[i] = cos(t) * .16; a[i + 1] = random() * .35 - .15; a[i + 2] = sin(t) * .15; }, u,
    rise.replace('RATE', 'mix(.32,.10,uHeal)*(.6+.8*rnd.y)') + `float t=life;vec3 p=position*(1.+.7*t*rnd.z);p.y+=t*mix(.5,.32,uHeal)*(.5+rnd.w);p.x+=.04*sin(uT*3.*(rnd.z+.3)+rnd.w*20.)*(.3+t);p.z+=.04*cos(uT*2.6*(rnd.y+.3)+rnd.x*20.)*(.3+t);vec4 v=modelViewMatrix*vec4(p,1.);gl_Position=projectionMatrix*v;gl_PointSize=max(1.5,uPx*.007*(.5+rnd.z)/-v.z);if(rnd.x>.25+.65*max(uHot,uHeal))gl_PointSize=0.;}`,
    `void main(){float d=length(gl_PointCoord-.5)*2.;float o=smoothstep(1.,.1,d)*smoothstep(0.,.1,vL)*(1.-vL);gl_FragColor=vec4(mix(vec3(2.2,.42,.04),vec3(1.7,.95,.35),uHeal)*o*(1.-.6*vL),1.);`, THREE.AdditiveBlending);
  object.add(smoke, ember); smoke.renderOrder = 2; ember.renderOrder = 3;
  let blinkAt = 2, blink = 0, gazeAt = 0, gx = 0, gy = 0, ex = 0, ey = 0, m = { jolt: 0, phase: 0 }; const now = { snarl: 0, open: 0, hurt: 0, hot: .6 };
  return { object, update(dt, s) {
    dt = min(dt, .1); const { heal, live, fight, jolt, phase } = temper(LOOK, now, m, s, dt, 3.1, 1.35, .45);
    const breath = .5 + .5 * sin(phase), gust = max(0, sin(phase * .37)) ** 6;
    w[key.snarl] = live * min(1, now.snarl + .18 * s.near * (s.mood === 'lurk') + .10 * breath + .3 * gust * (s.mood === 'lurk')) * (1 - .7 * jolt); w[key.hurt] = live * min(1, max(now.hurt + .06 * sin(phase * 2.3), jolt)); w[key.open] = min(1, max(s.open * (1 - .8 * heal), live * (now.open + .07 * breath + .35 * jolt + (fight ? .22 * gust : 0)))); w[key.soft] = heal * (.96 + .04 * breath);
    if ((blinkAt -= dt) < 0) { blink = 1; blinkAt = 1.8 + random() * (heal > .5 ? 3 : 5); } blink = max(0, blink - dt * (heal > .5 ? 3 : 6)); w[key.blink] = sin(PI * blink) * (1 - .5 * w[key.hurt]) * (1 - .36 * w[key.soft]);
    if ((gazeAt -= dt) < 0) { const k = s.mood === 'lurk' ? .22 * (1 - .6 * s.near) : .05; gx = (random() - .5) * 2 * k; gy = (random() - .5) * k; gazeAt = .4 + random() * 2; } ex = damp(ex, gx * (1 + jolt), 22, dt); ey = damp(ey, gy, 22, dt); for (const e of eyes) e.rotation.set(-ey, ex, 0);
    u.uT.value = s.time; u.uHeal.value = heal; u.uHot.value = now.hot * (.86 + .22 * breath) + .5 * s.near * .4 + .8 * jolt + .4 * s.open; eye.emissiveIntensity = (fight ? 1.5 : .8) * live + .12 * heal;
    const tr = (fight ? .0022 : s.mood === 'stagger' ? .003 : .0006) * live + .01 * jolt; body.position.set(tr * sin(s.time * 61), .006 * sin(phase * .8) + tr * sin(s.time * 53 + 1), -.03 * jolt); body.rotation.set(.05 * live * now.snarl - .20 * jolt + .10 * now.hurt * live + .05 * heal, .02 * sin(phase * .31), .03 * sin(phase * .23) * live + .09 * now.hurt * live); const sw = 1 + .006 * breath * live; body.scale.set(sw, 1 + .003 * breath, sw);
  }, dispose() { wipe(skin, eye, smoke, ember); } };
} };
