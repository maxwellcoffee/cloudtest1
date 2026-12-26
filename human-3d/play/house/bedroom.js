// The bedroom: lie down for a minute, wind the clock, look at the drawing, fix her bangs at the arched mirror, tilt the blinds, tidy the closet.
import { Reflector } from 'three/addons/objects/Reflector.js';
const { sin, cos, PI, exp, min, max, abs, atan2, hypot, round } = Math, F = .16, soft = t => t * t * (3 - 2 * t), Q = PI / 4;
const BED = { x0: -9.28, x1: -7.16, z0: -5.44, z1: -3.80, y0: 0, y1: .82 }, TOP = F + .64, SLOTS = [-4.25, -5.00], HIP = -8.34;   // where the two lie, heads on the pillows
import { contact } from './contact.js';
export default {
  colliders: [
    BED, { x: -9.10, z: -6.02, w: .42, d: .54, h: .8 }, { x: -8.78, z: -6.80, w: .44, d: .16, h: 1.1 }, { x: -5.50, z: -6.50, w: .60, d: .46, ry: -Q, h: 1.7 }, { x: -6.17, z: -6.75, w: .38, d: .34, h: .8 },
    { x: -5.41, z: -3.33, w: .36, d: .66, h: .5 }, { x: -5.26, z: -3.99, w: .30, d: .38, h: .55 }, { x: -5.33, z: -5.10, w: .32, d: .38, h: .4 }, { x: -5.71, z: -1.95, w: 1.29, d: .60, h: 2.2 }
  ],
  setup(G, part) {
    contact(G, part);
    const N = n => part.node(n), T = G.THREE, H = G.house, at = H.at, live = new Set(), here = () => G.house.room === 'bedroom', V = (x, y, z) => new T.Vector3(x, y, z), pick = a => a[Math.floor(Math.random() * a.length)], calm = G.still ? .3 : 1;
    const say = (w, text) => G.ui.say(text, w ? { who: w.name } : {}), did = (id, c = null) => G.emit('did', 'bedroom:' + id, c), snd = (n, p, gain = 1) => G.audio?.play?.(n, { at: p, gain }), act = (w, n, o) => { try { G.moves?.act?.(w, n, o)?.catch?.(() => {}); } catch { /* the pose is only a bonus */ } };
    G.addUpdate(dt => { for (const u of [...live]) u(dt); });                                                       // always runs, so everything ends
    const ease = (secs, f) => new Promise(done => { let t = 0; const u = dt => { t = min(1, t + dt / secs); f(soft(t), t); if (t >= 1) { live.delete(u); done(); } }; live.add(u); });
    const until = (p, s) => Promise.race([Promise.resolve(p).catch(() => {}), G.wait(s)]), wrap = a => atan2(sin(a), cos(a));
    const view = (yaw, pitch = 0, secs = .6) => { const y = G.c.yaw, p = G.c.pitch, d = wrap(yaw - y); return ease(secs, k => { G.c.yaw = wrap(y + d * k); G.c.pitch = p + (pitch - p) * k; }); }, lookAt = (q, secs = .6) => { const v = q.clone().sub(G.cam.position); return view(atan2(v.x, v.z), -atan2(v.y, hypot(v.x, v.z)), secs); };
    const walk = async (w, x, z, yaw, s = 4) => { const p = at(x, 0, z); if (G.moves?.walkTo) await until(G.moves.walkTo(w, p.x, p.z, yaw), s); if (hypot(w.pos.x - p.x, w.pos.z - p.z) > .3) { const a = w.pos.x, b = w.pos.z, y = w.yaw, d = wrap(yaw - y); await ease(.8, k => { w.pos.x = a + (p.x - a) * k; w.pos.z = b + (p.z - b) * k; w.yaw = y + d * k; }); } };
    const both = f => async it => { const o = G.other; o.stay = true; try { await f(G.me, o, it); } finally { o.stay = false; } };
    const show = (o, on) => { if (o) o.visible = on; };
    part.root.traverse(o => { if (o.isMesh && /clear/.test(o.material?.name)) { o.castShadow = false; o.material.depthWrite = false; } });

    // ---- the bed. The covers have two shapes: as they were left this morning, and drawn up over two sleepers
    const cover = N('cover'), tucked = N('cover_tucked'); if (tucked) { tucked.position.set(-8.245, TOP, -4.62); tucked.scale.setScalar(1); tucked.visible = false; } 
    const lid = async (a, b, s) => { await ease(s, k => G.ui.lids?.(a + (b - a) * k)); };
    const TALK = [[['If the bed were a boat, where are we?', 'Here. Same place. Slightly damper.'], 'boat'], [['I dreamed the Joshua trees were waving at us.', 'Did you wave back?'], 'dream'], [['What was the best bit of today?', 'This one is doing very well.'], 'best']];
    cover && G.interact.add({ id: 'bed', object: cover, at: at(-7.95, TOP + .1, -4.2), r: 1.9, when: here, label: 'Lie down together', use: both(async (a, b) => {
      const sit = G.moves?.sit, own = !sit, drop = a.eyeDrop ?? 0, t0 = G.time, lie = (w, z) => { const p = at(HIP, TOP, z); return Promise.resolve(sit?.(w, { x: p.x, y: p.y, z: p.z, yaw: PI / 2, style: 'lie' })).catch(() => {}); };
      try {
        BED.off = true; say(a, pick(['I will warm your side.', 'Last one in switches off the sun.', 'Shoes off. In spirit.']));
        // a blink, and the other one is already at the far side of the bed
        const go = async () => { await walk(a, HIP, -3.48, PI, 2.0); snd('cloth', at(HIP, .9, -4.4)); if (own) ease(.9, k => { a.eyeDrop = drop - .55 * k; }); view(PI * 1.13, -.16, 1.4); await until(lie(a, SLOTS[0]), 2.6); }, mine = go();
        await lid(1, 0, .16); { const p = at(HIP, 0, own ? -3.48 : -5.92); b.reset(p.x + (own ? .7 : 0), p.z, own ? PI : 0); } await lid(0, 1, .22); if (!own) { await G.wait(.25); snd('cloth', at(HIP, .9, -5)); until(lie(b, SLOTS[1]), 3.2); }
        await Promise.race([mine, G.wait(max(.1, 4.5 - (G.time - t0)))]);
        await lid(1, 0, .35); show(cover, false); show(tucked, true); snd('cloth', at(-8, .9, -4.6), .7); await until(mine, 1.2); await G.wait(.15); say(b, pick(['Careful. This bed does not give people back.', 'Mmm. Five minutes. Desert minutes.', 'You stole the good side again.'])); did('bed'); lookAt(headOf(b, 0, .02, 0).add(V(.10, .07, 0)), .5); await lid(0, 1, .5);
        const talk = [...TALK].sort(() => Math.random() - .5);
        for (let k = 0; k < 4; k++) {
          const i = await G.ui.choose(['Whisper something', 'Close your eyes', 'Get up']);
          if (i === 0) { const [L, id] = talk[k % 3]; await say(a, L[0]); await say(b, L[1]); did('bed', id); }
          else if (i === 1) { await lid(1, .3, .8); await G.wait(.3); await lid(.3, .55, .5); await lid(.55, 0, 1.1); await G.wait(1.2); say(b, 'Your breathing just got slower. So did mine.'); await G.wait(1.6); await lid(0, .35, .6); await lid(.35, .1, .2); await lid(.1, 1, .7); did('bed', 'rest'); }
          else break;
        }
      } finally {
        await lid(1, 0, .4); show(tucked, false); show(cover, true); await Promise.all([a, b].map(w => until(G.moves?.stand?.(w), 2.4))); if (own) a.eyeDrop = drop; for (const [w, x] of [[a, HIP + .25], [b, HIP + 1.0]]) { const p = at(x, 0, -3.42); w.reset(p.x, p.z, PI); } BED.off = false; G.c.pitch = .05; G.c.yaw = PI * .75; await lid(0, 1, .45); } }) });

    // ---- the pencil drawing: it hangs a little crooked in its lean, whoever dusts
    const dr = N('drawing'), dq = dr?.quaternion.clone(), qa = new T.Quaternion(), zl = V(0, 0, 1); let seen = 0; if (dr) { zl.set(sin(78 * PI / 180), 0, cos(78 * PI / 180)); dr.quaternion.premultiply(qa.setFromAxisAngle(zl, .05)); }
    dr && G.interact.add({ id: 'bed_drawing', object: dr, r: 1.6, when: here, label: 'The drawing of you two', use: both(async (a, b) => {
      const p = dr.localToWorld(V(0, .2, 0)); lookAt(p, .6); did('drawing'); await say(b, seen++ ? pick(['Still us.', 'They never get up before we do.']) : 'All those pencil lines, and not one of them in a hurry.');
      const i = await G.ui.choose(['Set it straight', 'Say what you see', 'Say goodnight to them']); if (i < 0) return; act(a, 'reach', { target: p, secs: 1.4 });
      if (i === 0) { const q0 = dr.quaternion.clone(); snd('tap', p, .5); await ease(1.1, (k, t) => { dr.quaternion.copy(q0).slerp(dq, k); dr.quaternion.premultiply(qa.setFromAxisAngle(zl, .03 * sin(t * 14) * (1 - t))); }); did('drawing', 'straight'); await say(b, 'Straight. For about a day.'); }
      else if (i === 1) { await say(a, a.name === 'Max' ? 'You, holding very still. That part must be invented.' : 'You, trying not to smile. You lost.'); await say(b, 'And leaning. We are always leaning.'); did('drawing', 'see'); }
      else { await say(a, 'Goodnight, you two. Mind the house.'); await ease(1.2, (k, t) => { dr.quaternion.copy(dq).premultiply(qa.setFromAxisAngle(zl, .05 * sin(t * PI * 3) * (1 - t) * calm)); }); await say(b, 'I think he nodded.'); did('drawing', 'night'); } }) });

    // ---- the alarm clock
    const ck = N('clock'), face = N('clock_face'), cp = ck?.position.clone(), fp = face?.position.clone(); let ring = 0, tick = 0, glow = 0; if (face) { const m = face.material = face.material.clone(); m.emissive = new T.Color(0x9fffe8); m.emissiveMap = m.map; m.emissiveIntensity = .8; face.castShadow = false; }
    ck && G.interact.add({ id: 'clock', object: ck, r: 1.9, first: .15, when: here, label: 'Alarm clock', use: both(async (a, b) => {
      const p = ck.getWorldPosition(V()); lookAt(p, .5); act(a, 'reach', { target: p, secs: 1 }); await G.wait(.3); snd('click', p); ring = 1; snd('chime', p); say(b, pick(['Who set that? Who sets that?', 'No. Tell it no.'])); await G.wait(1.7);
      const i = await G.ui.choose(['Five more minutes', 'Switch it off for today']); ring = 0; snd('click', p); did('clock', i === 1 ? 'off' : 'snooze'); if (i === 1) { glow = -1; await say(b, 'Look at that. Time is just furniture now.'); } else { glow = 0; await say(b, 'It has been five more minutes since we met.'); } }) });

    part.root.traverse(o => { if (o.isMesh && o.material?.name === 'fleece') o.material.envMapIntensity = .12; });   // deep pile gives no shine back: that keeps its red as deep as it is
    // ---- the arched mirror in the corner: a real reflection above the dark screen. It joins the mirrors of the house, of which only the nearest is alive
    const am = N('arch_mirror'); let MP = at(-5.44, 1.42, -6.56); if (am?.isMesh && H.mirrors) { part.root.updateMatrixWorld(true); H.group.updateMatrixWorld(true);
      const M = H.group.matrixWorld.clone().invert().multiply(am.matrixWorld), src = am.geometry, P = src.attributes.position, n = V(), c = V(), v = V(), R = new T.Matrix4(); v.fromBufferAttribute(src.attributes.normal, 0).transformDirection(M); n.copy(v); const lo = V(9, 9, 9), hi = V(-9, -9, -9); for (let i = 0; i < P.count; i++) { v.fromBufferAttribute(P, i).applyMatrix4(M); lo.min(v); hi.max(v); } c.addVectors(lo, hi).multiplyScalar(.5);
      const X = V(0, 1, 0).cross(n).normalize(), Y = n.clone().cross(X); R.makeBasis(X, Y, n).setPosition(c); const back = R.clone().invert().multiply(M), g = src.clone().applyMatrix4(back), pos = g.attributes.position; for (let i = 0; i < pos.count; i++) pos.setZ(i, 0);
      const r = new Reflector(g, { textureWidth: 512, textureHeight: 512, multisample: 4, clipBias: .002, color: 0xf2f4f3 }); r.applyMatrix4(R); r.position.addScaledVector(n, .0012); r.name = 'arch_mirror_live'; r.visible = false; r.camera.layers.enableAll(); H.group.add(r); r.updateMatrixWorld(true);
      const draw = r.onBeforeRender; r.onBeforeRender = (...a) => { G.showSelf(true); draw.apply(r, a); G.showSelf(false); }; MP = r.localToWorld(V(0, .20, 0)); H.mirrors.push({ id: 'm_arch', room: 'bedroom', r, dull: am, n: V(n.x, 0, n.z).normalize() }); const S = G.renderer.getDrawingBufferSize(new T.Vector2()), k = min(1, 1100 / max(S.x, S.y)); r.getRenderTarget().setSize(max(2, round(S.x * k)), max(2, round(S.y * k))); }
    // the head of somebody, for a hand or a kiss
    const headOf = (w, side = 0, up = 0, fwd = 0) => { const p = (w.b.head ?? w.b.neck02).getWorldPosition(V()); p.x += cos(w.yaw) * side + sin(w.yaw) * fwd; p.z += -sin(w.yaw) * side + cos(w.yaw) * fwd; p.y += up; return p; };
    const FRONT = { her: [[-6.30, -5.36], [-6.64, -5.70]], him: [[-6.76, -5.24], [-6.45, -4.93]] }, FACE = PI * .75;   // where the player and the other stand to see both faces in it (he is tall, he stands further back), and the way to the corner
    G.interact.add({ id: 'vanity', at: at(-5.62, 1.36, -6.38), r: 1.9, when: here, label: 'The arched mirror', use: both(async (a, b) => {
      const [A, B] = FRONT[a.id]; lookAt(MP, .7); const near = walk(b, ...B, FACE, 3); await walk(a, ...A, FACE, 2.4); lookAt(MP, .5); await until(near, .8);
      const mine = a === G.her, i = await G.ui.choose([mine ? 'Let him fix your bangs' : 'Fix her bangs', mine ? 'Kiss his cheek' : 'Kiss her cheek', 'Just look at us']); if (i < 0) return;
      if (i === 0) { const him = G.him, her = G.her, brow = () => headOf(her, .05, .10, .13), q = brow(); view(FACE - .08, mine ? .16 : .24, .7); act(him, 'reach', { target: q, secs: 2.8 }); snd('cloth', q, .3); await say(him, pick(['Hold still. One of them has its own plans.', 'There. Now I can see your eyes.'])); did('mirror', 'hair'); await say(her, pick(['It will escape again by lunch.', 'You fixed one and moved three. Thank you.'])); }
      else if (i === 1) { const p = headOf(b, 0, .06, .02), y = atan2(p.x - a.pos.x, p.z - a.pos.z), x0 = a.pos.x, z0 = a.pos.z, ya = a.yaw, dx = p.x - x0, dz = p.z - z0, D = hypot(dx, dz) || 1, go = max(0, D - .36) / D; lookAt(headOf(b, 0, .01, .02), .6); a.stay = true;
        act(a, 'reach', { target: headOf(b, 0, -.22, .02), secs: 1.9 }); await ease(.65, k => { a.pos.x = x0 + dx * go * k; a.pos.z = z0 + dz * go * k; a.yaw = ya + wrap(y - ya) * .6 * k; }); snd('tap', p, .25); did('mirror', 'kiss'); await G.wait(.45); ease(.7, k => { a.pos.x = x0 + dx * go * (1 - k); a.pos.z = z0 + dz * go * (1 - k); a.yaw = y + wrap(ya - y) * k; }); lookAt(MP, .8); await say(b, pick(['Hm. The mirror saw that.', 'Again, please. The mirror blinked.'])); a.stay = false; }
      else { act(b, 'look', { target: MP, secs: 2.4 }); did('mirror', 'both'); await say(b, 'Oh, I know those two.'); await say(a, 'They look good together. A bit dusty.'); } }) });

    // ---- blinds: the slats belong to the house, here they only learn to turn
    const wins = []; let light = .5, want = .5, tilt = 30, wantTilt = null;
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
    G.interact.add({ id: 'blinds', at: wp, r: 2.3, when: here, label: 'Tilt the blinds', use: both(async (a, b) => {
      grab(); const o = [['Open them wide', 6, 1, 'open', 'Hello, day. Come and sit on the bed.'], ['Just a few stripes', 36, .5, 'stripes', 'Now the wall is wearing its good pyjamas.'], ['Shut the world out', 74, 0, 'shut', 'It will still be there. It is very reliable.']], i = await G.ui.choose(o.map(q => q[0]), 'How much morning?'), q = o[i]; if (!q) return;
      act(a, 'reach', { target: wp, secs: 1.4 }); await G.wait(.35); snd('cloth', wp, .5); wantTilt = q[1] * PI / 180; want = q[2]; await G.wait(1.6); snd('click', wp, .4); did('blinds', q[3]); await say(b, q[4]); }) });

    // ---- the closet: a scarf to try, a jumper that never made it to the shelf
    const hung = N('scarf_hung'), worn = N('scarf_worn'), heap = N('jumper_heap'), fold = N('jumper_fold'), sw = N('sweater'); let on = null, tidy = false, sway = 0, hold = 0, turned = 0; show(worn, false); show(fold, false); if (worn) { worn.scale.setScalar(1); worn.frustumCulled = false; const ss = G.showSelf; G.showSelf = v => { ss(v); if (on) worn.visible = v || !(G.view.first > .5 && on === G.me); }; }   // around your own neck it would fill the view: others and the mirrors see it
    const NECK = { him: [1.08, -.040, .012], her: [.94, -.034, .010] }, wq = new T.Quaternion(), wp2 = V(), qb = new T.Quaternion();
    const put = w => { if (!worn) return; on = w; if (!w) { show(worn, false); show(hung, true); return; } show(hung, false); const bone = w.b.spine01 ?? w.b.neck02, [k, dy, dz] = NECK[w.id];
      // the chest's turn away from how it was built, so the scarf sits right whatever they are doing
      w.man.updateMatrixWorld(true); wq.identity(); for (let p = bone; p && p !== w.man; p = p.parent) wq.premultiply(w.base[p.name]?.q ?? p.quaternion); wq.invert().premultiply(bone.getWorldQuaternion(qb));
      (w.b.neck01 ?? bone).getWorldPosition(wp2); worn.removeFromParent(); G.scene.add(worn); worn.position.set(0, dy, dz).applyQuaternion(wq).add(wp2); worn.quaternion.copy(wq); worn.scale.setScalar(k * (w.k ?? 1)); worn.updateMatrixWorld(true); bone.updateWorldMatrix(true, false); bone.attach(worn); show(worn, true); };
    const cl = at(-5.95, 1.42, -2.14), rack = new T.Mesh(new T.BoxGeometry(.84, 1.9, .5), new T.MeshBasicMaterial()); rack.position.set(-5.95, 1.15, -1.98); rack.visible = false; rack.name = 'closet_noshadow'; part.root.add(rack); const lift = V(), lines = { him: 'I look like someone who owns a boat.', her: 'Teal. The colour of being right.' };
    G.interact.add({ id: 'closet', at: cl, object: hung?.parent ?? part.root, pick: rack, r: 1.9, first: .15, when: here, label: 'The closet', use: both(async (a, b) => {
      const o = []; if (on) o.push([on === a ? 'Hang your scarf back' : `Take back ${on.name}’s scarf`, 'back']); else o.push(['Try the teal scarf', 'me'], [`Wrap ${b.name} in it`, 'you']); o.push(tidy ? ['Hold up the stripy sweater', 'stripes'] : ['Fold the dropped jumper', 'fold']); const i = await G.ui.choose(o.map(q => q[0])), k = o[i]?.[1]; if (!k) return; const p = at(-6.2, 1.4, -2.3); did('closet', k);
      if (k === 'me' || k === 'you') { const w = k === 'me' ? a : b; act(a, 'reach', { target: p, secs: 1.1 }); snd('cloth', p); await G.wait(.7); if (k === 'you') { await walk(b, -6.35, -3.15, -.4); act(a, 'hug', { target: b, secs: 1.6 }); await G.wait(.7); } put(w); snd('cloth', w.pos.clone(), .8); await say(w, lines[w === G.him ? 'him' : 'her']); await say(w === a ? b : a, w === a ? 'Go and look in the gold mirror.' : 'Warm neck, warm heart. It is medical.'); }
      else if (k === 'back') { act(a, 'reach', { target: p, secs: 1.1 }); await G.wait(.6); put(null); snd('cloth', p); await say(b, 'It will wait on its hook.'); }
      else if (k === 'fold') { const h0 = heap.position.clone(), c = at(-5.35, 1.3, -1.95).sub(at(0, 0, 0)); act(a, 'reach', { target: at(-5.9, .3, -2.5), secs: 1 }); snd('cloth', at(-5.9, .3, -2.5)); await ease(.9, t => { heap.position.lerpVectors(h0, V(-5.75, 1.12, -2.42), t); heap.scale.set(1 - .45 * t, 1 + .7 * t, 1 - .5 * t); }); await ease(.6, t => { heap.scale.set(.55 - .2 * t, max(.05, 1.7 * (1 - t)), .5); heap.position.set(-5.75 + .4 * t, 1.12 + .36 * t, -2.42 + .4 * t); }); show(heap, false); show(fold, true); tidy = true; snd('cloth', cl, .6); await ease(.35, t => fold.scale.set(1, 1.5 - .5 * t, 1)); await say(b, 'Folded. Who are you, and where is my partner?'); }
      else if (sw) { const r0 = sw.position.clone(), q0 = sw.rotation.y; act(a, 'reach', { target: at(-5.9, 1.5, -2.2), secs: 1.2 }); snd('cloth', p); lookAt(at(-5.9, 1.4, -2.2), .5); await G.wait(.35); const e = G.cam.position; sway = .5;
        lift.set(e.x - H.HOME.x + sin(G.c.yaw) * .62, max(1.42, e.y - H.FLOOR - .12), e.z - H.HOME.z + cos(G.c.yaw) * .62); hold = 1; const face_ = wrap(G.c.yaw + PI - (180 - 64) * PI / 180); await ease(.8, (k, t) => { sw.position.lerpVectors(r0, lift, k); sw.position.z -= .16 * sin(PI * t); turned = face_ * k; }); act(a, 'reach', { target: H.group.localToWorld(lift.clone()), secs: 2.4 }); sway = .8; say(b, pick(['Every colour we ever argued about, in one sweater.', 'That one is not clothing. It is a weather forecast.'])); await G.wait(2.4); await ease(.8, (k, t) => { sw.position.lerpVectors(lift, r0, k); sw.position.z -= .16 * sin(PI * t); turned = face_ * (1 - k); }); sw.position.copy(r0); turned = 0; hold = 0; sway = .5; snd('cloth', p, .6); } }) });

    // ---- small life: butterflies turning, a hanger that swings, the clock's glow
    const gar = N('garland'); let ruffle = 0; const gp = at(-7.76, 1.7, -1.9);
    return { update(dt) {
      const t = G.time, near = G.me.pos.distanceToSquared(gp) < 1.6 && G.me.speed > .3 ? 1 : 0; ruffle += (near - ruffle) * (1 - exp(-(near ? 3 : .7) * dt)); if (gar) gar.rotation.set((.010 + .05 * ruffle) * sin(t * 1.3) * calm, .05 * sin(t * .31) * calm, (.012 + .05 * ruffle) * sin(t * 1.05 + 1) * calm);
      if (sw) { sway *= exp(-dt * .8); sw.rotation.y = turned + .5 * sway * sin(t * 4.2) * calm; sw.rotation.z = .05 * sway * sin(t * 3.1) * calm; }
      if (ck) { tick += dt; const s = ring * calm; ck.position.set(cp.x + .0035 * s * sin(tick * 71), cp.y + .003 * s * abs(sin(tick * 53)), cp.z + .0035 * s * sin(tick * 63)); if (face) { face.position.copy(ck.position).sub(cp).add(fp); const w = glow < 0 ? .05 : .8 + ring * .9 * (sin(tick * 9) > 0 ? 1 : 0); face.material.emissiveIntensity += (w - face.material.emissiveIntensity) * (1 - exp(-12 * dt)); } }
      if (wantTilt !== null) { let busy = false; for (const w of wins) { const g = w.sign * wantTilt, d = g - w.now; if (abs(d) < .002) continue; busy = true; turn(w, w.now + max(-dt * 1.1, min(dt * 1.1, d))); } if (!busy) wantTilt = null; }
      if (abs(want - light) > .002) { light += (want - light) * (1 - exp(-2.4 * dt)); lamp.intensity = 3.2 * light; beam.material.opacity = .62 * light; beam.visible = light > .01; }
    } };
  }
};
