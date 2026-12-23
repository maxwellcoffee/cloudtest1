// A small skeleton fitted to the Sculta figure, analytic skin weights, and the animation.
import * as THREE from 'three/webgpu';

const S = (a, b, t) => { const k = Math.min(1, Math.max(0, (t - a) / (b - a))); return k * k * (3 - 2 * k); };

// name: [parent, x, y, z] in figure space (metres, Y up, facing +Z)
const JOINTS = {
  hips: [null, 0, 0.93, -0.01], spine: ['hips', 0, 1.06, -0.012], chest: ['spine', 0, 1.24, -0.015],
  neck: ['chest', 0, 1.50, -0.030], head: ['neck', 0, 1.59, -0.005],
  armL: ['chest', 0.171, 1.415, -0.015], elbowL: ['armL', 0.270, 1.145, -0.022], wristL: ['elbowL', 0.344, 0.90, 0.026],
  armR: ['chest', -0.171, 1.415, -0.015], elbowR: ['armR', -0.270, 1.145, -0.022], wristR: ['elbowR', -0.344, 0.90, 0.026],
  legL: ['hips', 0.092, 0.90, -0.012], kneeL: ['legL', 0.100, 0.495, -0.016], ankleL: ['kneeL', 0.107, 0.095, -0.030], toeL: ['ankleL', 0.107, 0.028, 0.105],
  legR: ['hips', -0.092, 0.90, -0.012], kneeR: ['legR', -0.100, 0.495, -0.016], ankleR: ['kneeR', -0.107, 0.095, -0.030], toeR: ['ankleR', -0.107, 0.028, 0.105],
};
const NAMES = Object.keys(JOINTS), ID = Object.fromEntries(NAMES.map((n, i) => [n, i]));

const torso = y => { const c = S(1.10, 1.26, y), n = S(1.485, 1.545, y); return { hips: 1 - S(0.96, 1.10, y), spine: S(0.96, 1.10, y) - c, chest: c - n, neck: n }; };
const WEIGHTS = {
  sweater(x, y) {
    const side = x < 0 ? 'R' : 'L', ax = Math.abs(x);
    // the armpit is at y = 1.30; below it the sleeve is a separate tube
    const arm = y > 1.30 ? S(0.125, 0.212, ax - 0.10 * Math.max(0, y - 1.40)) : (ax > 0.188 + 0.17 * Math.max(0, 1.2 - y) ? 1 : S(0.176, 0.188, ax) * S(1.2, 1.30, y));
    const w = torso(y), fore = 1 - S(1.085, 1.205, y);
    for (const k in w) w[k] *= 1 - arm;
    w['arm' + side] = arm * (1 - fore); w['elbow' + side] = arm * fore;
    return w;
  },
  trousers(x, y) {
    const l = S(-0.018, 0.018, x), t = 1 - S(0.72, 0.90, y), k = 1 - S(0.435, 0.555, y);
    return { hips: 1 - t, legL: l * t * (1 - k), legR: (1 - l) * t * (1 - k), kneeL: l * t * k, kneeR: (1 - l) * t * k };
  },
  feet(x, y, z) { const s = x < 0 ? 'R' : 'L', t = S(0.055, 0.115, z) * (1 - S(0.07, 0.10, y)); return { ['ankle' + s]: 1 - t, ['toe' + s]: t }; },
  hands: x => ({ [x < 0 ? 'wristR' : 'wristL']: 1 }),
  collar: () => ({ chest: 0.35, neck: 0.65 }),
  head(x, y) { const h = S(1.535, 1.61, y), n = S(1.49, 1.54, y) - h; return { chest: 1 - n - h, neck: n, head: h }; },
};

export function skin(geo, kind) {
  const p = geo.attributes.position, si = new Uint16Array(p.count * 4), sw = new Float32Array(p.count * 4), f = WEIGHTS[kind];
  for (let i = 0; i < p.count; i++) {
    const w = Object.entries(f(p.getX(i), p.getY(i), p.getZ(i))).filter(e => e[1] > 1e-4).sort((a, b) => b[1] - a[1]).slice(0, 4);
    const sum = w.reduce((s, e) => s + e[1], 0);
    w.forEach(([n, v], k) => { si[i * 4 + k] = ID[n]; sw[i * 4 + k] = v / sum; });
  }
  geo.setAttribute('skinIndex', new THREE.Uint16BufferAttribute(si, 4));
  geo.setAttribute('skinWeight', new THREE.Float32BufferAttribute(sw, 4));
  return geo;
}

export function createRig() {
  const bones = {};
  for (const [name, [parent, x, y, z]] of Object.entries(JOINTS)) {
    const b = bones[name] = new THREE.Bone(); b.name = name;
    if (parent) { const q = JOINTS[parent]; b.position.set(x - q[1], y - q[2], z - q[3]); bones[parent].add(b); }
    else b.position.set(x, y, z);
    b.userData.rest = b.position.clone();
  }
  bones.hips.updateMatrixWorld(true);
  return { bones, skeleton: new THREE.Skeleton(NAMES.map(n => bones[n])), blend: 0, phase: 0, look: new THREE.Vector2() };
}

export const PATH_RADIUS = 1.25, STRIDE = 1.36;   // metres per full cycle

export function pose(rig, figure, t, dt, walking, eyeTarget, gaze) {
  const b = rig.bones;
  rig.blend += ((walking ? 1 : 0) - rig.blend) * (1 - Math.exp(-dt * 3.2));
  if (rig.blend < 0.002 && !walking) rig.blend = 0;
  const w = rig.blend, i = 1 - w, speed = 1.28 * w;
  rig.phase += dt * speed / STRIDE * Math.PI * 2;
  const ph = rig.phase, br = Math.sin(t * 1.55), sway = Math.sin(t * 0.52), sway2 = Math.sin(t * 0.37 + 1);

  // root travels a circle that passes through the origin; distance is stride-locked to the feet
  const a = rig.phase / (Math.PI * 2) * STRIDE / PATH_RADIUS;
  figure.position.set(PATH_RADIUS * (1 - Math.cos(a)) * 1, 0, PATH_RADIUS * Math.sin(a) );
  figure.rotation.y = a;

  const leg = (s, off) => {
    const p = ph + off, L = s === 'L' ? 1 : -1;
    const thigh = -0.44 * Math.sin(p) - 0.10;
    const swing = Math.max(0, Math.cos(p - 0.35));
    const knee = 0.10 + 0.95 * Math.pow(swing, 1.8) + 0.10 * Math.max(0, Math.sin(p));
    b['leg' + s].rotation.set(w * thigh + i * (s === 'L' ? -0.045 : 0.012), i * L * 0.13, i * L * (0.045 + 0.004 * sway) + w * L * -0.02);
    b['knee' + s].rotation.set(w * knee + i * (s === 'L' ? 0.085 : 0.01), 0, 0);
    const foot = -(thigh + knee) * 0.80 + 0.16 * Math.sin(p);
    b['ankle' + s].rotation.set(w * foot + i * (s === 'L' ? -0.04 : -0.022), 0, -i * L * 0.045);
    b['toe' + s].rotation.x = -w * 0.42 * Math.max(0, Math.sin(p + 2.75)) ** 2;
  };
  leg('L', 0); leg('R', Math.PI);

  // lowest sole decides the pelvis height, so the planted foot stays on the floor
  b.hips.rotation.set(0.03 * w, 0.10 * w * Math.sin(ph) + i * 0.02 * sway, 0.035 * w * Math.cos(ph) + i * (0.018 + 0.006 * sway2));
  b.hips.position.copy(b.hips.userData.rest); b.hips.position.x += i * (0.012 + 0.004 * sway);
  b.spine.rotation.set(0.02 + 0.03 * w, -0.05 * w * Math.sin(ph), -0.022 * i - 0.02 * w * Math.cos(ph));
  b.chest.rotation.set(0.012 * br * i - 0.01, -0.13 * w * Math.sin(ph) - 0.03 * sway * i, -0.018 * i);
  b.chest.scale.set(1 + 0.004 * br, 1, 1 + 0.010 * br);

  const arm = (s, off) => {
    const p = ph + off, L = s === 'L' ? 1 : -1;
    b['arm' + s].rotation.set(w * (0.30 * Math.sin(p) + 0.04) + i * (0.05 + 0.012 * br), 0, L * (-0.165 + 0.008 * br * i + 0.02 * w));
    b['elbow' + s].rotation.set(-0.10 * i - w * (0.30 + 0.22 * Math.max(0, -Math.sin(p))), 0, -L * 0.03);
    b['wrist' + s].rotation.set(-0.04 - 0.08 * w * Math.sin(p), L * 0.18, L * 0.10);
  };
  arm('L', 0); arm('R', Math.PI);

  figure.updateMatrixWorld(true);
  let low = 1e9;
  for (const s of 'LR') for (const [n, y, z] of [['ankle', -0.095, -0.045], ['toe', -0.028, 0.0], ['toe', -0.028, 0.085]]) {
    V.set(0, y, z).applyMatrix4(b[n + s].matrixWorld); low = Math.min(low, V.y);
  }
  b.hips.position.y -= low;

  // the head turns a little towards the camera, the eyes cover the rest
  V.copy(eyeTarget); figure.worldToLocal(V);
  const yaw = Math.atan2(V.x, V.z), pitch = Math.atan2(V.y - 1.68, Math.hypot(V.x, V.z)), seen = Math.abs(yaw) < 1.5;
  const lx = seen ? THREE.MathUtils.clamp(yaw, -0.8, 0.8) : 0, ly = seen ? THREE.MathUtils.clamp(pitch, -0.35, 0.35) : 0;
  const k = 1 - Math.exp(-dt * 2.4);
  rig.look.x += (lx * 0.55 - rig.look.x) * k; rig.look.y += (ly * 0.45 - rig.look.y) * k;
  b.neck.rotation.set(-rig.look.y * 0.4 + 0.01 * br * i, rig.look.x * 0.4, 0.01 * sway);
  b.head.rotation.set(-rig.look.y * 0.6 + 0.012 * sway2, rig.look.x * 0.6 + 0.12 * w * Math.sin(ph), 0.018 * sway2 + 0.012);
  const dart = Math.sin(Math.floor(t * 0.9) * 12.9898) * 0.03;
  gaze.set(THREE.MathUtils.clamp(lx - rig.look.x + dart, -0.45, 0.45), THREE.MathUtils.clamp(ly - rig.look.y, -0.25, 0.25));
  figure.updateMatrixWorld(true);
}
const V = new THREE.Vector3();
