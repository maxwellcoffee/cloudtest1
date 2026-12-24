// Shame: a burning face hidden in a hood of its own skin and behind eight hands. It turns away when you come near.
// Healed: the hood slips back, the hands open like a lotus and hold the face up, and it can meet your eyes.
const { sin, cos, min, max, abs, exp, PI } = Math, sat = x => min(1, max(0, x)), ss = (a, b, x) => { x = sat((x - a) / (b - a)); return x * x * (3 - 2 * x); }, clamp = (x, a, b) => min(b, max(a, x));
const lerp = (a, b, t) => a + (b - a) * t;
const n1 = (t, s) => sin(t + s * 7.1) * .5 + sin(t * 2.17 + s * 3.7) * .3 + sin(t * 4.31 + s * 1.9) * .2, D2R = PI / 180;
// per pair of arms: where on the hood it grows (deg), which way the elbow points (deg), how far it opens, roll, finger curl, finger spread, size, forward
export const POSE = {
  hide: [[30, 34, -.05, .0, .06, .30, .74, .060], [-30, -22, -.06, .0, .16, .10, .72, .066], [66, 74, -.30, .0, .16, .25, .66, .020], [-64, -66, -.10, .0, .26, .0, .66, .050]],
  peek: [[18, 10, -1.02, .10, .10, .30, .74, .040], [-42, -34, -.10, .0, .10, .35, .70, .062], [72, 78, -.46, .0, .22, .30, .66, .010], [-66, -68, -.16, .0, .26, .0, .66, .050]],
  rage: [[16, 10, -1.26, .0, .50, .60, .94, .0], [-30, -34, -1.26, .0, .50, .55, .86, .0], [54, 50, -1.24, .0, .50, .65, .92, .0], [-60, -66, -1.30, .0, .52, .45, .80, .0]],
  hurt: [[24, 28, -.05, .0, .30, .0, .76, .066], [-26, -8, -.05, .0, .34, .0, .74, .074], [62, 78, -.13, .0, .20, .0, .70, .080], [-62, -50, -.02, .0, .45, .0, .68, .056]],
  soft: [[-32, -46, -1.22, .0, .12, -.55, .80, .0], [-54, -66, -1.10, .0, .14, -.55, .78, .0], [-12, -30, -1.48, .0, .12, -.45, .80, .0], [-78, -83, -1.05, .0, .16, -.55, .76, .0]],
};
const KEYS = Object.keys(POSE), NP = 8;

export default { id: 'shame', colour: [.88, .30, .30], create(THREE, gltf) {
  const object = new THREE.Group(), body = new THREE.Group(), own = []; object.name = 'shame'; object.add(body);
  const get = n => { const m = gltf.scene.getObjectByName(n).clone(); m.material = m.material.clone(); own.push(m.material); m.frustumCulled = false; if (m.morphTargetInfluences) m.morphTargetInfluences = m.morphTargetInfluences.map(() => 0); return m; };
  const U = { uT: { value: 0 }, uHeal: { value: 0 }, uHit: { value: 0 }, uBurn: { value: 0 } };
  const flesh = (mat, two) => { mat.onBeforeCompile = s => { Object.assign(s.uniforms, U); s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nuniform float uT,uHeal,uHit,uBurn;')
      .replace('#include <map_fragment>', `#include <map_fragment>
        float flush=sampledDiffuseColor.a;{float l=dot(diffuseColor.rgb,vec3(.35,.45,.20));vec3 calm=vec3(1.42,.90,.62)*pow(l,.86)*.98;diffuseColor.rgb=mix(diffuseColor.rgb,mix(diffuseColor.rgb*vec3(1.10,1.12,1.02),calm,.35+.45*flush),uHeal);diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.62,.05,.05)*(l+.35),flush*uHit*.4);}${two ? 'if(!gl_FrontFacing)diffuseColor.rgb*=vec3(.42,.30,.30);' : ''}`)
      .replace('#include <lights_fragment_end>', `#include <lights_fragment_end>
        #if NUM_DIR_LIGHTS > 0
        {float nl=dot(normal,directionalLights[0].direction);reflectedLight.directDiffuse+=directLight.color*diffuseColor.rgb*vec3(1.,.34,.22)*max(0.,(nl+.4)/1.4-max(nl,0.))*.32;}
        #endif
        {float fr=pow(1.-saturate(dot(normal,normalize(vViewPosition))),3.);reflectedLight.indirectDiffuse+=diffuseColor.rgb*vec3(1.,.62,.50)*fr*.35;}`)
      .replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\ntotalEmissiveRadiance+=vec3(.80,.045,.030)*flush*uBurn+diffuseColor.rgb*vec3(1.,.62,.36)*uHeal*.05;'); }; mat.customProgramCacheKey = () => 'shame' + !!two; };
  const skin = get('shame'), teeth = get('teeth'), D = skin.morphTargetDictionary, M = skin.morphTargetInfluences; flesh(skin.material, true); skin.material.shadowSide = THREE.DoubleSide; body.add(skin, teeth);
  const throat = new THREE.Mesh(new THREE.SphereGeometry(1, 14, 8), new THREE.MeshBasicMaterial({ color: 0x1a0506 })); throat.scale.set(.060, .062, .022); throat.position.set(0, -.132, .024); body.add(throat); own.push(throat.geometry, throat.material); // closes the back of the mouth
  const eyes = ['eye_L', 'eye_R'].map(n => { const e = get(n); e.scale.multiplyScalar(.972); body.add(e); return e; }); for (const e of eyes) { e.material.onBeforeCompile = s => { Object.assign(s.uniforms, U); s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nuniform float uHeal;').replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\ndiffuseColor.rgb*=1.+.8*uHeal*sampledDiffuseColor.a;totalEmissiveRadiance+=diffuseColor.rgb*(.06+sampledDiffuseColor.a*(.12+.35*uHeal));'); }; }

  // ---- hands: one mesh for the right ones, its mirror image for the left
  const h0 = gltf.scene.getObjectByName('hand'), HS = h0.scale.x, root = new THREE.Vector3(...h0.userData.root), hm = h0.material.clone(); flesh(hm); own.push(hm);
  const mirror = geo => { const g = new THREE.BufferGeometry(), cp = (a, f) => { const o = new Float32Array(a.count * a.itemSize), n = a.itemSize; for (let i = 0; i < a.count; i++) for (let j = 0; j < n; j++) o[i * n + j] = a.getComponent(i, j) * (f && !j ? -1 : 1); return new THREE.BufferAttribute(o, n); };
    g.setAttribute('position', cp(geo.attributes.position, 1)); g.setAttribute('normal', cp(geo.attributes.normal, 1)); g.setAttribute('uv', cp(geo.attributes.uv)); const ix = geo.index.array.slice(); for (let i = 0; i < ix.length; i += 3) { const t = ix[i]; ix[i] = ix[i + 1]; ix[i + 1] = t; } g.setIndex(new THREE.BufferAttribute(ix, 1)); g.morphTargetsRelative = true; g.morphAttributes.position = geo.morphAttributes.position.map(a => cp(a, 1)); g.morphAttributes.normal = geo.morphAttributes.normal.map(a => cp(a, 1)); return g; };
  const mg = mirror(h0.geometry); own.push(mg); const sets = [mg, h0.geometry].map(g => { const m = new THREE.InstancedMesh(g, hm, NP / 2); m.frustumCulled = false; m.instanceMatrix.setUsage(THREE.DynamicDrawUsage); body.add(m); return m; }), HD = h0.morphTargetDictionary, tmp = { morphTargetInfluences: [0, 0] };
  const arms = Array.from({ length: NP }, (_, i) => { const a = { side: i % 2, k: i >> 1, v: new Float32Array(8), d: new Float32Array(8), w: {}, s: i * 1.7 + .3 }; a.v.set(POSE.hide[a.k]); return a; });

  // ---- tears that fall, and afterwards small warm lights that rise
  const ND = 90, sd = new Float32Array(ND * 3); for (let i = 0; i < ND * 3; i++) sd[i] = Math.random(); const dg = new THREE.BufferGeometry(); dg.setAttribute('position', new THREE.BufferAttribute(sd, 3)); own.push(dg);
  const drops = new THREE.Points(dg, new THREE.ShaderMaterial({ uniforms: U, transparent: true, depthWrite: false, vertexShader: `uniform float uT,uHeal,uHit;varying float a,w;void main(){vec3 s=position;float l=fract(uT*(.34+.12*s.y)*mix(1.,.36,uHeal)+s.x*9.);
      vec3 f=vec3((s.y<.5?-1.:1.)*(.035+.03*s.z)+uHit*(s.z-.5)*l*.5,-.20-.75*l*l,.115+.03*s.z);float an=s.y*6.283+uT*.25;vec3 r=vec3(cos(an)*(.16+.20*s.z),-.32+.80*l,sin(an)*(.16+.20*s.z)+.02);
      vec4 v=modelViewMatrix*vec4(mix(f,r,uHeal),1.);gl_Position=projectionMatrix*v;gl_PointSize=min(12.,projectionMatrix[1][1]*(3.2+2.*s.z)*mix(.8,1.1,uHeal)/-v.z);w=uHeal;a=smoothstep(0.,.08,l)*smoothstep(1.,.6,l)*mix(step(s.z,.22+uHit*.6)*.8,.55+.45*sin(uT*2.+s.x*50.),uHeal);}`,
    fragmentShader: 'varying float a,w;void main(){vec2 p=gl_PointCoord-.5;float d=length(p*vec2(mix(1.7,1.,w),1.));float core=smoothstep(.5,mix(.25,.02,w),d);vec3 c=mix(vec3(.62,.66,.70)+smoothstep(.18,.0,length(p-vec2(-.05,.12))),vec3(1.15,.62,.38),w);gl_FragColor=vec4(c,a*core*mix(.75,.65,w));\n#include <tonemapping_fragment>\n#include <colorspace_fragment>\n}' })); drops.frustumCulled = false; object.add(drops); own.push(drops.material);

  const eye = new THREE.Vector3(0, 0, 2), look = eye.clone(); skin.onBeforeRender = (r, s, c) => { eye.setFromMatrixPosition(c.matrixWorld); look.copy(eye); object.worldToLocal(look); body.worldToLocal(eye); };
  const o = new THREE.Object3D(), g = new THREE.Vector3(), Q = [0, 1, 2].map(() => new THREE.Quaternion()), AX = new THREE.Vector3(1, 0, 0), AY = new THREE.Vector3(0, 1, 0), AZ = new THREE.Vector3(0, 0, 1), k = { gap: 1, wide: 0, open: 0, snarl: 0, hurt: 0, turn: 0, side: 1, peek: 0, pn: 2, bt: 9, bn: 2, yaw: 0, pit: 0, W: { hide: 1, peek: 0, rage: 0, hurt: 0, soft: 0 } };

  function update(dt, s) {
    dt = min(dt, .05); const t = s.time, h = ss(0, 1, s.heal || 0), f = 1 - h, a = 1 - exp(-dt * 8), fight = s.mood === 'fight' ? 1 : 0, stag = s.mood === 'stagger' ? 1 : 0, near = s.near || 0, hit = s.hit || 0;
    U.uT.value = t; U.uHeal.value = h; U.uHit.value = hit; U.uBurn.value = f * (.05 + .035 * sin(t * 2.6) + .05 * near + .16 * k.snarl + .25 * hit);
    // now and then it looks out between its fingers, and is caught
    k.pn -= dt; if (k.pn < 0) { k.peek = k.peek ? 0 : 1; k.pn = k.peek ? 1.5 + 1.5 * Math.random() : 1.6 + 3.5 * Math.random(); if (!k.peek && Math.random() < .5) k.side = -k.side; } const peek = k.peek * (1 - fight) * (1 - stag) * f;
    k.open += (sat((s.open || 0) + .05 * f * (1 + n1(t * 3, 2))) - k.open) * min(1, a * 2.5); k.snarl += (fight * (.78 + .22 * n1(t * 1.8, 1)) * (1 - stag) * f - k.snarl) * a; k.hurt += (max(stag * .9, hit) * f - k.hurt) * (hit > k.hurt ? .6 : a);
    k.bn -= dt; if (k.bn < 0) { k.bt = 0; k.bn = 1.5 + 3.5 * Math.random(); } k.bt += dt; const bw = h > .5 ? .16 : .09, bl = sat(1.1 - abs(k.bt - bw) / bw);
    M[D.open] = k.open * (1 - .5 * k.snarl); M[D.snarl] = k.snarl * (1 - k.hurt); M[D.hurt] = k.hurt; M[D.soft] = h; k.wide += (peek - k.wide) * a; M[D.blink] = bl * (1 - .85 * k.hurt) * (1 - .7 * k.snarl) - .42 * k.wide * (1 - bl); for (let i = 0; i < M.length; i++) teeth.morphTargetInfluences[i] = M[i];
    // it bows and turns from you; healed, it lifts its head
    const at = clamp(Math.atan2(look.x, look.z), -.65, .65), seen = max(peek, h * .6); k.gap += (k.side * (1 - fight) - k.gap) * (1 - exp(-dt * 4));
    k.turn += (lerp(k.side * (.20 + .34 * near) * (1 - fight) * f, at, seen) - k.turn) * (1 - exp(-dt * 3)); const br = sin(t * 1.4);
    body.rotation.set(f * ((.17 + .05 * near) * (1 - .8 * peek) - .30 * k.snarl + .12 * k.hurt) - .05 * h + .012 * br, k.turn + .05 * n1(t * .5, 3), f * .05 * k.side * (1 - fight) + .03 * n1(t * .6, 4) + k.hurt * .10 * sin(t * 6)); body.position.set(sin(t * 37) * .0016 * f, .007 * br + .01 * h, .05 * k.snarl - .03 * k.hurt);
    // eyes slide off yours
    for (const e of eyes) { g.copy(eye).sub(e.position); let y = Math.atan2(g.x, g.z), p = Math.atan2(g.y, Math.hypot(g.x, g.z)); const shy = f * (1 - fight) * (1 - peek); y = clamp(y + shy * k.side * .55, -.55, .55); p = clamp(p - shy * .42, -.45, .32); if (e === eyes[0]) { const q = 1 - exp(-dt * (h > .5 ? 7 : 20)); k.yaw += (y - k.yaw) * q; k.pit += (p - k.pit) * q; } e.rotation.set(-k.pit, k.yaw, 0, 'YXZ'); }
    // the hands
    const W = k.W, calm = f * (1 - k.snarl) * (1 - k.hurt); W.hide = calm * (1 - peek); W.peek = calm * peek; W.rage = f * k.snarl * (1 - k.hurt); W.hurt = f * k.hurt; W.soft = h;
    for (let i = 0; i < NP; i++) { const A = arms[i], v = A.v, L = A.side ? -1 : 1; const lag = 1 - exp(-dt * (6.5 + 2 * sin(A.s * 3) + 6 * k.snarl + 8 * k.hurt - 3.5 * h));
      for (let j = 0; j < 8; j++) { let x = 0; for (const n of KEYS) x += W[n] * POSE[n === 'peek' && A.k === 0 && L * k.gap < 0 ? 'hide' : n][A.k][j]; v[j] += (x - v[j]) * lag; }
      const strike = k.snarl * max(0, sin(t * 3.1 + A.s * 2.3)) ** 6, shiver = f * (.010 + .018 * near + .03 * k.hurt) * sin(t * 43 + A.s * 9), life = n1(t * .7 + A.s, i);
      const slit = max(0, L * k.gap) * W.hide * (A.k ? A.k === 1 ? -9 : 0 : 13); const ph = (v[0] + slit + 3 * sin(A.s * 5) * f) * D2R, ps = (v[1] + slit * 1.2 + 5 * sin(A.s * 7) * f + 2.5 * life) * D2R + shiver, al = v[2] + (.035 * life + .02 * br) * (1 + h) + strike * .55 + shiver * .6;
      const wd = 1 + .20 * f * (1 - k.snarl); o.position.set(L * cos(ph) * .150 * wd, .008 + sin(ph) * .225 * (1 + (wd - 1) * .5) - .055 * h, -.062 + v[7] + (A.side ? .012 : -.004) * f * (1 - k.snarl) + strike * .10); Q[0].setFromAxisAngle(AZ, L > 0 ? ps - PI / 2 : PI / 2 - ps); Q[1].setFromAxisAngle(AX, al); Q[2].setFromAxisAngle(AY, L * v[3]); o.quaternion.copy(Q[0]).multiply(Q[1]).multiply(Q[2]); g.copy(root); g.x *= L; g.multiplyScalar(-v[6]).applyQuaternion(o.quaternion); o.position.add(g); o.scale.setScalar(v[6] * HS); o.updateMatrix();
      const m = sets[A.side], n = A.k; m.setMatrixAt(n, o.matrix); tmp.morphTargetInfluences[HD.curl] = sat(v[4] + .10 * life + .25 * k.snarl * sin(t * 5 + A.s * 4) - strike * .4); tmp.morphTargetInfluences[HD.spread] = clamp(v[5] + .08 * n1(t * .9, i + 20), -.6, 1); m.setMorphAt(n, tmp); }
    for (const m of sets) { m.instanceMatrix.needsUpdate = true; m.morphTexture.needsUpdate = true; }
  }
  update(.016, { time: 0, mood: 'lurk', near: 0, hit: 0, open: 0, heal: 0 });
  return { object, update, peek: () => k.peek, force(p) { k.peek = p > .5 ? 1 : 0; k.pn = 99; }, dispose() { object.removeFromParent(); for (const m of sets) m.dispose(); for (const x of own) x.dispose(); } };
} };
