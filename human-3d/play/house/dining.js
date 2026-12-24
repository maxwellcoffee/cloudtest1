// The dining end: tea for two, flowers, the breathing silk, a drawing for four hands, a candle, the little chandelier and the giant fan.
const F = .16, { sin, cos, PI, min, max, exp, abs, random } = Math, smooth = t => (t = min(1, max(0, t)), t * t * (3 - 2 * t));
const CHAIR = { a: { x: -1.80, z: 2.36, yaw: .03, by: [-1.36, 1.98] }, b: { x: -1.17, z: 2.80, yaw: -1.08, by: [-.82, 2.32] } };

export default {
  colliders: [{ x: -1.80, z: 3.25, r: .57, h: .92 }, { x: -1.80, z: 2.34, r: .30, h: .95 }, { x: -1.17, z: 2.80, r: .31, h: .95 }, { x: -1.16, z: 3.98, r: .31, h: .95 }, { x: -.33, z: 5.24, r: .21, h: 1.3 },
    { x: -.30, z: 1.90, w: .42, d: .82, h: 1.96 }],
  setup(G, part) {
    const { THREE, ui } = G, other = () => G.me === G.him ? G.her : G.him, N = n => part.node(n), at = (x, y, z) => G.house.at(x, y, z), play = (n, o, gain = .6) => G.audio?.play?.(n, { at: o, gain }), did = (id, c = null) => G.emit('did', 'dining:' + id, c), tasks = new Set();
    // f(0..1) every frame for s seconds of game time; it lives in this room's group space (house metres)
    const tween = (s, f) => new Promise(done => { let t = 0; const g = dt => { t = min(1, t + dt / s); f(t); if (t >= 1) { tasks.delete(g); done(); } }; tasks.add(g); });
    const V3 = (x, y, z) => new THREE.Vector3(x, y, z), root = part.root, still = G.still;
    const off = G.addUpdate(dt => { for (const g of [...tasks]) g(dt); });   // not tied to visibility, so every promise ends
    const puffTex = stops => { const c = document.createElement('canvas'); c.width = c.height = 64; const x = c.getContext('2d'), g = x.createRadialGradient(32, 32, 0, 32, 32, 32); stops.forEach(([k, a]) => g.addColorStop(k, `rgba(255,255,255,${a})`)); x.fillStyle = g; x.fillRect(0, 0, 64, 64); return new THREE.CanvasTexture(c); }, soft = puffTex([[0, 1], [.35, .4], [1, 0]]);
    const glow = (color, opacity, add = true) => new THREE.MeshBasicMaterial({ map: soft, color, transparent: true, opacity, depthWrite: false, blending: add ? THREE.AdditiveBlending : THREE.NormalBlending, toneMapped: true });

    // unseen boxes that make small things easy to tap: size and centre in house metres
    const pick = (w, h, d, x, y, z) => { const o = new THREE.Mesh(new THREE.BoxGeometry(w, h, d)); o.position.set(x, y, z); o.visible = false; root.add(o); return o; };

    // ---- steam: a few soft puffs, shared by the pot and the cups
    const puffs = []; { const m = new THREE.SpriteMaterial({ map: puffTex([[0, .55], [.3, .42], [.65, .14], [1, 0]]), color: 0xe9e4dc, toneMapped: false, transparent: true, opacity: 0, depthWrite: false }); for (let i = 0; i < 9; i++) { const s = new THREE.Sprite(m.clone()); s.visible = false; root.add(s); puffs.push({ s, t: i / 9, src: i % 3 }); } }
    const pot = N('teapot'), cupA = N('cup_a'), cupB = N('cup_b'), src = [cupA, cupB, pot]; let steam = 0, steamT = 0;

    // ---- tea
    const cb = N('chair_b'), tote = N('tote'), cbR = cb?.rotation.y ?? 0, cbHome = cb?.quaternion.clone(), up = V3(0, 1, 0), q = new THREE.Quaternion(); let bagMoved = false;
    const stream = new THREE.Mesh(new THREE.CylinderGeometry(.0022, .0034, 1, 7).translate(0, -.5, 0), new THREE.MeshStandardMaterial({ color: 0x9a4a12, roughness: .15 })); stream.visible = false; root.add(stream);
    async function clearChair() {   // her bag moves on top of the quilt and the chair rolls round to the table
      if (bagMoved || !cb) return; bagMoved = true; play('cloth', at(-1.17, .8, 2.8)); const p0 = tote?.position.clone(), p1 = V3(-1.18, F + .585, 3.98), r0 = tote?.rotation.y;
      if (tote) await tween(.8, t => { const k = smooth(t); tote.position.lerpVectors(p0, p1, k); tote.position.y += .30 * sin(PI * t); tote.rotation.y = r0 + .9 * k; });
      play('creak', at(-1.17, .3, 2.8), .35); await tween(.7, t => cb.quaternion.copy(q.setFromAxisAngle(up, 1.571 * smooth(t))).multiply(cbHome));
    }
    async function pour(cup, side) {
      if (!pot || !cup) return; const p0 = pot.position.clone(), r0 = pot.quaternion.clone(), c = cup.position, aim = Math.atan2(-(c.z - p0.z), c.x - p0.x), turn = new THREE.Quaternion().setFromAxisAngle(up, aim + .16), tilt = new THREE.Quaternion(), ax = V3(0, 0, 1), spout = V3(.106, .122, .021), w = V3(), goal = V3();
      const pose = k => { tilt.setFromAxisAngle(ax, -.72 * k); pot.quaternion.copy(turn).multiply(tilt); }; pose(1); w.copy(spout).applyQuaternion(pot.quaternion); goal.set(c.x - w.x, c.y + .155 - w.y, c.z - w.z); pot.quaternion.copy(r0);
      const go = (k, lift) => { pot.position.lerpVectors(p0, goal, k); pot.position.y += .05 * sin(PI * lift); q.copy(turn).multiply(tilt.setFromAxisAngle(ax, -.72 * smooth(k * 2 - 1))); pot.quaternion.slerpQuaternions(r0, q, smooth(k * 1.6)); };
      await tween(.5, t => go(smooth(t), t)); play('pour', at(c.x, c.y, c.z), .7); stream.visible = true;
      await tween(.95, t => { stream.position.set(c.x, c.y + .155, c.z); stream.scale.set(1, .105 * smooth(t * 6), 1); if (t > .9) stream.scale.x = stream.scale.z = max(.05, (1 - t) * 10); }); stream.visible = false; stream.scale.set(1, 1, 1);
      steam = 1; steamT = 45; await tween(.4, t => go(1 - smooth(t), t)); pot.position.copy(p0); pot.quaternion.copy(r0);
    }
    const seat = (w, c) => G.moves?.sit?.(w, { ...pos(at(c.x, F + .47, c.z)), yaw: c.yaw, style: 'chair' }), pos = v => ({ x: v.x, y: v.y, z: v.z }), cap = (p, s) => Promise.race([Promise.resolve(p), G.wait(s)]);   // nobody waits for ever
    const walk = (w, c) => { const p = at(c.by[0], F, c.by[1]); return cap(G.moves?.walkTo?.(w, p.x, p.z, c.yaw), 3); };
    G.interact.add({ id: 'tea', object: pot, pick: pick(.26, .24, .22, -1.80, F + .85, 3.27), r: 1.9, first: .02, label: 'Tea for two', async use() {
      const kind = await ui.choose([{ text: 'Jasmine' }, { text: 'Smoky black' }, { text: 'Cacao with chili' }], 'Which one is it today?'); if (kind < 0) return; if (stream.material) stream.material.color.set([0xb98a2e, 0x7a2f0c, 0x3a1a0e][kind]);
      const me = G.me, a = G.him, b = G.her, face = G.moves ? 1 : 0; clearChair(); await Promise.all([walk(a, CHAIR.a), walk(b, CHAIR.b)]); if (face) G.face?.(me === a ? CHAIR.a.yaw : CHAIR.b.yaw);
      const down = Promise.all([cap(seat(a, CHAIR.a), 2), cap(seat(b, CHAIR.b), 2)]); await pour(cupB); await pour(cupA); await down; did('tea', ['jasmine', 'black', 'cacao'][kind]); ui.say(['Smells like the garden after midnight.', 'This one tastes of campfire.', 'Careful. The chili arrives late.'][kind], { who: kind === 1 ? 'Max' : 'Kuan Yin' });
      const me_ = me.name, you = other().name;
      for (let round = 0; ; round++) {
        const c = await ui.choose(round ? [{ text: 'One more sip' }, { text: 'Get up' }] : [{ text: 'How are you, really?' }, { text: 'Just sit together' }, { text: 'Get up' }]); const last = round ? 1 : 2; if (c === last || c < 0) break;
        G.moves?.act?.(other(), 'drink', { secs: 2.4 }); play('tap', at(-1.8, .95, 3.2), .3);
        if (!round && c === 0) { did('tea-ask', 'really'); await ui.say('A bit tired, a bit scared. Don’t fix it. Just stay.', { who: you }); await ui.say('I’m here. Not going anywhere.', { who: me_ }); }
        else if (!round) { did('tea-ask', 'quiet'); await ui.say('No words. The light crosses the table by a finger.'); }
        else await ui.say(['Is that banana part of the artwork?', 'Our chairs have better casters than our car.', 'Let’s never own a sensible table.'][(round - 1) % 3], { who: round % 2 ? you : me_ });
      }
      await Promise.all([cap(G.moves?.stand?.(a), 2.5), cap(G.moves?.stand?.(b), 2.5)]);
    } });

    // ---- flowers
    const bun = [0, 1, 2].map(i => N('bunch' + i)).filter(Boolean), bq = bun.map(b => b.quaternion.clone()), want = bun.map(() => ({ y: 1, w: 1, tilt: 0, turn: 0 })), now = want.map(o => ({ ...o })); let stir = 0, worn = null;
    const petals = (n, v) => { const g = new THREE.CircleGeometry(.011, 5), m = new THREE.MeshStandardMaterial({ color: 0xe88a5a, side: THREE.DoubleSide, roughness: .8 }), L = Array.from({ length: n }, () => { const o = new THREE.Mesh(g, m); o.position.set(v.x + (random() - .5) * .16, v.y + .12 + random() * .1, v.z + (random() - .5) * .16); o.userData = { a: random() * 6, s: .7 + random() * .6 }; root.add(o); return o; }), y = v.y - .06; tween(2.6, t => { for (const o of L) { const u = min(1, t * 1.5 * o.userData.s); o.position.y = y + (1 - u) * .24; if (u < 1) { o.position.x += sin(o.userData.a + t * 9) * .0012; o.rotation.set(t * 7 + o.userData.a, t * 4, 0); } else o.rotation.set(-PI / 2, 0, o.userData.a); } }).then(() => G.wait(20)).then(() => { L.forEach(o => root.remove(o)); g.dispose(); m.dispose(); }); };
    function wear(w) {   // one flower tucked behind the ear
      const head = w.b?.head, b = bun[2]; if (!head) return false; if (worn) worn.removeFromParent(); const g = new THREE.Group(), m = new THREE.MeshStandardMaterial({ color: 0xe9573a, roughness: .65, side: THREE.DoubleSide }), s = new THREE.Shape(); s.moveTo(0, 0); s.quadraticCurveTo(.011, .012, .004, .027); s.quadraticCurveTo(0, .031, -.004, .027); s.quadraticCurveTo(-.011, .012, 0, 0);
      const geo = new THREE.ShapeGeometry(s, 5); for (let l = 0; l < 2; l++) for (let k = 0; k < 6; k++) { const o = new THREE.Mesh(geo, m); o.rotation.set(0, 0, k * PI / 3 + l * .5); o.rotateX(.45 + .45 * l); o.position.z = l * .002; g.add(o); } g.add(new THREE.Mesh(new THREE.SphereGeometry(.0055, 10, 8), new THREE.MeshStandardMaterial({ color: 0xf2b53a, roughness: .9 }))); g.traverse(o => { if (o.isMesh) o.castShadow = true; });
      w.man.updateMatrixWorld(true); const e = w.eye ?? 1.55, side = 1, p = w.man.localToWorld(V3((w === G.her ? .098 : .080) * side, 0, w === G.her ? .068 : .048)); const hp = head.getWorldPosition(V3()); p.y = w.man.position.y + e + .040; const back = V3().subVectors(p, hp); if (back.length() > .4) return false;
      g.position.copy(p); g.scale.setScalar(1.15); g.quaternion.setFromEuler(new THREE.Euler(-.1, w.yaw + side * .95, 0, 'YXZ')); G.scene.add(g); g.updateMatrixWorld(true); head.attach(g); worn = g; return true;
    }
    G.interact.add({ id: 'flowers', object: bun[1] ?? pot, at: at(-1.63, F + .99, 3.52), pick: pick(.30, .42, .30, -1.63, F + .95, 3.52), r: 2.0, label: 'The flowers', async use() {
      const o = other(), c = await ui.choose([{ text: 'Wild and tall' }, { text: 'Low and round' }, { text: 'One for ' + o.name }]); if (c < 0) return; const v = V3(-1.63, F + .87, 3.52); G.moves?.act?.(G.me, 'reach', { target: at(v.x, v.y, v.z), secs: 1.6 }); play('cloth', at(v.x, v.y, v.z), .4); stir = 1; petals(5, v); did('flowers', ['wild', 'round', 'gift'][c]);
      if (c === 0) want.forEach((w, i) => Object.assign(w, { y: 1.22, w: 1.05, tilt: .16, turn: i * .5 + .2 })); if (c === 1) want.forEach((w, i) => Object.assign(w, { y: .74, w: 1.12, tilt: .02, turn: -i * .6 }));
      await G.wait(1.1); if (c === 2) { const ok = wear(o); await ui.say(ok ? 'Behind the ear? Now I have to be charming all day.' : 'For me? Put it where we can both see it.', { who: o.name }); } else await ui.say(c ? 'Neat. Suspiciously neat.' : 'Yes. Let them do what they want.', { who: 'Kuan Yin' });
    } });

    // ---- the silk: a kaleidoscope that breathes while someone looks
    const silk = N('silk'), S = { uA: { value: 0 }, uT: { value: 0 } }; let gaze = 0, silkAt = at(-.07, 1.88, -.31);
    if (silk) { silk.material = silk.material.clone(); silk.material.customProgramCacheKey = () => 'breathing-silk'; silk.material.onBeforeCompile = s => { Object.assign(s.uniforms, S); s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nuniform float uA, uT;').replace('#include <map_fragment>', `
      vec2 k = vMapUv - .5, a = abs(k), sg = sign(k); float inn = smoothstep(.458, .40, max(a.x, a.y)); vec2 w = vec2(sin(a.y * 17. + uT * .9) + .6 * sin(a.x * 29. - uT * 1.3), sin(a.x * 19. - uT * .8) + .6 * sin(a.y * 31. + uT * 1.1)) * .016 + a * .10 * sin(uT * .55 - length(a) * 9.);
      vec4 sam = texture2D(map, .5 + sg * abs(a + w * uA * inn)); vec3 h = sam.rgb; float g = uA * inn * (.35 + .35 * sin(uT * .4 + a.x * 8. + a.y * 5.)); vec3 q3 = vec3(.57735); float ca = cos(g), sa = sin(g); sam.rgb = max(vec3(0.), h * ca + cross(q3, h) * sa + q3 * dot(q3, h) * (1. - ca)); diffuseColor *= sam;`); }; }
    G.interact.add({ id: 'silk', object: silk, r: 2.3, label: 'Look into the silk', async use() {
      gaze = 1; play('bowl', silkAt, .5); G.moves?.act?.(other(), 'look', { target: silkAt, secs: 5 }); await G.wait(2.2); ui.say('It starts to breathe, if you let it.', { who: 'Kuan Yin' }); await G.wait(1.6);
      const c = await ui.choose([{ text: 'Two zebras, guarding' }, { text: 'A doorway' }, { text: 'Us, folded in half' }], 'What do you see?'); if (c < 0) return; gaze = 1.7; did('silk', ['zebras', 'doorway', 'us'][c]);
      await ui.say(['Good. Something should guard the soft middle.', 'Then knock. Quietly. See what answers.', 'And the crease is where we touch.'][c], { who: c === 1 ? 'Max' : 'Kuan Yin' });
    } });

    // ---- chandelier and its switch
    const ch = N('chandelier'), bulb = N('bulb'), sw = N('switch'), crys = [], halo = new THREE.Mesh(new THREE.PlaneGeometry(1.5, 1.5), glow(0xffb45e, 0)), pool = new THREE.Mesh(new THREE.CircleGeometry(.60, 24), glow(0xffa550, 0)), lid = new THREE.Mesh(new THREE.PlaneGeometry(2.2, .86), glow(0xffa04a, 0)); let lit = 0, on = false, swing = 0, swT = 0;
    ch?.traverse(o => { if (o.isMesh) { o.castShadow = false; if (/crystal/.test(o.material.name)) { o.material = o.material.clone(); o.material.emissive.set(0xffc27a); o.material.emissiveIntensity = 0; crys.push(o.material); } } }); if (bulb) { bulb.castShadow = false; bulb.material = bulb.material.clone(); bulb.material.emissive.set(0xffc27a); bulb.material.emissiveIntensity = 0; }
    halo.position.set(-1.74, 2.60, 3.27); pool.rotation.x = -PI / 2; pool.position.set(-1.80, F + .7465, 3.25); lid.rotation.x = PI / 2; lid.position.set(-1.74, 2.945, 3.275); halo.visible = pool.visible = lid.visible = false; root.add(halo, pool, lid);
    const flick = async () => { on = !on; swing = max(swing, .5); play('switch', at(-.1, 1.5, .30)); play('chime', at(-1.74, 2.6, 3.27), .3); if (sw) sw.rotation.z = on ? .5 : 0; did('light', on ? 'on' : 'off'); };
    G.interact.add({ id: 'chandelier', object: ch, pick: pick(.36, .48, .36, -1.74, 2.62, 3.27), r: 2.1, label: () => on ? 'Lights off' : 'The little chandelier', async use() { swing = 1.6; await flick(); await ui.say(on ? 'Eighty crystals, one bulb. That’s confidence.' : 'The desert has enough light for now.', { who: on ? 'Max' : 'Kuan Yin' }); } });
    G.interact.add({ id: 'dining-switch', object: sw, pick: pick(.05, .15, .11, -.09, 1.50, .30), r: 1.4, label: () => on ? 'Lights off' : 'Lights on', free: true, use: flick });

    // ---- the drawing: a few loose lines, drawn by both hands in turn
    const sheet = N('drawing'), cv = document.createElement('canvas'), W = cv.width = 512, H = cv.height = 366, cx = cv.getContext('2d'), tex = new THREE.CanvasTexture(cv); tex.colorSpace = THREE.SRGBColorSpace; tex.flipY = false; tex.anisotropy = 4;
    const paper = () => { cx.fillStyle = '#f4efe2'; cx.fillRect(0, 0, W, H); tex.needsUpdate = true; }; paper(); if (sheet) { sheet.material = sheet.material.clone(); sheet.material.color.set(0xffffff); sheet.material.map = tex; tex.center.set(.5, .5); tex.rotation = PI; }
    const arc = (x, y, r, a = 0, b = 2 * PI, ry = r, n = 22) => Array.from({ length: n + 1 }, (_, i) => [x + r * cos(a + (b - a) * i / n), y + ry * sin(a + (b - a) * i / n)]), R = '#c2382c', B = '#28527a', K = '#3b2d2a', O = '#d98526', Gn = '#4d7a4a';
    const ART = [() => { const L = [[K, [[40, 300], [150, 292], [260, 302], [370, 290], [475, 300]]], [O, arc(400, 92, 40)], [O, [[400, 30], [400, 12]]], [O, [[452, 60], [468, 46]]], [O, [[348, 60], [332, 46]]], [K, [[236, 298], [242, 230], [232, 170], [238, 128]]], [K, [[262, 298], [262, 236], [256, 176], [258, 130]]], [K, [[236, 210], [196, 190], [172, 150]]], [K, [[258, 186], [304, 168], [322, 118]]]]; for (const [x, y] of [[247, 118], [170, 140], [324, 106]]) for (let k = 0; k < 9; k++) { const a = PI + k * PI / 8; L.push([Gn, [[x, y], [x + 34 * cos(a), y + 34 * sin(a)]]]); } return L; },
      () => [[K, arc(190, 140, 50, 0, 2 * PI, 58)], [K, arc(322, 146, 46, 0, 2 * PI, 54)], [K, [[142, 128], [150, 90], [190, 74], [228, 92], [238, 124]]], [K, [[278, 140], [268, 200], [262, 262]]], [K, [[366, 140], [378, 200], [382, 262]]], [K, [[280, 122], [322, 96], [364, 122]]], [B, arc(172, 138, 5)], [B, arc(208, 138, 5)], [B, arc(306, 144, 5)], [B, arc(338, 144, 5)], [R, arc(190, 162, 18, .3, PI - .3)], [R, arc(322, 166, 16, .3, PI - .3)], [K, [[170, 196], [128, 240], [112, 310]]], [K, [[212, 196], [250, 250], [256, 300]]], [K, [[306, 198], [264, 250], [256, 300]]], [K, [[342, 198], [388, 250], [402, 310]]], [R, [[256, 70], [240, 48], [224, 60], [256, 96], [288, 60], [272, 48], [256, 70]]]],
      () => [[R, arc(256, 180, 88, 0, 2 * PI, 80)], [R, [[196, 122], [172, 66], [226, 106]]], [R, [[316, 122], [340, 66], [286, 106]]], [K, arc(224, 168, 17)], [K, arc(288, 168, 17)], [K, arc(228, 172, 5)], [K, arc(284, 172, 5)], [K, [[202, 140], [226, 148]]], [K, [[310, 140], [286, 148]]], [K, [[220, 220], [238, 210], [256, 218], [274, 210], [292, 220]]], [K, [[236, 212], [241, 226], [246, 213]]], [K, [[266, 213], [271, 226], [276, 212]]], [B, [[298, 190], [306, 212], [296, 216], [298, 190]]], [O, [[150, 292], [200, 282], [256, 290], [320, 282], [366, 292]]], [Gn, arc(410, 250, 22, -PI / 2, PI)], [Gn, [[410, 228], [450, 228], [446, 262], [414, 262]]]]];
    async function draw(k) {
      paper(); const L = ART[k](), len = L.map(([, p]) => p.reduce((s, q, i) => i ? s + Math.hypot(q[0] - p[i - 1][0], q[1] - p[i - 1][1]) : 0, 0) + 18), tot = len.reduce((a, b) => a + b), wob = L.map(() => random() * 9); let li = 0, seg = 1, done = 0, d0 = 0; cx.lineCap = cx.lineJoin = 'round'; cx.lineWidth = 5; let since = 0;
      await tween(5.2, t => { const goal = t * tot; let guard = 400; while (li < L.length && done + d0 < goal && guard--) { const [c, p] = L[li]; if (seg >= p.length) { done += len[li]; li++; seg = 1; d0 = 0; continue; } const a = p[seg - 1], b = p[seg], l = Math.hypot(b[0] - a[0], b[1] - a[1]); cx.strokeStyle = c; cx.beginPath(); cx.moveTo(a[0] + sin(seg - 1 + wob[li]) * 1.4, a[1] + cos((seg - 1) * 1.7 + wob[li]) * 1.4); cx.lineTo(b[0] + sin(seg + wob[li]) * 1.4, b[1] + cos(seg * 1.7 + wob[li]) * 1.4); cx.stroke(); d0 += l; seg++; } if (++since % 3 === 0 || t === 1) tex.needsUpdate = true; });
    }
    G.interact.add({ id: 'drawing', object: sheet, at: at(-2.07, F + .86, 3.01), pick: pick(.30, .06, .30, -2.07, F + .76, 3.01), r: 1.8, first: .05, label: 'Draw together', async use() {
      const c = await ui.choose([{ text: 'A Joshua tree' }, { text: 'Each other' }, { text: 'A very small demon' }], 'Two pencils, one sheet.'); if (c < 0) return; const p = at(-2.07, .95, 3.01); G.moves?.act?.(G.me, 'reach', { target: p, secs: 4.5 }); play('page', p, .5); ui.say(['You do the trunk. I’ll do the hair.', 'Hold still. No, stiller.', 'Give it a mug. Everyone calms down with a mug.'][c], { who: ['Kuan Yin', 'Max', 'Kuan Yin'][c] });
      await draw(c); did('drawing', ['tree', 'us', 'demon'][c]); await ui.say(['It leans, like the real ones.', 'Not one line is right, and it’s us.', 'Smaller on paper, isn’t it?'][c], { who: ['Max', 'Kuan Yin', 'Max'][c] });
    } });

    // ---- the candle at the small shrine
    const cd = N('candle'), flame = new THREE.Group(); let burn = 0, burning = false; { const g = new THREE.SphereGeometry(.0062, 10, 10); g.scale(1, 2.5, 1); g.translate(0, .014, 0); const pa = g.attributes.position; for (let i = 0; i < pa.count; i++) { const y = pa.getY(i), k = y > .014 ? 1 - .75 * ((y - .014) / .0155) : 1; pa.setX(i, pa.getX(i) * k); pa.setZ(i, pa.getZ(i) * k); } flame.add(new THREE.Mesh(g, new THREE.MeshBasicMaterial({ color: new THREE.Color(5, 2.6, .8) }))); const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: soft, color: 0xff9a3c, transparent: true, opacity: .55, depthWrite: false, blending: THREE.AdditiveBlending })); s.scale.setScalar(.34); s.position.y = .02; flame.add(s); flame.userData.s = s; flame.visible = false; root.add(flame); if (cd) flame.position.copy(cd.position).add(V3(0, .018, 0)); }
    G.interact.add({ id: 'candle', object: cd, at: at(-.42, 1.00, 5.16), pick: pick(.44, .50, .44, -.33, 1.05, 5.24), r: 1.8, first: .08, label: () => burning ? 'Blow out the candle' : 'Light a candle', async use() {
      const p = at(-.485, .85, 5.115); if (burning) { burning = false; play('tap', p, .2); did('candle', 'out'); return ui.say('Thank you. That’s enough light for one wish.', { who: 'Kuan Yin' }); }
      G.moves?.act?.(G.me, 'reach', { target: p, secs: 1.4 }); await G.wait(.7); play('fire', p, .25); burning = true; await G.wait(.4); const c = await ui.choose([{ text: 'For someone we love' }, { text: 'For something we let go' }, { text: 'Just for the quiet' }], 'Who is it for?'); play('bowl', p, .4); did('candle', ['love', 'release', 'quiet'][max(0, c)]);
      G.moves?.act?.(G.her, 'pray', { secs: 3 }); await ui.say(['Say the name inside. That’s loud enough.', 'We don’t push it out. We open the hand.', 'Then nobody has to say anything.'][max(0, c)], { who: 'Kuan Yin' });
    } });

    // ---- the giant fan trembles on its string
    const fan = N('fan'); let fA = 0, fT = 0;
    G.interact.add({ id: 'fan', object: fan, r: 1.9, label: 'The giant fan', async use() { fA = 1; fT = 0; play('cloth', at(-.1, 1.5, 4.66), .7); G.moves?.act?.(G.me, 'reach', { target: at(-.1, 1.4, 4.4), secs: 1.2 }); did('fan'); stir = max(stir, .8); await G.wait(.7); await ui.say(random() < .5 ? 'One good flap and the whole house lifts off.' : 'It came home on the roof of the car. Twice.', { who: random() < .5 ? 'Max' : 'Kuan Yin' }); } });

    let T = 0; return { update(dt) {
      T += dt; const e = (k, r = 3) => 1 - exp(-r * dt);
      // steam
      steamT = max(0, steamT - dt); steam += ((steamT > 0 ? 1 : 0) - steam) * e(0, .8); const show = steam > .02; for (const p of puffs) { p.s.visible = show && !!src[p.src]; if (!p.s.visible) continue; p.t = (p.t + dt * .42) % 1; const o = src[p.src].position; p.s.position.set(o.x + sin(T * 1.1 + p.t * 5 + p.src) * .012, o.y + (p.src === 2 ? .15 : .065) + p.t * .16, o.z + cos(T * .9 + p.t * 4) * .010); p.s.scale.setScalar(.06 + .12 * p.t); p.s.material.opacity = .55 * steam * sin(PI * p.t); }
      // flowers
      if (stir > .01) { stir *= exp(-1.1 * dt); bun.forEach((b, i) => { const n = now[i], w = want[i]; for (const k in n) n[k] += (w[k] - n[k]) * e(0, 3.5); b.quaternion.setFromAxisAngle(up, n.turn).multiply(bq[i]); b.rotateX(n.tilt * (i === 1 ? -1 : .6) + (still ? 0 : .05 * stir * sin(T * 7 + i * 2))); b.rotateZ(n.tilt * [1, .2, -1][i] + (still ? 0 : .05 * stir * cos(T * 6 + i))); b.scale.set(n.w, n.y, n.w); }); }
      // silk
      if (silk) { const d = G.cam.position.distanceTo(silkAt); if (d > 3.4) gaze = 0; const g = gaze * (still ? .35 : 1); S.uA.value += (g - S.uA.value) * e(0, .7); if (S.uA.value > .003) S.uT.value += dt * (still ? .3 : 1); else S.uA.value = 0; silk.rotation.x = 0; }
      // light
      const l0 = lit; lit += ((on ? 1 : 0) - lit) * e(0, on ? 9 : 5); if (abs(lit - l0) > 1e-4) { if (bulb) bulb.material.emissiveIntensity = lit * 9; for (const m of crys) m.emissiveIntensity = lit * .55; halo.material.opacity = lit * .30; pool.material.opacity = lit * .16; lid.material.opacity = lit * .22; halo.visible = pool.visible = lid.visible = lit > .01; } if (halo.visible) halo.quaternion.copy(G.cam.quaternion);
      if (ch && swing > .002) { swing *= exp(-.55 * dt); swT += dt; ch.rotation.set(.045 * swing * sin(swT * 4.6), .10 * swing * sin(swT * 1.3), .035 * swing * sin(swT * 4.1 + 1)); }
      // candle
      burn += ((burning ? 1 : 0) - burn) * e(0, 6); flame.visible = burn > .03; if (flame.visible) { const f = .92 + (still ? 0 : .07 * sin(T * 11) + .05 * sin(T * 17.3)); flame.scale.set(burn * (2 - f), burn * f, burn * (2 - f)); flame.rotation.z = still ? 0 : .06 * sin(T * 3.1); flame.userData.s.material.opacity = .42 * burn * f; }
      // fan
      if (fan && fA > .002) { fT += dt; fA *= exp(-1.3 * dt); fan.rotation.set(.055 * fA * sin(fT * 9), 0, -.05 * fA * abs(sin(fT * 6.3))); }
    } };
  }
};
