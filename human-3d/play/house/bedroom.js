// The bedroom: lie down for a minute, wind the clock, look at the drawing, take your glasses off, tilt the blinds, tidy the closet.
const { sin, cos, PI, exp, min, max, abs, atan2, hypot, round } = Math, F = .16, soft = t => t * t * (3 - 2 * t), Q = PI / 4;
const BED = { x0: -9.28, x1: -7.16, z0: -5.44, z1: -3.80, y0: 0, y1: .82 }, TOP = F + .64, SLOTS = [-4.25, -5.00], HIP = -8.10;   // where the two lie
export default {
  colliders: [
    BED, { x: -9.10, z: -6.02, w: .42, d: .54, h: .8 }, { x: -8.78, z: -6.80, w: .44, d: .16, h: 1.1 }, { x: -5.50, z: -6.50, w: .60, d: .46, ry: -Q, h: 1.7 }, { x: -6.17, z: -6.75, w: .38, d: .34, h: .8 },
    { x: -5.41, z: -3.33, w: .36, d: .66, h: .5 }, { x: -5.26, z: -3.99, w: .30, d: .38, h: .55 }, { x: -5.33, z: -5.10, w: .32, d: .38, h: .4 }, { x: -5.71, z: -1.95, w: 1.29, d: .60, h: 2.2 }
  ],
  setup(G, part) {
    const N = n => part.node(n), T = G.THREE, H = G.house, at = H.at, live = new Set(), V = (x, y, z) => new T.Vector3(x, y, z), pick = a => a[Math.floor(Math.random() * a.length)], calm = G.still ? .3 : 1;
    const say = (w, text) => G.ui.say(text, w ? { who: w.name } : {}), did = (id, c = null) => G.emit('did', 'bedroom:' + id, c), snd = (n, p, gain = 1) => G.audio?.play?.(n, { at: p, gain }), act = (w, n, o) => { try { G.moves?.act?.(w, n, o)?.catch?.(() => {}); } catch { /* the pose is only a bonus */ } };
    G.addUpdate(dt => { for (const u of [...live]) u(dt); });                                                       // always runs, so everything ends
    const ease = (secs, f) => new Promise(done => { let t = 0; const u = dt => { t = min(1, t + dt / secs); f(soft(t), t); if (t >= 1) { live.delete(u); done(); } }; live.add(u); });
    const until = (p, s) => Promise.race([Promise.resolve(p).catch(() => {}), G.wait(s)]), wrap = a => atan2(sin(a), cos(a));
    const view = (yaw, pitch = 0, secs = .6) => { const y = G.c.yaw, p = G.c.pitch, d = wrap(yaw - y); return ease(secs, k => { G.c.yaw = wrap(y + d * k); G.c.pitch = p + (pitch - p) * k; }); }, lookAt = (q, secs = .6) => { const v = q.clone().sub(G.cam.position); return view(atan2(v.x, v.z), -atan2(v.y, hypot(v.x, v.z)), secs); };
    const walk = async (w, x, z, yaw) => { const p = at(x, 0, z); if (G.moves?.walkTo) await until(G.moves.walkTo(w, p.x, p.z, yaw), 4); if (hypot(w.pos.x - p.x, w.pos.z - p.z) > .3) { const a = w.pos.x, b = w.pos.z, y = w.yaw, d = wrap(yaw - y); await ease(.8, k => { w.pos.x = a + (p.x - a) * k; w.pos.z = b + (p.z - b) * k; w.yaw = y + d * k; }); } };
    const both = f => async it => { const o = G.other; o.stay = true; try { await f(G.me, o, it); } finally { o.stay = false; } };
    const show = (o, on) => { if (o) o.visible = on; };
    part.root.traverse(o => { if (o.isMesh && /clear/.test(o.material?.name)) { o.castShadow = false; o.material.depthWrite = false; } });

    // ---- the bed. The covers have two shapes: as they were left this morning, and drawn up over two sleepers
    const cover = N('cover'), tucked = N('cover_tucked'); if (tucked) { tucked.position.set(-8.245, TOP, -4.62); tucked.scale.setScalar(1); tucked.visible = false; } 
    const lid = async (a, b, s) => { await ease(s, k => G.ui.lids?.(a + (b - a) * k)); };
    const TALK = [[['If the bed were a boat, where are we?', 'Here. Same place. Slightly damper.'], 'boat'], [['I dreamed the Joshua trees were waving at us.', 'Did you wave back?'], 'dream'], [['What was the best bit of today?', 'This one is doing very well.'], 'best']];
    cover && G.interact.add({ id: 'bed', object: cover, at: at(-7.95, TOP + .1, -4.2), r: 1.9, label: 'Lie down together', use: both(async (a, b) => {
      const sit = G.moves?.sit, own = !sit, drop = a.eyeDrop ?? 0, lie = (w, z) => { const p = at(HIP, TOP, z); return until(sit?.(w, { x: p.x, y: p.y, z: p.z, yaw: PI / 2, style: 'lie' }), 5); };
      try {
        BED.off = true;   // one from each side: whoever is asked walks round the foot of the bed
        const round_ = (async () => { if (own) return walk(b, -7.6, -3.48, PI); for (const [x, z, y] of [[-6.80, -3.75, PI], [-6.80, -5.75, -PI / 2]]) await until(G.moves.walkTo(b, at(x, 0, z).x, at(x, 0, z).z, y), 3.2); snd('cloth', at(HIP, .9, -5)); await lie(b, SLOTS[1]); })();
        await walk(a, HIP, -3.48, PI); snd('cloth', at(HIP, .9, -4.4)); if (own) ease(.9, k => { a.eyeDrop = drop - .55 * k; }); const mine = lie(a, SLOTS[0]); await G.wait(1.2); view(PI * 1.13, -.16, 1.6); say(a, pick(['I will warm your side.', 'Last one in switches off the sun.'])); await mine; await until(round_, 5);
        await lid(1, 0, .5); show(cover, false); show(tucked, true); snd('cloth', at(-8, .9, -4.6), .7); await G.wait(.35); await lid(0, .8, .7); await lid(.8, 1, .3); did('bed');
        await say(b, pick(['Careful. This bed does not give people back.', 'Mmm. Five minutes. Desert minutes.', 'You stole the good side again.']));
        const talk = [...TALK].sort(() => Math.random() - .5);
        for (let k = 0; k < 4; k++) {
          const i = await G.ui.choose(['Whisper something', 'Close your eyes', 'Get up']);
          if (i === 0) { const [L, id] = talk[k % 3]; await say(a, L[0]); await say(b, L[1]); did('bed', id); }
          else if (i === 1) { await lid(1, .3, .8); await G.wait(.3); await lid(.3, .55, .5); await lid(.55, 0, 1.1); await G.wait(1.6); say(b, 'Your breathing just got slower. So did mine.'); await G.wait(2.2); await lid(0, .35, .7); await lid(.35, .1, .2); await lid(.1, 1, .7); did('bed', 'rest'); }
          else break;
        }
      } finally {
        await lid(1, 0, .4); show(tucked, false); show(cover, true); G.ui.lids?.(0); await Promise.all([a, b].map(w => until(G.moves?.stand?.(w), 2.6))); if (own) a.eyeDrop = drop; for (const [w, x] of [[a, HIP], [b, HIP + .75]]) { const p = at(x, 0, -3.42); w.reset(p.x, p.z, PI); } BED.off = false; G.c.pitch = .05; G.c.yaw = PI * .75; await lid(0, 1, .45); } }) });

    // ---- the pencil drawing: it hangs a little crooked in its lean, whoever dusts
    const dr = N('drawing'), dq = dr?.quaternion.clone(), qa = new T.Quaternion(), zl = V(0, 0, 1); let seen = 0; if (dr) { zl.set(sin(78 * PI / 180), 0, cos(78 * PI / 180)); dr.quaternion.premultiply(qa.setFromAxisAngle(zl, .05)); }
    dr && G.interact.add({ id: 'bed_drawing', object: dr, r: 2.1, label: 'The drawing of you two', use: both(async (a, b) => {
      const p = dr.localToWorld(V(0, .2, 0)); lookAt(p, .6); did('drawing'); await say(b, seen++ ? pick(['Still us.', 'They never get up before we do.']) : 'All those pencil lines, and not one of them in a hurry.');
      const i = await G.ui.choose(['Set it straight', 'Say what you see', 'Say goodnight to them']); if (i < 0) return; act(a, 'reach', { target: p, secs: 1.4 });
      if (i === 0) { const q0 = dr.quaternion.clone(); snd('tap', p, .5); await ease(1.1, (k, t) => { dr.quaternion.copy(q0).slerp(dq, k); dr.quaternion.premultiply(qa.setFromAxisAngle(zl, .03 * sin(t * 14) * (1 - t))); }); did('drawing', 'straight'); await say(b, 'Straight. For about a day.'); }
      else if (i === 1) { await say(a, a.name === 'Max' ? 'You, holding very still. That part must be invented.' : 'You, trying not to smile. You lost.'); await say(b, 'And leaning. We are always leaning.'); did('drawing', 'see'); }
      else { await say(a, 'Goodnight, you two. Mind the house.'); await ease(1.2, (k, t) => { dr.quaternion.copy(dq).premultiply(qa.setFromAxisAngle(zl, .05 * sin(t * PI * 3) * (1 - t) * calm)); }); await say(b, 'I think he nodded.'); did('drawing', 'night'); } }) });

    // ---- the alarm clock
    const ck = N('clock'), face = N('clock_face'), cp = ck?.position.clone(), fp = face?.position.clone(); let ring = 0, tick = 0, glow = 0; if (face) { const m = face.material = face.material.clone(); m.emissive = new T.Color(0x9fffe8); m.emissiveMap = m.map; m.emissiveIntensity = .8; face.castShadow = false; }
    ck && G.interact.add({ id: 'clock', object: ck, r: 2.0, label: 'Alarm clock', use: both(async (a, b) => {
      const p = ck.getWorldPosition(V()); lookAt(p, .5); act(a, 'reach', { target: p, secs: 1 }); await G.wait(.3); snd('click', p); ring = 1; snd('chime', p); say(b, pick(['Who set that? Who sets that?', 'No. Tell it no.'])); await G.wait(1.7);
      const i = await G.ui.choose(['Five more minutes', 'Switch it off for today']); ring = 0; snd('click', p); did('clock', i === 1 ? 'off' : 'snooze'); if (i === 1) { glow = -1; await say(b, 'Look at that. Time is just furniture now.'); } else { glow = 0; await say(b, 'It has been five more minutes since we met.'); } }) });

    // ---- glasses come off at the corner mirror, and lie on the table until somebody misses them
    const wear = w => { let L = w.specs; if (!L) { L = w.specs = []; w.man.traverse(o => { if (/^(frames|lenses)/.test(o.name)) L.push(o); }); } return L; }, specs = { him: N('specs_0'), her: N('specs_1') }, bare = new Set(); show(specs.him, false); show(specs.her, false);
    const off = (w, on) => { on ? bare.add(w) : bare.delete(w); wear(w).forEach(o => { o.visible = !on; }); show(specs[w.id], on); snd('tap', at(-5.6, .8, -6.4), .6); };
    G.interact.add({ id: 'vanity', at: at(-5.62, 1.22, -6.38), r: 1.9, label: 'The arched mirror', use: both(async (a, b) => {
      lookAt(at(-5.4, 1.35, -6.6), .5); const has = wear(a).length > 0, i = await G.ui.choose([...(has ? [bare.has(a) ? 'Put your glasses on' : 'Take your glasses off'] : []), 'Fix your hair', `Call ${b.name} over`]), k = has ? i : i + 1; if (i < 0) return;
      if (k === 0) { const on = !bare.has(a); act(a, 'reach', { target: at(-5.6, .85, -6.35), secs: 1.2 }); await G.wait(.4); off(a, on); did('glasses', on ? 'off' : 'on');
        if (on) { const c = G.canvas.style, was = c.filter; if (!G.still) await ease(.5, t => { c.filter = `blur(${(2.2 * t).toFixed(1)}px)`; }); await say(a, 'And now everything is a watercolour.'); if (!G.still) await ease(1.2, t => { c.filter = `blur(${(2.2 * (1 - t)).toFixed(1)}px)`; }); c.filter = was; await say(b, 'I am over here, love.'); } else await say(b, pick(['There you are.', 'Now you can see what you signed up for.'])); }
      else if (k === 1) { act(a, 'reach', { target: at(-5.45, 1.5, -6.55), secs: 1.6 }); await G.wait(1.2); did('mirror', 'hair'); await say(a, pick(['One hair moved. Good work.', 'That is as tidy as the desert gets.'])); }
      else { await walk(b, -6.25, -5.55, PI * .75); act(b, 'hug', { target: a, secs: 2.4 }); did('mirror', 'both'); await say(b, 'Oh, I know those two.'); } }) });

    // ---- blinds: the slats belong to the house, here they only learn to turn
    const wins = []; let light = 0, want = 0, tilt = 30, wantTilt = null;
    const grab = () => { const m = H.parts.shell?.node('shell_blind'); if (!m?.isMesh || wins.length) return; const g = m.geometry, p = g.attributes.position, n = g.attributes.normal, v = V(); H.group.updateMatrixWorld(true); const M = part.root.matrixWorld.clone().invert().multiply(m.matrixWorld); if (abs(M.elements[0] - 1) > .01) return;
      for (const [ax, c, half, wall, room] of [['z', -6.0, .596, -5, -1], ['x', -7.4, 1.196, -7, 1]]) { const S = new Map(), a = ax === 'z' ? 2 : 0, h = ax === 'z' ? 0 : 2, top = 2.142;
        for (let i = 0; i < p.count; i++) { v.fromBufferAttribute(p, i).applyMatrix4(M); const q = [v.x, v.y, v.z]; if (abs(abs(q[a] - c) - half + .002) > .008 || abs(q[h] - wall) > .075 || q[1] > top - .004 || q[1] < 1.215) continue; const k = Math.floor((top - q[1]) / .043); (S.get(k) ?? S.set(k, []).get(k)).push(i); }
        const sl = []; for (const [k, ids] of S) { if (ids.length < 8) continue; let ch = 0; for (const i of ids) ch += h ? p.getZ(i) : p.getX(i); ch /= ids.length; const cy = 0; let far = 0, th = 0, my = 0; for (const i of ids) my += p.getY(i); my /= ids.length; for (const i of ids) { const u = (h ? p.getZ(i) : p.getX(i)) - ch, w = p.getY(i) - my; if (u > far) { far = u; th = atan2(w, u); } } sl.push({ ids, ch, my, th }); }
        if (sl.length > 8) { const s = sl.map(q => q.th).sort((x, y) => x - y)[sl.length >> 1]; wins.push({ p, n, h, sl, now: s, base: s, sign: Math.sign(s) || 1, P: p.array.slice(), N: n.array.slice() }); } } };
    const turn = (w, th) => { w.now = th; const d = th - w.base, C = cos(d), S = sin(d), h = w.h, { P, N: L } = w, p = w.p.array, n = w.n.array; for (const s of w.sl) for (const i of s.ids) { const o = i * 3, u = P[o + h] - s.ch, y = P[o + 1] - s.my, a = L[o + h], b = L[o + 1]; p[o + h] = s.ch + u * C - y * S; p[o + 1] = s.my + u * S + y * C; n[o + h] = a * C - b * S; n[o + 1] = a * S + b * C; } w.p.needsUpdate = w.n.needsUpdate = true; };
    // the slanting bar of light the east window throws on the north wall
    const cv = Object.assign(document.createElement('canvas'), { width: 256, height: 256 }), cx = cv.getContext('2d'), im = cx.createImageData(256, 256); for (let y = 0; y < 256; y++) for (let x = 0; x < 256; x++) { const u = x / 255, w = y / 255, mid = .98 - .80 * w, wd = .12 + .09 * w, e = max(0, 1 - ((u - mid) / wd) ** 4), s = .5 + .5 * sin((w * 1.0 + u * .30) * 82), slat = .34 + .66 * soft(min(1, max(0, (s - .25) * 2.2))), k = e * slat * min(1, w * 9) * min(1, (1 - w) * 5) * (1 - .35 * w), o = (y * 256 + x) * 4; im.data[o] = 255; im.data[o + 1] = 226; im.data[o + 2] = 186; im.data[o + 3] = 255 * min(1, k); } cx.putImageData(im, 0, 0);
    const beamT = new T.CanvasTexture(cv); beamT.colorSpace = T.SRGBColorSpace; const beam = new T.Mesh(new T.PlaneGeometry(1.35, 1.0), new T.MeshBasicMaterial({ map: beamT, transparent: true, opacity: 0, blending: T.AdditiveBlending, depthWrite: false, fog: false })); beam.position.set(-6.72, .84, -6.922); beam.visible = false; beam.renderOrder = 2; part.root.add(beam);
    const lamp = new T.PointLight(0xffe2bd, 0, 5, 1.6); lamp.position.set(-5.55, 1.62, -5.95); part.root.add(lamp);
    const wp = at(-5.12, 1.62, -6.0);
    G.interact.add({ id: 'blinds', at: wp, r: 2.3, label: 'Tilt the blinds', use: both(async (a, b) => {
      grab(); const o = [['Open them wide', 6, 1, 'open', 'Hello, day. Come and sit on the bed.'], ['Just a few stripes', 36, .5, 'stripes', 'Now the wall is wearing its good pyjamas.'], ['Shut the world out', 74, 0, 'shut', 'It will still be there. It is very reliable.']], i = await G.ui.choose(o.map(q => q[0]), 'How much morning?'), q = o[i]; if (!q) return;
      act(a, 'reach', { target: wp, secs: 1.4 }); await G.wait(.35); snd('cloth', wp, .5); wantTilt = q[1] * PI / 180; want = q[2]; await G.wait(1.6); snd('click', wp, .4); did('blinds', q[3]); await say(b, q[4]); }) });

    // ---- the closet: a scarf to try, a jumper that never made it to the shelf
    const hung = N('scarf_hung'), worn = N('scarf_worn'), heap = N('jumper_heap'), fold = N('jumper_fold'), sw = N('sweater'); let on = null, tidy = false, sway = 0; show(worn, false); show(fold, false); if (worn) { worn.scale.setScalar(1); worn.frustumCulled = false; }
    const NECK = { him: [1.08, -.040, .012], her: [.94, -.034, .010] }, wq = new T.Quaternion(), wp2 = V(), qb = new T.Quaternion();
    const put = w => { if (!worn) return; on = w; if (!w) { show(worn, false); show(hung, true); return; } show(hung, false); const bone = w.b.spine01 ?? w.b.neck02, [k, dy, dz] = NECK[w.id];
      // the chest's turn away from how it was built, so the scarf sits right whatever they are doing
      w.man.updateMatrixWorld(true); wq.identity(); for (let p = bone; p && p !== w.man; p = p.parent) wq.premultiply(w.base[p.name]?.q ?? p.quaternion); wq.invert().premultiply(bone.getWorldQuaternion(qb));
      (w.b.neck01 ?? bone).getWorldPosition(wp2); worn.removeFromParent(); G.scene.add(worn); worn.position.set(0, dy, dz).applyQuaternion(wq).add(wp2); worn.quaternion.copy(wq); worn.scale.setScalar(k * (w.k ?? 1)); worn.updateMatrixWorld(true); bone.updateWorldMatrix(true, false); bone.attach(worn); show(worn, true); };
    const cl = at(-5.95, 1.15, -2.32), lines = { him: 'I look like someone who owns a boat.', her: 'Teal. The colour of being right.' };
    G.interact.add({ id: 'closet', at: cl, r: 1.9, label: 'The closet', use: both(async (a, b) => {
      const o = []; if (on) o.push([on === a ? 'Hang your scarf back' : `Take back ${on.name}’s scarf`, 'back']); else o.push(['Try the teal scarf', 'me'], [`Wrap ${b.name} in it`, 'you']); o.push(tidy ? ['Hold up the stripy sweater', 'stripes'] : ['Fold the dropped jumper', 'fold']); const i = await G.ui.choose(o.map(q => q[0])), k = o[i]?.[1]; if (!k) return; const p = at(-6.2, 1.4, -2.3); did('closet', k);
      if (k === 'me' || k === 'you') { const w = k === 'me' ? a : b; act(a, 'reach', { target: p, secs: 1.1 }); snd('cloth', p); await G.wait(.7); if (k === 'you') { await walk(b, -6.35, -3.15, -.4); act(a, 'hug', { target: b, secs: 1.6 }); await G.wait(.7); } put(w); snd('cloth', w.pos.clone(), .8); await say(w, lines[w === G.him ? 'him' : 'her']); await say(w === a ? b : a, w === a ? 'Go and look in the gold mirror.' : 'Warm neck, warm heart. It is medical.'); }
      else if (k === 'back') { act(a, 'reach', { target: p, secs: 1.1 }); await G.wait(.6); put(null); snd('cloth', p); await say(b, 'It will wait on its hook.'); }
      else if (k === 'fold') { const h0 = heap.position.clone(), c = at(-5.35, 1.3, -1.95).sub(at(0, 0, 0)); act(a, 'reach', { target: at(-5.9, .3, -2.5), secs: 1 }); snd('cloth', at(-5.9, .3, -2.5)); await ease(.9, t => { heap.position.lerpVectors(h0, V(-5.75, 1.12, -2.42), t); heap.scale.set(1 - .45 * t, 1 + .7 * t, 1 - .5 * t); }); await ease(.6, t => { heap.scale.set(.55 - .2 * t, max(.05, 1.7 * (1 - t)), .5); heap.position.set(-5.75 + .4 * t, 1.12 + .36 * t, -2.42 + .4 * t); }); show(heap, false); show(fold, true); tidy = true; snd('cloth', cl, .6); await ease(.35, t => fold.scale.set(1, 1.5 - .5 * t, 1)); await say(b, 'Folded. Who are you, and where is my partner?'); }
      else { sway = 1; act(a, 'reach', { target: at(-6.03, 1.3, -2.0), secs: 1.4 }); snd('cloth', p); await say(b, pick(['Every colour we ever argued about, in one sweater.', 'That one is not clothing. It is a weather forecast.'])); } }) });

    // ---- small life: butterflies turning, a hanger that swings, the clock's glow
    const gar = N('garland'); let ruffle = 0; const gp = at(-7.76, 1.7, -1.9);
    return { update(dt) {
      const t = G.time, near = G.me.pos.distanceToSquared(gp) < 1.6 && G.me.speed > .3 ? 1 : 0; ruffle += (near - ruffle) * (1 - exp(-(near ? 3 : .7) * dt)); if (gar) gar.rotation.set((.010 + .05 * ruffle) * sin(t * 1.3) * calm, .05 * sin(t * .31) * calm, (.012 + .05 * ruffle) * sin(t * 1.05 + 1) * calm);
      if (sw) { sway *= exp(-dt * .8); sw.rotation.y = .5 * sway * sin(t * 4.2); }
      if (ck) { tick += dt; const s = ring * calm; ck.position.set(cp.x + .0035 * s * sin(tick * 71), cp.y + .003 * s * abs(sin(tick * 53)), cp.z + .0035 * s * sin(tick * 63)); if (face) { face.position.copy(ck.position).sub(cp).add(fp); const w = glow < 0 ? .05 : .8 + ring * .9 * (sin(tick * 9) > 0 ? 1 : 0); face.material.emissiveIntensity += (w - face.material.emissiveIntensity) * (1 - exp(-12 * dt)); } }
      if (wantTilt !== null) { let busy = false; for (const w of wins) { const g = w.sign * wantTilt, d = g - w.now; if (abs(d) < .002) continue; busy = true; turn(w, w.now + max(-dt * 1.1, min(dt * 1.1, d))); } if (!busy) wantTilt = null; }
      if (abs(want - light) > .002) { light += (want - light) * (1 - exp(-2.4 * dt)); lamp.intensity = 3.2 * light; beam.material.opacity = .62 * light; beam.visible = light > .01; }
    } };
  }
};
