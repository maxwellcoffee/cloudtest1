// The director of the nine heads: when one drifts in, where it comes from, how it circles the two, and what happens when they turn toward it.
//
// G.demons.list      nine records { id, lesson, colour, state, healed, seen, ignored, size, module, object, s, update(dt, s), fade(k), pos, yaw }
//                    state: 'away' | 'coming' (loading) | 'arrive' | 'drift' | 'fight' | 'healed' | 'leave'. object, s, module... exist from 'arrive' to 'leave' only.
//          .current  the record that is here now, or null           .spawn(id, { near, line, first })  now, wherever they are; resolves with the record (or null)
//          .dismiss()  lets the present one fade                    .quiet = true  keeps them away (for the story); the clock goes on, only the arrival waits
//          .next  seconds until the next one
// In a fight the record is the fight's: it may move record.object (feet of the world, head centre, faces +z) and set record.s.mood/near/hit/open/heal. Calling
// record.update(dt, s) is optional; whenever a frame passes without it, the director does it. G.fight(record) must resolve with { healed }.
// Events: 'demon' with 'appear' | 'leave' | 'tap' (a feeling), or 'visit' | 'greet' | 'gone' (a healed one, passing by as company).
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
const { sin, cos, PI, min, max, exp, abs, hypot, atan2, random } = Math, wrap = a => atan2(sin(a), cos(a)), damp = (a, b, k, dt) => a + (b - a) * (1 - exp(-k * dt)), sat = x => min(1, max(0, x)), ease = x => (x = sat(x)) * x * (3 - 2 * x), rand = (a, b) => a + (b - a) * random(), pick = L => L[Math.floor(random() * L.length)];
const IDS = ['shame', 'fear', 'unworthy', 'rage', 'jealousy', 'control', 'abandon', 'grief', 'numb'], SAFE = 1.55, EXPO = 1.18;   // metres kept to each of them; the exposure the heads were painted for

// where each one lives in the house (house metres): room, the thing it comes out of, and which way it comes out
const HOME = { shame: ['bedroom', [-5.16, 1.45, -3.35], [-1, 0, 0]], fear: ['living', [6.6, 1.5, 1.65], [-1, 0, 0]], unworthy: ['office', [-9.2, 1.0, 3.6], [.5, 1, 0]], rage: ['kitchen', [-3.33, 1.15, 5.0], [0, 1, -.3]], jealousy: ['living', [6.0, .75, -.6], [-.4, 1, 0]],
  control: ['living', [6.5, 1.55, -3.2], [-1, .1, .2]], abandon: ['living', [.95, .75, 2.6], [.2, 1, -.4]], grief: ['bedroom', [-5.7, 1.75, -2.0], [0, 0, -1]], numb: ['bedroom', [-8.24, .75, -4.62], [.3, 1, 0]] };
// what the two just did or chose can call one up ('room:thing' or 'room:thing=choice')
const STIRS = { shame: ['bedroom:mirror=hair', 'bathroom:towel', 'dining:drawing=us', 'kitchen:sweep=other', 'bathroom:washlet'], fear: ['living:blind=down', 'bathroom:bath=dark', 'living:porchlight', 'hall:shell=worry', 'dining:tea-ask', 'hall:light=off'],
  unworthy: ['living:craft=unfinished', 'living:synth', 'living:uke', 'living:autoharp', 'office:globe', 'living:lapharp', 'hall:laundry=search'], rage: ['living:stove', 'kitchen:cook', 'living:pillow=throw', 'kitchen:sink', 'living:synth=wild'],
  jealousy: ['living:couch', 'movement:dancer=ask', 'kitchen:honey=taste', 'kitchen:eat', 'movement:silk=push', 'bedroom:mirror=kiss'], control: ['kitchen:sweep=me', 'hall:laundry=fold', 'dining:fan', 'bedroom:clock', 'living:pillow=fluff', 'dining:flowers'],
  abandon: ['living:recliner', 'office:letter', 'movement:silk=rest', 'porch:bench', 'office:letter_end=bird', 'living:cards=keep'], grief: ['bedroom:closet', 'dining:candle=release', 'office:letter_end=kept', 'bedroom:drawing', 'living:feel=heavy', 'dining:candle=out'],
  numb: ['bedroom:bed', 'office:nap', 'living:feel=unsure', 'office:futons', 'bathroom:bath', 'hall:laundry=ignore', 'kitchen:fridge'] };
// the colour at the edge of the three whose own is nearly none
const EDGE = { fear: [.16, .72, 1], grief: [.12, .74, .66], numb: [.42, .80, 1] };
const OUTSIDE = { grief: 2, abandon: 2, fear: 2, numb: 1.5 };

export default async function (G) {
  const { THREE } = G, V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), H = G.house; let lessons = {}; try { lessons = (await import('./lessons.js')).default; } catch (e) { console.warn('lessons', e.message); }
  G.state ??= { did: {}, healed: [], swords: [], bond: 0, ...(G.saved ?? {}) }; G.save ??= () => G.state; const S = G.state; S.healed ??= []; S.demons ??= {}; const memo = id => S.demons[id] ??= { seen: 0, ignored: 0, fought: 0 };
  const list = IDS.map(id => ({ id, lesson: lessons[id] ?? { name: id, emotion: id, arrives: '...', taunts: ['...'], healed: '...' }, colour: [1, .8, .6], state: 'away', get healed() { return S.healed.includes(id); }, get seen() { return memo(id).seen; }, get ignored() { return memo(id).ignored; }, size: 1, pos: V(), vel: V(), yaw: 0, fails: 0, retryAt: 0 }));
  const by = Object.fromEntries(list.map(d => [d.id, d])), calm = G.still ? 0 : 1;

  // ================ the head itself: loaded when it is needed, let go of afterwards
  // solid skin gathers and dissolves grain by grain, so nothing has to be sorted (the alpha channel of a texture may hold something else and is ignored)
  function gather(m) {
    const before = m.onBeforeCompile, key = m.customProgramCacheKey() + '|gather'; m.alphaHash = true; m.customProgramCacheKey = () => key;
    m.onBeforeCompile = function (s, r) { before.call(this, s, r); s.fragmentShader = s.fragmentShader.replace('#include <alphahash_fragment>', 'if(opacity<1.&&opacity<getAlphaHashThreshold(vPosition))discard;diffuseColor.a=1.;'); };
  }
  // what glows by itself keeps its look when the eye opens indoors: uEye is 1 outside and falls as the exposure rises
  // and in a white room it keeps its own air: a little less of the room's light on it, a stronger glow, and an edge in its colour (uIn 0..1)
  function glows(m, eye, inn_, hue) {
    const before = m.onBeforeCompile, key = m.customProgramCacheKey() + '|eye2' + !!m.map; m.customProgramCacheKey = () => key;
    m.onBeforeCompile = function (s, r) { before.call(this, s, r); Object.assign(s.uniforms, { uEye: eye, uIn: inn_, uHue: hue }); s.fragmentShader = 'uniform float uEye,uIn;uniform vec3 uHue;\n' + s.fragmentShader.replace('totalDiffuse + totalSpecular + totalEmissiveRadiance', `(totalDiffuse + totalSpecular) * (1. - .34 * uIn) + totalEmissiveRadiance * uEye * (1. + .9 * uIn) + uHue * (uEye * uIn * ${m.map ? '1.3' : '0.'} * pow(1. - clamp(dot(normal, normalize(vViewPosition)), 0., 1.), 2.6))`); };
  }
  async function load(d, job) {
    const url = import.meta.url.replace(/demons\.js.*$/, 'demons/'), again = d.fails ? '?r=' + d.fails : '', alive = () => { job.t = performance.now(); };   // a failed module may be remembered by the browser under its old address
    const [mod, gltf] = await Promise.all([import(`./demons/${d.id}.js${again}`).then(m => m.default), G.fetchBytes(`${url}${d.id}.glb`, alive).then(b => new GLTFLoader().parseAsync(b, ''))]); alive();
    const scrap = root => root.traverse(o => { o.geometry?.dispose(); for (const m of [o.material].flat()) if (m) { for (const k in m) if (m[k]?.isTexture && m[k] !== G.scene.environment) m[k].dispose(); m.dispose(); } }); if (job.dead) { scrap(gltf.scene); return; }
    const head = mod.create(THREE, gltf), holder = new THREE.Group(), fade = { value: 0 }, eye = { value: 1 }, inside_ = { value: 0 }, hue = { value: new THREE.Vector3(...(EDGE[d.id] ?? mod.colour ?? d.colour)) }, mats = new Map(), lit = [], shadows = [], catches = []; holder.name = 'demon ' + d.id; holder.add(head.object); holder.rotation.order = 'YXZ'; holder.visible = false;
    head.object.traverse(o => { if (!o.material) return; if (o.castShadow) shadows.push(o); if (o.isMesh && [o.material].flat().some(m => m.isMeshStandardMaterial)) catches.push([o, o.receiveShadow]); for (const m of [o.material].flat()) { if (mats.has(m)) continue; mats.set(m, { opacity: m.opacity });
      if (m.isShaderMaterial) { m.uniforms = { ...m.uniforms, uFade: fade, uEye: eye }; m.fragmentShader = 'uniform float uFade,uEye;' + m.fragmentShader.replace('#include <tonemapping_fragment>', 'gl_FragColor.rgb*=uEye;\n#include <tonemapping_fragment>').replace(/\}\s*$/, 'gl_FragColor.a*=uFade;}'); } else { if (!m.transparent) gather(m); if (m.isMeshStandardMaterial) { glows(m, eye, inside_, hue); lit.push(m); } } } });
    const hit = new THREE.Mesh(new THREE.SphereGeometry(.42, 12, 8), new THREE.MeshBasicMaterial()); hit.visible = false; holder.add(hit); G.scene.add(holder);
    let frame = -9, faded = -1, map, strong = 1, goal = 1, indoors = null, beat = 0; const s = { time: 0, mood: d.healed ? 'healed' : 'lurk', near: 0, hit: 0, open: 0, heal: d.healed ? 1 : 0 };
    Object.assign(d, { module: mod, colour: mod.colour ?? d.colour, object: holder, head, s, hitMesh: hit,
      update(dt, q = s) { frame = tick; q.time = G.time; head.update(dt, q); }, beat(dt) { if (frame >= tick - 1) return; s.time = G.time; head.update(dt, s); },
      fade(k) { k = sat(k); if (abs(k - faded) < .002 && k !== 0 && k !== 1 || k === faded) return; faded = fade.value = d.faded = k; holder.visible = k > .004; for (const [m, b] of mats) if (!m.isShaderMaterial) m.opacity = b.opacity * k; for (const o of shadows) o.castShadow = k > .55; },
      // it stands in the light of the room it is in: that room's reflections, as bright as the air at this spot, and no sun through the walls (three.js only heeds envMapIntensity on a material's own envMap)
      light(dt) {
        if (dt === undefined || beat++ % 6 === 0) { const p = d.state === 'fight' ? holder.position : d.pos, L = H.light, id = G.world.away > .5 ? null : H.roomAt(p.x, p.z), baked = id && L?.ready; let to = G.scene.environment; goal = 1;
          if (baked) { const e = L.env(id), q = H.plan.rooms[id], lum = c => .2126 * c[0] + .7152 * c[1] + .0722 * c[2], mid = heart[id] ??= lum(L.air(id, (q.x0 + q.x1) / 2, q.y + 1.35, (q.z0 + q.z1) / 2, 0, 0, 0, [])); goal = min(1.5, max(.5, lum(L.air(id, p.x - H.HOME.x, p.y - H.FLOOR, p.z - H.HOME.z, 0, 0, 0, tone)) / max(mid, 1e-3))) * ROOM; if (e) to = e; else goal *= .25; } else if (id) goal = .6;
          if (to !== map) { map = to; for (const m of lit) m.envMap = to; } if (!!id !== indoors) { indoors = !!id; for (const [o, was] of catches) o.receiveShadow = was || indoors; } }
        strong = dt === undefined ? goal : damp(strong, goal, 3, dt); for (const m of lit) m.envMapIntensity = strong; { const to = indoors && !(G.world.away > .5) ? d.healed ? .35 : 1 : 0; inside_.value = dt === undefined ? to : damp(inside_.value, to, 2, dt); } eye.value = G.world.away > .5 ? 1 : min(1, EXPO / G.renderer.toneMappingExposure); },
      free() { holder.removeFromParent(); hit.geometry.dispose(); hit.material.dispose(); for (const m of lit) m.envMap = null; try { head.dispose(); } catch (e) { console.warn(d.id, e.message); }
        for (const root of [head.object, gltf.scene]) scrap(root); for (const k of ['module', 'object', 'head', 's', 'hitMesh', 'update', 'beat', 'fade', 'light', 'free', 'item', 'faded']) delete d[k]; } });
    head.update(1 / 60, s); d.fade(0); d.pos.copy(G.me.pos); d.light();
    holder.visible = true; const ready = G.renderer.compileAsync(holder, G.cam, G.scene).catch(() => {}); holder.visible = false; await ready; if (job.dead) return; for (const m of mats.keys()) for (const k in m) if (m[k]?.isTexture && m[k].image) G.renderer.initTexture(m[k]);
  }
  const heart = {}, tone = [0, 0, 0], ROOM = 1.15;   // brightness at the middle of each room; a little fill light, as the two people have
  // a line that dropped must not cost a head for good, nor hold up the others: 25 s without a byte and it is given up, and tried again later
  async function fetchHead(d) {
    const job = { t: performance.now(), dead: false }; let bell; try { await Promise.race([load(d, job), new Promise((_, no) => { bell = setInterval(() => { if (performance.now() - job.t > 25000) no(new Error('nothing arrives')); }, 1000); })]); d.fails = 0; return true; }
    catch (e) { console.warn('demon', d.id, e.message); job.dead = true; d.free?.(); d.fails++; d.retryAt = G.time + 60 * d.fails; return false; } finally { clearInterval(bell); }
  }

  // ================ what is around them: clear distance in 24 directions, refreshed one ray at a time
  const N = 24, STEP = 2 * PI / N, clear = new Float32Array(N).fill(4), room = new Float32Array(N), anchor = V(), ray = V(), a = V(), b = V(), c = V(), f = V(), up = V(0, 1, 0), tall = []; let sweep = 0, inn = true;
  const measure = () => { tall.length = 0; for (const p of Object.values(H.parts)) for (const q of p.mod?.colliders ?? []) if ((q.h ?? 1) > 1.25) { if (q.r) tall.push([H.HOME.x + q.x, H.HOME.z + q.z, q.r]); else if (q.ry) tall.push([H.HOME.x + q.x, H.HOME.z + q.z, max(.2, (q.w + q.d) / 4)]); } }; measure(); G.on('part', measure);
  const cast = (from, dir, far, pad = 0) => { let d = min(far, H.inside(from) ? H.cast(from, dir, far) : G.cast(from, dir, far)); for (const t of tall) { const x = t[0] - from.x, z = t[1] - from.z, l = x * dir.x + z * dir.z; if (l < 0 || l > d) continue; const q = abs(x * dir.z - z * dir.x); if (q < t[2] + pad) d = l - t[2]; } return max(0, d); };   // furniture lower than the head does not matter
  const probe = i => { ray.set(sin(i * STEP), 0, cos(i * STEP)); clear[i] = cast(anchor, ray, 4.4); };
  const sees = (from, to) => { ray.subVectors(to, from); const L = ray.length() || 1; return cast(from, ray.divideScalar(L), L, .24) >= L - .12; };   // not half behind the tree either
  function where() { const h = G.him.pos, k = G.her.pos, me = G.me, far = hypot(h.x - k.x, h.z - k.z) > 2.6; anchor.set(far ? me.pos.x : (h.x + k.x) / 2, 0, far ? me.pos.z : (h.z + k.z) / 2); inn = H.inside(me.pos); if (H.inside(anchor) !== inn) anchor.set(me.pos.x, 0, me.pos.z); anchor.y = me.pos.y + 1.6; }
  // where something is in the picture, from left to right: 0 the middle, -1 and 1 the edges (an upright phone shows only about 19 degrees to each side)
  // in front of a mirror (the day starts at one) what shows in the glass counts too, with the sign turned round, so that moving 'home' always means towards the middle
  let lensYaw = 0, half = .8, inner = .8, glass = null, deep = 0; const lens = () => { const e = G.cam.position; G.cam.getWorldDirection(f); lensYaw = atan2(f.x, f.z); half = atan2(Math.tan(G.cam.fov * PI / 360) * G.cam.aspect, 1); inner = half > .6 ? .8 : .62; glass = null; if (inn && G.view.first > .5) for (const m of H.mirrors ?? []) { const x = e.x - H.group.position.x - m.r.position.x, z = e.z - H.group.position.z - m.r.position.z, s = x * m.n.x + z * m.n.z; if (m.r.visible && s > .1 && s < 2.4 && f.x * m.n.x + f.z * m.n.z < -.6) { glass = m; deep = s; } } },
    across = (x, z) => { const e = G.cam.position, p = wrap(atan2(x - e.x, z - e.z) - lensYaw) / half; if (!glass || abs(p) <= 1) return p; const n = glass.n, mx = H.group.position.x + glass.r.position.x, mz = H.group.position.z + glass.r.position.z, s = (x - mx) * n.x + (z - mz) * n.z; if (s < .3) return p; const rx = x - 2 * s * n.x, rz = z - 2 * s * n.z, k = deep / (deep + s), side = (e.x + (rx - e.x) * k - mx) * n.z - (e.z + (rz - e.z) * k - mz) * n.x, q = wrap(atan2(rx - e.x, rz - e.z) - lensYaw); return abs(side) < glass.w / 2 - .06 && abs(q) > .13 && abs(q) < half ? -q / half : p; }, pic = (th, r) => across(anchor.x + sin(th) * r, anchor.z + cos(th) * r);
  // over the shoulder the two of them can stand in front of it
  const covered = p => { if (G.view.first > .5) return false; const e = G.cam.position, x = p.x - e.x, z = p.z - e.z, L = hypot(x, z) || 1; for (const w of G.pair) { const u = w.pos.x - e.x, v = w.pos.z - e.z, l = (u * x + v * z) / L; if (l > .3 && l < L && abs(u * z - v * x) / L < .5) return true; } return false; };
  // how far out the head may be in direction i; 0 where it would be in the way
  function reach(size) {
    const third = G.view.first < .5, cy = atan2(G.cam.position.x - anchor.x, G.cam.position.z - anchor.z), v = G.lead.vel, walking = hypot(v.x, v.z) > .3, wy = atan2(v.x, v.z);
    for (let i = 0; i < N; i++) { const th = i * STEP; let r = min(clear[i], clear[(i + 1) % N], clear[(i + N - 1) % N]) - .36 * size; if (third && abs(wrap(th - cy)) < .75) r = 0; if (walking && abs(wrap(th - wy)) < .42) r = 0; room[i] = r; }
  }
  const at = th => room[((Math.round(th / STEP) % N) + N) % N];
  // the best place for it: in the picture, with room to keep its distance, and near to where it is (if that matters)
  const bestDir = near => { let k = -1, s = -1e9; for (let i = 0; i < N; i++) { if (room[i] < .55) continue; const th = i * STEP, p = abs(pic(th, min(room[i], 2.4))), q = .7 * min(room[i], 2.4) + (room[i] >= 1.6 ? .7 : 0) - (p <= inner + .05 ? .25 * abs(p - .4) : min(3, 1.5 + .4 * p)) * (near === undefined ? 1 : .6) - (near === undefined ? 0 : .9 * abs(wrap(th - near))) + random() * .1; if (q > s) { s = q; k = i; } } return k < 0 ? null : k * STEP; };

  // ================ where it comes in: out of its own thing, a mirror, a window, a corner; outside from behind a boulder or up out of the sand
  const doors = []; for (const m of H.plan.mirrors) { const y = m.yaw * PI / 180; doors.push({ kind: 'mirror', room: m.room, at: H.at(m.at[0], 1.45 + (m.at[1] > 1.4 ? .15 : 0), m.at[2]), n: V(sin(y), 0, cos(y)), deep: .35 }); }
  for (const w of H.plan.walls) for (const o of w.open) if (o.kind === 'window') { const L = hypot(w.b[0] - w.a[0], w.b[1] - w.a[1]), ux = (w.b[0] - w.a[0]) / L, uz = (w.b[1] - w.a[1]) / L, m = (o.s + o.e) / 2, p = H.at(w.a[0] + ux * m, min(1.75, max(1.5, (o.y0 + o.y1) / 2)), w.a[1] + uz * m); for (const s of [1, -1]) { const r = H.roomAt(p.x - uz * s * .4, p.z + ux * s * .4); if (r && !H.roomAt(p.x + uz * s * .4, p.z - ux * s * .4)) doors.push({ kind: 'window', room: r, at: p, n: V(-uz * s, 0, ux * s), deep: 1.0 }); } }
  for (const [id, r] of Object.entries(H.plan.rooms)) for (const [x, z, nx, nz] of [[r.x0, r.z0, 1, 1], [r.x1, r.z0, -1, 1], [r.x0, r.z1, 1, -1], [r.x1, r.z1, -1, -1]]) doors.push({ kind: 'corner', room: id, at: H.at(x + nx * .28, r.y + 1.95, z + nz * .28), n: V(nx, -.35, nz).normalize(), deep: .2 });
  const GATE = [42, 176], down = V(0, -1, 0), topOf = k => { a.set(k.x, G.height(k.x, k.z) + 14, k.z); const h = G.world.hit?.(a, down, 14); return h ? a.y - h.d : G.height(k.x, k.z) + k.r * .8; };
  function entrance(d, near) {
    const third = G.view.first < .5, eye = b.copy(G.cam.position); if (!third) eye.set(G.me.pos.x, G.me.pos.y + 1.55, G.me.pos.z); let best = null, s = -1e9; const lies = p => { const q = abs(across(p.x, p.z)); return q <= inner ? 2.6 : -.6 * min(2, q - inner); };
    const offer = (e, bonus) => { a.copy(e.at).addScaledVector(e.n, .55); const D = min(...G.pair.map(w => hypot(a.x - w.pos.x, a.z - w.pos.z))); if (D < (e.least ?? (e.kind === 'mirror' ? 1.1 : SAFE)) || hypot(a.x - eye.x, a.z - eye.z) > e.far) return; const q = bonus + lies(a) + random() * .8 + (near ? 2 - hypot(a.x - near.x, a.z - near.z) : 0); if (q > s && sees(eye, a)) { s = q; best = { ...e, at: e.at.clone(), n: e.n.clone() }; } };
    if (inn) { const h = HOME[d.id]; if (h) { const p = H.at(...h[1]); offer({ kind: 'home', at: p, n: V(...h[2]).normalize(), deep: .3, far: 7 }, 1.4 + (abs(across(p.x, p.z)) < 1.8 ? .5 : 0)); } for (const e of doors) { e.far = 6.5; offer(e, e.kind === 'corner' ? 0 : .7); }
      // nothing of that in the picture: it seeps out of whatever they are looking at
      for (const p of [0, .3, -.3, .55, -.55]) { const y = lensYaw + p * half, L = cast(eye, c.set(sin(y), 0, cos(y)), 4.4); if (L < 1.45) continue; const n = c.clone().negate(); offer({ kind: L < 4.4 ? 'wall' : 'air', at: eye.clone().addScaledVector(c, L < 2.1 ? L + .2 : L - .28), n, deep: .2, far: 6.5, least: L < 2.4 ? .85 : SAFE }, L < 2.4 ? -1.7 : -1.2); } }
    else { const L = []; for (const k of G.world.colliders) { const D = hypot(k.x - eye.x, k.z - eye.z); if (k.r < .5 || k.r > 3.5 || D > 14 || D < k.r + 1.8 || hypot(k.x - GATE[0], k.z - GATE[1]) < 85) continue; const p = abs(across(k.x, k.z)); if (p > 1.3) continue; L.push([p + D * .08 + random() * .5, k, D]); }
      for (const [, k, D] of L.sort((x, y) => x[0] - y[0]).slice(0, 5)) { const g = G.height(k.x, k.z), top = topOf(k), ux = (k.x - eye.x) / D, uz = (k.z - eye.z) / D, clearOf = p => { const x = p.x - G.lead.pos.x, z = p.z - G.lead.pos.z, l = hypot(x, z); return l > SAFE + .4 && l < 8 && abs(across(p.x, p.z)) < .85 && sees(eye, p); };
        if (top - g < 1.9) { const to = V(k.x, max(top + .5, g + 1.35), k.z); if (!clearOf(to)) continue; best = { kind: 'boulder', from: V(k.x + ux * k.r * .5, max(g + .2, top - .75), k.z + uz * k.r * .5), to }; }   // a low one: up from behind it
        else for (const sd of random() < .5 ? [1, -1] : [-1, 1]) { for (const o of [.45, .8, 1.2]) { const e = k.r + o, x = -uz * sd, z = ux * sd, to = V(k.x + x * e, 0, k.z + z * e); to.y = G.height(to.x, to.z) + 1.55; if (!clearOf(to) || !clearOf(c.set(to.x - x * .25, to.y, to.z - z * .25))) continue; best = { kind: 'boulder', to, from: V(to.x - x * (k.r * .5 + .75) + ux * k.r * .45, to.y - .1, to.z - z * (k.r * .5 + .75) + uz * k.r * .45) }; break; } if (best) break; }   // a tall one: round its side
        if (best) break; }
      if (!best) { const y = lensYaw + rand(.25, .7) * (random() < .5 ? 1 : -1) * half, D = third ? hypot(G.lead.pos.x - eye.x, G.lead.pos.z - eye.z) + 2.7 : 4.2, x = eye.x + sin(y) * D, z = eye.z + cos(y) * D; best = { kind: 'sand', at: V(x, G.height(x, z) + .9, z), n: V(0, 1, 0), deep: .9 }; } }
    if (!best) { const th = bestDir() ?? lensYaw, r = min(1.8, max(.7, at(th))); best = { kind: 'air', at: V(anchor.x + sin(th) * r, anchor.y - .35, anchor.z + cos(th) * r), n: V(0, 1, 0), deep: .3 }; }
    best.from ??= best.at.clone().addScaledVector(best.n, -best.deep); best.to ??= best.at.clone().addScaledVector(best.n, .55); if (covered(best.to)) best.to.y += .6; return best;
  }

  // ---- a loose swirl of its colour while it gathers and when it goes
  const MOTES = 44, seeds = new Float32Array(MOTES * 3).map(random), mg = new THREE.BufferGeometry(); mg.setAttribute('position', new THREE.BufferAttribute(seeds, 3)); mg.boundingSphere = new THREE.Sphere(V(), 1.4);
  const mu = { uT: { value: 0 }, uK: { value: 0 }, uPx: { value: 800 }, uC: { value: new THREE.Color() }, uEye: { value: 1 } }, motes = new THREE.Points(mg, new THREE.ShaderMaterial({ uniforms: mu, transparent: true, depthWrite: false,
    vertexShader: 'uniform float uT,uK,uPx;varying float vA;void main(){vec3 s=position;float l=fract(s.x+uT*(.16+.12*s.y)),r=mix(1.05,.20,l)*(.7+.5*s.z),a=6.283*s.y+uT*(.5+.6*s.z)+l*2.6;vec4 v=modelViewMatrix*vec4(cos(a)*r,(s.z-.5)*mix(1.1,.45,l)+.06*sin(uT+s.x*20.),sin(a)*r,1.);gl_Position=projectionMatrix*v;gl_PointSize=clamp(uPx*projectionMatrix[1][1]*(.006+.012*s.y)/-v.z,1.,40.);vA=sin(3.1416*l)*uK;}',
    fragmentShader: 'uniform vec3 uC;uniform float uEye;varying float vA;void main(){float d=length(gl_PointCoord-.5)*2.;gl_FragColor=vec4(uC*uEye,vA*smoothstep(1.,.1,d)*.55);\n#include <tonemapping_fragment>\n#include <colorspace_fragment>\n}' })); motes.visible = false; motes.renderOrder = 4; G.scene.add(motes); const buf = new THREE.Vector2(); motes.onBeforeRender = r => { const t = r.getRenderTarget(); mu.uPx.value = (t ? t.height : r.getDrawingBufferSize(buf).y) * .5; };

  // ---- when it is outside the picture, a soft light in its colour at that edge of the screen says where
  const layer = globalThis.document?.getElementById('ui'), rim = layer && document.createElement('div'), box = layer?.querySelector('.say'); if (rim) { rim.style.cssText = 'position:absolute;left:0;top:0;width:88px;height:260px;margin:-130px -44px;border-radius:50%;opacity:0;transition:opacity .5s;background:radial-gradient(closest-side,currentColor,transparent)'; layer.prepend(rim); } const hsl = {}; let rimOn = false, rimT = 0;
  function edge(dt, d) {
    let on = false; if (d && (d.state === 'arrive' || d.state === 'drift') && d.faded > .3 && G.mode === 'walk' && !G.ui.choosing) { a.copy(d.pos).applyMatrix4(G.cam.matrixWorldInverse); const w = -a.z * Math.tan(half); if (a.z > 0 || abs(a.x) > w * 1.03) { rimT += dt; on = rimT > .3; if (on && rim) { const y = .5 - .5 * max(-.6, min(.5, atan2(a.y, hypot(a.x, a.z)) / (G.cam.fov * PI / 360))); rim.style.transform = `translate(${a.x < 0 ? 0 : G.canvas.clientWidth}px,${(y * G.canvas.clientHeight).toFixed(0)}px)`; } } else rimT = 0; }
    D.rim = on; if (on === rimOn) return; rimOn = on; if (!rim) return; if (on) { mu.uC.value.getHSL(hsl); rim.style.color = `hsl(${(hsl.h * 360).toFixed(0)} ${max(45, hsl.s * 100).toFixed(0)}% 42%)`; } rim.style.opacity = on ? .5 : 0;
  }
  // while a feeling is in the room the picture darkens a little toward its edges, in its colour (which also carries the words). Nothing of that for a healed one
  const shade = layer && document.createElement('div'); if (shade) { shade.style.cssText = 'position:absolute;inset:0;opacity:0;transition:opacity 1.6s'; layer.prepend(shade); } let shadeOn = false;
  function dusk(d) { const on = !!d && !d.friend && G.mode === 'walk' && (d.state === 'arrive' || d.state === 'drift'); if (on === shadeOn) return; shadeOn = on; if (!shade) return; if (on) { const q = EDGE[d.id] ?? d.colour, m = Math.max(...q), k = q.map(v => Math.round(18 + 46 * v / m)).join(','); shade.style.background = `radial-gradient(ellipse 78% 86% at 50% 42%,rgba(${k},0) 20%,rgba(${k},.05) 38%,rgba(${k},.16) 56%,rgba(${k},.34) 74%,rgba(${k},.54) 90%,rgba(${k},.66) 100%)`; } shade.style.transitionDuration = G.mode === 'fight' ? '.5s' : '1.6s'; shade.style.opacity = on ? 1 : 0; }
  const showing = () => G.ui.showing ?? !!box?.classList.contains('on');

  // ================ one visit
  let current = null, tick = 0, timer = rand(60, 90), since = 0, soonest = 60, quietFor = 0, stir = null, last = null, lastWasFriend = true, coming = false, unseen = null; const t = { state: 0, stay: 0, total: 0, th: 0, dir: 1, r: 2.4, blocked: 0, blink: 0, talk: 0, look: 0, who: 0, whoT: 0, from: V(), to: V(), notice: 0, turn: 0, spin: 0, greeted: false, lift: 0, hid: 0, full: 1, roam: 0, lost: 0, up: 0, line: null }, goal = V();
  const free = () => G.mode === 'walk' && !G.interact.busy && !G.ui.choosing && !D.quiet;
  // it speaks when nobody else does, so its mouth and voice always belong to the words on the screen. Resolves when the line has been read, or was let go
  const hold = () => { const q = t.line; t.line = null; q?.done(); }, talk = (d, text) => { hold(); return new Promise(done => { t.line = { text, done, age: 0 }; }); };
  function speak(d, dt) { const q = t.line; if (!q) return; if ((q.age += dt) > 20) return hold(); if (showing() || G.ui.choosing || G.story?.talking) return; t.line = null; t.talk = min(4, q.text.length * .055); G.ui.say(q.text, { who: d.lesson.name }).then(q.done); }

  async function spawn(id, { near, line, home = true, auto = false } = {}) {
    if (coming || current) { if (current?.state !== 'drift' && current) return null; if (current) { leave(true); gone(); } if (coming) return null; } const d = by[id]; if (!d) return null; coming = true; d.state = 'coming';
    const got = await fetchHead(d); if (!got) { d.state = 'away'; coming = false; return null; } if (auto) for (let w = 0; w < 30 && !free(); w++) await G.wait(.5); coming = false; if (G.mode === 'fight' || auto && !free()) { d.free(); d.state = 'away'; return null; }
    where(); lens(); for (let i = 0; i < N; i++) probe(i); reach(1); const friend = d.healed, m = memo(id), e = entrance(d, near?.pos ?? near); current = d; if (stir?.id === id) stir = null; d.friend = friend; t.full = d.size = (friend ? .68 : min(1.6, 1 + .16 * m.ignored)) * (inn ? 1 : 1.22);   // a little more of it under the open sky
    d.entrance = e.kind; d.state = 'arrive';
    t.from.copy(e.from); t.to.copy(e.to); d.pos.copy(t.from); d.vel.set(0, 0, 0); d.yaw = atan2(anchor.x - e.to.x, anchor.z - e.to.z); hold(); d.light(); Object.assign(t, { state: 0, stay: friend ? 34 : 40, total: 0, blocked: 0, blink: 0, talk: 0, look: 0, notice: 0, whoT: 7, who: 0, turn: 0, spin: 0, greeted: false, lift: 0, hid: 0, lost: 0, up: 0, roam: 0, th: d.yaw + PI, dir: across(e.to.x, e.to.z) > 0 ? -1 : 1, r: 2.6 });
    d.object.position.copy(d.pos); d.object.scale.setScalar(d.size); d.object.rotation.set(0, d.yaw, 0); mu.uC.value.setRGB(...d.colour).lerp(new THREE.Color(1, .93, .82), friend ? .65 : .2);
    d.item = G.interact.add({ id: 'demon', kind: 'demon', object: d.object, pick: d.hitMesh, at: d.mark = V(), r: 9, free: true, first: friend ? 0 : .05, label: friend ? `Say hello to ${d.lesson.name}` : 'Turn toward it', when: () => current === d && d.state === 'drift' || d.state === 'arrive' && t.state > 1.1 ? unseen !== d : false, use: () => friend ? greet(d) : meet(d) });
    if (!friend) { m.seen++; const first = m.seen === 1; d.line = line ?? (first ? d.lesson.arrives : d.lesson.taunts[(m.seen - 2) % d.lesson.taunts.length]); if (home && !m.home && e.kind === 'home' && d.lesson.home) { m.home = 1; G.ui.say(d.lesson.home.line); } } else d.line = null;
    G.emit('demon', friend ? 'visit' : 'appear', d); return d;
  }
  // they notice: both look, and whoever is standing about turns toward it
  function notice(d, secs) { for (const w of G.pair) if (!G.moves?.busy?.(w)) { if (!(w === G.me && G.view.first > .5)) try { G.moves?.act?.(w, 'look', { target: d.object, secs })?.catch?.(() => {}); } catch { /* only a bonus */ } } t.turn = 1.3; }
  const turned = new Set();
  function turnBodies(dt, i, d) { t.turn -= dt; for (const w of G.pair) { const y = atan2(d.pos.x - w.pos.x, d.pos.z - w.pos.z), idle = t.turn > 0 && free() && !w.pin && !w.held && w.speed < .12 && G.me.speed < .12 && hypot(i.x, i.y) < .1 && !G.moves?.busy?.(w) && !G.moves?.seated?.(w) && !(w === G.me && G.view.first > .5), on = idle && abs(wrap(y - w.yaw)) > (turned.has(w) ? .12 : .7); if (on) { w.face = y; w.go = STOP; turned.add(w); } else if (turned.has(w)) { turned.delete(w); if (w.go === STOP) { w.go = null; w.face = null; } } } } const STOP = { x: 0, z: 0 };

  function leave(fast) { const d = current; if (!d || d.state === 'leave' || d.state === 'fight') return; d.state = 'leave'; t.state = 0; t.fast = !!fast; const x = d.pos.x - anchor.x, z = d.pos.z - anchor.z, l = hypot(x, z) || 1; hold(); d.vel.multiplyScalar(.3); const q = ((Math.round(atan2(x, z) / STEP) % N) + N) % N, o = max(0, min(.5, clear[q] - l - .42 * d.size)); t.to.set(d.pos.x + x / l * o, d.pos.y + .55, d.pos.z + z / l * o); }   // up, and outwards only as far as there is room
  function gone() { const d = current; if (!d) return; current = null; last = d; lastWasFriend = d.friend; hold(); G.interact.remove(d.item); for (const w of turned) if (w.go === STOP) w.go = w.face = null; turned.clear(); motes.visible = false; soonest = max(soonest, 90); G.emit('demon', d.friend ? 'gone' : 'leave', d); d.free(); d.state = 'away'; since = 0; timer = max(timer, rand(90, 240)); }

  // ---- turning toward it
  async function meet(d) {
    if (current !== d || d.state === 'fight' || d.state === 'leave' || G.mode !== 'walk') return; d.state = 'fight'; d.fade(1); motes.visible = false; t.talk = 0; hold(); for (const w of turned) if (w.go === STOP) w.go = w.face = null; turned.clear(); G.emit('demon', 'tap', d); G.ui.hush(); memo(d.id).fought++; let healed = false;
    if (G.fight) { const up = G.pair.filter(w => G.moves?.seated?.(w)); if (up.length) await Promise.race([Promise.all(up.map(w => G.moves.stand(w))), G.wait(2.5)]); d.s.mood = 'fight'; try { healed = !!(await G.fight(d))?.healed; } catch (e) { console.error('fight', e); if (G.mode === 'fight') G.mode = 'walk'; G.driveCam = null; } }
    else { d.state = 'drift'; await talk(d, d.lesson.belief ?? '...'); if (current === d && d.state === 'drift') leave(); return; }   // no fight to be had yet: it says what it believes, and goes
    if (current !== d) return; timer = rand(100, 240); soonest = 100; d.s.hit = d.s.open = 0; d.pos.copy(d.object.position); d.vel.set(0, 0, 0); d.yaw = d.object.rotation.y; t.full = d.size = d.object.scale.x; where(); t.th = atan2(d.pos.x - anchor.x, d.pos.z - anchor.z);
    if (healed) { if (!d.healed) S.healed.push(d.id); memo(d.id).ignored = 0; d.s.mood = 'healed'; d.s.heal = 1; d.state = 'healed'; d.fade(1); t.state = 0; t.r = 2.2; t.who = 0; t.whoT = 6; } else { d.s.mood = 'lurk'; d.s.heal = 0; d.state = 'drift'; leave(true); }
  }
  // a healed one that was passing: a few kind words, a turn in the air
  async function greet(d) { if (t.greeted) return; t.greeted = true; t.stay = max(t.stay, 9); t.spin = calm; G.emit('demon', 'greet', d); G.audio?.play?.('chime', { at: d.pos, gain: .5 }); for (const w of G.pair) if (!(w === G.me && G.view.first > .5) && !G.moves?.busy?.(w)) G.moves?.act?.(w, 'wave', { target: d.object, secs: 2 }); await talk(d, d.lesson.healed); }

  // ---- how it moves: round them at an arm's length or three, at head height, out of the way, never through a wall
  const keepOff = (q, m) => { const x = goal.x - q.x, z = goal.z - q.z, l = hypot(x, z) || 1; if (l < m) { goal.x += x / l * (m - l); goal.z += z / l * (m - l); } };
  function drift(d, dt) {
    const k = d.size, tight = d.friend || d.state === 'healed', x0 = d.pos.x - anchor.x, z0 = d.pos.z - anchor.z, rho = hypot(x0, z0), phi = atan2(x0, z0);
    if (t.blink > 0) { t.blink -= dt; d.fade(ease((t.blink - .9) / .5)); if (t.blink <= .9) { const th = bestDir(); if (th === null) { t.blink = 1.4; return; } const r = max(.65, min(2.5, at(th))); t.dir = random() < .5 ? 1 : -1; t.roam = 0; t.th = th; d.pos.set(anchor.x + sin(th) * r, anchor.y, anchor.z + cos(th) * r); d.vel.set(0, 0, 0); d.fade(0); t.blink = -.9; } return; }
    if (t.blink < 0) { t.blink = min(0, t.blink + dt); d.fade(ease(1 + t.blink / .9)); }
    if (rho < 3.6) { const e = wrap(phi - t.th); if (abs(e) > .55) t.th += wrap(phi - t.th) * min(1, dt * 3); }
    // it lingers where they can see it and turns back at the edge of the picture; on a wide screen it now and then slips past the edge and returns
    const here = at(t.th), p = rho > .5 ? across(d.pos.x, d.pos.z) : pic(t.th, max(.6, min(t.r, here))), out = abs(p) > 1, home = p > 0 ? -1 : 1, v = G.lead.vel, still = hypot(v.x, v.z) < .3, want = 1.05; t.roam -= dt;
    if (out && t.roam <= 0) { if (at(t.th + home * .38) > .9) t.dir = home; t.hid += still ? dt : 0; } else { if (t.hid > 0) t.hid = max(0, t.hid - dt); if (abs(p) > inner && t.dir !== home && t.roam <= 0) { if (half > .6 && still && random() < .22) t.roam = 2.4; else t.dir = home; } }
    let crowd = false; for (const w of G.pair) { const x = d.pos.x - w.pos.x, z = d.pos.z - w.pos.z, l = hypot(x, z); if (l < 1.05) crowd = true; if (!still && l < 1.5 && x * v.x + z * v.z > .92 * l * hypot(v.x, v.z)) t.lost += dt * 3; }
    if (crowd) { crowd = false; for (let i = 0; i < N; i++) if (room[i] > 1.7) crowd = true; }   // too near although there is space elsewhere
    if (t.lost < 0 || unseen === d && d.faded > .5) t.lost += dt; else if (crowd) t.lost += dt * .5; else t.lost = max(0, t.lost - dt * 2); if (t.lost > (still ? 1.6 : .7)) { t.lost = still ? -9 : -1; t.blink = 1.4; return; }   // something stands between, or it stands in their way: it lets go and gathers again
    if (t.hid > 2.4) { t.hid = -3; const th = bestDir(); if (th !== null && abs(pic(th, min(room[Math.round(th / STEP) % N], 2.4))) < .95) { t.blink = 1.4; return; } }   // not seen for a while: gathers again in front of them
    const pace = (out ? 1.7 : abs(p) > inner ? .5 : .24) * (calm ? 1 : .5) * (tight ? .8 : 1), next = at(t.th + t.dir * .38);
    if (here < min(want, .9)) { const th = bestDir(t.th); if (th !== null) { const e = wrap(th - t.th); t.th += Math.sign(e) * min(abs(e), dt * 1.5); } } else if (next < want) { if (at(t.th - t.dir * .38) >= want && !out) t.dir = -t.dir; } else t.th = wrap(t.th + t.dir * pace / max(1, t.r) * dt);
    t.r = damp(t.r, (tight ? 2.6 : t.stay < 20 ? 2.3 : 2.55) + .45 * sin(G.time * .31 + 1) * calm, 1.2, dt); const r = max(.6, min(t.r, max(here, .6)));
    if (d.state === 'drift') { d.size = damp(d.size, t.full * (.74 + .26 * sat((here - 1.1) / .7)), 1.5, dt); d.object.scale.setScalar(d.size); }   // where there is little room it makes itself small instead of crowding them
    goal.set(anchor.x + sin(t.th) * r, 0, anchor.z + cos(t.th) * r); for (const w of G.pair) keepOff(w.pos, SAFE); if (G.view.first > .5) keepOff(G.cam.position, SAFE);
    { const x = goal.x - anchor.x, z = goal.z - anchor.z, l = hypot(x, z) || 1, m = max(.6, at(atan2(x, z))); if (l > m) { goal.x = anchor.x + x / l * m; goal.z = anchor.z + z / l * m; } }
    goal.y = anchor.y + (here < 1 ? .1 : 0) + calm * (.07 * sin(G.time * .9) + .045 * sin(G.time * 1.7 + 2)); t.up = damp(t.up, covered(d.pos) ? .62 : 0, 1.6, dt); goal.y += t.up; if (!inn) goal.y = max(goal.y, G.height(d.pos.x, d.pos.z) + .75 + .3 * k);
    const far = rho > 4, w = far ? 1.6 : 2.4, cap = far ? 3.2 : out ? 2.3 : 1.7; a.subVectors(goal, d.pos).multiplyScalar(w * w).addScaledVector(d.vel, -2 * w); d.vel.addScaledVector(a, dt); const sp = d.vel.length(); if (sp > cap) d.vel.multiplyScalar(cap / sp); d.pos.addScaledVector(d.vel, dt);
    for (const w of G.pair) { const x = d.pos.x - w.pos.x, z = d.pos.z - w.pos.z, l = hypot(x, z) || 1; if (l < .72) { const e = (.72 - l) * min(1, dt * 4) / l; d.pos.x += x * e; d.pos.z += z * e; } }
    if (inn) { const q = tick % 8 * PI / 4, m = .34 * k; ray.set(sin(q), 0, cos(q)); const l = cast(d.pos, ray, m); if (l < m) d.pos.addScaledVector(ray, (l - m) * .4); }   // feels its way along edges the rays from the middle miss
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
    const d = current; t.state += dt; t.total += dt; where(); lens(); probe(sweep++ % N); if (tick % 2) probe(sweep++ % N); if (tick % 3 === 0) reach(d.size); d.light(dt); if (d.state !== 'fight' && d.state !== 'leave') speak(d, dt);
    const near = hypot(d.pos.x - G.me.pos.x, d.pos.z - G.me.pos.z), s = d.s; let swirl = 0;
    if (d.state !== 'fight') { s.near = damp(s.near, 1 - ease((near - 1.1) / 2.2), 3, dt); t.talk -= dt; s.open = damp(s.open, t.talk > 0 ? .16 + .34 * abs(sin(G.time * 9.1) * sin(G.time * 5.3 + 1)) : 0, 18, dt); s.hit = 0; }
    if (d.state === 'arrive') { const T = calm ? 2.6 : 1.4, k = ease(t.state / T); d.pos.lerpVectors(t.from, t.to, k); d.fade(ease(t.state / (T * .8))); swirl = sin(PI * sat(t.state / (T + .6))); face(d, dt); d.object.scale.setScalar(d.size * (.72 + .28 * k)); if (!t.notice && t.state > T * .55) { t.notice = 1; notice(d, 4.5); }
      if (t.state >= T) { d.state = 'drift'; t.state = 0; t.th = atan2(d.pos.x - anchor.x, d.pos.z - anchor.z); d.vel.subVectors(t.to, t.from).multiplyScalar(.12); if (d.line) talk(d, d.line); } }
    else if (d.state === 'drift') { drift(d, dt); face(d, dt); if (free() || t.total > 110) t.stay -= dt; if (t.stay < 0) { if (!d.friend) memo(d.id).ignored = min(4, memo(d.id).ignored + 1); leave(); } t.look += dt; if (t.look > 11) { t.look = random() * 4; if (free()) notice(d, 2.4), t.turn = 0; } }
    else if (d.state === 'healed') { drift(d, dt); d.size = damp(d.size, .8, 1.2, dt); d.object.scale.setScalar(d.size); face(d, dt); if (t.state > 7) { d.friend = false; leave(); } }
    else if (d.state === 'leave') { const T = t.fast ? .9 : 3.4, k = sat(t.state / T); d.vel.multiplyScalar(exp(-3 * dt)); d.pos.addScaledVector(d.vel, dt); a.subVectors(t.to, d.pos); d.pos.addScaledVector(a, min(1, dt * .7)); if (inn) { const m = H.plan.rooms[H.roomAt(d.pos.x, d.pos.z)]; if (m) d.pos.y = min(d.pos.y, H.FLOOR + m.ceil - .34 * d.size); } face(d, dt); d.fade(min(d.faded, 1 - ease(k))); swirl = sin(PI * k); if (k >= 1) { gone(); return; } }
    edge(dt, d); turnBodies(dt, i, d); d.beat(dt); d.mark.copy(d.state === 'fight' ? d.object.position : d.pos); d.mark.y -= .37 * d.size;
    a.subVectors(d.mark, G.cam.position).normalize(); d.item.first = G.view.first < .5 ? .04 : a.dot(G.cam.getWorldDirection(c)) > .97 ? 0 : -.3;   // the act button is for what they look at; the head takes it only from straight ahead, or when there is nothing else
    unseen = d; if (d.state !== 'fight' && d.faded > .5 && sees(a.copy(G.cam.position), c.copy(d.pos))) unseen = null;
    const m = swirl * calm; mu.uK.value = m; mu.uEye.value = G.world.away > .5 ? 1 : min(1, EXPO / G.renderer.toneMappingExposure); motes.visible = m > .01; if (motes.visible) { mu.uT.value = G.time; motes.position.copy(d.pos); motes.scale.setScalar(d.size); }
  }

  // ================ when: the first after a minute or so, then every minute and a half to four, sooner when something stirred one up
  function choose() {
    const here = inn ? H.roomAt(G.me.pos.x, G.me.pos.z) : null, can = d => G.time >= d.retryAt, open = list.filter(d => can(d) && !d.healed), friends = list.filter(d => can(d) && d.healed && d !== last); if (stir && G.time < stir.until && !by[stir.id].healed && can(by[stir.id])) return stir.id;
    if (friends.length && (!open.length || !lastWasFriend && random() < (open.length < 3 ? .6 : .28))) return pick(friends).id; if (!open.length) return null; let sum = 0; const w = open.map(d => { const q = (d === last && open.length > 1 ? .02 : 1) * (here === HOME[d.id][0] ? 4 : 1) * (here ? 1 : OUTSIDE[d.id] ?? 1) * (memo(d.id).seen ? .6 : 1); sum += q; return q; }); let r = random() * sum; for (let i = 0; i < open.length; i++) if ((r -= w[i]) <= 0) return open[i].id; return open.at(-1).id;
  }
  G.on('awake', () => { if (!current) { timer = rand(60, 90); since = 0; soonest = 60; } });
  G.on('did', (id, ch) => { const key = String(id), full = `${key}=${ch}`, L = IDS.filter(q => !by[q].healed && (STIRS[q].includes(full) || STIRS[q].includes(key))); const M = L.filter(q => by[q] !== current); if (!M.length) return; const exact = M.filter(q => STIRS[q].includes(full)); stir = { id: pick(exact.length ? exact : M), until: G.time + 240, called: false }; });   // the newest deed counts, and waits for the next visit

  const D = G.demons = { list, by, get current() { return current; }, get next() { return timer; }, set next(v) { timer = v; }, quiet: false, spawn, dismiss: () => leave() };
  return G.addUpdate((dt, i) => {
    tick++; dusk(current); if (current) { run(dt, i); return; } if (rimOn) edge(dt, null); if (coming) { quietFor = 0; return; }
    if (G.mode === 'walk') { since += dt; timer -= dt; if (stir && !stir.called) { stir.called = true; timer = min(timer, max(rand(8, 25), soonest - since)); } }   // the clock runs while they talk and touch things; only the arrival waits for a quiet moment
    quietFor = free() ? quietFor + dt : 0; if (timer > 0 || quietFor < 3) return; timer = rand(90, 240); where(); const id = choose(); if (id) spawn(id, { auto: true }).then(d => { if (!d && !current && !coming) timer = rand(10, 20); });
  });
}
