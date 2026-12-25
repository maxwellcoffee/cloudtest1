// Daylight inside the house. house/bake.py worked out the light of the sky and every bounce of the sun; this file puts it on the rooms, on things that move and on the two people.
// Any material with a lightMap belongs to the house and takes this path (it survives material.clone()): its light comes from the lightmap, from a light per vertex (aLit), or from the
// room's panorama, by aLit.a: 0 texture, .5 vertex, 1 panorama (also what a geometry without aLit gets). Nothing from the sky outside leaks in.
import * as THREE from 'three';
import { SUN } from '../world.js';
const { min, max, abs, sqrt, exp, round, floor, hypot } = Math, C = THREE.ShaderChunk, clamp = (x, a, b) => min(b, max(a, x)), smooth = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
export const EYE = { indoors: 3.4, secs: .9, faces: 1.55, sun: [1.15, 1.45, 1.75] };   // how far the eye opens indoors, how fast it gets used to it, how it sees the sun then (whiter), and a little fill light on the two people
const tint = { x: 1, y: 1, z: 1 };                // one shared value for every material: ShaderLib keeps plain objects by reference
THREE.ShaderLib.physical.uniforms.uHouse = { value: tint };
C.uv_pars_vertex += '\n#ifdef USE_LIGHTMAP\nattribute vec4 aLit;varying vec4 vLit;\n#endif'; C.uv_vertex += '\n#ifdef USE_LIGHTMAP\nvLit=aLit;\n#endif';
C.lightmap_pars_fragment = '#ifdef USE_LIGHTMAP\nuniform sampler2D lightMap;uniform float lightMapIntensity;uniform vec3 uHouse;varying vec4 vLit;\n#endif';
C.lights_fragment_maps = C.lights_fragment_maps.replace(/#ifdef USE_LIGHTMAP[\s\S]*?#endif/, '').replace('#if defined( RE_IndirectDiffuse )', `vec3 hSpec=vec3(1.);
#ifdef USE_LIGHTMAP
{ const vec3 Y=vec3(.2126,.7152,.0722);vec3 hl=vLit.a<.25?texture2D(lightMap,vLightMapUv).rgb:vLit.rgb;hl*=hl*lightMapIntensity;float occ=1.;
#if defined( USE_ENVMAP ) && defined( ENVMAP_TYPE_CUBE_UV )
  vec3 pr=getIBLIrradiance(geometryNormal)*RECIPROCAL_PI;float py=max(dot(pr,Y),1e-4);
  if(vLit.a>.75)hl=pr;else{
#if defined( USE_NORMALMAP_TANGENTSPACE ) || defined( USE_BUMPMAP )
    hl*=clamp(1.+.5*(py/max(dot(getIBLIrradiance(nonPerturbedNormal),Y)*RECIPROCAL_PI,1e-4)-1.),.75,1.25);
#endif
    occ=clamp(dot(hl,Y)/py,0.,1.5);}
#endif
  irradiance+=hl*PI*uHouse;hSpec=uHouse*mix(min(1.,.35+occ),occ,smoothstep(.12,.6,material.roughness)); }
#endif
#if defined( RE_IndirectDiffuse )`).replace('#if defined( USE_ENVMAP ) && defined( STANDARD )', '#if defined( USE_ENVMAP ) && defined( STANDARD ) && !defined( USE_LIGHTMAP )').replaceAll(/radiance \+= getIBLRadiance\(([^;]*);/gi, (m, a) => m.replace(';', ' * hSpec;')).replace(/material\.anisotropy \);/, 'material.anisotropy ) * hSpec;');

const AT = { shell: 'living', living_n: 'living', living_s: 'living' }, OUTER = /^(stucco|gravel|concrete|block|roof|sand)/, SHELL = { plank: 'movement', beam: 'movement', ceiling: 'movement', board: 'movement', wall_low: 'movement' };
const inflate = async r => new Response(r.body.pipeThrough(new DecompressionStream('deflate'))).arrayBuffer(), get = async f => { const r = await fetch('./house/light/' + f); if (!r.ok) throw new Error(f + ' ' + r.status); return r; };
const pixels = async (f, w, h) => { const b = await createImageBitmap(await (await get(f)).blob(), { colorSpaceConversion: 'none', premultiplyAlpha: 'none' }), c = new OffscreenCanvas(b.width, b.height).getContext('2d', { willReadFrequently: true }); c.drawImage(b, 0, 0); return c.getImageData(0, 0, b.width, b.height); };

export async function createLight(G, plan, group) {
  const R = G.renderer, V = (x, y, z) => new THREE.Vector3(x, y, z), rooms = Object.entries(plan.rooms), stat = { baked: 0, grid: 0, odd: [], off: [], sunless: 0, relit: 0 }; let index = null, grid = null, pano = null;
  if (!G.noLight || typeof G.noLight === 'function') try { index = await (await get('index.json')).json(); if (index.v !== 2) throw new Error('other version'); [grid, pano] = await Promise.all([get('grid.bin').then(inflate).then(b => new Uint8Array(b)), pixels('panos.webp').catch(() => null)]); } catch (e) { index = null; if (!/404/.test(e.message)) console.warn('light', e.message); }
  const plain = new THREE.DataTexture(new Uint8Array([90, 90, 90, 255]), 1, 1); plain.channel = 1; plain.needsUpdate = true;   // stands in for a lightmap where there is only vertex light

  // ---- light in the air: six directions at each point of a coarse grid, per room (house metres)
  const IN = (r, x, z, e) => x > r.x0 - e && x < r.x1 + e && z > r.z0 - e && z < r.z1 + e, roomOf = (x, z) => { for (const [id, r] of rooms) if (IN(r, x, z, 0)) return id; for (const [id, r] of rooms) if (IN(r, x, z, .16)) return id; return null; };
  const W8 = new Float32Array(8), I8 = new Int32Array(8);
  function air(id, x, y, z, nx, ny, nz, out) {   // light / pi arriving on a surface that faces n; n = 0 gives the mean from all sides
    const g = index?.rooms[id]; if (!g) { out[0] = .16; out[1] = .15; out[2] = .135; return out; } const [a, b, c] = g.n, p = [(x - g.o[0]) / g.s[0], (y - g.o[1]) / g.s[1], (z - g.o[2]) / g.s[2]], i = [], f = []; for (let k = 0; k < 3; k++) { const q = clamp(p[k], 0, g.n[k] - 1.001), j = floor(q); i.push(j); f.push(q - j); }
    for (let k = 0; k < 8; k++) { const dx = k & 1, dy = k >> 1 & 1, dz = k >> 2 & 1; W8[k] = (dx ? f[0] : 1 - f[0]) * (dy ? f[1] : 1 - f[1]) * (dz ? f[2] : 1 - f[2]); I8[k] = g.at + (((i[0] + dx) * b + i[1] + dy) * c + i[2] + dz) * 18; }
    const flat = !nx && !ny && !nz, wx = flat ? 1 / 6 : nx * nx, wy = flat ? 1 / 6 : ny * ny, wz = flat ? 1 / 6 : nz * nz; out[0] = out[1] = out[2] = 0;
    for (let d = 0; d < 6; d++) { const w = flat ? 1 / 6 : d === 0 ? (nx > 0 ? wx : 0) : d === 1 ? (nx < 0 ? wx : 0) : d === 2 ? (ny > 0 ? wy : 0) : d === 3 ? (ny < 0 ? wy : 0) : d === 4 ? (nz > 0 ? wz : 0) : (nz < 0 ? wz : 0); if (!w) continue; for (let k = 0; k < 8; k++) { const o = I8[k] + d * 3, q = W8[k] * w * g.R / 65025; out[0] += grid[o] ** 2 * q; out[1] += grid[o + 1] ** 2 * q; out[2] += grid[o + 2] ** 2 * q; } }
    return out;
  }
  const _v = V(), _n = V(), _m = new THREE.Matrix4(), _q = new THREE.Matrix3(), rgb = [0, 0, 0], HX = group.position.x, HY = group.position.y, HZ = group.position.z;
  function fromAir(mesh, RG, home, a) {   // light per vertex from the grid, where the mesh is now
    const g = mesh.geometry, p = g.attributes.position, n = g.attributes.normal, N = p.count; a ??= new Uint8Array(N * 4); mesh.updateWorldMatrix(true, false); _m.copy(mesh.matrixWorld); _q.getNormalMatrix(_m); const one = mesh.isInstancedMesh || mesh.isSkinnedMesh || N > 40000; let id = null, lx = 1e9, lz = 1e9;
    for (let i = 0; i < N; i++) { if (one && i) { a[i * 4] = a[0]; a[i * 4 + 1] = a[1]; a[i * 4 + 2] = a[2]; a[i * 4 + 3] = 128; continue; } _v.fromBufferAttribute(p, i).applyMatrix4(_m); if (n && !one) _n.fromBufferAttribute(n, i).applyMatrix3(_q).normalize(); else _n.set(0, 0, 0); const x = _v.x - HX, y = _v.y - HY, z = _v.z - HZ; if (abs(x - lx) + abs(z - lz) > .05) { id = roomOf(x, z) ?? (z < 5.7 && x < 6.7 ? home : null); lx = x; lz = z; }
      if (id) air(id, x, y, z, _n.x, _n.y, _n.z, rgb); else { const u = .5 + .5 * _n.y; rgb[0] = .34 + .1 * u; rgb[1] = .27 + .16 * u; rgb[2] = .2 + .28 * u; } const o = i * 4; for (let k = 0; k < 3; k++) a[o + k] = 255 * sqrt(clamp(rgb[k] / RG, 0, 1)); a[o + 3] = 128; }
    return a;
  }

  // ---- panoramas: what a room looks like from its middle, for reflections and for the people
  const pm = new THREE.PMREMGenerator(R), quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2)), qc = new THREE.Camera(), VS = 'varying vec2 u;void main(){u=uv;gl_Position=vec4(position.xy,0.,1.);}'; quad.frustumCulled = false; const flat = (fs, uniforms) => new THREE.ShaderMaterial({ depthTest: false, depthWrite: false, toneMapped: false, blending: THREE.NoBlending, uniforms, vertexShader: VS, fragmentShader: 'varying vec2 u;' + fs });
  const draw = (m, to) => { const rt = R.getRenderTarget(), sh = R.shadowMap.autoUpdate; R.shadowMap.autoUpdate = false; quad.material = m; R.setRenderTarget(to); R.render(quad, qc); R.setRenderTarget(rt); R.shadowMap.autoUpdate = sh; };
  const sky = G.scene.environment, SW = sky.image.width, SH = sky.image.height, HF = { type: THREE.HalfFloatType, format: THREE.RGBAFormat, colorSpace: THREE.LinearSRGBColorSpace, generateMipmaps: false, depthBuffer: false }, CUBE = SH / 4, maps = {}, up = flat('uniform sampler2D t;void main(){gl_FragColor=vec4(texture2D(t,u).rgb,1.);}', { t: { value: null } });
  function env(id) {
    if (maps[id] !== undefined || !index) return maps[id] ?? null; const P = pano && index.panos[id]; if (!P) return maps[id] = null; const [w, h] = index.pano, d = new Uint16Array(w * h * 4), t = new Uint16Array(256).map((_, i) => THREE.DataUtils.toHalfFloat((i / 255) ** 3 * P.R)), o0 = P.row * w * h * 4; for (let i = 0; i < w * h * 4; i++) d[i] = i % 4 === 3 ? 15360 : t[pano.data[o0 + i]];
    const s = new THREE.DataTexture(d, w, h, THREE.RGBAFormat, THREE.HalfFloatType); s.minFilter = s.magFilter = THREE.LinearFilter; s.wrapS = THREE.RepeatWrapping; s.needsUpdate = true; const big = new THREE.WebGLRenderTarget(CUBE * 4, CUBE * 2, HF); up.uniforms.t.value = s; draw(up, big); big.texture.mapping = THREE.EquirectangularReflectionMapping; const r = pm.fromEquirectangular(big.texture); big.dispose(); s.dispose(); return maps[id] = r.texture;
  }

  // ---- a part of the house gets its light: called with the fresh glb before the room's own script runs
  const files = {}, live = [], done = new WeakSet(); const ask = id => { const P = index?.parts[id]; if (P) files[id] ??= Promise.all([get(id + '.bin').then(inflate), P.tex ? get(id + '.webp').then(r => r.blob()).then(b => createImageBitmap(b, { colorSpaceConversion: 'none', premultiplyAlpha: 'none' })) : null]).catch(e => (console.warn('light', id, e.message), null)); };
  const grow = (a, src) => { const n = a.count, k = a.itemSize, A = new a.array.constructor((n + src.length) * k), S = a.isInterleavedBufferAttribute ? a.data.array : a.array, st = a.isInterleavedBufferAttribute ? a.data.stride : k, of = a.isInterleavedBufferAttribute ? a.offset : 0; for (let i = 0; i < n + src.length; i++) { const s = i < n ? i : src[i - n]; for (let c = 0; c < k; c++) A[i * k + c] = S[s * st + of + c]; } return new THREE.BufferAttribute(A, k, a.normalized); };
  function own(m, id, tex, RG) { if (!m.isMeshStandardMaterial || (m.lightMap && m.userData.house)) return; m.lightMap = tex; m.lightMapIntensity = RG; m.userData.house = id; const e = id === 'shell' && OUTER.test(m.name) ? null : env(id === 'shell' ? SHELL[m.name] ?? 'living' : AT[id] ?? id); if (e) { m.envMap = e; m.envMapIntensity = 1; } m.needsUpdate = true; }
  async function dress(id, gltf) {
    if (!index) return; ask(id); const P = index.parts[id], f = await files[id], { associations, json } = gltf.parser, RG = P?.R ?? 1; let tex = plain; if (f?.[1]) { tex = new THREE.Texture(f[1]); tex.channel = 1; tex.flipY = false; tex.generateMipmaps = false; tex.minFilter = tex.magFilter = THREE.LinearFilter; tex.colorSpace = THREE.NoColorSpace; tex.needsUpdate = true; } files[id] = null;
    const L = []; gltf.scene.traverse(o => o.isMesh && L.push(o)); gltf.scene.updateMatrixWorld(true); const parent = {}; json.nodes.forEach((n, i) => n.children?.forEach(c => parent[c] = i));
    for (const o of L) { const a = associations.get(o), ni = a?.nodes ?? associations.get(o.parent)?.nodes, name = json.nodes[ni]?.name ?? json.nodes[parent[ni]]?.name ?? ni, e = P?.meshes[`${name}#${a?.primitives ?? 0}`], g = o.geometry, p = g.attributes.position; let ok = f && e && e.n === p.count && e.t === (g.index?.count ?? p.count);
      if (ok) { let s = 0, k = 0; for (let i = 0; i < e.n; i += max(1, e.n >> 6), k++) s += (p.getX(i) + 2 * p.getY(i) + 3 * p.getZ(i)) * (k % 7 + 1); ok = abs(s - e.c) < .02 + abs(e.c) * 1e-4; } own(o.material, id, tex, RG);
      if (!ok) { if (e) stat.odd.push(id + ':' + name); done.add(o); live.push({ id, o, RG, base: null, at: null }); stat.grid++; continue; }   // re-exported since the bake, or hidden then: light from the air, once it stands in its place
      const l = new Uint8Array(f[0], e.l, e.n * 3), n = e.n; let N = n, src = null; if (e.lm) { const [ns, os, np, oi, ov, ou] = e.lm; src = new Uint32Array(f[0], os, ns); N += ns; if (ns) for (const k in g.attributes) g.setAttribute(k, grow(g.attributes[k], src)); const I = new Uint32Array(f[0], oi, np), v = new Uint32Array(f[0], ov, np), was = g.index, J = new (N > 65535 ? Uint32Array : Uint16Array)(e.t); for (let i = 0; i < e.t; i++) J[i] = was ? was.getX(i) : i; for (let i = 0; i < np; i++) J[I[i]] = v[i]; g.setIndex(new THREE.BufferAttribute(J, 1)); g.setAttribute('uv1', new THREE.BufferAttribute(new Uint16Array(f[0].slice(ou, ou + N * 4)), 2, true)); }
      const A = new Uint8Array(N * 4), u = g.attributes.uv1?.array; for (let i = 0; i < N; i++) { const s = i < n ? i : src[i - n]; A[i * 4] = l[s]; A[i * 4 + 1] = l[s + n]; A[i * 4 + 2] = l[s + 2 * n]; A[i * 4 + 3] = e.lm && u[i * 2] < 65535 ? 0 : 128; } g.setAttribute('aLit', new THREE.BufferAttribute(A, 4, true)); done.add(o); stat.baked++;
      if (!e.sun && o.castShadow !== false) { o.name.includes('noshadow') || (o.userData.sunless = true); stat.sunless++; }
      if (json.nodes[ni]?.extras?.ix || json.nodes[parent[ni]]?.extras?.ix || o.parent !== gltf.scene) live.push({ id, o, RG, base: A.slice(), at: e.m, rest: e.m }); }
  }
  // whatever the room's script made itself, or put somewhere else
  function sweep(id, root) { if (!index) return; const RG = index.parts[id]?.R ?? 1; root.traverse(o => { if (!o.isMesh || done.has(o) || o.isReflector || o.name.includes('mirror')) return; for (const m of [o.material].flat()) own(m, id, plain, RG); if (![o.material].flat().some(m => m.lightMap)) return; done.add(o); if (o.geometry.attributes.aLit) return; live.push({ id, o, RG, base: null, at: null }); stat.grid++; }); root.traverse(o => { if (o.userData.sunless) o.castShadow = false; }); }

  // ---- things that are carried, opened or swung take the light of where they are
  const far = (a, m) => { let d = 0; for (const i of [0, 1, 2, 4, 5, 6, 8, 9, 10]) d = max(d, abs(a[i] - m[i]) * .35); return max(d, abs(a[12] - m[12] + HX), abs(a[13] - m[13] + HY), abs(a[14] - m[14] + HZ)); }, here = e => { const a = Array.from(e); a[12] -= HX; a[13] -= HY; a[14] -= HZ; return a; };
  let turn = 0; const jobs = new Set();
  function relight(j, now) { const g = j.o.geometry, at = g.attributes.aLit, N = g.attributes.position.count; const back = j.base && far(j.rest, j.o.matrixWorld.elements) < .06, to = back ? j.base : fromAir(j.o, j.RG, AT[j.id] ?? j.id); j.at = back ? j.rest : here(j.o.matrixWorld.elements); if (!back && j.o.userData.sunless && j.base) { j.o.castShadow = true; }
    if (!at || at.count !== N || now) { g.setAttribute('aLit', new THREE.BufferAttribute(to.slice(), 4, true)); return; } for (let i = 3; i < at.array.length; i += 4) if (at.array[i] !== to[i]) { if (to[i] === 0) { const s = i - 3; at.array[s] = to[s]; at.array[s + 1] = to[s + 1]; at.array[s + 2] = to[s + 2]; } at.array[i] = to[i]; } j.from = at.array.slice(); j.to = to; j.t = 0; jobs.add(j); stat.relit++; }
  function things(dt) { if (G.mode === 'fight') return;
    for (let n = 0, k = 0; n < live.length && k < 24; n++) { const j = live[turn = (turn + 1) % live.length], o = j.o; let q = o, seen = true; for (; q; q = q.parent) if (!q.visible) { seen = false; break; } if (!seen || jobs.has(j)) continue; k++; if (!j.at) { relight(j, true); break; } if (far(j.at, o.matrixWorld.elements) > .16) { relight(j); break; } }
    for (const j of jobs) { j.t = min(1, j.t + dt / .4); const a = j.o.geometry.attributes.aLit, s = a.array, f = j.from, t = j.to; for (let i = 0; i < s.length; i++) s[i] = f[i] + (t[i] - f[i]) * j.t; a.needsUpdate = true; if (j.t >= 1) { jobs.delete(j); j.from = j.to = null; } }
  }

  // ---- the two of them: each has an own reflection atlas, mixed from the rooms they stand between and the sky outside, as bright as the spot they stand on
  const mixer = flat('uniform sampler2D a,b;uniform vec3 ga,gb;void main(){gl_FragColor=vec4(texture2D(a,u).rgb*ga+texture2D(b,u).rgb*gb,1.);}', { a: { value: null }, b: { value: null }, ga: { value: V() }, gb: { value: V() } }), bodies = []; let known = null;
  function meet() { if (known === G.him || !G.him?.man?.traverse) return; known = G.him; for (const w of G.pair) { const t = new THREE.WebGLRenderTarget(SW, SH, { ...HF, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter }); t.texture.mapping = THREE.CubeUVReflectionMapping; t.texture.name = 'PMREM.' + w.id; const b = { w, t, key: '', g: V(1, 1, 1) }; const take = o => { for (const m of [o.material].flat()) if (m?.envMap === sky) m.envMap = t.texture; }; w.man.traverse(take); w.cloths?.forEach?.(c => c.mesh && take(c.mesh)); w.env = t.texture; bodies.push(b); } }
  const EXIT = plan.walls.find(w => w.id === 'livE')?.a[0] ?? 6.6, ref = {};
  function people(dt) { for (const b of bodies) { const p = b.w.pos, x = p.x - HX, z = p.z - HZ; let A = null, B = null, k = 0;
      const depth = r => min(x - r.x0, r.x1 - x, z - r.z0, r.z1 - z); let best = [], id0 = G.world.away > .5 ? null : roomOf(x, z); if (id0) { best = rooms.map(([id, r]) => [id, smooth(-.7, .7, depth(r))]).filter(q => q[1] > .01).sort((a, b) => b[1] - a[1]).slice(0, 2); }
      const out = id0 ? id0 === 'living' && z > 1.0 && z < 2.3 ? smooth(EXIT - .9, EXIT + .5, x) : 0 : x > EXIT - .2 && z > .8 && z < 2.5 && G.world.away < .5 ? smooth(EXIT - .9, EXIT + .5, x) : 1; let ea = null, eb = sky; const u = mixer.uniforms, ga = u.ga.value, gb = u.gb.value, near = id0 ?? 'living';
      if (out >= .999) { ea = sky; ga.set(1, 1, 1); gb.set(0, 0, 0); } else { const bright = (id, w, g) => { const c = plan.rooms[id]; ref[id] ??= air(id, (c.x0 + c.x1) / 2, c.y + 1.35, (c.z0 + c.z1) / 2, 0, 0, 0, []); air(near, x, (plan.rooms[near].y ?? 0) + 1.3, z, 0, 0, 0, rgb); g.set(...rgb.map((v, i) => clamp(v / max(ref[id][i], 1e-3), 0.4, 2.2) * w * EYE.faces)).multiply(tint); }, [a, q] = best.length ? best : [[near, 1]]; ea = env(a[0]);
        if (out > .001) { bright(a[0], 1 - out, ga); gb.setScalar(out); } else if (q) { const s = a[1] + q[1]; eb = env(q[0]) ?? sky; bright(a[0], a[1] / s, ga); bright(q[0], q[1] / s, gb); } else { bright(a[0], 1, ga); gb.set(0, 0, 0); } if (!ea) { ea = sky; ga.multiplyScalar(.25); } }
      const mood = G.world.dusk > 0, key = ea.uuid + eb.uuid + [...ga.toArray(), ...gb.toArray()].map(v => round(v * 60)).join(); if (key === b.key && !(mood && out > 0)) continue; b.key = key; u.a.value = ea; u.b.value = eb; draw(mixer, b.t); } }

  // ---- the eye, the mood and the sun
  const DAY = G.world.day.sun.map(v => v * G.world.day.si), sc = G.world.sun.shadow.camera, sun = G.world.sun, S0 = { l: sc.left, r: sc.right, t: sc.top, b: sc.bottom, n: sc.near, f: sc.far, bias: sun.shadow.bias, nb: sun.shadow.normalBias }, sunDir = SUN, base = R.toneMappingExposure; let H0 = 'living', white = 0, eye = null, fit = null, framed = false;
  // indoors the shadow map covers the house and nothing else. Seen from the low sun the house is wide and flat, so the slats of the blinds, which lie flat too, get the fine direction.
  function frame(on) { if (on === framed) return; framed = on; if (!on) { Object.assign(sc, { left: S0.l, right: S0.r, top: S0.t, bottom: S0.b, near: S0.n, far: S0.f }); sun.shadow.bias = S0.bias; sun.shadow.normalBias = S0.nb; sc.updateProjectionMatrix(); G.world.sunFrame = null; return; }
    if (!fit) { const X = V().crossVectors(V(0, 1, 0), sunDir).normalize(), Y = V().crossVectors(sunDir, X), lo = [9e9, 9e9, 9e9], hi = [-9e9, -9e9, -9e9], add = (x, y, z) => { _v.set(HX + x, HY + y, HZ + z); [_v.dot(X), _v.dot(Y), _v.dot(sunDir)].forEach((v, i) => { lo[i] = min(lo[i], v); hi[i] = max(hi[i], v); }); }; for (const [, r] of rooms) for (const x of [r.x0 - .4, r.x1 + .4]) for (const z of [r.z0 - .4, r.z1 + .6]) for (const y of [r.y - .1, r.ceil + .1]) add(x, y, z); add(8.2, 0, 3.2); add(8.2, 2.6, 0); fit = { c: V().addScaledVector(X, (lo[0] + hi[0]) / 2).addScaledVector(Y, (lo[1] + hi[1]) / 2).addScaledVector(sunDir, hi[2]), w: (hi[0] - lo[0]) / 2, h: (hi[1] - lo[1]) / 2, d: hi[2] - lo[2] }; }
    Object.assign(sc, { left: -fit.w, right: fit.w, bottom: -fit.h, top: fit.h, near: 1, far: 62 + fit.d }); sun.shadow.bias = -.00016; sun.shadow.normalBias = .009; sc.updateProjectionMatrix(); G.world.sunFrame = s => { s.target.position.copy(fit.c); s.position.copy(fit.c).addScaledVector(sunDir, 60); }; }
  function update(dt) {
    if (!index) return; const c = G.cam.position, x = c.x - HX, z = c.z - HZ, inn = G.world.away < .5 && roomOf(x, z) !== null; meet(); things(dt); people(dt); frame(inn);
    const d = G.world.day; ['x', 'y', 'z'].forEach((k, i) => { tint[k] = 1 + (d.sun[i] * d.si / max(DAY[i], 1e-3) - 1) * .85; });
    if (inn) air(H0 = roomOf(x, z) ?? H0, x, c.y - HY, z, 0, 0, 0, rgb);   // a little wider in dim corners, a little less by a bright window
    const want = inn ? EYE.indoors * clamp((.15 / max(.02, .2126 * rgb[0] + .7152 * rgb[1] + .0722 * rgb[2])) ** .28, .74, 1.3) : G.world.away > .5 ? 1 : 1 + (EYE.indoors - 1) * .1 * (1 - smooth(0, 3, hypot(max(0, x - EXIT, -11 - x), max(0, z - 5.6, -7 - z)))); eye = eye === null ? want : want + (eye - want) * exp(-dt / EYE.secs); if (G.mode !== 'fight') R.toneMappingExposure = base * eye;
    const a = G.world.away > .5 ? 0 : clamp((eye - 1) / (EYE.indoors - 1), 0, 1), q = round(a * 40) / 40; if (q !== white) { white = q; G.world.eyeSun(EYE.sun.map(v => 1 + (v - 1) * q)); } }
  return { ready: !!index, ask, dress, sweep, update, env, air, stats: () => ({ ...stat, odd: stat.odd.slice(0, 12), panos: Object.keys(maps).length, eye }) };
}
