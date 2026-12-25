// The director of the nine heads: when one drifts in, where it comes from, how it circles the two, and what happens when they turn toward it.
//
// G.demons.list      nine records { id, lesson, colour, state, healed, seen, ignored, size, module, object, s, update(dt, s), fade(k), pos, yaw }
//                    state: 'away' | 'coming' (loading) | 'arrive' | 'drift' | 'fight' | 'healed' | 'leave'. object, s, module... exist from 'arrive' to 'leave' only.
//          .current  the record that is here now, or null           .spawn(id, { near, line, first })  now, wherever they are; resolves with the record (or null)
//          .dismiss()  lets the present one fade                    .quiet = true  keeps them away (for the story)       .next  seconds until the next one
// In a fight the record is the fight's: it may move record.object (feet of the world, head centre, faces +z) and set record.s.mood/near/hit/open/heal. Calling
// record.update(dt, s) is optional; whenever a frame passes without it, the director does it. G.fight(record) must resolve with { healed }.
// Events: 'demon' with 'appear' | 'leave' | 'tap' (a feeling), or 'visit' | 'greet' | 'gone' (a healed one, passing by as company).
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
const { sin, cos, PI, min, max, exp, abs, hypot, atan2, random } = Math, wrap = a => atan2(sin(a), cos(a)), damp = (a, b, k, dt) => a + (b - a) * (1 - exp(-k * dt)), sat = x => min(1, max(0, x)), ease = x => (x = sat(x)) * x * (3 - 2 * x), rand = (a, b) => a + (b - a) * random(), pick = L => L[Math.floor(random() * L.length)];
const IDS = ['shame', 'fear', 'unworthy', 'rage', 'jealousy', 'control', 'abandon', 'grief', 'numb'], BASE = .55;   // metres tall

// where each one lives in the house (house metres): room, the thing it comes out of, and which way it comes out
const HOME = { shame: ['bedroom', [-5.16, 1.45, -3.35], [-1, 0, 0]], fear: ['living', [6.6, 1.5, 1.65], [-1, 0, 0]], unworthy: ['office', [-9.2, 1.0, 3.6], [.5, 1, 0]], rage: ['kitchen', [-3.33, 1.15, 5.0], [0, 1, -.3]], jealousy: ['living', [6.0, .75, -.6], [-.4, 1, 0]],
  control: ['living', [6.5, 1.55, -3.2], [-1, .1, .2]], abandon: ['living', [.95, .75, 2.6], [.2, 1, -.4]], grief: ['bedroom', [-5.7, 1.75, -2.0], [0, 0, -1]], numb: ['bedroom', [-8.24, .75, -4.62], [.3, 1, 0]] };
// what the two just did or chose can call one up ('room:thing' or 'room:thing=choice')
const STIRS = { shame: ['bedroom:mirror', 'bathroom:towel', 'dining:drawing=us', 'kitchen:sweep=other', 'bathroom:washlet'], fear: ['living:blind=down', 'bathroom:bath=dark', 'living:porchlight', 'hall:shell=worry', 'dining:tea-ask', 'hall:light=off'],
  unworthy: ['living:craft=unfinished', 'living:synth', 'living:uke', 'living:autoharp', 'office:globe', 'living:lapharp', 'hall:laundry=search'], rage: ['living:stove', 'kitchen:cook', 'living:pillow=throw', 'kitchen:sink', 'living:synth=wild'],
  jealousy: ['living:couch', 'movement:dancer=ask', 'kitchen:honey=taste', 'kitchen:eat', 'movement:silk=push', 'bedroom:glasses'], control: ['kitchen:sweep=me', 'hall:laundry=fold', 'dining:fan', 'bedroom:clock', 'living:pillow=fluff', 'dining:flowers'],
  abandon: ['living:recliner', 'office:letter', 'movement:silk=rest', 'porch:bench', 'office:letter_end=bird', 'living:cards=keep'], grief: ['bedroom:closet', 'dining:candle=release', 'office:letter_end=kept', 'bedroom:drawing', 'living:feel=heavy', 'dining:candle=out'],
  numb: ['bedroom:bed', 'office:nap', 'living:feel=unsure', 'office:futons', 'bathroom:bath', 'hall:laundry=ignore', 'kitchen:fridge'] };
const OUTSIDE = { grief: 2, abandon: 2, fear: 2, numb: 1.5 };

export default async function (G) {
  const { THREE } = G, V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), H = G.house; let lessons = {}; try { lessons = (await import('./lessons.js')).default; } catch (e) { console.warn('lessons', e.message); }
  G.state ??= { did: {}, healed: [], swords: [], bond: 0, ...(G.saved ?? {}) }; G.save ??= () => G.state; const S = G.state; S.healed ??= []; S.demons ??= {}; const memo = id => S.demons[id] ??= { seen: 0, ignored: 0, fought: 0 };
  const list = IDS.map(id => ({ id, lesson: lessons[id] ?? { name: id, emotion: id, arrives: '...', taunts: ['...'], healed: '...' }, colour: [1, .8, .6], state: 'away', get healed() { return S.healed.includes(id); }, get seen() { return memo(id).seen; }, get ignored() { return memo(id).ignored; }, size: 1, pos: V(), vel: V(), yaw: 0, broken: false }));
  const by = Object.fromEntries(list.map(d => [d.id, d])), calm = G.still ? 0 : 1;

  // ================ the head itself: loaded when it is needed, let go of afterwards
  // solid skin gathers and dissolves grain by grain, so nothing has to be sorted (the alpha channel of a texture may hold something else and is ignored)
  function gather(m) {
    const before = m.onBeforeCompile, key = m.customProgramCacheKey() + '|gather'; m.alphaHash = true; m.customProgramCacheKey = () => key;
    m.onBeforeCompile = function (s, r) { before.call(this, s, r); s.fragmentShader = s.fragmentShader.replace('#include <alphahash_fragment>', 'if(opacity<1.&&opacity<getAlphaHashThreshold(vPosition))discard;diffuseColor.a=1.;'); };
  }
  async function load(d) {
    const url = import.meta.url.replace(/demons\.js.*$/, 'demons/'), [mod, gltf] = await Promise.all([import(`./demons/${d.id}.js`).then(m => m.default), G.fetchBytes(`${url}${d.id}.glb`, () => {}).then(b => new GLTFLoader().parseAsync(b, ''))]);
    const head = mod.create(THREE, gltf), holder = new THREE.Group(), fade = { value: 0 }, mats = new Map(), shadows = []; holder.name = 'demon ' + d.id; holder.add(head.object); holder.rotation.order = 'YXZ'; holder.visible = false;
    head.object.traverse(o => { if (!o.material) return; if (o.castShadow) shadows.push(o); for (const m of [o.material].flat()) { if (mats.has(m)) continue; mats.set(m, { opacity: m.opacity, env: m.envMapIntensity });
      if (m.isShaderMaterial) { m.uniforms.uFade = fade; m.fragmentShader = 'uniform float uFade;' + m.fragmentShader.replace(/\}\s*$/, 'gl_FragColor.a*=uFade;}'); } else if (!m.transparent) gather(m); } });
    const hit = new THREE.Mesh(new THREE.SphereGeometry(.42, 12, 8), new THREE.MeshBasicMaterial()); hit.visible = false; holder.add(hit); G.scene.add(holder);
    let frame = -9, faded = -1, env = 1; const s = { time: 0, mood: d.healed ? 'healed' : 'lurk', near: 0, hit: 0, open: 0, heal: d.healed ? 1 : 0 };
    Object.assign(d, { module: mod, colour: mod.colour ?? d.colour, object: holder, head, s, hitMesh: hit,
      update(dt, q = s) { frame = tick; q.time = G.time; head.update(dt, q); }, beat(dt) { if (frame >= tick - 1) return; s.time = G.time; head.update(dt, s); },
      fade(k) { k = sat(k); if (abs(k - faded) < .002 && k !== 0 && k !== 1 || k === faded) return; faded = fade.value = d.faded = k; holder.visible = k > .004; for (const [m, b] of mats) if (!m.isShaderMaterial) m.opacity = b.opacity * k; for (const o of shadows) o.castShadow = k > .55; },
      light(k) { if (abs(k - env) < .004) return; env = k; for (const [m, b] of mats) if (b.env !== undefined) m.envMapIntensity = b.env * k; },
      free() { holder.removeFromParent(); hit.geometry.dispose(); hit.material.dispose(); try { head.dispose(); } catch (e) { console.warn(d.id, e.message); }
        for (const root of [head.object, gltf.scene]) root.traverse(o => { o.geometry?.dispose(); for (const m of [o.material].flat()) if (m) { for (const k in m) if (m[k]?.isTexture && m[k] !== G.scene.environment) m[k].dispose(); m.dispose(); } }); for (const k of ['module', 'object', 'head', 's', 'hitMesh', 'update', 'beat', 'fade', 'light', 'free', 'item', 'faded']) delete d[k]; } });
    head.update(1 / 60, s); d.fade(0); d.light(H.inside(G.me.pos) ? .6 : 1);
    holder.visible = true; const job = G.renderer.compileAsync(holder, G.cam, G.scene).catch(() => {}); holder.visible = false; await job; for (const m of mats.keys()) for (const k in m) if (m[k]?.isTexture && m[k].image) G.renderer.initTexture(m[k]);
    return d;
  }

  // ================ what is around them: clear distance in 24 directions, refreshed one ray at a time
  const N = 24, STEP = 2 * PI / N, clear = new Float32Array(N).fill(4), room = new Float32Array(N), anchor = V(), ray = V(), a = V(), b = V(), c = V(), f = V(), up = V(0, 1, 0), tall = []; let sweep = 0, inn = true;
  const measure = () => { tall.length = 0; for (const p of Object.values(H.parts)) for (const q of p.mod?.colliders ?? []) if ((q.h ?? 1) > 1.25) { if (q.r) tall.push([H.HOME.x + q.x, H.HOME.z + q.z, q.r]); else if (q.ry) tall.push([H.HOME.x + q.x, H.HOME.z + q.z, max(.2, (q.w + q.d) / 4)]); } }; measure(); G.on('part', measure);
  const cast = (from, dir, far) => { let d = min(far, H.inside(from) ? H.cast(from, dir, far) : G.cast(from, dir, far)); for (const t of tall) { const x = t[0] - from.x, z = t[1] - from.z, l = x * dir.x + z * dir.z; if (l < 0 || l > d) continue; const q = abs(x * dir.z - z * dir.x); if (q < t[2]) d = l - t[2]; } return max(0, d); };   // furniture lower than the head does not matter
  const probe = i => { ray.set(sin(i * STEP), 0, cos(i * STEP)); clear[i] = cast(anchor, ray, 4.4); };
  const sees = (from, to) => { ray.subVectors(to, from); const L = ray.length() || 1; return cast(from, ray.divideScalar(L), L) >= L - .12; };
  function where() { const h = G.him.pos, k = G.her.pos, me = G.me, far = hypot(h.x - k.x, h.z - k.z) > 2.6; anchor.set(far ? me.pos.x : (h.x + k.x) / 2, 0, far ? me.pos.z : (h.z + k.z) / 2); inn = H.inside(me.pos); if (H.inside(anchor) !== inn) anchor.set(me.pos.x, 0, me.pos.z); anchor.y = me.pos.y + 1.6; }
  // how far out the head may be in direction i; 0 where it would be in the way
  function reach(size) {
    const third = G.view.first < .5, cy = atan2(G.cam.position.x - anchor.x, G.cam.position.z - anchor.z), v = G.lead.vel, walking = hypot(v.x, v.z) > .3, wy = atan2(v.x, v.z);
    for (let i = 0; i < N; i++) { const th = i * STEP; let r = min(clear[i], clear[(i + 1) % N], clear[(i + N - 1) % N]) - .36 * size; if (third && abs(wrap(th - cy)) < .75) r = 0; if (walking && abs(wrap(th - wy)) < .42) r = 0; room[i] = r; }
  }
  const at = th => room[((Math.round(th / STEP) % N) + N) % N];
  const bestDir = near => { let k = -1, s = -1e9; const cy = G.c.yaw; for (let i = 0; i < N; i++) { if (room[i] < .55) continue; const th = i * STEP, q = min(room[i], 2.2) - (near === undefined ? .55 * abs(abs(wrap(th - cy)) - .35) : .9 * abs(wrap(th - near))) + random() * .1; if (q > s) { s = q; k = i; } } return k < 0 ? null : k * STEP; };

  // ================ where it comes in: out of its own thing, a mirror, a window, a corner; outside from behind a boulder or up out of the sand
  const doors = []; for (const m of H.plan.mirrors) { const y = m.yaw * PI / 180; doors.push({ kind: 'mirror', room: m.room, at: H.at(m.at[0], 1.45 + (m.at[1] > 1.4 ? .15 : 0), m.at[2]), n: V(sin(y), 0, cos(y)), deep: .35 }); }
  for (const w of H.plan.walls) for (const o of w.open) if (o.kind === 'window') { const L = hypot(w.b[0] - w.a[0], w.b[1] - w.a[1]), ux = (w.b[0] - w.a[0]) / L, uz = (w.b[1] - w.a[1]) / L, m = (o.s + o.e) / 2, p = H.at(w.a[0] + ux * m, min(1.75, max(1.5, (o.y0 + o.y1) / 2)), w.a[1] + uz * m); for (const s of [1, -1]) { const r = H.roomAt(p.x - uz * s * .4, p.z + ux * s * .4); if (r && !H.roomAt(p.x + uz * s * .4, p.z - ux * s * .4)) doors.push({ kind: 'window', room: r, at: p, n: V(-uz * s, 0, ux * s), deep: 1.0 }); } }
  for (const [id, r] of Object.entries(H.plan.rooms)) for (const [x, z, nx, nz] of [[r.x0, r.z0, 1, 1], [r.x1, r.z0, -1, 1], [r.x0, r.z1, 1, -1], [r.x1, r.z1, -1, -1]]) doors.push({ kind: 'corner', room: id, at: H.at(x + nx * .28, r.y + 1.95, z + nz * .28), n: V(nx, -.35, nz).normalize(), deep: .2 });
  function entrance(d, near) {
    const eye = b.set(G.me.pos.x, G.me.pos.y + 1.55, G.me.pos.z), fx = sin(G.c.yaw), fz = cos(G.c.yaw), view = p => { const x = p.x - eye.x, z = p.z - eye.z; return (x * fx + z * fz) / (hypot(x, z) || 1); }; let best = null, s = -1e9; const third = G.view.first < .5;
    const offer = (e, bonus) => { a.copy(e.at).addScaledVector(e.n, .55); const D = hypot(a.x - eye.x, a.z - eye.z); if (D < (e.kind === 'mirror' ? .95 : 1.25) || D > e.far) return; const q = bonus + (view(a) > (third ? .72 : .6) ? 2 : 0) + random() * .8 - (D > 5 && !third ? .4 : 0) + (near ? 2 - hypot(a.x - near.x, a.z - near.z) : 0); if (q > s && sees(eye, a)) { s = q; best = { ...e, at: e.at.clone(), n: e.n.clone() }; } };
    if (inn) { const h = HOME[d.id]; if (h) offer({ kind: 'home', at: H.at(...h[1]), n: V(...h[2]).normalize(), deep: .3, far: 7 }, 1.4); for (const e of doors) { e.far = 6.5; offer(e, e.kind === 'corner' ? 0 : .7); } }
    else { for (const k of G.world.colliders) if (k.r > .5 && k.r < 3.5 && hypot(k.x - eye.x, k.z - eye.z) < 12) { const x = k.x - eye.x, z = k.z - eye.z, D = hypot(x, z) || 1, y = G.height(k.x, k.z), t = min(2.4, k.r * 1.1 + .7); if (D < k.r + 1.6 || view(k) < .55 && random() < .8) continue; const q = (view(k) > .72 ? 1.6 : 0) + 1 - D * .06 + random() * .8; if (q > s) { s = q; best = { kind: 'boulder', at: V(k.x + x / D * k.r * .35, y + t - .6, k.z + z / D * k.r * .35), n: V(0, 1, 0), deep: t - .3 }; } }
      if (!best) { const th = G.c.yaw + rand(-.4, .4), x = anchor.x + sin(th) * 5.5, z = anchor.z + cos(th) * 5.5; best = { kind: 'sand', at: V(x, G.height(x, z) + .9, z), n: V(0, 1, 0), deep: .9 }; } }
    if (!best) { const th = bestDir() ?? G.c.yaw, r = min(1.8, max(.7, at(th))); best = { kind: 'air', at: V(anchor.x + sin(th) * r, anchor.y - .35, anchor.z + cos(th) * r), n: V(0, 1, 0), deep: .3 }; }
    return best;
  }

  // ---- a loose swirl of its colour while it gathers and when it goes
  const MOTES = 44, seeds = new Float32Array(MOTES * 3).map(random), mg = new THREE.BufferGeometry(); mg.setAttribute('position', new THREE.BufferAttribute(seeds, 3)); mg.boundingSphere = new THREE.Sphere(V(), 1.4);
  const mu = { uT: { value: 0 }, uK: { value: 0 }, uPx: { value: 800 }, uC: { value: new THREE.Color() } }, motes = new THREE.Points(mg, new THREE.ShaderMaterial({ uniforms: mu, transparent: true, depthWrite: false,
    vertexShader: 'uniform float uT,uK,uPx;varying float vA;void main(){vec3 s=position;float l=fract(s.x+uT*(.16+.12*s.y)),r=mix(1.05,.20,l)*(.7+.5*s.z),a=6.283*s.y+uT*(.5+.6*s.z)+l*2.6;vec4 v=modelViewMatrix*vec4(cos(a)*r,(s.z-.5)*mix(1.1,.45,l)+.06*sin(uT+s.x*20.),sin(a)*r,1.);gl_Position=projectionMatrix*v;gl_PointSize=clamp(uPx*projectionMatrix[1][1]*(.006+.012*s.y)/-v.z,1.,40.);vA=sin(3.1416*l)*uK;}',
    fragmentShader: 'uniform vec3 uC;varying float vA;void main(){float d=length(gl_PointCoord-.5)*2.;gl_FragColor=vec4(uC,vA*smoothstep(1.,.1,d)*.55);\n#include <tonemapping_fragment>\n#include <colorspace_fragment>\n}' })); motes.visible = false; motes.renderOrder = 4; G.scene.add(motes); const buf = new THREE.Vector2(); motes.onBeforeRender = r => { const t = r.getRenderTarget(); mu.uPx.value = (t ? t.height : r.getDrawingBufferSize(buf).y) * .5; };

  // ================ one visit
  let current = null, tick = 0, timer = rand(60, 90), since = 0, quietFor = 0, stir = null, last = null, lastWasFriend = true, coming = false, unseen = null; const t = { state: 0, stay: 0, total: 0, th: 0, dir: 1, r: 2.4, blocked: 0, blink: 0, talk: 0, look: 0, who: 0, whoT: 0, from: V(), to: V(), notice: 0, turn: 0, spin: 0, greeted: false, lift: 0, env: 1, hid: 0 }, goal = V();
  const free = () => G.mode === 'walk' && !G.interact.busy && !G.ui.choosing && !D.quiet;
  const talk = (d, text) => { t.talk = min(4, text.length * .055); return G.ui.say(text, { who: d.lesson.name }); };

  async function spawn(id, { near, line, home = true, auto = false } = {}) {
    if (coming || current) { if (current?.state !== 'drift' && current) return null; if (current) { leave(true); gone(); } if (coming) return null; } const d = by[id]; if (!d) return null; coming = true; d.state = 'coming';
    try { await load(d); } catch (e) { console.warn('demon', id, e.message); d.broken = true; d.state = 'away'; coming = false; return null; } if (auto) for (let w = 0; w < 30 && !free(); w++) await G.wait(.5); coming = false; if (G.mode === 'fight' || auto && !free()) { d.free(); d.state = 'away'; return null; }
    where(); for (let i = 0; i < N; i++) probe(i); reach(1); const friend = d.healed, m = memo(id), e = entrance(d, near?.pos ?? near); current = d; d.friend = friend; d.size = (friend ? .68 : min(1.6, 1 + .16 * m.ignored)) * (inn ? 1 : 1.22);   // a little more of it under the open sky
    d.entrance = e.kind; d.state = 'arrive';
    t.from.copy(e.at).addScaledVector(e.n, -e.deep); t.to.copy(e.at).addScaledVector(e.n, .55); d.pos.copy(t.from); d.vel.set(0, 0, 0); d.yaw = atan2(anchor.x - e.at.x, anchor.z - e.at.z); Object.assign(t, { state: 0, stay: friend ? 34 : 40, total: 0, blocked: 0, blink: 0, talk: 0, look: 0, notice: 0, whoT: 7, who: 0, turn: 0, spin: 0, greeted: false, lift: 0, hid: 0, th: d.yaw + PI, dir: wrap(G.c.yaw - d.yaw - PI) >= 0 ? 1 : -1, r: 2.6 });
    d.object.position.copy(d.pos); d.object.scale.setScalar(d.size); d.object.rotation.set(0, d.yaw, 0); mu.uC.value.setRGB(...d.colour).lerp(new THREE.Color(1, .93, .82), friend ? .65 : .2);
    d.item = G.interact.add({ id: 'demon', kind: 'demon', object: d.object, pick: d.hitMesh, at: d.mark = V(), r: 9, free: true, first: .04, label: friend ? `Say hello to ${d.lesson.name}` : 'Turn toward it', when: () => current === d && d.state === 'drift' || d.state === 'arrive' && t.state > 1.1 ? unseen !== d : false, use: () => friend ? greet(d) : meet(d) });
    if (!friend) { m.seen++; const first = m.seen === 1; d.line = line ?? (first ? d.lesson.arrives : d.lesson.taunts[(m.seen - 2) % d.lesson.taunts.length]); if (home && first && e.kind === 'home' && d.lesson.home) G.ui.say(d.lesson.home.line); } else d.line = null;
    G.emit('demon', friend ? 'visit' : 'appear', d); return d;
  }
  // they notice: both look, and whoever is standing about turns toward it
  function notice(d, secs) { for (const w of G.pair) if (!G.moves?.busy?.(w)) { if (!(w === G.me && G.view.first > .5)) try { G.moves?.act?.(w, 'look', { target: d.object, secs })?.catch?.(() => {}); } catch { /* only a bonus */ } } t.turn = 1.3; }
  const turned = new Set();
  function turnBodies(dt, i, d) { t.turn -= dt; for (const w of G.pair) { const y = atan2(d.pos.x - w.pos.x, d.pos.z - w.pos.z), idle = t.turn > 0 && free() && !w.pin && !w.held && w.speed < .12 && G.me.speed < .12 && hypot(i.x, i.y) < .1 && !G.moves?.busy?.(w) && !G.moves?.seated?.(w) && !(w === G.me && G.view.first > .5), on = idle && abs(wrap(y - w.yaw)) > (turned.has(w) ? .12 : .7); if (on) { w.face = y; w.go = STOP; turned.add(w); } else if (turned.has(w)) { turned.delete(w); if (w.go === STOP) { w.go = null; w.face = null; } } } } const STOP = { x: 0, z: 0 };

  function leave(fast) { const d = current; if (!d || d.state === 'leave' || d.state === 'fight') return; d.state = 'leave'; t.state = 0; t.fast = !!fast; const x = d.pos.x - anchor.x, z = d.pos.z - anchor.z, l = hypot(x, z) || 1; t.to.set(d.pos.x + x / l * .5, d.pos.y + .55, d.pos.z + z / l * .5); }
  function gone() { const d = current; if (!d) return; current = null; last = d; lastWasFriend = d.friend; G.interact.remove(d.item); for (const w of turned) if (w.go === STOP) w.go = w.face = null; turned.clear(); motes.visible = false; G.emit('demon', d.friend ? 'gone' : 'leave', d); d.free(); d.state = 'away'; since = 0; stir = null; timer = max(timer, rand(90, 240)); }

  // ---- turning toward it
  async function meet(d) {
    if (current !== d || d.state === 'fight' || d.state === 'leave' || G.mode !== 'walk') return; d.state = 'fight'; d.fade(1); motes.visible = false; t.talk = 0; for (const w of turned) if (w.go === STOP) w.go = w.face = null; turned.clear(); G.emit('demon', 'tap', d); G.ui.hush(); memo(d.id).fought++; let healed = false;
    if (G.fight) { const up = G.pair.filter(w => G.moves?.seated?.(w)); if (up.length) await Promise.race([Promise.all(up.map(w => G.moves.stand(w))), G.wait(2.5)]); d.s.mood = 'fight'; try { healed = !!(await G.fight(d))?.healed; } catch (e) { console.error('fight', e); if (G.mode === 'fight') G.mode = 'walk'; G.driveCam = null; } }
    else { d.state = 'drift'; await talk(d, d.lesson.belief ?? '...'); if (current === d && d.state === 'drift') leave(); return; }   // no fight to be had yet: it says what it believes, and goes
    if (current !== d) return; timer = rand(100, 240); d.s.hit = d.s.open = 0; d.pos.copy(d.object.position); d.vel.set(0, 0, 0); d.yaw = d.object.rotation.y; d.size = d.object.scale.x; where(); t.th = atan2(d.pos.x - anchor.x, d.pos.z - anchor.z);
    if (healed) { if (!d.healed) S.healed.push(d.id); memo(d.id).ignored = 0; d.s.mood = 'healed'; d.s.heal = 1; d.state = 'healed'; d.fade(1); t.state = 0; t.r = 2.2; } else { d.s.mood = 'lurk'; d.s.heal = 0; d.state = 'drift'; leave(true); }
  }
  // a healed one that was passing: a few kind words, a turn in the air
  async function greet(d) { if (t.greeted) return; t.greeted = true; t.stay = max(t.stay, 9); t.spin = calm; G.emit('demon', 'greet', d); G.audio?.play?.('chime', { at: d.pos, gain: .5 }); for (const w of G.pair) if (!(w === G.me && G.view.first > .5) && !G.moves?.busy?.(w)) G.moves?.act?.(w, 'wave', { target: d.object, secs: 2 }); await talk(d, d.lesson.healed); }

  // ---- how it moves: round them at an arm's length or three, at head height, out of the way, never through a wall
  function drift(d, dt) {
    const k = d.size, tight = d.friend || d.state === 'healed', x0 = d.pos.x - anchor.x, z0 = d.pos.z - anchor.z, rho = hypot(x0, z0), phi = atan2(x0, z0);
    if (t.blink > 0) { t.blink -= dt; d.fade(ease((t.blink - .9) / .5)); if (t.blink <= .9) { const th = bestDir(); if (th === null) { t.blink = 1.4; return; } const r = max(.65, min(2.3, at(th))); t.th = th; d.pos.set(anchor.x + sin(th) * r, anchor.y, anchor.z + cos(th) * r); d.vel.set(0, 0, 0); d.fade(0); t.blink = -.9; } return; }
    if (t.blink < 0) { t.blink = min(0, t.blink + dt); d.fade(ease(1 + t.blink / .9)); }
    if (rho < 3.6) { const e = wrap(phi - t.th); if (abs(e) > .55) t.th += wrap(phi - t.th) * min(1, dt * 3); }
    const off = abs(wrap(t.th - G.c.yaw)), pace = (off < .7 ? .22 : off > 1.6 ? .75 : .42) * (calm ? 1 : .5) * (tight ? .8 : 1);   // lingers where it can be seen, hurries round behind
    const here = at(t.th); t.hid = off > 1.25 && G.view.first > .5 ? t.hid + dt : 0; if (t.hid > 4 && here > .9) { const e = wrap(G.c.yaw - t.th); if (at(t.th + Math.sign(e) * .38) > .9) t.dir = Math.sign(e); if (t.hid > 9) { t.hid = 0; if (abs(wrap((bestDir() ?? t.th) - G.c.yaw)) < 1) { t.blink = 1.4; return; } } }   // not seen for a while: comes round, or gathers again in front
    const next = at(t.th + t.dir * .38), want = 1.05;
    if (here < min(want, .9)) { const th = bestDir(t.th); if (th !== null) { const e = wrap(th - t.th); t.th += Math.sign(e) * min(abs(e), dt * 1.5); } } else if (next < want) { if (at(t.th - t.dir * .38) >= want) t.dir = -t.dir; } else t.th = wrap(t.th + t.dir * pace / max(1, t.r) * dt);
    t.r = damp(t.r, (tight ? 2.6 : 2.35 - .5 * sat(t.stay < 20 ? 1 : 0)) + .55 * sin(G.time * .31 + 1) * calm, 1.2, dt); const r = max(.6, min(t.r, max(here, .6)));
    goal.set(anchor.x + sin(t.th) * r, 0, anchor.z + cos(t.th) * r); for (const w of G.pair) { const x = goal.x - w.pos.x, z = goal.z - w.pos.z, l = hypot(x, z) || 1; if (l < 1) { goal.x += x / l * (1 - l); goal.z += z / l * (1 - l); } }
    if (G.view.first > .5) { const x = goal.x - G.cam.position.x, z = goal.z - G.cam.position.z, l = hypot(x, z) || 1, m = 1.15 + .2 * k; if (l < m) { goal.x += x / l * (m - l); goal.z += z / l * (m - l); } }
    goal.y = anchor.y + (here < 1 ? .1 : 0) + calm * (.07 * sin(G.time * .9) + .045 * sin(G.time * 1.7 + 2)); if (!inn) goal.y = max(goal.y, G.height(d.pos.x, d.pos.z) + .75 + .3 * k);
    const far = rho > 4, w = far ? 1.6 : 2.4, cap = far ? 3.2 : 1.7; a.subVectors(goal, d.pos).multiplyScalar(w * w).addScaledVector(d.vel, -2 * w); d.vel.addScaledVector(a, dt); const sp = d.vel.length(); if (sp > cap) d.vel.multiplyScalar(cap / sp); d.pos.addScaledVector(d.vel, dt);
    // walls: if they went round a corner or through a door, it lets go and gathers again where they are
    const q = ((Math.round(phi / STEP) % N) + N) % N, lim = clear[q] - .3 * k; if (rho > lim && clear[q] < 4.3) { if (rho < lim + .5) { const e = (rho - max(.5, lim)) * min(1, dt * 4) / rho; d.pos.x -= x0 * e; d.pos.z -= z0 * e; t.blocked = max(0, t.blocked - dt * .5); } else t.blocked += dt; } else t.blocked = 0;
    if (H.inside(d.pos) !== inn && rho > 1.5) t.blocked += dt * .5; if (t.blocked > .45 || rho > 11) { t.blocked = 0; t.blink = 1.4; }
  }
  function face(d, dt) {
    if ((t.whoT -= dt) < 0) { t.whoT = rand(3, 7); t.who = random() < .68 ? 0 : 1; } const w = t.who ? G.other : G.me, eye = w === G.me && G.view.first > .5 ? G.cam.position : a.set(w.pos.x, w.man.position.y + w.eye, w.pos.z), dx = eye.x - d.pos.x, dy = eye.y - d.pos.y, dz = eye.z - d.pos.z;
    d.yaw = wrap(d.yaw + wrap(atan2(dx, dz) - d.yaw) * (1 - exp(-3.2 * dt))); t.lift = damp(t.lift, min(.45, max(-.45, atan2(dy, hypot(dx, dz)))), 3, dt); let y = d.yaw; if (t.spin > 0) { t.spin = max(0, t.spin - dt / 1.6); y += 2 * PI * ease(1 - t.spin); }
    const side = d.vel.x * cos(d.yaw) - d.vel.z * sin(d.yaw); d.object.rotation.set(-t.lift, y, calm * (.05 * sin(G.time * .7) - min(.22, max(-.22, side * .16)))); d.object.position.copy(d.pos);
  }

  function run(dt, i) {
    const d = current; t.state += dt; t.total += dt; where(); probe(sweep++ % N); if (tick % 2) probe(sweep++ % N); if (tick % 3 === 0) reach(d.size); d.light(t.env = damp(t.env, H.inside(d.pos) ? .6 : 1, 3, dt));
    const near = hypot(d.pos.x - G.me.pos.x, d.pos.z - G.me.pos.z), s = d.s; let swirl = 0;
    if (d.state !== 'fight') { s.near = damp(s.near, 1 - ease((near - 1.1) / 2.2), 3, dt); t.talk -= dt; s.open = damp(s.open, t.talk > 0 ? .16 + .34 * abs(sin(G.time * 9.1) * sin(G.time * 5.3 + 1)) : 0, 18, dt); s.hit = 0; }
    if (d.state === 'arrive') { const T = calm ? 2.6 : 1.4, k = ease(t.state / T); d.pos.lerpVectors(t.from, t.to, k); d.fade(ease(t.state / (T * .8))); swirl = sin(PI * sat(t.state / (T + .6))); face(d, dt); d.object.scale.setScalar(d.size * (.72 + .28 * k)); if (!t.notice && t.state > T * .55) { t.notice = 1; notice(d, 4.5); }
      if (t.state >= T) { d.state = 'drift'; t.state = 0; t.th = atan2(d.pos.x - anchor.x, d.pos.z - anchor.z); d.vel.subVectors(t.to, t.from).multiplyScalar(.12); if (d.line) talk(d, d.line); } }
    else if (d.state === 'drift') { drift(d, dt); face(d, dt); if (free() || t.total > 110) t.stay -= dt; if (t.stay < 0) { if (!d.friend) memo(d.id).ignored = min(4, memo(d.id).ignored + 1); leave(); } t.look += dt; if (t.look > 11) { t.look = random() * 4; if (free()) notice(d, 2.4), t.turn = 0; } }
    else if (d.state === 'healed') { drift(d, dt); d.size = damp(d.size, .8, 1.2, dt); d.object.scale.setScalar(d.size); face(d, dt); if (t.state > 7) { d.friend = false; leave(); } }
    else if (d.state === 'leave') { const T = t.fast ? .9 : 3.4, k = sat(t.state / T); d.vel.multiplyScalar(exp(-3 * dt)); d.pos.addScaledVector(d.vel, dt); a.subVectors(t.to, d.pos); d.pos.addScaledVector(a, min(1, dt * .7)); if (inn) { const m = H.plan.rooms[H.roomAt(d.pos.x, d.pos.z)]; if (m) d.pos.y = min(d.pos.y, H.FLOOR + m.ceil - .34 * d.size); } face(d, dt); d.fade(min(d.faded, 1 - ease(k))); swirl = sin(PI * k); if (k >= 1) { gone(); return; } }
    turnBodies(dt, i, d); d.beat(dt); d.mark.copy(d.state === 'fight' ? d.object.position : d.pos); d.mark.y -= .37 * d.size;
    unseen = d; if (d.state !== 'fight' && d.faded > .5 && sees(a.copy(G.cam.position), c.copy(d.pos))) unseen = null;
    const m = swirl * calm; mu.uK.value = m; motes.visible = m > .01; if (motes.visible) { mu.uT.value = G.time; motes.position.copy(d.pos); motes.scale.setScalar(d.size); }
  }

  // ================ when: the first after a minute or so, then every minute and a half to four, sooner when something stirred one up
  function choose() {
    const here = inn ? H.roomAt(G.me.pos.x, G.me.pos.z) : null, open = list.filter(d => !d.broken && !d.healed), friends = list.filter(d => !d.broken && d.healed && d !== last); if (stir && G.time < stir.until && !by[stir.id].healed && !by[stir.id].broken) return stir.id;
    if (friends.length && (!open.length || !lastWasFriend && random() < (open.length < 3 ? .6 : .28))) return pick(friends).id; if (!open.length) return null; let sum = 0; const w = open.map(d => { const q = (d === last && open.length > 1 ? .02 : 1) * (here === HOME[d.id][0] ? 4 : 1) * (here ? 1 : OUTSIDE[d.id] ?? 1) * (memo(d.id).seen ? .6 : 1); sum += q; return q; }); let r = random() * sum; for (let i = 0; i < open.length; i++) if ((r -= w[i]) <= 0) return open[i].id; return open.at(-1).id;
  }
  G.on('awake', () => { if (!current) { timer = rand(60, 90); since = 0; } });
  G.on('did', (id, ch) => { const key = String(id), full = `${key}=${ch}`, L = IDS.filter(q => !by[q].healed && (STIRS[q].includes(full) || STIRS[q].includes(key))); if (!L.length || current) return; const exact = L.filter(q => STIRS[q].includes(full)); stir = { id: pick(exact.length ? exact : L), until: G.time + 60 }; if (since > (last ? 75 : 55) && random() < .5) timer = min(timer, rand(4, 11)); });

  const D = G.demons = { list, by, get current() { return current; }, get next() { return timer; }, set next(v) { timer = v; }, quiet: false, spawn, dismiss: () => leave() };
  return G.addUpdate((dt, i) => {
    tick++; if (current) { run(dt, i); return; } const ok = free() && !coming; quietFor = ok ? quietFor + dt : 0; if (!ok) return; since += dt; timer -= dt; if (timer > 0 || quietFor < 3) return; timer = rand(90, 240); where(); const id = choose(); if (id) spawn(id, { auto: true });
  });
}
