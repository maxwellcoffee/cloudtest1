// The kitchen: tea, supper, the water filter, the broom, honey, the pink sink, the barn lamp and the fridge.
const { sin, cos, PI, min, max, hypot, random, exp } = Math, F = .16, ease = k => k * k * (3 - 2 * k), mix = (a, b, k) => a + (b - a) * k;
export default {
  colliders: [
    { x: -4.60, z: 2.65, w: .66, d: 3.32, h: 1.08 }, { x: -4.55, z: .50, w: .76, d: .74, h: 1.88 },                                   // long counter, fridge
    { x: -3.54, z: 5.18, w: 1.42, d: .70, h: 1.12 }, { x: -4.60, z: 5.33, w: .68, d: .42, h: 2.38 },                                  // stove and small counter, tall cabinet
    { x: -3.085, z: 2.96, w: .78, d: 2.09, h: 1.10 }, { x: -2.57, z: 3.71, w: .27, d: .57, h: .72 }, { x: -2.57, z: 2.305, w: .27, d: .86, h: .72 }, { x: -2.52, z: 1.665, r: .17, h: .82 }, { x: -2.61, z: 5.22, w: .40, d: .62, h: .58 } // island, water bottles, stool, bin
  ],
  setup(G, part) {
    const { THREE, ui, interact } = G, N = n => part.node(n), root = part.root, V = (x, y, z) => new THREE.Vector3(x, y, z), at = (x, y, z) => G.house.at(x, y, z), did = (k, c = null) => G.emit('did', 'kitchen:' + k, c), snd = (n, x, y, z, gain = 1) => G.audio?.play?.(n, { at: at(x, y, z), gain });
    const say = (w, t) => ui.say(t, w ? { who: w.name } : {}), both = G.pair, other = () => G.me === G.him ? G.her : G.him, hide = (n, on = false) => { const o = N(n); if (o) o.visible = on; return o; };
    ['food', 'veg_cut', 'meal', 'meal_food'].forEach(n => hide(n)); root.traverse(o => { if (o.isMesh && o.material.metalness > .7) o.material.envMapIntensity = 1; });

    // ---- moving things: each call ends by itself, in game time
    const tween = (secs, f) => new Promise(done => { let t = 0; const off = G.addUpdate(dt => { t = min(1, t + dt / secs); f(ease(t), t, dt); if (t >= 1) { off(); done(); } }); });
    const home = new Map(), keep = o => { if (o && !home.has(o)) home.set(o, { p: o.position.clone(), q: o.quaternion.clone() }); return o; }, q0 = new THREE.Quaternion(), e0 = new THREE.Euler(0, 0, 0, 'YXZ'), v0 = V(), v1 = V();
    const turn = (rx, ry, rz) => q0.setFromEuler(e0.set(rx, ry, rz)).clone();
    function fly(o, p, secs, { arc = .12, q = null } = {}) { if (!o) return G.wait(secs); keep(o); const a = o.position.clone(), qa = o.quaternion.clone(), qb = q ? q.clone().multiply(home.get(o).q) : home.get(o).q; return tween(secs, (k, t) => { o.position.lerpVectors(a, p, k); o.position.y += sin(PI * t) * arc; o.quaternion.slerpQuaternions(qa, qb, k); }); }
    const back = (o, secs = .9, arc) => o ? fly(o, keep(o) && home.get(o).p, secs, { arc }) : G.wait(secs);
    const near = (w, p) => hypot(w.pos.x - at(p[0], 0, p[1]).x, w.pos.z - at(p[0], 0, p[1]).z);
    const go = (w, x, z, tx, tz) => { const p = at(x, 0, z); return near(w, [x, z]) < .25 || !G.moves?.walkTo ? G.wait(.05) : Promise.race([Promise.resolve(G.moves.walkTo(w, p.x, p.z, Math.atan2(tx - x, tz - z))).catch(() => {}), G.wait(4)]); };
    const act = (w, name, x, y, z, secs) => Promise.race([Promise.resolve(G.moves?.act?.(w, name, { target: at(x, y, z), secs })).catch(() => {}), G.wait(secs + 1.2)]);
    // you can walk again after a few seconds even if the thing itself goes on; it can't be started twice
    let clock = () => {}, mate = null; const pick = async (opts, prompt) => { const c = clock, i = await ui.choose(opts, prompt); c(); return i; };
    const thing = it => { const body = it.use, { asks } = it; it.use = () => { it.off = true; let free; const early = new Promise(q => { free = q; }); clock = () => { G.wait(5.4).then(free); }; if (!asks || !asks()) clock(); const all = Promise.resolve(body()).catch(e => console.error('kitchen', it.id, e)).finally(() => { it.off = false; if (it.id === 'cook' && mate) { mate.stay = false; mate = null; } }); return Promise.race([all, early]); }; interact.add(it); };
    // turns your eyes gently towards something (looking around still works meanwhile)
    const lookAt = (x, y, z, secs = .9) => { if (G.view.first < .5 || !G.c || !interact.busy) return G.wait(secs); const p = at(x, y, z).sub(G.cam.position), a = Math.atan2(p.x, p.z), dy = Math.atan2(sin(a - G.c.yaw), cos(a - G.c.yaw)), dp = Math.atan2(-p.y, hypot(p.x, p.z)) - G.c.pitch; let was = 0; return tween(secs, k => { G.c.yaw += dy * (k - was); G.c.pitch += dp * (k - was); was = k; }); };
    // in front of somebody's mouth, in house metres
    const mouth = (w, out) => { if (w === G.me && G.view.first > .5) { G.cam.getWorldDirection(out).multiplyScalar(.34).add(G.cam.position); out.y -= .13; } else out.set(w.pos.x + sin(w.yaw) * .17, w.man.position.y + w.eye + (w.eyeDrop ?? 0) - .10, w.pos.z + cos(w.yaw) * .17); return out.sub(root.parent.position); };

    // ---- steam, dust, foam and splashes share one small cloud of points
    const M = 110, P = new Float32Array(M * 3), K = new Float32Array(M * 4), Z = new Float32Array(M), puffs = Array.from({ length: M }, () => ({ t: 9, l: 1, v: V(), c: null, a: 0, g: 0 })); let next = 0, live = 0;
    const soft = (() => { const c = document.createElement('canvas'); c.width = c.height = 64; const x = c.getContext('2d'), g = x.createRadialGradient(32, 32, 0, 32, 32, 32); g.addColorStop(0, '#fff'); g.addColorStop(.35, '#fff9'); g.addColorStop(1, '#fff0'); x.fillStyle = g; x.fillRect(0, 0, 64, 64); return new THREE.CanvasTexture(c); })();
    const pg = new THREE.BufferGeometry(); pg.setAttribute('position', new THREE.BufferAttribute(P, 3).setUsage(THREE.DynamicDrawUsage)); pg.setAttribute('color', new THREE.BufferAttribute(K, 4).setUsage(THREE.DynamicDrawUsage)); pg.setAttribute('psize', new THREE.BufferAttribute(Z, 1).setUsage(THREE.DynamicDrawUsage)); P.fill(-50);
    const cloud = new THREE.Points(pg, new THREE.PointsMaterial({ map: soft, size: .13, transparent: true, depthWrite: false, vertexColors: true, toneMapped: true })); cloud.material.onBeforeCompile = sh => { sh.vertexShader = 'attribute float psize;\n' + sh.vertexShader.replace('gl_PointSize = size;', 'gl_PointSize = size * psize;'); }; cloud.frustumCulled = false; cloud.visible = false; cloud.renderOrder = 5; root.add(cloud);
    const STEAM = [.92, .90, .87], DUST = [.72, .62, .50], FOAM = [1, 1, 1], DROP = [.72, .86, .95];
    function puff(x, y, z, vx, vy, vz, life, a, c, g = 0) { const i = next = (next + 1) % M, p = puffs[i]; P[i * 3] = x; P[i * 3 + 1] = y; P[i * 3 + 2] = z; p.v.set(vx, vy, vz); p.t = 0; p.l = life; p.a = a; p.c = c; p.g = g; live = max(live, life); cloud.visible = true; }
    const steamers = new Map();                                                                     // key -> { x, y, z, rate, until, r }
    const steam = (key, x, y, z, rate, secs, r = .02) => rate ? steamers.set(key, { x, y, z, rate, until: G.time + secs, r, n: 0 }) : steamers.delete(key);

    // ---- flames, streams, water levels
    const fire = new THREE.MeshBasicMaterial({ color: 0x5aa0ff, transparent: true, opacity: .75, blending: THREE.AdditiveBlending, depthWrite: false, toneMapped: false }), tongue = new THREE.ConeGeometry(.0062, .024, 6, 1, true).translate(0, .012, 0), burners = {};
    for (const [n, x, z] of [['kettle', -3.045, 5.30], ['pan', -3.395, 5.055]]) { const g = new THREE.Group(); g.position.set(x, F + .925, z); for (let k = 0; k < 14; k++) { const m = new THREE.Mesh(tongue, fire), a = k / 14 * 2 * PI; m.position.set(cos(a) * .040, 0, sin(a) * .040); m.rotation.set(sin(a) * .75, 0, -cos(a) * .75); g.add(m); } g.visible = false; root.add(g); burners[n] = g; }
    const wet = new THREE.MeshStandardMaterial({ color: 0xcfe6ee, roughness: .05, metalness: 0, transparent: true, opacity: .42, depthWrite: false }), brew = new THREE.MeshStandardMaterial({ color: 0x9a4d17, roughness: .12 }), pipe = new THREE.CylinderGeometry(1, .8, 1, 10, 1, true).translate(0, -.5, 0), disc = new THREE.CircleGeometry(1, 24).rotateX(-PI / 2);
    const stream = (r, mat = wet) => { const m = new THREE.Mesh(pipe, mat); m.visible = false; m.scale.set(r, .01, r); m.castShadow = false; root.add(m); return m; }, jetF = stream(.0045), jetS = stream(.0085), jetK = stream(.0042, brew);
    const run = (j, x, y, z, len) => { j.position.set(x, y, z); j.scale.y = max(.001, len); j.visible = len > 0; };
    const cups = ['cup_a', 'cup_b'].map(n => { const o = keep(N(n)), t = new THREE.Mesh(disc, brew); t.scale.setScalar(.034); t.position.y = .070; t.visible = false; o?.add(t); return { o, t }; });
    const tub = new THREE.CircleGeometry(1, 48); { const q = tub.attributes.position; for (let i = 0; i < q.count; i++) { const x = q.getX(i), y = q.getY(i), k = x || y ? (Math.abs(x) ** 7 + Math.abs(y) ** 7) ** (-1 / 7) : 0; q.setXY(i, x * k, y * k); } tub.rotateX(-PI / 2); }
    const basin = new THREE.Mesh(tub, new THREE.MeshStandardMaterial({ color: 0xd8dfdf, roughness: .08, transparent: true, opacity: .55, depthWrite: false })); basin.scale.set(.205, 1, .185); basin.position.set(-4.602, F + .75, 2.605); basin.visible = false; root.add(basin);
    const glass = keep(N('glass')), fill = new THREE.Mesh(new THREE.CylinderGeometry(.0325, .0270, 1, 20).translate(0, .5, 0), new THREE.MeshStandardMaterial({ color: 0xbfe0ea, roughness: .03, transparent: true, opacity: .5 })); fill.position.y = .011; fill.scale.y = .001; fill.visible = false; glass?.add(fill);
    const level = k => { fill.visible = k > .01; fill.scale.y = max(.001, .098 * k); };

    // ================================================================ tea
    const TEA = [['Mint and desert sage', 'mint'], ['Ginger, turmeric, honey', 'ginger'], ['Black, strong, no nonsense', 'black']], TINT = { mint: 0x8a8a2c, ginger: 0xc8781a, black: 0x5a2408 }, kettle = keep(N('kettle'));
    kettle && thing({ id: 'kettle', object: kettle, r: 1.9, label: 'Make tea', asks: () => true, async use() {
      const i = await pick(TEA.map(t => ({ text: t[0] })), 'Which tea is it going to be?'); if (i < 0) return; const kind = TEA[i][1]; brew.color.setHex(TINT[kind]); snd('click', -3.05, 1.05, 4.9); burners.kettle.visible = true; snd('kettle', -3.05, 1.2, 5.3); cups.forEach(c => c.t.visible = false);
      go(other(), -3.95, 4.42, -3.75, 5.0).then(() => act(other(), 'reach', -3.76, 1.12, 5.02, 1.4)); steam('kettle', -3.195, F + 1.075, 5.247, 5, 3.6, .008); say(null, { mint: 'Outside, the sage smells of rain that has not come yet.', ginger: 'The whole kitchen turns golden.', black: 'The water means business.' }[kind]);
      const h = home.get(kettle).p; await tween(2.6, (k, t) => { const s = steamers.get('kettle'); if (s) s.rate = 5 + 22 * t; kettle.position.x = h.x + (t > .6 ? sin(G.time * 70) * .0012 * (t - .6) * 2.5 : 0); }); kettle.position.copy(h); burners.kettle.visible = false; steam('kettle'); snd('click', -3.05, 1.05, 4.9);
      act(G.me, 'reach', -3.4, 1.3, 5.0, 2.4);
      for (const [k, c] of cups.entries()) { const cp = home.get(c.o)?.p; if (!cp) continue; const tip = V(cp.x + .150, cp.y + .135, cp.z + .053 * cos(0)); await fly(kettle, tip, k ? .45 : .9, { arc: k ? .02 : .16, q: turn(0, 0, .55) }); snd('pour', cp.x, cp.y, cp.z); c.t.visible = true;
        await tween(.9, (e, t) => { run(jetK, cp.x + .004, cp.y + .150, cp.z + .002, min(1, t * 6) * mix(.135, .085, t)); c.t.position.y = mix(.014, .072, t); }); jetK.visible = false; steam('cup' + k, cp.x, cp.y + .085, cp.z, 5, 75, .018); }
      await back(kettle, .9, .16); await G.wait(.2); both.forEach(w => act(w, 'drink', -3.76, 1.15, 5.02, 2)); const x = G.me; cups[0].o && await fly(cups[0].o, mouth(x, V()), .7, { arc: .05 }); steam('cup0', cups[0].o.position.x, cups[0].o.position.y + .09, cups[0].o.position.z, 7, 1.2, .02); await tween(1, () => mouth(x, cups[0].o.position));
      await back(cups[0].o, .7, .05); { const p = home.get(cups[0].o).p; steam('cup0', p.x, p.y + .085, p.z, 5, 70, .018); } await say(other(), { mint: 'Mm. It tastes like the wash behind the house after a storm.', ginger: 'It bites. Then it holds your hand.', black: other() === G.her ? 'I could now lift the refrigerator.' : 'I can hear colours. Good ones.' }[kind]); did('tea', kind);
    } });

    // ================================================================ chop, cook, eat
    const DISH = [{ t: 'Squash and chili stew', id: 'stew', c: 0xf0912a, a: 'It needs lime. And patience. Mostly lime.', b: 'Then I am in charge of the patience.', e: 'Warm all the way down to the feet.' }, { t: 'Tomato eggs with garlic', id: 'eggs', c: 0xf2b43c, a: 'How much garlic?', b: 'The recipe says two cloves. The heart says nine.', e: 'Nobody will come near us tonight. Perfect.' }, { t: 'Whatever is in the fridge', id: 'surprise', c: 0x9fb056, a: 'What is this one?', b: 'It was a vegetable. It has had a long life.', e: 'Against all odds, delicious.' }];
    const board = N('board'), knife = keep(N('knife')), spat = keep(N('spatula')), food = N('food'), dish = N('meal_food'); for (const o of [food, dish]) if (o) o.material = o.material.clone(); let supper = null;
    const chop = async secs => { if (!knife) return G.wait(secs); const kp = V(-3.27, home.get(knife).p.y + .004, 3.17); await fly(knife, kp, .5, { arc: .1 }); let beat = 0; await tween(secs, (k, t) => { const s = t * secs * 6.5, u = Math.abs(sin(s * PI / 2)); knife.position.set(kp.x, kp.y + u * .042, mix(kp.z - .02, kp.z + .20, t)); knife.quaternion.copy(home.get(knife).q); knife.rotateX(-u * .22); if (Math.floor(s / 2) !== beat) { beat = Math.floor(s / 2); snd('tap', -3.24, 1.1, 3.3, .7); if (beat > secs * 1.6) { hide('veg'); hide('veg_cut', true); } } }); hide('veg'); hide('veg_cut', true); back(knife, .5, .06); };
    board && thing({ id: 'cook', object: board, r: 1.9, label: () => supper ? 'Eat together' : 'Chop and cook', asks: () => !supper, async use() {
      if (supper) { const s = supper; act(other(), 'drink', -3.3, 1.1, 2.95, 2.4); await act(G.me, 'reach', -3.3, 1.1, 2.95, 1.2); await tween(1.4, k => { dish.scale.setScalar(max(.02, 1 - k)); }); hide('meal_food'); steam('meal'); await say(G.me, s.e); await say(other(), 'You cooked it, so I ate it slowly.'); hide('meal'); hide('veg', true); supper = null; did('eat', s.id); return; }
      const i = await pick(DISH.map(d => ({ text: d.t })), 'What are we cooking?'); if (i < 0) return; const d = DISH[i], me = G.me, o = other(); supper = null; food?.material.color.setHex(d.c); dish?.material.color.setHex(d.c); if (dish) dish.scale.setScalar(1);
      mate = o; o.stay = true; go(o, -3.06, 4.46, -3.40, 5.1); act(me, 'reach', -3.24, 1.12, 3.2, 3); await chop(2.8); lookAt(-3.40, 1.10, 5.05, 1);
      burners.pan.visible = true; snd('click', -3.4, 1.05, 4.9); snd('fire', -3.4, 1.1, 5.05, .5); act(o, 'stir', -3.4, 1.15, 5.05, 5); say(o, d.a); hide('veg_cut'); hide('food', true); if (food) food.scale.setScalar(.05); steam('pan', -3.395, F + 1.0, 5.055, 4, 6, .07); snd('pour', -3.4, 1.1, 5.05, .4);
      const c = V(-3.395, 0, 5.055), sh = spat && home.get(spat).p, dx = sh ? sh.x - c.x : 0, dz = sh ? sh.z - c.z : 0; let line = false;
      await tween(4.8, (k, t) => { food?.scale.setScalar(min(1, .05 + t * 6)); const a = t * 5 * 2 * PI * sin(PI * min(1, t * 1.02)), r = .022; if (spat) spat.position.set(sh.x + cos(a) * r - r, sh.y + .004, sh.z + sin(a) * r); if (food) food.rotation.y = a * .12; const s = steamers.get('pan'); if (s) s.rate = 4 + 16 * t; if (t > .45 && !line) { line = true; say(me, d.b); } });
      o.stay = false; mate = null; if (spat) spat.position.copy(sh); burners.pan.visible = false; steam('pan', -3.395, F + 1.0, 5.055, 3, 8, .06); await G.wait(.3); hide('food'); lookAt(-3.30, 1.10, 2.95, .9); hide('meal', true); hide('meal_food', true); steam('meal', -3.36, F + 1.0, 2.93, 9, 90, .10); snd('bowl', -3.3, 1.1, 2.95); supper = d; go(o, -3.88, 2.55, -3.3, 2.9); await say(null, 'Two bowls. The table is far away; the island is right here.'); did('cook', d.id);
    } });

    // ================================================================ water from the steel filter
    const tap = keep(N('filter_tap')), spout = V(-2.674, F + .935, 2.93);
    thing({ id: 'water', object: tap ?? undefined, at: tap ? undefined : at(-2.67, 1.13, 2.93), r: 1.8, label: 'Pour water', async use() {
      if (!glass || !tap) return; const t = V(spout.x, spout.y - .150, spout.z), him = G.me; act(him, 'reach', -2.68, 1.0, 2.93, 3); await fly(glass, t, .8, { arc: .10 }); snd('water', -2.67, 1, 2.93);
      await tween(.25, k => { tap.rotation.x = k * 1.1; }); await tween(2.2, (k, u) => { level(u * .9); const top = t.y + .012 + .098 * u * .9; run(jetF, spout.x, spout.y, spout.z, (spout.y - top) * min(1, u * 9)); if (random() < .10) puff(spout.x, top, spout.z, 0, .03, 0, .3, .25, DROP); });
      await tween(.2, k => { tap.rotation.x = 1.1 * (1 - k); }); jetF.visible = false; act(him, 'drink', -2.68, 1.2, 2.93, 2); await fly(glass, mouth(him, V()), .8, { arc: .03 }); await tween(1.3, (k, u) => { mouth(him, glass.position); level(.9 * (1 - u)); }); level(0); await back(glass, .8, .08);
      const L = ['Two chambers, no plug, no opinions. The best machine in the house.', 'Out here you can taste how far the water has come.', 'Someone small could bathe in that thing.', 'One glass for you, one for the thirsty plant in your chest.']; await say(other(), L[(G.kitchenSips = (G.kitchenSips ?? -1) + 1) % L.length]); did('water');
    } });

    // ================================================================ the broom
    const broom = keep(N('broom')), crumbs = keep(N('crumbs')), up = V(0, 1, 0), hand = new THREE.Matrix4(); let clean = 0;
    broom && thing({ id: 'broom', object: broom, r: 2.1, label: 'Sweep the floor', asks: () => true, async use() {
      const o = other(), i = await pick([{ text: 'I sweep' }, { text: `${o.name} sweeps` }, { text: 'Ask the broom to dance' }], 'The straw broom has seen things.'); if (i < 0) return; const who = i === 1 ? o : i === 0 ? G.me : null, C = V(-3.95, F + .01, 4.52); if (crumbs) { crumbs.visible = true; crumbs.scale.setScalar(1); }
      if (who === o) await go(o, -3.80, 4.05, -3.95, 4.7); else go(o, -3.75, 3.95, -3.95, 4.6); snd('cloth', -4.8, 1.3, 4.81); const q = turn(0, PI / 2, 0); await fly(broom, C.clone().setY(C.y + (who ? 0 : .10)), 1, { arc: .05, q }); if (who) act(who, 'sweep', C.x, .2, C.z, 4.2);
      const lean = broom.quaternion.clone(); let b = 0; const dir = V(), d2 = V();
      await tween(who ? 4.2 : 5.2, (k, t, dt) => { const s = t * (who ? 7 : 6), w = sin(s * PI), env = min(1, t * 8, (1 - t) * 8); 
        if (who) { broom.position.set(C.x + w * .22 * env, C.y + .012 * Math.abs(cos(s * PI)), C.z + sin(t * PI) * .06); if (who.grip && G.moves?.act) { who.grip('R', hand); dir.setFromMatrixPosition(hand).sub(root.parent.position).sub(broom.position); } else dir.set(0, 0, 0);
            d2.set(who.pos.x + cos(who.yaw) * -.18, who.pos.y + 1.02, who.pos.z + sin(who.yaw) * .18).sub(root.parent.position).sub(broom.position); d2.x = max(-.45, min(.45, d2.x)) + w * .06; d2.z = max(-.45, min(.45, d2.z)); d2.normalize(); if (dir.length() > .5 && dir.y > .5) dir.normalize().lerp(d2, .3).normalize(); else dir.copy(d2); q0.setFromUnitVectors(up, dir); broom.quaternion.copy(lean).premultiply(q0); }
        else { broom.position.set(C.x + sin(t * 4 * PI) * .24 * env, C.y + .10 * (1 - env) + .05 * Math.abs(sin(s * PI)), C.z + sin(t * 8 * PI) * .10 * env); q0.setFromAxisAngle(up, t * 6 * PI); broom.quaternion.copy(lean).premultiply(q0); broom.rotateX(sin(s * PI) * .16 * env); }
        if (crumbs) { crumbs.scale.setScalar(max(.02, 1 - t * 1.05)); crumbs.position.x = home.get(crumbs).p.x + w * .10; } if (Math.floor(s) !== b) { b = Math.floor(s); snd('sweep', C.x, .2, C.z, .7); for (let n = 0; n < 5; n++) puff(C.x + w * .2 + (random() - .5) * .2, F + .03, C.z + (random() - .5) * .16, w * -.25 + (random() - .5) * .2, .08 + random() * .10, (random() - .5) * .2, 1.3, .20, DUST); } });
      await back(broom, 1, .05); if (crumbs) { crumbs.visible = false; clean = 100; crumbs.position.copy(home.get(crumbs).p); }
      if (i === 0) await say(o, o === G.her ? 'You missed a spot. No, that is a knot in the wood. Carry on.' : 'Zen master. Do the hallway next?'); else if (i === 1) await say(o, o === G.her ? 'Sand in, sand out. The desert and I have an agreement.' : 'I found a pistachio. It is mine now.'); else await say(G.me, 'It leads. I would not argue with it.'); did('sweep', ['me', 'other', 'dance'][i]);
    } });

    // ================================================================ honey
    const jar = N('honey'), lid = keep(N('honey_lid')), dip = keep(N('dipper')), blob = new THREE.Mesh(new THREE.SphereGeometry(.0165, 14, 10).scale(1, 1.5, 1), new THREE.MeshStandardMaterial({ color: 0xd0800f, roughness: .06, transparent: true, opacity: .88, emissive: 0x5a2600, emissiveIntensity: .5 })); blob.position.y = .018; blob.visible = false; dip?.add(blob);
    const thread = stream(.0022, blob.material);
    jar && thing({ id: 'honey', object: jar, r: 1.7, label: 'Taste the honey', asks: () => true, async use() {
      const o = other(), i = await pick([{ text: 'Taste it myself' }, { text: `Feed ${o.name} a spoonful` }], 'Wild desert honey. It moves like it has all day.'); if (i < 0) return; const w = i ? o : G.me, J = V(-2.80, F + 1.005, 2.50), flip = turn(-1.36, 0, 0);
      act(G.me, 'reach', -2.8, 1.1, 2.5, 3); if (i) await go(o, -2.12, 2.42, -2.8, 2.5); snd('tap', -2.8, 1.05, 2.5, .5); await fly(lid, V(-2.755, F + .917, 2.63), .5, { arc: .06 }); const q = dip.quaternion, up_ = new THREE.Quaternion().setFromUnitVectors(V(0, 1, 0).applyQuaternion(home.get(dip).q), V(.12, .98, .1).normalize());
      await fly(dip, V(J.x, J.y + .06, J.z), .6, { arc: .08, q: up_ }); await fly(dip, V(J.x, J.y - .035, J.z), .4, { arc: 0, q: up_ }); blob.visible = true; blob.scale.setScalar(.6); await tween(.6, k => { dip.rotateY(.06); blob.scale.setScalar(.6 + .4 * k); }); snd('water', -2.8, 1, 2.5, .15);
      await tween(1.1, k => { dip.position.y = J.y - .035 + .17 * k; run(thread, J.x, dip.position.y + .004, J.z, dip.position.y - J.y + .012); }); await tween(.35, k => { thread.scale.x = thread.scale.z = .0022 * (1 - k); }); thread.visible = false; thread.scale.x = thread.scale.z = .0022;
      const p = mouth(w, V()); if (hypot(p.x - J.x, p.z - J.z) < 2.6) await fly(dip, p, .7, { arc: .02, q: up_ }); await tween(.8, k => { mouth(w, dip.position); blob.scale.setScalar(max(.01, 1 - k)); }); blob.visible = false; await back(dip, .7, .06); await back(lid, .5, .06);
      if (i) { G.moves?.act?.(o, 'hug', { target: G.me.pos, secs: 2 }); await say(o, o === G.her ? 'You got some on my chin. On purpose, I think.' : 'I take back everything I said about sharing.'); } else await say(G.me, 'Creosote, sunlight, and about four hundred bees.'); did('honey', i ? 'share' : 'taste');
    } });

    // ================================================================ the pink sink
    const lever = keep(N('sink_lever')), sp = V(-4.660, F + .985, 2.81), LS = [['Wash up together', 'wash'], ['Start a splash war', 'splash'], ['Just warm our hands', 'warm']];
    lever && thing({ id: 'sink', object: lever, r: 1.75, label: 'Turn on the tap', asks: () => true, async use() {
      const o = other(), i = await pick(LS.map(t => ({ text: t[0] })), 'The pink sink, older than both of us together.'); if (i < 0) return; const kind = LS[i][1]; go(o, -3.98, 2.35, -4.6, 2.6); snd('water', -4.65, 1, 2.8); await tween(.25, k => { lever.rotation.y = -.7 * k; });
      act(G.me, 'water', -4.62, .98, 2.78, 4); act(o, 'water', -4.62, .98, 2.6, 4); basin.visible = kind === 'wash'; let fun = false;
      await tween(kind === 'splash' ? 3.6 : 4.4, (k, t) => { run(jetS, sp.x, sp.y, sp.z - .0, .235 * min(1, t * 14)); basin.position.y = F + .748 + .075 * t; if (random() < .5) puff(sp.x + (random() - .5) * .06, F + .77, sp.z + (random() - .5) * .06, (random() - .5) * .3, .35 + random() * .3, (random() - .5) * .3, .35, .35, DROP, 3);
        if (kind === 'wash' && random() < .5) puff(-4.60 + (random() - .5) * .26, basin.position.y + .012, 2.605 + (random() - .5) * .24, 0, .012 + (random() < .1 ? .16 : 0), 0, 1.6, .75, FOAM); if (kind === 'warm' && random() < .35) puff(sp.x + (random() - .5) * .1, F + .92, sp.z + (random() - .5) * .1, 0, .16, 0, 1.4, .13, STEAM);
        if (kind === 'splash' && (t * 6 % 1) < .30 && t > .12) { const a = Math.floor(t * 6) % 2 ? 1 : -1; for (let n = 0; n < 5; n++) puff(sp.x + .05, F + .98, sp.z, .5 + random() * 1.3, 1.5 + random() * 1.3, a * random() * 1.0, .9, .9, DROP, 7); if (!fun && t > .4) { fun = true; say(o, o === G.her ? 'Oh, you will regret that. Beautifully.' : 'This is my good shirt! It is not. Again!'); } } });
      await tween(.25, k => { lever.rotation.y = -.7 * (1 - k); }); jetS.visible = false; snd('switch', -4.8, 1.1, 2.8, .5); if (basin.visible) await tween(1.2, k => { basin.position.y = F + .823 - .085 * k; }); basin.visible = false;
      await say(kind === 'splash' ? null : o, { wash: 'You wash, I dry, nobody mentions the skillet.', splash: 'Score: water one, everybody else soaked.', warm: 'Ten warm fingers. Twenty, if you count yours.' }[kind]); did('sink', kind);
    } });

    // ================================================================ the barn lamp: the bulb glows and a soft pool of light is painted on wall and counter
    const bulb = N('lamp_bulb'), shade = N('lamp'), glowTex = soft, glow = new THREE.MeshBasicMaterial({ map: glowTex, color: 0xffb765, transparent: true, opacity: 0, blending: THREE.AdditiveBlending, depthWrite: false, toneMapped: true }); let lit = 0, want = 0;
    const pool = (w, h, x, y, z, rx, ry) => { const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), glow); m.rotation.set(rx, ry, 0, 'YXZ'); m.position.set(x, y, z); m.visible = false; m.renderOrder = 4; root.add(m); return m; }, pools = [pool(1.5, 1.5, -4.924, F + 1.66, 2.88, 0, PI / 2), pool(1.3, .55, -4.61, F + .9245, 2.88, -PI / 2, PI / 2)]; pools[1].rotation.set(-PI / 2, 0, PI / 2);
    if (bulb) { bulb.material = bulb.material.clone(); bulb.material.emissive = new THREE.Color(1, .62, .28); bulb.material.emissiveIntensity = 0; }
    shade && thing({ id: 'lamp', object: shade, r: 2.0, first: -.03, label: () => want ? 'Lamp off' : 'Lamp on', async use() { want = 1 - want; snd('switch', -4.85, 2.1, 2.88); act(G.me, 'reach', -4.7, 2.1, 2.88, .8); did('lamp', want ? 'on' : 'off'); await G.wait(.4); if (want) await say(null, 'A barn lamp for two people and no cows.'); } });

    // ================================================================ the fridge
    const door = keep(N('fridge_door')); let raids = 0;
    door && thing({ id: 'fridge', object: door, r: 1.9, label: 'Look in the fridge', async use() {
      snd('door', -4.2, .9, .5, .6); act(G.me, 'reach', -4.2, .95, .8, 1.2); await tween(.9, k => { door.rotation.y = home.get(door).r = -1.45 * k; }); const L = [[other(), 'Six sauces and one heroic lemon.'], [other(), 'We were here five minutes ago. It is the same fridge.'], [G.me, 'If you stand here long enough, it becomes meditation.']][raids++ % 3]; await say(...L); await tween(.8, k => { door.rotation.y = -1.45 * (1 - k); }); door.quaternion.copy(home.get(door).q); snd('door', -4.2, .9, .5, .4); did('fridge');
    } });

    return { update(dt) {
      for (const [k, s] of steamers) { if (G.time > s.until) { steamers.delete(k); continue; } s.n += dt * s.rate; while (s.n > 1) { s.n--; puff(s.x + (random() - .5) * 2 * s.r, s.y, s.z + (random() - .5) * 2 * s.r, (random() - .5) * .04, .13 + random() * .10, (random() - .5) * .04, 1.5 + random() * .7, .15, STEAM); } }
      if (cloud.visible) { live = 0; for (let i = 0; i < M; i++) { const p = puffs[i], j = i * 3; if (p.t >= p.l) { if (K[i * 4 + 3]) { K[i * 4 + 3] = 0; P[j + 1] = -50; } continue; } p.t += dt; live++; p.v.y -= p.g * dt; P[j] += p.v.x * dt; P[j + 1] += p.v.y * dt; P[j + 2] += p.v.z * dt; const k = min(1, p.t / p.l); K.set(p.c, i * 4); K[i * 4 + 3] = p.a * min(1, k * 6) * (1 - k); Z[i] = p.c === DROP ? .20 : p.c === FOAM ? .32 : .45 + 1.1 * k; } pg.attributes.psize.needsUpdate = pg.attributes.position.needsUpdate = pg.attributes.color.needsUpdate = true; if (!live && !steamers.size) cloud.visible = false; }
      if (burners.kettle.visible || burners.pan.visible) fire.opacity = .62 + .2 * sin(G.time * 23) * sin(G.time * 13.7);
      if (lit !== want) { lit += (want - lit) * (1 - exp(-9 * dt)); if (Math.abs(lit - want) < .004) lit = want; if (bulb) bulb.material.emissiveIntensity = 5 * lit; glow.opacity = .42 * lit; pools.forEach(m => m.visible = lit > .01); }
      if (clean > 0 && (clean -= dt) <= 0 && crumbs) { crumbs.scale.setScalar(1); crumbs.visible = true; }                  // this is a desert: the sand comes back
    } };
  }
};
