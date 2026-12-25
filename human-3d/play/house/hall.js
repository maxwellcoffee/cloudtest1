// The hall, the quiet heart of the house: the open shell between the mermaids, two bells, the blue scroll, the basket, a robe, the light.
const { sin, cos, PI, min, max, abs, exp, hypot } = Math, ease = t => (t = min(1, max(0, t))) * t * (3 - 2 * t);
const pick = (() => { const last = new Map(); return L => { let i; do i = Math.floor(Math.random() * L.length); while (L.length > 1 && i === last.get(L)); last.set(L, i); return L[i]; }; })();
export default {
  colliders: [ { x: -7.265, z: -.375, w: .53, d: .54, h: .7 }, { x: -5.60, z: -1.30, r: .19, h: .5 }, { x: -5.33, z: .385, w: .36, d: .18, h: .3 } ],
  setup(G, part) {
    const { THREE } = G, V = (x, y, z) => new THREE.Vector3(x, y, z), at = (x, y, z) => G.house.at(x, y, z), n = k => part.node(k), jobs = new Set(), calm = G.still ? .35 : 1;
    const snd = (name, p, gain = 1) => G.audio?.play?.(name, { at: p, gain }), did = (k, c = null) => G.emit('did', 'hall:' + k, c), say = (t, w, o) => G.ui.say(t, { ...(w ? { who: w.name ?? w } : {}), ...o });
    const run = (secs, f) => new Promise(done => { let t = 0; const j = dt => { t += dt; f(min(1, t / secs), t, dt); if (t >= secs) { jobs.delete(j); done(); } }; jobs.add(j); });   // game time, always ends
    G.addUpdate(dt => { for (const j of [...jobs]) j(dt); });
    const act = (w, name, o) => { try { G.moves?.act?.(w, name, o)?.catch?.(() => {}); } catch { /* the pose is only a bonus */ } };
    const grab = (w, p, secs) => { const dx = p.x - w.pos.x, dz = p.z - w.pos.z, d = hypot(dx, dz) || 1, r = min(d, .50); act(w, 'reach', { target: V(w.pos.x + dx / d * r, max(p.y, w.pos.y + (w === G.him ? 1.26 : 1.14)), w.pos.z + dz / d * r), secs }); };   // a hand held out towards it without folding over: seen through their own eyes a deep bend is all shirt
    const turn = (yaw, pitch, secs = .7) => { const y = G.c.yaw, p = G.c.pitch, d = Math.atan2(sin(yaw - y), cos(yaw - y)); return run(secs, k => { k = ease(k); G.c.yaw = y + d * k; G.c.pitch = p + (pitch - p) * k; }); };
    const look = (p, secs) => { const c = G.cam.position, dx = p.x - c.x, dz = p.z - c.z; return turn(Math.atan2(dx, dz), Math.atan2(c.y - p.y, hypot(dx, dz)), secs); };
    const own = (o, name) => { const m = o?.isMesh ? o : o?.children?.find(c => c.isMesh && (!name || c.material.name === name)); if (!m) return null; m.material = m.material.clone(); return m; };   // its own copy of the material, so it can glow alone

    const touch = (g, x, y, z) => { const m = new THREE.Mesh(g); m.position.set(x, y, z); m.visible = false; part.root.add(m); return m; };   // where a finger may land: never drawn, only felt by the ray

    // ---- glow: sprites of light that cost nothing while they are off
    const dot = (() => { const c = document.createElement('canvas'); c.width = c.height = 64; const g = c.getContext('2d'), r = g.createRadialGradient(32, 32, 0, 32, 32, 32); r.addColorStop(0, 'rgba(255,255,255,1)'); r.addColorStop(.25, 'rgba(255,255,255,.45)'); r.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = r; g.fillRect(0, 0, 64, 64); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t; })();
    const add = o => ({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, map: dot, opacity: 0, ...o }), aura = new THREE.Sprite(new THREE.SpriteMaterial(add({ color: 0xffd9b8, depthTest: false }))); aura.visible = false; aura.scale.setScalar(.34); part.root.add(aura);
    const M = 26, mp = new Float32Array(M * 3), mg = new THREE.BufferGeometry(); mg.setAttribute('position', new THREE.BufferAttribute(mp, 3)); const motes = new THREE.Points(mg, new THREE.PointsMaterial(add({ color: 0xffdcae, size: .035 }))); motes.frustumCulled = false; motes.visible = false; part.root.add(motes);
    const wave = new THREE.Mesh(new THREE.RingGeometry(.90, 1, 48), new THREE.MeshBasicMaterial({ color: 0xffd98a, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide })); wave.rotation.x = -PI / 2; wave.visible = false; part.root.add(wave);

    // ---- the shell on the altar: give something, or take something
    const pearl = n('pearl'), pm = own(pearl), lid = n('shell_lid'), flower = n('offer_flower'), note = n('offer_note'), P0 = pearl?.position.clone() ?? V(-7.3, .87, -.33), pw = at(P0.x, P0.y, P0.z), L0 = lid?.rotation.z ?? 0; let glow = 0, rest = .05, breath = 0;
    if (pm) { pm.material.emissive = new THREE.Color(1, .80, .62); pm.material.emissiveIntensity = 0; } for (const o of [flower, note]) if (o) o.visible = false;
    if (G.saved?.did?.['hall:shell'] === 'flower' && flower) flower.visible = true;
    const appear = async (o, h) => { if (!o) return run(.6, () => {}); const y = o.position.y; o.visible = true; await run(.8, k => { o.position.y = y + h * (1 - ease(k)); o.scale.setScalar(.4 + .6 * ease(k * 2)); }); o.position.y = y; };
    const thanks = ['Thank you for the coffee. And for the mornings.', 'Thank you for this house, creaks and all.', 'Thank you for coming back to the table.', 'Thank you for laughing first.'], worries = ['It can sit in there tonight. We will not carry it to bed.', 'It was smaller than it felt, once it had a place.', 'We heard it. That was all it wanted.'], gifts = ['Warm. Like holding a small moon.', 'There was plenty. There is always plenty.', 'Breathe in. That is for you. Breathe out. That is for me.'];
    if (pearl) pearl.name = 'shell_pearl';   // everything here holds the object itself; the poodle has the same name, and whoever hides the dog by name would take this one along
    // the glaze: two windows far off draw small bright strokes on every ridge, as bright as the light that falls on the figure allows
    part.root.traverse(o => { const m = o.isMesh && o.material; if (!m || m.name !== 'glaze' || m.userData.shiny) return; m.userData.shiny = true; const was = m.onBeforeCompile, key = m.customProgramCacheKey; m.onBeforeCompile = function (s, r) { was?.call(this, s, r);
      s.fragmentShader = s.fragmentShader.replace('#include <opaque_fragment>', `{vec3 gN=normalize(normal),gV=normalize(vViewPosition),gE=(reflectedLight.indirectDiffuse+reflectedLight.directDiffuse)/max(diffuseColor.rgb,vec3(.03));float g=0.;
        vec3 gH=normalize(gV+normalize((viewMatrix*vec4(.62,.55,.56,0.)).xyz));g+=pow(max(dot(gN,gH),0.),240.)*3.8+pow(max(dot(gN,gH),0.),40.)*.17;gH=normalize(gV+normalize((viewMatrix*vec4(.50,.72,-.48,0.)).xyz));g+=pow(max(dot(gN,gH),0.),200.)*2.8+pow(max(dot(gN,gH),0.),32.)*.12;
        float rim=pow(1.-max(dot(gN,gV),0.),3.);outgoingLight+=gE*(g*vec3(1.,.97,.90)+rim*vec3(.03,.05,.045));}\n#include <opaque_fragment>`); }; m.customProgramCacheKey = () => (key?.call(m) ?? '') + 'glaze'; m.needsUpdate = true; });
    // the soft shadows of the two heads on the wall behind them
    { const c = document.createElement('canvas'); c.width = c.height = 128; const x = c.getContext('2d'), blob = (u, v, r, a) => { const g = x.createRadialGradient(u, v, 0, u, v, r); g.addColorStop(0, `rgba(0,0,0,${a})`); g.addColorStop(.45, `rgba(0,0,0,${a * .72})`); g.addColorStop(1, 'rgba(0,0,0,0)'); x.fillStyle = g; x.fillRect(0, 0, 128, 128); }; blob(62, 38, 34, .62); blob(66, 84, 40, .42); blob(54, 112, 46, .34);
      const t = new THREE.CanvasTexture(c), m = new THREE.MeshBasicMaterial({ map: t, color: 0, transparent: true, depthWrite: false, opacity: .42, polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -2 }); for (const [z, y, w, h, k] of [[-.292, .968, .20, .27, 1], [-.578, .955, .18, .25, .8]]) { const o = new THREE.Mesh(new THREE.PlaneGeometry(w, h), k < 1 ? Object.assign(m.clone(), { opacity: m.opacity * k }) : m); o.rotation.y = PI / 2; o.position.set(-7.5275, y, z); o.name = 'figure_shadow'; o.raycast = () => {}; o.castShadow = o.receiveShadow = false; part.root.add(o); } }
    G.interact.add({ id: 'shell', object: pearl ?? undefined, pick: touch(new THREE.SphereGeometry(.105, 10, 8), P0.x - .03, P0.y + .02, P0.z), at: at(P0.x - .025, P0.y + .045, P0.z), r: 1.7, label: 'The open shell', async use() {
      look(pw, .7); rest = .35; const i = await G.ui.choose([{ text: 'Give a thank-you' }, { text: 'Give a worry to keep' }, { text: 'Take a little light' }], 'Something to give, or something to take?'); if (i < 0) { rest = .05; return; } const me = G.me, o = G.other;
      try {
        grab(me, pw, 1.6);
        if (i === 0) { snd('cloth', pw, .4); await run(.4, () => {}); if (note) note.visible = false; await appear(flower, .16); glow = 1; snd('bowl', pw, .8); act(o, 'pray', { secs: 3 }); did('shell', 'flower'); await Promise.race([say(pick(thanks), me), G.wait(4)]); }
        else if (i === 1) { snd('page', pw, .6); await run(.3, () => {}); if (flower) flower.visible = false; await appear(note, .16); snd('creak', pw, .3); await run(1.0, k => { if (lid) lid.rotation.z = L0 - .98 * ease(k); }); glow = 1.3; snd('bowl', pw, .9); const s = say(pick(worries), o); await run(1.5, () => {}); if (note) note.visible = false; await run(1.1, k => { if (lid) lid.rotation.z = L0 - .98 * (1 - ease(k)); }); did('shell', 'worry'); await Promise.race([s, G.wait(.6)]); }
        else { snd('harp', pw, .6); glow = 1.6; act(o, 'pray', { secs: 4 }); const lift = run(4.4, k => { const h = ease(min(1, k * 3.2)) * ease(min(1, (1 - k) * 3)); if (pearl) { pearl.position.y = P0.y + .085 * h; pearl.position.x = P0.x + .055 * h; } glow = max(glow, 1.2 * h); });
          const a = V(0, 0, 0), s = pearl ? pearl.position : P0, H = G.house.HOME, F = G.house.FLOOR; motes.visible = true; const fly = run(4.4, (k, t) => { motes.material.opacity = .85 * ease(k * 6) * ease((1 - k) * 4); for (let q = 0; q < M; q++) { const w = q % 2 ? o : me, u = ease((t - .5 - q * .07) / 1.9), g = q * 2.4 + t * 1.6, r = .05 + .10 * sin(PI * u); a.set(w.pos.x - H.x, w.man.position.y - F + 1.18, w.pos.z - H.z); mp[q * 3] = s.x + (a.x - s.x) * u + r * cos(g); mp[q * 3 + 1] = s.y + (a.y - s.y) * u + .16 * sin(PI * u) + r * .6 * sin(g * 1.3); mp[q * 3 + 2] = s.z + (a.z - s.z) * u + r * sin(g); } mg.attributes.position.needsUpdate = true; });
          say(pick(gifts), o); await Promise.all([lift, fly]); motes.visible = false; if (pearl) pearl.position.copy(P0); did('shell', 'light'); }
      } finally { rest = .05; if (lid) lid.rotation.z = L0; motes.visible = false; } } });

    // ---- two bells
    const bells = [n('bell_a'), n('bell_b')], sw = [0, 0], bt = [0, 0], base = bells.map(b => b?.position.clone()); let lastRing = [-99, -99], wv = null;
    const lines = [['That one is for the ancestors. And the cats.', 'Low and gold. Like you before breakfast.', 'Hear it go all the way down the hall?'], ['Tiny bell, enormous opinion.', 'That is how a hummingbird knocks.', 'I heard that in my teeth.']];
    // from close by the head cannot bend far enough to look straight at a bell (game.js stops at .84), so there the bells get a little help
    bells.forEach((b, i) => { if (!b) return; const p = at(base[i].x, base[i].y + .025, base[i].z); G.interact.add({ id: i ? 'bell_b' : 'bell_a', object: b, pick: touch(new THREE.SphereGeometry(i ? .045 : .055, 10, 8), base[i].x, base[i].y + .025, base[i].z), at: p, r: 1.6, get first() { return G.c.pitch > .8 ? .01 + .005 * i : 0; }, label: i ? 'The tiny bell' : 'The gold bell', async use() {
      look(p, .5); grab(G.me, p, 1.1); await G.wait(.35); sw[i] = 1; bt[i] = 0; snd(i ? 'chime' : 'bowl', p, i ? .7 : .9); const both = G.time - lastRing[1 - i] < 14 && G.time - lastRing[i] > 1; lastRing[i] = G.time; wv = { t: 0, p: base[i], s: i ? .13 : .20 };
      if (both) { glow = max(glow, 1); did('bells', 'both'); say('Together they make a third note. Listen.', G.other); lastRing = [-99, -99]; } else { did('bells', i ? 'small' : 'gold'); say(pick(lines[i]), G.other); } await G.wait(.5); } }); });

    // ---- the scroll: the six signs light up one after the other while they chant
    const scroll = n('scroll'), signs = [0, 1, 2, 3, 4, 5].map(i => own(n('sign_' + i))), lit = new Float32Array(6), want = new Float32Array(6), hue = [0xfff1d6, 0x12e06a, 0xffc400, 0x1f5cff, 0xff1e1e, 0x8a4bff]; let sway = 0, swt = 0; const sp = at(-5.86, 1.42, -1.50);
    const ink = (() => {   // only the brush strokes shine, with a soft halo: a mask made from the panel's own picture
      const im = signs.find(Boolean)?.material.map?.image; if (!im) return null; const w = im.width, h = im.height, c = document.createElement('canvas'), q = document.createElement('canvas'); c.width = w; c.height = h; q.width = w >> 3; q.height = h >> 3; const g = c.getContext('2d', { willReadFrequently: true }), k = q.getContext('2d'); g.drawImage(im, 0, 0); const d = g.getImageData(0, 0, w, h), a = d.data, m = w * .1, e = h * .02;
      for (let i = 0; i < a.length; i += 4) { const x = (i >> 2) % w, y = (i >> 2) / w | 0, v = x < m || x > w - m || y < e || y > h - e ? 0 : min(1, max(0, (hypot(a[i] - 226, a[i + 1] - 132, a[i + 2] - 24) - 38) / 42)); a[i] = a[i + 1] = a[i + 2] = v * 255; a[i + 3] = 255; }
      g.putImageData(d, 0, 0); k.drawImage(c, 0, 0, q.width, q.height); g.globalCompositeOperation = 'lighter'; g.globalAlpha = .55; g.imageSmoothingQuality = 'high'; g.drawImage(q, 0, 0, w, h); const t = new THREE.CanvasTexture(c), s = signs.find(Boolean).material.map; t.flipY = s.flipY; t.wrapS = s.wrapS; t.wrapT = s.wrapT; t.channel = s.channel; return t; })();
    signs.forEach((m, i) => { if (!m) return; m.material.emissive = new THREE.Color(hue[i]); m.material.emissiveMap = ink ?? m.material.map; m.material.emissiveIntensity = 0; scroll?.attach(m); });
    if (scroll) G.interact.add({ id: 'scroll', object: scroll, at: sp, r: 2.1, first: -.03, label: 'Chant together', async use() {
      const me = G.me, o = G.other; look(sp, .8); act(me, 'pray', { secs: 5 }); act(o, 'pray', { secs: 5 }); sway = .5; snd('cloth', sp, .3); G.ui.say('Om… mani… padme… hum…', { who: 'Both, softly', ms: 4600 });
      try { for (let i = 0; i < 6; i++) { want[i] = 1; snd('bowl', sp, .35 + .05 * i); await G.wait(i === 5 ? .9 : .68); } } finally { want.fill(0); }
      did('scroll'); say(pick(['The whole house just let its shoulders down.', 'Six sounds, and the day is a different size.', 'You were half a breath behind. I liked it.']), o); } });

    // ---- the laundry
    const sock = n('sock'), S0 = sock?.position.clone(), SR = sock?.rotation.clone(), bp = at(-5.60, .60, -1.28);
    const hop = async (h, side) => { if (!sock) return; snd('cloth', bp, .7); await run(1.15, k => { const u = 4 * k * (1 - k); sock.position.set(S0.x + .13 * sin(PI * k) * side, S0.y + h * u, S0.z + .10 * sin(PI * k)); sock.rotation.set(SR.x + 6.283 * ease(k) * side, SR.y, SR.z + 6.283 * ease(k)); }); sock.position.copy(S0); sock.rotation.copy(SR); snd('cloth', bp, .4); await run(.35, k => sock.scale.set(1, 1 - .45 * sin(PI * k), 1)); sock.scale.setScalar(1); };
    G.interact.add({ id: 'laundry', object: sock ?? undefined, pick: touch(new THREE.CylinderGeometry(.215, .18, .53, 14), -5.60, .43, -1.30), at: bp, r: 1.8, label: 'The laundry', async use() {
      look(bp, .6); const i = await G.ui.choose([{ text: 'Do it now, together' }, { text: 'Look for the other sock' }, { text: 'Pretend we did not see it' }], 'It has been waiting.'); if (i < 0) return; const o = G.other, me = G.me; grab(me, bp, 1.4);
      if (i === 0) { grab(o, bp, 1.4); await hop(.42 * calm + .1, 1); say('You fold. I will tell you how well you fold.', o); }
      else if (i === 1) { await hop(.62 * calm + .1, -1); say('One sock. In all these years, always one sock.', o); }
      else { if (sock) { await run(.9, k => { sock.position.y = S0.y - .10 * ease(k); }); say('It sank. It knows.', o); G.wait(2.6).then(() => run(.7, k => { sock.position.y = S0.y - .10 * (1 - ease(k)); })); } else say('What laundry?', o); }
      did('laundry', ['fold', 'search', 'ignore'][i]); } });

    // ---- the robe on the hook
    const robe = n('robe'), rp = at(-5.86, 1.32, .44); let rs = 0, rt = 0;
    // both hands take hold of it with 'strum'; the act 'hug' would look for the other person
    let hugT = -1; const R0 = robe?.position.clone();
    if (robe) G.interact.add({ id: 'robe', object: robe, at: rp, r: 1.7, label: 'Hug the robe', async use() {
      const me = G.me, o = G.other, H = G.house.HOME, off = w => hypot(w.pos.x - rp.x, w.pos.z - rp.z), limit = (p, s) => Promise.race([p ?? 0, G.wait(s)]); look(rp, .5);
      if (off(o) < .95) G.moves?.walkTo?.(o, H.x - 6.60, H.z - .62, .85);   // the other one makes room: this hug is for the robe
      await limit(G.moves?.walkTo?.(me, H.x - 5.89, H.z - .11, .04, { secs: 2.2 }), 2.4);
      turn(.03, .74, .5); act(me, 'strum', { target: at(-5.865, me === G.him ? 1.58 : 1.45, .25), secs: 2.7 }); await G.wait(.45); snd('cloth', rp, .8); hugT = 0; rs = .35; rt = 0; await G.wait(1.7); did('robe'); say(pick(['I am right here, you know.', 'It gives better hugs than most people.', 'Sage and sunshine. Do not ever wash it.']), o); await G.wait(.6); } });

    // ---- the ceiling lamp and its switch
    const toggle = n('switch_toggle'), glass = own(n('lamp_glass')), lp = new THREE.PointLight(0xffcf98, 0, 4.6, 1.7), swp = at(-5.09, 1.43, -.275); lp.position.set(-6.22, 2.12, -.50); part.root.add(lp); let on = false, lv = 0, tk = 0;
    if (glass) { glass.material.emissive = new THREE.Color(1, .80, .55); glass.material.emissiveIntensity = 0; glass.castShadow = false; } if (toggle) toggle.rotation.z = .35;
    G.interact.add({ id: 'light', at: swp, object: toggle ?? undefined, r: 1.6, label: () => on ? 'Light off' : 'Light on', async use() { look(swp, .4); grab(G.me, swp, .9); await G.wait(.25); on = !on; snd('switch', swp); did('light', on ? 'on' : 'off'); say(on ? pick(['Hello, ladies.', 'There. The mermaids like to be seen.']) : pick(['Goodnight, ladies.', 'The shell glows better in the dark.']), G.me); await G.wait(.3); } });

    return { update(dt) {
      breath += dt; glow *= exp(-dt * .9); const g = rest * (1 + .3 * sin(breath * 1.4)) + glow; if (pm) pm.material.emissiveIntensity = min(.85, g * .7); aura.visible = g > .09; if (aura.visible) { aura.position.copy(pearl.position); aura.position.y += .02; aura.position.x += .04; aura.material.opacity = min(.30, (g - .05) * .30); aura.scale.setScalar(.22 + .10 * min(1.4, g)); }
      for (let i = 0; i < 2; i++) { const b = bells[i]; if (!b || sw[i] < .002) continue; bt[i] += dt; sw[i] *= exp(-dt * 1.5); const up = ease(bt[i] / .15) * ease((1.4 - bt[i]) / .5); b.position.y = base[i].y + .022 * up; b.rotation.set(.30 * sw[i] * up * sin(bt[i] * 21), b.rotation.y, .42 * sw[i] * up * sin(bt[i] * 21 + .7)); }
      if (wv) { wv.t += dt; const k = wv.t / 1.6; wave.visible = k < 1; if (k < 1) { wave.position.set(wv.p.x, wv.p.y + .03, wv.p.z); wave.scale.setScalar(.03 + wv.s * k); wave.material.opacity = .5 * (1 - k) ** 2; } else wv = null; }
      let any = false; for (let i = 0; i < 6; i++) { const m = signs[i]; if (!m || abs(want[i] - lit[i]) < .002) continue; any = true; lit[i] += (want[i] - lit[i]) * (1 - exp(-(want[i] ? 5 : 1.1) * dt)); m.material.emissiveIntensity = lit[i] * .85; } if (scroll && (sway > .003)) { swt += dt; sway *= exp(-dt * .45); scroll.rotation.set(-.012 * sway * (1 + sin(swt * 2.3)), 0, .045 * calm * sway * sin(swt * 2.9)); }
      if (hugT >= 0) { hugT += dt; const h = ease(hugT / .5) * ease((2.4 - hugT) / .7); robe.position.z = R0.z - .09 * h; robe.scale.set(1 - .18 * h, 1, 1 + .5 * h); if (hugT > 2.5) { hugT = -1; robe.position.copy(R0); robe.scale.setScalar(1); } }
      if (rs > .004) { rt += dt; rs *= exp(-dt * 1.1); robe.rotation.set(.10 * rs * abs(sin(rt * 3.1)), 0, .07 * rs * sin(rt * 3.9)); }
      const w = on ? 1 : 0; if (abs(w - lv) > .001) { lv += (w - lv) * (1 - exp(-12 * dt)); lp.intensity = 2.2 * lv; if (glass) glass.material.emissiveIntensity = 2.0 * lv; } tk += ((on ? -.35 : .35) - tk) * (1 - exp(-20 * dt)); if (toggle) toggle.rotation.z = tk;
    } };
  }
};
