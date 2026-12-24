// South half of the living room: the orange couch, the cards on the table, the harp, the recliner, the cabinet, the sheepskin.
const { sin, cos, PI, exp, min, max, abs } = Math, W = -PI / 2, soft = t => t * t * (3 - 2 * t);
export default {
  colliders: [
    { x: 6.07, z: -.80, w: .84, d: 3.66, h: .42 }, { x: 3.72, z: -.55, w: .48, d: 1.18, h: .37 }, { x: 5.30, z: .62, w: .54, d: .80, h: .36 }, { x: 5.22, z: -.46, w: .56, d: .80, h: .32 },
    { x: 5.30, z: -2.42, r: .17, h: .3 }, { x: 3.98, z: 2.42, r: .30, h: .9 }, { x: 6.18, z: 2.62, w: .52, d: .52, h: .5 }, { x: .98, z: 2.62, w: .74, d: .84, ry: 132 * PI / 180, h: 1.1 }, { x: .30, z: 2.02, w: .46, d: .82, h: .46 },
    { x: 3.12, z: 2.88, r: .20, h: 1.1 }, { x: 4.07, z: 3.22, w: .64, d: .16, h: .6 }, { x: 2.0, z: 3.2, w: .8, d: .24, h: .28 }, { x: 4.70, z: 3.20, w: .72, d: .20, h: .34 }, { x: .18, z: .13, w: .20, d: .28, h: 1.2 }, { x: .18, z: -.62, w: .18, d: .9, h: 2 }
  ],
  setup(G, part) {
    const N = n => part.node(n), T = G.THREE, H = G.house, at = H.at, live = new Set(), V = (x, y, z) => new T.Vector3(x, y, z), first = () => G.view.first > .5;
    const say = (who, text) => G.ui.say(text, who ? { who: who.name } : {}), did = (id, c) => G.emit('did', 'living:' + id, c ?? null), snd = (n, p, gain = 1) => G.audio?.play?.(n, { at: p, gain }), act = (w, n, o) => Promise.resolve(G.moves?.act?.(w, n, o)).catch(() => {});
    // runs f(0..1) over some seconds of game time
    const ease = (secs, f) => new Promise(done => { let t = 0; const u = dt => { t = min(1, t + dt / secs); f(soft(t)); if (t >= 1) { live.delete(u); done(); } }; live.add(u); });
    G.addUpdate(dt => { for (const u of [...live]) u(dt); });                                                  // always runs, so everything ends
    const until = (p, s) => Promise.race([Promise.resolve(p).catch(() => {}), G.wait(s)]);                       // nothing may take longer than this
    const wrap = a => Math.atan2(sin(a), cos(a)), view = (yaw, pitch = 0, secs = .6) => { const y = G.c.yaw, p = G.c.pitch, d = wrap(yaw - y); return ease(secs, k => { G.c.yaw = wrap(y + d * k); G.c.pitch = p + (pitch - p) * k; }); };
    const lookAt = (x, y, z, secs = .6) => { const q = at(x, y, z).sub(G.cam.position); return view(Math.atan2(q.x, q.z), -Math.atan2(q.y, Math.hypot(q.x, q.z)), secs); };   // pitch: down is positive
    const walk = async (w, x, z, yaw) => { const p = at(x, 0, z); if (G.moves?.walkTo) await until(G.moves.walkTo(w, p.x, p.z, yaw), 4); if (Math.hypot(w.pos.x - p.x, w.pos.z - p.z) > .3) { const a = w.pos.x, b = w.pos.z, y = w.yaw, d = wrap(yaw - y); await ease(.8, k => { w.pos.x = a + (p.x - a) * k; w.pos.z = b + (p.z - b) * k; w.yaw = y + d * k; }); } };
    const both = f => async () => { const o = G.other; o.stay = true; try { await f(); } finally { o.stay = false; } };                                    // the partner does not trail after you meanwhile
    const sit = (w, x, y, z, yaw, style) => { const p = at(x, y, z); return until(G.moves?.sit?.(w, { x: p.x, y: p.y, z: p.z, yaw, style }), 3); };
    const up = (...ws) => Promise.all(ws.map(w => until(G.moves?.stand?.(w), 2.5))), pick = a => a[Math.floor(Math.random() * a.length)];

    // the fur is lit like the hide below it, whichever way a tuft faces, and its edges are soft
    part.root.traverse(o => { const m = o.material; if (!m || m.userData.done) return; m.userData.done = 1; if (/^fur/.test(m.name)) { m.alphaTest = .32; m.alphaToCoverage = true; m.transparent = false; Object.assign(m, { blending: T.CustomBlending, blendSrc: T.OneFactor, blendDst: T.ZeroFactor, blendSrcAlpha: T.ZeroFactor, blendDstAlpha: T.OneFactor }); m.onBeforeCompile = s => { s.fragmentShader = s.fragmentShader.replace('#include <normal_fragment_begin>', T.ShaderChunk.normal_fragment_begin.replace(/float faceDirection = [^;]+;/, 'float faceDirection = 1.0;')); }; m.customProgramCacheKey = () => 'fur1'; } if (/^clear/.test(m.name)) { m.depthWrite = false; } });
    part.root.traverse(o => { if (o.isMesh && /clear/.test(o.material?.name)) o.castShadow = false; });

    // the woven panel hangs on the front door and swings with it
    const cloth = N('door_textile'); let tries = 0; const hang = () => { const d = H.parts.shell?.node('front_door'); if (!cloth || !d) return tries++ < 5; H.group.updateMatrixWorld(true); const r = d.rotation.y; d.rotation.y = d.userData.rest ?? 0; d.updateMatrixWorld(true); d.attach(cloth); d.rotation.y = r; return false; };
    if (hang()) { const off = G.on('part', () => { if (!hang()) off(); }); }

    // little lights that rise from the strings
    const n = 36, pos = new Float32Array(n * 3).fill(-99), life = new Float32Array(n), geo = new T.BufferGeometry(); geo.setAttribute('position', new T.BufferAttribute(pos, 3)); const cv = Object.assign(document.createElement('canvas'), { width: 32, height: 32 }), cx = cv.getContext('2d'), gr = cx.createRadialGradient(16, 16, 0, 16, 16, 16); gr.addColorStop(0, '#fff'); gr.addColorStop(.35, '#fffa'); gr.addColorStop(1, '#fff0'); cx.fillStyle = gr; cx.fillRect(0, 0, 32, 32);
    const motes = new T.Points(geo, new T.PointsMaterial({ map: new T.CanvasTexture(cv), color: 0xffd79a, size: .034, transparent: true, opacity: 0, depthWrite: false, blending: T.AdditiveBlending })); motes.frustumCulled = false; motes.visible = false; part.root.add(motes); let mk = 0, glow = 0;
    const spark = (x, y, z) => { life[mk] = 1; pos.set([x, y, z], mk * 3); mk = (mk + 1) % n; motes.visible = true; glow = 1; };

    // ---- the couch, together
    const C = { me: [5.93, .42, -1.42, W], him: [5.93, .42, -2.02, W] };
    G.interact.add({ id: 'couch', at: at(5.85, .72, -1.72), r: 1.9, label: 'Sit together', use: both(async () => {
      const a = G.me, b = G.other; try {
        await Promise.all([walk(a, 5.36, -1.42, W), walk(b, 5.30, -2.0, W)]); snd('cloth', at(5.9, .4, -1.7)); await Promise.all([sit(a, ...C.me, 'chair'), sit(b, ...C.him, 'chair')]); did('couch'); await view(W, .06);
        await say(b, pick(['Five minutes. Then we can be useful again.', 'Best seat in the desert.', 'You take the good cushion. I insist.']));
        for (let k = 0; k < 4; k++) { const i = await G.ui.choose(['Lean on them', 'Say one good thing', 'Get up']); if (i === 0) { snd('cloth', at(5.9, .5, -1.7), .6); await until(act(a, 'hug', { target: b, secs: 3 }), 4); await say(b, pick(['Mmm. Stay there.', 'I can hear your heart. It is not in a hurry.'])); did('couch', 'lean'); } else if (i === 1) { const L = pick([['You made tea before I asked. I noticed.', 'I was hoping you would.'], ['I like who I am when I am next to you.', 'Say that again, slower.'], ['You laughed in your sleep last night.', 'It must have been a good one.']]); await say(a, L[0]); await say(b, L[1]); did('couch', 'good'); } else break; }
      } finally { await up(a, b); } }) });

    // ---- the orange cushion
    const pil = N('pillow'), home = pil && { p: pil.position.clone(), q: pil.quaternion.clone() }; let puff = 0;
    async function toss(from, to, secs) { const a = from.clone(), b = to.clone(), s = pil.rotation.clone(); snd('cloth', pil.getWorldPosition(V())); await ease(secs, k => { pil.position.lerpVectors(a, b, k); pil.position.y += .75 * 4 * k * (1 - k) * .5; pil.rotation.set(s.x + k * 5.5, s.y + k * 2, s.z + k * 3); }); }
    const local = v => part.root.worldToLocal(v.clone());
    pil && G.interact.add({ id: 'pillow', object: pil, r: 1.8, label: 'Cushion', use: both(async () => {
      const a = G.me, b = G.other; b.stay = true; const i = await G.ui.choose([`Throw it at ${b.name}`, 'Fluff it up']); if (i === 1) { act(a, 'reach', { target: pil.getWorldPosition(V()), secs: 1.2 }); snd('cloth', pil.getWorldPosition(V())); await ease(.9, k => { puff = sin(k * PI * 3) * (1 - k); pil.scale.set(1 - .08 * puff, 1 + .35 * puff, 1 - .08 * puff); pil.position.y = home.p.y + .05 * abs(puff); }); pil.scale.set(1, 1, 1); pil.position.copy(home.p); did('pillow', 'fluff'); return say(b, 'Professional. Hotel quality.'); }
      const aim = () => { const d = b.pos.clone().sub(a.pos); return view(Math.atan2(d.x, d.z), .06, .4); }; const chest = w => { const o = w === a ? b : a, d = o.pos.clone().sub(w.pos).setY(0).normalize(); return local(w.pos.clone().addScaledVector(d, w === a ? .42 : .14).setY(H.FLOOR + (w === a ? .98 : 1.12))); }; try { aim(); act(a, 'reach', { target: b, secs: .9 }); await toss(home.p, chest(a).lerp(chest(b), .25), .45); await toss(pil.position, chest(b), .38); snd('bounce', b.pos.clone(), .5); G.moves?.flinch?.(b, V(b.pos.x - a.pos.x, 0, b.pos.z - a.pos.z)); const fl = chest(b); fl.y = .10; await toss(pil.position, fl, .4); snd('cloth', b.pos.clone()); await say(b, b === G.him ? 'Oh. It is on.' : 'Brave. Very brave.'); act(b, 'reach', { target: a, secs: .9 }); await toss(pil.position, chest(a), .5); snd('bounce', a.pos.clone(), .5); G.moves?.flinch?.(a, V(a.pos.x - b.pos.x, 0, a.pos.z - b.pos.z)); await say(a, 'Truce! Truce.'); did('pillow', 'throw'); } finally { const p = pil.position.clone(), q = pil.quaternion.clone(); await ease(.7, k => { pil.position.lerpVectors(p, home.p, k); pil.position.y += .5 * 4 * k * (1 - k) * .5; pil.quaternion.slerpQuaternions(q, home.q, k); }); snd('cloth', at(6, .5, .4)); } }) });

    // ---- a card from the deck
    const FACES = [['The Sun', 'You are allowed to take up room.', 'sun'], ['The Boat', 'You do not have to steer every wave.', 'boat'], ['The Moon', 'Rest is part of the work.', 'moon'], ['The Heart', 'Say the tender thing first.', 'heart'], ['The Flower', 'Grow slowly. Nobody is timing you.', 'flower']], faces = FACES.map((_, k) => N('face' + (k + 3))); faces.forEach(f => { if (f) { f.visible = false; f.scale.setScalar(1); } }); let last = -1, kept = null; const deck = V(3.70, .40, -.63), stand = V(3.80, .39, -.18), inv = new T.Quaternion(), eu = new T.Euler(), q = new T.Quaternion(), p = V(), f = V();
    const face = (c, k, from) => { G.cam.getWorldDirection(f); p.copy(G.cam.position).addScaledVector(f, first() ? .40 : 1.6); part.root.worldToLocal(p); p.y -= .02; c.position.lerpVectors(from, p, k); q.copy(G.cam.quaternion); inv.setFromEuler(eu.set(-PI / 2, 0, .3)); c.quaternion.slerpQuaternions(inv, q, k); };
    N('cardpick') && G.interact.add({ id: 'cards', object: N('cardpick'), r: 1.8, label: 'Draw a card', use: both(async () => {
      const b = G.other; lookAt(3.7, .45, -.6, .5); act(G.me, 'reach', { target: at(3.7, .4, -.63), secs: 1 }); for (let k = 0; k < 3; k++) {
        let i; do i = Math.floor(Math.random() * 5); while (i === last || (kept === i)); last = i; const c = faces[i]; if (!c) return; c.visible = true; snd('page', at(3.7, .4, -.63)); await ease(.9, t => face(c, t, deck)); let hold = true; const keep = () => { if (hold) face(c, 1, deck); else live.delete(keep); }; live.add(keep);
        await say(null, FACES[i][0] + '. ' + FACES[i][1]); did('cards', FACES[i][2]); const w = await G.ui.choose(['Keep it on the table', `Give it to ${b.name}`, 'Draw another'], 'Whose card is this?'); hold = false; live.delete(keep); const from = c.position.clone(), q0 = c.quaternion.clone();
        if (w === 0 || w < 0) { if (kept !== null && kept !== i && faces[kept]) faces[kept].visible = false; kept = i; const q1 = new T.Quaternion().setFromEuler(new T.Euler(-.28, -PI / 2 - .25, 0, 'YXZ')); await ease(.8, t => { c.position.lerpVectors(from, stand, t); c.quaternion.slerpQuaternions(q0, q1, t); }); did('cards', 'keep'); return say(b, 'Good. It can watch the tea.'); }
        if (w === 1) { const h = part.root.worldToLocal(b.pos.clone().setY(H.FLOOR + 1.15)); act(b, 'reach', { target: c.getWorldPosition(V()), secs: 1.2 }); await ease(.9, t => { c.position.lerpVectors(from, h, t); c.scale.setScalar(1 - .5 * t); }); c.visible = false; c.scale.setScalar(1); did('cards', 'give'); return say(b, pick(['For me? I will keep it in my pocket today.', 'You always pull the right one.'])); }
        await ease(.5, t => { c.position.lerpVectors(from, deck, t); }); c.visible = false; }
      return say(b, 'The deck says: enough questions, have a biscuit.'); }) });

    // ---- the lap harp
    const st = N('harp_strings'); let ring = 0, bright = 0;
    const pluck = () => { ring = 1; const x = 4.98 - Math.random() * .55; spark(x, .12 + Math.random() * .1, 3.18); };
    N('harp') && G.interact.add({ id: 'lapharp', object: N('harp'), r: 2.0, label: 'Play the harp', use: both(async () => {
      const a = G.me, b = G.other, i = await G.ui.choose(['Something slow', 'Something bright', `Listen to ${b.name} play`]), w = i === 2 ? b : a, o = w === a ? b : a; try {
        const near = walk(o, 5.55, 2.05, Math.atan2(-.8, 1)); await walk(w, 4.72, 2.72, 0); await until(near, 1); await Promise.all([sit(w, 4.72, .03, 2.74, 0, 'floor'), sit(o, 5.45, .06, 2.45, -.9, 'floor')]); await lookAt(4.74, .22, 3.18); until(act(w, 'strum', { target: at(4.75, .2, 3.2), secs: 6 }), 7); const notes = i === 1 ? 14 : 9, gap = i === 1 ? .36 : .62; for (let k = 0; k < notes; k++) { snd('harp', at(4.75, .25, 3.2), .55 + .25 * Math.random()); pluck(); if (i === 1 || k % 3 === 0) pluck(); await G.wait(gap * (k % 4 === 3 ? 1.5 : 1)); }
        did('lapharp', ['slow', 'bright', 'listen'][i] ?? 'slow'); await say(o, i === 1 ? 'My feet want to dance and I am sitting on them.' : i === 2 ? 'That one was for you.' : pick(['The whole room just let its shoulders down.', 'Play that one when I cannot sleep.']));
      } finally { await up(a, b); } }) });

    // ---- the recliner
    const rb = N('recl_back'), rf = N('recl_foot'), ang = 132 * PI / 180, axle = V(cos(ang), 0, -sin(ang)); let rec = 0, want = 0; const q0 = rb?.quaternion.clone(), f0 = rf?.quaternion.clone(), qq = new T.Quaternion();
    rb && G.interact.add({ id: 'recliner', object: N('recl_seat') ?? rb, r: 2.4, label: 'Recliner', use: both(async () => {
      const a = G.me, b = G.other, fx = sin(ang), fz = cos(ang); try {
        const other = walk(b, .98 + fx * 1.35 + .35, 2.62 + fz * 1.35, ang + PI); await walk(a, .98 + fx * .72, 2.62 + fz * .72, ang); snd('creak', at(1, .5, 2.6), .5); await sit(a, .98 - fx * .02, .47, 2.62 - fz * .02, ang, 'lounge'); view(ang, .02); await until(other, 1); did('recliner');
        for (let k = 0; k < 5; k++) { const i = await G.ui.choose([want ? 'Sit up a little' : 'Pull the lever', `Call ${b.name} over`, 'Get up']); if (i === 0) { want = want ? 0 : 1; snd('creak', at(1, .5, 2.6)); await G.wait(1.3); if (want) await say(a, pick(['There goes my afternoon.', 'I live here now. Forward my mail.'])); } else if (i === 1) { await walk(b, .98 + fx * .85 + .3, 2.62 + fz * .85 + .1, ang + PI); await until(act(b, 'hug', { target: a, secs: 2.4 }), 3.4); await say(b, 'There is room for one and a half. I checked.'); did('recliner', 'call'); } else break; }
      } finally { want = 0; await up(a); } }) });

    // ---- the glass cabinet
    const d1 = N('cab_door'), d2 = N('cab_door2'), lady = N('lady'), fan = N('fan'), orn = N('orn_a'); let light = null;
    d1 && G.interact.add({ id: 'cabinet', at: at(.20, 1.62, 2.3), r: 1.9, label: 'Cabinet', use: both(async () => {
      const b = G.other, i = await G.ui.choose(['The porcelain lady', 'The folding fan', 'The little candle tree']), left = i === 1, door = left ? d2 : d1, dir = left ? -1 : 1; if (i < 0) return; const thing = [lady, fan, orn][i]; if (!door || !thing) return; act(G.me, 'reach', { target: thing.getWorldPosition(V()), secs: 2 }); snd('creak', at(.2, 1.6, 2.3), .6); await ease(.8, k => { door.rotation.y = dir * 1.75 * k; });
      lookAt(.15, i === 0 ? 1.72 : i === 1 ? 1.35 : 1.98, i === 1 ? 2.85 : 2.15, .5); const p0 = thing.position.clone(), r0 = thing.rotation.clone(), out = V(.24, .02, 0); if (i !== 1) await ease(.8, k => { thing.position.copy(p0).addScaledVector(out, k); });
      if (i === 0) { light ??= Object.assign(new T.PointLight(0xffe2b0, 0, 2.2, 2), {}); part.root.add(light); light.position.copy(thing.position).add(V(.22, .2, 0)); snd('bowl', at(.3, 1.6, 2.2), .7); const s = ease(2.6, k => { light.intensity = 1.3 * sin(k * PI); thing.rotation.y = r0.y + k * PI * 2; }); await say(b, 'She has watched over every home we have had.'); await s; await say(G.me, 'Then she has seen us burn a lot of rice.'); light.intensity = 0; }
      if (i === 1) { await ease(.5, k => { thing.position.copy(p0).addScaledVector(out, k); }); snd('cloth', at(.3, 1.4, 2.9)); await ease(1.8, k => { thing.rotation.z = sin(k * PI * 6) * .38 * (1 - k * .4); thing.rotation.y = sin(k * PI * 6 + .6) * .3; }); thing.rotation.copy(r0); await say(b, 'My lady, the desert is most warm today.'); }
      if (i === 2) { snd('chime', at(.3, 1.9, 2.2)); for (let k = 0; k < 10; k++) spark(.36 + Math.random() * .06, 1.92 + Math.random() * .12, 2.05 + Math.random() * .2); await ease(2.2, k => { thing.rotation.y = r0.y + k * PI * 2; }); await say(b, 'One small light for each year. We need a bigger tree.'); }
      did('cabinet', ['lady', 'fan', 'tree'][i]); const p1 = thing.position.clone(); await ease(.7, k => { thing.position.lerpVectors(p1, p0, k); }); thing.rotation.copy(r0); await ease(.7, k => { door.rotation.y = dir * 1.75 * (1 - k); }); snd('click', at(.2, 1.6, 2.3), .5); }) });

    // ---- the big sheepskin
    N('sheepskin') && G.interact.add({ id: 'sheepskin', object: N('sheepskin'), r: 1.9, label: 'Lie down', use: both(async () => {
      const a = G.me, b = G.other; try {
        await Promise.all([walk(a, 4.98, 2.15, 0), walk(b, 5.50, 2.10, 0)]); snd('cloth', at(5.2, .1, 2.6)); await Promise.all([sit(a, 5.02, .07, 2.58, W, 'lie'), sit(b, 5.32, .07, 2.82, W, 'lie')]); await view(W, -.42, .9); did('sheepskin');
        const talk = [['The ceiling has a cloud shaped like a sloth.', 'That is a water stain. A lovely one.'], ['If I fall asleep here, leave me.', 'I am not leaving. I am also asleep.'], ['Warm. Quiet. You.', 'Put that on a mug.']]; let k = Math.floor(Math.random() * 3); for (let j = 0; j < 4; j++) { const [x, y] = talk[k++ % 3]; await say(b, x); await say(a, y); if (await G.ui.choose(['Stay a little longer', 'Get up']) !== 0) break; await G.wait(1); }
      } finally { await up(a, b); } }) });

    const wind = N('leaves'), sp = st?.position.clone();
    return { update(dt) {
      if (rb) { const k = rec + (want - rec) * (1 - exp(-3.2 * dt)); if (abs(k - rec) > 1e-5) { rec = k; rb.quaternion.copy(q0).premultiply(qq.setFromAxisAngle(axle, -.42 * rec)); rf.quaternion.copy(f0).premultiply(qq.setFromAxisAngle(axle, -1.25 * rec)); } }
      if (st && ring > .002) { ring *= exp(-2.6 * dt); st.position.z = sp.z + sin(G.time * 190) * .0022 * ring; }
      if (motes.visible) { let on = 0; for (let k = 0; k < n; k++) { if (life[k] <= 0) continue; life[k] -= dt * .45; on = max(on, life[k]); pos[k * 3 + 1] += dt * .16; pos[k * 3] += sin(G.time * 1.7 + k) * dt * .05; if (life[k] <= 0) pos[k * 3 + 1] = -99; } geo.attributes.position.needsUpdate = true; motes.material.opacity = min(.9, on * 1.4); if (on <= 0) motes.visible = false; }
    } };
  }
};
