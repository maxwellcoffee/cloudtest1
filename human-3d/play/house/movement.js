// The movement room: swing in the silk, bounce, stretch, read by colour, light the pink lamp, dance with the red dancer.
import { contact } from './contact.js';
const { sin, cos, PI, min, max, abs, exp, hypot, atan2, sign } = Math, ease = t => (t = min(1, max(0, t))) * t * (3 - 2 * t), wrap = a => atan2(sin(a), cos(a));
const SILK = { x: -2.6, z: -2.325, r: .20, h: 1.6 }, TRAMP = { x: -2.55, z: -4.02, r: .50, h: .4 };
export default {
  colliders: [
    { x: -4.23, z: -4.61, w: 1.35, d: .66, h: 2.2 },            // desk and bookcase
    TRAMP, { x: -2.55, z: -4.42, w: .84, d: .12, h: 1.3 },      // trampoline, its handle
    SILK, { x: -.512, z: -4.482, w: .88, d: .42, ry: -PI / 4, h: 1.05 }, { x: -1.36, z: -4.70, r: .14, h: .75 },   // silk, red locker, turquoise pedestal
    { x: -4.70, z: -3.42, r: .15, h: .4 }, { x: -4.88, z: -2.45, w: .12, d: .62, h: 1.8 }, { x: -4.62, z: .22, r: .24, h: .3 }   // rope pail, mirror, cushion
  ],
  setup(G, part) {
    contact(G, part); const { THREE } = G, V = (x, y, z) => G.house.at(x, y, z), n = k => part.node(k), F = .16, V3 = () => new THREE.Vector3(), say = (t, w) => G.ui.say(t, w ? { who: w.name } : {}), snd = (name, p, gain = 1) => G.audio?.play?.(name, { at: p, gain }), did = (k, c = null) => G.emit('did', 'movement:' + k, c);
    const silk = n('silk'), bed = n('tramp_bed'), dancer = n('dancer'), shade = n('lamp_shade'), bulb = n('lamp_bulb'), open = n('open_book'), books = ['book_red', 'book_blue', 'book_white'].map(n), jobs = new Set(), calm = G.still ? .3 : 1;
    const other = () => G.me === G.him ? G.her : G.him, stick = () => hypot(G.raw?.x ?? 0, G.raw?.y ?? 0) > .35, sits = w => !!G.moves?.seated?.(w);
    // small helpers in game time; every one of them ends
    const run = (secs, f) => new Promise(done => { let t = 0; const j = dt => { t += dt; f(min(1, t / secs), t, dt); if (t >= secs) { jobs.delete(j); done(); } }; jobs.add(j); });
    const till = (secs, ok) => new Promise(done => { let t = 0; const j = dt => { if ((t += dt) >= secs || ok(t)) { jobs.delete(j); done(); } }; jobs.add(j); });
    const turn = (yaw, pitch = 0, secs = .5) => { const y = G.c.yaw, p = G.c.pitch, d = wrap(yaw - y); return run(secs, k => { k = ease(k); G.c.yaw = y + d * k; G.c.pitch = p + (pitch - p) * k; }); };
    const go = async (w, x, z, yaw, secs = 2.2, pitch = 0) => {   // walks there, turns the eyes along, and is content once it stands about right
      const p = V(x, 0, z), look = G.me === w && G.view.first > .5 ? turn(yaw, pitch, .7) : null; let there = false; if (G.moves?.walkTo) { G.moves.walkTo(w, p.x, p.z, yaw).then(() => there = true); await till(secs, () => there || hypot(w.pos.x - p.x, w.pos.z - p.z) < .11 && abs(wrap(w.yaw - yaw)) < .2); }
      if (hypot(w.pos.x - p.x, w.pos.z - p.z) > .3) { const a = w.pos.x, b = w.pos.z, y = w.yaw, d = wrap(yaw - y); await run(.6, k => { k = ease(k); w.pos.x = a + (p.x - a) * k; w.pos.z = b + (p.z - b) * k; w.yaw = y + d * k; }); } await look; };
    const act = (w, name, o) => { try { G.moves?.act?.(w, name, o)?.catch?.(() => {}); } catch { /* the pose is only a bonus */ } };
    const together = async f => { const o = other(); o.stay = true; try { await f(G.me, o); } finally { o.stay = false; } };
    const wrist = (w, s, out) => { const b = w.b?.['wrist' + s]; if (!b) return out.set(w.pos.x, w.pos.y + 1, w.pos.z); b.updateWorldMatrix(true, false); return out.setFromMatrixPosition(b.matrixWorld); };

    // ---- the silk is a pendulum: pushed by hands, by people brushing past, and by whoever sits in it. With somebody in it the cloth spreads into a seat (_OPEN, made in house/movement.py)
    const S = { a: 0, v: 0, tw: 0, tv: 0, o: 0 }, W = 2.271, sling = [];
    silk?.traverse(m => { const q = m.geometry?.attributes._open; if (!q) return; const g = m.geometry, p = g.attributes.position, d = new Float32Array(p.count * 3), a = new THREE.BufferGeometry(), b = new THREE.BufferGeometry(), A = new Float32Array(p.count * 3), B = A.slice();
      for (let i = 0; i < p.count; i++) for (let c = 0; c < 3; c++) { const k = i * 3 + c; d[k] = q.getComponent(i, c); A[k] = p.getComponent(i, c); B[k] = A[k] + d[k]; } for (const [h, P] of [[a, A], [b, B]]) { h.setIndex(g.index); h.setAttribute('position', new THREE.BufferAttribute(P, 3)); h.computeVertexNormals(); }
      const u = a.attributes.normal.array, e = b.attributes.normal.array, N = e.map((v, i) => v - u[i]); g.deleteAttribute('_open'); g.morphAttributes.position = [new THREE.BufferAttribute(d, 3)]; g.morphAttributes.normal = [new THREE.BufferAttribute(N, 3)]; g.morphTargetsRelative = true; g.boundingSphere = g.boundingBox = null; m.updateMorphTargets(); m.morphTargetInfluences[0] = 0; sling.push(m); });
    // the ride: who sits, who stands by; it lasts until they get up
    let ride = null; const spot = V(SILK.x, 1.15, SILK.z), back = { x: 0, y: 0, z: 0 }, amp = () => hypot(S.a, S.v / W);
    const finish = () => { if (!ride) return; const { w, by } = ride; if (by) by.stay = false; if (ride.kick) act(w, 'look', { secs: .3 }); ride = null; SILK.off = false; SILK.r = .20; S.v *= .6; };
    const getOut = () => { if (!ride || ride.out) return; ride.out = true; if (ride.kick) { ride.kick = false; act(ride.w, 'look', { secs: .3 }); } G.moves?.stand?.(ride.w); };
    const swing = dt => {
      let f = 0; if (ride) { const { w } = ride; ride.t += dt;
        if (ride.push) { const p = ride.push; p.t += dt; back.x = max(w.pos.x + .14, p.x); back.z = w.pos.z; back.y = w.pos.y + 1.12;      // the hand waits for the back to come, and pushes only while it touches
          if (!p.on && (p.rest ? p.t > .1 : S.v > .02 && S.a > -.03) || p.t > 3.2 && !p.on) { p.on = true; p.t = 0; back.x = max(back.x, p.q.pos.x - .5); act(p.q, 'reach', { target: back, secs: p.rest ? 1.5 : 1.75 }); }
          if (p.on && !p.go && (p.rest ? p.t > .5 : S.v <= 0 && S.a > 0 || p.t > 1.6)) { p.go = true; p.t = 0; snd('swing', V(SILK.x, 1, SILK.z), .8); } if (p.go) { if (amp() < p.A) f = -1.25; if (p.t > .42) { ride.push = null; p.done(); } } }
        if (ride.back > 0) { ride.back -= dt; f = ride.A * W / .4; } else if (ride.self && !ride.out && amp() < ride.A && abs(S.v) > .02) f = sign(S.v) * .16; if (ride.high > 0 && (ride.high -= dt) <= 0) ride.A = ride.low;
        if (ride.sat) { if (!sits(w)) finish(); else if (!ride.out && (G.mode !== 'walk' || w === G.me && stick() && !G.interact.busy && !G.ui.choosing || w !== G.me && !G.interact.busy && (ride.t > 18 || hypot(w.pos.x - G.me.pos.x, w.pos.z - G.me.pos.z) > 2.3))) getOut(); } else if (ride.t > 9) finish(); }
      const drag = ride?.out ? 2.6 : ride ? .12 : .28; S.v += (-W * W * sin(S.a) - drag * S.v + f) * dt; S.a += S.v * dt; S.tv += (-5 * S.tw - (ride ? 3 : .5) * S.tv) * dt; S.tw += S.tv * dt; if (silk) silk.rotation.set(0, S.tw, S.a + (ride ? 0 : .004 * sin(G.time * .7)));
      const o = ride?.sit && !ride.out ? 1 : 0; if (abs(o - S.o) > .001) { S.o += (o - S.o) * (1 - exp(-(o ? 4.5 : 3) * dt)); for (const m of sling) m.morphTargetInfluences[0] = S.o; }
      if (ride?.sat) { const { w } = ride; ride.e = max(0, min(1, ride.e + (ride.out ? -dt * 1.6 : dt * 4))); const e = ease(ride.e), dx = sin(S.a) * 2.03 * e, dy = (1 - cos(S.a)) * 2.03 * e; w.pos.x += dx; w.man.position.x += dx; w.man.position.y += dy; }
      const mine = ride?.w === G.me; spot.copy(V(SILK.x, mine ? 1.36 : ride ? 1.40 : 1.15, SILK.z)); if (mine) spot.x = G.me.pos.x - 1.1; item.first = mine ? .1 : 0; };
    G.addUpdate(dt => { for (const j of [...jobs]) j(dt); if (ride || part.root.visible) swing(min(dt, .05)); });      // after the walkers have moved, before the camera looks
    const push = q => new Promise(done => { ride.t = 0; ride.push = { q, t: 0, on: false, go: false, rest: amp() < .04, A: .16 * calm + .02, x: V(-2.46, 0, 0).x, done }; });
    // you sit facing the mirror and the dancer; whoever pushes stands behind
    const item = G.interact.add({ id: 'aerial', object: silk, at: spot, r: 1.9, label: () => !ride ? 'Swing in the silk' : ride.w === G.me ? 'Swing higher' : `Push ${ride.w.name}`, use: async () => {
      if (ride?.sat && !ride.out) { if (ride.w === G.me) { ride.A = .27 * calm; ride.high = 9; ride.self = true; snd('swing', spot, .7); say('Higher. Until the beams say please.', G.me); return G.wait(.5); }
        await go(G.me, SILK.x + .93, SILK.z + .10, -PI / 2, 2.2, .10); if (ride) { await push(G.me); say('Again? Again.', ride?.w); } return; }
      if (ride || !G.moves?.sit) { S.v -= .3; S.tv += .3; return snd('cloth', spot); }
      const me = G.me, o = other(), c = await G.ui.choose([{ text: 'Sit and swing' }, { text: `Push ${o.name}` }, { text: 'Hang quietly, wrapped up' }]); if (c < 0) return; const w = c === 1 ? o : me, q = c === 1 ? me : o, seat = V(SILK.x - .02, F + .605, SILK.z), A = (c === 2 ? .045 : .19) * calm;
      const r = ride = { w, by: c === 1 ? null : o, t: 0, e: 0, A, low: A, self: c !== 1 }; SILK.off = true; if (c !== 1) o.stay = true;
      const at = go(q, SILK.x + (c === 1 ? .93 : 1.15), SILK.z + (c === 1 ? .10 : .25), -PI / 2, 2.4, .10); await go(w, SILK.x - .44, SILK.z, -PI / 2, 2.0); if (ride !== r) return; snd('cloth', seat); S.tv += .2; S.v *= .3; r.sit = true;
      await Promise.race([Promise.resolve(G.moves.sit(w, { x: seat.x, y: seat.y, z: seat.z, yaw: -PI / 2, style: c === 2 ? 'lounge' : 'chair' })), G.wait(2.2)]); if (ride !== r) return; if (!sits(w)) return finish(); r.sat = true; r.t = 0; SILK.off = false; SILK.r = .32;      // from here on others walk around whoever sits in it
     
      say(...[['Higher. No, higher.', w], ['Weee. All right, once more.', w], ['It is like being held by a cloud that does pilates.', w]][c]);
      if (c === 1) { await at; if (ride !== r) return; r.kick = true; act(w, 'swing', { secs: 60 }); await push(me); } else { r.back = .4; snd('swing', seat); await G.wait(c ? .5 : .62); if (ride === r && !c && !r.out) { r.kick = true; act(w, 'swing', { secs: 600 }); } await G.wait(.4); }      // a push off with the feet, then the legs join in
      did('silk', ['sit', 'push', 'rest'][c]); } });

    // ---- the trampoline: the bed gives, the bouncer flies
    G.interact.add({ id: 'trampoline', object: bed, at: V(TRAMP.x, F + .34, TRAMP.z + .1), r: 1.9, label: 'Bounce', use: () => together(async (me, o) => {
      const c = await G.ui.choose([{ text: 'Bounce it out' }, { text: `Make ${o.name} bounce` }]); if (c < 0) return; const w = c ? o : me, q = c ? me : o, at = V(TRAMP.x, F + .25, TRAMP.z); TRAMP.off = true;
      try {
        go(q, TRAMP.x + .85, TRAMP.z + .95, PI * 1.22, 2.4, .08); await go(w, TRAMP.x, TRAMP.z + .74, PI, 2); G.moves?.stand?.(w); const s = w.pos.clone(), e = V(TRAMP.x, 0, TRAMP.z + .04); let y = 0;
        const hold = () => { w.man.position.y += y; w.pos.x = s.x + (e.x - s.x) * step; w.pos.z = s.z + (e.z - s.z) * step; }; let step = 0; jobs.add(hold);
        try {
          await run(.5, k => { step = ease(k); y = .245 * ease(k * 1.3) + .06 * sin(PI * k); }); act(w, 'bounce', { secs: 3.4 }); say(c ? 'My knees would like it noted that I am having fun.' : 'Whatever it is, it shakes loose after four.', w); const T = .76, con = .30;
          for (let i = 0; i < 4; i++) { const h = [.13, .26, .30, .16][i] * calm; snd('bounce', at, .5 + h); await run(T, u => { const d = u < con ? sin(PI * u / con) : 0, fly = u < con ? 0 : (u - con) / (1 - con); y = .245 - .085 * d * (h / .3 + .3) + 4 * h * fly * (1 - fly); if (bed) bed.scale.y = 1 + 7 * d * (h / .3 + .3); }); if (stick()) break; }
          if (bed) bed.scale.y = 1; act(w, 'look', { secs: .3 }); await run(.5, k => { step = 1 - ease(k); y = .245 * (1 - ease(k * 1.2)) + .05 * sin(PI * k); });
        } finally { jobs.delete(hold); if (bed) bed.scale.y = 1; }
        did('trampoline', c ? 'other' : 'me');
      } finally { TRAMP.off = false; } }) });

    // ---- the marbled mat, side by side along its length, facing the window and the yantra
    let pair = null; G.interact.add({ id: 'mat', object: n('movement_yogamat') ?? undefined, at: V(-1.36, F + .45, -2.93), r: 2.3, label: 'Stretch on the mat', when: () => !pair, use: () => together(async (me, o) => {
      const c = await G.ui.choose([{ text: 'Reach for the beams' }, { text: 'Just breathe, side by side' }]); if (c < 0) return; const lx = me.pos.x - G.house.HOME.x + 1.36, sg = abs(lx) > .15 ? sign(lx) : 1, on = k => [-1.36 + .438 * k, -2.93 + .101 * k + (c ? .10 : 0)], [a, b] = [on(sg), on(-sg)], north = p => atan2(-2.0 - p[0], -4.9 - p[1]);
      const his = go(o, ...b, north(b), 2.3); await go(me, ...a, north(a), 2.0);
      if (c && G.moves?.sit) { const sit = (w, p) => { const s = V(p[0], F + .008, p[1]); return Promise.race([Promise.resolve(G.moves.sit(w, { x: s.x, y: s.y, z: s.z, yaw: north(p), style: 'floor' })), G.wait(2.6)]); }; const hers = his.then(() => sit(o, b)); await sit(me, a); snd('bowl', V(-.6, 1.2, -4.4), .5); say('In for four. Let the shoulders fall. Out for six.', o); await Promise.all([hers, till(2.0, stick)]); did('mat', 'breathe'); if (sits(me)) pair = [me, o]; else if (sits(o)) G.moves.stand(o); return; }      // they stay until you walk on
      await his; act(me, 'stretch', { secs: 3.6 }); act(o, 'stretch', { secs: 3.6 }); snd('cloth', V(-1.4, .5, -2.9), .6); say('Something just clicked. A good click.', o); if (G.view.first > .5) { await turn(G.c.yaw, -.55, 1.2); await G.wait(.7); await turn(G.c.yaw, .5, .9); await turn(G.c.yaw, 0, .7); } else await G.wait(3.6);
      did('mat', 'stretch'); }) });

    // ---- books by colour. The shelf is a rainbow, so you choose a mood, not a title
    const READ = [['Anger stands guard at a door. Ask it kindly what is behind.', 0x7a0d14], ['Sadness is water. It only wants somewhere to go.', 0x1d4a8a], ['The last pages are empty. Tonight we write what we want.', 0xd9d5cb]], hand = V3(), hb = V3(), bq = new THREE.Quaternion(), hq = new THREE.Quaternion(), eu = new THREE.Euler(0, 0, 0, 'YXZ'), off = G.house.group.position; if (open) { open.visible = false; open.traverse(m => { if (m.isMesh) m.castShadow = false; }); }
    const covers = []; open?.traverse(m => { if (m.isMesh && !m.material.map) { m.material = m.material.clone(); m.material.vertexColors = false; covers.push(m.material); } }); const home = books.map(b => b?.position.clone());
    const lap = me => { wrist(me, 'L', hand); const y = me.yaw, l = .172; hand.x += -cos(y) * l + sin(y) * .11; hand.z += sin(y) * l + cos(y) * .11; hand.y += .055; hand.sub(off); hq.setFromEuler(eu.set(.56, y + PI, 0)); };      // where the open book lies: over the left hand, which stays still while the right one turns the page
    G.interact.add({ id: 'books', object: books[0] ?? undefined, at: V(-4.2, 1.60, -4.62), r: 2.1, label: 'Pull out a book', use: () => together(async (me, o) => {
      const c = await G.ui.choose([{ text: 'A red one' }, { text: 'A blue one' }, { text: 'A white one' }], 'Which colour are you today?'); if (c < 0) return; const b = books[c]; go(o, -3.35, -3.55, PI * 1.15, 2.4); let pitch = 0; if (b) { const h = hypot(home[c].x + 4.12, home[c].z + 3.72); pitch = -atan2(home[c].y + .12 - F - me.eye, h); }
      await go(me, -4.12, -3.74, PI + (b ? atan2(-4.12 - home[c].x, -3.74 - home[c].z) * .8 : 0), 2.0, max(-.5, min(.5, pitch))); act(me, 'reach', { target: b ? b.getWorldPosition(V3()).setY(off.y + home[c].y + .12) : V(-4.2, 1.6, -4.7), secs: 1.0 }); await G.wait(.38); snd('cloth', V(-4.2, 1.6, -4.7), .4);
      if (b) await run(.32, k => { b.position.z = home[c].z + .16 * ease(k); }); act(me, 'read', { secs: 4.1 }); act(o, 'look', { target: V(-4.12, 1.3, -3.9), secs: 3.6 }); const look = turn(me.yaw, .84, .6);
      if (b) { hb.copy(b.position); await run(.42, k => { k = ease(k); lap(me); b.position.lerpVectors(hb, hand, k); b.position.y += .06 * sin(PI * k); b.quaternion.slerpQuaternions(bq.identity(), hq, k); }); b.visible = false; } await look; snd('page', V(-4.1, 1.4, -4)); say(READ[c][0], o);
      if (open) { for (const m of covers) m.color.setHex(READ[c][1]); open.visible = true; const show = 3.0; await run(show, (k, t) => { lap(me); open.position.copy(hand); open.quaternion.copy(hq); open.scale.set(max(.06, ease(t / .35) * ease((show - t) / .3)), 1, 1); }); open.visible = false; }
      if (b) { b.quaternion.identity(); b.visible = true; run(.5, k => { b.position.copy(home[c]); b.position.z += .17 * (1 - ease(k)); }); } await turn(G.c.yaw, 0, .35); did('books', ['red', 'blue', 'white'][c]); }) });

    // ---- the big pink lamp: the shade is brightest around the bulb and falls off to its rims
    const light = new THREE.PointLight(0xffb478, 0, 4.4, 1.6); light.position.copy(bulb?.position ?? V3().set(-.473, 1.75, -4.45)); light.visible = false; part.root.add(light); let lit = false, lk = 0; const glow = [shade, bulb].filter(Boolean), px = new Uint8Array(32 * 4); for (let i = 0; i < 32; i++) { const v = i / 31, k = .30 + .70 * exp(-(((v - .36) / .30) ** 2)); px.set([255 * k ** .55, 255 * (.78 * k) ** .75, 255 * (.52 * k) ** .95, 255], i * 4); }
    const grad = new THREE.DataTexture(px, 1, 32); grad.colorSpace = THREE.SRGBColorSpace; grad.magFilter = grad.minFilter = THREE.LinearFilter; grad.needsUpdate = true;
    glow.forEach((o, i) => o.traverse(m => { if (!m.isMesh) return; m.material = m.material.clone(); m.material.emissive.set(i ? 0xffc890 : 0xffffff); m.material.emissiveIntensity = 0; m.castShadow = !i; if (i) return; const g = m.geometry, p = g.attributes.position; g.computeBoundingBox(); const lo = g.boundingBox.min.y, h = g.boundingBox.max.y - lo, uv = new Float32Array(p.count * 2); for (let k = 0; k < p.count; k++) { uv[k * 2] = .5; uv[k * 2 + 1] = (p.getY(k) - lo) / h; } g.setAttribute('uv', new THREE.BufferAttribute(uv, 2)); m.material.emissiveMap = grad; }));
    G.interact.add({ id: 'pink_lamp', object: shade, at: V(-.55, 1.62, -4.45), r: 2.1, label: () => lit ? 'Lamp off' : 'Lamp on', async use() {
      const me = G.me, o = other(), t = V(-.473, 1.64, -4.45), dx = me.pos.x - t.x, dz = me.pos.z - t.z, d = hypot(dx, dz) || 1; t.x += dx / d * .16; t.z += dz / d * .16; act(me, 'reach', { target: t, secs: 1.5 }); await till(1.7, s => s > .45 && ['L', 'R'].some(q => wrist(me, q, hand).distanceTo(t) < .17));      // the hand gets there first
      lit = !lit; snd('switch', t); say(lit ? 'There she is. Our own small moon.' : 'Sleep well, moon.', o); did('lamp', lit ? 'on' : 'off'); await G.wait(.4); } });

    // ---- the sheepskin: every strand is lit like the pile it stands in, whichever side of it you see
    const fur = n('movement_fur'); fur?.traverse(m => { if (!m.isMesh) return; m.castShadow = false; const t = m.material, old = t.onBeforeCompile; t.onBeforeCompile = (q, r) => { old.call(t, q, r); q.fragmentShader = q.fragmentShader.replace('#include <normal_fragment_begin>', THREE.ShaderChunk.normal_fragment_begin.replace(/normal \*= faceDirection;/g, '')); }; t.customProgramCacheKey = () => 'fur'; });

    // ---- the red dancer on the wall
    let dance = 0; const dy0 = dancer?.position.y ?? 0, dmat = []; dancer?.traverse(m => { if (m.isMesh) { m.material = m.material.clone(); m.material.emissive.set(0xc00810); m.material.emissiveIntensity = 0; dmat.push(m.material); } });
    G.interact.add({ id: 'dancer', object: dancer, r: 2.6, label: 'The red dancer', use: () => together(async (me, o) => {
      const c = await G.ui.choose([{ text: 'Dance with her' }, { text: 'Ask what she knows' }]); if (c < 0) return; snd('chime', V(-4.8, 2.2, -2.45));
      if (c) { dance = 4.5; await turn(atan2(-4.9 - me.pos.x + G.house.HOME.x, -2.45 - me.pos.z + G.house.HOME.z), -.2, .6); await Promise.race([say('Low knees, wide arms, no apologies. That is all she knows.', o), G.wait(4)]); }
      else { go(o, -3.52, -1.98, -PI / 2 - .12, 2.3); await go(me, -3.25, -2.66, -PI / 2, 2.0, .08); dance = 4; act(me, 'dance', { secs: 3.6 }); act(o, 'dance', { secs: 3.6 }); say('Hips, my love. She is judging your hips.', G.her); await till(3.5, t => t > .8 && stick()); }
      did('dancer', c ? 'ask' : 'dance'); }) });

    return { update(dt) {
      for (const w of G.pair) { const d = hypot(w.pos.x - G.house.HOME.x - SILK.x, w.pos.z - G.house.HOME.z - SILK.z); if (d < .55 && w.speed > .15 && !SILK.off) { S.v += sin(w.yaw) * w.speed * dt * .9; S.tv += cos(w.yaw) * dt * .8; } }
      if (pair && pair.some(w => !sits(w))) { for (const w of pair) if (sits(w)) G.moves.stand(w); pair = null; }      // when one gets up from the mat, so does the other
      if (abs(lk - lit) > .002) { lk += (lit - lk) * (1 - exp(-6 * dt)); if (abs(lk - lit) < .003) lk = +lit; light.visible = lk > .01; light.intensity = 1.15 * lk; glow.forEach((o, i) => o.traverse(m => { if (m.isMesh) m.material.emissiveIntensity = (i ? 3 : .75) * lk; })); }
      if (dance > 0 && dancer) { dance -= dt; const e = max(0, min(1, dance, (4 - dance) * 2)); dancer.rotation.set(.10 * sin(G.time * 6) * e, 0, 0); dancer.position.y = dy0 + .012 * abs(sin(G.time * 6)) * e; for (const m of dmat) m.emissiveIntensity = .07 * e * (.75 + .25 * sin(G.time * 5)); }
    } };
  } };
