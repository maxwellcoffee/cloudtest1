// The thread through the day: a good morning at the mirror, a light day at home driven by what they do, what they chose coming back to them,
// a string of nine lights over the FEEL sign (one for every feeling they took in), and an evening or an ending. The words are in lines.js.
//
// G.state.story   { day, clock, wish, awake, said, hung, calls, t, ... } plain JSON, so a reload picks the day up where it was
// G.story         .tell(exchange, {scene, must})  .begin()  .state  .lights  .queue   (mostly for tests)
// It only ever speaks when nobody else does, one line at a time, and lets go as soon as a room, a head or a fight has something to say.
import L from './lines.js';
const { sin, cos, PI, min, max, exp, abs, hypot, random } = Math, ease = x => (x = min(1, max(0, x))) * x * (3 - 2 * x), pick = a => a[Math.floor(random() * a.length)], wrap = a => Math.atan2(sin(a), cos(a));
const COLOUR = { shame: [.88, .30, .30], fear: [.62, .80, .86], unworthy: [.95, .72, .32], rage: [1, .28, .05], jealousy: [.12, .85, .55], control: [.85, .10, .08], abandon: [1, .56, .24], grief: [.45, .66, .62], numb: [.60, .82, 1] };
const DEEP = /couch=(lean|good)|tea-ask=|porch:bench=|candle=|letter=|bed=(?!rest)|drawing=us|shell=|feel=|scroll/;   // these bring them closer than a cup of water does
const hash = t => { let h = 5381; for (let i = 0; i < t.length; i++) h = (h * 33 ^ t.charCodeAt(i)) >>> 0; return h.toString(36); };

export default async function (G) {
  const { THREE, ui } = G, H = G.house, V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), calm = G.still ? 0 : 1, box = document.querySelector('#ui .say');
  const S = G.state ??= { did: {}, healed: [], swords: [], bond: 0, ...(G.saved ?? {}) }; G.save ??= () => G.state; S.did ??= {}; S.healed ??= []; S.bond ??= 0;
  const T = S.story ??= {}; for (const [k, v] of Object.entries({ day: 1, clock: 0, wish: null, awake: false, said: [], hung: [], calls: [], t: {}, taught: {}, heads: 0, left: 0, tree: [], eves: [], eve: 0, fin: '', nudges: 0, swaps: 0, asked: [] })) T[k] ??= v;
  const said = new Set(T.said), did = k => T.t[k] !== undefined, healed = id => S.healed.includes(id), walkMode = () => G.mode === 'walk';

  // ================ talking
  let device = null, token = 0, talking = false, scene = false, silence = 9;   // silence: seconds since anybody's caption
  const hands = () => device ?? ((() => { try { return [...navigator.getGamepads?.() ?? []].some(p => p?.connected); } catch { return false; } })() ? 'pad' : matchMedia('(pointer: coarse)').matches ? 'touch' : 'keys');
  const key = q => hash(typeof q === 'string' ? q : q.keys), words = q => (typeof q === 'string' ? q : q[hands()] ?? q.keys).replaceAll('{o}', G.other.name), mark = q => { const k = key(q); if (!said.has(k)) { said.add(k); T.said.push(k); } };
  const heard = ex => ex.some(l => said.has(key(l[1]))), voice = (c, me, o) => c === 'H' ? G.him.name : c === 'K' ? G.her.name : c === 'M' ? me.name : c === 'O' ? o.name : undefined, showing = () => !!box?.classList.contains('on');
  const free = () => walkMode() && !G.interact.busy && !ui.choosing && !showing();
  // an exchange. Resolves 'ok', 'heard' (said before, so not again), 'busy' (somebody is talking) or 'cut' (something else came up)
  async function tell(ex, { must = false, scene: s = false, late = 25, on } = {}) {   // late: a line that would come this many seconds after the one before is left out, and the rest with it
    if (s && ex) ex = ex.filter(l => !said.has(key(l[1]))); if (!ex?.length || heard(ex)) return 'heard'; if (talking && s) await settled(); if (talking) return 'busy'; talking = true; const id = token, me = G.me, o = G.other;
    try {
      for (const [i, l] of ex.entries()) {
        if (i) await G.wait(.18); let w = 0;
        while (s ? ui.choosing || showing() : !free()) { if (id !== token || w > late || !s && (must ? i > 1 && G.interact.busy && begun : (i || w > .5) && (G.interact.busy || !walkMode() || w > 4))) return 'cut'; await G.wait(.15); w += .15; }
        if (id !== token) return 'cut'; mark(l[1]); on?.(l); await ui.say(words(l[1]), { who: voice(l[0], me, o) });
      }
      return id === token ? 'ok' : 'cut';
    } finally { talking = false; silence = 0; }
  }
  const settled = async () => { for (let w = 0; talking && w < 1; w += .05) await G.wait(.05); }, cutIn = async () => { token++; ui.hush(); await settled(); };   // they touched something that has words of its own: whatever was being said makes room
  const all = async (list, o) => { for (const ex of list) if (await tell(ex, o) === 'cut') return false; return true; };
  // somebody asks, and the question stays up while the answers are there
  async function ask(line, options) { mark(line[1]); ui.say(words(line[1]), { who: voice(line[0], G.me, G.other), keep: true }); const i = await ui.choose(options.map(text => ({ text }))); ui.hush(); silence = 0; return i; }

  // things that want saying soon, most pressing first: { ex, pri, gap, until, when, then }
  const Q = []; const later = (ex, o = {}) => { if (heard(ex)) return; Q.push({ ex, pri: 1, gap: 1.6, until: T.clock + 60, ...o }); Q.sort((a, b) => b.pri - a.pri); };

  // ================ what they do is remembered
  const grow = k => { S.bond = Math.round((S.bond + k) * 100) / 100; };
  function note(k) { for (const [i, [q, id]] of L.calls.entries()) if (q === k && !healed(id) && !said.has(key(L.calls[i][2])) && !T.calls.includes(i)) T.calls.push(i); }
  G.on('did', (id, ch) => {
    id = String(id); const k = ch == null ? null : id + '=' + ch, fresh = !did(k ?? id); let r = S.did[id]; if (typeof r !== 'object' || !r) r = S.did[id] = { n: 0 }; r.n++; r.last = ch ?? null;
    T.t[id] = T.clock; note(id); if (k) { T.t[k] = T.clock; note(k); } if (fresh) grow(DEEP.test(k ?? '') ? .4 : .15); T.nudges = min(T.nudges, 1); dids++;
  }); let dids = 0;

  // ================ the string of nine lights: nothing on it in the morning
  const lights = {}, fleet = [], IDS = Object.keys(COLOUR), tmp = V(), hooks = [], N = 9; let bulbs, glow, fly;
  {
    const g = new THREE.Group(); g.name = 'nine lights'; const pipe = [5.35, -3.55], a = -1.36, b = 1.62, y0 = 2.07, pt = s => { const u = (s - a) / (b - a); return V(pipe[0] + s * .7071, y0 - .26 * 4 * u * (1 - u), pipe[1] + s * .7071); };   // from wall to wall across the corner, over the stove
    const curve = new THREE.CatmullRomCurve3(Array.from({ length: 14 }, (_, i) => pt(a + (b - a) * i / 13))); g.add(new THREE.Mesh(new THREE.TubeGeometry(curve, 48, .0028, 4), new THREE.MeshStandardMaterial({ color: 0x2c241d, roughness: .9 })));
    const ball = new THREE.SphereGeometry(.027, 14, 10), p = ball.attributes.position; for (let i = 0; i < p.count; i++) { const y = p.getY(i) / .027; p.setY(i, y * .034 - .030); if (y > .6) { const k = 1 - (y - .6) * .7; p.setX(i, p.getX(i) * k); p.setZ(i, p.getZ(i) * k); } } ball.computeVertexNormals();
    const m = new THREE.MeshStandardMaterial({ roughness: .3, envMapIntensity: .3 }); m.onBeforeCompile = s => { s.fragmentShader = s.fragmentShader.replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\ntotalEmissiveRadiance+=max(vColor.rgb-1.,0.);diffuseColor.rgb=min(diffuseColor.rgb,vec3(.35));'); };   // a colour above 1 is a bulb that is lit
    bulbs = new THREE.InstancedMesh(ball, m, N); const M = new THREE.Matrix4(); for (let i = 0; i < N; i++) { const h = pt(.06 + (i - 4) * .27); h.y -= .004; hooks.push(h); bulbs.setMatrixAt(i, M.makeTranslation(h.x, h.y, h.z)); bulbs.setColorAt(i, new THREE.Color(.06, .05, .045)); } g.add(bulbs); bulbs.computeBoundingSphere();
    const c = document.createElement('canvas'); c.width = c.height = 64; { const x = c.getContext('2d'), r = x.createRadialGradient(32, 32, 0, 32, 32, 32); r.addColorStop(0, '#fff'); r.addColorStop(.10, '#ffffffc0'); r.addColorStop(.3, '#ffffff40'); r.addColorStop(1, '#fff0'); x.fillStyle = r; x.fillRect(0, 0, 64, 64); }
    const map = new THREE.CanvasTexture(c), dots = size => { const q = new THREE.BufferGeometry(); q.setAttribute('position', new THREE.BufferAttribute(new Float32Array(N * 3), 3)); q.setAttribute('color', new THREE.BufferAttribute(new Float32Array(N * 3), 3)); const o = new THREE.Points(q, new THREE.PointsMaterial({ map, size, vertexColors: true, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, fog: false })); o.frustumCulled = false; o.renderOrder = 5; return o; };
    glow = dots(.34); hooks.forEach((h, i) => glow.geometry.attributes.position.setXYZ(i, h.x, h.y - .03, h.z)); g.add(glow); (H.parts?.living_n?.root ?? H.group).add(g);
    fly = dots(.27); fly.name = 'lights on their way'; fly.visible = false; G.scene.add(fly);
  }
  const col = new THREE.Color(), lit = new Float32Array(N), warm = id => { const c = COLOUR[id], m = min(...c) * .9; return c.map(v => (v - m) / (max(...c) - m)); };
  function shine(i, k) { const id = T.hung[i], q = id ? warm(id) : [1, 1, 1], u = lit[i] = k; col.setRGB(.06 + u * (.94 + q[0] * .95), .05 + u * (.95 + q[1] * .95), .045 + u * (.955 + q[2] * .95)); bulbs.setColorAt(i, col); bulbs.instanceColor.needsUpdate = true; glow.geometry.attributes.color.setXYZ(i, q[0] * u * .62, q[1] * u * .62, q[2] * u * .62); glow.geometry.attributes.color.needsUpdate = true; }
  for (let i = 0; i < N; i++) shine(i, T.hung[i] ? 1 : 0);
  const spot = V(H.HOME.x + H.plan.start.x, H.FLOOR, H.HOME.z + H.plan.start.z), string = H.at(5.35, 1.8, -3.55), faceAt = H.plan.start.yaw * PI / 180, SIDE = H.at(H.plan.start.other?.[0] ?? H.plan.start.x + .42, 0, H.plan.start.other?.[1] ?? H.plan.start.z - .38), hookAt = (i, out) => out.copy(hooks[i]).add(H.group.position).setY(H.FLOOR + hooks[i].y - .03);
  // a light on the move: 'carry' it stays by {other}'s shoulder, 'hang' it flies to its hook, 'mirror' it waits there, 'orbit' a slow ring round the two of them, for the mirror
  const light = (id, mode, from) => { let q = lights[id]; if (!q) fleet.push(q = lights[id] = { id, n: IDS.indexOf(id), c: warm(id), p: V(), from: V(), k: 0, swell: 9 }); if (from) q.p.copy(from); q.mode = mode; q.t = 0; q.from.copy(q.p); return q; };
  const douse = id => { const i = fleet.indexOf(lights[id]); if (i >= 0) fleet.splice(i, 1); delete lights[id]; };
  let swirl = 0, orbK = 1; const PC = fly.geometry.attributes.position, CC = fly.geometry.attributes.color;
  function moveLights(dt) {
    let n = 0; const o = G.other, me = G.me;
    for (let i = fleet.length; i--;) {
      const q = fleet[i], c = q.c, n_ = q.n, t = q.t += dt, w = T.clock * .5 * calm + n_ * 2.4; let k = 2.2;
      if (q.mode === 'carry') tmp.set(o.pos.x + sin(w) * .46, o.pos.y + 1.32 + .10 * sin(w * 1.7), o.pos.z + cos(w) * .46);
      else if (q.mode === 'mirror') { tmp.set(spot.x - .42 + .10 * sin(w), H.FLOOR + .75 + .17 * ((n_ * 4) % 9) + .03 * sin(w * 2), spot.z + (n_ - 4) * .11 + .05 * cos(w)); k = 1.1; }
      else if (q.mode === 'orbit') { const x = (me.pos.x + o.pos.x) / 2, z = (me.pos.z + o.pos.z) / 2, a = n_ / 9 * 2 * PI + swirl, u = cos(a); tmp.set(x + .16 * u - .10 + .04 * sin(a * 3 + 1), H.FLOOR + 1.52 + (u > 0 ? .50 : .26) * u * orbK, z + sin(a) * .74 * orbK); k = 2.6; }
      else { const u = t / q.secs, e = ease(u); hookAt(q.hook, tmp); q.p.lerpVectors(q.from, tmp, e); q.p.y += .35 * sin(PI * e); if (u >= 1) { shine(q.hook, 1); q.done?.(); douse(q.id); continue; } k = 0; }
      if (k) q.p.lerp(tmp, 1 - exp(-k * dt)); q.k = min(1, q.k + dt * 1.2); const b = q.k * (.8 + .12 * sin(G.time * 2.1 + n_)) * (q.mode === 'orbit' ? 1.6 : 1.15) * (1 + (q.swell > 0 && q.swell < 1.6 ? 1.5 * sin(PI * q.swell / 1.6) : 0)); q.swell += dt; PC.setXYZ(n, q.p.x, q.p.y, q.p.z); CC.setXYZ(n, c[0] * b, c[1] * b, c[2] * b); n++;
    }
    if (n || fly.visible) { fly.visible = n > 0 && G.mode !== 'fight'; fly.geometry.setDrawRange(0, n); PC.needsUpdate = CC.needsUpdate = true; } swirl += dt * (calm ? .30 : .08);
  }
  const hang = (id, i, secs = 1.7) => new Promise(done => { const q = light(id, 'hang'); q.hook = i; q.secs = secs; q.done = () => { G.audio?.play?.('chime', { at: string, gain: .5 }); done(); }; });
  let hanging = false; async function hangAll() {
    hanging = true; G.interact.busy || G.glances && G.moves?.act?.(G.other, 'look', { target: string, secs: 3 })?.catch?.(() => {});
    try { for (const id of Object.keys(lights)) { if (lights[id].mode !== 'carry') continue; const i = T.hung.length; T.hung.push(id); shine(i, 0); await hang(id, i); } } finally { hanging = false; }
    const n = T.hung.length; for (let i = Q.length; i--;) if (Q[i].light) Q.splice(i, 1); const d = D(); if (d && n < 9) { d.next = min(d.next, 35 + random() * 35); due = random() < .75; }   // a light on the string, a breath, and the next one is on its way
    later(L.light.hung[n] ?? [], { pri: 6, gap: .7, until: T.clock + 40, then: n >= 9 ? toMirror : null }); if (n >= 9 && heard(L.light.hung[9])) toMirror();
  }
  const toMirror = () => { if (T.fin) return; T.fin = 'go'; T.finAt = T.clock; T.hung.forEach((id, i) => { hookAt(i, tmp); light(id, 'mirror', tmp).k = 0; shine(i, .12); }); G.audio?.play?.('harp', { at: string, gain: .5 }); };
  if (T.fin === 'go') T.hung.forEach((id, i) => { light(id, 'mirror', tmp.set(spot.x - .4, H.FLOOR + 1.4, spot.z)); shine(i, .12); });

  // ================ the heads: which one comes, how it greets them, and what is said about it
  const D = () => G.demons, guest = () => { const d = D()?.current; return d && !d.friend && d.state !== 'healed' ? d : null; }; let calling = false, decided = false, fightIn = false, lastHead = null, fights = 0, cameAt = 0, summon = false, due = false;   // due: a light was just hung, so the next to come is one who has not been met yet, not a friend
  async function call() {   // the director is about to send somebody: if something they did has called one up, that one comes, and says so
    const open = T.calls.filter(i => !healed(L.calls[i][1]) && !said.has(key(L.calls[i][2])) && L.calls[i][1] !== lastHead); T.calls = T.calls.filter(i => !healed(L.calls[i][1])); decided = true; const asked = summon || due; summon = due = false;
    if (asked && !open.length) { const d = pick((D().list ?? []).filter(d => !healed(d.id) && (d.id !== lastHead || S.healed.length > 7))); calling = true; D().next = 45; try { if (!d || !await D().spawn(d.id, { auto: true })) D().next = 3; } catch (e) { console.warn('story: call', e.message); } finally { calling = false; } return; }
    if (!open.length || !asked && T.heads && random() < .2) return; calling = true; D().next = 45;
    const wish = open.filter(i => L.calls[i][0].startsWith('wish')), deeds = open.filter(i => !wish.includes(i)), i = deeds.length && (random() < .65 || !wish.length) ? (random() < .6 ? deeds.at(-1) : pick(deeds)) : pick(wish), [, id, line] = L.calls[i];
    try { const d = await D().spawn(id, { line, home: false, auto: true }); if (d) { T.calls = T.calls.filter(k => k !== i); mark(line); } else { D().next = 20; decided = false; } } catch (e) { console.warn('story: call', e.message); } finally { calling = false; }
  }
  G.on('demon', (state, d) => {
    if (state === 'appear' || state === 'visit') decided = false;
    if (state === 'appear') { token++; cameAt = G.time; lastHead = d.id; T.heads++; const h = T.heads; later(h === 1 ? L.demon.first : L.demon.second, { pri: 9, gap: .5, until: T.clock + 36, when: () => guest()?.state === 'drift' && (h === 1 || h > 1 && !S.healed.length) }); }
    else if (state === 'tap') { token++; drop(); }
    else if (state === 'greet') later(L.demon.visit, { pri: 4, gap: 1.2, until: T.clock + 25 });
    else if (state === 'leave') { if (healed(d.id) && !T.hung.includes(d.id) && !lights[d.id]) { light(d.id, 'carry', d.pos); aboutLight(); } else if (!healed(d.id) && G.time - fightEnd > 12) { const q = L.demon.left[T.left++]; if (q) later(q, { pri: 5, gap: 1, until: T.clock + 14 }); } }
  });
  const drop = () => { Q.length = 0; hold_(false); }; let fightEnd = -99;
  const aboutLight = () => { if (S.healed.length === 1) later(L.light.first, { pri: 4, gap: 2.5, until: T.clock + 90, light: true }); else later(pick(L.light.more.filter(e => !heard(e))) ?? [], { pri: 4, gap: 5, until: T.clock + 60, light: true }); };
  G.on('fight', (state, info) => {
    if (state === 'start') { token++; drop(); unwait(); fightIn = H.inside(G.me.pos); fights++; }
    if (state !== 'end') return; fightEnd = G.time; silence = 0; idleT = 0; const id = info?.id, log = info?.log ?? {}; if (!info?.healed) { later(L.demon.unfinished, { pri: 5, gap: 2 }); return; }
    if (fightIn) later(L.demon.roof, { pri: 8, gap: 1.6, until: T.clock + 30 }); if (L.demon.after[id]) later(L.demon.after[id], { pri: 7, gap: 2, until: T.clock + 80 });
    if (fights > 1 || !fightIn) later(log.force ? L.demon.force : log.avoid ? L.demon.avoid : L.demon.clean, { pri: 2, gap: 9, until: T.clock + 120 });
  });

  // ================ hand in hand, and asking each other
  let handT = 0, joining = false; const hold_ = on => { if (on) { handT = 40; G.moves?.hold?.(true); } else if (handT > 0) { handT = 0; G.moves?.hold?.(false); } };
  const beside = async () => { const me = G.me, o = G.other, s = (o.pos.x - me.pos.x) * cos(me.yaw) - (o.pos.z - me.pos.z) * sin(me.yaw) >= 0 ? 1 : -1; tmp.set(me.pos.x + cos(me.yaw) * .62 * s, me.pos.y, me.pos.z - sin(me.yaw) * .62 * s); G.world.resolve?.(tmp, .27); if (hypot(tmp.x - me.pos.x, tmp.z - me.pos.z) > .45) await G.moves?.walkTo?.(o, tmp.x, tmp.z, me.yaw, { secs: 2.4 }); };
  // through their eyes at home: face to face, an arm apart, each turned a little so that the hands can meet; a look down at the hands, then up again (the player's own look always wins)
  const TURN = .46, REACH = .92, glide = (secs, to, own) => { const c = G.c, v = G.view, y0 = c.yaw, p0 = c.pitch, n0 = v.near ?? 0; return over(secs, k => { const r = G.raw; if (own && (own.off ||= abs(r?.lookX ?? 0) + abs(r?.lookY ?? 0) > .004)) return; if (to.yaw !== undefined) c.yaw = wrap(y0 + wrap(to.yaw - y0) * k); if (to.pitch !== undefined) c.pitch = p0 + (to.pitch - p0) * k; if (to.near !== undefined) v.near = n0 + (to.near - n0) * k; }); };
  const go = (w, x, z, yaw, secs) => Promise.race([Promise.resolve(G.moves?.walkTo?.(w, x, z, wrap(yaw), { secs })), G.wait(secs + 1.1)]), room4 = (x, z) => { tmp.set(x, G.me.pos.y, z); G.world.resolve?.(tmp, .27); return hypot(tmp.x - x, tmp.z - z) < .12; };
  // whoever the player is looks one way and may have to step back or aside: feet that keep facing where the eyes look
  const step = (w, x, z, yaw, secs) => new Promise(done => { let t = 0, turn = 0; const pace = { x: 0, z: 0 }, off = G.addUpdate(dt => { t += dt; const dx = x - w.pos.x, dz = z - w.pos.z, d = hypot(dx, dz), there = d < .07 || t > secs; if (there) turn += dt; const s = there ? 0 : min(.7, max(.2, d * 1.9)) / d; pace.x = dx * s; pace.z = dz * s; if (G.moves?.seated?.(w) && t < secs) return; w.go = pace; w.face = wrap(yaw); if (there && (abs(wrap(w.yaw - yaw)) < .06 && abs(w.turn ?? 0) < .12 || turn > 1.2)) { off(); w.go = w.face = null; done(); } }); });
  // both to their places, the other one round the front and never through the player; then each a little aside
  async function facing(ax, az, bx, bz) {
    const me = G.me, o = G.other, y = Math.atan2(bx - ax, bz - az), rel = wrap(Math.atan2(o.pos.x - ax, o.pos.z - az) - y), s = wrap(y - me.yaw) >= 0 ? 1 : -1; G.moves?.act?.(o, 'look', { secs: .2 })?.catch?.(() => {});   // lets go of whatever they were looking at, it would turn them back
    const round = async () => { if (abs(rel) > 1.1) { const e = y + (rel >= 0 ? 1 : -1) * 1.05; if (room4(ax + sin(e) * 1.0, az + cos(e) * 1.0)) await go(o, tmp.x, tmp.z, undefined, 2.4); } await go(o, bx, bz, y + PI + s * TURN, 2.2); }; await Promise.all([step(me, ax, az, y - s * TURN, 2.6), round()]);
    for (let k = 0; k < 2; k++) { await G.wait(.2); const u = across(), a = wrap(u - me.yaw), b = wrap(u + PI - o.yaw); if (abs(a) > .36 && abs(b) > .36 && a * b < 0) break; await Promise.all([step(me, me.pos.x, me.pos.z, u - s * TURN, .1), step(o, o.pos.x, o.pos.z, u + PI + s * TURN, .1)]); }
  }
  const across = () => Math.atan2(G.other.pos.x - G.me.pos.x, G.other.pos.z - G.me.pos.z);
  const level = () => max(-.02, min(.15, (G.me.eye - G.other.eye) * .8)) || 0;   // the pitch that has the other face in the upper half, above the words
  async function join() {   // resolves when the hands have met, with what lets the eyes come up again
    const me = G.me, o = G.other, none = () => {}; if (G.view.first < .5 || !H.inside(me.pos)) { await beside(); hold_(true); return none; }
    const y0 = across(); let y = y0, ok = false; for (const e of [0, .5, -.5, 1, -1, 1.6, -1.6]) { y = y0 + e; if (room4(me.pos.x + sin(y) * REACH, me.pos.z + cos(y) * REACH)) { ok = true; break; } }
    const own = { off: false }, bx = ok ? tmp.x : o.pos.x, bz = ok ? tmp.z : o.pos.z; await Promise.all([facing(me.pos.x, me.pos.z, bx, bz), glide(.9, { yaw: Math.atan2(bx - me.pos.x, bz - me.pos.z), pitch: .1 }, own)]); hold_(true); await glide(.8, { yaw: across(), pitch: .80 }, own); return () => glide(1.1, { pitch: level() }, own);
  }
  const body = new THREE.Mesh(new THREE.CapsuleGeometry(.27, 1.15, 4, 10), new THREE.MeshBasicMaterial()); body.visible = false; G.scene.add(body); const chest = V(); let dwell = 0;
  G.interact.add({ id: 'partner', kind: 'partner', get object() { return G.other.man; }, pick: body, at: chest, r: .8, first: -.30, label: () => G.other.name, when: () => T.awake && !scene && !G.moves?.seated?.(G.other) && !hanging, async use() {
    await cutIn(); const P = L.partner, holding = G.moves?.holding, o = G.other; dwell = -6; if (G.view.first < .5) G.moves?.act?.(o, 'look', { target: G.me.man, secs: 3 })?.catch?.(() => {}); const i = await ui.choose([{ text: holding ? P.options.free : P.options.take }, { text: P.options.ask }, { text: P.options.eyes }]);
    if (i === 0) { if (holding) { handT = 1; hold_(false); G.moves?.hold?.(false); } else { joining = true; try { const up = await join(), ex = P.hand[o === G.him ? 'H' : 'K'], fresh = !heard(ex); grow(.1); if (fresh) await tell(ex.slice(0, 1), { scene: true }); else await G.wait(1.4); await Promise.all([up(), tell(ex.slice(1), { scene: true })]); } finally { joining = false; } } }
    else if (i === 1) { const c = o === G.him ? 'H' : 'K', q = [...P[c]]; if (S.healed.length > 1) q.unshift(P.healed[c]); const l = q.find(t => !said.has(key(t))); if (l) { G.moves?.act?.(o, 'look', { target: G.me.man, secs: 2.5 })?.catch?.(() => {}); const r = await tell([[c, l]], { scene: true }); if (r === 'ok' || r === 'cut') grow(.2); } else await Promise.race([G.moves?.act?.(o, 'hug', { target: G.me, secs: 3 }), G.wait(4.5)]); }
    else if (i === 2) await G.swap(); } });
  G.on('swap', () => { unwait(); if (!walkMode()) return; T.swaps++; T.taught.swap = 1; later(L.swapped[G.me.id], { pri: 5, gap: .8, until: T.clock + 10 }); });

  // ================ outside: any Joshua tree they walk up to
  const trees = []; { const C = G.world.colliders ?? [], k = C.findIndex(c => c.x === -4.6 && c.z === 9.5); if (k >= 0) for (let i = k; i < min(C.length, k + 170); i++) if (C[i].r > .14 && C[i].r < .36) trees.push(C[i]); }
  const bark = V(); let tree = null, treeD = 1e9; const nearTree = () => { treeD = 1e9; const p = G.me.pos; for (const c of trees) { const d = hypot(c.x - p.x, c.z - p.z) - c.r; if (d < treeD) { treeD = d; tree = c; } } if (tree) { const x = p.x - tree.x, z = p.z - tree.z, l = hypot(x, z) || 1; bark.set(tree.x + x / l * tree.r, G.height(tree.x, tree.z) + 1.25, tree.z + z / l * tree.r); } };
  G.interact.add({ id: 'joshua', at: bark, r: 2.3, label: L.tree.label, when: () => T.awake && out && treeD < 2 && T.tree.length < 4, async use() {
    await cutIn(); const left = L.tree.options.filter(o => !T.tree.includes(o[0])); if (!left.length) { T.tree.push('again'); await tell(L.tree.again, { scene: true }); return; }
    const i = await ui.choose(left.map(o => ({ text: o[1] })), said.has(key(L.tree.prompt)) ? undefined : L.tree.prompt); mark(L.tree.prompt); if (i < 0) return; const c = left[i][0]; T.tree.push(c);
    if (c === 'palm') { G.audio?.play?.('tap', { at: bark, gain: .4 }); G.moves?.act?.(G.me, 'reach', { target: bark, secs: 4 })?.catch?.(() => {}); await G.wait(1); } else if (c === 'stand') { await beside(); hold_(true); } else for (const w of G.pair) G.moves?.act?.(w, 'look', { target: tmp.copy(bark).setY(bark.y + 2).clone(), secs: 4 })?.catch?.(() => {});
    G.emit('did', 'outside:tree', c); await tell(L.tree[c], { scene: true }); } });

  // ================ morning
  async function morning() {
    T.awake = true; T.up = T.clock; idleT = 0; moved = 0; token++; drop(); const day = T.day;
    if (day > 1) { await G.wait(1); await tell(L.mornings[min(4, day)] ?? [], { must: true }); if (T.hung.length) later(L.stillLit, { pri: 2, gap: 6 }); begun = true; return; }
    try {
      await G.wait(.8); await tell(pick(L.morning), { must: true, late: 5 }); if (free() && !out && still > .5 && G.me.speed < .15) await wish();   // whoever is already up and about is asked at the first quiet moment, see think()
      if (moved < 1.2 && !dids && !T.taught.walk) await tell(L.teach.walk, { must: true, late: 5 });
    } finally { T.taught.walk = 1; begun = true; T.up = T.clock; }
  }
  const wish = () => asScene(async () => { T.wishAt = T.clock; mark(L.wish.prompt); const i = await ui.choose(L.wish.options.map(o => ({ text: o[1] })), L.wish.prompt); if (i < 0) return; T.wish = L.wish.options[i][0]; note('wish=' + T.wish); await tell(L.wish[T.wish], { scene: true }); });
  let begun = false; G.on('intro', () => { T.awake = false; begun = false; }); G.on('awake', () => { morning().catch(e => console.error('story', e)); });

  // ================ evening: three lights, or six, and the choice to call it a day
  const near = m => G.house.inside(G.me.pos) && hypot(G.me.pos.x - string.x, G.me.pos.z - string.z) < m, asScene = f => G.interact.busy ? Promise.resolve() : G.interact.run({ id: 'story', use: async () => { scene = true; quiet(); try { await f(); } finally { scene = false; quiet(); silence = 0; idleT = 0; } } });
  const over = (s, f) => { let t = 0; const off = G.addUpdate(dt => { t += dt; f(ease(t / s)); }); return G.wait(s).then(() => { off(); f(1); }); };
  // the day ends: hand in hand in front of the stove, the string behind the one they look at, and the lids come down on that
  async function night(n) {
    const E = L.evening, v = G.view, me = G.me, o = G.other, k0 = n < 6 ? 0 : 1, say = [k0, 0, 1, 2, 3].map(i => E.night[i]).find(e => !heard(e)) ?? [], P = me.pos, a = V(), b = V(), D = hypot(P.x - string.x, P.z - string.z), out_ = max(-1.25, min(-.35, wrap(Math.atan2(P.x - string.x, P.z - string.z)))); let y = 0;   // far enough back for the string to be seen over a shoulder, on the open side of the hearth
    for (const [e, d] of [[out_, min(3.3, max(2.5, D))], [-.8, 2.5], [-.6, 2.7], [-1, 2.7]]) { a.set(string.x + sin(e) * d, 0, string.z + cos(e) * d); y = e + PI; b.set(a.x + sin(y) * REACH, 0, a.z + cos(y) * REACH); if (room4(a.x, a.z) && room4(b.x, b.z)) break; }
    hold_(false); v.auto = false; v.want = 1; o.stay = true;
    try {
      G.audio?.music?.('healed'); await Promise.all([facing(a.x, a.z, b.x, b.z), glide(2.6, { yaw: y, pitch: .10, near: .40 })]); G.moves?.hold?.(true); G.arms?.bond?.(true, .6);
      await glide(.9, { yaw: across(), pitch: .74, near: .15 }); await G.wait(1); await Promise.all([glide(1.2, { yaw: across(), pitch: level(), near: .30 }), tell(say.slice(0, 1), { scene: true })]); await G.wait(.6);
      await Promise.all([tell(say.slice(1), { scene: true }), over(3.4, k => { ui.lids(1 - k); me.shut = k; })]); await G.wait(1.2);
    } finally { G.arms?.bond?.(false); G.moves?.hold?.(false); o.stay = false; v.auto = true; v.near = 0; }
  }
  let winding = false, toBed = false; async function evening(n, now) {   // now: they asked for it, at the string
    winding = true; toBed = false; const E = L.evening; try {
      if (!now && T.eve < n && !T.eves.includes(n)) { T.eves.push(n);
        if (n === 3) { if (T.wish && !await all([E[T.wish]])) return; const part = E.parts.find(p => !p[0] || did(p[0]) || T.t[p[0]] !== undefined)[1]; if (!await all([[E.best, ['H', part], ...E.yours]])) return; } else if (!await all([E.six])) return; }
      for (let w = 0; !now && w < 8 && !(free() && G.me.speed < .15); w += .2) await G.wait(.2); if (!free() || !near(5.5) || guest()) return; T.eve = max(T.eve, n); let i = now ? 0 : 1;
      await asScene(async () => { if (!now) { const ask_ = E.prompt[n === 3 ? 0 : 1]; mark(ask_); i = await ui.choose(E.options.map(text => ({ text })), ask_); if (i !== 0) { await tell(E.stay[n === 3 ? 0 : 1], { scene: true }); return; } } if (D()?.current) D().dismiss?.(); await night(T.hung.length); });
      if (i !== 0) return; D()?.dismiss?.(); if (G.moves?.rest) G.moves.rest(); await G.wait(.4); G.me.shut = 0; T.day++; G.audio?.music?.('home'); if (G.intro) await G.intro(); else { ui.lids(1); G.emit('awake'); }
    } finally { winding = false; }
  }
  // the string itself can be touched: call the next one, or call it a day
  const strung = new THREE.Mesh(new THREE.BoxGeometry(2.7, .44, .30), new THREE.MeshBasicMaterial()); strung.visible = false; strung.position.copy(string).sub(H.group.position).setY(1.93); strung.rotation.y = -PI / 4; bulbs.parent.add(strung);
  G.interact.add({ id: 'string', object: bulbs, pick: strung, at: string.clone().setY(H.FLOOR + 1.96), r: 3.1, label: L.string.label, when: () => T.awake && begun && !scene && !winding && !hanging && T.hung.length > 0 && T.hung.length < N && !T.fin && !guest(), async use() {
    await cutIn(); const O = L.string.options, list = [O.next, ...T.hung.length >= 3 ? [O.end] : [], O.look], p = L.string.prompt, i = await ui.choose(list.map(text => ({ text })), said.has(key(p)) ? undefined : p); mark(p); if (i < 0) return;
    if (list[i] === O.end) toBed = true; else { const ex = L.string[list[i] === O.next ? 'next' : 'look'].find(e => !heard(e)); if (ex) await tell(ex, { scene: true }); if (list[i] === O.next) summon = true; } } });

  // ================ the whole string: at the mirror, where they began
  async function finale() {
    winding = true; waiting = null; const F = L.finale, c = G.c, v = G.view; try {
      await asScene(async () => { if (D()?.current) D().dismiss?.();
        const me = G.me, o = G.other, q = SIDE, y0 = c.yaw, p0 = c.pitch, n0 = v.near ?? 0, t = G.time; hold_(false); v.auto = false; v.want = 1; o.stay = true;
        for (const id in lights) light(id, 'orbit'); G.audio?.music?.('healed');
        const gone = Promise.all([step(me, spot.x, spot.z, faceAt, 4), G.moves?.walkTo?.(o, q.x, q.z, faceAt, { secs: 5 })]); await Promise.all([Promise.race([gone, G.wait(5.5)]), over(2.6, k => { c.yaw = wrap(y0 + wrap(faceAt - y0) * k); c.pitch = p0 + (.03 - p0) * k; v.near = n0 + (.55 - n0) * k; })]);
        G.moves?.hold?.(true); G.arms?.bond?.(true, .5); await G.wait(.6); await tell(F.say, { scene: true, on: l => F.named[F.say.indexOf(l)]?.forEach((id, k) => { if (lights[id]) lights[id].swell = -.35 - k * 1.15; }) }); if (T.wish) await tell(F.wish[T.wish], { scene: true });
        mark(F.prompt); const low = G.canvas?.clientHeight < 500, p1 = c.pitch, n1 = v.near; if (low) await glide(.7, { pitch: p1 + .20, near: .30 });   // on a short screen the faces move up, clear of the answers
        const i = await ui.choose(F.options.map(x => ({ text: x[0] })), F.prompt); if (low) glide(.9, { pitch: p1, near: n1 }); await over(.7, k => { orbK = 1 - .35 * sin(PI * k); }); orbK = 1; await tell(F.options[max(0, i)][1], { scene: true }); await tell(F.vow, { scene: true });
        const lid = (a, b, s) => over(s, k => { const e = a + (b - a) * k; ui.lids(e); me.shut = 1 - min(1, e * 1.15); }); const line = tell(F.close, { scene: true }); await lid(1, 0, 2.2); await line; await G.wait(.5);
        for (let k = 0; k < T.hung.length; k++) { douse(T.hung[k]); shine(k, 1); } T.fin = 'done'; S.ending = 'nine'; T.eve = 9; G.arms?.bond?.(false); G.moves?.hold?.(false); await lid(0, .5, .6); await lid(.5, .1, .14); await lid(.1, 1, .8); ui.lids(1); me.shut = 0; o.stay = false; v.auto = true; G.audio?.music?.('home'); over(1.2, k => { v.near = .55 * (1 - k); }); await tell(F.after, { scene: true }); });
    } finally { winding = false; G.other.stay = false; if (T.fin === 'go') T.finAt = T.clock; }
  }
  // until they come, the other one goes ahead and waits at the mirror, as long as both are in the room
  let waiting = null, sentAt = 0; const unwait = () => { if (waiting?.stay === true) waiting.stay = false; waiting = null; };
  function ahead() {
    const o = G.other, on = T.fin === 'go' && !winding && !scene && walkMode() && room === 'living' && roomT > 2 && T.clock - T.finAt > 6 && !guest(); if (!on) { if (waiting) unwait(); return; } const q = SIDE, late = waiting === o && T.clock - sentAt > 12 && hypot(o.pos.x - q.x, o.pos.z - q.z) > .8; if (o.stay && !late || G.interact.busy || ui.choosing || G.moves?.holding || !G.moves?.walkTo) return;
    waiting = o; sentAt = T.clock; o.stay = true; G.moves.walkTo(o, q.x, q.z, Math.atan2(string.x - q.x, string.z - q.z), { secs: 9 })?.catch?.(() => {});
  }

  // ================ the day itself
  let idleT = 0, moved = 0, still = 0, room = null, roomT = 0, out = false, outT = 0, dist = 0, farOut = false, tick = 0, nextTalk = 80, thinking = false; const porch = H.at(8.4, 0, 1.65);
  const NUDGE = [26, 60, 110, 190, 320], stand = s => still > s && !G.moves?.seated?.(G.me), close = () => hypot(G.me.pos.x - G.other.pos.x, G.me.pos.z - G.other.pos.z) < 2.3;
  const at = w => !w || (w === 'in' ? !out : w === 'out' ? out && outT > 4 : w === 'porch' ? out && hypot(G.me.pos.x - porch.x, G.me.pos.z - porch.z) < 6 : room === w && roomT > 1.5);
  const quiet = () => { const d = D(); if (d) d.quiet = scene || winding || talking || !begun || hanging || !dids && !T.heads && T.clock - (T.up ?? 0) < 40; };
  const recall = e => { let t = -1; for (const k of e.did) { if (T.t[k] === undefined) return false; t = max(t, T.t[k]); } return T.clock - t >= (e.after ?? 25) && at(e.at) && (!e.far || farOut) && (!e.back || (T.homeAt ?? -1) > t && T.clock - T.homeAt < 25) && (!e.need || healed(e.need)) && (!e.healed || (Array.isArray(e.healed) ? e.healed.every(healed) : S.healed.length >= e.healed)); };

  // one thing at a time, the most pressing first. Returns a promise while something is being said, or nothing
  function think() {
    if (!begun || talking || scene || winding || !free()) return;
    while (Q.length && Q.some(q => T.clock > q.until)) Q.splice(Q.findIndex(q => T.clock > q.until), 1);
    for (const q of Q) { if (silence < q.gap || q.when && !q.when()) continue; Q.splice(Q.indexOf(q), 1); return tell(q.ex, { must: q.pri >= 9 }).then(r => { if (r === 'ok' || r === 'cut') q.then?.(); }); }
    const g = guest(); if (g) { if (g.state === 'drift' && G.time - cameAt > 18 && idleT > 11 && silence > 5) return tell(L.demon.waiting); return; }
    const n = T.hung.length, carried = Object.values(lights).filter(q => q.mode === 'carry').length;
    if (toBed) return evening(n >= 6 ? 6 : 3, true);
    if (T.fin === 'go') {   // the mirror waits, and the day goes on around it: a reminder now and then, never a silent house
      if (!Q.length && room === 'living' && hypot(G.me.pos.x - spot.x, G.me.pos.z - spot.z) < 2.4) return finale(); const f = L.finale.follow.find(e => !heard(e));
      if (f && silence > 4 && T.clock - max(T.finAt, T.hintAt ?? -99) > (T.hintAt === undefined ? 20 : 75)) { T.hintAt = T.clock; return tell(f); } if (T.clock - T.finAt < 24) return; }
    if (n >= 9 && !T.fin && !Q.length) return toMirror();
    if (carried && !hanging && near(3.5) && silence > .8) return hangAll();
    if (!T.fin && !Q.length && silence > 1.2) { if (n >= 6 && n < 9 && T.eve < 6 && near(4)) return evening(6); if (n >= 3 && n < 6 && T.eve < 3 && near(4)) return evening(3); }
    if (carried && T.clock - (T.askedLight ?? 0) > 100 && silence > 25) { T.askedLight = T.clock; return tell(L.light.waiting); }
    if (!T.wish && T.day === 1 && n < 3 && !out && stand(1) && close() && silence > 3 && T.clock - (T.wishAt ?? -99) > 45) return wish();
    // teaching, only what they have not found out themselves
    if (!T.taught.touch && silence > 2) { if (dids) T.taught.touch = 1; else if (moved > 1.8 || T.clock - T.up > 9) { T.taught.touch = 1; return tell(L.teach.touch); } }
    if (!T.taught.swap && silence > 8 && (dids > 3 || T.clock - T.up > 150) && close()) { T.taught.swap = 1; if (!T.swaps) return tell(L.teach.swap); }
    if (silence > 1.5 && out && outT > 1.2 && !heard(L.outside.first)) return tell(L.outside.first);
    if (!T.taught.view && out && outT > 15 && silence > 4 && hands() !== 'touch') { T.taught.view = 1; return tell(L.teach.view); }
    if (silence > 1.5 && !out && farOut && T.clock - (T.homeAt ?? 0) < 8) { farOut = false; return tell(L.outside.home); }
    if (silence > 12 && !out && roomT > 1.4 && L.rooms[room] && !T.t['room:' + room]) { T.t['room:' + room] = T.clock; if (!Object.keys(S.did).some(k => k.startsWith(room + ':'))) return tell(L.rooms[room]); }
    if (silence > 9 && out) { const p = G.me.pos; if (hypot(p.x + 74, p.z - 92) < 46 && !heard(L.outside.wreck)) return tell(L.outside.wreck); if (hypot(p.x - 42, p.z - 176) < 42 && !heard(L.outside.gate)) return tell(L.outside.gate); if (treeD < 7 && treeD > 2 && !heard(L.outside.arms)) return tell(L.outside.arms); if (dist > 34 && !heard(L.outside.back)) return tell(L.outside.back); if (dist > 55 && moved > 60 && !heard(L.outside.prints)) return tell(L.outside.prints); }
    if (silence > 16) {
      if (stand(1.6) && close()) for (const a of L.asks) if (!T.asked.includes(a.did) && recall({ did: [a.did], after: a.after })) return question(a);
      for (const e of L.echoes) if (!heard(e.say) && recall(e)) return tell(e.say);
      if (stand(1) && close() && !carried && T.clock - (T.closerAt ?? -99) > 100) for (const e of L.closer) if (S.bond >= e.bond && !heard(e.say)) return closer(e);
    }
    if (idleT > NUDGE[min(T.nudges, 4)] && silence > 12) { T.nudges++; idleT = 0; const w = G.other === G.him ? 'H' : 'K', open = L.idle.filter(q => !did(q.key) && !said.has(key(q[w])) && !said.has(key(q[w === 'H' ? 'K' : 'H'])) && !(q.key === 'outside' && out)); if (open.length && (T.nudges % 3 || T.nudges < 3)) { const q = open.find(q => q.key === 'living:feel' && T.clock > 200) ?? pick(open.slice(0, 4)); return tell([[w, q[w]]]); } const s = L.stillness.find(e => !heard(e)); if (s) return tell(s); }
    if (silence > nextTalk) { nextTalk = 75 + random() * 70; const o = L.banter.filter(b => !heard(b.say) && at(b.at) && S.healed.length >= (b.healed ?? 0) && S.bond >= (b.bond ?? 0)), late = o.filter(b => b.healed || b.bond); if (o.length) return tell(pick(late.length && random() < .6 ? late : o).say); }
  }
  async function question(a) { T.asked.push(a.did); await asScene(async () => { G.moves?.act?.(G.other, 'look', { target: G.me.man, secs: 4 })?.catch?.(() => {}); const i = await ask(a.say[0], a.options.map(o => o[0])), q = a.options[i]; if (!q) return; grow(q[2]); await tell(q[1], { scene: true }); }); }
  async function closer(e) { T.closerAt = T.clock; if (await tell(e.how === 'hand' ? e.say.slice(0, 1) : e.say) !== 'ok') return; if (!free()) return; await asScene(async () => { if (e.how === 'hug') await Promise.race([Promise.resolve(G.moves?.act?.(G.other, 'hug', { target: G.me.man, secs: 3.2 })).catch(() => {}), G.wait(6)]); else { const up = await join(); G.arms?.bond?.(true, .45); G.wait(1.6).then(up); G.wait(7).then(() => { if (walkMode()) G.arms?.bond?.(false); }); } await tell(e.how === 'hug' ? e.after : e.say.slice(1), { scene: true }); }); }

  G.addUpdate((dt, i) => {
    const r = G.raw ?? i, me = G.me, active = r.press?.size || r.taps?.length || hypot(r.x, r.y) > .1 || abs(r.lookX) + abs(r.lookY) > .002; if (active) { device = r.device ?? device; idleT = 0; if (r.press?.has?.('view')) T.taught.view = 1; }
    moveLights(dt); if (!T.awake) return; const w = walkMode(); if (w) { T.clock += dt; if (!G.interact.busy) idleT += dt; } else idleT = 0; silence = showing() || ui.choosing ? 0 : silence + dt; moved += me.speed * dt; still = me.speed < .15 ? still + dt : 0;
    const o = G.other; chest.set(o.pos.x, o.man.position.y + 1.18, o.pos.z); body.position.set(o.pos.x, o.man.position.y + .86, o.pos.z); if (handT > 0 && ((handT -= dt) <= 0 || !w || G.interact.busy && !scene && !joining && !talking && !ui.choosing && handT < 38)) { handT = 1; hold_(false); }
    if (++tick % 6 || !w) return; const step = dt * 6, inn = H.inside(me.pos), q = inn ? H.roomAt(me.pos.x, me.pos.z) : null; if (q !== room) { room = q; roomT = 0; } else roomT += step; if (inn === out) { out = !inn; outT = 0; if (inn) T.homeAt = T.clock; else T.t.outside ??= T.clock; } else outT += step;
    dist = hypot(me.pos.x - H.HOME.x, me.pos.z - H.HOME.z); if (out && dist > 24) farOut = true; if (out) nearTree(); else treeD = 1e9;
    // looking at the other one for a moment, standing: a light settles on them, too
    const f = G.interact.focus, dx = chest.x - G.cam.position.x, dz = chest.z - G.cam.position.z, d = hypot(dx, dz), third = G.view.first < .5, look = (third ? hypot(o.pos.x - me.pos.x, o.pos.z - me.pos.z) < 1.6 && still > 1.2 : d < 2.1 && (dx * sin(G.c.yaw) + dz * cos(G.c.yaw)) / d > .92 && still > .5) && begun && !talking && !showing() && !D()?.current; dwell = look && (!f || f.id === 'partner') ? min(3, dwell + step) : dwell < 0 ? dwell + step : 0; partner.r = dwell > (third ? 0 : 1.6) ? 2.3 : .8;
    for (const id of S.healed) if (!T.hung.includes(id) && !lights[id] && D()?.current?.id !== id) { light(id, 'carry', chest); aboutLight(); }
    quiet(); ahead(); const dm = D(); if (dm?.next > 10) decided = false; if (dm && !dm.current && !calling && (summon || !decided && dm.next < 2.6) && begun && !dm.quiet && free()) call();
    if (!thinking) { const p = think(); if (p) { thinking = true; Promise.resolve(p).catch(e => console.error('story', e)).finally(() => { thinking = false; }); } }
  });
  const partner = [...G.interact.items].find(q => q.id === 'partner');
  G.story = { state: T, tell, later, queue: Q, lights, trees, begin: morning, quiet, get out() { return out; }, get silence() { return silence; }, get begun() { return begun; }, get dwell() { return dwell; }, get talking() { return talking; } };
  // a reload in the middle of the day goes on with it; and if they were quicker than this file, the morning starts now
  if (T.awake) begun = true; else if (!G.test && walkMode()) morning().catch(e => console.error('story', e));
}
