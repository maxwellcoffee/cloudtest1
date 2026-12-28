import assert from 'node:assert/strict';
import test from 'node:test';
import { POSTURE, headPose, postureScore, learnPosture, trimPostureSamples, readPoseRef, readPostureSamples } from './posture.mjs';

const rad = d => d * Math.PI / 180;
// A 4×4 transform from angles (degrees) and a translation, as rows. Rotation order: yaw about y, then
// pitch about x, then roll about z. `flip` turns the face's forward and up axes around, as another face
// model convention might.
function transform({ pitch = 0, yaw = 0, roll = 0, x = 0, y = 0, z = -50, flip = false }) {
  const [cp, sp] = [Math.cos(rad(pitch)), Math.sin(rad(pitch))];
  const [cy, sy] = [Math.cos(rad(yaw)), Math.sin(rad(yaw))];
  const [cr, sr] = [Math.cos(rad(roll)), Math.sin(rad(roll))];
  const mul = (A, B) => A.map((row, i) => B[0].map((_, j) => row.reduce((s, _, k) => s + A[i][k] * B[k][j], 0)));
  // Pitch up = the face's forward axis tipping towards +y.
  const Rx = [[1, 0, 0], [0, cp, sp], [0, -sp, cp]];
  const Ry = [[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]];
  const Rz = [[cr, -sr, 0], [sr, cr, 0], [0, 0, 1]];
  let R = mul(Ry, mul(Rx, Rz));
  if (flip) R = R.map(row => [row[0], -row[1], -row[2]]);
  const t = [x, y, z];
  return [[...R[0], t[0]], [...R[1], t[1]], [...R[2], t[2]], [0, 0, 0, 1]];
}
const rowMajor = M => M.flat();
const colMajor = M => [0, 1, 2, 3].flatMap(c => M.map(row => row[c]));
const near = (a, b, tol, msg) => assert.ok(Math.abs(a - b) <= tol, `${msg}: ${a} vs ${b}`);

test('headPose reads position and angles in either element order', () => {
  const M = transform({ pitch: -12, yaw: 8, roll: 5, y: -3, z: -55 });
  for (const data of [rowMajor(M), colMajor(M), { rows: 4, columns: 4, data: colMajor(M) }]) {
    const p = headPose(data);
    near(p.y, -3, 1e-9, 'height');
    near(p.dist, 55, 1e-9, 'distance');
    near(p.pitch, -12, 0.5, 'pitch');
    near(p.yaw, 8, 0.5, 'yaw');
    near(p.roll, 5, 0.5, 'roll');
  }
  assert.equal(headPose(null), null);
  assert.equal(headPose([1, 2, 3]), null);
});

test('headPose gives the same angles whichever way the face model axes point', () => {
  const base = headPose(rowMajor(transform({ pitch: 10, yaw: -6, roll: -4, y: 2, z: -60 })));
  const p = headPose(rowMajor(transform({ pitch: 10, yaw: -6, roll: -4, y: 2, z: -60, flip: true })));
  for (const k of ['y', 'dist', 'pitch', 'yaw', 'roll']) near(p[k], base[k], 0.5, k);
});

test('postureScore: matching good posture is 100%, each yardstick alone is 50%', () => {
  const ref = { y: 0, dist: 55, pitch: -5, roll: 1, yaw: 3 };
  near(postureScore({ ...ref }, ref).upright, 1, 1e-12, 'same');
  near(postureScore({ ...ref, y: -POSTURE.dropCm }, ref).upright, 0.5, 1e-12, 'lower');
  near(postureScore({ ...ref, y: 6 }, ref).upright, 1, 1e-12, 'higher is fine');
  near(postureScore({ ...ref, dist: 55 - POSTURE.closerCm }, ref).upright, 0.5, 1e-12, 'closer');
  near(postureScore({ ...ref, dist: 55 + POSTURE.furtherCm }, ref).upright, 0.5, 1e-12, 'further');
  near(postureScore({ ...ref, pitch: -5 - POSTURE.nodDeg }, ref).upright, 0.5, 1e-12, 'nodded');
  near(postureScore({ ...ref, roll: 1 + POSTURE.tiltDeg }, ref).upright, 0.5, 1e-12, 'tipped');
  // Two at their yardstick together: d = √2.
  near(postureScore({ ...ref, y: -POSTURE.dropCm, dist: 55 - POSTURE.closerCm }, ref).upright, Math.pow(2, -Math.SQRT2), 1e-12, 'both');
  const s = postureScore({ ...ref, y: -2, dist: 50 }, ref);
  assert.equal(s.worst, 'lean');
  near(s.drop, 2, 1e-12, 'drop in cm'); near(s.closer, 5, 1e-12, 'closer in cm');
  assert.equal(postureScore({ ...ref, yaw: 3 + POSTURE.maxTurnDeg + 1 }, ref), null, 'turned away');
  assert.equal(postureScore(null, ref), null);
  assert.equal(postureScore(ref, null), null);
});

// A small repeatable random source.
function rng(seed) { let s = seed >>> 0; return () => ((s = (s * 1664525 + 1013904223) >>> 0) / 2 ** 32); }

test('learnPosture takes how you sit with your head highest, not the time spent slouching', () => {
  const r = rng(3), samples = [];
  let t = 1000;
  const add = (n, pose) => { for (let i = 0; i < n; i++, t += 2) samples.push({ t, ...pose, y: pose.y + (r() - 0.5), dist: pose.dist + (r() - 0.5) }); };
  add(300, { y: 0, dist: 55, pitch: -4, roll: 0, yaw: 2, eyeY: 0.42 });   // 10 minutes upright
  add(600, { y: -5, dist: 47, pitch: -15, roll: 4, yaw: 2, eyeY: 0.5 });  // 20 minutes slouched
  const ref = learnPosture(samples, t);
  near(ref.y, 0, 0.5, 'height'); near(ref.dist, 55, 0.6, 'distance');
  near(ref.pitch, -4, 1e-9, 'pitch'); near(ref.eyeY, 0.42, 1e-9, 'eye height');
  assert.equal(ref.samples, 900);
  assert.equal(learnPosture(samples.slice(0, POSTURE.minSamples - 1), t), null, 'too few');
  assert.equal(learnPosture(samples, t + POSTURE.maxAgeSec + 3600), null, 'all too old');
});

test('trimPostureSamples drops old samples and keeps at most the set number', () => {
  const samples = Array.from({ length: POSTURE.keep + 50 }, (_, i) => ({ t: i, y: 0, dist: 50, pitch: 0, roll: 0, yaw: 0 }));
  trimPostureSamples(samples, POSTURE.keep + 50);
  assert.equal(samples.length, POSTURE.keep);
  assert.equal(samples[0].t, 50);
  trimPostureSamples(samples, 100 + POSTURE.maxAgeSec);
  assert.equal(samples[0].t, 100);
});

test('stored posture and samples are checked when read back', () => {
  assert.deepEqual(readPoseRef({ y: 1, dist: 50, pitch: 0, roll: 0, yaw: 0, eyeY: 0.4, at: 5, junk: 1 }), { y: 1, dist: 50, pitch: 0, roll: 0, yaw: 0, eyeY: 0.4, at: 5 });
  assert.equal(readPoseRef({ y: 1, dist: 50 }), null);
  assert.equal(readPoseRef(null), null);
  const raw = JSON.stringify([{ t: 9, y: 0, dist: 50, pitch: 0, roll: 0, yaw: 0 }, { t: 3, y: 1, dist: 50, pitch: 0, roll: 0, yaw: 0 }, { t: 4, y: 'x' }, null]);
  assert.deepEqual(readPostureSamples(raw).map(s => s.t), [3, 9]);
  assert.deepEqual(readPostureSamples('not json'), []);
  assert.deepEqual(readPostureSamples('{"a":1}'), []);
});
