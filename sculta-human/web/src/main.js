import * as THREE from 'three/webgpu';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { HDRLoader } from 'three/addons/loaders/HDRLoader.js';
import { chartUV, boxChart, cylChart, headChart, weld } from './geometry.js';
import { loadMaterials, gaze } from './materials.js';
import { createRig, skin, pose } from './rig.js';
import { buildHair } from './hair.js';
import { createPipeline, EFFECTS, VIEWS } from './pipeline.js';

const $ = id => document.getElementById(id), Q = window.HUMAN_OPTIONS || {};
const EYE = 1.68;
const FOG = { near: [0.030, 0.036, 0.046], far: [0.105, 0.088, 0.078], sun: [0.30, 0.22, 0.15] };
let done = 0; const total = 30;
const step = () => { $('bar').style.width = Math.min(100, ++done / total * 100) + '%'; };

async function start() {
  const renderer = new THREE.WebGPURenderer({ canvas: $('view'), antialias: false, forceWebGL: !!Q.webgl, powerPreference: 'high-performance' });
  await renderer.init();
  renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFShadowMap;
  $('backend').textContent = renderer.backend.isWebGPUBackend ? 'WebGPU' : 'WebGL 2';

  const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(30, 1, 0.08, 90);
  const gltf = new GLTFLoader(), glb = async n => { const g = await gltf.loadAsync('assets/' + n); step(); return g.scene; };
  const [M, hdr, figureGLB, setGLB, table] = await Promise.all([
    loadMaterials('assets/', renderer, step), new HDRLoader().loadAsync('assets/studio.hdr').then(t => (step(), t)),
    glb('figure.glb'), glb('set.glb'), fetch('assets/head_uv.json').then(r => r.json())
  ]);

  // image-based lighting: the HDRI is importance-prefiltered (PMREM) and lights every material
  hdr.mapping = THREE.EquirectangularReflectionMapping;
  scene.environment = hdr; scene.environmentIntensity = 0.42; scene.environmentRotation.set(0, 2.2, 0);
  scene.background = new THREE.Color().setRGB(...FOG.far);

  const key = new THREE.DirectionalLight(0xffe2c0, 3.4);
  key.position.set(-3.6, 5.2, 4.4); key.target.position.set(0.2, 0.9, 0); key.castShadow = true;
  key.shadow.mapSize.set(2048, 2048); Object.assign(key.shadow.camera, { left: -3.4, right: 3.4, top: 3.0, bottom: -3.0, near: 0.5, far: 18 });
  key.shadow.bias = -0.0004; key.shadow.normalBias = 0.012; key.shadow.radius = 3;
  const rim = new THREE.SpotLight(0x9fc4ff, 30, 14, 0.6, 0.7, 2);
  rim.position.set(1.6, 5.4, -3.0); rim.target.position.set(0, 1.2, 0);
  rim.castShadow = true; rim.shadow.mapSize.set(1024, 1024); rim.shadow.bias = -0.0006; rim.shadow.normalBias = 0.01; rim.shadow.camera.near = 1;
  scene.add(key, key.target, rim, rim.target);
  for (const [x, z] of [[2.55, -2.75], [-3.15, -5.85]]) { const p = new THREE.PointLight(0xffa055, 7, 9, 2); p.position.set(x, 1.7, z); scene.add(p); }

  // --- the set ---------------------------------------------------------------
  const rings = [];
  setGLB.updateMatrixWorld(true);
  const list = []; setGLB.traverse(o => o.isMesh && list.push(o));
  const SCALE = { concrete: 0.55, marble: 1, brass: 1.4, chrome: 1.2, steel: 1.6, light: 1 }, cache = new Map();
  for (const o of list) {
    const name = o.material.name, id = o.geometry.uuid;
    if (!cache.has(id)) cache.set(id, name === 'terracotta' ? chartUV(o.geometry, () => cylChart('v', () => [-0, 0], 3, 4)) : chartUV(o.geometry, boxChart(SCALE[name] ?? 1)));
    const m = o.isInstancedMesh ? new THREE.InstancedMesh(cache.get(id), M[name], o.count) : new THREE.Mesh(cache.get(id), M[name]);
    if (o.isInstancedMesh) m.instanceMatrix.copy(o.instanceMatrix);
    o.matrixWorld.decompose(m.position, m.quaternion, m.scale);
    m.castShadow = name !== 'light'; m.receiveShadow = true; m.name = o.name || o.parent.name; m.frustumCulled = !o.isInstancedMesh;
    const ring = /ring_[abc]/.exec(m.name + ' ' + o.parent.name); if (ring) rings[ring[0].charCodeAt(5) - 97] = m;
    scene.add(m);
  }
  const fg = new THREE.PlaneGeometry(90, 90).rotateX(-Math.PI / 2), fuv = fg.attributes.uv;
  for (let i = 0; i < fuv.count; i++) fuv.setXY(i, fuv.getX(i) * 90 * 0.42, fuv.getY(i) * 90 * 0.42);
  const floor = new THREE.Mesh(fg, M.floor); floor.receiveShadow = true; scene.add(floor);

  // --- the figure --------------------------------------------------------------
  const figure = new THREE.Group(), rig = createRig(); figure.add(rig.bones.hips); scene.add(figure);
  figureGLB.updateMatrixWorld(true);
  const parts = {};
  figureGLB.traverse(o => { if (o.isMesh) parts[o.material.name] = o.geometry.clone().applyMatrix4(o.matrixWorld); });
  const armAxis = s => y => [s * (0.171 + 0.309 * Math.max(0, 1.44 - y)), -0.012 + 0.05 * Math.max(0, 1.12 - y)];
  const legAxis = s => y => [s * (0.093 + 0.016 * (0.9 - y)), -0.018];
  const CHART = {
    skin: headChart(table, EYE),
    knit: (x, y) => { const a = Math.abs(x), s = Math.sign(x); return a > (y > 1.3 ? 0.158 + 0.05 * (1.45 - y) / 0.15 : 0.182) ? cylChart('a' + s, armAxis(s), 4, 10) : cylChart('t', () => [0, -0.012], 11, 10); },
    knit_rib: () => cylChart('c', () => [0, -0.0165], 16, 3),
    twill: x => cylChart('l' + Math.sign(x), legAxis(Math.sign(x) || 1), 3, 6),
    leather: boxChart(6), rubber: boxChart(8), lace: boxChart(40), skin_hand: boxChart(16), skin_ear: boxChart(18)
  };
  const KIND = { skin: 'head', knit: 'sweater', knit_rib: 'collar', twill: 'trousers', leather: 'feet', rubber: 'feet', lace: 'feet', skin_hand: 'hands' };
  const headBone = rig.bones.head, headInv = headBone.matrixWorld.clone().invert();
  const add = (geo, mat, kind) => {
    let m;
    if (kind) { m = new THREE.SkinnedMesh(skin(geo, kind), mat); m.bind(rig.skeleton, new THREE.Matrix4()); figure.add(m); }
    else { m = new THREE.Mesh(geo.applyMatrix4(headInv), mat); headBone.add(m); }
    m.castShadow = m.receiveShadow = true; m.frustumCulled = false; return m;
  };
  for (const [name, geo] of Object.entries(parts)) {
    if (name === 'eye') {
      const w = weld(geo), g = new THREE.BufferGeometry(), n = w.pos.length / 3, e = new Float32Array(n * 3);
      for (let i = 0; i < n; i++) { const s = Math.sign(w.pos[i * 3]); e[i * 3] = w.pos[i * 3] - s * 0.0315; e[i * 3 + 1] = w.pos[i * 3 + 1] - EYE; e[i * 3 + 2] = w.pos[i * 3 + 2] - 0.0675; }
      g.setAttribute('position', new THREE.Float32BufferAttribute(w.pos, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(w.nor, 3));
      g.setAttribute('eyeP', new THREE.BufferAttribute(e, 3)); g.setAttribute('uv', new THREE.BufferAttribute(new Float32Array(n * 2), 2)); g.setIndex([...w.tri]);
      add(g, M.eye); continue;
    }
    const g = chartUV(geo, CHART[name]);
    if (name === 'skin_hand') nails(g);
    add(g, M[name], KIND[name]);
  }
  const { hair, fine } = buildHair(weldGeometry(parts.skin), EYE, Q.hair ?? 1);
  add(hair, M.hair); add(fine, M.fine).castShadow = false; step();

  // --- camera --------------------------------------------------------------------
  const controls = new OrbitControls(camera, renderer.domElement);
  Object.assign(controls, { enableDamping: true, dampingFactor: 0.07, minDistance: 0.35, maxDistance: 7, maxPolarAngle: 1.62, enablePan: false });
  const SHOTS = {
    full: { at: [0.10, 0.98, 0], from: [1.05, 1.32, 5.1], fov: 26, bokeh: 1.0, range: 2.6, sharp: 0.45 },
    portrait: { at: [0.012, 1.655, 0.03], from: [0.34, 1.70, 1.42], fov: 20, bokeh: 1.8, range: 0.6, sharp: 0.13 },
    fabric: { at: [0.02, 1.16, 0.02], from: [-0.85, 1.28, 1.55], fov: 24, bokeh: 1.8, range: 0.8, sharp: 0.20 },
    boots: { at: [0.02, 0.12, 0.08], from: [0.92, 0.34, 1.35], fov: 26, bokeh: 1.6, range: 0.8, sharp: 0.24 }
  };
  let shot = 'full', walking = false, moving = 0; const from = new THREE.Vector3(), to = new THREE.Vector3(), last = new THREE.Vector3();
  const pipe = createPipeline(renderer, scene, camera, key, FOG);
  function setShot(n, cut) {
    shot = n; const s = SHOTS[n], o = figure.position;
    last.copy(o); to.set(...s.from).add(o);
    if (innerWidth < innerHeight && n !== 'boots') to.sub(V.set(...s.at).add(o)).multiplyScalar(n === 'full' ? 1.25 : 1.3).add(V);
    if (n === 'full' && innerWidth < innerHeight) to.y = 1.4;
    camera.fov = s.fov; camera.updateProjectionMatrix(); pipe.u.bokeh.value = s.bokeh; pipe.u.focalRange.value = s.range; pipe.u.sharp.value = s.sharp;
    moving = cut ? 0 : 1; if (cut) { camera.position.copy(to); controls.target.set(...s.at).add(o); }
    document.querySelectorAll('[data-shot]').forEach(b => b.setAttribute('aria-pressed', b.dataset.shot === n));
  }
  const V = new THREE.Vector3(), H = new THREE.Vector3();
  controls.addEventListener('start', () => moving = 0);

  // --- controls ----------------------------------------------------------------------
  let quality = Q.quality || (matchMedia('(pointer:coarse)').matches ? 'low' : 'high'), view = 'final';
  const RATIO = { low: 0.8, medium: 1.0, high: 1.5 };
  const resize = () => { renderer.setPixelRatio(Q.ratio ?? Math.min(devicePixelRatio, RATIO[quality])); renderer.setSize(innerWidth, innerHeight, false); camera.aspect = innerWidth / innerHeight; camera.setViewOffset(innerWidth, innerHeight, innerWidth > 900 ? 130 : 0, innerHeight * 0.06, innerWidth, innerHeight); camera.updateProjectionMatrix(); };
  addEventListener('resize', resize);
  const setQuality = q => { quality = q; pipe.quality(q); resize(); $('quality').value = q; };
  $('effects').innerHTML = Object.entries(EFFECTS).map(([k, n]) => `<label><input type="checkbox" id="fx-${k}" data-fx="${k}" checked><span>${n}</span></label>`).join('');
  $('buffer').innerHTML = Object.entries(VIEWS).map(([k, n]) => `<option value="${k}">${n}</option>`).join('');
  const setFx = (k, v) => { pipe.on[k] = v; $('fx-' + k).checked = v; $('all').textContent = Object.values(pipe.on).every(Boolean) ? 'Turn all off' : 'Turn all on'; };
  $('effects').addEventListener('change', e => { setFx(e.target.dataset.fx, e.target.checked); pipe.build(view); });
  $('all').addEventListener('click', () => { const v = !Object.values(pipe.on).every(Boolean); for (const k in EFFECTS) setFx(k, v); pipe.build(view); });
  $('buffer').addEventListener('change', e => pipe.build(view = e.target.value));
  $('quality').addEventListener('change', e => setQuality(e.target.value));
  document.querySelectorAll('[data-shot]').forEach(b => b.addEventListener('click', () => setShot(b.dataset.shot)));
  const setWalk = v => { walking = v; $('walk').setAttribute('aria-pressed', v); $('walk').textContent = v ? 'Stop' : 'Walk'; };
  $('walk').addEventListener('click', () => setWalk(!walking));

  const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
  let t = 0, frames = 0, acc = 0, slow = 0;
  function tick(dt) {
    dt = Math.min(dt, 0.05); t += dt;
    if (!calm || walking) pose(rig, figure, calm ? 0 : t, dt, walking, camera.position, gaze.value); else if (t <= dt) pose(rig, figure, 0, 1, false, camera.position, gaze.value);
    if (!calm) { rings[0]?.rotation.set(0.35, t * 0.9, 0); rings[1]?.rotation.set(t * 1.5, 0.4, 0.5); rings[2]?.rotation.set(0.8, 0, t * 0.3 + 0.4); if (rings[2]) rings[2].rotation.y = -t * 2.3; }
    // follow the figure without taking the camera away from the user
    V.copy(figure.position).sub(last); last.copy(figure.position); camera.position.add(V); controls.target.add(V); to.add(V);
    if (moving) { const k = 1 - Math.exp(-dt * 3.4); camera.position.lerp(to, k); controls.target.lerp(H.set(...SHOTS[shot].at).add(figure.position), k); if (camera.position.distanceTo(to) < 0.004) moving = 0; }
    key.position.set(-3.6, 5.2, 4.4).add(figure.position); key.target.position.set(0.2, 0.9, 0).add(figure.position);
    controls.update();
    // focus on the near eye in the portrait, otherwise on the orbit target
    pipe.u.focus.value += (camera.position.distanceTo(controls.target) - (shot === 'portrait' ? 0.07 : 0.08) - pipe.u.focus.value) * (1 - Math.exp(-dt * 8));
    pipe.u.shutter.value = Math.min(1, 0.5 / 60 / Math.max(dt, 1 / 240));       // 180 degree shutter at 60 Hz
    pipe.render();
  }
  setQuality(quality); setShot(Q.shot || 'full', true); for (const k of Q.off || []) setFx(k, false); pipe.build(); step();
  pipe.u.focus.value = camera.position.distanceTo(controls.target);

  window.HUMAN = { tick, setShot, setWalk, setFx, setView: v => pipe.build(view = v), rebuild: () => pipe.build(view), camera, controls, scene, renderer, pipe, figure, rig, M };
  tick(1 / 60);
  document.body.classList.add('ready');
  if (Q.manual) return;
  let prev = performance.now();
  renderer.setAnimationLoop(now => {
    const dt = (now - prev) / 1000; prev = now; tick(dt);
    frames++; acc += dt;
    if (acc > 1) {
      const fps = Math.round(frames / acc); $('fps').textContent = fps + ' fps'; frames = acc = 0;
      // step quality down if the machine cannot keep up
      if (!document.hidden && t > 6 && fps < 24) { if (++slow >= 3 && quality !== 'low') { setQuality(quality === 'high' ? 'medium' : 'low'); slow = 0; } } else slow = 0;
    }
  });
}

function weldGeometry(geo) {
  const w = weld(geo), g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(w.pos, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(w.nor, 3)); g.setIndex([...w.tri]);
  return g;
}

// Mark nail beds and knuckles. Points are in the hand's local frame from figure.sculta;
// the transform repeats the script's rot(-9, -14, 0) and move(0.344, -0.030, 0.885).
function nails(g) {
  const TIPS = [[[-.015, -.031, -.152], [-.024, -.0305, -.164], .0084], [[-.019, -.009, -.160], [-.029, -.009, -.170], .0087], [[-.023, .011, -.151], [-.033, .011, -.158], .0082], [[-.020, .032, -.129], [-.028, .0315, -.134], .0071], [[-.020, -.050, -.086], [-.022, -.049, -.100], .0096]];
  const KNUCKLES = [[0.004, -.029, -.078], [0.004, -.009, -.080], [0.004, .0105, -.078], [0.004, .029, -.072], [0.006, -.0315, -.112], [0.006, -.0095, -.117], [0.004, .0115, -.113], [0.003, .0325, -.100]];
  const e = new THREE.Euler(-9 * Math.PI / 180, -14 * Math.PI / 180, 0, 'ZYX'), p = g.attributes.position, c = p.count, V = THREE.Vector3;
  const world = v => v.applyEuler(e).add(new V(.344, -.030, .885));
  const beds = TIPS.map(([a, b, r]) => {
    const d = new V(...b).sub(new V(...a)).normalize(), back = new V(-d.z, 0, d.x).multiplyScalar(d.z < 0 ? 1 : -1).normalize();
    return { c: world(new V(...b).addScaledVector(d, .0015).addScaledVector(back, r * .85)), d: d.clone().applyEuler(e), s: d.clone().cross(back).applyEuler(e), r };
  });
  const kn = KNUCKLES.map(k => world(new V(...k).add(new V(.006, 0, 0)))), nail = new Float32Array(c), red = new Float32Array(c), q = new V();
  for (let i = 0; i < c; i++) {
    q.set(Math.abs(p.getX(i)), -p.getZ(i), p.getY(i));                       // back to the script's axes
    for (const b of beds) { const o = q.clone().sub(b.c), m = Math.hypot(o.dot(b.d) / .0072, o.dot(b.s) / (b.r * .72), o.length() / .0105); nail[i] = Math.max(nail[i], THREE.MathUtils.smoothstep(1.15 - m, 0, .3)); red[i] = Math.max(red[i], .5 * Math.exp(-((o.length() / .012) ** 2))); }
    for (const k of kn) red[i] = Math.max(red[i], Math.exp(-(q.distanceToSquared(k) / .011 ** 2)));
  }
  g.setAttribute('nail', new THREE.BufferAttribute(nail, 1)); g.setAttribute('red', new THREE.BufferAttribute(red, 1));
}

start().catch(e => { console.error(e); $('error').textContent = 'This page needs WebGPU or WebGL 2 with float render targets. ' + (e?.message || e); document.body.classList.add('failed'); });
