// The north half of the living room: the stove and its fire, the FEEL sign, the tree, the music corner, the garland on the straw mat.
const { sin, cos, PI, min, max, exp, abs, atan2 } = Math, damp = (a, b, k, dt) => a + (b - a) * (1 - exp(-k * dt)), ease = t => t * t * (3 - 2 * t);
const STOVE = { x: 5.54, y: .282, z: -3.74, ry: -42 * PI / 180, k: 1.10 }, SYNTH = { x: .455, z: -2.98, ry: 86 * PI / 180, w: .57, n: 22 };
const NOISE = `float h(vec2 p){return fract(sin(dot(p,vec2(41.3,289.1)))*43758.5);}
float n(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x),f.y);}`;

export default {
  colliders: [
    // hearth: boxes behind, posts along its round edge
    { x: 5.30, z: -4.02, w: 2.60, d: 1.20, h: .3 }, { x: 5.75, z: -3.17, w: 1.70, d: .52, h: .3 }, { x: 3.70, z: -4.25, w: .50, d: .62, h: .3 }, { x: 4.16, z: -3.68, r: .36, h: .3 }, { x: 4.62, z: -3.42, r: .36, h: .3 }, { x: 5.0, z: -3.27, r: .30, h: .3 }, { x: 3.82, z: -3.92, r: .30, h: .3 },
    { x: 5.54, z: -3.74, w: .70, d: .60, ry: -42 * PI / 180, h: 1.2 }, { x: 5.52, z: -3.72, r: .14, h: 2.5 }, { x: 4.95, z: -4.49, w: 3.1, d: .16, h: 1.8 }, { x: 6.49, z: -3.75, w: .16, d: 1.6, h: 1.8 },
    { x: 2.62, z: -3.95, r: .46, h: 2.1 },                                                            // tree
    { x: .38, z: -3.32, w: .70, d: 2.30, h: .5 }, { x: .30, z: -4.35, w: .60, d: .40, h: .8 },       // music corner
    { x: 1.05, z: -4.36, w: .52, d: .30, h: .35 }, { x: 1.41, z: -4.42, r: .10, h: .6 },             // crystal bowls, lamp
    { x: 1.55, z: -2.74, r: .22, h: .28 }, { x: 2.48, z: -2.60, r: .14, h: .45 }, { x: 2.93, z: -1.88, w: .36, d: .24, ry: -14 * PI / 180, h: .25 }
  ],
  setup(G, part) {
    part.root.updateWorldMatrix(true, true);   // the house may not have been drawn yet; interact.js reads world boxes
    const { THREE: T, him, her } = G, root = part.root, at = (x, y, z) => G.house.at(x, y, z), V = (x, y, z) => new T.Vector3(x, y, z), node = n => part.node(n), did = (n, c = null) => G.emit('did', 'living:' + n, c), snd = (n, p, gain = 1, more) => G.audio?.play?.(n, { at: p, gain, ...more });
    const meshes = n => { const L = []; node(n)?.traverse(o => o.isMesh && L.push(o)); return L; }, own = (n, f) => meshes(n).forEach(o => { o.material = o.material.clone(); f(o.material, o); }), used = {}, once = (k, list) => { const i = used[k] = (used[k] ?? -1) + 1; return list[i % list.length]; };
    const tick = [], tween = (s, f) => new Promise(done => { let t = 0; const g = dt => { t = min(1, t + dt / s); f(t); if (t >= 1) { tick.splice(tick.indexOf(g), 1); done(); } }; tick.push(g); });
    const act = (w, name, o) => { try { return G.moves?.act?.(w, name, o); } catch (e) { console.warn(e); } }, cap = (p, s) => Promise.race([Promise.resolve(p).catch(() => {}), G.wait(s)]);   // nothing waits longer than s

    // ---- the fire: flames are three crossed sheets behind the glass, embers glow in the logs
    const fire = { on: false, k: 0, fuel: 0 }, u = { t: { value: 0 }, k: { value: 0 } }, fg = new T.Group(); fg.position.set(STOVE.x, STOVE.y, STOVE.z); fg.rotation.y = STOVE.ry; fg.scale.setScalar(STOVE.k); fg.visible = false; root.add(fg);
    const flame = new T.ShaderMaterial({ transparent: true, depthWrite: false, side: T.DoubleSide, blending: T.AdditiveBlending, uniforms: { ...u }, vertexShader: 'varying vec2 q;varying float s;void main(){q=uv;s=position.z*31.;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
      fragmentShader: `uniform float t,k;varying vec2 q;varying float s;${NOISE}
void main(){vec2 p=vec2(q.x*2.-1.,q.y);float w=n(vec2(p.x*3.+s,p.y*2.6-t*2.3))*.62+n(vec2(p.x*7.-s,p.y*5.-t*4.1))*.38;p.x+=(w-.5)*.55*p.y;
float tall=k*(.72+.55*n(vec2(p.x*2.6+s*3.,t*1.3)));float b=(1.-p.y/max(tall,.02))-pow(abs(p.x)*1.08,2.6)*1.1+(w-.5)*1.05;float f=smoothstep(.02,.62,b)*smoothstep(0.,.06,p.y);
vec3 c=mix(vec3(.95,.16,.015),vec3(1.,.52,.08),smoothstep(.1,.6,b));c=mix(c,vec3(1.,.74,.26),smoothstep(.65,1.3,b));c=mix(c,vec3(.22,.3,.9),smoothstep(.10,.0,p.y)*.5);gl_FragColor=vec4(c*f*k*1.25,1.);
#include <tonemapping_fragment>
#include <colorspace_fragment>
}` });
    for (const [z, w, h, r] of [[-.05, .40, .285, 0], [.03, .36, .26, .12], [.10, .30, .22, -.14]]) { const g = new T.PlaneGeometry(w, h); g.translate(0, h / 2 + .275, 0); g.rotateY(r); g.translate(0, 0, z); const m = new T.Mesh(g, flame); m.renderOrder = 2; m.castShadow = m.receiveShadow = false; fg.add(m); }
    const lamp = new T.PointLight(0xff8a3c, 0, 4.6, 1.7); lamp.position.set(0, .42, .42); fg.add(lamp); const logs = []; own('stove_logs', m => { m.emissive = new T.Color(1, .22, .03); m.emissiveIntensity = 0; m.onBeforeCompile = s => { s.uniforms.uT = u.t; s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vP;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvP=position;'); s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\nvarying vec3 vP;uniform float uT;${NOISE}`).replace('#include <emissivemap_fragment>', 'totalEmissiveRadiance*=smoothstep(.42,.8,n(vP.xz*46.+vP.y*30.)*.7+.3*n(vec2(vP.x*20.,uT*.5)))*(1.2-vP.y*4.);'); }; logs.push(m); });
    meshes('stove_glass_noshadow').forEach(o => { o.castShadow = false; o.renderOrder = 3; });
    const FP = at(STOVE.x - .2, .75, STOVE.z + .22), burn = async on => { fire.on = on; if (on) { fire.fuel = 1; snd('fire', FP, 1); } };
    G.interact.add({ id: 'stove', at: at(5.36, .74, -3.54), r: 2.6, label: () => fire.on ? 'The fire' : 'Light the fire', async use() {
      if (!fire.on) { act(G.me, 'reach', { target: FP, secs: 1.4 }); snd('click', FP); await G.wait(.7); burn(true); did('stove', 'lit'); await G.wait(.9); return G.ui.say(...once('lit', [['There. Now it is a house with a heart.', { who: 'Kuan Yin' }], ['One match. I would like that noted.', { who: 'Max' }], ['Hello again, little sun.', { who: 'Kuan Yin' }]])); }
      const c = await G.ui.choose([{ text: 'Sit by the fire together' }, { text: 'Put on another log' }, { text: 'Let it burn down' }]);
      if (c === 1) { act(G.me, 'reach', { target: FP, secs: 1.4 }); await G.wait(.6); fire.fuel = 1.35; snd('fire', FP, 1.2); did('stove', 'log'); return G.ui.say('It says thank you, in crackles.', { who: 'Max' }); }
      if (c === 2) { burn(false); did('stove', 'out'); return G.ui.say('Good fire. Rest now.', { who: 'Kuan Yin' }); }
      if (c !== 0) return; did('stove', 'sit'); const yaw = atan2(2.0, -.72), a = at(3.42, 0, -3.14), b = at(3.86, 0, -2.62), P = G.me === him ? [[him, a], [her, b]] : [[her, a], [him, b]];
      if (G.moves?.sit) { await cap(Promise.all(P.map(([w, p]) => G.moves.walkTo?.(w, p.x, p.z, yaw))), 4); await cap(Promise.all(P.map(([w, p]) => G.moves.sit(w, { x: p.x, y: p.y, z: p.z, yaw, style: 'floor' }))), 2); }
      await G.ui.say(...once('sit', [['Nobody needs anything from us for a whole minute.', { who: 'Max' }], ['I like how quiet you get in front of a fire.', { who: 'Kuan Yin' }], ['Closer. The fire is shy.', { who: 'Max' }]])); await G.wait(1.2); if (G.moves?.stand) await cap(Promise.all(P.map(([w]) => G.moves.stand(w))), 2);
    } });

    // ---- the FEEL sign: it lights up and breathes with them
    const sign = []; let glow = 0, breath = 0; own('feel_sign', m => { if (m.map) { m.emissiveMap = m.map; m.emissive = new T.Color(1, 1, 1); m.emissiveIntensity = 0; sign.push(m); } });
    G.interact.add({ id: 'feel', object: node('feel_sign') ?? undefined, at: node('feel_sign') ? undefined : at(5.48, 1.32, -3.67), r: 2.7, first: .02, label: 'Feel', async use() {
      breath = 1; G.glances = false; act(G.other, 'look', { target: at(5.48, 1.32, -3.67), secs: 3 }); snd('chime', at(5.48, 1.3, -3.67), .5); await G.ui.say(...once('feel', [['We painted it so we would remember on the bad days.', { who: 'Kuan Yin' }], ['One word. Still the hardest instruction in the house.', { who: 'Max' }], ['Breathe in. What is here?', { who: 'Kuan Yin' }]]));
      const c = await G.ui.choose([{ text: 'Something heavy' }, { text: 'Something light' }, { text: 'I do not know yet' }], 'What is in you right now?'); did('feel', c < 0 ? null : ['heavy', 'light', 'unsure'][c]);
      const o = G.other.name; await G.ui.say([o === 'Max' ? 'Then I will carry half, or just stand here with you.' : 'Then let it be heavy. I am right here.', o === 'Max' ? 'I can see it on you. It suits you.' : 'Good. Do not rush past it.', 'Not knowing counts too. Stay a second.'][max(0, c)], { who: o }); breath = 0; G.glances = true;
    } });

    // ---- the tree: a point of light with a halo for every bulb; steady, slow waves, breathing, off
    const T_ = node('tree_lights'), data = T_?.userData ?? {}, MODES = ['twinkle', 'steady', 'breathe', 'off'], tree = { mode: 0, k: 1, party: 0 }; let halo = null, tu = null;
    if (data.pts) { const N = data.cols.length, C = new Float32Array(N * 3), S = new Float32Array(N), c = new T.Color(); for (let i = 0; i < N; i++) { c.setHex(data.cols[i]); C.set([c.r, c.g, c.b], i * 3); S[i] = i * 2.39996 % 6.283; }
      const g = new T.BufferGeometry(); g.setAttribute('position', new T.BufferAttribute(new Float32Array(data.pts), 3)); g.setAttribute('col', new T.BufferAttribute(C, 3)); g.setAttribute('ph', new T.BufferAttribute(S, 1)); tu = { t: { value: 0 }, m: { value: 0 }, k: { value: 1 }, px: { value: 600 } };
      halo = new T.Points(g, new T.ShaderMaterial({ transparent: true, depthWrite: false, blending: T.AdditiveBlending, uniforms: tu, vertexShader: `attribute vec3 col;attribute float ph;varying vec3 c;uniform float t,m,k,px;void main(){float w=m<.5?.35+.65*pow(.5+.5*sin(t*1.7+ph*3.),2.):m<1.5?.85:.18+.8*pow(.5+.5*sin(t*.9+position.y*1.6),2.);c=col*w*k;vec4 p=modelViewMatrix*vec4(position,1.);p.z+=.035;gl_Position=projectionMatrix*p;gl_PointSize=clamp(px*.056/max(.2,-p.z),3.,120.);}`,
        fragmentShader: `varying vec3 c;void main(){float r=length(gl_PointCoord*2.-1.);if(r>1.)discard;float a=1.-r;float core=smoothstep(.66,.84,a),h=a*a*a;gl_FragColor=vec4(c*h*.9+(c+.06)*core*2.6,1.);
#include <tonemapping_fragment>
#include <colorspace_fragment>
}` })); halo.renderOrder = 4; root.add(halo); const v2 = new T.Vector2(); halo.onBeforeRender = (r, s, cam) => { r.getCurrentViewport ? tu.px.value = r.getCurrentViewport(v4).w * cam.projectionMatrix.elements[5] * .5 : 0; }; }
    const v4 = new T.Vector4(), bulbs = []; for (const o of meshes('tree_lights')) { o.material = new T.MeshBasicMaterial({ vertexColors: true }); o.castShadow = false; bulbs.push(o.material); }
    for (const o of meshes('tree_fir')) { const m = o.material; m.alphaTest = .24; m.transparent = false; m.alphaToCoverage = true; m.side = T.DoubleSide; m.onBeforeCompile = s => {   // both sides of a sprig are lit alike, and the tree gets darker towards its trunk
      s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vTree;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvTree=position;'); s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vTree;').replace('#include <map_fragment>', '#include <map_fragment>\ndiffuseColor.rgb*=mix(.16,1.,smoothstep(.35,1.02,length(vTree.xz)/(.62-.41*max(0.,vTree.y-.50))));').replace('#include <normal_fragment_begin>', 'float faceDirection = 1.0;\nvec3 normal = normalize( vNormal );\nvec3 nonPerturbedNormal = normal;'); }; o.customDepthMaterial = new T.MeshDepthMaterial({ depthPacking: T.RGBADepthPacking, map: m.map, alphaTest: .34, side: T.DoubleSide }); }
    const TP = at(2.62, 1.25, -3.55); G.interact.add({ id: 'tree', at: TP, r: 2.0, label: 'Tree lights', async use() {
      tree.mode = (tree.mode + 1) % 4; snd('switch', TP); did('tree', MODES[tree.mode]); act(G.me, 'reach', { target: TP, secs: 1 }); await G.wait(.4); const l = [['Twinkling. The correct setting.', 'Kuan Yin'], ['Steady. Like you.', 'Kuan Yin'], ['Look, it is breathing with us.', 'Kuan Yin'], ['And the tree is a tree again.', 'Max']][tree.mode]; return G.ui.say(l[0], { who: l[1], ms: 2600 }); } });

    // ---- synthesiser: the keys really go down, the cone of the speaker answers
    const keys = []; for (const o of meshes('synth_keys')) { const p = o.geometry.attributes.position, b = p.array instanceof Float32Array ? p.array.slice() : null; if (!b) continue; const L = Array.from({ length: SYNTH.n }, () => []), kw = SYNTH.w / SYNTH.n; o.updateMatrix(); let lo = 1e9; for (let i = 0; i < p.count; i++) lo = min(lo, b[i * 3 + 1]);
      for (let i = 0; i < p.count; i++) { const y = b[i * 3 + 1] - lo; if (!(y < .003 || y > .0104 && y < .0124)) continue; const x = b[i * 3] + o.position.x + (o.parent === root ? 0 : 0) , z = b[i * 3 + 2] + o.position.z, a = (x - SYNTH.x) * cos(SYNTH.ry) - (z - SYNTH.z) * sin(SYNTH.ry), k = Math.floor((a + SYNTH.w / 2) / kw); L[k]?.push(i); } keys.push({ p, b, L, d: new Float32Array(SYNTH.n), w: new Float32Array(SYNTH.n), live: false }); }
    const cone = node('speaker_cone'), cone0 = cone?.position.clone(), cd = V(sin(80 * PI / 180), 0, cos(80 * PI / 180)); let beat = 0; const SP = at(.50, .30, -2.35), KP = at(.55, .22, -2.98);
    const note = (k, len, gain = .8) => { for (const q of keys) { q.w[k] = 1; q.live = true; } beat = 1; const semi = Math.floor(k / 7) * 12 + [0, 2, 4, 5, 7, 9, 11][k % 7]; snd('keys', SP, gain, { semi, midi: 53 + semi, len }); G.wait(len).then(() => { for (const q of keys) q.w[k] = 0; }); };
    const TUNES = [[[0, 2, 4], .62, [4, 7, 9, 11, 9, 7, 8, 6, 4]], [[0, 4], .21, [7, 9, 10, 11, 14, 11, 10, 9, 7, 10, 14, 16, 14, 18, 16, 14, 11, 14, 16, 18, 21]]];
    G.interact.add({ id: 'synth', object: node('synth') ?? undefined, at: node('synth') ? undefined : KP, r: 1.9, label: 'Play something', async use() {
      const c = await G.ui.choose([{ text: 'Something tender' }, { text: 'Something wild' }, { text: 'Let the other one play' }]); if (c < 0) return; const w = c === 2 ? G.other : him, o = w === him ? her : him, tune = TUNES[c === 1 ? 1 : 0]; did('synth', ['tender', 'wild', 'other'][c]);
      const p = at(1.06, .03, -2.96); if (G.moves?.sit) { await cap(G.moves.walkTo?.(w, p.x, p.z, -PI / 2), 2.2); await cap(G.moves.sit(w, { x: p.x, y: p.y, z: p.z, yaw: -PI / 2, style: 'floor' }), 1.4); } act(w, 'keys', { target: KP, secs: 5 }); if (c === 1) act(o, 'dance', { secs: 5 });
      for (const k of tune[0]) note(k, 1.6, .5); for (const [i, k] of tune[2].entries()) { await G.wait(tune[1] * (i % 3 === 2 ? 1.25 : 1)); note(k, tune[1] * 1.5, .8); if (i % 4 === 3) note(tune[0][i % tune[0].length], 1, .4); }
      await G.wait(.5); await G.ui.say(...(c === 1 ? once('wild', [['The mermaids felt that in the hall.', { who: 'Kuan Yin' }], ['Neighbours: one tortoise. No complaints.', { who: 'Max' }]]) : once('tender', [[`That one sounds like the first rain.`, { who: o.name }], [`Play the sad bit again. I like the sad bit.`, { who: o.name }]]))); if (G.moves?.stand) await cap(G.moves.stand(w), 1.6);
    } });

    // ---- ukulele, autoharp and the crystal bowls: small things to brush in passing
    const strings = node('uke_strings'), uke = node('uke'), harp = node('autoharp'); let hum = 0, sway = 0; const s0 = strings?.position.clone();
    G.interact.add({ id: 'uke', object: uke ?? undefined, at: uke ? undefined : at(.2, .45, -4.35), r: 1.8, label: 'Strum', async use(it) { const p = G.interact.where(it, V()); act(her, 'strum', { target: p, secs: 1.6 }); snd('uke', p); hum = 1; sway = .5; did('uke'); await G.wait(.6); return G.ui.say(...once('uke', [['Still in tune. Nearly.', { who: 'Kuan Yin' }], ['Four strings and no secrets.', { who: 'Max' }], ['That chord always smells like the sea to me.', { who: 'Kuan Yin' }]])); } });
    G.interact.add({ id: 'harp', object: harp ?? undefined, at: harp ? undefined : at(.3, .4, -4.2), r: 1.7, label: 'Sweep the strings', async use(it) { const p = G.interact.where(it, V()); act(G.me, 'strum', { target: p, secs: 1.4 }); snd('chord', p); sway = 1; did('autoharp'); return G.wait(1.2); } });
    const ring = new T.Mesh(new T.RingGeometry(.93, 1, 48), new T.MeshBasicMaterial({ color: 0xfff1d8, transparent: true, opacity: 0, depthWrite: false, blending: T.AdditiveBlending, side: T.DoubleSide })), rings = [0, 1, 2].map(() => { const m = ring.clone(); m.material = ring.material.clone(); m.rotation.x = -PI / 2; m.visible = false; root.add(m); return m; }), ba = node('bowl_a'), bb = node('bowl_b'); let which = 0;
    const sing = async b => { if (!b) return; const p = b.position, s = b === ba ? 1 : .82; snd('bowl', at(p.x, .2, p.z), 1, { semi: b === ba ? 0 : 7 }); await Promise.all(rings.map(async (m, i) => { await G.wait(i * .35); m.visible = true; m.position.set(p.x, .20 * s + .004 * i, p.z); await tween(2.2, t => { const r = (.12 + .75 * ease(t)) * s; m.scale.set(r, r, 1); m.material.opacity = .5 * (1 - t) * (1 - t); }); m.visible = false; })); };
    G.interact.add({ id: 'bowls', object: ba ?? undefined, at: ba ? undefined : at(1, .2, -4.3), r: 1.9, label: 'Ring the bowl', async use() { act(G.me, 'reach', { target: at(1, .2, -4.33), secs: 1.2 }); const b = which++ % 2 ? bb : ba; sing(b); did('bowls'); await G.wait(1.4); return which === 1 ? G.ui.say('You can hear exactly where it ends. If you wait.', { who: 'Kuan Yin' }) : G.wait(.4); } });

    // ---- the garland: what they make here ends up on the tree
    const tips = node('tree_fir')?.userData.tips ?? [], spots = []; for (let i = 0; i < tips.length; i += 3) if (tips[i + 2] > -3.93 && tips[i + 1] > .65 && tips[i + 1] < 1.75) spots.push(V(tips[i], tips[i + 1] - .045, tips[i + 2] + .012)); const CAP = 12; let made = 0;
    const redM = new T.MeshStandardMaterial({ color: 0xc4141a, roughness: .32, envMapIntensity: .55 }), tealM = new T.MeshStandardMaterial({ color: 0x18a9bd, roughness: 1, envMapIntensity: .55 }), bg = new T.LatheGeometry([[0, -.036], [.0135, -.034], [.020, -.025], [.0212, -.016], [.017, -.006], [.0085, 0], [.007, .006], [0, .007]].map(p => new T.Vector2(...p)), 14), pg = new T.IcosahedronGeometry(.028, 4), pp = pg.attributes.position; for (let i = 0; i < pp.count; i++) { const v = V().fromBufferAttribute(pp, i), k = 1 + .13 * sin(v.x * 900 + v.y * 700) * sin(v.z * 800 + v.y * 300); pp.setXYZ(i, v.x * k, v.y * k - .02, v.z * k); } pg.computeVertexNormals();
    const orn = [new T.InstancedMesh(bg, redM, CAP), new T.InstancedMesh(pg, tealM, CAP)], M4 = new T.Matrix4(); for (const o of orn) { o.count = 0; o.castShadow = true; o.frustumCulled = false; root.add(o); }
    const from = V(1.34, .06, -2.58), CP = at(1.36, .10, -2.62), hang = async kind => { const o = orn[kind], i = o.count, to = spots[(made * 5 + 2) % max(1, spots.length)] ?? V(2.6, 1.2, -3.4); if (i >= CAP) return false; made++; o.count = i + 1; const p = V(); snd('tap', CP, .5); await tween(1.9, t => { const e = ease(t); p.lerpVectors(from, to, e); p.y += sin(PI * e) * .38; M4.makeRotationZ(sin(t * 9) * .3 * (1 - t)).setPosition(p); o.setMatrixAt(i, M4); o.instanceMatrix.needsUpdate = true; }); snd('chime', at(to.x, to.y, to.z), .35); tree.party = 1; return true; };
    G.interact.add({ id: 'craft', at: CP, r: 1.8, label: 'The garland', async use() {
      if (made === 0) await G.ui.say('Forty red bells and one of them is always missing.', { who: 'Max', ms: 2600 }); const c = await G.ui.choose([{ text: 'Thread a red bell' }, { text: 'Thread a teal pompom' }, { text: 'Leave it unfinished' }]); if (c < 0) return; did('craft', ['bell', 'pompom', 'unfinished'][c]);
      if (c === 2) return G.ui.say(...once('rest', [['It can wait. We are not a factory.', { who: 'Kuan Yin' }], ['Half done is also a kind of beautiful.', { who: 'Kuan Yin' }]])); act(G.me, 'reach', { target: CP, secs: 1.2 }); await G.wait(.4); const ok = await hang(c);
      return G.ui.say(...(ok ? once('hang', [['A little crooked. Leave it.', { who: 'Kuan Yin' }], ['That branch was waiting for it.', { who: 'Max' }], ['Every one of these is an afternoon with you.', { who: 'Kuan Yin' }], ['It leans. I also lean.', { who: 'Max' }]]) : ['The tree says that is plenty.', { who: 'Max' }])); } });
    const sloth = node('sloth'), lamb = node('lamb'); let sq = 0, sv = 0;
    G.interact.add({ id: 'sloth', object: sloth ?? undefined, at: sloth ? undefined : at(1.62, .1, -2.72), r: 2.0, label: 'Squeeze the sloth', async use(it) { const p = G.interact.where(it, V()); act(G.me, 'reach', { target: p, secs: 1 }); await G.wait(.35); sv = -5; snd('cloth', p); did('sloth'); await G.wait(.4); return G.ui.say(...once('sloth', [['He says: slower.', { who: 'Max' }], ['He has never once been late for anything.', { who: 'Kuan Yin' }], ['Management is pleased with your work.', { who: 'Max' }]])); } });

    // ---- once a frame
    const calm = G.still ? .25 : 1; let hop = 0;
    return { update(dt) {
      for (const f of [...tick]) f(dt); u.t.value += dt * calm; if (fire.on) { fire.fuel = max(.72, fire.fuel - dt * .012); } fire.k = damp(fire.k, fire.on ? min(1.15, fire.fuel) : 0, fire.on ? .9 : .5, dt); const lit = fire.k > .015; fg.visible = lit; u.k.value = fire.k; const t = u.t.value, fl = .82 + .10 * sin(t * 11.3) * sin(t * 4.1) + .08 * sin(t * 23 + sin(t * 7)); if (lit) { lamp.intensity = 2.6 * fire.k * fl; lamp.position.x = .03 * sin(t * 6.1); } for (const m of logs) m.emissiveIntensity = 1.1 * fire.k * (.8 + .2 * fl);
      glow = damp(glow, breath ? .55 + .45 * sin(G.time * 1.4) * calm : 0, 2.2, dt); for (const m of sign) m.emissiveIntensity = glow * .9;
      tree.party = max(0, tree.party - dt * .5); tree.k = damp(tree.k, tree.mode === 3 ? 0 : 1 + tree.party * 1.4, 5, dt); if (tu) { tu.t.value += dt * calm; tu.m.value = tree.mode; tu.k.value = tree.k; halo.visible = tree.k > .01; } for (const m of bulbs) m.color.setScalar(.12 + 1.5 * min(1.4, tree.k));
      for (const q of keys) if (q.live) { let mv = 0; for (let k = 0; k < SYNTH.n; k++) { const d = damp(q.d[k], q.w[k], q.w[k] ? 40 : 18, dt); if (abs(d - q.d[k]) > 1e-4) { q.d[k] = d; for (const i of q.L[k]) q.p.array[i * 3 + 1] = q.b[i * 3 + 1] - .0065 * d; mv = 1; } } if (mv) q.p.needsUpdate = true; else if (!q.w.some(v => v)) q.live = false; }
      beat = max(0, beat - dt * 3.2); if (cone) cone.position.copy(cone0).addScaledVector(cd, .005 * beat * sin(G.time * 70));
      hum = max(0, hum - dt * .6); if (strings) strings.position.copy(s0).addScaledVector(cd, .0022 * hum * sin(G.time * 95)); sway = max(0, sway - dt * .7); const w = sway * sway * sin(G.time * 7) * calm; if (uke) { uke.rotation.x = strings.rotation.x = w * .02; } if (harp) harp.rotation.x = w * .012;
      sv += (-sq * 260 - sv * 9) * dt; sq = max(-.45, min(.3, sq + sv * dt)); if (sloth) sloth.scale.set(1 - sq * .5, 1 + sq, 1 - sq * .5); if (lamb) lamb.rotation.z = -sq * .10;
    } };
  }
};
