// Trading places: the two stand face to face, one says how something was, and then goes through it as the other person.
//   await G.trade({ topic, inside })   topic: a key of topics or a head's id (else it is asked); inside: called from something that already runs in G.interact
//                                      -> { topic, end: 'hug' | 'thanks' | 'stay', alone } or null (left, or not possible now)
//   G.state.trade  { due, done, last, foe, n }   due: the partner offers it once, in the next quiet moment (partner_face.js sets it)
// Every wait can be cut short with a tap or a press, and everything can be left at any time: leaving throws LEFT through whatever waits, and the finally block of go() puts back who one was, where one looked and stood.
import * as THREE from 'three';
import { clamp, damp, ease, sat, wrap } from './num.js';
import L from './trade_words.js';
import { relief } from './relief.js';
const { sin, cos, abs, atan, atan2, tan, hypot, max, min, exp, PI, random, floor } = Math, LEFT = { left: true };
const css = `
#leave{position:fixed;z-index:3;right:max(12px,env(safe-area-inset-right));top:max(8px,env(safe-area-inset-top));min-height:44px;padding:7px 18px;border:0;border-radius:4px;background:#1a100a66;color:#fff6ea;font:500 calc(.8*clamp(16px,1.15vw + 10px,22px))/1.35 "Iowan Old Style","Palatino Linotype",Palatino,Georgia,serif;text-shadow:0 1px 2px #000c,0 0 14px #000a;opacity:0;visibility:hidden;transition:opacity .6s,visibility .6s;cursor:pointer;touch-action:manipulation}
#leave.on{opacity:.8;visibility:visible}#leave.on:hover,#leave.on:focus-visible,#leave.on:active{opacity:1;background:#b4541ed9}#leave:focus-visible{outline:2px solid #ffd9a0;outline-offset:2px}
#ui .pick.wait button{pointer-events:none}
#ui.trade .pick button{text-wrap:balance;line-height:1.3}
#ui .pick.six{grid-template-columns:1fr 1fr}#ui .pick.six button{position:relative;padding:6px 10px 14px}
#ui .pick.six i{position:absolute;left:14px;right:14px;bottom:8px;height:3px;border-radius:2px;background:linear-gradient(to right,var(--c) var(--l),#fff6ea2b var(--l))}
@media (max-height:480px){#ui .pick:has(>:nth-child(4)),#ui.trade .pick:has(>:nth-child(3)){grid-template-columns:1fr 1fr;width:min(640px,100%)}#ui.trade .pick:has(>:last-child:nth-child(3))>:last-child{grid-column:1/3}#ui.trade .pick.six:has(>:nth-child(6)){grid-template-columns:1fr 1fr 1fr}#ui.trade .low{gap:10px;bottom:max(12px,env(safe-area-inset-bottom))}#ui.trade .pick button{padding:5px 14px}#ui.trade .pick.six button{padding:4px 10px 12px}}
@media (prefers-reduced-motion:reduce){#leave{transition:none}}`;

export default function (G) {
  const { ui } = G, $ = q => document.querySelector(q); G.state ??= { ...(G.saved ?? {}) };
  const st = () => { const t = G.state.trade ??= {}; t.due ??= false; t.done ??= 0; t.last ??= null; t.n ??= {}; return t; }; st();
  document.head.append(Object.assign(document.createElement('style'), { textContent: css }));
  const out = Object.assign(document.createElement('button'), { id: 'leave', type: 'button', textContent: L.leave }); document.body.append(out); out.onclick = () => { out.blur(); leave(); };
  const talks = () => !!(G.talk && G.words && G.talk.answer);   // is there somebody who can take down one's own words?
  const voice = w => w === G.him ? 'H' : 'K';
  // the next one of a list, each used once before any comes back; 'some' gives that many of them
  const next = (key, list, by = 1) => { const n = st().n, i = n[key] ?? floor(random() * list.length); n[key] = (i + by) % list.length; return i % list.length; };
  const one = (key, list) => list[next(key, list)], some = (key, list, n = 3) => { const i = next(key, list, n); return Array.from({ length: min(n, list.length) }, (_, k) => list[(i + k) % list.length]); };

  let R = null;   // what is going on now
  const leave = () => { const r = R; if (!r || r.left || r.over || r.talking) return; r.left = true; out.classList.remove('on'); ui.hush(); if (ui.choosing) $('#ui .pick button')?.click(); };
  const check = r => { if (r.left) throw LEFT; };
  const fill = t => t.replaceAll('{me}', G.me.name).replaceAll('{o}', G.other.name).replaceAll('{was}', R?.was.name ?? G.me.name);
  const pause = (r, s) => new Promise(done => { let t = 0; const off = G.addUpdate(dt => { if ((t += dt) >= s || r.left || r.skip && t > .3) { off(); done(); } }); }).then(() => check(r));
  // k runs from 0 to 1; a tap makes it hurry. firm: not even leaving stops it
  const over = (r, s, f, firm) => new Promise(done => { let t = 0; const off = G.addUpdate(dt => { t += dt * (r.fast ? 4 : 1); if (r.skip && t > .2 || r.left && !firm) r.fast = true; f(ease(t / s)); if (t >= s) { off(); r.fast = false; f(1); done(); } }); }).then(() => { if (!firm) check(r); });
  async function line(r, text, who, { ms = 0, mouth = true } = {}) { check(r); text = fill(text); r.voice = who && who !== G.me && mouth ? { w: who, t: 0, secs: .5 + text.length * .052 } : null; await ui.say(text, { who: who?.name, ms: 1800 + text.length * 58 + ms }); r.voice = null; check(r); await pause(r, .3); }
  async function pick(r, opts, text, who, dress) {
    check(r); const box = $('#ui .pick'), p = ui.choose(opts.map(text => ({ text: fill(text) })), { text: fill(text), who: who?.name }); if (dress) { box.classList.add('six'); dress([...box.children]); } box.classList.add('wait'); setTimeout(() => box.classList.remove('wait'), 380);   // the tap that ended the line before must not choose
    r.voice = who && who !== G.me ? { w: who, t: 0, secs: .4 + text.length * .05 } : null; r.panel = ($('#ui .low').getBoundingClientRect().top || 0) / (innerHeight || 1); const i = await p; r.panel = 0; r.voice = null; box.classList.remove('six', 'wait'); ui.hush(); check(r); return max(0, i);
  }

  // ==== every frame while it runs: what the eyes do, the hands, the mouth, and nobody else comes in
  const X = new THREE.Vector3(), Q = new THREE.Quaternion(), eyes = new THREE.Object3D(), KEYS = ['yaw', 'pitch', 'near'];
  function tick(r, dt, i) {
    const c = G.c, v = G.view, me = G.me, o = G.other, raw = G.raw ?? i, d = G.demons; r.t += dt; r.skip = !ui.choosing && !r.talking && r.t - (r.since ?? 0) > .25 && (raw.taps.length > 0 || raw.press.has('ok') || raw.press.has('act')); if (r.skip) { r.since = r.t; if (!ui.choosing) ui.hush(); } if (raw.press.has('back')) leave();
    if (d) { d.quiet = true; if (d.next < 25) d.next = 25; } if (r.t - r.tune > 30) { r.tune = r.t; G.audio?.music('tender'); }
    if (!r.set) return; v.auto = false; v.want = r.out ? 0 : 1; for (const w of G.pair) w.stay = true; if (r.hold) G.moves?.hold(true, 'face');
    // the eyes rest on the other face (or on the joined hands); a finger may look around, and after a while the view comes back by itself. While there is something to choose, the face stands above it
    const low = innerHeight < 480, fov = (G.cam.aspect < .8 ? 74 - r.aim.near * 32 : 62 - r.aim.near * 28) * PI / 180, dist = hypot(o.pos.x - me.pos.x, o.pos.z - me.pos.z) || 1, yc = r.panel ? clamp((r.panel + (low ? .04 : .08)) / 2, .19, .40) : low ? .40 : .38;
    r.aim.yaw = atan2(o.pos.x - me.pos.x, o.pos.z - me.pos.z); r.aim.near = r.look === 'hands' ? .05 : r.panel ? low ? .10 : .30 : .42; r.aim.pitch = r.look === 'hands' ? .84 : clamp(atan((me.man.position.y + me.eye - o.man.position.y - o.eye) / max(.5, dist - .1)) + atan((.5 - yc) * 2 * tan(fov / 2)), -.4, .6);
    if (abs(raw.lookX) + abs(raw.lookY) > .002 && !ui.choosing) r.own = 2.4; else r.own -= dt; const s = r.spring, now = { yaw: c.yaw, pitch: c.pitch, near: v.near ?? 0 };
    for (const k of KEYS) { if (r.own > 0 && k !== 'near') { s[k] = 0; continue; } const to = k === 'yaw' ? now.yaw + wrap(r.aim.yaw - now.yaw) : r.aim[k], w = r.look === 'hands' ? 2.6 : 3.2, h = min(dt, .05); s[k] += (w * w * (to - now[k]) - 2 * w * s[k]) * h; now[k] += s[k] * h; }
    c.yaw = r.aim.yaw + clamp(wrap(now.yaw - r.aim.yaw), -1, 1); c.pitch = clamp(now.pitch, -.5, .84); v.near = now.near; eyes.position.copy(G.cam.position); eyes.updateMatrixWorld();
    // the mouth of whoever speaks over there
    const q = r.voice, m = q?.w ?? r.mouth?.w; if (q) { q.t += dt; r.mouth ??= { w: q.w, k: 0 }; r.mouth.w = q.w; } if (m) { const t = q?.t ?? 0, on = q && t < q.secs, syl = abs(sin(t * 8.6 + 1.3 * sin(t * 2.3))) * (.55 + .45 * sin(t * 3.7 + 2 * sin(t * 1.1))), rest = sin(t * 1.9) > .93 ? 0 : 1, k = r.mouth.k = damp(r.mouth.k, on ? .025 + .095 * syl * rest : 0, 20, dt); if (k > .002 && m.b.jaw) { m.hq ??= m.headBase(); m.add('jaw', X.set(1, 0, 0).applyQuaternion(m.mq(m.b.head, Q).multiply(m.hq)), k); m.b.jaw.updateMatrixWorld(true); if (m === G.him) for (const b of m.bites ?? []) b.visible = true; } }   // his teeth close the mouth behind the lips; hers has a dark of its own
  }
  const snap = r => { const c = G.c, v = G.view; r.spring = { yaw: 0, pitch: 0, near: 0 }; r.own = 0; c.yaw = c.y2 = wrap(atan2(G.other.pos.x - G.me.pos.x, G.other.pos.z - G.me.pos.z)); c.ey = G.me.man.position.y; c.ed = G.me.eyeDrop ?? 0; v.first = v.want = 1; };
  // below 0 the two lids overlap and leave no slit of light
  const lids = (r, k) => { r.lid = k; ui.lids(k * 1.12 - .12); for (const w of G.pair) w.shut = 1 - min(1, k * 1.15); };
  const veil = (r, k) => { r.lid = k; ui.lids(k * 1.12 - .12); };   // only before the picture; the two keep their eyes as they are
  // two in each other's arms are seen from beside them, at the height of the chest, never out of an eye that lies on somebody's neck. The side with the most room is taken
  function beside(r) {
    const a = G.me.pos, b = G.other.pos, H = G.house, y0 = min(G.me.man.position.y, G.other.man.position.y), mx = (a.x + b.x) / 2, mz = (a.z + b.z) / 2, u = atan2(b.x - a.x, b.z - a.z), tall = G.cam.aspect < .8, far = tall ? 2.35 : 2.2; let best = null;
    for (const sg of [1, -1]) for (const e of [0, .35, -.35, .7, -.7]) { const y = u + sg * PI / 2 + e; dir.set(sin(y), 0, cos(y)); let d = far; for (const [h, off_] of [[1.35, 0], [1.35, .22], [1.35, -.22], [.95, 0], [1.6, 0]]) d = min(d, H.cast(X.set(mx + cos(y) * off_, y0 + h, mz - sin(y) * off_), dir, far + .3) - .22); const s = min(d, far) - abs(e) * .25; if (!best || s > best.s) best = { s, y, d: max(.9, min(d, far)) }; }
    const at = new THREE.Vector3(mx + sin(best.y) * best.d, y0 + 1.42, mz + cos(best.y) * best.d), to = new THREE.Vector3(mx, y0 + (tall ? 1.18 : 1.30), mz), f0 = G.cam.fov, f = 2 * atan((tall ? .98 : .72) / best.d) * 180 / PI, ground = G.house.inside(at) ? -1e9 : G.height(at.x, at.z) + .5; at.y = max(at.y, ground);
    r.out = () => { const c = G.cam; c.position.copy(at); c.lookAt(to); if (c.fov !== f) { c.fov = f; c.updateProjectionMatrix(); } }; r.unout = () => { r.out = null; if (G.driveCam === r.drive) G.driveCam = null; G.cam.fov = f0; G.cam.updateProjectionMatrix(); G.view.first = G.view.want = 1; }; G.view.first = G.view.want = 0; G.driveCam = r.drive = r.out;
  }
  async function embrace(r, you, text) {
    await over(r, .45, k => lids(r, 1 - k)); lids(r, 0); unpin(); r.hold = false; G.moves?.hold(false); for (const w of G.pair) w.smile = .3; beside(r); const hug = Promise.race([Promise.resolve(G.moves?.act(you, 'hug', { target: G.me, secs: 9 })).catch(() => {}), G.wait(12)]); G.audio?.play('cloth', { gain: .25 });
    await pause(r, .9); await over(r, 1.1, k => veil(r, k)); veil(r, 1); await pause(r, 1.6); await line(r, text, you, { ms: 700 }); await over(r, .7, k => veil(r, 1 - k)); veil(r, 0);   // the picture ends while they still hold each other
    G.moves?.part?.(); await Promise.race([hug, G.wait(1.5)]); unpin(); r.unout(); r.look = 'face'; await N().facing(...r.at); snap(r); gaze(); warm(you, .4); check(r); await over(r, .9, k => lids(r, k)); lids(r, 1); await pause(r, 1.2); warm(null);
  }
  const become = (r, w) => { if (G.me === w) return; G.me = w; const m = G.mate; if (m) { m.k = m.spot = -1; m.t = m.rest = m.block = m.stuck = m.lost = 0; m.best = 1e9; } if (r.set) { snap(r); gaze(); } G.emit('swap', w); };
  const act = (w, o) => { try { G.moves?.act(w, 'look', o)?.catch?.(() => {}); } catch { } }, gaze = () => { act(G.me, { secs: .2 }); act(G.other, { target: eyes, secs: 9999 }); };   // whoever stands over there looks into these eyes
  const feel = (who, by, why) => G.feel?.change(relief(G.feel, by, who), { who: who.id ?? who, why, key: 'trade' });
  const warm = (w, k) => { for (const q of G.pair) q.smile = .10; if (w) w.smile = k; };   // no broad grin of its own accord in the middle of something tender

  // ==== coming together
  const N = () => G.story?.near, away = () => hypot(G.me.pos.x - G.other.pos.x, G.me.pos.z - G.other.pos.z), dir = new THREE.Vector3();
  // is the way between two places open: no wall, and nothing at these heights?
  const open = (x, z, u, v, hs) => { const H = G.house, y = G.me.pos.y, d = hypot(u - x, v - z), a = H.inside(X.set(x, y, z)), b = H.inside(X.set(u, y, v)); return a === b && (!a || hs.every(h => H.cast(X.set(x, H.FLOOR + h, z), dir.set((u - x) / d, 0, (v - z) / d), d) >= d)); };
  const reach = () => { const a = G.me.pos, b = G.other.pos, d = away(); return d < 2.4 && (d < .5 || open(a.x, a.z, b.x, b.z, [1.45])); };
  async function gather(r) {
    for (const w of G.pair) if (G.moves?.seated(w)) await Promise.race([Promise.resolve(G.moves.stand(w)).catch(() => {}), G.wait(3.5)]); if (reach()) return true;
    for (const w of G.pair) w.stay = false; const o = G.other, me = voice(G.me); line(r, one('call' + me, L.call[me]), G.me).catch(() => {}); let near = false, said = false;
    for (let t = 0; t < 11 && !near; t += .2) { await G.wait(.2); check(r); near = away() < 2.1 && reach() && o.speed < .5; if (t > 2 && !said && !near) { said = true; if (away() < 9) ui.say(fill(one('coming' + voice(o), L.coming[voice(o)])), { who: o.name }); } } return near;
  }
  // where two people can stand opposite each other: here if it can be, else a few steps further into the room
  function spot() {
    const n = N(), me = G.me.pos, y0 = n.across(), D = n.REACH, tryAt = (x, z) => { for (const e of [0, .4, -.4, .8, -.8, 1.2, -1.2, 1.6, -1.6, 2.2, -2.2, PI]) { const y = y0 + e, u = x + sin(y) * D, v = z + cos(y) * D; if (n.room4(x, z) && n.room4(u, v) && open(x, z, u, v, [1.45, .9])) return [x, z, u, v]; } return null; };
    const here = tryAt(me.x, me.z); if (here || !G.house.inside(me)) return here ?? [me.x, me.z, me.x + sin(y0) * D, me.z + cos(y0) * D];
    const k = G.nav.near(me.x, me.z), L_ = []; if (k >= 0) { G.nav.around(k, 2.4); const far = G.nav.reach; for (let i = 0; i < G.nav.N; i += 3) if (far[i] < 2.4 && !G.nav.gap[i] && G.house.roomAt(G.nav.wx(i), G.nav.wz(i)) === G.house.roomAt(me.x, me.z) && G.nav.clear(me.x, me.z, G.nav.wx(i), G.nav.wz(i))) L_.push([far[i], G.nav.wx(i), G.nav.wz(i)]); L_.sort((a, b) => a[0] - b[0]); for (const [, x, z] of L_) { const q = tryAt(x, z); if (q) return q; } }
    return [me.x, me.z, G.other.pos.x, G.other.pos.z];
  }
  // held where they stand, each turned a little to the same side: so one hand of each finds the other. They get there with a small step
  const TURN = .47, NEAR = .86, unpin = () => { for (const w of G.pair) w.pin = null; };
  function settle(r) {
    const a = G.me, b = G.other, u = atan2(b.pos.x - a.pos.x, b.pos.z - a.pos.z), ra = wrap(a.yaw - u), rb = wrap(b.yaw - u - PI), s = abs(ra - rb) > .1 ? Math.sign(ra - rb) : 1, sh = max(0, away() - NEAR) / 2;
    for (const [w, yaw] of [[a, u + s * TURN], [b, u + PI - s * TURN]]) { const y0 = w.yaw, e = wrap(yaw - y0), x0 = w.pos.x, z0 = w.pos.z, q0 = w === a ? sh : -sh, p = w.pin = { x: x0 + sin(u) * q0, z: z0 + cos(u) * q0, yaw: y0, y: w.pos.y }; let t = 0; if (abs(e) > .06 || sh > .02) for (const [q, sg] of [['L', 1], ['R', -1]]) { const l = w.leg[q]; l.order = { x: p.x + cos(yaw) * sg * .098 + sin(yaw) * sg * .035, z: p.z - sin(yaw) * sg * .098 + cos(yaw) * sg * .035, yaw: yaw + sg * .08, dur: .34, lift: .04, wait: sg > 0 ? .02 : .38 }; }
      const off = G.addUpdate(dt => { t += dt; const k = ease(t / .8); p.yaw = wrap(y0 + e * k); p.x = x0 + sin(u) * q0 * k; p.z = z0 + cos(u) * q0 * k; if (t > .8 || w.pin !== p) off(); }); }
  }

  // ==== what it is about
  function offers(r) {
    const t = st(), T = L.topics, all = Object.keys(T), used = k => t.n['t' + k] ?? 0, least = ks => ks.filter(k => T[k] && !list.includes(k)).sort((a, b) => used(a) - used(b) || random() - .5)[0], list = [];
    const lv = G.feel?.levels(G.me) ?? {}, top = r.top = Object.keys(lv).sort((a, b) => lv[b] - G.feel.rest[b] - lv[a] + G.feel.rest[a])[0]; if (t.foe && L.after[t.foe]) list.push(least(L.after[t.foe])); if (top && lv[top] - G.feel.rest[top] > .03) list.push(least(all.filter(k => T[k].feel === top)) ?? least(all)); while (list.length < 3) list.push(least(list.length < 2 ? L.every : all)); return list;
  }
  // own words: typed or spoken. A guess in the other one's name is not kept among their words
  async function own(r, id, who, prompt, keep) { r.talking = true; out.classList.remove('on'); r.panel = .5; try { const a = await G.talk({ id, who: who.id, prompt: fill(prompt) }), text = a?.text?.trim(); if (a?.heavy) r.left = r.hushed = true; /* talk.js has already said where help is: no game about that, and no word on top of it */ if (text && !keep) for (const w of G.words.list(id) ?? []) if (w.text === text && w.who === who.id) { G.words.remove(id, w.t); break; } return text || null; } catch (e) { console.error('trade: talk', e); return null; } finally { r.talking = false; r.panel = 0; if (!r.left) out.classList.add('on'); } }
  async function word(r, list, key, prompt, who, id, keep) { const o = some(key, list), t = o.map(q => q[0].length > 1 ? q[0] : q); for (;;) { const i = await pick(r, talks() ? [...t, L.own] : t, prompt, who); if (i < o.length) return Array.isArray(o[i]) ? o[i] : [o[i]]; const text = await own(r, id, G.me, prompt, keep); check(r); if (text) return [text]; } }
  const breathe = async (r, n = 1) => { for (let k = 0; k < n; k++) { const [a, b] = one('breath', L.breath); ui.say(a, { ms: 60000 }); await pause(r, 2.6); ui.hush(); ui.say(b, { ms: 60000 }); await pause(r, 3.4); ui.hush(); await pause(r, .4); } };
  const fits = (r, list) => list.filter(q => q[2] === undefined || [].concat(q[2]).includes(r.told));   // what belongs to another way it was, is not offered
  const answer = async (r, text) => { await line(r, text); await pause(r, .5); };

  // both close their eyes, one breath, and whoever opens them is the other one. First the hands, then the face
  async function change(r, first) {
    if (first) await line(r, one('shut', L.shut)); await over(r, 1.7, k => lids(r, 1 - k)); lids(r, 0); G.audio?.play('cloth', { gain: .25 }); await pause(r, .5); await breathe(r); become(r, G.other); r.look = 'hands'; G.c.pitch = G.c.p2 = .84; G.view.near = .05; G.audio?.play('bowl', { gain: .22 }); await pause(r, .5);
    const w = G.me.id; line(r, one((first ? 'now' : 'back') + w, L[first ? 'now' : 'back'][w])).catch(() => {}); await over(r, 1.8, k => lids(r, k)); lids(r, 1); while ($('#ui .say').classList.contains('on')) await pause(r, .1); await pause(r, .6); r.look = 'face'; await pause(r, 1.5);
  }

  // ==== the middle: going through it as the other person
  async function inside(r, set, key, id) {
    const me = () => G.me, w = L.body, B = Object.keys(w);
    if (!r.alone) { await over(r, .9, k => lids(r, 1 - .97 * k)); await breathe(r); await over(r, .9, k => lids(r, .03 + .97 * k)); lids(r, 1); }
    const where = some('body', B.slice(0, 5)).concat(B[5]), a = where[await pick(r, where, one('where', L.where))]; feel(me(), { fear: -.05 }, 'Finding it in the body'); await answer(r, one('b' + a, w[a])); 
    if (G.feel) { const F = G.feel.list, lv = G.feel.levels(me()), i = await pick(r, F.map(f => f.name), one('which', L.which), null, bs => bs.forEach((b, k) => { const m = document.createElement('i'); m.style.setProperty('--c', `rgb(${F[k].colour.map(q => Math.round(q * 255))})`); m.style.setProperty('--l', Math.round(4 + 96 * sat(lv[F[k].id])) + '%'); b.append(m); })), f = F[i]; feel(me(), { [f.id]: f.up ? .08 : -.07 }, 'Giving it its name'); await answer(r, one('f' + f.id, L.named[f.id])); }
    const u = some('u' + key, fits(r, set.under)), h = u[await pick(r, u.map(q => q[0]), one('under', L.under))]; feel(me(), { fear: -.05, embarrassment: -.05 }, 'Hearing what was underneath'); await answer(r, h[1]); if (!r.alone) await breathe(r);
    const n = some('n' + key, fits(r, set.need)), m = n[await pick(r, n.map(q => q[0]), one('need', L.need))]; feel(me(), { sadness: -.07, manifestation: .06 }, 'Knowing what was needed'); await answer(r, m[1]);
    const s = await word(r, fits(r, set.say), 's' + key, one('say', L.say), null, id, false); feel(me(), { anger: -.07, gratitude: .06, manifestation: .04 }, 'Saying it'); return s;
  }

  async function whole(r, o) {
    const t = st(), me = G.me, you = G.other, mv = voice(me), yv = voice(you), first = !t.done; t.due = false;
    const g = G.demons?.current; if (g && !g.friend || G.demons?.coming) { ui.say(one('guest', L.guest), { who: you.name }); return null; }
    out.classList.add('on'); $('#ui').classList.add('trade'); G.audio?.music('tender'); if (!await gather(r)) return alone(r, o);
    const [ax, az, bx, bz] = spot(); r.set = true; r.look = 'face'; snapless(r); N().hands(false); act(me, { secs: .3 }); for (const w of G.pair) w.stay = true;
    await Promise.all([N().facing(ax, az, bx, bz), pause(r, .2)]); check(r); await pause(r, .3); r.hold = true; G.moves?.hold(true, 'face'); settle(r); r.at = [ax, az, bx, bz]; gaze();
    warm(you, .45); await line(r, one('hello' + yv, L.hello[yv]), you); if (first) await line(r, L.how); warm(null);
    // what it is about, and how it was
    let id = L.topics[o.topic] ? o.topic : L.after[o.topic]?.[0]; if (!id) { const of = offers(r), names = of.map(k => L.topics[k].name); id = of[await pick(r, talks() ? [...names, L.own] : names, one('about' + yv, L.about[yv]), you)] ?? 'own'; } t.foe = null; if (id !== 'own') t.n['t' + id] = (t.n['t' + id] ?? 0) + 1;
    const topic = L.topics[id], f = topic?.feel ?? r.top ?? 'sadness', ask = one('tell' + yv, L.tell[yv]); let set = L.own_, key = 'own', said = null; if (topic) { set = topic[mv]; key = id + mv; [said] = await word(r, set.tell.map(q => [q]), 'm' + key, ask, you, f, true); } else { said = await own(r, f, me, ask, true); check(r); if (!said) { const k = Object.keys(L.topics)[next('all', Object.keys(L.topics))]; id = k; set = L.topics[k][mv]; key = k + mv; [said] = await word(r, set.tell.map(q => [q]), 'm' + key, ask, you, f, true); } }
    r.told = set.tell ? set.tell.indexOf(said) : -1; if (r.told < 0) { set = L.own_; key = 'own'; }   // one's own words have their own answers, whatever the subject was called
    feel(me, { [f]: .05 }, 'Letting it come up'); await line(r, one('heard' + yv, L.heard[yv]), you);
    // the other side
    await change(r, true); await line(r, one('see', L.see)); await line(r, said, me, { ms: 900 }); await pause(r, .8); const [mine, reply] = await inside(r, set, key, f); await line(r, mine, G.me, { ms: 300 }); warm(me, .4); await answer(r, one('listen', L.listen)); warm(null);
    // and back: now it is said from over there
    await change(r, false); await line(r, mine, you, { ms: 700 }); await pause(r, .5); await line(r, one('close' + mv, L.close[mv]), me); warm(you, .5); await line(r, reply ?? one('yes' + yv, L.yes[yv]), you); await line(r, one('real' + yv, L.real[yv]), you);
    const end = ['hug', 'thanks', 'stay'][await pick(r, L.ends, one('end', L.end))];
    if (end === 'hug') { feel('him', { gratitude: .12, anger: -.08, sadness: -.08 }, 'A hug'); feel('her', { gratitude: .12, anger: -.08, sadness: -.08 }, 'A hug'); await embrace(r, you, one('hug' + yv, L.hug[yv])); }
    else if (end === 'thanks') { feel(me, { gratitude: .14, anger: -.06, sadness: -.05 }, 'Saying thank you'); feel(you, { gratitude: .14, manifestation: .05, anger: -.06, sadness: -.05 }, 'Being thanked'); const q = one('thanks', L.thanks); await line(r, q[0], me); await line(r, q[1], you); }
    else { feel('him', { gratitude: .08, fear: -.08, anger: -.06, sadness: -.05 }, 'Staying'); feel('her', { gratitude: .08, fear: -.08, anger: -.06, sadness: -.05 }, 'Staying'); r.look = 'hands'; await pause(r, 3); r.look = 'face'; await pause(r, 2); await line(r, one('stay', L.stay)); await pause(r, 3.5); }
    t.done++; t.last = id; r.done = true; G.emit('did', 'trade', id); return { topic: id, end };
  }
  // nobody near: the same walk with closed eyes, only shorter
  async function alone(r, o) {
    const t = st(), me = G.me, you = G.other, mv = voice(me), A = L.alone; r.alone = true; ui.hush(); await line(r, one('far', A.far)); const of = offers(r), id = L.topics[o.topic] ? o.topic : L.after[o.topic]?.[0] ?? of[await pick(r, of.map(k => L.topics[k].name), one('about', ['What do you take over there with you?', 'What’s it about?']))], T = L.topics[id]; let set = T[mv], key = id + mv; t.foe = null; t.n['t' + id] = (t.n['t' + id] ?? 0) + 1;
    const [said] = await word(r, set.tell.map(q => [q]), 'm' + key, 'What happened, and how was it?', null, L.topics[id].feel, true); r.told = set.tell.indexOf(said); if (r.told < 0) { set = L.own_; key = 'own'; } await over(r, 1.4, k => lids(r, 1 - k)); lids(r, 0); await breathe(r); await line(r, one('picture', A.picture)); 
    const u = some('u' + key, fits(r, set.under)), a = u[await pick(r, u.map(q => q[0]), fill('What does {o} hear, underneath the words?'))]; await answer(r, a[1]); const n = some('n' + key, fits(r, set.need)), b = n[await pick(r, n.map(q => q[0]), fill('What would {o} have needed, just then?'))]; await answer(r, b[1]);
    const s = some('s' + key, fits(r, set.say)), c = s[await pick(r, s.map(q => q[0]), fill('Say one sentence as {o}. Begin with “I.”'))]; await breathe(r); line(r, one('end_', A.end)).catch(() => {}); await over(r, 1.6, k => lids(r, k)); lids(r, 1); feel(me, { gratitude: .08, anger: -.06, sadness: -.05, fear: -.04 }, 'Going to look from over there');
    t.done++; t.last = id; r.done = true; G.emit('did', 'trade', id); return { topic: id, end: null, alone: true };
  }
  const snapless = r => { r.spring = { yaw: 0, pitch: 0, near: 0 }; r.own = 0; };

  async function go(o) {
    const v = G.view, was = G.me, r = R = { was, t: 0, tune: 0, lid: 1, aim: { yaw: 0, pitch: 0, near: 0 }, spring: { yaw: 0, pitch: 0, near: 0 }, own: 0, panel: 0 }, old = { mode: G.mode, auto: v.auto, want: v.want, mine: v.mine, hold: !!G.moves?.holding, stay: G.pair.map(w => w.stay === true), quiet: G.demons?.quiet, p: G.c.pitch }; G.mode = 'busy'; let res = null; const off = G.addUpdate((dt, i) => tick(r, dt, i));
    try { res = await whole(r, o); } catch (e) { if (e !== LEFT) console.error('trade', e); }
    r.over = true; out.classList.remove('on'); ui.hush(); if (ui.choosing) $('#ui .pick button')?.click(); r.voice = null;
    // back into one's own eyes, never in one jump
    try { if (r.out) { const k0 = r.lid; await over(r, .15 + .4 * k0, k => veil(r, k0 * (1 - k)), true); r.unout(); unpin(); if (r.at) await N().facing(...r.at); snap(r); } if (G.me !== was) { const k0 = r.lid; await over(r, .15 + .5 * k0, k => lids(r, k0 * (1 - k)), true); become(r, was); r.look = 'face'; G.c.pitch = G.c.p2 = .05; await G.wait(.15); } if (r.lid < 1) { const k0 = r.lid; await over(r, .8, k => lids(r, k0 + (1 - k0) * k), true); } } catch (e) { console.error(e); }
    finally {
      off(); R = null; if (r.out) r.unout(); if (G.me !== was) become(r, was); ui.lids(1); for (const w of G.pair) { w.shut = 0; w.smile = null; } if (r.set) { unpin(); act(G.other, { secs: .3 }); } G.pair.forEach((w, i) => { w.stay = old.stay[i]; }); $('#ui').classList.remove('trade'); $('#ui .pick').classList.remove('six', 'wait'); if (!old.hold) G.moves?.hold(false); else { N()?.hands(true); G.moves?.hold(true); }
      Object.assign(v, { auto: old.auto, want: old.want, mine: old.mine }); if (G.demons) G.demons.quiet = old.quiet; if (G.mode === 'busy') G.mode = old.mode; if (r.set) { const n0 = v.near ?? 0, p0 = G.c.pitch; let t = 0; const o2 = G.addUpdate(dt => { const k = ease((t += dt) / 1.1); v.near = n0 * (1 - k); if (!G.raw?.lookY && p0 > .2) G.c.pitch = damp(G.c.pitch, .06, 3, dt); if (t > 1.1) { v.near = 0; o2(); } }); } G.audio?.music('home'); G.keep?.();
    }
    if (r.left && !r.hushed) { const w = voice(G.other); ui.say(one('stop' + w, L.stop[w]), { who: r.alone ? undefined : G.other.name }); }
    return res;
  }
  async function trade(o = {}) {
    if (R || G.mode !== 'walk' || ui.choosing) return null; if (o.inside) return go(o); for (let t = 0; t < 4 && G.interact.busy; t += .2) await G.wait(.2); if (R || G.interact.busy || G.mode !== 'walk' || ui.choosing) return null;
    let res = null; await G.interact.run({ id: 'trade', use: async () => { res = await go(o); } }); return res;
  }
  G.trade = trade; Object.defineProperties(trade, { on: { get: () => !!R }, bare: { get: () => !!R && (R.look === 'hands' || !!R.out) } });   // bare: a picture without the third eye in it (third.js)

  // ==== after a fight in which the partner's face stood before the demon: offered once, when it has been quiet for a while
  G.on('fight', (s, i) => { if (s === 'end') { quiet = -4; st().foe = i?.id ?? null; } }); let quiet = 0;
  const box = $('#ui .say'), may = () => { const m = G.me, o = G.other, d = G.demons; return G.mode === 'walk' && !G.interact.busy && !ui.choosing && !box.classList.contains('on') && !G.story?.talking && G.story?.begun && !G.mind?.open && !d?.current && !d?.coming && m.speed < .15 && o.speed < .15 && !G.moves?.busy(m) && !G.moves?.seated(m) && !G.moves?.seated(o) && reach(); };
  G.addUpdate(dt => { if (!G.state.trade?.due || R) return; quiet = may() ? quiet + dt : min(quiet, 0); if (quiet < 6) return; quiet = 0; st().due = false;
    G.interact.run({ id: 'trade', use: async () => { const o = G.other, w = voice(o); act(o, { target: G.me, secs: 5 }); if (G.view.first > .5) { const c = G.c, y0 = c.yaw, e = wrap(atan2(o.pos.x - G.me.pos.x, o.pos.z - G.me.pos.z) - y0); let t = 0, off = null; if (abs(e) > .3) await new Promise(done => { off = G.addUpdate((dt, i) => { t += dt; if (!(G.raw?.lookX)) c.yaw = y0 + e * ease(t / 1.1); if (t > 1.1 || G.raw?.lookX) { off(); done(); } }); }); }   /* whoever asks is also seen */ const i = await ui.choose(L.offers.map(text => ({ text })), { text: one('offer' + w, L.offer[w]), who: o.name }); if (i === 0) await go({}); else await ui.say(one('later' + w, L.later[w]), { who: o.name }); } }); });
}
