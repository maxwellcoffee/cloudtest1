// The movement room: swing in the silk, bounce, stretch, read by colour, light the pink lamp, dance with the red dancer.
const { sin, cos, PI, min, max, abs, exp, hypot } = Math, ease = t => (t = min(1, max(0, t))) * t * (3 - 2 * t);
const SILK = { x: -2.6, z: -2.325, r: .20, h: 1.6 }, TRAMP = { x: -2.55, z: -4.02, r: .50, h: .4 };
export default {
  colliders: [
    { x: -4.23, z: -4.61, w: 1.35, d: .66, h: 2.2 },            // desk and bookcase
    TRAMP, { x: -2.55, z: -4.42, w: .84, d: .12, h: 1.3 },      // trampoline, its handle
    SILK, { x: -.512, z: -4.482, w: .88, d: .42, ry: -PI / 4, h: 1.05 }, { x: -1.36, z: -4.70, r: .14, h: .75 },   // silk, red locker, turquoise pedestal
    { x: -4.70, z: -3.42, r: .15, h: .4 }, { x: -4.88, z: -2.45, w: .12, d: .62, h: 1.8 }, { x: -4.62, z: .22, r: .24, h: .3 }   // rope pail, mirror, cushion
  ],
  setup(G, part) {
    const { THREE } = G, V = (x, y, z) => G.house.at(x, y, z), n = k => part.node(k), F = .16, say = (t, w) => G.ui.say(t, w ? { who: w.name } : {}), snd = (name, p, gain = 1) => G.audio?.play?.(name, { at: p, gain }), did = (k, c = null) => G.emit('did', 'movement:' + k, c);
    const silk = n('silk'), bed = n('tramp_bed'), dancer = n('dancer'), shade = n('lamp_shade'), bulb = n('lamp_bulb'), open = n('open_book'), books = ['book_red', 'book_blue', 'book_white'].map(n), jobs = new Set(), calm = G.still ? .3 : 1;
    // small helpers in game time; every one of them ends
    const run = (secs, f) => new Promise(done => { let t = 0; const j = dt => { t += dt; f(min(1, t / secs), t, dt); if (t >= secs) { jobs.delete(j); done(); } }; jobs.add(j); });
    const off = G.addUpdate(dt => { for (const j of [...jobs]) j(dt); });      // after the walkers have moved, before the camera looks
    const go = async (w, x, z, yaw) => { const p = V(x, 0, z); if (G.moves?.walkTo) await Promise.race([G.moves.walkTo(w, p.x, p.z, yaw), G.wait(3.2)]); if (hypot(w.pos.x - p.x, w.pos.z - p.z) > .3) { const a = w.pos.x, b = w.pos.z, y = w.yaw, d = Math.atan2(sin(yaw - y), cos(yaw - y)); await run(.7, k => { k = ease(k); w.pos.x = a + (p.x - a) * k; w.pos.z = b + (p.z - b) * k; w.yaw = y + d * k; }); } if (G.me === w && G.view.first > .5) await turn(yaw, 0, .35); };
    const turn = (yaw, pitch = 0, secs = .5) => { const y = G.c.yaw, p = G.c.pitch, d = Math.atan2(sin(yaw - y), cos(yaw - y)); return run(secs, k => { k = ease(k); G.c.yaw = y + d * k; G.c.pitch = p + (pitch - p) * k; }); };
    const act = (w, name, o) => { try { G.moves?.act?.(w, name, o)?.catch?.(() => {}); } catch { /* the pose is only a bonus */ } };
    const together = async f => { const o = G.other; o.stay = true; try { await f(G.me, o); } finally { o.stay = false; } };

    // ---- the silk is a pendulum: pushed by hands, by people brushing past, and by whoever sits in it
    const S = { a: 0, v: 0, tw: 0, tv: 0 }, L = 1.9;
    const sway = dt => { S.v += (-9.8 / L * sin(S.a) - .28 * S.v) * dt; S.a += S.v * dt; S.tv += (-5 * S.tw - .5 * S.tv) * dt; S.tw += S.tv * dt; if (silk) silk.rotation.set(0, S.tw, S.a + .004 * sin(G.time * .7)); };
    // you sit facing the mirror and the dancer; whoever pushes stands behind
    G.interact.add({ id: 'aerial', object: silk, at: V(SILK.x, 1.15, SILK.z), r: 1.9, label: 'Swing in the silk', use: () => together(async (me, o) => {
      const c = await G.ui.choose([{ text: 'Sit and swing' }, { text: `Push ${o.name}` }, { text: 'Hang quietly, wrapped up' }]); if (c < 0) return; const w = c === 1 ? o : me, q = c === 1 ? me : o, seat = V(SILK.x - .02, F + .56, SILK.z); SILK.off = true;
      try {
        go(q, SILK.x + 1.0, SILK.z + .12, -PI / 2); await go(w, SILK.x - .42, SILK.z, -PI / 2); snd('cloth', seat); S.tv += .3;
        await Promise.race([Promise.resolve(G.moves?.sit?.(w, { x: seat.x, y: seat.y, z: seat.z, yaw: -PI / 2, style: c === 2 ? 'lounge' : 'chair' })), G.wait(1.8)]); if (c < 2) act(w, 'swing', { secs: 5 });
        const drop0 = w.eyeDrop ?? 0, own = !G.moves?.sit, x0 = w.pos.x; if (own) await run(.5, k => { k = ease(k); w.pos.x = x0 + (seat.x - x0) * k; w.eyeDrop = drop0 - .42 * k; }); const px = own ? seat.x : w.pos.x, amp = (c === 2 ? .10 : 1) * calm; let pushed = -1; snd('swing', seat);
        if (c === 1) act(q, 'reach', { target: seat, secs: 1 }); S.v -= .62 * amp;
        const line = [['Higher. No, higher.', w], ['Weee. All right, once more.', w], ['It is like being held by a cloud that does pilates.', w]][c]; say(...line);
        await run(5.2, (k, t) => { const e = ease(t / .5) * ease((5.2 - t) / .8); if (S.v < -.05 && S.a > 0 && abs(S.a) < .1 && t < 3.6 && t - pushed > 1.2) { pushed = t; S.v -= .42 * amp; snd('swing', seat, .7); if (c === 1) act(q, 'reach', { target: seat, secs: .8 }); }
          const dx = sin(S.a) * 2.09 * e, dy = (1 - cos(S.a)) * 2.09 * e; w.pos.x = w.man.position.x = px + dx; w.man.position.y += dy; }); S.v *= .4;
        if (own) run(.5, k => { w.eyeDrop = drop0 - .42 * (1 - ease(k)); }); await Promise.race([Promise.resolve(G.moves?.stand?.(w)), G.wait(1.2)]); await go(w, SILK.x - .62, SILK.z, -PI / 2); did('silk', ['sit', 'push', 'rest'][c]);
      } finally { SILK.off = false; } }) });

    // ---- the trampoline: the bed gives, the bouncer flies
    G.interact.add({ id: 'trampoline', object: bed, at: V(TRAMP.x, F + .34, TRAMP.z + .1), r: 1.9, label: 'Bounce', use: () => together(async (me, o) => {
      const c = await G.ui.choose([{ text: 'Bounce it out' }, { text: `Make ${o.name} bounce` }]); if (c < 0) return; const w = c ? o : me, q = c ? me : o, at = V(TRAMP.x, F + .25, TRAMP.z); TRAMP.off = true;
      try {
        go(q, TRAMP.x + .75, TRAMP.z + .85, PI * 1.2); await go(w, TRAMP.x, TRAMP.z + .72, PI); const s = V(TRAMP.x, 0, TRAMP.z + .72), e = V(TRAMP.x, 0, TRAMP.z + .04); let y = 0;
        const hold = dt => { w.man.position.y += y; w.pos.x = s.x + (e.x - s.x) * step; w.pos.z = s.z + (e.z - s.z) * step; }; let step = 0; jobs.add(hold);
        try {
          await run(.6, k => { step = ease(k); y = .245 * ease(k * 1.3) + .06 * sin(PI * k); }); act(w, 'bounce', { secs: 5 }); say(c ? 'My knees would like it noted that I am having fun.' : 'Whatever it is, it shakes loose after ten.', w); let n = -1; const T = .78;
          await run(T * 6, (k, t) => { const i = Math.floor(t / T), u = t / T - i, h = [.10, .20, .28, .30, .24, .12][min(5, i)] * calm, con = .30, d = u < con ? sin(PI * u / con) : 0, fly = u < con ? 0 : (u - con) / (1 - con); if (i !== n) { n = i; snd('bounce', at, .5 + h); } y = .245 - .085 * d * (h / .3 + .3) + 4 * h * fly * (1 - fly); if (bed) bed.scale.y = 1 + 7 * d * (h / .3 + .3); });
          if (bed) bed.scale.y = 1; await run(.6, k => { step = 1 - ease(k); y = .245 * (1 - ease(k * 1.2)) + .05 * sin(PI * k); });
        } finally { jobs.delete(hold); if (bed) bed.scale.y = 1; }
        did('trampoline', c ? 'other' : 'me');
      } finally { TRAMP.off = false; } }) });

    // ---- the marbled mat
    G.interact.add({ id: 'mat', at: V(-1.36, F + .06, -2.93), r: 1.9, label: 'Stretch on the mat', use: () => together(async (me, o) => {
      const c = await G.ui.choose([{ text: 'Reach for the beams' }, { text: 'Just breathe, side by side' }]); if (c < 0) return; await Promise.all([go(me, -1.20, -2.62, -PI / 2), go(o, -1.38, -3.30, -PI / 2)]);
      if (c) { act(me, 'pray', { secs: 5 }); act(o, 'pray', { secs: 5 }); snd('bowl', V(-.6, 1.2, -4.4), .5); say('In for four. Let the shoulders fall. Out for six.', o); const p0 = G.c.pitch; await run(5, (k, t) => { me.eyeDrop = -.03 * (1 - cos(t * 2 * PI / 5)) / 2; G.c.pitch = p0 * (1 - k); }); me.eyeDrop = 0; }
      else { act(me, 'stretch', { secs: 5 }); act(o, 'stretch', { secs: 5 }); snd('cloth', V(-1.4, .5, -2.9), .6); say('Something just clicked. A good click.', o); if (G.view.first > .5) { await turn(G.c.yaw, -.55, 1.6); await G.wait(1.4); await turn(G.c.yaw, .5, 1.3); await G.wait(.3); await turn(G.c.yaw, 0, .5); } else await G.wait(5); }
      did('mat', c ? 'breathe' : 'stretch'); }) });

    // ---- books by colour. The shelf is a rainbow, so you choose a mood, not a title
    const READ = [['Anger stands guard at a door. Ask it kindly what is behind.', 0x7a0d14], ['Sadness is water. It only wants somewhere to go.', 0x1d4a8a], ['The last pages are empty. Tonight we write what we want.', 0xd9d5cb]], up = new THREE.Vector3(), fw = new THREE.Vector3(), hv = new THREE.Vector3(); if (open) { open.visible = false; open.traverse(m => { if (m.isMesh) m.castShadow = false; }); }
    const covers = []; open?.traverse(m => { if (m.isMesh && !m.material.map) { m.material = m.material.clone(); m.material.vertexColors = false; covers.push(m.material); } }); const home = books.map(b => b?.position.clone());
    G.interact.add({ id: 'books', object: books[0] ?? undefined, at: V(-4.2, 1.60, -4.62), r: 2.1, label: 'Pull out a book', use: () => together(async (me, o) => {
      const c = await G.ui.choose([{ text: 'A red one' }, { text: 'A blue one' }, { text: 'A white one' }], 'Which colour are you today?'); if (c < 0) return; const b = books[c]; await go(me, -4.12, -3.72, PI); go(o, -3.35, -3.55, PI * 1.15); if (b && G.view.first > .5) { hv.copy(home[c]).add(G.house.group.position).setY(G.house.FLOOR + home[c].y + .12); const d = hv.sub(G.cam.position); await turn(Math.atan2(d.x, d.z), -Math.atan2(d.y, hypot(d.x, d.z)), .45); }
      act(me, 'reach', { target: b ? b.getWorldPosition(new THREE.Vector3()) : V(-4.2, 1.6, -4.7), secs: 1 }); snd('cloth', V(-4.2, 1.6, -4.7), .4); if (b) await run(.7, k => { b.position.z = home[c].z + .17 * ease(k); b.rotation.x = .25 * ease(k * 1.4 - .4); }); if (b) b.visible = false; act(me, 'read', { secs: 4.5 }); act(o, 'look', { target: V(-4.12, 1.3, -3.9), secs: 4 }); snd('page', V(-4.1, 1.4, -4));
      if (open) { for (const m of covers) m.color.setHex(READ[c][1]); open.visible = true; } turn(PI, .42, .6); say(READ[c][0], o);
      const show = 4.6; await run(show, (k, t) => { if (!open) return; const e = ease(t / .6) * ease((show - t) / .5); if (G.view.first > .5) { G.cam.getWorldDirection(fw); const y = Math.atan2(fw.x, fw.z); hv.set(sin(y), 0, cos(y)); up.copy(G.cam.position).addScaledVector(hv, .40).setY(G.cam.position.y - .25 - .35 * (1 - e)); open.rotation.set(.75, y + PI, 0, 'YXZ'); } else { const y = me.yaw; up.set(me.pos.x + sin(y) * .32, me.man.position.y + 1.12 - .2 * (1 - e), me.pos.z + cos(y) * .32); open.rotation.set(.7, y + PI, 0, 'YXZ'); } open.position.copy(up).sub(G.house.group.position); });
      if (open) open.visible = false; if (b) { b.visible = true; run(.6, k => { b.position.z = home[c].z + .17 * (1 - ease(k)); b.rotation.x = .25 * (1 - ease(k * 1.4)); }); } await turn(G.c.yaw, 0, .4); did('books', ['red', 'blue', 'white'][c]); }) });

    // ---- the big pink lamp
    const light = new THREE.PointLight(0xffb070, 0, 4.8, 1.6); light.position.set(-.55, 1.78, -4.45); light.visible = false; part.root.add(light); const glow = [shade, bulb].filter(Boolean).map((o, i) => { o.traverse(m => { if (m.isMesh) { m.material = m.material.clone(); m.material.emissive.set(i ? 0xffc890 : 0xffb878); m.material.emissiveIntensity = 0; m.castShadow = !i; } }); return o; }); let lit = false, lk = 0;
    G.interact.add({ id: 'pink_lamp', object: shade, at: V(-.55, 1.62, -4.45), r: 2.1, label: () => lit ? 'Lamp off' : 'Lamp on', async use() { lit = !lit; snd('switch', light.getWorldPosition(new THREE.Vector3())); act(G.me, 'reach', { target: V(-.55, 1.6, -4.45), secs: .8 }); say(lit ? 'There she is. Our own small moon.' : 'Sleep well, moon.', G.other); did('lamp', lit ? 'on' : 'off'); await G.wait(.4); } });

    // ---- the red dancer on the wall
    let dance = 0; const dy0 = dancer?.position.y ?? 0; const dmat = []; dancer?.traverse(m => { if (m.isMesh) { m.material = m.material.clone(); m.material.emissive.set(0xff1a20); m.material.emissiveIntensity = 0; dmat.push(m.material); } });
    G.interact.add({ id: 'dancer', object: dancer, r: 2.6, label: 'The red dancer', use: () => together(async (me, o) => {
      const c = await G.ui.choose([{ text: 'Dance with her' }, { text: 'Ask what she knows' }]); if (c < 0) return; dance = 5.2; snd('chime', V(-4.8, 2.2, -2.45)); if (c) { await turn(Math.atan2(-4.9 - me.pos.x + G.house.HOME.x, -2.45 - me.pos.z + G.house.HOME.z), -.2, .6); await say('Low knees, wide arms, nothing hidden. That is all she knows.', o); }
      else { await Promise.all([go(me, -3.3, -2.85, -PI / 2 + .25), go(o, -3.3, -1.9, -PI / 2 - .3)]); await turn(-PI / 2 + .25, -.10, .4); act(me, 'dance', { secs: 4.5 }); act(o, 'dance', { secs: 4.5 }); say('Hips, my love. She is judging your hips.', o === G.her ? o : G.her); const y = G.c.yaw; await run(4.2, (k, t) => { if (G.view.first > .5) G.c.yaw = y + .10 * calm * sin(t * 3.0) * sin(PI * k); }); }
      did('dancer', c ? 'ask' : 'dance'); }) });

    return { off, update(dt) {
      for (const w of G.pair) { const d = hypot(w.pos.x - G.house.HOME.x - SILK.x, w.pos.z - G.house.HOME.z - SILK.z); if (d < .55 && w.speed > .15 && !SILK.off) { S.v += sin(w.yaw) * w.speed * dt * .9; S.tv += cos(w.yaw) * dt * .8; } }
      sway(min(dt, .05)); if (abs(lk - lit) > .002) { lk += (lit - lk) * (1 - exp(-7 * dt)); if (abs(lk - lit) < .003) lk = +lit; light.visible = lk > .01; light.intensity = 3.2 * lk; glow.forEach((o, i) => o.traverse(m => { if (m.isMesh) m.material.emissiveIntensity = (i ? 5 : 1.5) * lk; })); }
      if (dance > 0 && dancer) { dance -= dt; const e = max(0, min(1, dance, (5.2 - dance) * 2)); dancer.rotation.set(.10 * sin(G.time * 6) * e, 0, 0); dancer.position.y = dy0 + .012 * abs(sin(G.time * 6)) * e; for (const m of dmat) m.emissiveIntensity = .55 * e * (.7 + .3 * sin(G.time * 9)); }
    } };
  } };
