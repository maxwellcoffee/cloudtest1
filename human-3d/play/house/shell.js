// The building: the front door, the living-room blinds, and a few things on the porch
const PITCH = .043, STACK = .0042, RAIL = .018, { min, max, abs, sin, cos, exp, floor, round, PI } = Math, ease = t => t * t * (3 - 2 * t);
const pick = (() => { const last = new Map(); return L => { let i; do i = floor(Math.random() * L.length); while (L.length > 1 && i === last.get(L)); last.set(L, i); return L[i]; }; })();

// One blind: every slat keeps its own shape, only its height and tilt change. Vertices are sorted into slats once, by height, in the lowered state they were built in.
function makeBlind(part, id, axis, sign, tilt0) {
  const root = part.node('blind_' + id), cords = part.node('cords_' + id), mesh = root?.isMesh ? root : root?.children.find(c => c.isMesh); if (!mesh) return null;
  const p = mesh.geometry.attributes.position, n = mesh.geometry.attributes.normal, P0 = p.array.slice(), N0 = n.array.slice(), count = p.count; let low = 0; for (let i = 0; i < count; i++) low = min(low, P0[i * 3 + 1]);
  const N = round((-low - RAIL) / PITCH), full = N * PITCH, slot = new Uint8Array(count), a = axis === 'x' ? 0 : 2; for (let i = 0; i < count; i++) slot[i] = min(N, max(0, floor(-P0[i * 3 + 1] / PITCH)));
  const b = { mesh, down: 1, tilt: tilt0, want: 1, wantTilt: tilt0, id }, pull = cords;
  b.apply = () => {
    const L = max(b.down * full, N * STACK), da = (b.tilt - tilt0) * PI / 180 * sign;
    for (let i = 0; i < count; i++) { const k = slot[i], y0 = k < N ? -(k + .5) * PITCH : -full, y1 = k < N ? -min((k + .5) * PITCH, L - (N - k - .5) * STACK) : -L, hung = (k + .5) * PITCH <= L - (N - k - .5) * STACK, o = i * 3, u = P0[o + a], v = P0[o + 1] - y0;
      if (k === N) { p.array[o + 1] = y1 + v; continue; } const d = hung ? da : -tilt0 * PI / 180 * sign, C = cos(d), S = sin(d), nu = N0[o + a], nv = N0[o + 1];   // turned about the slat's own axis
      p.array[o + a] = u * C + v * S * b.h; p.array[o + 1] = y1 - u * S * b.h + v * C; n.array[o + a] = nu * C + nv * S * b.h; n.array[o + 1] = -nu * S * b.h + nv * C; }
    p.needsUpdate = n.needsUpdate = true; mesh.geometry.computeBoundingSphere(); if (pull) pull.scale.y = max(.03, L / full);
  };
  b.h = axis === 'x' ? -1 : 1; mesh.frustumCulled = false;
  b.update = dt => { if (abs(b.want - b.down) < 1e-4 && abs(b.wantTilt - b.tilt) < .05) return; const s = dt * .55; b.down += max(-s, min(s, b.want - b.down)); b.tilt += max(-dt * 70, min(dt * 70, b.wantTilt - b.tilt)); b.apply(); };
  b.settled = () => abs(b.want - b.down) < .01 && abs(b.wantTilt - b.tilt) < 1; return b;
}

export default {
  colliders: [ { x: 7.72, z: .30, r: .08, h: 2.4 }, { x: 7.72, z: 3.0, r: .08, h: 2.4 }, { x: 7.0, z: -.62, w: .55, d: 1.42, h: .85 }, { x: 7.02, z: 2.74, w: .55, d: .42, h: .5 }, { x: 7.2, z: .50, w: .50, d: .30, h: .4 },
    { x: -7.35 + .04, z: -2.09, w: .06, d: .80, h: 2 }, { x: -6.6 - .03, z: 1.09, w: .06, d: .80, h: 2 } ],
  setup(G, part) {
    const safe = async (f, s = 5) => { try { await Promise.race([f(), G.wait(s)]); } catch {} }, act = (n, o) => safe(() => G.moves?.act?.(G.me, n, o));   // whatever the body does, the thing itself goes on
    const { THREE } = G, at = G.house.at, V = (x, y, z) => at(x, y, z), did = (id, c = null) => G.emit('did', id, c), play = (n, p, gain = 1) => G.audio?.play?.(n, { at: p, gain }), who = () => G.other.name, home = () => G.house.inside(G.me.pos), out = () => !home();
    G.house.plan.steps.push({ x0: 6.67, z0: .32, x1: 7.9, z1: 2.98, y: -.02 });   // the porch slab is something you stand on

    part.root.traverse(o => { if (o.isMesh && /^(stucco|trim|carpet|plank)$/.test(o.material.name)) o.material.shadowSide = THREE.DoubleSide; });   // the outer skin casts too, or the sun creeps in along the corners

    // ---- front door: opens outwards as they come close
    const door = part.node('front_door'), dp = V(6.6, 1, 1.65); let k = 0, open = false; const base = door?.rotation.y ?? 0;
    const doorStep = dt => { if (!door) return; const d = min(G.me.pos.distanceTo(dp), G.other.pos.distanceTo(dp)), want = d < (open ? 2.5 : 2.1) ? 1 : 0; if (!!want !== open) { open = !!want; play('door', dp, .8); } k += (want - k) * (1 - exp(-(want ? 4 : 2.4) * dt)); if (abs(want - k) < 1e-3) k = want; door.rotation.y = base - 1.52 * k; };

    // ---- blinds
    const blinds = { livN: makeBlind(part, 'livN', 'z', 1, 58), livE: makeBlind(part, 'livE', 'x', 1, 40), livS: makeBlind(part, 'livS', 'z', -1, 34) };
    const spot = { livN: V(2.2, 1.5, -4.5), livE: V(6.5, 1.52, -1.0), livS: V(3.3, 1.55, 3.32) };
    const reach = p => { act('reach', { target: p, secs: 1.4 }); }, move = async (b, down, tilt) => { b.want = down; b.wantTilt = tilt; play('cloth', spot[b.id], .5); for (let t = 0; t < 3.5 && !b.settled(); t += .1) await G.wait(.1); play('click', spot[b.id], .4); };
    const up = { livN: ['Good morning, mountains.', 'There. Now the tree can see out too.'], livS: ['Oh, that light. Straight onto the carpet.', 'Sun’s up. So are we. Mostly.'] }, dn = { livN: ['Cosy again.', 'And… just us and the tree.'], livS: ['Soft light. Better for napping.', 'The sun can wait outside for a bit.'] };
    for (const id of ['livN', 'livS']) { const b = blinds[id]; if (!b) continue; const t0 = b.tilt;
      G.interact.add({ id: 'blind_' + id, object: b.mesh, at: spot[id], when: home, r: id === 'livS' ? 2.3 : 2.6, label: () => b.want > .5 ? 'Raise the blind' : 'Lower the blind', async use() { const raise = b.want > .5; reach(spot[id]); await G.wait(.35); await move(b, raise ? .0 : 1, t0); did('living:blind', raise ? 'up' : 'down'); await G.ui.say(pick(raise ? up[id] : dn[id]), { who: who() }); } }); }
    { const b = blinds.livE; if (b) G.interact.add({ id: 'blind_livE', object: b.mesh, at: spot.livE, when: home, r: 2.5, label: 'Window blind', async use() {
      const o = [['Let the whole morning in', 0, 40, 'open', 'Look at that. The whole desert came to visit.'], ['Tilt the slats, just a glow', 1, 14, 'glow', 'Stripes on everything. We live in a zebra.'], ['Close them, only us two', 1, 66, 'closed', 'Good. The world can knock if it needs us.']], i = await G.ui.choose(o.map(q => ({ text: q[0] })), 'How much world today?'); const q = o[i]; if (!q) return;
      reach(spot.livE); await G.wait(.35); await move(b, q[1], q[2]); did('living:blind', q[3]); await G.ui.say(q[4], { who: who() }); } }); }

    // ---- porch: lamp switch by the door, chime, pots, bench
    const lamp = part.node('porch_lamp'), lm = lamp?.isMesh ? lamp : lamp?.children?.[0]; let lit = 0, on = false;
    if (lm) { lm.castShadow = false; lm.material = lm.material.clone(); lm.material.emissive = new THREE.Color(1, .62, .28); lm.material.emissiveIntensity = 0; const sw = V(6.52, 1.19, .93);
      G.interact.add({ id: 'porch_light', at: sw, when: home, r: 1.3, label: () => on ? 'Porch light off' : 'Porch light on', async use() { act('reach', { target: sw, secs: .9 }); await G.wait(.3); on = !on; play('switch', sw); did('living:porchlight', on ? 'on' : 'off'); await G.ui.say(on ? pick(['Porch light’s on. So we find our way back.', 'For the moths. They have so little.']) : 'The stars can take it from here.', { who: G.me.name }); } }); }
    const chime = part.node('chime'), pipes = [0, 1, 2, 3, 4, 5].map(i => part.node('chime_' + i)).filter(Boolean), cp = V(7.42, 1.95, 2.42); let ring = 0, ct = 0, tick = 0;
    if (chime) G.interact.add({ id: 'chime', object: chime, when: out, r: 2.4, label: 'Wind chime', async use() { act('reach', { target: cp, secs: 1.1 }); await G.wait(.3); ring = 1; play('chime', cp); did('porch:chime'); await G.ui.say(pick(['Six notes. Every wind finds a new song.', 'That is the doorbell for kind ghosts.', 'Shh. Wait for the last one.']), { who: who() }); } });
    const pot = V(7.0, .35, 2.74); let thirsty = true;
    G.interact.add({ id: 'pots', at: pot, when: out, r: 1.9, label: 'Water the pots', async use() { play('pour', pot, .7); const a = act('water', { target: pot, secs: 2.4 }); await G.wait(2.4); await a; did('porch:pots'); await G.ui.say(thirsty ? 'A small sip each. They are proud, not thirsty.' : 'You already did. The agave is too polite to say.', { who: who() }); thirsty = false; } });
    const seat = V(7.02, .37, -.62); let sat = false;
    const bench = part.node('bench'); if (bench) G.interact.add({ id: 'bench', object: bench, when: () => out() && !sat, r: 1.9, label: 'Sit together', async use() {
      sat = true; const z = [-.30, -.94], both = [G.me, G.other]; try {
      await Promise.all(both.map((w, i) => safe(() => G.moves?.sit?.(w, { x: seat.x, y: seat.y, z: G.house.HOME.z + z[i], yaw: PI / 2, style: 'chair' }), 6))); did('porch:bench'); await G.ui.say(pick(['Nobody out there needs anything from us.', 'I could watch those hills all day.']), { who: G.other.name });
      const i = await G.ui.choose([{ text: 'Say one thing you love here' }, { text: 'Lean in and say nothing' }, { text: 'Count the lizards' }], 'The bench is warm.');
      if (i === 0) { await G.ui.say(G.me.name === 'Max' ? 'How you hum when you think I can’t hear.' : 'How you leave the last bite for me.', { who: G.me.name }); await G.ui.say('…I thought you hadn’t noticed.', { who: G.other.name }); } else if (i === 1) { await G.wait(3); await G.ui.say('That was a good talk.', { who: G.other.name }); } else { await G.ui.say('Two. No, three. No, that one is a stick.', { who: G.other.name }); }
      did('porch:bench', ['love', 'quiet', 'lizards'][i] ?? null); } finally { await Promise.all(both.map(w => safe(() => G.moves?.stand?.(w), 4))); sat = false; } } });

    return { update(dt) {
      doorStep(dt); for (const id in blinds) blinds[id]?.update(dt);
      if (lm) { lit += ((on ? 1 : 0) - lit) * (1 - exp(-9 * dt)); lm.material.emissiveIntensity = lit * 3.2; }
      if (chime && G.me.pos.distanceTo(cp) < 14) { ct += dt; ring *= exp(-dt * .55); const A = .012 + .11 * ring, gust = .6 + .4 * sin(ct * .37); chime.rotation.set(A * .5 * gust * sin(ct * 2.1), 0, A * .6 * gust * sin(ct * 1.7 + 1)); pipes.forEach((q, i) => q.rotation.set(A * gust * sin(ct * (3.1 + i * .23) + i * 1.9), 0, A * gust * cos(ct * (2.7 + i * .31) + i))); }
    } };
  }
};
