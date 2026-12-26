// What the two of them do with their bodies: sit, lie, reach, drink, dance, hold hands, and the sword work.
// Everything is a set of channels (pelvis, trunk, head, two hands, two feet) laid over the walking body of character.js; hands and feet are solved by IK.
// Hand positions are in arm lengths from the middle of the shoulders, x to one's own left, y up, z ahead (or, with the 'abs' channel, metres in body space).
import * as THREE from 'three';
const { sin, cos, PI, min, max, abs, hypot, atan2, sqrt, exp, sign, floor } = Math, V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), Q = () => new THREE.Quaternion();
const sat = x => min(1, max(0, x)), clamp = (x, a, b) => min(b, max(a, x)), mix = (a, b, t) => a + (b - a) * t, ease = t => (t = sat(t)) * t * (3 - 2 * t), ease5 = t => (t = sat(t)) * t * t * (t * (6 * t - 15) + 10), wrap = a => atan2(sin(a), cos(a)), damp = (a, b, k, dt) => mix(a, b, 1 - exp(-k * dt)), ramp = (a, b, x) => ease((x - a) / (b - a)), bell = (a, b, x) => { const u = sat((x - a) / (b - a)); return sin(PI * u) ** 2; };
const X = V(1, 0, 0), Y = V(0, 1, 0), Z = V(0, 0, 1);

// ---- channels. r: body offset x,y,z and pitch,roll,yaw; s: trunk; h: head; aim: how firmly the head finds its own line of sight
const B = 0, S = 6, HD = 9, AIM = 12, R = 13, L = 28, FL = 43, FR = 55, N = 67;
// a hand: weight, x,y,z, fingers (or blade) x,y,z, palm (or edge) x,y,z, curl, grip (1: around a hilt), swivel of the elbow, abs, two (sword fingers)
const W_ = 0, P_ = 1, F_ = 4, U_ = 7, CURL = 10, GRIP = 11, SWIV = 12, ABS = 13, TWO = 14, HAND = 15;
// a foot: weight, ankle x,y,z (body space, metres), pitch, yaw, roll, knee direction x,y,z, its weight, heel
const KN = 7, KW = 10, HEEL = 11, side = { L, R }, foot = { L: FL, R: FR };
const set3 = (C, o, x, y, z) => { C[o] = x; C[o + 1] = y; C[o + 2] = z; };
const _ring = Array.from({ length: 48 }, () => [0, 0, 0]); let _ri = 0; const v3 = (x, y, z) => { const a = _ring[_ri = (_ri + 1) % 48]; a[0] = x; a[1] = y; a[2] = z; return a; }, SG = [1, -1], SD = [['L', 1], ['R', -1]];   // hand() copies at once, so these are lent out in turn
function hand(C, s, w, p, f, u, curl = .25, grip = 0, swiv = 0, a = 0, two = 0) { const o = side[s]; C[o] = w; set3(C, o + P_, p[0], p[1], p[2]); set3(C, o + F_, f[0], f[1], f[2]); set3(C, o + U_, u[0], u[1], u[2]); C[o + CURL] = curl; C[o + GRIP] = grip; C[o + SWIV] = swiv; C[o + ABS] = a; C[o + TWO] = two; }

// ---- key tables -> monotone cubic curves, one per channel used
const NAMES = { b: B, r: B + 3, s: S, h: HD, a: AIM, R: R + P_, d: R + F_, e: R + U_, Rw: R, Rc: R + CURL, Rg: R + GRIP, Rs: R + SWIV, Rt: R + TWO, L: L + P_, f: L + F_, p: L + U_, Lw: L, Lc: L + CURL, Lg: L + GRIP, Ls: L + SWIV, Lt: L + TWO,
  kL: FL + P_, kLr: FL + 4, kLw: FL, kLk: FL + KN, kLkw: FL + KW, hL: FL + HEEL, kR: FR + P_, kRr: FR + 4, kRw: FR, kRk: FR + KN, kRkw: FR + KW, hR: FR + HEEL };
function curves(keys) {
  const tr = new Map(); for (const k of keys) for (const n in k) { if (!(n in NAMES)) continue; const v = [].concat(k[n]); v.forEach((q, i) => { const c = NAMES[n] + i; if (!tr.has(c)) tr.set(c, { c, t: [], v: [] }); tr.get(c).t.push(k.t); tr.get(c).v.push(q); }); }
  for (const q of tr.values()) { const n = q.t.length, d = [], m = q.m = Array(n).fill(0); for (let i = 0; i < n - 1; i++) d.push((q.v[i + 1] - q.v[i]) / (q.t[i + 1] - q.t[i])); for (let i = 1; i < n - 1; i++) { if (d[i - 1] * d[i] <= 0) continue; const a = q.t[i] - q.t[i - 1], b = q.t[i + 1] - q.t[i]; m[i] = 3 * (a + b) / ((2 * b + a) / d[i - 1] + (b + 2 * a) / d[i]); } }
  return [...tr.values()];
}
// the hips lead, the trunk follows, the hand after it and the blade's tip last
const LEAD = c => c < S ? .045 : c < HD ? .025 : c >= R + F_ && c < R + F_ + 3 ? -.012 : 0;
function sample(cv, t, C) { for (const q of cv) { const T = q.t, n = T.length, x = t + LEAD(q.c); let v; if (x <= T[0]) v = q.v[0]; else if (x >= T[n - 1]) v = q.v[n - 1]; else { let i = 0; while (x > T[i + 1]) i++; const h = T[i + 1] - T[i], u = (x - T[i]) / h, u2 = u * u, u3 = u2 * u; v = (2 * u3 - 3 * u2 + 1) * q.v[i] + (u3 - 2 * u2 + u) * h * q.m[i] + (3 * u2 - 2 * u3) * q.v[i + 1] + (u3 - u2) * h * q.m[i + 1]; } C[q.c] = v; } }

// ---- standing ready. His: left foot ahead, weight low, two hands on the hilt. Hers: weight on the back leg, blade floating ahead, the free hand answering behind.
const GUARD = {
  him: { stance: { L: [.15, .27, .10], R: [-.17, -.27, -.85] }, set: { b: [0, -.075, -.01], r: [.05, 0, -.42], s: [.05, 0, .14], h: [0, 0, 0], a: 1, Rw: 1, R: [-.05, -.60, .60], d: [.10, .66, .74], e: [0, 0, 0], Rc: 1, Rg: 1, Rs: .15, Rt: 0, Lw: 1, Lg: 1, Lc: 1, Ls: .1, Lt: 0, L: [0, -.6, .5], f: [0, 0, 1], p: [0, -1, 0] } },
  her: { stance: { L: [.16, -.22, .85], R: [-.07, .27, -.05] }, set: { b: [.02, -.085, -.045], r: [-.03, 0, .50], s: [.02, .03, -.14], h: [0, 0, 0], a: 1, Rw: 1, R: [-.22, -.34, .78], d: [.22, .34, .91], e: [0, 0, 0], Rc: 1, Rg: 1, Rs: .1, Rt: 0, Lw: 1, Lg: 0, Lc: .12, Ls: .55, Lt: 1, L: [.66, .30, -.10], f: [-.35, .45, .82], p: [.35, .75, -.35], hR: .35 } } };

function fill(C, d, grips) { d.cv ??= curves([{ t: 0, ...d.set }]).map(q => [q.c, q.v[0], [W_, CURL, GRIP, TWO].includes((q.c - R) % HAND) && q.c >= R && q.c < FL]); for (const q of d.cv) if (!grips || q[2]) C[q[0]] = q[1]; }

/* ---- sword work. t: seconds, 'hit' the moment of contact; feet: [time, which, x, z, yaw, duration, lift] from where the strike began (z ahead), go: how far the body travels between two moments.
   All of it is written for a target straight ahead at shoulder height; the arms are then tilted to where the target really is. */
const CUTS = {
  him: {
    slash: { hit: .46, end: .98, go: [.12, .48, .48], feet: [[.16, 'R', -.13, .66, -.05, .29, .10], [.56, 'L', .19, .10, .80, .30, .04]], keys: [
      { t: .24, b: [-.03, -.045, -.05], r: [-.02, 0, -.55], s: [-.06, -.06, -.42], Lg: 1, R: [-.30, .30, .02], d: [-.10, .86, -.50], Rs: .5, h: [0, .06, 0] },
      { t: .36, R: [-.20, .26, .50], d: [-.16, .92, .36], s: [.02, 0, -.12] },
      { t: .46, b: [0, -.13, .05], r: [.10, 0, .10], s: [.12, .04, .16], R: [.06, -.14, .92], d: [.24, .22, .95], Rs: .2 },
      { t: .56, R: [.32, -.62, .66], d: [.62, -.42, .66], s: [.20, .08, .42] },
      { t: .72, b: [.02, -.17, .06], r: [.14, 0, .30], s: [.20, .08, .52], R: [.46, -.90, .30], d: [.72, -.62, -.10], h: [0, 0, 0] },
      { t: .98, b: [.01, -.12, .03], r: [.08, 0, .2], s: [.10, .02, .30], R: [.26, -.74, .50], d: [.42, .10, .85] }] },
    rise: { hit: .46, end: 1.0, go: [.2, .46, .40], feet: [[.04, 'L', .17, .18, .30, .16, .03], [.18, 'R', -.12, .62, .05, .28, .08], [.56, 'L', .2, .12, .9, .3, .03]], keys: [
      { t: .22, b: [.05, -.17, -.02], r: [.12, .04, .35], s: [.16, .06, .48], R: [.44, -.82, .20], d: [.52, -.60, -.55], Lg: 1, Rs: .1, h: [0, 0, 0] },
      { t: .35, R: [.36, -.80, .52], d: [.48, -.72, .40], s: [.10, .02, .24] },
      { t: .46, b: [0, -.09, .05], r: [.02, 0, -.05], s: [0, 0, -.05], R: [.06, -.20, .92], d: [.08, .16, .98] },
      { t: .56, R: [-.22, .30, .74], d: [-.42, .72, .54], s: [-.08, -.05, -.28] },
      { t: .72, b: [-.02, -.02, .03], r: [-.06, 0, -.28], s: [-.12, -.05, -.42], R: [-.36, .56, .34], d: [-.52, .80, -.24], Rs: .5 },
      { t: 1.0, b: [0, -.05, .0], r: [0, 0, -.3], s: [0, 0, -.10], R: [-.22, .05, .56], d: [-.12, .92, .36], Rs: .3 }] },
    thrust: { hit: .44, end: .92, go: [.14, .44, .62], feet: [[.18, 'L', .13, .98, .06, .26, .07], [.52, 'R', -.16, .30, -.8, .3, .02]], keys: [
      { t: .24, b: [-.02, -.10, -.12], r: [.02, 0, -.65], s: [.04, 0, -.34], R: [-.30, -.50, .06], d: [.18, .10, .98], Lg: 1, Rs: .35, h: [0, 0, 0] },
      { t: .34, R: [-.18, -.40, .46], d: [.08, .10, .99] },
      { t: .44, b: [0, -.22, .10], r: [.12, 0, -.22], s: [.14, 0, .12], R: [-.02, -.04, 1.04], d: [.0, .04, 1.0], Rs: .1 },
      { t: .60, b: [0, -.23, .11], r: [.13, 0, -.20], s: [.15, 0, .14], R: [-.01, -.03, 1.04], d: [.0, .05, 1.0] },
      { t: .92, b: [0, -.12, .02], r: [.05, 0, -.36], s: [.05, 0, 0], R: [-.10, -.45, .62], d: [.06, .42, .90] }] },
    spin: { hit: .66, end: 1.25, go: [.12, .66, .62], turn: [.10, .74, 1], feet: [[.08, 'R', -.02, .46, 1.7, .24, .08], [.30, 'L', .10, .74, 3.6, .24, .10], [.50, 'R', -.20, .62, 5.6, .20, .06], [.72, 'L', .20, .34, 6.9, .28, .03]], keys: [
      { t: .20, b: [0, -.12, 0], r: [.05, 0, -.30], s: [.05, 0, -.50], R: [-.50, -.10, .30], d: [-.80, .30, -.45], Lg: 1, Rs: .3 },
      { t: .46, b: [0, -.09, 0], s: [.04, 0, -.62], r: [.05, 0, -.20], R: [-.52, -.02, .42], d: [-.92, .20, -.28] },
      { t: .58, R: [-.40, -.02, .74], d: [-.62, .12, .76], s: [.06, 0, -.20] },
      { t: .66, b: [0, -.14, .05], r: [.08, 0, .05], s: [.08, 0, .10], R: [.04, -.04, .95], d: [.10, .05, .99] },
      { t: .76, R: [.46, -.10, .68], d: [.86, -.05, .48], s: [.10, .02, .46] },
      { t: .92, b: [.02, -.16, .04], r: [.10, 0, .22], s: [.10, .04, .62], R: [.62, -.20, .30], d: [.84, -.06, -.50] },
      { t: 1.25, b: [0, -.10, .0], r: [.05, 0, 0], s: [.05, 0, .22], R: [.26, -.55, .52], d: [.30, .48, .82] }] },
    overhead: { hit: .60, end: 1.22, go: [.14, .60, .50], feet: [[.08, 'L', .16, .30, .15, .22, .04], [.28, 'R', -.14, .80, .0, .32, .15], [.72, 'L', .2, .30, .8, .3, .03]], keys: [
      { t: .32, b: [0, .0, -.05], r: [-.12, 0, -.20], s: [-.24, 0, -.05], R: [-.05, .90, .34], d: [.04, .55, -.83], Lg: 1, Rs: .3, h: [.05, 0, 0] },
      { t: .46, b: [0, -.02, 0], s: [-.10, 0, 0], R: [-.04, .80, .58], d: [.02, .96, .10] },
      { t: .60, b: [0, -.17, .06], r: [.16, 0, .05], s: [.24, 0, .03], R: [-.02, .02, .96], d: [.0, .26, .97], Rs: .1 },
      { t: .70, R: [-.02, -.56, .80], d: [.0, -.30, .95], s: [.34, 0, .03] },
      { t: .90, b: [0, -.26, .05], r: [.22, 0, .05], s: [.36, 0, .02], R: [-.02, -.80, .56], d: [0, -.32, .95], h: [-.12, 0, 0] },
      { t: 1.22, b: [0, -.14, .02], r: [.08, 0, -.1], s: [.10, 0, 0], R: [-.03, -.66, .56], d: [.05, .30, .95], h: [0, 0, 0] }] },
    twin: { hit: .98, end: 1.62, cross: 1, go: [.62, .98, .52], feet: [[.10, 'L', .17, .24, .1, .26, .04], [.68, 'R', -.13, .74, -.05, .30, .12], [1.08, 'L', .19, .14, .8, .3, .04]], keys: [   // blades meet above them, then both fall
      { t: .30, b: [0, -.01, 0], r: [0, 0, -.1], s: [-.06, 0, 0], R: [-.05, .30, .50], d: [0, .95, .2], h: [-.10, 0, 0], Lg: 1 },
      { t: .56, b: [0, .0, 0], s: [-.08, 0, 0], R: [-.05, .34, .50], d: [0, .95, .2] },
      { t: .76, b: [-.02, -.05, -.05], r: [-.04, 0, -.50], s: [-.12, -.05, -.36], R: [-.26, .48, .05], d: [-.10, .72, -.68], Rs: .5, h: [0, 0, 0] },
      { t: .88, R: [-.18, .34, .52], d: [-.16, .94, .28], s: [0, 0, -.12] },
      { t: .98, b: [0, -.15, .06], r: [.12, 0, .10], s: [.16, .04, .14], R: [.05, -.10, .93], d: [.20, .22, .95], Rs: .2 },
      { t: 1.08, R: [.30, -.62, .68], d: [.58, -.42, .68], s: [.24, .08, .40] },
      { t: 1.26, b: [.02, -.21, .06], r: [.16, 0, .30], s: [.24, .08, .50], R: [.44, -.92, .32], d: [.70, -.62, -.05] },
      { t: 1.62, b: [.01, -.12, .03], r: [.08, 0, .1], s: [.10, .02, .24], R: [.22, -.72, .52], d: [.36, .24, .9] }] }
  },
  her: {
    slash: { hit: .40, end: .95, go: [.12, .40, .50], feet: [[.10, 'L', .14, .50, .5, .26, .06], [.44, 'R', -.12, .30, -.55, .26, .05]], keys: [   // a wrist flower, then the blade draws a long falling crescent
      { t: .16, b: [-.02, -.05, -.04], r: [-.02, 0, .10], s: [-.05, -.06, -.36], R: [-.36, .22, .34], d: [-.70, .55, -.40], Rs: .5, L: [.30, -.12, .70], f: [-.2, .55, .8], p: [-.3, .2, -.9], Ls: .2 },
      { t: .29, R: [-.40, .34, .52], d: [-.46, .80, .36], s: [-.02, -.04, -.20] },
      { t: .40, b: [.02, -.12, .06], r: [.06, 0, -.20], s: [.08, .04, .20], R: [.02, .0, 1.02], d: [.36, .12, .93], Rs: .1, L: [.20, -.10, .46], f: [-.55, .6, .5], p: [-.6, -.2, -.5] },
      { t: .50, R: [.42, -.38, .84], d: [.78, -.30, .50], s: [.10, .08, .44], L: [.40, .10, .10] },
      { t: .66, b: [.03, -.14, .05], r: [.06, 0, -.34], s: [.08, .10, .62], R: [.60, -.50, .36], d: [.90, .02, -.36], L: [.62, .34, -.26], f: [.2, .8, -.4], p: [.6, .3, .6] },
      { t: .95, b: [.02, -.10, .0], r: [0, 0, .1], s: [.02, .02, .20], R: [.16, -.30, .74], d: [.52, .40, .72], L: [.66, .30, -.16], f: [-.3, .5, .8], p: [.35, .75, -.35] }] },
    rise: { hit: .42, end: .98, go: [.14, .42, .42], feet: [[.02, 'R', -.02, .34, .5, .16, .03], [.16, 'L', .12, .72, .4, .24, .07], [.40, 'R', -.14, .44, -.5, .24, .05]], keys: [
      { t: .18, b: [.02, -.17, .0], r: [.14, 0, .30], s: [.18, .10, .30], R: [.26, -.78, .36], d: [.62, -.66, -.20], Rs: 0, L: [.02, -.10, .52], f: [-.6, .5, .6], p: [-.6, -.3, -.4], Ls: .3 },
      { t: .32, R: [.20, -.72, .70], d: [.44, -.62, .65], s: [.08, .04, .10] },
      { t: .42, b: [0, -.08, .05], r: [0, 0, .0], s: [-.02, 0, -.10], R: [-.06, -.10, 1.02], d: [.02, .24, .97], L: [.28, -.20, .20] },
      { t: .54, R: [-.34, .50, .74], d: [-.48, .84, .20], s: [-.12, -.10, -.34], L: [.56, -.34, -.10] },
      { t: .72, b: [-.01, .02, .03], r: [-.08, 0, -.15], s: [-.16, -.10, -.46], R: [-.42, .78, .34], d: [-.52, .70, -.50], Rs: .5, L: [.66, -.30, -.42], f: [.5, .2, -.8], p: [.0, -.95, -.2], hR: .5 },
      { t: .98, b: [.01, -.05, -.01], r: [-.02, 0, .2], s: [-.03, 0, -.20], R: [-.36, .14, .70], d: [-.10, .70, .70], L: [.68, .10, -.22], f: [-.1, .5, .7], p: [.35, .75, -.35], hR: .3 }] },
    thrust: { hit: .46, end: 1.0, go: [.20, .46, .78], feet: [[.06, 'L', .06, .12, .75, .16, .03], [.24, 'R', -.08, 1.16, -.05, .24, .12], [.56, 'L', .16, .56, .8, .30, .03]], keys: [   // a crane for a heartbeat, then a line from the back heel to the point
      { t: .22, b: [.03, .0, -.06], r: [-.04, 0, .45], s: [-.02, .02, -.62], R: [-.34, -.36, .14], d: [.16, .10, .98], Rs: .7, L: [.10, -.08, .86], f: [-.05, .45, .9], p: [-.3, .1, -.9], Ls: .2, kRw: 0 },
      { t: .34, R: [-.24, -.24, .56], d: [.08, .06, .99], L: [.22, -.06, .60] },
      { t: .46, b: [0, -.24, .12], r: [.16, 0, .30], s: [.12, 0, -.10], R: [-.10, .02, 1.10], d: [.03, .05, 1.0], Rs: .1, L: [.62, .06, -.44], f: [.55, .1, -.8], p: [.1, -.98, .1], Ls: .1 },
      { t: .64, b: [0, -.25, .13], r: [.17, 0, .32], s: [.13, 0, -.12], R: [-.10, .03, 1.10], d: [.03, .06, 1.0], L: [.66, .10, -.52], f: [.6, .15, -.8], p: [.1, -.98, .1] },
      { t: 1.0, b: [.01, -.12, .0], r: [.02, 0, .45], s: [.02, .02, -.12], R: [-.20, -.28, .80], d: [.18, .30, .93], L: [.66, .28, -.18], f: [-.3, .45, .8], p: [.35, .75, -.35] }] },
    spin: { hit: .60, end: 1.22, go: [.10, .60, .70], turn: [.06, .70, 1], feet: [[.04, 'L', .02, .36, 2.0, .20, .06], [.22, 'R', .04, .74, 3.9, .20, .10], [.42, 'L', .14, .52, 5.9, .18, .07], [.62, 'R', -.10, .92, 6.2, .24, .06]], keys: [
      { t: .16, b: [0, -.05, 0], r: [0, 0, -.10], s: [-.04, 0, -.46], R: [-.52, .04, .44], d: [-.86, .35, .10], Rs: .3, L: [.46, -.12, .50], f: [.3, .5, .8], p: [.2, -.8, .5], Ls: .2 },
      { t: .40, b: [0, .01, 0], s: [-.05, -.06, -.52], R: [-.66, .12, .50], d: [-.90, .28, .24], L: [.70, .16, .10], f: [.8, .4, .2], p: [.1, -.9, .3] },
      { t: .52, R: [-.40, .06, .84], d: [-.50, .14, .85], s: [0, 0, -.20] },
      { t: .60, b: [0, -.10, .04], r: [.05, 0, -.05], s: [.05, .02, .10], R: [.04, .02, 1.04], d: [.22, .06, .97], L: [.62, .10, -.10] },
      { t: .70, R: [.50, -.06, .76], d: [.88, -.04, .46], s: [.06, .05, .42], L: [.64, .10, -.34], f: [.7, .3, -.6], p: [.1, -.95, .2] },
      { t: .88, b: [.02, -.18, .05], r: [.06, 0, .05], s: [.08, .10, .58], R: [.66, -.12, .36], d: [.88, .16, -.44], L: [.60, .36, -.40], f: [.4, .7, -.6], p: [.6, .1, .7] },
      { t: 1.22, b: [.02, -.10, -.02], r: [0, 0, .30], s: [.02, .03, .05], R: [.10, -.30, .80], d: [.46, .34, .82], L: [.66, .30, -.14], f: [-.3, .45, .8], p: [.35, .75, -.35] }] },
    overhead: { hit: .62, end: 1.24, go: [.24, .62, .66], air: [.34, .60, .16], feet: [[.06, 'L', .10, .30, .4, .18, .04], [.28, 'R', -.10, .92, .0, .32, .30], [.34, 'L', .16, .46, .75, .30, .16]], keys: [   // she leaves the ground and comes down with the blade
      { t: .22, b: [0, -.17, -.02], r: [.12, 0, .20], s: [.10, 0, -.20], R: [-.40, -.52, .10], d: [-.66, -.60, -.42], Rs: .2, L: [.12, -.20, .72], f: [0, .5, .85], p: [-.3, .1, -.9], Ls: .2 },
      { t: .32, R: [-.46, .20, .36], d: [-.86, .20, -.30] },
      { t: .42, b: [0, .02, 0], r: [-.12, 0, .10], s: [-.26, 0, -.12], R: [-.14, .84, .14], d: [-.10, .45, -.88], Rs: .5, L: [.16, .30, .74], f: [0, .7, .7], h: [.05, 0, 0] },
      { t: .53, R: [-.12, .74, .56], d: [-.04, .97, .24], s: [-.02, 0, -.04] },
      { t: .62, b: [0, -.16, .05], r: [.16, 0, .15], s: [.24, 0, .02], R: [-.06, .04, 1.04], d: [0, .22, .97], Rs: .1, L: [.44, .10, .30] },
      { t: .72, R: [-.06, -.52, .88], d: [0, -.34, .94], s: [.34, 0, .04], L: [.64, .20, -.16] },
      { t: .92, b: [0, -.29, .06], r: [.20, 0, .20], s: [.32, 0, .04], R: [-.08, -.62, .72], d: [.05, -.22, .97], L: [.62, .52, -.34], f: [.1, .8, .5], p: [.6, .5, -.4], h: [-.15, 0, 0] },
      { t: 1.24, b: [.02, -.12, 0], r: [.02, 0, .4], s: [.06, .02, -.05], R: [-.18, -.38, .78], d: [.16, .28, .94], L: [.66, .30, -.12], f: [-.35, .45, .82], p: [.35, .75, -.35], h: [0, 0, 0] }] },
    twin: { hit: .98, end: 1.62, cross: 1, go: [.60, .98, .56], feet: [[.08, 'R', -.06, .28, 0, .26, .04], [.66, 'L', .12, .64, .45, .26, .10], [.86, 'R', -.12, .84, -.2, .22, .06], [1.20, 'L', .16, .30, .85, .3, .04]], keys: [
      { t: .30, b: [0, .0, 0], r: [0, 0, .1], s: [-.08, 0, 0], R: [-.12, .40, .56], d: [0, .95, .2], h: [-.12, 0, 0], L: [.46, -.28, .30], f: [-.3, .75, .6], p: [-.3, .2, -.9] },
      { t: .56, s: [-.10, 0, 0], R: [-.12, .44, .56], d: [0, .95, .2], L: [.44, -.24, .34], f: [-.3, .75, .6], p: [-.3, .2, -.9] },
      { t: .74, b: [.02, -.17, -.02], r: [.12, 0, .25], s: [.16, .10, .34], R: [.30, -.66, .30], d: [.62, -.62, -.34], Rs: 0, h: [0, 0, 0], L: [.52, .22, .40], f: [-.4, .8, .3] },
      { t: .88, R: [.20, -.66, .70], d: [.42, -.62, .66], s: [.08, .04, .10] },
      { t: .98, b: [0, -.07, .05], r: [0, 0, 0], s: [-.02, 0, -.10], R: [-.06, -.06, 1.03], d: [.02, .24, .97], L: [.34, -.10, .10] },
      { t: 1.10, R: [-.34, .52, .72], d: [-.48, .84, .20], s: [-.12, -.10, -.34], L: [.62, -.20, -.14] },
      { t: 1.28, b: [-.01, .02, .03], r: [-.08, 0, -.15], s: [-.16, -.10, -.46], R: [-.42, .78, .34], d: [-.52, .70, -.50], Rs: .5, L: [.68, -.16, -.40], f: [.5, .2, -.8], p: [0, -.95, -.2], hL: .4 },
      { t: 1.62, b: [.01, -.05, -.01], r: [-.02, 0, .2], s: [-.03, 0, -.15], R: [-.34, .10, .72], d: [-.05, .66, .75], L: [.68, .14, -.20], f: [-.1, .5, .7], p: [.35, .75, -.35], hL: 0 }] }
  }
};
const CAST = { // magic leaves from the free hand; the sword arm opens behind
  him: { hit: .62, end: 1.30, feet: [[.06, 'L', .17, .46, .10, .34, .07], [.40, 'R', -.20, -.30, -.9, .22, .03], [.95, 'L', .15, .27, .1, .3, .04]], keys: [
    { t: 0, Rw: 1, Rc: 1, Rg: 1, Lw: 1, Lg: 0, Lt: 0, Lc: .3 },
    { t: .30, b: [0, -.12, -.09], r: [.06, 0, -.55], s: [.14, 0, -.32], R: [-.50, -.50, .02], d: [-.42, .30, -.86], L: [-.02, -.62, .34], f: [-.5, .5, .7], p: [-.2, .9, .3], Lc: .45, Ls: .2 },
    { t: .50, L: [.02, -.40, .52], f: [-.1, .85, .5], p: [0, -.45, .9], Lc: .15 },
    { t: .62, b: [0, -.17, .10], r: [.08, 0, .15], s: [.10, 0, .16], R: [-.72, -.22, -.34], d: [-.55, .10, -.83], L: [.16, -.02, .98], f: [.05, .97, .22], p: [0, -.22, .97], Lc: .06, Ls: .05 },
    { t: .92, b: [0, -.18, .11], r: [.08, 0, .16], s: [.10, 0, .18], R: [-.74, -.20, -.36], d: [-.56, .12, -.82], L: [.16, 0, 1.0], f: [.05, .97, .22], p: [0, -.22, .97] },
    { t: 1.30, b: [0, -.10, 0], r: [.05, 0, -.3], s: [.05, 0, .05], R: [-.36, -.50, .36], d: [-.1, .72, .6], L: [.10, -.40, .56], f: [0, .6, .8], p: [-.3, -.4, .8], Lc: .3 }] },
  her: { hit: .66, end: 1.42, feet: [[.04, 'L', .06, .02, .6, .22, .04], [.98, 'R', -.07, .30, 0, .3, .05]], keys: [   // standing like a crane, the blade over her head, two fingers send it
    { t: 0, Rw: 1, Rc: 1, Rg: 1, Lw: 1, Lg: 0, Lt: 1, Lc: .12, kRw: 0, kRkw: 0, kR: [-.10, .10, .20], kRr: [.2, 0, 0], kRk: [-.25, .5, 1] },
    { t: .30, b: [.03, -.08, -.03], r: [.02, 0, .15], s: [.06, .05, .30], R: [-.40, -.46, .42], d: [-.75, .30, .58], L: [-.30, .16, .52], f: [-.6, .75, .2], p: [-.3, -.4, -.8], Ls: .3, kRw: .2, kRkw: .3 },
    { t: .50, R: [-.42, .40, .34], d: [-.35, .90, .22], L: [-.06, .30, .60], f: [-.2, .8, .55], p: [-.4, -.1, -.9], kRw: 1, kRkw: 1, kR: [-.09, .40, .16], kRr: [.75, -.1, 0] },
    { t: .66, b: [.045, .015, .01], r: [-.05, .03, .10], s: [-.04, 0, .05], R: [-.24, .78, .06], d: [.28, .16, .94], Rs: .4, L: [.10, .06, 1.02], f: [.02, .10, .99], p: [-.45, -.85, .1], Ls: .1, kR: [-.09, .46, .17], kRr: [.95, -.1, 0] },
    { t: 1.00, b: [.045, .01, .01], r: [-.05, .03, .10], s: [-.04, 0, .06], R: [-.24, .80, .05], d: [.28, .18, .94], L: [.10, .07, 1.03], f: [.02, .12, .99], p: [-.45, -.85, .1], kRw: 1, kRkw: 1, kR: [-.09, .45, .17], kRr: [.92, -.1, 0] },
    { t: 1.42, b: [.02, -.07, -.03], r: [0, 0, .4], s: [.02, .02, -.10], R: [-.24, -.10, .74], d: [.2, .42, .88], L: [.50, .20, .24], f: [-.3, .6, .7], p: [.2, .1, -.9], kRw: 0, kRkw: 0, kR: [-.09, .16, .24], kRr: [.2, 0, 0] }] } };
const BLOCK = { // the blade across, the free palm behind it
  him: { set: { b: [0, -.15, -.05], r: [.08, 0, -.25], s: [.10, 0, .02], h: [-.05, 0, 0], a: 1, Rw: 1, R: [-.46, .16, .74], d: [.95, .16, .20], e: [0, 0, 0], Rc: 1, Rg: 1, Rs: .5, Rt: 0, Lw: 1, L: [.42, .30, .82], f: [.25, .93, .2], p: [-.1, -.1, .98], Lc: .12, Lg: 0, Ls: .3, Lt: 0 } },
  her: { set: { b: [.02, -.17, -.06], r: [.04, 0, .20], s: [.06, 0, -.10], h: [-.05, 0, 0], a: 1, Rw: 1, R: [-.44, .34, .74], d: [.92, -.24, .26], e: [0, 0, 0], Rc: 1, Rg: 1, Rs: .5, Rt: 0, Lw: 1, L: [.36, .10, .86], f: [-.15, .95, .2], p: [-.1, -.1, .98], Lc: .10, Lg: 0, Ls: .3, Lt: 0 } } };
const SPARE = { r: .33, soft: .18 };   // metres round the partner's middle that a blade keeps out of, and how early it starts to give way
const KEEP = 'moves';   // walker.stay set by this file, not by a room
const REACH = { him: 1.42, her: 1.30 };   // from the body to the target when the cut lands, metres

// ================================================================ the rig: one per walker
const _c = V(), _s = V(), _e = V(), _w = V(), _d = V(), _p = V(), _f = V(), _u = V(), _b = V(), _g = V(), _h = V(), _t = V(), _fl = V(), _pl = V(), _q = Q(), _q2 = Q(), _q3 = Q(), _q4 = Q(), _R = Q(), _qs = [Q(), Q(), Q(), Q(), Q()], _mt = new THREE.Matrix4(), _x = V(), _y = V(), _z = V();
const basis = (f, p, out) => { _z.crossVectors(f, p); return out.setFromRotationMatrix(_mt.makeBasis(f, p, _z)); };
const orth = (v, d) => { v.addScaledVector(d, -v.dot(d)); const l = v.length(); if (l < 1e-4) { v.set(d.y, d.z, d.x); v.addScaledVector(d, -v.dot(d)); return v.normalize(); } return v.multiplyScalar(1 / l); };
const TILT = [[2, Y], [0, X], [1, Z]], NECK = [['neck01', .22], ['neck02', .30], ['head', 1]];
const THUMB = { L: ['finger1-1L', 'finger1-2L', 'finger1-3L'], R: ['finger1-1R', 'finger1-2R', 'finger1-3R'] }, OPPOSE = [[2.2, .5, 2.8], [2.8, -.6, 2.6], [2.2, -1.9, -.9]];   // directions of its three bones along the hand, to the index side, out of the palm
const JOINT = [1.05, 1.45, .75], SPINE = [['spine05', .10, .22], ['spine04', .14, .24], ['spine03', .20, .22], ['spine02', .26, .18], ['spine01', .30, .14]];

class Rig {
  constructor(w, G) {
    this.w = w; this.G = G; this.him = w.id === 'him'; this.C = new Float64Array(N); this.raw = new Float64Array(N); this.off = new Float64Array(N); this.base = new Float64Array(N); this.A = new Float64Array(N); this.src = null; this.t = 0; this.offT = 1; this.offD = 1; this.acts = []; this.on = 0; this.A1 = w.arm.a + w.arm.b; this.flT = 9; this.fl = V(); this.holdK = 0; this.tip = { R: V(), L: V() }; this.tipV = { R: V(), L: V() }; this.fore = { R: V(0, 0, 1), L: V(0, 0, 1) }; this.phi = { R: 1.35, L: 1.35 }; this.tw = { R: 0, L: 0 }; this.aimW = 0; this.lk = { yaw: 0, pitch: 0, w: 0 }; this.guardOn = this.blockOn = false; this.seat = this.knee = null; this.jobs = []; this.stayT = 0; this.sid = 0; this.eo = V(); this.hopSet = false; this.hip0 = w.hipY - .012;
    w.before = (_, dt) => this.before(dt); w.overlay = (_, dt, ly, lp) => this.overlay(dt, ly, lp); w.onReset = () => this.clear(); w.eyeDrop = 0; w.eyeOff = V();
    w.grip = (s, m) => this.grip(s, m); w.free = () => this.clear();
  }
  // whatever the body is in the middle of ends here and leaves nothing behind: waiting promises are let go, orders to the feet are off, a leap comes down (see before)
  abort() { const w = this.w; this.sid++; this.striking = false; this.knee = null; this.crossK = 0; w.steps = false; w.go = w.face = null; for (const s of 'LR') if (w.leg[s].planted) w.leg[s].order = null; }
  // the partner stays where he was sent, or where he is doing something, instead of trailing after the player at once
  keep(secs) { const w = this.w; if (!w.stay && w === this.G.other) { w.stay = KEEP; this.stayT = 0; } if (w.stay === KEEP) this.stayT = max(this.stayT, secs); }
  let() { if (this.w.stay === KEEP) this.w.stay = false; }
  clear() { this.leave(); this.abort(); this.play(null, .3); for (const a of this.acts) this.endAct(a); this.acts.length = 0; this.seat = null; this.guardOn = this.blockOn = false; for (const j of this.jobs.splice(0)) j.done(); this.w.pin = this.w.stance = null; this.w.hop = 0; for (const s of 'LR') this.w.leg[s].order = null; }
  // src: { f(C, t, rig), dur, at: [[t, fn, promise]], end() }: fills the channels; the jump from the pose before is faded out over 'blend' seconds
  play(src, blend = .35) { const old = this.src; if (old) { for (const e of old.at ?? []) if (e[2]) e[1](); old.at = null; old.quit?.(); } this.src = src; this.t = 0; this.fresh = blend; }
  before(dt) {
    const w = this.w, C = this.C, raw = this.raw; this.idle = 0; this.hopSet = false; for (let i = this.jobs.length - 1; i >= 0; i--) this.jobs[i]?.f(dt); if (w.stay === KEEP && !this.seat && !this.walk && (this.stayT -= dt) < 0) w.stay = false;
    this.t += dt; raw.fill(0); const s = this.src; this.lkW = 0; if (s) { while (s.at?.length && s.at[0][0] <= this.t) s.at.shift()[1](); if (this.src === s) s.f(raw, this.t, this, dt); }
    const P = this.base; for (const o of [R, L]) if (raw[o] < 1e-3) for (let i = 1; i < HAND; i++) raw[o + i] = P[o + i]; for (const o of [FL, FR]) { if (raw[o] < 1e-3) for (let i = 1; i < 7; i++) raw[o + i] = P[o + i]; if (raw[o + KW] < 1e-3) for (let i = 0; i < 3; i++) raw[o + KN + i] = P[o + KN + i]; }   // a hand that is let go fades where it is
    if (this.fresh !== undefined) { const O = this.off; for (let i = 0; i < N; i++) O[i] = P[i] - raw[i]; for (const o of [R, L]) if (P[o] < .02) for (let i = 1; i < HAND; i++) O[o + i] = 0; for (const o of [FL, FR]) { if (P[o] < .02) for (let i = 1; i < 7; i++) O[o + i] = 0; if (P[o + KW] < .02) for (let i = 0; i < 3; i++) O[o + KN + i] = 0; } this.offT = 0; this.offD = max(.05, this.fresh); this.fresh = undefined; }
    this.offT += dt; const k = 1 - ease5(this.offT / this.offD); for (let i = 0; i < N; i++) C[i] = P[i] = raw[i] + this.off[i] * k;
    if (s && this.src === s && s.dur && this.t >= s.dur) { const e = s.end; s.at = null; e ? e() : this.rest(); }
    // short acts on top
    for (let i = this.acts.length - 1; i >= 0; i--) { const a = this.acts[i]; a.t += dt; const e = a.env = ease(a.t / a.in) * (1 - ease((a.t - a.secs + a.out) / a.out)); this.A.fill(0); a.f(this.A, a.t, this, dt); this.over(C, this.A, e, a.trunk ?? 1); if (a.t >= a.secs) { this.acts.splice(i, 1); this.endAct(a); } }
    { const k = this.lkW, l = this.lk, q = this.lkT; if (k > 0 && l.w < .02) { l.yaw = q.yaw; l.pitch = q.pitch; } l.w = damp(l.w, k, 9, dt); if (l.w < .004) l.w = 0; if (k > 0) { l.yaw = damp(l.yaw, q.yaw, 12, dt); l.pitch = damp(l.pitch, q.pitch, 12, dt); } if ((this.fingT -= dt) < 0) for (const s of 'LR') this.fing[s].fill(0); }
    if (!this.hopSet && w.hop > 0) w.hop = max(0, w.hop - dt * 1.15);   // cut short in the air: down in a moment, not at once and not never
    if (this.G.mode === 'fight') this.spare(C);
    // a push: the body gives and swings back
    if (this.flT < 1.2) { this.flT += dt; const t = this.flT, k = this.flK * (exp(-5.5 * t) * sin(min(1, t * 9) * PI / 2) * cos(t * 6.5)), x = this.fl.x * k, z = this.fl.z * k; C[S] += z * .55; C[S + 1] -= x * .55; C[B + 3] += z * .16; C[B + 4] -= x * .16; C[B + 1] -= abs(k) * .05; C[HD] += z * .30; C[HD + 1] -= x * .3; C[B] += x * .06; C[B + 2] += z * .06; }
    this.on = 0; for (let i = 0; i < N; i++) if (abs(C[i]) > 1e-4) { this.on = 1; break; }
    const m = w.m, kk = w.pin ? 1 : w.k, bd = w.body; bd[0] = C[B] * kk * (1 - .75 * m); bd[1] = C[B + 1] * kk * (1 - .45 * m); bd[2] = C[B + 2] * kk * (1 - .75 * m); bd[3] = C[B + 3]; bd[4] = C[B + 4]; bd[5] = C[B + 5] * (1 - .5 * m);
    for (const q of 'LR') { const o = foot[q], l = w.leg[q]; l.ov.w = sat(C[o]); if (l.ov.w > 0) { l.ov.p.set(C[o + 1], C[o + 2], C[o + 3]); _q.setFromAxisAngle(Y, C[o + 5]); l.ov.q.copy(_q).multiply(_q2.setFromAxisAngle(X, C[o + 4])).multiply(_q2.setFromAxisAngle(Z, C[o + 6])); } l.pole.set(C[o + KN], C[o + KN + 1], C[o + KN + 2]); l.pw = sat(C[o + KW]); if (l.pw > 0 && l.pole.lengthSq() < 1e-6) l.pole.set(0, 0, 1); l.heel = C[o + HEEL] * (1 - m); }
  }
  // side by side, a blade never swings through the partner: where its sweep would reach her (him) it is drawn in and passes low in front or upright
  spare(C) {
    const w = this.w, m = this.mate?.w, g = sat(C[R + GRIP] * 2 - 1) * sat(C[R]) * (1 - (this.crossK ?? 0)); if (!m || g <= 0 || C[R + ABS] > .5) return; let x = m.pos.x - w.pos.x, z = m.pos.z - w.pos.z; const D = hypot(x, z); if (D > 2.1 || D < .05) return; const c = cos(w.yaw), s = sin(w.yaw), mx = (x * c - z * s) / D, mz = (z * c + x * s) / D;
    const o = R + F_, l = hypot(C[o], C[o + 1], C[o + 2]) || 1, a = (C[o] * mx + C[o + 2] * mz) / l, h = (C[R + 1] * mx + C[R + 3] * mz) * this.A1, need = max(h, h + .86 * a) - (D - SPARE.r), k = g * ramp(-SPARE.soft, .04, need); if (k <= 0) return;
    const out = max(0, a) * k * l, up = this.src?.key === 'block' ? .9 : ramp(.35, .8, abs(mz)); C[o] -= mx * out; const f = C[o + 2] - mz * out; C[o + 1] = mix(C[o + 1], max(abs(C[o + 1]), .8 * l), k * up * sat(a * 4)); C[o + 2] = mix(f, abs(f) + out * (1 - up) * .9, k); const q = k * max(0, h - .02) * .75 / this.A1; C[R + 1] -= mx * q; C[R + 3] -= mz * q; C[R + 3] += q * (1 - up) * .5;
  }
  // lays A over C with strength e; hands by weight, trunk added
  over(C, A, e, trunk) { for (let i = 0; i < AIM; i++) C[i] += A[i] * e * trunk; C[AIM] = max(C[AIM], A[AIM] * e); for (const o of [R, L]) { const a = A[o] * e; if (a < 1e-5) continue; const t = a / (a + C[o] * (1 - a)); for (let i = 1; i < HAND; i++) C[o + i] = mix(C[o + i], A[o + i], t); C[o] = a + C[o] * (1 - a); } for (const o of [FL, FR]) { const a = max(A[o], A[o + KW]) * e; if (a > 1e-5) for (let i = 0; i < 12; i++) C[o + i] = mix(C[o + i], A[o + i], C[o] < .01 && i > 0 && i < 7 ? 1 : a); if (A[o + HEEL]) C[o + HEEL] = max(C[o + HEEL], A[o + HEEL] * e); } }
  endAct(a) { a.done?.(); a.done = null; }
  rest(k = 1) { this.blockOn ? this.play(this.blockSrc(), .30 * k) : this.guardOn ? this.play(this.guardSrc(), .45 * k) : this.lower(.55 * k); }
  ready() { const w = this.w, on = this.guardOn || this.blockOn; if (!on) w.face = null; w.stance = on ? GUARD[w.id].stance : null; }

  // ---- lays the channels on the skeleton
  overlay(dt, lookYaw, lookPitch) {
    const w = this.w, C = this.C, b = w.b; const h = ease(this.holdK); if (!this.on && h < .001 && !this.lk.w) { w.eyeDrop = damp(w.eyeDrop, 0, 12, dt); this.eyes(dt); return; }
    // trunk, each vertebra turning in the frame of the one below
    w.mq(b.root, _R).multiply(_q.copy(w.base.root.q).premultiply(w.mq(b.root.parent, _q2)).invert());
    for (const [n, ky, kp] of SPINE) { if (!b[n]) continue; _q.setFromAxisAngle(_x.copy(Y).applyQuaternion(_R), C[S + 2] * ky); _q.premultiply(_q2.setFromAxisAngle(_x.copy(X).applyQuaternion(_R), C[S] * kp)); _q.premultiply(_q2.setFromAxisAngle(_x.copy(Z).applyQuaternion(_R), C[S + 1] * kp)); _q3.copy(_q); w.rotQ(b[n], _q3); _R.premultiply(_q3); }
    this.head(dt, lookYaw, lookPitch);
    w.mp(b.upperarm01L, _s); w.mp(b.upperarm01R, _e); this.ch = (this.ch ??= V()).addVectors(_s, _e).multiplyScalar(.5); this.chR = (this.chR ??= Q()).copy(_R);
    if (h > .001) this.reachHand(C, h);
    // the right hand first: the left one may follow it on the hilt
    this.limb('R', dt); this.limb('L', dt);
    w.eyeDrop = (w.mp(b.head, _s).y - w.headY + .022) * (this.on ? 1 : 0);   // how far the eyes have come down
    this.eyes(dt);
  }
  // and how far they have gone ahead or aside (body space, x to the left, z ahead) while sitting, lying and getting up: w.eyeOff, for the first-person camera
  eyes(dt) {
    const w = this.w, o = w.eyeOff, s = this.chR && this.seat; if (!s) { if (o.x || o.z) { o.multiplyScalar(exp(-12 * dt)); if (abs(o.x) + abs(o.z) < 1e-3) o.set(0, 0, 0); } return; }
    const h0 = this.hd0 ??= this.restP('head'), e0 = this.ey0 ??= this.restP('eyeL').add(this.restP('eyeR')).multiplyScalar(.5).sub(h0); _t.copy(e0).applyQuaternion(_q.identity().slerp(this.chR, 1 - sat(this.C[AIM]))); w.mp(w.b.head, _s).add(_t).sub(h0).sub(e0); _s.y = 0;
    if (s.u >= 1 && hypot(_s.x - o.x, _s.z - o.z) < .02) return; o.lerp(_s, 1 - exp(-16 * dt));   // breathing does not rock the view
  }
  restP(n) { const w = this.w, out = V(); for (let p = w.b[n]; p && p !== w.man; p = p.parent) { const r = w.base[p.name]; out.multiply(p.scale).applyQuaternion(r?.q ?? p.quaternion).add(r?.p ?? p.position); } return out; }
  head(dt, lookYaw, lookPitch) {
    const w = this.w, C = this.C, b = w.b, k = max(C[AIM], this.lk.w); if (k < .001 && abs(C[HD]) + abs(C[HD + 1]) + abs(C[HD + 2]) < 1e-4) return; const h = 1 - sat(k); if (h > 0) for (const [i, ax] of TILT) if (C[HD + i]) w.rotQ(b.head, _q3.setFromAxisAngle(_x.copy(ax).applyQuaternion(_R), C[HD + i] * h)); if (k < .001) return; let y = wrap(lookYaw - w.yaw), p = lookPitch; if (abs(y) > 2.3) y = 0; y = mix(clamp(y, -1.1, 1.1), this.lk.yaw, this.lk.w); p = mix(p, this.lk.pitch, this.lk.w); this.hy = damp(this.hy ?? y, y, 9, dt); this.hp = damp(this.hp ?? p, p, 9, dt);
    // what is left between the head as it is and the line of sight, shared by the neck
    w.mq(b.head, _q); _q4.copy(w.rest.headQ ??= this.restQ('head')).premultiply(_q2.setFromAxisAngle(X, this.hp + C[HD])).premultiply(_q2.setFromAxisAngle(Z, C[HD + 1])).premultiply(_q2.setFromAxisAngle(Y, this.hy + C[HD + 2])); _q3.copy(_q4).multiply(_q.invert()); if (_q3.w < 0) _q3.set(-_q3.x, -_q3.y, -_q3.z, -_q3.w); const a = 2 * Math.acos(min(1, _q3.w)); let q = k; if (a > 1.25) q *= 1.25 / a;
    for (const [n, f] of NECK) { const g = n === 'head' ? q : q * f; if (n === 'head') { w.mq(b.head, _q); _q3.copy(_q4).multiply(_q.invert()); if (_q3.w < 0) _q3.set(-_q3.x, -_q3.y, -_q3.z, -_q3.w); } _q2.identity().slerp(_q3, g); w.rotQ(b[n], _q2); }
  }
  restQ(n) { const w = this.w, q = w.base[n].q.clone(); for (let p = w.b[n].parent; p && p !== w.man; p = p.parent) q.premultiply(w.base[p.name]?.q ?? p.quaternion); return q; }
  palm(s, out) { const r = this.w.rest['hand' + s]; return out.copy(r.f).multiplyScalar(r.len * .80).addScaledVector(r.p, .030 * this.w.k); }   // from the wrist to the middle of the palm, rest frame

  limb(s, dt) {
    const w = this.w, C = this.C, o = side[s], W = sat(C[o]); if (W < .001) { this.phi[s] = damp(this.phi[s], 1.35, 6, dt); return; } const b = w.b, sg = s === 'L' ? 1 : -1, r = w.rest['hand' + s], up = b['upperarm01' + s], u2 = b['upperarm02' + s], lo = b['lowerarm01' + s], l2 = b['lowerarm02' + s], wr = b['wrist' + s], bones = (this.lb ??= {})[s] ??= [up, u2, lo, l2, wr]; for (let i = 0; i < 5; i++) _qs[i].copy(bones[i].quaternion);
    const A = this.A1, g = sat(C[o + GRIP]), abso = sat(C[o + ABS]); _p.set(C[o + 1], C[o + 2], C[o + 3]); const P = this['P' + s] ??= V(); _t.copy(_p).multiplyScalar(A).add(this.ch); P.copy(_t).lerp(_p, abso);
    if (this.world?.[s]?.k > 0) P.lerp(this.world[s].p, this.world[s].k);
    _fl.set(C[o + F_], C[o + F_ + 1], C[o + F_ + 2]); if (_fl.lengthSq() < 1e-4) _fl.set(0, 0, 1); _fl.normalize(); _pl.set(C[o + U_], C[o + U_ + 1], C[o + U_ + 2]);
    if (s === 'L' && g > 0 && this.bR) { _t.copy(this.PR).addScaledVector(this.bR, -.105 * w.k); P.lerp(_t, g); _fl.lerp(this.bR, g).normalize(); }   // the second hand sits under the first
    if (this.G.mode === 'fight') { // no hilt, hand or blade goes through one's own head
      const hc = w.mp(w.b.head, _s); hc.y += .07 * w.k; _d.copy(P).sub(hc); let q = g > .5 && s === 'R' ? clamp(-_d.dot(_fl), -.24, .8) : 0; _d.addScaledVector(_fl, q); const d = _d.length(), r0 = (q > .1 ? .150 : .185) * w.k; if (d < r0 && d > 1e-4) P.addScaledVector(_d, (r0 - d) / d); }
    // shoulder girdle goes with the reach
    w.mp(up, _s); _d.copy(P).sub(_s).multiplyScalar(1 / A); _q.copy(this.chR).invert(); _d.applyQuaternion(_q); const cl = 'clavicle' + s, raise = clamp(_d.y + .25, 0, 1.2) * .34, fwd = clamp(_d.z, -.6, 1) * .26 + clamp(-sg * _d.x, 0, .8) * .22; _qs[5] ??= Q(); w.add(cl, _x.copy(Z).applyQuaternion(this.chR), sg * raise * W); w.add(cl, _x.copy(Y).applyQuaternion(this.chR), -sg * fwd * W); const Sx = this.Sx ??= V(); w.mp(up, Sx);
    // ---- which way the hand is turned
    const Qh = this.Qh ??= Q(), hf = this.hf ??= V(), hp = this.hp_ ??= V(), WP = this.WP ??= V(); const free = 1 - g;
    if (g > 0) { // around a hilt: the blade is given; the wrist bends as little as it can and the edge leads the cut
      const F = this.fore[s], tv = this.tipV[s]; _t.copy(P).addScaledVector(_fl, .7); if (dt > 0) { _g.copy(_t).sub(this.tip[s]).multiplyScalar(1 / dt); if (_g.length() > 40) _g.set(0, 0, 0); tv.lerp(_g, 1 - exp(-22 * dt)); } this.tip[s].copy(_t);
      const sp = tv.length(); for (let it = 0; it < 2; it++) {
        _u.copy(F).addScaledVector(_fl, -F.dot(_fl)); if (it === 0) { const e = _pl.lengthSq() > .01 ? 1 : 0; _b.copy(tv).addScaledVector(_fl, -tv.dot(_fl)); const bl = _b.length(); if (bl > .01) _u.addScaledVector(_b, .55 * ramp(1.2, 5, sp) / bl); if (e) _u.addScaledVector(_pl, 1); } if (_u.lengthSq() < 1e-4) _u.set(0, -1, 0); _u.normalize(); orth(_u, _fl); if (it === 0 || !this.ue) (this.ue ??= V()).copy(_u); else _u.copy(this.ue);
        const th = Math.acos(clamp(F.dot(_fl), -1, 1)), phi = th - clamp(th - 1.25, -.62, .42); this.phiT = phi; hf.copy(_fl).multiplyScalar(cos(phi)).addScaledVector(_u, sin(phi)); _h.copy(_fl).multiplyScalar(sin(phi)).addScaledVector(_u, -cos(phi)); hp.crossVectors(_h, hf).multiplyScalar(-sg).normalize();
        WP.copy(P).addScaledVector(hf, -r.len * .80).addScaledVector(hp, -.030 * w.k); this.elbow(s, Sx, WP, C[o + SWIV], W); F.copy(WP).sub(this.E).normalize(); }
      this.phi[s] = mix(this.phi[s], this.phiT, W); if (s === 'R') (this.bR ??= V()).copy(_fl);
      basis(hf, hp, Qh).multiply(r.i).multiply(r.q);
    }
    if (free > 0) { orth(_pl, _fl); basis(_fl, _pl, _q3).multiply(r.i).multiply(r.q); if (g > 0) Qh.slerp(_q3, free); else Qh.copy(_q3); _q.copy(Qh).multiply(_q2.copy(r.q).invert()); WP.copy(P).sub(this.palm(s, _t).applyQuaternion(_q)); }
    this.elbow(s, Sx, WP, C[o + SWIV], W);
    // ---- upper arm, forearm (twisting along its length), hand
    const U = this.dU, E = this.pit; w.aim('upperarm01' + s, U, E, .45); w.aim('upperarm02' + s, U, E, 1); const D = this.dF, SF = _b.copy(U).multiplyScalar(-this.sb).addScaledVector(E, this.cb); orth(SF, D); w.aim('lowerarm01' + s, D, SF, 1); w.mq(lo, _q); _q2.copy(_q).multiply(_q3.copy(w.rest['lowerarm01' + s].q).invert()).multiply(r.q);   // the hand if the forearm did not twist
    _q3.copy(Qh).multiply(_q2.invert()); let tw = 2 * atan2(_q3.x * D.x + _q3.y * D.y + _q3.z * D.z, _q3.w); tw = wrap(tw); const mid = -.2 * sg; tw = wrap(tw - mid) + mid; tw = clamp(tw, mid - 2.3, mid + 2.3); this.tw[s] = abs(wrap(tw - this.tw[s])) > 2.5 ? tw : tw;
    w.rotQ(lo, _q3.setFromAxisAngle(D, tw * .28)); w.mq(l2, _q).premultiply(_q3.setFromAxisAngle(D, tw * .47)); w.setQ(l2, _q4.copy(_q)); w.setQ(wr, _q4.copy(Qh));
    if (W < 1) bones.forEach((q, i) => { _q.copy(q.quaternion); q.quaternion.copy(_qs[i]).slerp(_q, W); });
    this.fingers(s, W, C[o + CURL], g, C[o + TWO]);
  }
  elbow(s, Sx, WP, swiv) { // two-bone solution; fills dU, dF, pit
    const w = this.w, sg = s === 'L' ? 1 : -1, { a, b } = w.arm; _w.copy(WP).sub(Sx); let d = _w.length(); const lim = (a + b) * .995; if (d > lim) { _w.multiplyScalar(lim / d); d = lim; WP.copy(Sx).add(_w); } d = max(d, abs(a - b) + .05); _w.normalize(); _q.copy(this.chR).invert(); _d.copy(_w).applyQuaternion(_q); const upk = ramp(-.1, .9, _d.y), crossk = sat(-sg * _d.x);
    _g.set(sg * mix(.55, .95, upk) + sg * .25 * crossk, mix(-1, -.25, upk), mix(-.45, .55, upk)).applyQuaternion(this.chR); orth(_g, _w); if (swiv) _g.applyQuaternion(_q.setFromAxisAngle(_w, -sg * swiv)); const ca = clamp((a * a + d * d - b * b) / (2 * a * d), -1, 1), sa = sqrt(1 - ca * ca);
    const U = this.dU ??= V(), E = this.pit ??= V(), F = this.dF ??= V(), el = this.E ??= V(); U.copy(_w).multiplyScalar(ca).addScaledVector(_g, sa).normalize(); el.copy(Sx).addScaledVector(U, a); F.copy(WP).sub(el).normalize(); E.copy(_g).multiplyScalar(-1); orth(E, U); this.cb = clamp(F.dot(U), -1, 1); this.sb = sqrt(1 - this.cb * this.cb);
  }
  fingers(s, W, c, g, two) {
    const w = this.w, b = w.b, sg = s === 'L' ? 1 : -1, r = w.rest['hand' + s]; w.mq(b['wrist' + s], _q).multiply(_q2.copy(r.q).invert()); const kx = _h.crossVectors(r.f, r.p).applyQuaternion(_q);
    for (const f of '2345') { const spare = +f < 4 ? mix(c, .04, two) : mix(c, .95, two); for (let q = 1; q < 4; q++) { const n = `finger${f}-${q}${s}`, bn = b[n]; if (!bn) continue; _q3.copy(bn.quaternion); bn.quaternion.copy(w.base[n].q); w.rotQ(bn, _q4.setFromAxisAngle(kx, (spare + this.fing[s][+f - 2] * (q === 1 ? 1 : .35)) * JOINT[q - 1] * (g > .5 ? 1 + (+f - 2) * .05 : .92 + .04 * +f) * 1)); _q.copy(bn.quaternion); bn.quaternion.copy(_q3).slerp(_q, W); } }
    // the thumb: loose beside the palm, or, around a hilt (a handle, two folded fingers), over it and down on the middle finger
    const op = max(g > .5 ? ramp(.5, .9, g) : 0, two * .9, ramp(.4, .95, c) * .9), th = max(c, two * .8) * (1 - op); w.mq(b['wrist' + s], _q).multiply(_q2.copy(r.q).invert()); _fl.copy(r.f).applyQuaternion(_q); _pl.copy(r.p).applyQuaternion(_q); _u.copy(r.k).applyQuaternion(_q);
    for (let q = 1; q < 4; q++) { const n = THUMB[s][q - 1], bn = b[n], D = OPPOSE[q - 1]; if (!bn) continue; _q3.copy(bn.quaternion); bn.quaternion.copy(w.base[n].q); if (q === 1) { w.rotQ(bn, _q4.setFromAxisAngle(_fl, sg * th * .55)); w.rotQ(bn, _q4.setFromAxisAngle(kx, th * .35)); } else w.rotQ(bn, _q4.setFromAxisAngle(kx, th * (q === 2 ? .35 : .55)));
      if (op > 0) { _t.copy(Y).applyQuaternion(w.mq(bn, _q4)); _g.copy(_fl).multiplyScalar(D[0]).addScaledVector(_u, D[1]).addScaledVector(_pl, D[2]).normalize(); _q2.setFromUnitVectors(_t, _g); w.rotQ(bn, _q4.identity().slerp(_q2, op)); }
      _q.copy(bn.quaternion); bn.quaternion.copy(_q3).slerp(_q, W); }
  }
  // the hilt in the hand: origin in the palm, +Y along the blade, +Z where the edge looks, X the flat
  grip(s, m) {
    const w = this.w, r = w.rest['hand' + s], wr = w.b['wrist' + s], ph = this.phi[s]; wr.updateWorldMatrix(true, false); wr.matrixWorld.decompose(_p, _q, _t); w.man.getWorldQuaternion(_q3); _q.multiply(_q2.copy(r.q).invert()); // r.q is in body space, so this carries rest vectors to the world
    _x.copy(r.f).applyQuaternion(_q); _h.copy(r.k).applyQuaternion(_q); this.palm(s, _t).applyQuaternion(_q); _p.add(_t); _y.copy(_x).multiplyScalar(cos(ph)).addScaledVector(_h, sin(ph)); _z.copy(_x).multiplyScalar(sin(ph)).addScaledVector(_h, -cos(ph)); _x.crossVectors(_y, _z); return m.makeBasis(_x, _y, _z).setPosition(_p);
  }

  // ---- helpers for sources: world -> body space
  toBody(v, out) { const w = this.w, m = w.man.position; out.copy(v).sub(m); return out.applyAxisAngle(Y, -w.yaw); }
  toWorld(v, out) { return out.copy(v).applyAxisAngle(Y, this.w.yaw).add(this.w.man.position); }
  gaze(p, k = 1) { const w = this.w; this.toBody(p, _t); _t.y -= w.headY + (w.eyeDrop ?? 0) + .06; this.lkT ??= { yaw: 0, pitch: 0 }; this.lkT.yaw = clamp(atan2(_t.x, _t.z), -1.25, 1.25); this.lkT.pitch = clamp(-atan2(_t.y, hypot(_t.x, _t.z)), -.7, .85); if (abs(atan2(_t.x, _t.z)) > 2.4) k = 0; this.lkW = max(this.lkW, k); }
  order(s, x, z, yaw, dur = .35, lift) { const l = this.w.leg[s]; if (!l.planted) { const u = min(1, l.w) ** 1.5, e = clamp(u - sin(2 * PI * u) / (2 * PI) * .72, 0, 1); if (e < .7) { l.from.x = (l.pos.x - e * x) / (1 - e); l.from.z = (l.pos.z - e * z) / (1 - e); } } l.order = { x, z, yaw, dur, lift }; }   // a foot in the air bends its way to the new place
  job(f, secs) { return new Promise(done => { const j = { t: 0, done: () => { const i = this.jobs.indexOf(j); if (i >= 0) this.jobs.splice(i, 1); done(); }, f: dt => { j.t += dt; if (f(dt, j.t) || j.t > secs) j.done(); } }; this.jobs.push(j); }); }

  // nobody moves this body any more (a scene was cut short): whoever waits for it is let go
  flush() { this.idle = 0; for (const j of this.jobs.splice(0)) j.done(); for (const a of this.acts.splice(0)) this.endAct(a); const s = this.seat; if (s) { s.u = s.dir > 0 ? 1 : 0; s.done(); } else if (this.src?.at?.length || this.striking || this.knee) { this.abort(); this.play(null, .4); } }
  // out of a seat at once (a fight starts), and whatever was still on its way to one is off
  leave() { this.sitId = (this.sitId ?? 0) + 1; if (this.walk) { this.walk(); this.walk = null; this.w.go = null; } const s = this.seat; this.seat = null; this.turning = 0; if (s) s.done(); this.w.pin = null; this.let(); }

  // ---- blade down: in a pause of the fight the sword hangs beside the leg, point ahead of the foot and clear of the partner. Once it has gone from the hand, the arm falls back by itself
  lower(blend) { if (this.G.mode !== 'fight' || !this.armed()) return this.play(null, blend); let e = 1; const h = this.him; this.play({ key: 'lower', f: (C, t, _, dt) => { e = clamp(e + (this.armed() ? 4 : -2.2) * dt, 0, 1); if (e > 0) hand(C, 'R', ease(e), v3(h ? -.36 : -.38, -.93 + .006 * sin(t * 1.6), .20), v3(-.20, -.80, .57), v3(0, 0, 0), 1, 1, .12); } }, blend); }

  // ---- standing ready
  guardSrc() { const g = GUARD[this.w.id]; return { key: 'guard', f: (C, t) => { fill(C, g); const br = sin(t * 1.9), q = 1 - this.w.m; C[B + 1] += .006 * br * q; C[R + 2] += .018 * br; C[R + 1] += .012 * sin(t * .95) * q; C[R + F_] += .03 * sin(t * .8); C[B] += .010 * sin(t * .7) * q; C[S] += .012 * br; if (!this.him) { C[L + 2] += .03 * sin(t * 1.3); C[L + 1] += .02 * sin(t * .9 + 1); } } }; }
  guard(on) { const w = this.w; if (this.seat || on) this.leave(); this.guardOn = on; this.blockOn = false; if (this.striking) { if (on) return; this.abort(); } else if (this.knee) this.abort(); this.ready(); this.rest(1.1); }

  // ---- a cut: run in if need be, then the key table with root motion, feet and aim
  async strike(kind, tgt, opt = {}) {
    const w = this.w, def = CUTS[w.id][kind] ?? CUTS[w.id].slash; def.cv ??= curves(def.keys); const T = V(), aim = () => { tgt ? tgt(T) : T.set(w.pos.x + sin(this.y0 ?? w.yaw) * 1.5, w.pos.y + 1.35, w.pos.z + cos(this.y0 ?? w.yaw) * 1.5); if (tgt && this.mate) {   /* side by side they go for its near side, not both for the middle */ const m = this.mate.w, mx = (w.pos.x + m.pos.x) / 2, mz = (w.pos.z + m.pos.z) / 2, y = atan2(T.x - mx, T.z - mz), l = clamp((w.pos.x - mx) * cos(y) - (w.pos.z - mz) * sin(y), -.5, .5) * (def.cross ? .85 : hypot(m.pos.x - w.pos.x, m.pos.z - w.pos.z) < 1.9 ? .3 : 0); T.x += cos(y) * l; T.z -= sin(y) * l; } return T; }; const reach = REACH[w.id] * (def.reach ?? 1); this.leave(); this.abort(); const id = this.sid; this.y0 = undefined; w.stance ??= GUARD[w.id].stance; this.striking = true; const off = { done: Promise.resolve(), cut: true };
    if (!this.src || this.src.key !== 'guard') this.play(this.guardSrc(), .2); const far = () => hypot(aim().x - w.pos.x, T.z - w.pos.z) - reach - def.go[2] - .22;
    if (far() > 0 && tgt) { w.face = null; await this.job(() => { if (this.sid !== id) return true; aim(); const x = T.x - w.pos.x, z = T.z - w.pos.z, d = hypot(x, z) || 1; w.go = { x: x / d, z: z / d, run: true }; this.gaze(T); return far() <= .12; }, 1.3); if (this.sid !== id) return off; }
    if (opt.sync) { w.go = { x: 0, z: 0 }; w.face = atan2(T.x - w.pos.x, T.z - w.pos.z); await opt.sync(); if (this.sid !== id) return off; }
    aim(); const y0 = this.y0 = atan2(T.x - w.pos.x, T.z - w.pos.z), dist = hypot(T.x - w.pos.x, T.z - w.pos.z), go = clamp(dist - reach, -.30, def.go[2] + .36), sx = sin(y0), sz = cos(y0), ox = w.pos.x, oz = w.pos.z, k = w.k, extra = go - def.go[2], yaw1 = w.yaw; let gone = 0;
    w.go = { x: 0, z: 0 }; w.face = y0; w.steps = true; this.striking = true; const feet = def.feet.map(f => [f[0], () => { const [, s, x, z, yw, dur, lift] = f, zz = z * k + extra * ramp(def.go[0], def.go[1], f[0] + dur); this.order(s, ox + cos(y0) * x * k + sx * zz, oz - sin(y0) * x * k + sz * zz, y0 + yw, dur, lift); }]);
    let hitDone, endDone; const hit = new Promise(r => hitDone = r), done = new Promise(r => endDone = r), T0 = def.turn;
    const f = (C, t) => {
      fill(C, GUARD[w.id], true); C[AIM] = 1; sample(def.cv, t, C); aim(); this.gaze(T, T0 ? 1 - bell(T0[0], T0[1], t) : 1);
      const e = go * ease5((t - def.go[0]) / (def.go[1] - def.go[0]) * .93), d = e - gone; gone = e; w.drive.x += sx * d; w.drive.z += sz * d;
      if (T0) { w.face = t < T0[1] ? null : y0; if (t < T0[1]) w.yaw = wrap(yaw1 + (wrap(y0 - yaw1) + T0[2] * 2 * PI) * ease((t - T0[0]) / (T0[1] - T0[0]))); }
      this.hopSet = true; w.hop = def.air ? def.air[2] * 4 * sat((t - def.air[0]) / (def.air[1] - def.air[0])) * (1 - sat((t - def.air[0]) / (def.air[1] - def.air[0]))) : 0;
      const el = clamp(atan2(T.y - (w.pos.y + w.shY - .10), reach - .1), -.75, .6), q = el * ramp(def.hit - .26, def.hit - .04, t) * (1 - ramp(def.hit + .10, def.hit + .42, t)); if (abs(q) > 1e-3) { const c = cos(q), s = sin(q); for (const o of [R + P_, R + F_]) { const y = C[o + 1], z = C[o + 2]; C[o + 1] = y * c + z * s; C[o + 2] = z * c - y * s; } C[S] -= q * .35; }
      if (def.cross) this.cross(C, this.crossK = ramp(.06, .30, t) * (1 - ramp(.50, .72, t)), t, y0); };
    let stopped = false, landed = false; const stop = () => { if (stopped) return; stopped = true; endDone(); if (this.sid !== id) return; const y = w.face; this.abort(); w.face = y; this.ready(); };
    this.play({ f, hit: def.hit, dur: def.end, at: [...feet, [def.hit, () => { landed = this.sid === id; hitDone(); }, 1]].sort((a, b) => a[0] - b[0]), end: () => { stop(); this.rest(); }, quit: stop }, def.keys[0].t); await hit; return { done, cut: !landed };   // cut: it was broken off before the blade got there
  }

  // the two blades meet above and between them
  cross(C, k, t, y0) { const w = this.w, m = this.mate?.w; if (k < .001 || !m || !this.ch) return; const dx = m.pos.x - w.pos.x, dz = m.pos.z - w.pos.z, d = hypot(dx, dz); if (d > 1.9 || d < .3) return; const ring = .012 * sin(max(0, t - .32) * 90) * exp(-9 * max(0, t - .32));
    _t.set((w.pos.x + m.pos.x) / 2 + sin(y0) * .30, (w.man.position.y + w.shY + m.man.position.y + m.shY) / 2 + .56 + ring, (w.pos.z + m.pos.z) / 2 + cos(y0) * .30); this.toBody(_t, _t); _p.set(dx, 0, dz).applyAxisAngle(Y, -w.yaw).normalize(); _p.set(_p.x * .60, .78, .16).normalize(); _t.addScaledVector(_p, -.52).sub(this.ch).multiplyScalar(1 / this.A1); C[R + 1] = mix(C[R + 1], _t.x, k); C[R + 2] = mix(C[R + 2], _t.y, k); C[R + 3] = mix(C[R + 3], _t.z, k); C[R + F_] = mix(C[R + F_], _p.x, k); C[R + F_ + 1] = mix(C[R + F_ + 1], _p.y, k); C[R + F_ + 2] = mix(C[R + F_ + 2], _p.z, k); }

  // ---- one-off tables (magic) and held poses (block, kneel)
  table(def, { tgt, blend = .25, tilt = [], face = true } = {}) {
    const w = this.w; def.cv ??= curves(def.keys); const T = V(), aim = () => { tgt ? tgt(T) : T.set(w.pos.x + sin(w.yaw) * 2, w.pos.y + 1.4, w.pos.z + cos(w.yaw) * 2); return T; }, id = (this.leave(), this.abort(), this.sid); aim(); const y0 = atan2(T.x - w.pos.x, T.z - w.pos.z); w.go = { x: 0, z: 0 }; if (face) w.face = y0; w.steps = true; w.stance ??= GUARD[w.id].stance; this.striking = true;
    const ox = w.pos.x, oz = w.pos.z, k = w.k, feet = (def.feet ?? []).map(([t, s, x, z, yw, dur, lift]) => [t, () => this.order(s, ox + (cos(y0) * x + sin(y0) * z) * k, oz + (cos(y0) * z - sin(y0) * x) * k, y0 + yw, dur, lift)]);
    let hitDone, endDone, stopped = false; const hit = new Promise(r => hitDone = r), done = new Promise(r => endDone = r); let landed = false; const stop = () => { if (stopped) return; stopped = true; endDone(); if (this.sid !== id) return; const y = w.face; this.abort(); w.face = y; this.ready(); };
    this.play({ hit: def.hit, dur: def.end, at: [...feet, [def.hit, () => { landed = this.sid === id; hitDone(); }, 1]].sort((a, b) => a[0] - b[0]), end: () => { stop(); this.rest(); }, quit: stop, f: (C, t) => { C[AIM] = 1; sample(def.cv, t, C); this.gaze(aim()); const el = clamp(atan2(T.y - (w.pos.y + w.shY - .1), hypot(T.x - w.pos.x, T.z - w.pos.z)), -.7, .7) * ramp(def.hit - .25, def.hit, t) * (1 - ramp(def.end - .4, def.end, t)); if (abs(el) > .01) { const c = cos(el), s = sin(el); for (const o of tilt) { const y = C[o + 1], z = C[o + 2]; C[o + 1] = y * c + z * s; C[o + 2] = z * c - y * s; } } } }, blend);
    return hit.then(() => ({ done, cut: !landed }));
  }
  cast(tgt) { return this.table(CAST[this.w.id], { tgt, tilt: [L + P_, L + F_, L + U_] }); }
  // a guard is there at once: a cut that has not landed is broken off, one that has loses its follow-through
  block(on) { const w = this.w, was = this.blockOn; this.blockOn = on; if (!on) { if (!this.striking && was) { this.ready(); this.rest(); } return; } if (was && !this.striking && this.src?.key === 'block') return; const late = this.striking && this.t > (this.src?.hit ?? 9), y = w.face, busy = this.striking; if (this.seat) this.leave(); if (busy || this.knee) { this.abort(); w.face = y; } this.ready(); this.play(this.blockSrc(), busy && !late ? .12 : .16); }
  blockSrc() { return { key: 'block', f: (C, t) => { fill(C, BLOCK[this.w.id]); C[B + 1] += .008 * sin(t * 2.4); C[S] += .015 * sin(t * 2.4); C[R + 2] += .01 * sin(t * 3.1); } }; }
  flinch(dir) { const w = this.w; if (typeof dir === 'number') _t.set(sin(dir), 0, cos(dir)); else if (dir) _t.set(dir.x || 0, 0, dir.z || 0); else _t.set(-sin(w.yaw), 0, -cos(w.yaw)); const l = _t.length() || 1; _t.multiplyScalar(1 / l).applyAxisAngle(Y, -w.yaw); this.fl.copy(_t); this.flT = 0; this.flK = clamp(l, .6, 1.3);
    if (!w.pin && w.speed < .4 && !this.striking && this.G.mode === 'fight') { const x = _t.x, z = _t.z, y = w.yaw, bx = cos(y) * x + sin(y) * z, bz = cos(y) * z - sin(y) * x; this.job((dt, t) => { const k = .38 * (ease(t / .4) - ease((t - dt) / .4)); w.drive.x += bx * k; w.drive.z += bz * k; return t >= .4; }, .5); } return this.G.wait(.45); }
  kneel() {
    const w = this.w, him = this.him; if (this.seat) return Promise.resolve(); if (this.knee && this.knee.dir > 0) return this.knee.down; this.guardOn = this.blockOn = false; this.leave(); this.abort(); w.go = { x: 0, z: 0 }; w.steps = true; const y = w.yaw, k = w.k, ox = w.pos.x, oz = w.pos.z, at = (s, x, z, yw, d) => this.order(s, ox + (cos(y) * x + sin(y) * z) * k, oz + (cos(y) * z - sin(y) * x) * k, y + yw, d, .05), a = w.leg.L.a, drop = a + .055 * k - this.hip0;
    let done; const p = new Promise(r => done = r), sword = this.armed(), n = this.knee = { t: 0, dir: 1, down: p, up: null };
    const src = { at: [[.02, () => at('L', .13, .30, .12, .30)], [.24, () => at('R', -.12, -.30, -.10, .34)], [1.05, done, 1]], quit: () => { done(); n.up?.(); if (this.knee === n) this.abort(); }, f: (C, T, _, dt) => { n.t = clamp(n.t + dt * (n.dir > 0 ? 1 : -1.45), 0, 1.05); const t = n.t; if (n.dir < 0 && t <= 0) { src.dur = .001; src.end = () => { this.abort(); this.ready(); this.rest(.8); }; } const u = ease5(t / 1.0), br = sin(T * 1.5); C[AIM] = .8; C[HD] = .30 * u + .02 * br; C[B + 1] = drop * u / k; C[B + 2] = .02 * u; C[B + 3] = .04 * u; C[S] = (.20 + .02 * br) * u + .3 * bell(0, 1, t); C[S + 2] = -.10 * u;
      // the right knee and the ball of the right foot on the ground
      const o = FR; C[o] = ramp(.55, .95, t); set3(C, o + 1, -.11 * k, .105 * k, (-.44 + .02) * k); C[o + 4] = 1.12; C[o + 5] = 0; C[o + KW] = .9 * u; set3(C, o + KN, -.15, -.3, 1); C[FL + KW] = .8 * u; set3(C, FL + KN, .18, .4, 1);
      const e = ramp(.15, .8, t); if (sword) hand(C, 'R', e, v3(-.42, -.42, .50), v3(.08, -.97, .22), v3(0, 0, 0), 1, 1, .15); else hand(C, 'R', e, v3(-.16 * k, w.leg.R.ankle + .20 * k + .22, .12 * k), v3(.1, -.55, .8), v3(0, -.8, -.5), .22, 0, .1, 1); hand(C, 'L', e, v3(.15 * k, (w.leg.L.b + .16) * 1.0, .30 * k), v3(-.15, -.35, .92), v3(0, -.95, -.3), .28, 0, .15, 1); } }; this.play(src, .3); return p;
  }
  armed() { const a = this.G.arms; return a?.held ? !!a.held(this.w) : this.guardOn || !!this.w.sw; }

  // ---- sitting and lying: one pose with a progress u; standing up runs it backwards
  async sit(o) {
    if (!isFinite(o.x + o.z)) return; const id = this.sitId = (this.sitId ?? 0) + 1, w = this.w, G = this.G, style = o.style ?? 'chair', yaw = o.yaw ?? w.yaw, k = w.k, H = V(o.x, o.y ?? w.pos.y, o.z); if (this.seat && hypot(this.seat.H.x - H.x, this.seat.H.z - H.z) > .35) await this.stand(); if (this.striking || this.guardOn || this.blockOn) this.guard(false); else if (this.knee) await this.stand(); this.turning = 1; 
    const fx = sin(yaw), fz = cos(yaw), fy = this.seat?.fy ?? w.pos.y, s = { H, yaw, style, u: 0, dir: 1, fy }, hipY = s.hipY = max(H.y - fy, 0) + { chair: .098, lounge: .092, floor: .068, lie: .150 }[style] * k, kneeY = w.leg.L.b + w.leg.L.ankle, a = w.leg.L.a, F = style === 'floor' ? .20 * k : sqrt(max(.035, a * a - (kneeY - hipY) ** 2)) + (style === 'lounge' ? .16 : .015) * k;
    let q; if (style === 'lie') { const rx = fz, rz = -fx, sd = (w.pos.x - H.x) * rx + (w.pos.z - H.z) * rz; s.sd = sd < 0 ? -1 : 1; const reach = clamp(abs(sd), .62, 1.0); s.E = V(H.x + rx * s.sd * .30, 0, H.z + rz * s.sd * .30); s.yE = yaw + s.sd * PI / 2; q = { x: H.x + rx * s.sd * reach, z: H.z + rz * s.sd * reach, yaw: s.yE }; } else q = { x: H.x + fx * F, z: H.z + fz * F, yaw };
    if (!this.seat && (hypot(w.pos.x - q.x, w.pos.z - q.z) > .16 || abs(wrap(q.yaw - w.yaw)) > .5)) await this.walkTo(q.x, q.z, q.yaw, { secs: 2.6, near: .10 }); if (this.sitId !== id) return; const from = this.seat; s.P0 = from ? from.P0 : V(w.pos.x, 0, w.pos.z); if (style === 'lie') { const dx = H.x - w.pos.x, dz = H.z - w.pos.z, d = hypot(dx, dz) || 1, m = min(d, .40 * k) / d; s.E.set(w.pos.x + dx * m, 0, w.pos.z + dz * m); } s.y0 = from ? from.y0 : w.yaw; s.F = F; s.dur = { chair: 1.15, lounge: 1.35, floor: 1.6, lie: 2.3 }[style]; this.keep(1); this.seat = s; w.go = w.face = null; w.stance = null;
    // where the feet belong: under the knees
    if (style !== 'lie') for (const [n, sg, d] of [['L', 1, .02], ['R', -1, .22]]) { const wide = style === 'floor' ? -.05 : style === 'lounge' ? .13 : .115, out = style === 'floor' ? (sg > 0 ? .13 : .02) * k : 0, x = H.x + fx * (F + out) + fz * sg * wide * k, z = H.z + fz * (F + out) - fx * sg * wide * k, l = w.leg[n]; if (hypot(l.pos.x - x, l.pos.z - z) > .05) this.order(n, x, z, yaw + sg * (style === 'floor' ? -.35 : .12), .34, .045), l.order.wait = d; }
    let done; const p = new Promise(r => done = r); s.done = done; if (from) s.u = 1; this.play({ quit: () => { s.done(); w.pin = null; }, f: (C, t, _, dt) => { if (this.seat !== s) return; s.t = (s.t ?? 0) + dt; s.u = sat(s.u + s.dir * dt / s.dur); this[style === 'lie' ? 'lying' : 'sitting'](C, s); if (s.dir > 0 ? s.u >= 1 : s.u <= 0) { s.done(); } } }, from ? .7 : .18); if (from) this.G.wait(.7).then(done); await p;
  }
  async stand() {
    const w = this.w, s = this.seat; if (this.knee) { const n = this.knee; if (n.dir > 0) { n.dir = -1; n.rise = new Promise(r => n.up = r); } return n.rise; } if (!s) { if (this.walk) { this.leave(); if (!this.guardOn) this.w.face = null; } if (!this.guardOn && !this.striking && this.src) this.play(null, .5), w.stance = null, w.go = null, w.steps = false; return; } s.done(); if (s.dir > 0) { s.dir = -1; s.dur *= .88; s.up = new Promise(r => s.done = r); this.turning = 1; } await s.up; if (this.seat !== s) return; this.seat = null; w.pin = null; this.play(null, .4); this.let(); this.turning = 0; w.yaw = s.y0;
  }
  sitting(C, s) {
    const w = this.w, k = w.k, u = s.u, st = s.style, down = s.dir < 0 ? 1.15 : 1, fx = sin(s.yaw), fz = cos(s.yaw), floorS = st === 'floor', lounge = st === 'lounge', br = sin(w.time * 1.35), hipBase = this.hip0; this.lkW = max(this.lkW, 0);
    const eh = ease(u / .88), ev = ease5((u - .08) / .92), lean = bell(0, 1.12, u), hx = mix((s.P0.x - s.H.x) * fx + (s.P0.z - s.H.z) * fz, 0, eh), Pf = (lounge ? -.13 : .045) * k, e = ease(u), px = mix(s.P0.x, s.H.x + fx * Pf, e), pz = mix(s.P0.z, s.H.z + fz * Pf, e), pf = (px - s.H.x) * fx + (pz - s.H.z) * fz;
    const pin = w.pin ??= {}; pin.x = px; pin.z = pz; pin.yaw = s.y0 + wrap(s.yaw - s.y0) * ease(u * 1.6); pin.y = s.fy; C[AIM] = .85 * ramp(0, .3, u);
    C[B + 1] = (s.hipY - hipBase) * ev; C[B + 2] = hx - pf; C[B + 3] = .34 * lean + (lounge ? -.30 : floorS ? .02 : -.10) * ev; C[S] = (.62 * down) * lean + (lounge ? -.22 : floorS ? .08 : .10) * ev + .014 * br * ev; C[HD] = (lounge ? .10 : 0) * ev;
    const hY = s.hipY, t = ramp(.42, 1, u);
    if (floorS) { // legs crossed, knees out to the sides
      const c = ramp(.45, .98, u), o = [FL, FR]; for (const i of [0, 1]) { const sg = i ? -1 : 1, q = o[i], near = i ? .20 : .33; C[q] = c; set3(C, q + 1, -sg * .115 * k - pf * 0, .062 * k + s.H.y - s.fy, near * k - pf); C[q + 4] = .55; C[q + 5] = -sg * 1.15; C[q + 6] = sg * .75; C[q + KW] = ramp(.10, .7, u); set3(C, q + KN, sg * 1.0, .10, .42); }
      for (const [n, sg] of SD) hand(C, n, ramp(.55, 1, u), v3(sg * .30 * k, .235 * k + s.H.y - s.fy, .19 * k - pf), v3(sg * .25, -.42, .87), v3(-sg * .15, -.9, -.4), .30, 0, .25, 1);
    } else {
      const kz = s.F - pf, knee = w.leg.L.b + w.leg.L.ankle; C[FL + KW] = C[FR + KW] = .55 * ev; set3(C, FL + KN, .16, .3, 1); set3(C, FR + KN, -.16, .3, 1);
      const ty = mix(hY, knee, .62) + (this.him ? .088 : .112) * k, tz = (lounge ? .24 : .27) * k - pf;
      hand(C, 'R', t, v3(-.125 * k, ty, tz), v3(.18, -.12, .97), v3(0, -.98, -.12), .26, 0, .28, 1);
      if (lounge) hand(C, 'L', t, v3(.02 * k, hY + .17 * k, .135 * k - pf), v3(-.95, -.18, .12), v3(-.1, .05, -1), .30, 0, .1, 1); else hand(C, 'L', t, v3(.125 * k, ty, tz + .02), v3(-.18, -.12, .97), v3(0, -.98, -.12), .26, 0, .28, 1);
    }
  }
  lying(C, s) {
    const w = this.w, k = w.k, u = s.u, fx = sin(s.yaw), fz = cos(s.yaw), top = s.H.y - s.fy, u1 = sat(u / .42), u2 = sat((u - .36) / .64), hipBase = this.hip0, br = sin(w.time * 1.2), W = this.wk ??= V();
    const e1 = ease(u1), v1 = ease5((u1 - .06) / .94), tr = ease(u2), swing = ease(u2 / .72), back = ease5((u2 - .12) / .88), lean = bell(0, 1.05, u1) * (1 - back), sitY = top + .10 * k;
    const yaw = s.y0 + wrap(s.yE - s.y0) * ease(u1 * 2) + wrap(s.yaw - s.yE) * swing, sy = sin(yaw), cy = cos(yaw);
    // hips in the world, then the head's place, then what is left as an offset of the pelvis
    const hx = mix(mix(s.P0.x, s.E.x, e1), s.H.x, tr), hz = mix(mix(s.P0.z, s.E.z, e1), s.H.z, tr), bp = .34 * lean - 1.50 * back, hy = mix(mix(hipBase, sitY, v1), top + .088 * k, back) + .066 * k * sin(bp), hb = .60 * k * back + (-.045 * v1 * (1 - back)); const px = hx - sy * hb, pz = hz - cy * hb;
    const pin = w.pin ??= {}; pin.x = px; pin.z = pz; pin.yaw = yaw; pin.y = s.fy; C[AIM] = .8 * (1 - back); C[B + 1] = hy - hipBase; C[B + 2] = hb + .066 * k * (1 - cos(bp)); C[B + 3] = bp; C[S] = .55 * lean + .30 * bell(.0, 1, u2) + .012 * br; C[S + 2] = 0; C[HD] = .16 * back; this.lkW = 0;
    for (const [n, sg] of SD) { const q = foot[n], l = w.leg[n], late = n === (s.sd > 0 ? 'L' : 'R') ? .10 : 0, g0 = ease((u2 - late) / .78), g = ease((g0 - .22) / .78), bent = n === 'R' ? .13 : 0; // from the floor, up over the edge, to the far end
      W.set(mix(l.pos.x, s.H.x + fx * (.84 - bent) * k + fz * sg * .10 * k, g) - px, 0, mix(l.pos.z, s.H.z + fz * (.84 - bent) * k - fx * sg * .10 * k, g) - pz).applyAxisAngle(Y, -yaw); const y = mix(l.ankle, top + .075 * k, ease(g0 * 1.7)) + .18 * sin(PI * g0 ** .7); C[q] = u2 > 0 ? 1 : 0; set3(C, q + 1, W.x, y, W.z); C[q + 4] = -.95 * ease(g * 1.2) - .1 * g; C[q + 5] = sg * .28 * g; C[q + 6] = 0; C[q + KW] = max(ease(u2 * 3), .4 * v1); set3(C, q + KN, sg * .22, 1, .5); }
    hand(C, 'L', ramp(.72, 1, u), v3(.03 * k, top + .215 * k + .006 * br, hb - .17 * k), v3(-.93, .05, .15), v3(0, -1, 0), .22, 0, .1, 1);
  }

  // ---- walking to a place, around what stands in the way
  walkTo(x, z, yaw, { secs = 6, near = .10, run = false } = {}) {
    const w = this.w, G = this.G; if (!isFinite(x + z)) return Promise.resolve(); this.walk?.(); if (this.seat || this.knee) { return this.stand().then(() => this.walkTo(x, z, yaw, { secs, near, run })); } const way = route(G, w.pos, x, z); let i = 0, best = 1e9, still = 0, stop = false; this.walk = () => { stop = true; }; if (G.mode !== 'fight') this.keep(1.5);
    const last = () => i >= way.length - 1; w.stance = this.guardOn ? w.stance : null; const own = () => !stop && !this.striking;
    return this.job((dt, t) => { if (!own()) return true; const q = way[i], dx = q.x - w.pos.x, dz = q.z - w.pos.z, d = hypot(dx, dz), D = hypot(x - w.pos.x, z - w.pos.z); if (!last()) { if (d < .28) i++; } else if (d < near) return true; if (D < best - .02) { best = D; still = 0; } else still += dt; if (still > .9 && D < 1 || still > 1.8) return true;
      const s = last() ? clamp(d * 1.9, .24, .74) : .74; w.go = { x: dx / (d || 1) * s, z: dz / (d || 1) * s, run }; w.face = D < .5 && yaw !== undefined ? yaw : null; return false; }, secs)
      .then(() => { if (stop) return; w.go = { x: 0, z: 0 }; w.face = yaw ?? null; return this.job((dt, t) => { if (!own()) return true; const dx = x - w.pos.x, dz = z - w.pos.z, d = hypot(dx, dz); if (d > .004 && d < .3) { const m = min(d, dt * .28); w.drive.x += dx / d * m; w.drive.z += dz / d * m; } return t > .12 && (yaw === undefined || abs(wrap(w.yaw - yaw)) < .07) && (d < .03 || d > .3 || t > .5); }, 1.0); })
      .then(() => { if (stop) return; this.walk = null; w.go = null; if (!this.guardOn) w.face = null; });
  }

  // ---- small everyday doings, laid over whatever the body is at (standing, walking, sitting)
  act(name, { target, secs, mate } = {}) {
    const w = this.w, def = ACTS[name]; if (!def) return Promise.resolve(); secs ??= def.secs ?? 2; const tgt = point(target); let from = null;
    for (const a of this.acts) if (a.t < a.secs - a.out) a.secs = a.t + (a.out = min(a.out, .35));   // the one before lets go
    if (this.G.mode !== 'fight' && !def.stroll && w.speed < .25 && !w.follow) this.keep(secs + .2);
    const a = { name, t: 0, secs, in: min(def.in ?? .35, secs * .4), out: min(def.out ?? .4, secs * .4), s: {}, trunk: 1, tgt, mate }; const T = V(), seated = !!this.seat || !!w.pin;
    if (tgt) { tgt(T); const dx = T.x - w.pos.x, dz = T.z - w.pos.z, d = hypot(dx, dz), y = atan2(dx, dz), near = def.near;
      if (!seated && !this.striking && near && d > .05) { const far = d - near * this.A1 - .05, on = this.G.mode !== 'fight'; if (far > .10 && far < 2.2 && on) { const st = min(far, 1.4); a.secs += a.lag = min(.8, st * .8); this.walkTo(w.pos.x + dx / d * st, w.pos.z + dz / d * st, y, { secs: st * 1.1 + .6, near: .05 }); } else if (abs(wrap(y - w.yaw)) > .22 && w.speed < .3) { this.job((dt, t) => { w.face = y; if (!w.go) w.go = { x: 0, z: 0 }; return a.t >= a.secs - a.out; }, a.secs + .5).then(() => { w.go = null; if (!this.guardOn) w.face = null; }); } } }
    a.f = (A, t, rig, dt) => def.f(A, t, rig, a, dt); return new Promise(r => { a.done = () => { def.end?.(this, a); r(); }; this.acts.push(a); });
  }
  // the nearer hand of each meets the other's
  reachHand(C, h) {
    const w = this.w, o = this.mate, p = this.holdP, s = this.holdS; if (!o || !s) return; const q = side[s], sg = s === 'L' ? 1 : -1; this.toBody(p, _t); const x = _t.x - sg * .020 * w.k, f = this.him ? .10 : -.02; hand(HOLD, s, 1, v3(x, _t.y, _t.z), v3(sg * .34, -.93, .10 + f), v3(-sg * 0, .05, 0), .42, 0, 0, 1); HOLD[q + U_] = sg; const c0 = C[q]; for (let i = 1; i < HAND; i++) C[q + i] = c0 < .02 ? HOLD[q + i] : mix(C[q + i], HOLD[q + i], h); C[q] = c0 + (1 - c0) * h; }
}
const HOLD = new Float64Array(N), point = t => { if (!t) return null; if (t.man && t.pos) return out => out.copy(t.pos).setY(t.pos.y + t.shY - .15); if (t.isObject3D) return out => t.getWorldPosition(out); return out => out.set(t.x ?? 0, t.y ?? 0, t.z ?? 0); };

// shortest way around walls and furniture, on a 20 cm grid; straight when nothing is in between
function route(G, from, x, z) {
  const H = G.house, goal = { x, z }; if (!H?.resolve || !(H.inside?.(from) || H.inside?.({ x, z }))) return [goal]; const q = V(), bad = (a, b) => { q.set(a, 0, b); H.resolve(q, .24); return hypot(q.x - a, q.z - b) > .015; }, g = .2, d = hypot(x - from.x, z - from.z); let clear = true; for (let s = .3; s < d - .25 && clear; s += .12) clear = !bad(from.x + (x - from.x) * s / d, from.z + (z - from.z) * s / d); if (clear || d > 12) return [goal];
  const M = 48, key = (i, j) => (i + M) * 200 + j + M, open = [{ i: 0, j: 0, c: 0, f: 0 }], cost = new Map([[key(0, 0), 0]]), prev = new Map(), shut = new Map(), gi = Math.round((x - from.x) / g), gj = Math.round((z - from.z) / g); let end = null, n = 0;
  while (open.length && n++ < 2600) { let b = 0; for (let k = 1; k < open.length; k++) if (open[k].f < open[b].f) b = k; const c = open.splice(b, 1)[0], K = key(c.i, c.j); if (c.c > cost.get(K)) continue; if (abs(c.i - gi) <= 1 && abs(c.j - gj) <= 1) { end = K; break; }
    for (let di = -1; di < 2; di++) for (let dj = -1; dj < 2; dj++) { if (!di && !dj) continue; const i = c.i + di, j = c.j + dj; if (abs(i) > M || abs(j) > M) continue; const k = key(i, j); if (!shut.has(k)) shut.set(k, bad(from.x + i * g, from.z + j * g)); if (shut.get(k)) continue; const cc = c.c + hypot(di, dj); if (cc < (cost.get(k) ?? 1e9)) { cost.set(k, cc); prev.set(k, K); open.push({ i, j, c: cc, f: cc + hypot(i - gi, j - gj) }); } } }
  if (end === null) return [goal]; const way = []; for (let k = end; k !== undefined; k = prev.get(k)) way.unshift({ x: from.x + (floor(k / 200) - M) * g, z: from.z + (k % 200 - M) * g }); const slim = [way[0]]; for (let i = 0; i < way.length - 1;) { let j = way.length - 1; for (; j > i + 1; j--) { const a = way[i], b = way[j], l = hypot(b.x - a.x, b.z - a.z); let ok = true; for (let s = .1; s < l && ok; s += .12) ok = !bad(a.x + (b.x - a.x) * s / l, a.z + (b.z - a.z) * s / l); if (ok) break; } slim.push(way[j]); i = j; } slim.shift(); return [...slim, goal];
}

// ================================================================ everyday doings. f(A, t, rig, act): A is laid over the pose with the act's envelope; near: how close (arm lengths) to step before the hand goes out
const pT = V(), pB = V(), pD = V(), other = s => s === 'L' ? 'R' : 'L';
function toward(A, g, a, k = 1) { a.tgt(pT); g.gaze(pT, a.env * k); g.toBody(pT, pB); return pB; }
// bends the body so that a point in body space comes within reach of hand s
function stoop(A, g, p, s, k = 1) { const w = g.w, sg = s === 'L' ? 1 : -1, sh = w.shY + w.body[1], d = hypot(p.x, p.z), low = g.w.pin ? 0 : sat((.86 * w.k - p.y) / (.72 * w.k)), drop = sh - p.y, ln = clamp((d - .62 * g.A1) / (.62 * g.A1), 0, 1) * .42 + clamp((drop - .55 * g.A1) / (1.3 * g.A1), 0, 1) * .85; A[B + 1] += -.44 * low * k; A[B + 2] += -.10 * low * k; A[B + 3] += (.30 * ln + .10 * low) * k; A[S] += ln * .8 * k; A[S + 2] += (-sg * .16 * sat(d / g.A1) + clamp(atan2(p.x, max(.15, p.z)), -.8, .8) * .45) * k; if (p.y > w.shY + .30) { const hi = sat((p.y - w.shY - .3) / .4); A[S] -= .08 * hi; A[S + 1] += sg * .14 * hi; A[FL + HEEL] = A[FR + HEEL] = .55 * hi; A[B + 1] += .03 * hi; } return low; }
const free = (g, p) => g.armed() && !g.seat ? 'L' : p.x > .06 ? 'L' : 'R';
const ACTS = {
  reach: { near: 1.0, in: .42, out: .42, secs: 1.4, f(A, t, g, a) {
    const w = g.w, p = a.tgt ? toward(A, g, a) : pB.set(-.15, w.shY - .2, .55), s = a.s.s ??= free(g, p), sg = s === 'L' ? 1 : -1; if (abs(p.x) > .5 && p.z < 0) p.set(p.x, p.y, max(p.z, .1)); stoop(A, g, p, s); const touch = ramp(a.in * .9, a.in * .9 + .25, t); pD.set(p.x - sg * .20, p.y - w.shY - w.body[1] + .12, p.z).normalize(); const L_ = .085 * w.k; A[AIM] = .9;
    hand(A, s, 1, v3(p.x - pD.x * L_, p.y - pD.y * L_ + .02, p.z - pD.z * L_), v3(pD.x, pD.y + .10, pD.z), p.y < w.shY * .8 ? v3(-sg * .30, -.9, .2) : v3(-sg * .75, -.55, .1), mix(.12, .34, touch), 0, .1, 1); } },
  wave: { secs: 2, in: .35, out: .4, f(A, t, g, a) { if (a.tgt) toward(A, g, a); const s = g.armed() ? 'L' : 'R', sg = s === 'L' ? 1 : -1, q = sin(t * 9.5); A[AIM] = .7; A[S + 1] = -sg * .05; A[HD + 1] = sg * .10; hand(A, s, 1, v3(sg * (.62 + .05 * q), .34, .42), v3(sg * (.16 + .34 * q), 1, .10), v3(0, -.08, 1), .10, 0, .15); } },
  stir: { near: .95, secs: 4, f(A, t, g, a) {
    const p = a.tgt ? toward(A, g, a) : pB.set(-.05, .95, .45), s = 'R', c = cos(t * 3.6), q = sin(t * 3.6), k = g.w.k; stoop(A, g, p, s, .8); A[HD] = .06; A[S + 1] += .02 * c; A[S + 2] += .03 * q; A[AIM] = .9;
    hand(A, 'R', 1, v3(p.x - .04 + .045 * c, p.y + .13, p.z - .04 + .045 * q), v3(.45, -.62, .62), v3(.72, .1, -.45), .78, 0, .25, 1); hand(A, 'L', 1, v3(p.x + .19 * k, p.y + .02, p.z - .05), v3(-.35, -.35, .85), v3(-.5, -.8, -.1), .45, 0, .2, 1); } },
  keys: { near: .85, secs: 5, f(A, t, g, a) {
    const p = a.tgt ? toward(A, g, a, .8) : pB.set(0, .9, .42), k = g.w.k; stoop(A, g, p, 'R', .75); A[AIM] = .9; const beat = t * 5.2; A[S + 1] = .05 * sin(beat / 4 * PI * .5); A[HD] = .05 + .05 * sin(beat * .5 * PI) ** 2; A[HD + 1] = .06 * sin(t * 1.3);
    for (const sg of SG) { const s = sg > 0 ? 'L' : 'R', x = p.x + sg * (.15 * k + .05 * sin(t * (sg > 0 ? .9 : 1.3) + sg)), fn = g.fing[s]; let hit = 0; for (let i = 0; i < 4; i++) { const u = (beat * (sg > 0 ? .5 : 1) + (sg > 0 ? [0, 3, 1, 2] : [0, 2, 1, 3])[i] / 4 * (sg > 0 ? 2 : 1)) % 1, q = max(0, 1 - abs(u - .3) * 6); fn[i] = q * .30 - .06; hit = max(hit, q); } hand(A, s, 1, v3(x, p.y + .062 - .012 * hit, p.z - .075), v3(-sg * .10, -.18, 1), v3(0, -1, -.1), .24, 0, .35, 1); } g.fingT = .1; } },
  strum: { near: .9, secs: 3, f(A, t, g, a) {
    const k = g.w.k; A[AIM] = .9; A[HD + 1] = .10 + .04 * sin(t * 2); if (!a.tgt) { A[HD] = .22; const q = sin(t * 8.5); A[S + 1] = .03 * sin(t * 2.1); hand(A, 'R', 1, v3(-.06, -.62 - .10 * q, .46), v3(.80, -.35 - .4 * q, .15), v3(.1, -.1, -1), .35, 0, .3); hand(A, 'L', 1, v3(.72, -.42, .52), v3(-.55, .75, .1), v3(-.3, .1, -.9), .62, 0, .1); return; }
    const p = toward(A, g, a); stoop(A, g, p, 'R', .85); for (const sg of SG) { const s = sg > 0 ? 'L' : 'R', ph = t * 2.6 + (sg > 0 ? PI : 0), pl = max(0, sin(ph)), fn = g.fing[s]; for (let i = 0; i < 4; i++) fn[i] = .5 * max(0, sin(ph - i * .45)); hand(A, s, 1, v3(p.x + sg * .075, p.y + .05 * cos(ph * .5), p.z - .07 - .035 * pl), v3(-sg * .45, -.10, .90), v3(-sg * .80, -.1, -.35), .30, 0, .3, 1); } g.fingT = .1; } },
  stretch: { secs: 5, in: .5, out: .6, f(A, t, g, a) { // up on the breath, to one side, to the other, then all the way down
    const u = t / a.secs, up = ramp(.02, .22, u) * (1 - ramp(.58, .70, u)), sd = bell(.20, .40, u) - bell(.38, .60, u), dn = ramp(.60, .78, u) * (1 - ramp(.86, .99, u)), br = sin(t * 1.4), seated = !!g.seat; A[AIM] = .55 * (1 - dn); A[B + 1] = .02 * up - .02 * dn; A[FL + HEEL] = A[FR + HEEL] = .35 * bell(.05, .24, u); A[S] = -.16 * up * (1 - abs(sd)) + (seated ? .55 : .95) * dn + .02 * br; A[B + 3] = -.04 * up + (seated ? .25 : .85) * dn; A[B + 2] = -.12 * dn; A[S + 1] = -.42 * sd; A[B + 4] = -.05 * sd; A[B] = .05 * sd * (seated ? 0 : 1); A[HD] = -.22 * up + .5 * dn; A[HD + 1] = -.12 * sd;
      const e = max(up, dn), c = cos(sd * .5), q = sin(sd * .5), w = g.w; for (const sg of SG) { const s = sg > 0 ? 'L' : 'R', x = sg * mix(.30, .10, up), y = 1.12, X_ = x * c + y * q, Y_ = y * c - x * q; const wide = bell(0, .22, u) + bell(.54, .76, u); if (dn > up) hand(A, s, e, v3(sg * (.13 + .30 * wide) * w.k, mix(1.1, .24, dn) * w.k, .34 * w.k + .1 * wide), v3(-sg * .1, -.95, .25), v3(-sg * .4, -.1, -.9), .15, 0, .1, 1); else hand(A, s, e, v3(X_ + sg * .55 * wide, Y_ - .35 * wide, .06 + .1 * wide), v3(q + sg * .5 * wide, c, .05), v3(-sg * .9, 0, .25), .08, 0, .1); } } },
  drink: { secs: 2.4, in: .4, out: .45, f(A, t, g, a) {
    const u = t / a.secs, sip = max(bell(.20, .56, u) ** .6, bell(.55, .92, u) ** .6), s = g.armed() && !g.seat ? 'L' : 'R', sg = s === 'L' ? 1 : -1; if (a.tgt && u < .18) toward(A, g, a, .6); A[AIM] = .8; A[HD] = mix(.16, -.26, sip); A[S] = mix(.03, -.06, sip); hand(A, s, 1, v3(sg * mix(.28, .10, sip), mix(-.34, .235, sip), mix(.60, .40, sip)), v3(-sg * .60, mix(.10, .42, sip), mix(.78, .50, sip)), v3(-sg * .72, 0, mix(-.62, -.72, sip)), .52, 0, mix(.1, .45, sip)); } },
  read: { secs: 4, in: .45, f(A, t, g, a) {
    const w = g.w, u = (t % 2.6) / 2.6, turn = bell(.55, .95, u), y = g.seat ? -.46 : (1.07 - w.shY) / g.A1; A[AIM] = .7; A[HD] = .52 + .02 * sin(t); A[HD + 2] = .07 * sin(t * 2.2); A[S] = .06; const X_ = .125 / g.A1, Z_ = .30 / g.A1; hand(A, 'L', 1, v3(X_ + .02, y, Z_), v3(-.42, .55, .72), v3(-.25, .72, -.62), .30, 0, .1); hand(A, 'R', 1, v3(mix(-X_ - .02, .10, turn), y + .20 * turn, Z_ + .05 * turn), v3(mix(.42, .75, turn), .55, mix(.72, .3, turn)), v3(.25, mix(.72, .1, turn), mix(-.62, -.95, turn)), mix(.30, .15, turn), 0, .1); } },
  look: { secs: 2.5, in: .45, out: .6, f(A, t, g, a) { if (!a.tgt) { A[AIM] = .9; A[HD + 2] = .5 * sin(t * 1.1); return; } const p = toward(A, g, a), y = clamp(atan2(p.x, p.z), -1.6, 1.6); A[AIM] = .95; A[S + 2] = y * .30; A[B + 5] = y * .12; A[S] = .05; A[HD + 1] = -.05 * sign(y); } },
  water: { near: 1.15, secs: 2.6, f(A, t, g, a) {
    const p = a.tgt ? toward(A, g, a) : pB.set(-.1, .5, .6), k = g.w.k, q = sin(t * 1.7), y = max(p.y + .30, .74 * k); pD.set(p.x, y, p.z); stoop(A, g, pD, 'R', .8); A[AIM] = .9; A[S] += .06; const e = ramp(.2, .6, t); const x = p.x * .8 - .06 + .05 * q, z = max(.25, p.z - .16); hand(A, 'R', 1, v3(x, y, z), v3(.10, mix(-.05, -.42, e), .9), v3(.97, .1, .05), .92, 0, .3, 1); hand(A, 'L', 1, v3(x + .13 * k, y - .07 - .02 * e, z - .02), v3(-.75, -.15, .55), v3(-.25, .92, .1), .35, 0, .1, 1); } },
  sweep: { secs: 4, in: .4, f(A, t, g, a) {
    const q = sin(t * PI * 1.0), v = cos(t * PI); if (a.tgt) { a.tgt(pT); g.gaze(pT, a.env * .8); } A[AIM] = .8; A[B] = -.035 * q; A[B + 1] = -.05; A[B + 5] = .10 * q; A[S] = .24; A[S + 2] = .30 * q; A[S + 1] = -.05 * q; hand(A, 'L', 1, v3(.12 + .10 * q, -.34 + .03 * v, .60), v3(.25 + .2 * q, -.55, .75), v3(-.55, -.55, -.4), .95, 0, .3); hand(A, 'R', 1, v3(-.24 + .34 * q, -.92 + .05 * abs(v), .70), v3(.35 + .3 * q, -.72, .55), v3(.65, .15, -.5), .95, 0, .1); } },
  dance: { secs: 5, in: .5, out: .6, f(A, t, g, a) { // hips in slow eights, one arm calling, the other answering; feet step on the beat
    const w = g.w, T = t * 2.9 + (g.him ? 0 : PI), q = sin(T), q2 = sin(T * 2), m = g.him ? .8 : 1.1; A[AIM] = .65; A[B] = .055 * q * m; A[B + 1] = -.045 - .022 * q2 * m; A[B + 4] = -.085 * q * m; A[B + 5] = .20 * sin(T * .5) * m; A[B + 2] = .02 * q2; A[S + 1] = .13 * q * m; A[S + 2] = -.26 * sin(T * .5 + .5) * m; A[HD + 1] = -.12 * q; A[HD] = -.05; A[HD + 2] = .15 * sin(T * .5);
    for (const sg of SG) { const s = sg > 0 ? 'L' : 'R', p = T * .5 + (sg > 0 ? 0 : PI), hi = .5 + .5 * sin(p), fl = cos(p - .5), x = sg * mix(.64, .50, hi), y = mix(-.50, g.him ? .66 : .84, hi), z = mix(.44, .16, hi) + .12 * fl; hand(A, s, s === 'R' && g.armed() ? 0 : 1, v3(x, y, z), v3(sg * mix(.75, .10, hi) - .3 * sg * fl, mix(-.05, .92, hi) - .55 * fl, .42), v3(-sg * mix(.1, .75, hi), -.75 * (1 - hi) - .3 * fl, mix(.15, .6, hi)), .14 + .08 * fl, 0, .25); }
    const n = floor(T / PI); if (!g.seat && !w.go && w.speed < .1 && n !== a.s.n && t < a.secs - .6) { a.s.n = n; w.steps = true; a.s.o ??= [w.pos.x, w.pos.z, w.yaw]; const [x, z, y] = a.s.o, r = n & 1, s = r ? 'R' : 'L', sg = r ? -1 : 1, far = n % 4 < 2 ? .15 : .10, f = n % 4 < 2 ? .10 : -.03; g.order(s, x + (cos(y) * sg * far + sin(y) * f) * w.k, z + (cos(y) * f - sin(y) * sg * far) * w.k, y + sg * .14, .36, .045); }
    if (t > a.secs - .5) w.steps = false; }, end(g) { if (!g.striking) g.w.steps = false; } },
  swing: { secs: 5, in: .5, f(A, t, g, a) {
    const w = g.w, k = w.k, q = sin(t * 2.27), sit = g.seat, hY = sit?.hipY ?? .6, pf = .045 * k; A[AIM] = .5; A[S] = -.16 - .14 * q; A[B + 3] = -.08 - .10 * q; A[HD] = -.05; for (const sg of SG) { const s = sg > 0 ? 'L' : 'R', o = foot[s]; hand(A, s, 1, v3(sg * .52, .30, .36), v3(-sg * .15, .95, .25), v3(-sg * .85, 0, .45), 1, 0, .1); if (sit) { const e = .5 + .5 * q; A[o] = 1; set3(A, o + 1, sg * .09 * k, hY - mix(.36, .10, e) * k, (mix(.30, .74, e)) * k - pf); A[o + 4] = mix(.55, -.45, e); A[o + 5] = sg * .08; A[o + 6] = 0; A[o + KW] = .7; set3(A, o + KN, sg * .08, .8, .6); } } } },
  bounce: { secs: 4, in: .3, f(A, t, g, a) { // rides on whatever lifts the body (the trampoline); on the ground it hops by itself
    const w = g.w, s = a.s; s.far = max((s.far ?? 0) - .004, w.lift); let y, vy; if (s.far > .05) { vy = (w.lift - (s.y ?? w.lift)) * 60; y = w.lift; s.v = damp(s.v ?? 0, vy, 14, 1 / 60); s.y = y; w.hop = 0; } else { const T = .62, u = (t % T) / T, con = .42; const fly = u < con ? 0 : (u - con) / (1 - con), h = .11 * a.env; w.hop = 4 * h * fly * (1 - fly); g.hopSet = true; s.v = u < con ? -.9 * cos(PI * u / con) : 1.6 * (1 - 2 * fly); s.y = 0; }
    const v = clamp(s.v / 1.6, -1, 1), flex = u => u; const deep = s.far > .05 ? sat((s.far - .02 - w.lift) / .3) : 1 - sat(w.hop / .09); A[AIM] = .7; A[B + 1] = -.055 - .10 * deep; A[S] = .10 + .10 * deep - .05 * v; A[B + 3] = .06 * deep; A[FL + HEEL] = A[FR + HEEL] = .75 * (1 - deep); for (const sg of SG) hand(A, sg > 0 ? 'L' : 'R', 1, v3(sg * (.56 + .06 * v), -.46 + .30 * v, .32 + .10 * v), v3(sg * .45, .05 - .25 * v, .85), v3(-sg * .15, -.95, .1), .22, 0, .3); } },
  pray: { secs: 3, in: .6, out: .6, f(A, t, g, a) { const br = sin(t * 1.25 - .8), bow = bell(.0, 1, t / a.secs) ** .5; A[AIM] = .8; A[HD] = .24 * bow + .02 * br; A[S] = .10 * bow - .025 * br; A[S + 1] = 0; const x = .010 / g.A1 + .012; for (const sg of SG) hand(A, sg > 0 ? 'L' : 'R', 1, v3(sg * x, -.36 + .012 * br, .46), v3(-sg * .02, .93, .36), v3(-sg, 0, 0), .03, 0, .42); } },
  hug: { secs: 3, in: .55, out: .5, f(A, t, g, a) {
    const m = a.mate; if (!m) { const br = sin(t * 1.5); A[HD] = .2; A[AIM] = .5; hand(A, 'L', 1, v3(-.34, -.28, .38), v3(-.92, .25, .1), v3(0, 0, -1), .22, 0, .2); hand(A, 'R', 1, v3(.36, -.36, .46), v3(.92, .22, .1), v3(0, 0, -1), .22, 0, .2); A[S] = .06 + .02 * br; return; }
    const w = g.w, o = m.w, k = o.k, him = g.him, br = sin(t * 1.4), sway = sin(t * 1.1) * .025; o.mp(o.b.spine01, pD); A[B] = him ? sway : -sway; A[S] = him ? .17 : .03; A[B + 3] = him ? .03 : 0; A[AIM] = .9; A[HD] = him ? .36 : -.02; A[HD + 1] = him ? .22 : .20; A[HD + 2] = him ? .20 : .55; A[S] += .012 * br; g.lkT && (g.lkW = 0);
    // his arms go round her shoulder blades, hers under them around his ribs
    for (const sg of SG) { const s = sg > 0 ? 'L' : 'R', y = him ? (sg > 0 ? -.02 : -.15) : (sg > 0 ? -.13 : -.02), x = him ? .03 : .06; pT.set(pD.x + sg * x * -1 * -1, pD.y + y * k, pD.z - (him ? .118 : .128) * k); pT.applyAxisAngle(Y, o.yaw).add(o.man.position); g.toBody(pT, pB); hand(A, s, 1, v3(-pB.x * 0 + (him ? -sg * .02 : sg * .02) - sg * .03, pB.y, pB.z), v3(-sg * .96, him ? -.10 : .22, .10), v3(0, 0, -1), .16, 0, him ? .35 : .15, 1); } } }
};
ACTS.wave.near = 0; ACTS.wave.stroll = ACTS.look.stroll = true;   // these go on while walking along
// looks at one's own hands: they come up palms first, the fingers close and open one after another, then both turn over (game.js: the opening, and looking down)
const w0 = g => mix(.60, 1, ramp(.5, 1.1, g.G.cam?.aspect ?? 1.6));   // closer together on an upright phone
ACTS.hands = { secs: 5, in: .95, out: .9, f(A, t, g, a) {
  const u = sat((t - .5) / (a.secs - 1.2)), k = g.w.k, turn = ease((u - .46) / .20), th = turn * PI * .93, br = sin(t * 1.7), open = bell(.12, .46, u), flex = bell(.70, .98, u), slim = w0(g); A[AIM] = .9; A[S] = .05 + .012 * br; A[HD + 1] = .05 * sin(t * .8);
  for (const sg of SG) { const s = sg > 0 ? 'L' : 'R', lag = sg > 0 ? 0 : .05, c = cos(th), q = sin(th), fn = g.fing[s]; for (let i = 0; i < 4; i++) { const w = u - lag - (3 - i) * .022; fn[i] = .62 * bell(.13, .40, w) + .34 * bell(.70, .96, w) - .05 * i * turn; }
    hand(A, s, 1, v3(sg * slim * (.235 - .02 * open + .05 * bell(.44, .68, u)), -.13 + .012 * br + .05 * bell(.44, .68, u), .74 + .03 * turn), v3(-sg * (.22 - .06 * turn), .42 - .10 * turn, .88), v3(-sg * (.10 * c + .95 * q), .84 * c, -.50 * c + .12 * q), .05 + .05 * open + .03 * flex, 0, .10); } g.fingT = .1; } };

// ================================================================ G.moves
export default async function (G) {
  const rigs = new Map(G.pair.map(w => [w, new Rig(w, G)])), rig = w => rigs.get(w) ?? rigs.get(G.me); for (const g of rigs.values()) { g.fing = { L: [0, 0, 0, 0], R: [0, 0, 0, 0] }; g.fingT = 0; g.mate = rigs.get(g.w === G.him ? G.her : G.him); }
  const A = rigs.get(G.him), D = rigs.get(G.her), both = f => Promise.all([f(A), f(D)]), vec = (t, d) => point(t) ?? null; let holding = false, still = 0, hugging = null;
  // they find each other first; then arms, a sway, a breath
  function hug(w, { target, secs = 3 } = {}) {
    const g = rig(w), m = g.mate, q = vec(target); if (hugging) return hugging; if (q) { const p = q(V()); if (hypot(p.x - m.w.pos.x, p.z - m.w.pos.z) > .9) return g.act('hug', { secs, target }); } const a = g.w, b = m.w, d = hypot(b.pos.x - a.pos.x, b.pos.z - a.pos.z) || 1; if (g.seat || m.seat || d > 2.6 || G.mode === 'fight' && g.striking) return g.act('hug', { secs });
    return hugging = (async () => { const y = atan2(b.pos.x - a.pos.x, b.pos.z - a.pos.z), mx = (a.pos.x + b.pos.x) / 2, mz = (a.pos.z + b.pos.z) / 2, gap = .165; const pins = [g, m].map((r, i) => { const w = r.w, sg = i ? 1 : -1, yaw = wrap(y + (i ? PI : 0)); return { r, x0: w.pos.x, z0: w.pos.z, y0: w.yaw, x: mx + sin(y) * gap * sg, z: mz + cos(y) * gap * sg, yaw }; }), T = clamp(d * .75, .5, 1.3); const stay = [a.stay, b.stay]; a.stay = b.stay = true;
      try { for (const p of pins) p.r.job((dt, t) => { const w = p.r.w, D = hypot(p.x - w.pos.x, p.z - w.pos.z), s = clamp(D * 2, .12, .8); w.face = p.yaw; w.go = D > .02 ? { x: (p.x - w.pos.x) / D * s, z: (p.z - w.pos.z) / D * s } : { x: 0, z: 0 }; return t >= T; }, T + .1);
        await G.wait(T * .62); const done = [g.act('hug', { secs: secs, mate: m }), m.act('hug', { secs: secs, mate: g })]; await G.wait(T * .42); for (const p of pins) { const w = p.r.w, x = w.pos.x, z = w.pos.z, ya = w.yaw; let s = 0; ['L', 'R'].forEach((n, i) => { const sg = i ? -1 : 1, wd = (p.r.him ? .115 : .07) * w.k * sg, fw = (i ? -.03 : .03) * w.k; p.r.order(n, p.x + cos(p.yaw) * wd + sin(p.yaw) * fw, p.z - sin(p.yaw) * wd + cos(p.yaw) * fw, p.yaw + sg * .12, .32, .04); w.leg[n].order.wait = p.r.him ? .02 + i * .30 : .16 + i * .30; }); p.off = G.addUpdate(dt => { s = min(1, s + dt * 4); }); p.r.job(() => { const e = ease(s); w.pin = { x: mix(x, p.x, e), z: mix(z, p.z, e), yaw: ya + wrap(p.yaw - ya) * e, y: w.pos.y }; return false; }, secs - T * .42 - .35).then(() => { p.off(); w.pin = null; }); } await Promise.all(done);
      } finally { for (const p of pins) { p.r.w.go = null; p.r.w.pin = null; p.r.w.face = null; } [a.stay, b.stay] = stay; hugging = null; } })();
  }
  const M = G.moves = {
    walkTo: (w, x, z, yaw, o) => rig(w).walkTo(x, z, yaw, o), sit: (w, o = {}) => rig(w).sit(o), stand: w => rig(w).stand(),
    act: (w, name, o = {}) => name === 'hug' ? hug(w, o) : rig(w).act(name, o),
    guard: (w, on = true) => { w ? rig(w).guard(on) : [A, D].forEach(g => g.guard(on)); },
    // resolves when the blade lands; the result's 'done' is the promise of the whole movement
    strike: (w, kind = 'slash', { target } = {}) => kind === 'twin' || !w ? M.twin({ target }) : rig(w).strike(kind, vec(target)),
    cast: (w, { target } = {}) => w ? rig(w).cast(vec(target)) : both(g => g.cast(vec(target))), block: (w, on = true) => { w ? rig(w).block(on) : [A, D].forEach(g => g.block(on)); }, flinch: (w, dir) => rig(w).flinch(dir), kneel: w => w ? rig(w).kneel() : both(g => g.kneel()),
    rest: w => { for (const g of w ? [rig(w)] : [A, D]) { g.guardOn = g.blockOn = false; if (g.seat) { g.sitId = (g.sitId ?? 0) + 1; g.stand(); continue; } g.leave(); g.abort(); g.w.stance = null; g.lower(.7); } },
    hold: (on = true) => { holding = on; }, get holding() { return holding; }, seated: w => !!rig(w).seat, busy: w => { const g = rig(w); return !!(g.striking || g.acts.length || g.jobs.length); }, tables: CUTS,
    twin: ({ target } = {}) => { const t = vec(target); let n = 0, go; const both = new Promise(r => go = r), sync = () => { if (++n === 2) go(); return Promise.race([both, G.wait(1.2)]); }; return Promise.all([A.strike('twin', t, { sync }), D.strike('twin', t, { sync })]).then(([a, b]) => ({ done: Promise.all([a.done, b.done]) })); }
  };
  const mid = V(); let seen = 0;
  // through their eyes the view turns with the body on the way into and out of a seat, unless the player or a room is turning it
  function turnView(dt) { const g = rig(G.me), c = G.c, w = g.w; if (!c) return; if (g.turning) { const s = g.seat, d = wrap(w.yaw - c.yaw); if (G.view.first < .5 || G.mode === 'fight' || g.turning > 1 && abs(wrap(c.yaw - seen)) > 4e-4 || s && s.dir > 0 && s.u >= 1 && abs(d) < .03) g.turning = 0; else { g.turning = 2; c.yaw = wrap(c.yaw + clamp(d * (1 - exp(-10 * dt)), -3.6 * dt, 3.6 * dt)); } } seen = c.yaw; }
  return G.addUpdate((dt, i) => {
    for (const g of [A, D]) if ((g.idle = (g.idle ?? 0) + dt) > 1 && (g.jobs.length || g.acts.length || g.seat || g.src)) g.flush();
    turnView(dt);
    // hand in hand while they are near enough
    const a = G.him, b = G.her, dx = b.pos.x - a.pos.x, dz = b.pos.z - a.pos.z, d = hypot(dx, dz), sideOf = (w, x, z) => { const l = x * cos(w.yaw) - z * sin(w.yaw), f = x * sin(w.yaw) + z * cos(w.yaw); return abs(l) > .30 * abs(f) ? (l > 0 ? 'L' : 'R') : null; }; const sa = sideOf(a, dx, dz), sb = sideOf(b, -dx, -dz), ok = holding && d < 1.25 && d > .3 && sa && sb && !A.striking && !D.striking;
    if (ok) { A.holdS = sa; D.holdS = sb; const ha = a.man.position.y + a.shY + a.body[1], hb = b.man.position.y + b.shY + b.body[1]; mid.set(a.pos.x + dx * .52, min(ha, hb) - .455 + .012 * sin(G.time * 1.2), a.pos.z + dz * .52); const y = atan2(sin(a.yaw) + sin(b.yaw), cos(a.yaw) + cos(b.yaw)); mid.x += sin(y) * .05; mid.z += cos(y) * .05; (A.holdP ??= V()).copy(mid); D.holdP = A.holdP; } const k = ok ? 1 : 0; for (const g of [A, D]) g.holdK = clamp(g.holdK + (k - g.holdK > 0 ? dt * 2.2 : -dt * 3), 0, 1);
    // pushing the stick gets you up from any seat; whoever is left sitting follows when the other walks off
    const me = rig(G.me), ot = me.mate; if (me.seat && me.seat.dir > 0 && !G.interact?.busy && !G.ui?.choosing && G.mode === 'walk' && i && hypot(i.x ?? 0, i.y ?? 0) > .3) { still += dt; if (still > .18) { still = 0; me.stand(); } } else still = 0; if (ot.seat && ot.seat.dir > 0 && !me.seat && !G.interact?.busy && G.mode === 'walk' && hypot(me.w.pos.x - ot.w.pos.x, me.w.pos.z - ot.w.pos.z) > 2.4) ot.stand();
  });
}
