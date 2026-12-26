// Not good enough: a small mended porcelain face under a tower of crowns it cannot hold up.
// Healed: the pieces come home, every crack is filled with gold, and the crowns weigh nothing.
const { sin, cos, min, max, abs, exp, PI } = Math, sat = x => min(1, max(0, x)), ss = (a, b, x) => { x = sat((x - a) / (b - a)); return x * x * (3 - 2 * x); };
const clamp = (x, a, b) => min(b, max(a, x));
const n1 = (t, s) => sin(t * 1.0 + s * 7.1) * .5 + sin(t * 2.17 + s * 3.7) * .3 + sin(t * 4.31 + s * 1.9) * .2;      // cheap wandering, -1..1

export default { id: 'unworthy', colour: [.95, .72, .32], create(THREE, gltf) {
  const object = new THREE.Group(), body = new THREE.Group(), own = []; object.add(body); object.name = 'unworthy';
  const get = n => { const m = gltf.scene.getObjectByName(n).clone(); m.geometry = m.geometry; m.material = m.material.clone(); own.push(m.material); return m; };
  const U = { uHeal: { value: 0 }, uPulse: { value: 0 }, uHit: { value: 0 }, uT: { value: 0 } };
  const patch = (mat, frag, pars = '') => { mat.onBeforeCompile = s => { Object.assign(s.uniforms, U); s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nuniform float uHeal,uPulse,uHit,uT;' + pars); for (const [k, v] of frag) s.fragmentShader = s.fragmentShader.replace(`#include <${k}>`, `#include <${k}>\n${v}`); }; mat.customProgramCacheKey = () => frag.map(f => f[1]).join(); };

  // ---- the face
  const face = get('unworthy'), F = face.material, D = face.morphTargetDictionary, M = face.morphTargetInfluences = new Array(5).fill(0); face.frustumCulled = false;
  patch(F, [
    ['map_fragment', 'float fill=sampledDiffuseColor.a*uHeal,inside=gl_FrontFacing?0.:1.;diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.84,.48,.13),fill);diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.030,.0045,.006),inside);diffuseColor.rgb*=mix(vec3(1.),vec3(1.07,1.0,.92),uHeal);'],
    ['roughnessmap_fragment', 'roughnessFactor=mix(mix(roughnessFactor,.24,fill),.95,inside);'],
    ['metalnessmap_fragment', 'metalnessFactor=mix(max(metalnessFactor,fill),0.,inside);'],
    ['lights_fragment_end', 'reflectedLight.indirectSpecular*=1.-.9*inside;reflectedLight.directSpecular*=1.-inside;'],
    ['emissivemap_fragment', 'totalEmissiveRadiance+=metalnessFactor*vec3(1.,.36,.05)*(.42*uHeal*(.8+.2*uPulse)+uHit*1.4)+inside*vec3(1.,.42,.12)*(.02+.30*uHeal+.5*uHit);'],
  ]); body.add(face);

  // ---- eyes of dark glass
  const eyes = ['eye_L', 'eye_R'].map(n => { const e = get(n); body.add(e); return e; });
  for (const e of eyes) patch(e.material, [['map_fragment', 'diffuseColor.rgb*=1.+.9*uHeal*sampledDiffuseColor.a;'], ['emissivemap_fragment', 'totalEmissiveRadiance+=sampledDiffuseColor.a*diffuseColor.rgb*(.10+.45*uHeal);']]);

  // ---- three crowns, one mesh drawn three times
  const c0 = gltf.scene.getObjectByName('crown'), cm = c0.material.clone(), crown = new THREE.InstancedMesh(c0.geometry, cm, 3); own.push(cm); crown.frustumCulled = false; crown.instanceMatrix.setUsage(THREE.DynamicDrawUsage); body.add(crown); const CS = c0.scale.x;
  patch(cm, [['map_fragment', 'float gem=sampledDiffuseColor.a;diffuseColor.rgb=mix(diffuseColor.rgb,mix(diffuseColor.rgb*1.15,vec3(.92,.60,.24),.45),uHeal*(1.-gem));'], ['roughnessmap_fragment', 'roughnessFactor=mix(roughnessFactor,roughnessFactor*.62,uHeal*(1.-gem));'], ['emissivemap_fragment', 'totalEmissiveRadiance+=gem*diffuseColor.rgb*(.12+2.2*uHeal*(.8+.2*uPulse))+(1.-gem)*vec3(1.,.55,.18)*.05*uHeal;']]);

  // ---- velvet
  const hood = get('hood'); hood.material.color.setRGB(.050, .0035, .0075); body.add(hood); hood.frustumCulled = false; const HD = hood.morphTargetDictionary, HM = hood.morphTargetInfluences = [0, 0];
  patch(hood.material, [['emissivemap_fragment', 'float rim=1.-abs(dot(normalize(vViewPosition),normal));totalEmissiveRadiance+=vec3(.16,.014,.024)*pow(rim,3.5)*.35;'], ['normal_fragment_maps', 'float vr=1.-abs(dot(normalize(vViewPosition),normal));diffuseColor.rgb*=mix(.45,2.3,vr*vr)*mix(1.,1.25,uHeal);']]);

  // ---- prizes on chains, hung from the lowest crown
  const NP = 9, pend = new THREE.InstancedMesh(medal(THREE), new THREE.MeshStandardMaterial({ color: new THREE.Color(.80, .52, .20), metalness: 1, roughness: .36 }), NP); pend.frustumCulled = false; pend.instanceMatrix.setUsage(THREE.DynamicDrawUsage); body.add(pend); own.push(pend.material, pend.geometry);
  const P = Array.from({ length: NP }, (_, i) => { const a = [-2.7, -2.05, -1.5, -1.08, -.72, .74, 1.12, 1.6, 2.35][i]; return { a, l: [.9, 1.25, .8, 1.15, .62, .70, 1.3, .85, 1.1][i], x: 0, z: 0, vx: 0, vz: 0, tw: i * 2.4 }; });

  // ---- gold dust
  const ND = 130, dp = new Float32Array(ND * 3), ds = new Float32Array(ND); for (let i = 0; i < ND; i++) { dp[i * 3] = Math.random(); dp[i * 3 + 1] = Math.random(); dp[i * 3 + 2] = Math.random(); ds[i] = Math.random(); }
  const dg = new THREE.BufferGeometry(); dg.setAttribute('position', new THREE.BufferAttribute(dp, 3)); dg.setAttribute('seed', new THREE.BufferAttribute(ds, 1));
  const dust = new THREE.Points(dg, new THREE.ShaderMaterial({ uniforms: U, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
    vertexShader: `uniform float uT,uHeal,uHit;attribute float seed;varying float a;void main(){float life=fract(uT*(.10+.10*seed)+seed*7.3);float an=position.x*6.2832,r=.06+.13*position.z;
      vec3 f=vec3(sin(an)*r,-.02-life*life*.62-.05*position.y,cos(an)*r+.05);vec3 h=vec3(sin(an+uT*.35)*(r+.16+.08*life),-.34+life*.78,cos(an+uT*.35)*(r+.16+.08*life));
      vec3 p=mix(f,h,uHeal)+uHit*vec3(sin(an),.2,cos(an))*life*.4;vec4 v=modelViewMatrix*vec4(p,1.);gl_Position=projectionMatrix*v;gl_PointSize=min(7.,(2.2+3.*seed)*(1.+.5*uHeal)*projectionMatrix[1][1]*1.4/-v.z);a=smoothstep(0.,.12,life)*smoothstep(1.,.55,life)*(.55+.45*sin(uT*(3.+9.*seed)+seed*40.))*(.35+.5*uHeal+.6*uHit);}`,
    fragmentShader: 'varying float a;void main(){float d=length(gl_PointCoord-.5);gl_FragColor=vec4(vec3(1.,.66,.26)*1.3,a*smoothstep(.5,.05,d));\n#include <tonemapping_fragment>\n#include <colorspace_fragment>\n}' })); dust.frustumCulled = false; object.add(dust); own.push(dg, dust.material);

  // where the watcher stands, in the head's own space
  const eye = new THREE.Vector3(0, 0, 2); face.onBeforeRender = (r, s, c) => { eye.setFromMatrixPosition(c.matrixWorld); body.worldToLocal(eye); };
  const o = new THREE.Object3D(), q = new THREE.Quaternion(), e = new THREE.Euler(), k = { open: 0, snarl: 0, hurt: 0, blink: 0, lean: 0, w1: 0, v1: 0, w2: 0, v2: 0, next: 2, bt: 9, gx: 0, gy: 0, tx: 0, ty: 0, tn: 0, mood: '' }, g = new THREE.Vector3();
  // resting pose of each crown and the healed one: position, tilt, size
  const REST = [[0, -.002, .012, .10, 0, -.105, 1], [.018, .118, -.004, -.10, .5, .20, .64], [-.034, .205, .010, .16, 1.1, -.42, .40]], wob = [0, 0, 0], HEAL = [[0, .004, -.004, -.05, 0, 0, .635], [0, .30, 0, 0, .39, 0, 0], [0, .42, 0, 0, 0, 0, 0]];

  function update(dt, s) {
    dt = min(dt, .05); const t = s.time, h = ss(0, 1, s.heal || 0), f = 1 - h, a = 1 - exp(-dt * 9), fight = s.mood === 'fight' ? 1 : 0, stag = s.mood === 'stagger' ? 1 : 0, near = s.near || 0, hit = s.hit || 0;
    U.uT.value = t; U.uHeal.value = h; U.uHit.value = hit; U.uPulse.value = sin(t * 1.7);
    // feelings
    k.open += (sat((s.open || 0) + .10 * fight + .05 * n1(t * .9, 1) * f) - k.open) * a; k.snarl += ((fight * (.72 + .28 * n1(t * 1.6, 2)) * (1 - stag)) - k.snarl) * a * .7; k.hurt += (max(stag * .85, hit) - k.hurt) * (hit > k.hurt ? .6 : a);
    k.next -= dt; if (k.next < 0) { k.bt = 0; k.next = 1.6 + 4 * Math.random() * (1 + h); } k.bt += dt; const bl = sat(1 - abs(k.bt - .09) / .08);
    M[D.open] = k.open * (1 - .5 * k.hurt); M[D.snarl] = k.snarl * f; M[D.hurt] = k.hurt * f; M[D.soft] = h * .98; M[D.blink] = sat(bl) * (1 - .6 * k.hurt) * (1 - .55 * k.snarl);
    // glances up at you, then away; healed, it stays with you
    k.tn -= dt; if (k.tn < 0) { k.tn = .5 + 1.6 * Math.random(); const away = Math.random() < (fight ? .15 : .5) * f; k.tx = away ? (Math.random() - .5) * .9 : 0; k.ty = away ? -.35 * Math.random() - .1 : 0; }
    k.gx += (k.tx - k.gx) * (1 - exp(-dt * 22)); k.gy += (k.ty - k.gy) * (1 - exp(-dt * 22));
    for (const E of eyes) { g.copy(eye).sub(E.position); const yaw = Math.atan2(g.x, g.z), pit = Math.atan2(g.y, Math.hypot(g.x, g.z)); E.rotation.set(-max(-.42, min(.38, pit + k.gy * f)), max(-.55, min(.55, yaw + k.gx * f)), 0, 'YXZ'); }
    // the head sinks and shakes under the weight; each crown lags behind the one below
    const br = sin(t * 1.5), tremble = f * (.004 + .006 * near + .012 * fight) * sin(t * 31) * (.5 + .5 * n1(t * 1.3, 4)), ti = .10 * n1(t * .55, 5) * f + tremble + .12 * k.hurt * sin(t * 9), nod = .10 * f + .05 * n1(t * .4, 6) * f + .012 * br - .16 * fight * f - .05 * h;
    body.rotation.set(nod, .10 * n1(t * .35, 7) * f, ti); body.position.set(0, .006 * br - .012 * f * (1 + n1(t * .7, 8)) + .012 * h, .02 * fight * f);
    const aw = -(ti * 7 + .3 * n1(t * .8, 9)) * f; k.v1 += ((aw - k.w1) * 38 - k.v1 * 6) * dt; k.w1 += k.v1 * dt; if (abs(k.w1) > 1) { k.w1 = clamp(k.w1, -1, 1); k.v1 = 0; }
    k.v2 += ((k.w1 - k.w2) * 30 - k.v2 * 5) * dt; k.w2 += k.v2 * dt; if (abs(k.w2) > 1.3) { k.w2 = clamp(k.w2, -1.3, 1.3); k.v2 = 0; } wob[1] = k.w1 * .15; wob[2] = k.w2 * .19;
    // each crown rocks on the edge of its own rim and carries the one above it
    let cx = 0, cy0 = 0, ca = 0, ox = 0, oy = 0;
    for (let i = 0; i < 3; i++) { const r = REST[i], H = HEAL[i], m = ss(i * .12, .7 + i * .14, h), u = 1 - m, sc = max(1e-4, r[6] * u + H[6] * m), w = (wob[i] - .02 * k.hurt * i) * u;
      let x = r[0] * u, y = r[1] * u + H[1] * m; const c1 = cos(ca), s1 = sin(ca), dx = x - cx, dy = y - cy0; const px = i > 1 ? cx + dx * c1 - dy * s1 + ox : x, py = i > 1 ? cy0 + dx * s1 + dy * c1 + oy : y;     // moved along with the crown below
      const rim = -.16 * sc * clamp(w / .10, -1, 1), low = -.029 * sc, tilt = r[5] * u, bx = px + rim * cos(tilt) - low * sin(tilt), by = py + rim * sin(tilt) + low * cos(tilt), c2 = cos(w), s2 = sin(w), ax = px - bx, ay = py - by;
      o.position.set(bx + ax * c2 - ay * s2, by + ax * s2 + ay * c2, r[2] * u + H[2] * m); o.rotation.set(r[3] * u + H[3] * m, r[4] * u + (H[4] + i * 5) * m, tilt + w + (i > 1 ? ca : 0) + H[5] * m, 'YXZ'); o.scale.setScalar(sc * CS); o.updateMatrix(); crown.setMatrixAt(i, o.matrix);
      if (i === 1) { cx = x; cy0 = y; ca = w; ox = o.position.x - x; oy = o.position.y - y; } }
    crown.instanceMatrix.needsUpdate = true; HM[HD.soft] = ss(.05, .85, h); HM[HD.open] = min(1.6, M[D.open] + .5 * M[D.snarl] + .37 * M[D.hurt]);
    // prizes swing; when the crown is let go they rise, turn once and are gone
    const gone = ss(.15, .85, h); crown.getMatrixAt(0, o.matrix); o.matrix.decompose(o.position, q, o.scale); const cy = o.position.y;
    for (let i = 0; i < NP; i++) { const p = P[i], sw = n1(t * .9, i) * .12 * f; p.vx += ((-ti * 1.5 + sw - p.x) * 46 / p.l - p.vx * 1.7) * dt + hit * dt * 30 * sin(i * 9 + t * 20); p.x += p.vx * dt; p.vz += ((-nod * .6 + sw * .7 - p.z) * 46 / p.l - p.vz * 1.7) * dt - fight * dt * 1.2 * (sin(t * 3 + i) + .4); p.z += p.vz * dt;
      g.set(sin(p.a) * .203, -.027, cos(p.a) * .203).applyQuaternion(q); o.position.set(g.x, g.y + cy + gone * .2 + .012, g.z + .012); o.rotation.set(p.z + gone * 1.2, p.a + .25 * sin(t * .7 + p.tw), p.x, 'YXZ'); o.scale.setScalar(max(1e-4, 1 - gone)); o.scale.y *= p.l; o.updateMatrix(); pend.setMatrixAt(i, o.matrix); }
    pend.instanceMatrix.needsUpdate = true; pend.visible = gone < .99;
  }
  update(.016, { time: 0, mood: 'lurk', near: 0, hit: 0, open: 0, heal: 0 });
  return { object, update, dispose() { object.removeFromParent(); for (const x of own) x.dispose(); crown.dispose(); pend.dispose(); } };
} };

// a short chain with a medal at its end, hanging down from the origin
function medal(THREE) {
  const P = [], N = [], I = [], add = (g, m) => { g.applyMatrix4(m); const b = P.length / 3; P.push(...g.attributes.position.array); N.push(...g.attributes.normal.array); if (g.index) for (const i of g.index.array) I.push(i + b); else for (let i = 0; i < g.attributes.position.count; i++) I.push(i + b); g.dispose(); }, m = new THREE.Matrix4(), r = new THREE.Matrix4();
  for (let i = 0; i < 6; i++) add(new THREE.TorusGeometry(.0052, .0013, 4, 6).scale(.72, 1.25, 1), m.makeTranslation(0, -.006 - i * .0112, 0).multiply(r.makeRotationY(i % 2 ? PI / 2 : .2)));
  add(new THREE.LatheGeometry([[0, .0022], [.0105, .0016], [.0125, .0030], [.0152, .0034], [.0162, .0018], [.0162, -.0018], [.0152, -.0034], [.0125, -.0030], [.0105, -.0016], [0, -.0022]].map(p => new THREE.Vector2(...p)).reverse(), 15), m.makeTranslation(0, -.090, 0).multiply(r.makeRotationX(PI / 2)));
  for (const z of [1, -1]) { const v = [], p = i => { const a = i * PI / 5, R = i % 2 ? .0042 : .0100; return [sin(a) * R * z, cos(a) * R, .0012 * z]; }; for (let i = 0; i < 10; i++) v.push(0, 0, .0052 * z, ...p(i + 1), ...p(i)); const s = new THREE.BufferGeometry(); s.setAttribute('position', new THREE.Float32BufferAttribute(v, 3)); s.computeVertexNormals(); add(s, m.makeTranslation(0, -.090, 0)); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3)); g.setIndex(I); return g;
}
