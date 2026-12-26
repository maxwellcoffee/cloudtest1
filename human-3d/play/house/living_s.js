// South half of the living room: the orange couch, the cards on the table, the harp, the recliner, the cabinet, the sheepskin.
import { applyWind, leafWeights } from '../wind.js';
import { fur, strands } from './fur.js';
import { kit, pick, wrap } from './kit.js';
const { sin, cos, PI, exp, min, max, abs, hypot, sqrt } = Math, W = -PI / 2, CX = 1.36, CZ = 2.54, CA = 112 * PI / 180;
export default {
  colliders: [
    { x: 6.07, z: -.80, w: .84, d: 3.66, h: .42 }, { x: 3.72, z: -.55, w: .48, d: 1.18, h: .37 }, { x: 5.30, z: .62, w: .54, d: .80, h: .36 }, { x: 5.20, z: -.58, w: .66, d: .84, h: .40 },
    { x: 5.30, z: -2.42, r: .17, h: .3 }, { x: 3.48, z: 2.30, r: .36, h: .9 }, { x: 6.18, z: 2.62, w: .52, d: .52, h: .5 }, { x: CX, z: CZ, w: .76, d: .84, ry: CA, h: 1.1 }, { x: .30, z: 2.02, w: .46, d: .82, h: .46 },
    { x: 3.12, z: 2.88, r: .20, h: 1.1 }, { x: 4.07, z: 3.22, w: .64, d: .16, h: .6 }, { x: 2.0, z: 3.2, w: .8, d: .24, h: .28 }, { x: 4.70, z: 3.20, w: .72, d: .20, h: .34 }, { x: .18, z: .13, w: .20, d: .28, h: 1.2 }, { x: .18, z: -.62, w: .18, d: .9, h: 2 }
  ],
  setup(G, part) {
    const K = kit(G, part, 'living'), { at, node: N, did, snd, glide: ease, cap: until, both } = K, T = G.THREE, H = G.house, V = (x, y, z) => new T.Vector3(x, y, z), first = () => G.view.first > .5;
    const say = (who, text) => K.say(text, who), act = (w, n, o) => Promise.resolve(G.moves.act(w, n, o)).catch(() => {});
    G.addUpdate(K.step);
    const view = (yaw, pitch, secs = .6) => K.turn(yaw, pitch, secs), lookAt = (x, y, z, secs) => K.look(at(x, y, z), secs), walk = (w, x, z, yaw) => K.walk(w, x, z, yaw);
    const mate = () => G.other;
    const sit = (w, x, y, z, yaw, style) => { const p = at(x, y, z); return until(G.moves.sit(w, { x: p.x, y: p.y, z: p.z, yaw, style }), 3); };
    const up = (...ws) => Promise.all(ws.map(w => until(G.moves.stand(w), 2.5)));

    // ---- their own eyes: sitting, lying or leaning, the view rides on the eyes
    const lens = K.ride({ tilt: true, on: () => lens.on === true }), { eye, drive } = lens;
    G.addUpdate(() => { if (lens.on && !G.driveCam && G.view.first > .99 && G.mode !== 'fight') G.driveCam = drive; });

    // ---- what moves.js has no pose for: leaning back in the recliner, and leaning on someone beside you
    const poses = new Map(), AX = V(1, 0, 0), AZ = V(0, 0, 1);
    const pose = w => { let p = poses.get(w); if (p) return p; poses.set(w, p = { rec: 0, lean: 0, tilt: 0 }); const b = w.before, o = w.overlay;
      w.before = (q, dt) => { b?.(q, dt); const r = p.rec, k = w.k; if (abs(p.lean) > 1e-3) { w.body[0] -= .10 * p.lean; w.body[4] += .16 * p.lean; } if (r < 1e-3) return;
        w.body[3] -= .25 * r; w.body[1] += .012 * r; w.body[2] += .02 * r; const hip = .47 + .092 * k; for (const n of 'LR') { const l = w.leg[n], D = (l.a + l.b) * .95, y = .385, z = .13 * k + sqrt(D * D - (hip - y) ** 2); l.ov.p.set(l.sg * .085 * k, y + .10 * sin(r * PI) * .5, z); l.ov.q.setFromAxisAngle(AX, -.85); l.ov.w = r; l.pole.set(l.sg * .12, 1, .35); l.pw = max(l.pw, .8 * r); } };
      w.overlay = (q, dt, ly, lp) => { if (p.rec > 1e-3) { w.add('spine04', AX, -.09 * p.rec); w.add('spine03', AX, -.08 * p.rec); } if (abs(p.lean) > 1e-3) { w.add('spine04', AZ, .32 * p.lean); w.add('spine03', AZ, .32 * p.lean); w.add('spine02', AZ, .20 * p.lean); } o?.(q, dt, ly, lp); if (abs(p.tilt) > 1e-3) { w.add('neck02', AZ, .4 * p.tilt); w.add('head', AZ, .6 * p.tilt); } }; return p; };
    const leanTo = (w, o, k, secs = 1) => { const p = pose(w), a = p.lean, t = p.tilt, sg = sin(w.yaw) * (o.pos.z - w.pos.z) - cos(w.yaw) * (o.pos.x - w.pos.x) > 0 ? 1 : -1, L = k * sg; const A = V(), B = V(); return ease(secs, u => { const more = abs(L) > abs(a), near = more && eye(w, A) && eye(o, B) ? A.distanceTo(B) : 9; if (near < .205) return; p.lean = a + (L - a) * u; p.tilt = t + (L * .45 - t) * u; if (w === G.me) lens.roll = -.45 * p.lean; }); };

    part.root.traverse(o => { const m = o.material; if (!m || m.userData.done) return; m.userData.done = 1; if (/^clear/.test(m.name)) m.depthWrite = false; if (m.name === 'filled') m.envMapIntensity = .15; });   // down and cotton give no shine back: that keeps the magenta deep
    part.root.traverse(o => { if (o.isMesh && /clear/.test(o.material?.name)) o.castShadow = false; });

    // ---- wool and plush grow here instead of in the file (fur.js); they borrow the light of the skin they stand on
    const SEAT = [6.16, 2.62];
    { const hide = n => { let m = null; N(n)?.traverse(o => { if (o.isMesh) m ??= o; }); return m; }, grown = (n, o) => { const m = hide(n); if (m) fur(G, m, { root0: part.root, name: 'fur_' + n, ...o }); };
      const under = p => { const [sx, sz] = SEAT; return p.x > sx - .285 && abs(p.z - sz) < .285; }, cx = 4.98, cz = 2.545;   // the woven seat presses the wool flat
      const swirl = (x, z) => sin(x * 5.1 + 1.7 * sin(z * 4.3)) + .7 * sin(z * 7.9 - x * 3.1 + 2);
      const locks = (n, o) => { const m = hide(n); if (m) strands(G, m, { root0: part.root, name: 'hair_' + n, ...o }); };
      // the sheepskin: long creamy wool in locks of different length, dark down at the roots. A low dense pile below, single hairs above
      const skin = (p, n, f) => { const x = (p.x - cx) / .93, z = (p.z - cz) / .50, r = min(1.1, hypot(x, z * .9)), a = swirl(p.x, p.z) * 2.2 + 2.4 * sin(p.x * 13 + 3 * sin(p.z * 11)); f.x = f.x * .7 + x * (.12 + .8 * r ** 6) + .62 * cos(a); f.z = f.z * .7 + z * (.12 + .8 * r ** 6) + .62 * sin(a); return under(p) ? .04 : 1; };
      grown('sheepskin', { len: .058, layers: 12, tuft: .024, lift: .74, lean: .9, grav: .25, gap: .9, wave: .016, tip: [214, 194, 154], root: [120, 98, 66], stain: [196, 170, 118], from: [.6, .3, -.5], comb: skin });
      locks('sheepskin', { n: 20000, per: 15, len: .088, vary: .42, spread: .017, width: .0015, seg: 4, curl: .011, lift: .60, lean: .95, grav: .30, pull: .72, stray: .10, tip: [247, 232, 200], root: [140, 114, 76], stain: [226, 200, 148], comb: skin, floor: .012 });
      // the shaggy cushion: long messy hair, falling from a crown in the middle and hanging over its sides
      const shag = (p, n, f) => { const x = p.x - 5.26, z = p.z - .50, r = hypot(x, z) + .02, e = min(1, r / .22), a = swirl(p.x * 1.6, p.z * 1.6) * 1.4 + 1.8 * sin(p.x * 19 + p.z * 13); f.x += x / r * (.15 + .85 * e) + .55 * (1 - .55 * e) * cos(a); f.z += z / r * (.15 + .85 * e) + .55 * (1 - .55 * e) * sin(a); return 1; };
      grown('shag', { len: .055, layers: 12, tuft: .028, lift: .60, lean: 1.0, grav: .45, gap: .8, wave: .014, tip: [250, 244, 224], root: [168, 150, 116], stain: [238, 226, 190], from: [.6, .3, -.5], comb: shag });
      locks('shag', { n: 13000, per: 18, len: .125, vary: .38, spread: .018, width: .0022, seg: 6, curl: .013, lift: .42, lean: .85, grav: .95, pull: .78, stray: .05, bright: 1.16, tip: [255, 254, 246], root: [190, 172, 138], stain: [246, 236, 206], comb: shag, floor: .035 });
      grown('seatfur', { len: .050, layers: 16, tuft: .026, lift: .8, lean: .7, grav: .4, tip: [226, 212, 182], root: [146, 124, 92] });
      // the plush throw on the yellow chair: short thick nap, one warm tone
      grown('chairthrow', { len: .014, layers: 9, tuft: .011, lift: .95, lean: .45, grav: .30, gap: .22, wave: .006, hair: .6, uneven: .30, hide: .9, dark: .80, tip: [240, 231, 214], root: [216, 205, 185], stain: [232, 222, 203], from: [-.5, .6, -.4] }); }

    // the woven panel hangs on the front door and swings with it
    const cloth = N('door_textile'); let tries = 0; const hang = () => { const d = H.parts.shell?.node('front_door'); if (!cloth || !d) return tries++ < 5; H.group.updateMatrixWorld(true); const r = d.rotation.y; d.rotation.y = d.userData.rest ?? 0; d.updateMatrixWorld(true); d.attach(cloth); d.rotation.y = r; return false; };
    if (hang()) { const off = G.on('part', () => { if (!hang()) off(); }); }

    const n = 36, pos = new Float32Array(n * 3).fill(-99), life = new Float32Array(n), geo = new T.BufferGeometry(); geo.setAttribute('position', new T.BufferAttribute(pos, 3)); const cv = Object.assign(document.createElement('canvas'), { width: 32, height: 32 }), cx = cv.getContext('2d'), gr = cx.createRadialGradient(16, 16, 0, 16, 16, 16); gr.addColorStop(0, '#fff'); gr.addColorStop(.35, '#fffa'); gr.addColorStop(1, '#fff0'); cx.fillStyle = gr; cx.fillRect(0, 0, 32, 32);
    const motes = new T.Points(geo, new T.PointsMaterial({ map: new T.CanvasTexture(cv), color: 0xffd79a, size: .034, transparent: true, opacity: 0, depthWrite: false, blending: T.AdditiveBlending })); motes.frustumCulled = false; motes.visible = false; part.root.add(motes); let mk = 0;
    const spark = (x, y, z) => { life[mk] = 1; pos.set([x, y, z], mk * 3); mk = (mk + 1) % n; motes.visible = true; };

    // ---- the couch, together
    G.interact.add({ id: 'couch', at: at(5.60, .55, -1.68), r: 2.2, first: .30, label: 'Sit together', use: both(async () => {
      const a = G.me, b = mate(); try {
        await Promise.all([walk(a, 5.36, -1.40, W), walk(b, 5.34, -1.96, W)]); snd('cloth', at(5.9, .4, -1.7)); lens.on = true; await Promise.all([sit(a, 5.93, .42, -1.44, W, 'chair'), sit(b, 5.93, .42, -1.87, W, 'chair'), view(W, .06, 1.2)]); did('couch');
        await say(b, pick(['Five minutes. Then we can be useful again.', 'Best seat in the desert.', 'You take the good cushion. I insist.']));
        for (let k = 0; k < 4; k++) { const i = await G.ui.choose(['Lean on them', 'Say one good thing', 'Get up']); if (i === 0) { snd('cloth', at(5.9, .5, -1.7), .6); const r = act(b, 'reach', { target: at(5.70, .60, -1.60), secs: 5.4 }); await Promise.all([leanTo(a, b, a === G.him ? .22 : .28, 1.3), leanTo(b, a, .03, 1.5), view(W - .46, .34, 1.4)]); await say(b, pick(['Mmm. Stay there.', 'I can hear your heart. It is not in a hurry.'])); await until(r, 2); did('couch', 'lean'); await Promise.all([leanTo(a, b, 0, 1), leanTo(b, a, 0, 1), view(W, .06, 1)]); } else if (i === 1) { const L = pick([['You made tea before I asked. I noticed.', 'I was hoping you would.'], ['I like who I am when I am next to you.', 'Say that again, slower.'], ['You laughed in your sleep last night.', 'It must have been a good one.']]); { const h = V(), e = V(), see = eye(a, h) && eye(b, e); view(W - (a === G.him ? 1.14 : .98), see ? max(-.2, min(.3, (h.y - e.y) * 1.1)) : .03, .9); if (see) act(b, 'look', { target: h.add(V(-.32, 0, 0)), secs: 5 }); } await say(a, L[0]); await say(b, L[1]); view(W, .06); did('couch', 'good'); } else break; }
      } finally { for (const w of [a, b]) { const p = poses.get(w); if (p) p.lean = p.tilt = 0; } lens.roll = 0; lens.on = false; await up(a, b); } }) });

    const pil = N('pillow'), home = pil && { p: pil.position.clone(), q: pil.quaternion.clone() }; let puff = 0;
    async function toss(from, to, secs, high = .35) { const a = from.clone(), b = to.clone(), s = pil.rotation.clone(); snd('cloth', pil.getWorldPosition(V())); await ease(secs, k => { k = Math.asin(2 * k - 1) / PI + .5; pil.position.lerpVectors(a, b, k); pil.position.y += high * 4 * k * (1 - k); pil.rotation.set(s.x + k * 5.5, s.y + k * 2, s.z + k * 3); }); }
    const local = v => part.root.worldToLocal(v.clone());
    const spin = (q0, secs, f) => ease(secs, k => { f(k); pil.quaternion.slerpQuaternions(q0, home.q, k); });
    pil && G.interact.add({ id: 'pillow', object: pil, r: 1.8, label: 'Cushion', use: both(async () => {
      const a = G.me, b = mate(), i = await G.ui.choose([`Throw it at ${b.name}`, 'Fluff it up']); if (i < 0) return;
      if (i === 1) { lens.on = true; lookAt(6.02, .46, .36, .45); await G.wait(.3); const p = at(6.02, .50, .36), d = p.clone().sub(a.pos).setY(0).normalize(); act(a, 'reach', { target: p.addScaledVector(d, -.22), secs: 1.5 }); await G.wait(.35); snd('cloth', pil.getWorldPosition(V())); await ease(1.3, k => { puff = sin(k * PI * 4) * (1 - k); pil.scale.set(1 - .08 * puff, 1 + .35 * puff, 1 - .08 * puff); pil.position.y = home.p.y + .06 * abs(puff); }); pil.scale.set(1, 1, 1); pil.position.copy(home.p); lens.on = false; did('pillow', 'fluff'); return say(b, 'Professional. Hotel quality.'); }
      const from = (w, o, up, far) => { const d = o.pos.clone().sub(w.pos).setY(0).normalize(); return local(w.pos.clone().addScaledVector(d, far).setY(H.FLOOR + up * w.k)); }, ahead = (w, o, secs) => act(w, 'reach', { target: part.root.localToWorld(from(w, o, 1.12, .46)), secs }), follow = secs => { let t = 0;
        return new Promise(done => { const u = dt => { t += dt; const q = pil.getWorldPosition(V()).sub(G.cam.position), e = 1 - exp(-9 * dt), h = hypot(q.x, q.z); if (h > .2) { G.c.yaw = wrap(G.c.yaw + wrap(Math.atan2(q.x, q.z) - G.c.yaw) * e); G.c.pitch += (min(.55, max(-.5, -Math.atan2(q.y, h) - .05)) - G.c.pitch) * e; } if (t >= secs) { K.jobs.delete(u); done(); } }; K.jobs.add(u); }); };
      try { const go = walk(b, 3.86, 1.52, PI / 2); lookAt(6.02, .5, .36, .4); await walk(a, 5.50, 1.28, 2.2); act(a, 'reach', { target: at(5.95, .62, .42), secs: 1 }); await G.wait(.3); let p0 = pil.position.clone(); snd('cloth', at(6, .5, .4)); await ease(.5, k => { pil.position.lerpVectors(p0, local(at(5.72, .95, .72)), k); }); await until(go, 3.5);
        const face = Math.atan2(b.pos.x - a.pos.x, b.pos.z - a.pos.z); walk(a, 5.50, 1.28, face); walk(b, 3.86, 1.52, face + PI); p0 = pil.position.clone(); view(face, .14, .7); ahead(a, b, 2.0); await ease(.75, k => { pil.position.lerpVectors(p0, from(a, b, 1.14, .50), k); }); await G.wait(.25); p0 = pil.position.clone(); await ease(.22, k => { pil.position.copy(p0); pil.position.y += .10 * k; pil.position.x += .10 * k; });
        follow(1.7); await toss(pil.position, from(b, a, 1.18, .24), .62, .30); snd('bounce', b.pos.clone(), .5); G.moves.flinch(b, V(b.pos.x - a.pos.x, 0, b.pos.z - a.pos.z)); const fl = from(b, a, 0, .46); fl.y = .10; await toss(pil.position, fl, .42, .10); snd('cloth', b.pos.clone()); await say(b, b === G.him ? 'Oh. It is on.' : 'Brave. Very brave.');
        act(b, 'reach', { target: part.root.localToWorld(fl.clone()), secs: 1.2 }); await G.wait(.5); p0 = pil.position.clone(); follow(2.1); await ease(.6, k => { pil.position.lerpVectors(p0, from(b, a, 1.12, .48), k); }); ahead(b, a, 1.1); await G.wait(.3); await toss(pil.position, from(a, b, 1.10, .36), .62, .30); snd('bounce', a.pos.clone(), .5); G.moves.flinch(a, V(a.pos.x - b.pos.x, 0, a.pos.z - b.pos.z)); const f2 = from(a, b, 0, .55); f2.y = .10; toss(pil.position, f2, .4, .06); await say(a, 'Truce! Truce.'); did('pillow', 'throw');
      } finally { const p = pil.position.clone(); lookAt(6.02, .5, .36, .6); await spin(pil.quaternion.clone(), .8, k => { pil.position.lerpVectors(p, home.p, k); pil.position.y += .30 * 4 * k * (1 - k); }); pil.position.copy(home.p); pil.quaternion.copy(home.q); snd('cloth', at(6, .5, .4)); } }) });

    const FACES = [['The Sun', 'You are allowed to take up room.', 'sun'], ['The Boat', 'You do not have to steer every wave.', 'boat'], ['The Moon', 'Rest is part of the work.', 'moon'], ['The Heart', 'Say the tender thing first.', 'heart'], ['The Flower', 'Grow slowly. Nobody is timing you.', 'flower']], faces = FACES.map((_, k) => N('face' + (k + 3))); faces.forEach(f => { if (f) { f.visible = false; f.scale.setScalar(1); } }); let last = -1, kept = null; const deck = V(3.70, .40, -.63), stand = V(3.80, .39, -.18), inv = new T.Quaternion(), eu = new T.Euler(), q = new T.Quaternion(), p = V(), f = V();
    const face = (c, k, from) => { G.cam.getWorldDirection(f); p.copy(G.cam.position).addScaledVector(f, first() ? .40 : 1.6); part.root.worldToLocal(p); p.y -= .02; c.position.lerpVectors(from, p, k); q.copy(G.cam.quaternion); inv.setFromEuler(eu.set(-PI / 2, 0, .3)); c.quaternion.slerpQuaternions(inv, q, k); };
    N('cardpick') && G.interact.add({ id: 'cards', object: N('cardpick'), r: 1.8, label: 'Draw a card', use: both(async () => {
      const b = mate(); lookAt(3.7, .45, -.6, .5); act(G.me, 'reach', { target: at(3.7, .4, -.63), secs: 1 }); for (let k = 0; k < 3; k++) {
        let i; do i = Math.floor(Math.random() * 5); while (i === last || (kept === i)); last = i; const c = faces[i]; if (!c) return; c.visible = true; snd('page', at(3.7, .4, -.63)); await ease(.9, t => face(c, t, deck)); let hold = true; const keep = () => { if (hold) face(c, 1, deck); else K.jobs.delete(keep); }; K.jobs.add(keep);
        await say(null, FACES[i][0] + '. ' + FACES[i][1]); did('cards', FACES[i][2]); const w = await G.ui.choose(['Keep it on the table', `Give it to ${b.name}`, 'Draw another'], 'Whose card is this?'); hold = false; K.jobs.delete(keep); const from = c.position.clone(), q0 = c.quaternion.clone();
        if (w === 0 || w < 0) { if (kept !== null && kept !== i && faces[kept]) faces[kept].visible = false; kept = i; const q1 = new T.Quaternion().setFromEuler(new T.Euler(-.28, -PI / 2 - .25, 0, 'YXZ')); await ease(.8, t => { c.position.lerpVectors(from, stand, t); c.quaternion.slerpQuaternions(q0, q1, t); }); did('cards', 'keep'); return say(b, 'Good. It can watch the tea.'); }
        if (w === 1) { const h = part.root.worldToLocal(b.pos.clone().setY(H.FLOOR + 1.15)); act(b, 'reach', { target: c.getWorldPosition(V()), secs: 1.2 }); await ease(.9, t => { c.position.lerpVectors(from, h, t); c.scale.setScalar(1 - .5 * t); }); c.visible = false; c.scale.setScalar(1); did('cards', 'give'); return say(b, pick(['For me? I will keep it in my pocket today.', 'You always pull the right one.'])); }
        await ease(.5, t => { c.position.lerpVectors(from, deck, t); }); c.visible = false; }
      return say(b, 'The deck says: enough questions, have a biscuit.'); }) });

    // ---- the lap harp
    const st = N('harp_strings'); let ring = 0;
    const pluck = () => { ring = 1; const x = 4.98 - Math.random() * .55; spark(x, .12 + Math.random() * .1, 3.18); };
    N('harp') && G.interact.add({ id: 'lapharp', object: N('harp'), r: 2.0, label: 'Play the harp', use: both(async () => {
      const a = G.me, b = mate(), i = await G.ui.choose(['Something slow', 'Something bright', `Listen to ${b.name} play`]), w = i === 2 ? b : a, o = w === a ? b : a; try {
        const near = walk(o, 5.62, 2.40, -1.5); await walk(w, 4.72, 2.72, 0); lens.on = true; await until(near, 1); await Promise.all([sit(w, 4.72, .03, 2.74, 0, 'floor'), sit(o, 5.52, .06, 2.80, -1.45, 'floor'), G.wait(.7).then(() => w === a ? (lens.down = .36, view(.10, .80, 1.4)) : lookAt(4.70, .42, 3.02, 1))]); until(act(w, 'strum', { target: at(4.75, .2, 3.2), secs: 6 }), 7); const notes = i === 1 ? 14 : 9, gap = i === 1 ? .36 : .62; for (let k = 0; k < notes; k++) { snd('harp', at(4.75, .25, 3.2), .55 + .25 * Math.random()); pluck(); if (i === 1 || k % 3 === 0) pluck(); await G.wait(gap * (k % 4 === 3 ? 1.5 : 1)); }
        did('lapharp', ['slow', 'bright', 'listen'][i] ?? 'slow'); await say(i === 2 ? w : o, i === 1 ? 'My feet want to dance and I am sitting on them.' : i === 2 ? 'That one was for you.' : pick(['The whole room just let its shoulders down.', 'Play that one when I cannot sleep.']));
      } finally { lens.down = 0; view(G.c.yaw, .12, 1); lens.on = false; await up(a, b); } }) });

    const rb = N('recl_back'), rf = N('recl_foot'), ang = CA, axle = V(cos(ang), 0, -sin(ang)); let rec = 0, want = 0; const q0 = rb?.quaternion.clone(), f0 = rf?.quaternion.clone(), qq = new T.Quaternion();
    let sitter = null; rb && G.interact.add({ id: 'recliner', object: N('recl_seat') ?? rb, r: 2.4, first: .20, label: 'Recliner', use: both(async () => {
      const a = G.me, b = mate(), fx = sin(ang), fz = cos(ang); let beside = false; try {
        const other = walk(b, CX + fx * 1.35 + .35, CZ + fz * 1.35, ang + PI); await walk(a, CX + fx * .72, CZ + fz * .72, ang); snd('creak', at(CX, .5, CZ), .5); lens.on = true; await Promise.all([sit(a, CX - fx * .02, .47, CZ - fz * .02, ang, 'lounge'), view(ang, .02, 1.2)]); pose(a); sitter = a; await until(other, 1); did('recliner');
        for (let k = 0; k < 5; k++) { const i = await G.ui.choose([want ? 'Sit up a little' : 'Pull the lever', `Call ${b.name} over`, 'Get up']); if (i === 0) { want = want ? 0 : 1; snd('creak', at(CX, .5, CZ)); await view(ang, want ? -.24 : .02, 1.5); if (want) await say(a, pick(['There goes my afternoon.', 'I live here now. Forward my mail.'])); }
          else if (i === 1) { view(ang + .55, want ? -.12 : .0, 1.2); if (!beside) { await walk(b, CX + cos(ang) * .61 + fx * .357, CZ - sin(ang) * .61 + fz * .357, ang - 2.05); beside = true; } const t = CX - fx * (want ? .30 : .20); const r = act(b, 'reach', { target: at(t - cos(ang) * -.16, want ? .98 : 1.06, CZ - fz * (want ? .30 : .20) - sin(ang) * .16), secs: 3.4 }); await view(ang + .95, want ? -.36 : -.26, .9); await say(b, 'There is room for one and a half. I checked.'); await until(r, 2); did('recliner', 'call'); await view(ang, want ? -.24 : .02, .8); } else break; }
      } finally { want = 0; if (rec > .1) await G.wait(.7); const p = poses.get(a); if (p) { const r0 = p.rec; sitter = null; await ease(.35, k => { p.rec = r0 * (1 - k); }); p.rec = 0; } sitter = null; view(ang, .04, .8); lens.on = false; await up(a); } }) });

    // ---- the glass cabinet
    const d1 = N('cab_door'), d2 = N('cab_door2'), lady = N('lady'), fan = N('fan'), orn = N('orn_a'); let light = null;
    { const M = new Map(); for (const o of [d1, d2, N('cab_frame')]) o?.traverse(q => { if (!q.isMesh || q.material.name !== 'paint') return; let m = M.get(q.material); if (!m) { m = q.material.clone(); m.onBeforeCompile = q.material.onBeforeCompile; m.customProgramCacheKey = q.material.customProgramCacheKey; m.userData = { ...q.material.userData }; m.color.multiplyScalar(1.6); M.set(q.material, m); } q.material = m; }); }   // fresh white enamel: brighter than the wall round it, as in the room
    d1 && G.interact.add({ id: 'cabinet', at: at(.20, 1.62, 2.3), r: 1.9, label: 'Cabinet', use: both(async () => {
      const b = mate(), i = await G.ui.choose(['The porcelain lady', 'The folding fan', 'The little candle tree']), left = i === 1, door = left ? d2 : d1, dir = left ? -1 : 1; if (i < 0) return; const thing = [lady, fan, orn][i], a = G.me; if (!door || !thing) return; const back_ = () => walk(a, 1.30, 1.98, W), see = (s = .5) => lookAt(i === 1 ? .55 : .30, i === 0 ? 1.68 : i === 1 ? 1.36 : 1.92, i === 1 ? 2.50 : 2.15, s);
      await back_(); see(.7); snd('creak', at(.2, 1.6, 2.3), .6); await ease(.9, k => { door.rotation.y = dir * 1.95 * k; });   // the door swings past before anyone steps in
      if (i !== 1) await walk(a, .92, 2.02, W); see(); act(a, 'reach', { target: thing.getWorldPosition(V()).add(V(.16, 0, 0)), secs: 2 }); await G.wait(.35); const p0 = thing.position.clone(), r0 = thing.rotation.clone(), out = i === 1 ? V(.52, .02, -.30) : V(.24, .02, 0); if (i !== 1) await ease(.8, k => { thing.position.copy(p0).addScaledVector(out, k); });
      if (i === 0) { light ??= Object.assign(new T.PointLight(0xffe2b0, 0, 2.2, 2), {}); part.root.add(light); light.position.copy(thing.position).add(V(.22, .2, 0)); snd('bowl', at(.3, 1.6, 2.2), .7); const s = ease(2.6, k => { light.intensity = 1.3 * sin(k * PI); thing.rotation.y = r0.y + k * PI * 2; }); await say(b, 'She has watched over every home we have had.'); await s; await say(a, 'Then she has seen us burn a lot of rice.'); light.intensity = 0; }
      if (i === 1) { await ease(.5, k => { thing.position.copy(p0).addScaledVector(out, k); }); snd('cloth', at(.3, 1.4, 2.9)); await ease(1.8, k => { thing.rotation.z = sin(k * PI * 6) * .38 * (1 - k * .4); thing.rotation.y = sin(k * PI * 6 + .6) * .3; }); thing.rotation.copy(r0); await say(b, 'My lady, the desert is most warm today.'); }
      if (i === 2) { snd('chime', at(.3, 1.9, 2.2)); for (let k = 0; k < 10; k++) spark(.40 + Math.random() * .06, 1.92 + Math.random() * .12, 2.05 + Math.random() * .2); await ease(2.2, k => { thing.rotation.y = r0.y + k * PI * 2; }); await say(b, 'One small light for each year. We need a bigger tree.'); }
      did('cabinet', ['lady', 'fan', 'tree'][i]); const p1 = thing.position.clone(); await ease(.7, k => { thing.position.lerpVectors(p1, p0, k); }); thing.rotation.copy(r0); await back_(); await ease(.8, k => { door.rotation.y = dir * 1.95 * (1 - k); }); snd('click', at(.2, 1.6, 2.3), .5); }) });

    // ---- the big sheepskin
    N('sheepskin') && G.interact.add({ id: 'sheepskin', object: N('sheepskin'), r: 1.9, label: 'Lie down', use: both(async () => {
      const a = G.me, b = mate(); try {
        // the far one lies down first, so nobody climbs over anybody
        const near = walk(a, 4.98, 1.55, 0); await walk(b, 5.08, 2.02, 0); snd('cloth', at(5.2, .1, 2.8)); const down = sit(b, 5.05, .06, 2.82, W, 'lie'); await until(near, 1); lookAt(5.2, .3, 2.75, .8); await until(down, 3.2); await walk(a, 4.98, 1.70, 0); snd('cloth', at(5.1, .1, 2.4)); lens.on = true; await Promise.all([sit(a, a === G.him ? 5.03 : 4.96, .06, 2.27, W, 'lie'), G.wait(.9).then(() => view(W, -.88, 1.6))]); did('sheepskin');
        const talk = [['The ceiling has a cloud shaped like a sloth.', 'That is a water stain. A lovely one.'], ['If I fall asleep here, leave me.', 'I am not leaving. I am also asleep.'], ['Warm. Quiet. You.', 'Put that on a mug.']]; let k = Math.floor(Math.random() * 3); for (let j = 0; j < 4; j++) { const [x, y] = talk[k++ % 3]; await say(b, x); await say(a, y); if (j === 0) view(W + 1.0, -.22, 1.6); if (await G.ui.choose(['Stay a little longer', 'Get up']) !== 0) break; await view(W, -.88, 1.2); await G.wait(.6); }
      } finally { view(W, .02, 1.3); await up(a); lens.on = false; await up(b); } }) });

    const sp = st?.position.clone(); let tall = null;   // the tall plant stands beside the front door: still, until the door lets the wind in
    N('leaves')?.traverse(o => { if (o.isMesh && !tall) { o.material = o.material.clone(); leafWeights(o, [[0, -1, 0, 2.05]]); tall = applyWind(o.material, { mesh: o, bend: .012, leaf: .006, rate: [2.2, 3, 7], root: [0, -1, 0], open: 0 }); } });
    return { update(dt) {
      if (tall) tall.open = .6 * min(1, abs(G.house.parts.shell?.node('front_door')?.rotation.y ?? 0) / 1.5);
      if (rb) { const k = rec + (want - rec) * (1 - exp(-3.2 * dt)); if (abs(k - rec) > 1e-5) { rec = k; rb.quaternion.copy(q0).premultiply(qq.setFromAxisAngle(axle, -.40 * rec)); rf.quaternion.copy(f0).premultiply(qq.setFromAxisAngle(axle, -1.25 * rec)); } if (sitter) pose(sitter).rec = rec; }
      if (st && ring > .002) { ring *= exp(-2.6 * dt); st.position.z = sp.z + sin(G.time * 190) * .0022 * ring; }
      if (motes.visible) { let on = 0; for (let k = 0; k < n; k++) { if (life[k] <= 0) continue; life[k] -= dt * .45; on = max(on, life[k]); pos[k * 3 + 1] += dt * .16; pos[k * 3] += sin(G.time * 1.7 + k) * dt * .05; if (life[k] <= 0) pos[k * 3 + 1] = -99; } geo.attributes.position.needsUpdate = true; motes.material.opacity = min(.9, on * 1.4); if (on <= 0) motes.visible = false; }
    } };
  }
};
