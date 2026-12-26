// The building: the front door, the living-room blinds, and a few things on the porch
import { applyWind, leafWeights, windAt } from '../wind.js';
import { tidy, trim, CLEAR } from './yard.js';
const PITCH = .043, STACK = .0042, RAIL = .018, { min, max, abs, sin, cos, exp, floor, round, hypot, atan2, PI } = Math, ease = t => t * t * (3 - 2 * t);
const GLOW = { livS: .12, livE: .08, livN: .08, other: .07 };   // light coming through the slats
const pick = (() => { const last = new Map(); return L => { let i; do i = floor(Math.random() * L.length); while (L.length > 1 && i === last.get(L)); last.set(L, i); return L[i]; }; })();

// White paint has to read as white. The eye discounts the colour of the light on a white wall and lifts its darker parts; a camera does not. So the bounced light on the paint
// (never the sun itself) loses half its tint and is evened out a little: x the light from which on nothing is lifted, y how much, z how much of the tint goes, w the most it may lift
const PAINT = /^(wall|ceiling|popcorn|popcorn_soft|trim|board|block|wall_low|closet_wall)$/, WHITE = { high: [2.8, .54, .66, 3.4], up: [2.3, .46, .62, 2.8], wall: [1.6, .46, .55, 2.4] };   // high: the ceiling between the dark beams
export function whiten(THREE, root, H) {   // the same paint outside, on the eaves and the front door, stays as the desert lights it
  root?.traverse(o => { if (!o.isMesh) return; for (const m of [o.material].flat()) { if (!PAINT.test(m.name) || m.userData.white) continue; m.userData.white = true; const v = { value: new THREE.Vector4(...WHITE[m.name === 'ceiling' ? 'high' : /^popc/.test(m.name) ? 'up' : 'wall']) }, at = { value: new THREE.Vector2(H.HOME.x, H.HOME.z) };
  m.onBeforeCompile = s => { s.uniforms.uWhite = v; s.uniforms.uHomeAt = at; s.vertexShader = 'uniform vec2 uHomeAt;varying vec2 vHome;\n' + s.vertexShader.replace('#include <project_vertex>', '#include <project_vertex>\nvHome=(modelMatrix*vec4(transformed,1.)).xz-uHomeAt;'); s.fragmentShader = 'uniform vec4 uWhite;varying vec2 vHome;\n' + s.fragmentShader.replace('#include <lights_fragment_maps>', `#include <lights_fragment_maps>
{ const vec3 L3=vec3(.2126,.7152,.0722);float y=max(1e-4,dot(irradiance,L3)),q=y;
#ifdef USE_LIGHTMAP
q/=max(.04,dot(uHouse,L3));
#endif
if(vHome.x<6.62&&(vHome.x>0.?vHome.y<3.42&&vHome.y>-4.62:vHome.x>-5.?vHome.y<5.62&&vHome.y>-5.02:vHome.y<5.02&&vHome.y>-7.02))irradiance=mix(irradiance,vec3(y),uWhite.z)*clamp(pow(uWhite.x/q,uWhite.y),1.,uWhite.w);else ${CLEAR} }`); }; m.customProgramCacheKey = () => 'white paint'; m.needsUpdate = true; } }); }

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

import { carpet } from './carpet.js';
export default {
  colliders: [ { x0: 6.6, x1: 8.05, z0: -5.05, z1: 3.8, y0: 2.42, y1: 2.78, lid: true },   // the porch roof: the camera stays under it
    { x: 7.72, z: .30, r: .08, h: 2.4 }, { x: 7.72, z: 3.0, r: .08, h: 2.4 }, { x: 7.0, z: -.62, w: .55, d: 1.42, h: .85 },
    { x: 6.90, z: 2.75, r: .22, h: .6 }, { x: 7.27, z: 2.84, r: .14, h: .5 }, { x: 6.84, z: 2.42, r: .10, h: .3 }, { x: 7.10, z: .52, r: .18, h: .5 }, { x: 7.40, z: .50, r: .12, h: .4 },   // the pots
    { x: -7.35 + .04, z: -2.09, w: .06, d: .80, h: 2 }, { x: -6.6 - .03, z: 1.09, w: .06, d: .80, h: 2 } ],
  setup(G, part) {
    const safe = async (f, s = 5) => { try { await Promise.race([f(), G.wait(s)]); } catch {} }, act = (n, o, w = G.me) => safe(() => G.moves?.act?.(w, n, o));   // whatever the body does, the thing itself goes on
    const { THREE } = G, at = G.house.at, V = (x, y, z) => at(x, y, z), did = (id, c = null) => G.emit('did', id, c), play = (n, p, gain = 1) => G.audio?.play?.(n, { at: p, gain }), mate = () => G.pair.find(w => w !== G.me) ?? G.other, who = () => mate().name, home = () => G.house.inside(G.me.pos), out = () => !home();
    const HX = G.house.HOME.x, HZ = G.house.HOME.z, steps = G.house.plan.steps; steps.push({ x0: 6.67, z0: .32, x1: 7.9, z1: 2.98, y: -.02 });   // the porch slab is something you stand on
    steps.unshift({ x0: -.155, z0: -4.1, x1: .05, z1: -1.1, y: .24 }, { x0: -.155, z0: .5, x1: .05, z1: 1.4, y: .24 });                             // and so are the carpeted curbs of the two openings

    part.root.traverse(o => { if (o.isMesh && /^(stucco|trim|carpet|plank|wall|wall_low|board|block)$/.test(o.material.name)) o.material.shadowSide = THREE.DoubleSide; });   // the outer skin casts too, or the sun creeps in along the corners

    // the blind over the left half of the window in the movement room is closed to the sun: one clean wedge falls past it onto the boards by the rope bucket, no comb of stripes on the wall beside it. Seen by the light only
    { const o = new THREE.Mesh(new THREE.PlaneGeometry(.94, .98), new THREE.MeshBasicMaterial({ colorWrite: false, depthWrite: false, side: THREE.DoubleSide })); o.name = 'blind_shut'; o.position.set(-2.955, 1.90, -4.99); o.castShadow = true; o.receiveShadow = false; o.raycast = () => {}; o.renderOrder = -9; part.root.add(o); }

    try { tidy(G, part); trim(G); } catch (e) { console.warn('yard', e); }   // broom, hose, mat, dust
    carpet(G, part);
    whiten(THREE, part.root, G.house); { const more = () => { const q = G.house?.parts?.office?.root; q && whiten(THREE, q, G.house); }; more(); G.on?.('part', more); }   // the closet in the office wears the same paint

    // ---- first there, then the hand, then the thing. goal: house point; spots: places to stand, the best free one near by is taken
    const q0 = new THREE.Vector3(), clear = (x, z) => { q0.set(HX + x, 0, HZ + z); G.house.resolve(q0, .26); return hypot(q0.x - HX - x, q0.z - HZ - z) < .02; };
    // in first person the body turns after the camera, so the view has to come along on the way, or they are pulled off course
    let ahead = null; const viewStep = dt => { if (ahead === null || G.view.first < .5) return; const g = G.me.go, y = g && hypot(g.x, g.z) > .1 && G.me.face === null ? atan2(g.x, g.z) : ahead, e = atan2(sin(y - G.c.yaw), cos(y - G.c.yaw)); G.c.yaw += e * (1 - exp(-5 * dt)); };
    const walk = (x, z, yaw, s = 3.5) => safe(() => G.moves?.walkTo?.(G.me, HX + x, HZ + z, yaw), s);
    const touch = async (g, spots, secs = 1.3, arm = .60) => { try {
      const mx = G.me.pos.x - HX, mz = G.me.pos.z - HZ; let best = null, bc = 1e9; for (const [x, z] of spots) { const c = 2 * hypot(x - g[0], z - g[2]) + hypot(x - mx, z - mz) + (clear(x, z) ? 0 : 9); if (c < bc) { bc = c; best = [x, z]; } }
      if (best && bc < 9) { if (out() && (mz - 2.08) * (best[1] - 2.08) < 0 && mx < 7.8) { ahead = G.c.yaw; await walk(8.0, 2.05, undefined, 2.5); } const y = ahead = atan2(g[0] - best[0], g[2] - best[1]);   // round the open door, not through it
        await walk(best[0], best[1], y, g[0] === 6.48 ? 7 : 3.5); }
      const T = V(...g), dx = T.x - G.me.pos.x, dz = T.z - G.me.pos.z, d = hypot(dx, dz) || 1, k = min(1, arm / d); T.x = G.me.pos.x + dx * k; T.z = G.me.pos.z + dz * k; ahead = atan2(dx, dz); act('reach', { target: T, secs }); await G.wait(.55); } finally { ahead = null; } };
    const span = (a, b, f) => Array.from({ length: round((b - a) / .1) + 1 }, (_, i) => f(a + i * .1));

    // ---- front door: opens outwards as they come close, and then stands in the way like any door
    const door = part.node('front_door'), dp = V(6.6, 1, 1.65), leaf = { x0: 6.62, x1: 7.46, z0: 2.055, z1: 2.105, y0: 0, y1: 2, off: true }; G.house.addCollider(leaf); let k = 0, open = false; const base = door?.rotation.y ?? 0;
    const nearLeaf = w => { const x = w.pos.x - HX, z = w.pos.z - HZ; return hypot(x - min(7.46, max(6.62, x)), z - 2.08) < .30; };
    const doorStep = dt => { if (!door) return; const d = min(G.me.pos.distanceTo(dp), mate().pos.distanceTo(dp)), want = d < (open ? 2.5 : 2.1) ? 1 : 0; if (!!want !== open) { open = !!want; play('door', dp, .8); } k += (want - k) * (1 - exp(-(want ? 4 : 2.4) * dt)); if (abs(want - k) < 1e-3) k = want; door.rotation.y = base - 1.52 * k; if (k < .8) leaf.off = true; else if (leaf.off && !G.pair.some(nearLeaf)) leaf.off = false; };

    // ---- blinds. The daylight behind them comes through the slats: the sunny south one glows most, a gathered one hardly
    const blinds = { livN: makeBlind(part, 'livN', 'z', 1, 58), livE: makeBlind(part, 'livE', 'x', 1, 13), livS: makeBlind(part, 'livS', 'z', -1, 34) }, glow = [], si0 = G.world.day?.si || 1, lit0 = G.house.light?.ready ? 1 : 3;
    const shine = (o, k, b) => { o?.traverse?.(m => { if (!m.isMesh || m.material.name !== 'blind') return; m.material = m.material.clone(); m.material.emissive = new THREE.Color(1, .955, .87); glow.push([m.material, k * lit0, b]); }); };
    shine(part.node('shell_blind'), GLOW.other); for (const id in blinds) { shine(part.node('blind_' + id), GLOW[id], blinds[id]); shine(part.node('cords_' + id), GLOW[id] * .7, blinds[id]); }
    const spot = { livN: V(2.2, 1.5, -4.5), livE: V(6.5, 1.52, -1.0), livS: V(3.3, 1.55, 3.32) };
    const stand = { livN: [span(1.35, 2.1, x => [x, -4.02]), x => [x, 1.5, -4.48]], livS: [[...span(2.3, 4.3, x => [x, 2.86]), ...span(2.3, 4.3, x => [x, 2.66])], x => [x, 1.45, 3.29]], livE: [[...span(-2.0, -1.25, z => [5.38, z]), ...span(-2.0, -1.25, z => [5.0, z])], (x, z) => [6.48, 1.5, z]] };
    const reach = async id => { const [L, f] = stand[id], mx = G.me.pos.x - HX, mz = G.me.pos.z - HZ, c = id === 'livE' ? 0 : 1, cost = p => hypot(p[0] - mx, p[1] - mz) + 6 * Math.abs(p[c] - L[0][c]), free = L.filter(p => clear(...p)).sort((a, b) => cost(a) - cost(b)), p = free[0]; await touch(p ? f(...p) : [spot[id].x - HX, 1.5, spot[id].z - HZ], p ? [p] : [], 2.6, id === 'livE' ? .96 : .60); };   // the sofa stands under the east window: right up to it, and lean across
    const move = async (b, down, tilt) => { b.want = down; b.wantTilt = tilt; play('cloth', spot[b.id], .5); for (let t = 0; t < 3.5 && !b.settled(); t += .1) await G.wait(.1); play('click', spot[b.id], .4); };
    const up = { livN: ['Good morning, mountains.', 'There. Now the tree can see out too.'], livS: ['Oh, that light. Straight onto the carpet.', 'Sun’s up. So are we. Mostly.'] }, dn = { livN: ['Cosy again.', 'And… just us and the tree.'], livS: ['Soft light. Better for napping.', 'The sun can wait outside for a bit.'] };
    for (const id of ['livN', 'livS']) { const b = blinds[id]; if (!b) continue; const t0 = b.tilt;
      G.interact.add({ id: 'blind_' + id, object: b.mesh, at: spot[id], when: home, r: id === 'livS' ? 2.3 : 2.6, label: () => b.want > .5 ? 'Raise the blind' : 'Lower the blind', async use() { const raise = b.want > .5; await reach(id); await move(b, raise ? .0 : 1, t0); did('living:blind', raise ? 'up' : 'down'); await G.ui.say(pick(raise ? up[id] : dn[id]), { who: who() }); } }); }
    { const b = blinds.livE; if (b) G.interact.add({ id: 'blind_livE', object: b.mesh, at: spot.livE, when: home, r: 2.5, label: 'Window blind', async use() {
      const o = [['Let the whole morning in', 0, 40, 'open', 'Look at that. The whole desert came to visit.'], ['Tilt the slats, just a glow', 1, 14, 'glow', 'Stripes on everything. We live in a zebra.'], ['Close them, only us two', 1, 66, 'closed', 'Good. The world can knock if it needs us.']], i = await G.ui.choose(o.map(q => ({ text: q[0] })), 'How much world today?'); const q = o[i]; if (!q) return;
      await reach('livE'); await move(b, q[1], q[2]); did('living:blind', q[3]); await G.ui.say(q[4], { who: who() }); } }); }

    // ---- porch: lamp switch by the door, chime, pots, bench
    const lamp = part.node('porch_lamp'), lm = lamp?.isMesh ? lamp : lamp?.children?.[0]; let lit = 0, on = false;
    if (lm) { lm.castShadow = false; lm.material = lm.material.clone(); lm.material.emissive = new THREE.Color(1, .62, .28); lm.material.emissiveIntensity = 0; const sw = V(6.52, 1.19, .93);
      G.interact.add({ id: 'porch_light', at: sw, when: home, r: 1.3, label: () => on ? 'Porch light off' : 'Porch light on', async use() { await touch([6.52, 1.19, .93], [[6.06, 1.31], [6.0, 1.36], [5.9, 1.42], [5.7, 1.5]], 1.2); on = !on; play('switch', sw); did('living:porchlight', on ? 'on' : 'off'); await G.wait(.35); await G.ui.say(on ? pick(['Porch light’s on. So we find our way back.', 'For the moths. They have so little.']) : 'The stars can take it from here.', { who: G.me.name }); } }); }
    const chime = part.node('chime'), pipes = [0, 1, 2, 3, 4, 5].map(i => part.node('chime_' + i)).filter(Boolean), CH = [7.50, 1.74, 2.86], cp = V(7.50, 1.95, 2.86); let ring = 0, ct = 0; const air = {};
    if (chime) G.interact.add({ id: 'chime', object: chime, when: out, r: 2.4, label: 'Wind chime', async use() { await touch(CH, Array.from({ length: 16 }, (_, i) => [CH[0] + .47 * sin(i * PI / 8), CH[2] + .47 * cos(i * PI / 8)])); ring = 1; play('chime', cp); did('porch:chime'); await G.wait(.5); await G.ui.say(pick(['Six notes. Every wind finds a new song.', 'That is the doorbell for kind ghosts.', 'Shh. Wait for the last one.']), { who: who() }); } });

    // the agaves in the pots answer the same wind as the desert, and so do their shadows; the cacti do not move
    { const q = part.node('shell_vcol'), m = q?.isMesh ? q : q?.children.find(c => c.isMesh), leaves = m && leafWeights(m, [[7.10, .244, .52, .36], [6.90, .297, 2.75, .50], [6.84, .112, 2.42, .16]], [40, 60]); if (leaves) applyWind(leaves.material, { mesh: leaves, leaf: .0035, rate: [2, 3, 12], root: [7, .25, 1.6] }); }

    // the can is picked up, poured and put back: hk 0 stands on the slab, 1 hangs in the hand; pour tips it
    const can = part.node('can'), pot = V(6.90, .33, 2.75), m4 = new THREE.Matrix4(), hp = new THREE.Vector3(), hq = new THREE.Quaternion(), eu = new THREE.Euler(0, 0, 0, 'YXZ'), rose = new THREE.Vector3(0, .088, .385), tip = new THREE.Vector3(), rest = can && { p: can.position.clone(), q: can.quaternion.clone(), w: can.getWorldPosition(new THREE.Vector3()) }; let thirsty = true, hk = 0, hold = null, pour = 0, wet = 0, wt = 0;
    const N = 14, drops = new THREE.InstancedMesh(new THREE.SphereGeometry(.0042, 6, 5), new THREE.MeshStandardMaterial({ color: 0xc4d8dd, roughness: .08, transparent: true, opacity: .75 }), N); drops.name = 'drops_noshadow'; drops.visible = drops.castShadow = false; drops.frustumCulled = false; part.root.add(drops);
    const canStep = dt => { if (!can) return; hk = min(1, max(0, hk + (hold ? dt : -dt) / .28)); if (hk <= 0 && !hold) { if (last) { can.position.copy(rest.p); can.quaternion.copy(rest.q); last = null; } drops.visible = false; return; } last = hold ?? last; const w = last, e = ease(hk); pour += ((wet > 0 ? 1 : 0) - pour) * (1 - exp(-5 * dt));
      if (w.grip) { w.grip('R', m4); hp.setFromMatrixPosition(m4); } else hp.copy(w.pos).setY(w.pos.y + .85); eu.set(.10 + .62 * pour, w.yaw, 0); hq.setFromEuler(eu); can.parent.worldToLocal(hp); can.position.lerpVectors(rest.p, hp, e); can.quaternion.slerpQuaternions(rest.q, hq, e); can.updateMatrixWorld(true);
      wet = max(0, wet - dt); drops.visible = pour > .75; if (!drops.visible) return; wt += dt; tip.copy(rose).applyMatrix4(can.matrixWorld); drops.parent.worldToLocal(tip); const fx = sin(w.yaw), fz = cos(w.yaw), y1 = pot.y - G.house.FLOOR;
      for (let i = 0; i < N; i++) { const t = ((wt * 2.6 + i / N * 1.0) % 1) * .38, a = i * 2.4, r = .010 + .05 * t, v = .55 * t, y = tip.y - .15 * t - 4.9 * t * t; m4.makeScale(1, 1 + 9 * t, 1); m4.setPosition(tip.x + fx * v + cos(a) * r, max(y1, y), tip.z + fz * v + sin(a) * r); drops.setMatrixAt(i, m4); } drops.instanceMatrix.needsUpdate = true; }; let last = null;
    G.interact.add({ id: 'pots', at: pot, when: out, r: 2.1, label: 'Water the pots', async use() { const me = G.me; try {
        if (can) { const c = [rest.w.x - HX, .12, rest.w.z - HZ]; await touch(c, [[7.50, 2.38], [7.60, 2.36], [7.92, 2.62], [7.98, 2.5]], 1.0); hold = me; play('click', rest.w, .3); await G.wait(.5); }
        const dx = pot.x - me.pos.x, dz = pot.z - me.pos.z, d = hypot(dx, dz) || 1, r = max(.40, d - .24) / d, T = pot.clone(); T.x = me.pos.x + dx * r; T.z = me.pos.z + dz * r; const a = act('water', { target: T, secs: 3.4 }); await G.wait(.75); play('pour', pot, .7); wet = 1.9; await G.wait(2.3); await a; did('porch:pots');
        if (can) { act('reach', { target: rest.w, secs: 1.0 }); await G.wait(.5); hold = null; play('click', rest.w, .3); await G.wait(.4); } } finally { hold = null; wet = 0; }
      await G.ui.say(thirsty ? 'A small sip each. They are proud, not thirsty.' : 'You already did. The agave is too polite to say.', { who: who() }); thirsty = false; } });

    // side by side on the bench; the red cushion belongs to whoever sat down first. lean 0..1: shoulder to shoulder
    let sat = false, lean = 0, leanTo = 0, duo = null; const Z = new THREE.Vector3(0, 0, 1), leanStep = dt => { if (lean < .002 && !leanTo) return; lean += (leanTo - lean) * (1 - exp(-2.2 * dt)); if (duo) duo.forEach((w, i) => { const s = i ? 1 : -1; w.add('spine04', Z, s * .075 * lean); w.add('spine02', Z, s * .065 * lean); w.add('neck01', Z, s * .07 * lean); w.add('head', Z, s * .13 * lean); }); };
    const bench = part.node('bench'); if (bench) G.interact.add({ id: 'bench', object: bench, when: () => out() && !sat, r: 1.9, label: 'Sit together', async use() {
      sat = true; const seats = [[-.39, .412], [-.85, .37]], other = mate(), both = duo = [G.me, other]; try {
      if (G.me.pos.z - HZ > 2.0 && G.me.pos.x - HX < 7.8) await walk(8.0, 1.9, undefined, 2.5);
      await Promise.all(both.map((w, i) => safe(() => G.moves?.sit?.(w, { x: HX + 7.02, y: G.house.FLOOR + seats[i][1], z: HZ + seats[i][0], yaw: PI / 2, style: 'chair' }), 6))); did('porch:bench'); await G.ui.say(pick(['Nobody out there needs anything from us.', 'I could watch those hills all day.']), { who: other.name });
      const i = await G.ui.choose([{ text: 'Say one thing you love here' }, { text: 'Lean in and say nothing' }, { text: 'Count the lizards' }], 'The bench is warm.');
      if (i === 0) { act('look', { target: other, secs: 3 }); await G.ui.say(G.me.name === 'Max' ? 'How you hum when you think I can’t hear.' : 'How you leave the last bite for me.', { who: G.me.name }); act('look', { target: G.me, secs: 2.6 }, other); await G.ui.say('…I thought you hadn’t noticed.', { who: other.name }); }
      else if (i === 1) { act('look', { target: other, secs: 2.0 }); act('look', { target: G.me, secs: 2.3 }, other); await G.wait(.7); leanTo = 1; await G.wait(3.6); await G.ui.say('That was a good talk.', { who: other.name }); } else { act('look', { target: V(9.2, -.1, -1.4), secs: 3 }); act('look', { target: V(9.6, -.1, .2), secs: 3 }, other); await G.wait(1.4); await G.ui.say('Two. No, three. No, that one is a stick.', { who: other.name }); }
      did('porch:bench', ['love', 'quiet', 'lizards'][i] ?? null); } finally { leanTo = 0; if (lean > .1) await G.wait(.6); await Promise.all(both.map(w => safe(() => G.moves?.stand?.(w), 4))); sat = false; } } });

    return { update(dt) {
      doorStep(dt); for (const id in blinds) blinds[id]?.update(dt); canStep(dt); leanStep(dt); viewStep(dt);
      const day = (G.world.day?.si ?? si0) / si0; for (const [m, k, b] of glow) m.emissiveIntensity = k * day * (b ? .25 + .75 * b.down : 1);
      if (lm) { lit += ((on ? 1 : 0) - lit) * (1 - exp(-9 * dt)); lm.material.emissiveIntensity = lit * 3.2; }
      if (chime && G.me.pos.distanceTo(cp) < 14) { ct += dt; ring *= exp(-dt * .55); windAt(cp.x, cp.z, undefined, air); const A = .003 + .020 * air.g + .09 * ring, lx = -.007 * air.z, lz = .007 * air.x; chime.rotation.set(lx + A * .5 * sin(ct * 2.1), 0, lz + A * .6 * sin(ct * 1.7 + 1)); pipes.forEach((q, i) => q.rotation.set(1.6 * lx + A * sin(ct * (3.1 + i * .23) + i * 1.9), 0, 1.6 * lz + A * cos(ct * (2.7 + i * .31) + i))); }   // leans with the gust that crosses the porch
    } };
  }
};
