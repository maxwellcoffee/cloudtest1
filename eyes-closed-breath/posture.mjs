// Posture: how upright you are sitting, from the head pose the face model reports. No camera or page code
// here, so it can be tested on its own.
//
// The face model gives the head's position relative to the camera, in centimetres, and its angles.
// Compared with your good posture (learned from how you sit, or set by you), slouching shows as the head
// lower, nearer the screen or further back, nodded forward or back, or tipped to one side.

export const POSTURE = {
  dropCm: 4,          // the head this much lower than in good posture: 50% upright, with nothing else off
  closerCm: 8,        // this much nearer the camera (hunched forward)
  furtherCm: 16,      // this much further back (slumped back in the chair)
  nodDeg: 20,         // nodded forward or back this far
  tiltDeg: 12,        // tipped to one side this far
  maxTurnDeg: 30,     // head turned further than this from good posture: looking elsewhere, no reading
  sampleEverySec: 2,  // learning: one sample of the head pose this often while your face is in view
  keep: 1800,         // samples kept: an hour of face time
  maxAgeSec: 8 * 3600, // older ones are dropped, so a new day (maybe a new desk) starts fresh
  minSamples: 30,     // a minute of samples before a learned posture is used
  topShare: 0.25,     // good posture: how you sit during the quarter of the time your head is highest
};

const FIELDS = ['y', 'dist', 'pitch', 'roll', 'yaw', 'eyeY'];
const deg = r => r * 180 / Math.PI;
const clamp1 = x => Math.max(-1, Math.min(1, x));
export const angleDiff = (a, b) => ((a - b + 540) % 360) - 180;

// The head pose from MediaPipe's facial transformation matrix: a 4×4 transform placing the face model in
// the camera's space, in centimetres, with y up the picture. Accepts the result's matrix object or its
// plain data array, in either element order: the transform's bottom row is 0 0 0 1, so the order shows in
// where the translation sits. The face's own axes (the columns) give the angles: nodding from the forward
// axis, turning from the same, tipping from the line through the eyes (so it isn't mixed up with the other
// two). Their signs are taken from the axes themselves, so the angles don't depend on which way the face
// model's axes point.
// Returns { y: height in cm, dist: distance in cm, pitch, yaw, roll in degrees }, or null.
export function headPose(matrix) {
  const d = matrix?.data ?? matrix;
  if (!d || d.length < 16) return null;
  const colMajor = Math.abs(d[3]) + Math.abs(d[7]) + Math.abs(d[11]) < Math.abs(d[12]) + Math.abs(d[13]) + Math.abs(d[14]);
  const at = (r, c) => colMajor ? d[c * 4 + r] : d[r * 4 + c];
  const axis = c => { const v = [at(0, c), at(1, c), at(2, c)]; const n = Math.hypot(...v) || 1; return v.map(x => x / n); };
  const across = axis(0), fwd = axis(2);
  const sa = Math.sign(across[0]) || 1, sf = Math.sign(fwd[2]) || 1;
  const pose = {
    y: at(1, 3),
    dist: Math.abs(at(2, 3)),
    pitch: deg(Math.asin(clamp1(fwd[1] * sf))),
    yaw: deg(Math.atan2(fwd[0] * sf, fwd[2] * sf)),
    roll: deg(Math.atan2(across[1] * sa, across[0] * sa)),
  };
  return Object.values(pose).every(Number.isFinite) && pose.dist > 0 ? pose : null;
}

// How upright the head pose `cur` is against the good posture `ref`: 1 (100%) when it matches. Each way
// of slouching is measured against its own yardstick above; together they make one distance d, and
// upright = 2^-d, so any one of them at its yardstick alone gives 50%. A head higher than in good posture
// doesn't count against you. Returns null while the head is turned away (looking elsewhere).
export function postureScore(cur, ref, P = POSTURE) {
  if (!cur || !ref) return null;
  if (Math.abs(angleDiff(cur.yaw, ref.yaw)) > P.maxTurnDeg) return null;
  const drop = ref.y - cur.y, closer = ref.dist - cur.dist;
  const nod = Math.abs(angleDiff(cur.pitch, ref.pitch)), tilt = Math.abs(angleDiff(cur.roll, ref.roll));
  const parts = {
    drop: Math.max(0, drop) / P.dropCm,
    lean: closer >= 0 ? closer / P.closerCm : -closer / P.furtherCm,
    nod: nod / P.nodDeg,
    tilt: tilt / P.tiltDeg,
  };
  const d = Math.hypot(parts.drop, parts.lean, parts.nod, parts.tilt);
  const worst = Object.keys(parts).reduce((a, b) => (parts[b] > parts[a] ? b : a));
  return { upright: Math.pow(2, -d), drop, closer, nod, tilt, worst };
}

const median = xs => {
  if (!xs.length) return null;
  const s = [...xs].sort((a, b) => a - b), m = s.length >> 1;
  return s.length % 2 ? s[m] : (s[m - 1] + s[m]) / 2;
};

// Good posture learned from samples of how you sit ({ t: seconds on the wall clock, and the head pose
// fields }): the middle of the quarter of the samples with the head highest, so the time spent slouching
// doesn't count. Null until there are enough recent samples.
export function learnPosture(samples, now, P = POSTURE) {
  const recent = samples.filter(s => now - s.t <= P.maxAgeSec);
  if (recent.length < P.minSamples) return null;
  const top = [...recent].sort((a, b) => b.y - a.y).slice(0, Math.max(1, Math.round(recent.length * P.topShare)));
  const ref = { samples: recent.length };
  for (const k of FIELDS) ref[k] = median(top.map(s => s[k]).filter(Number.isFinite));
  return ref;
}

// Drops samples that are too old, and the oldest beyond the number kept.
export function trimPostureSamples(samples, now, P = POSTURE) {
  let i = 0;
  while (i < samples.length && now - samples[i].t > P.maxAgeSec) i++;
  if (samples.length - i > P.keep) i = samples.length - P.keep;
  if (i > 0) samples.splice(0, i);
  return samples;
}

const isPose = o => !!o && typeof o === 'object' && ['y', 'dist', 'pitch', 'roll', 'yaw'].every(k => Number.isFinite(o[k])) && o.dist > 0;

// A stored good posture, or null if it isn't one.
export function readPoseRef(o) {
  if (!isPose(o)) return null;
  const out = {};
  for (const k of FIELDS) if (Number.isFinite(o[k])) out[k] = o[k];
  if (Number.isFinite(o.at)) out.at = o.at;
  return out;
}

// Stored samples (a JSON string), keeping only well-formed ones in time order.
export function readPostureSamples(raw) {
  try {
    const arr = JSON.parse(raw);
    if (!Array.isArray(arr)) return [];
    return arr.filter(s => isPose(s) && Number.isFinite(s.t)).sort((a, b) => a.t - b.t);
  } catch { return []; }
}
