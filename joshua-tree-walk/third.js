// The third eye: a small living ring at the top middle that shows what the one who plays feels, a hardly visible veil of the same colour at the edges
// of the picture, and, when something moved the feelings, a few slim bars under the eye that show how.
//   G.third.el              the button (56 px to touch, about 40 px of drawing). A tap closes the eyes and opens them again (G.mind)
//   G.third.closed = true   the lids of the third eye: a ring with a pupil of light, or a thin line. It follows G.mind.open by itself
//   G.third.flash({ id: +-x }, { who, secs, why })   shows changes that have ALREADY happened (level now, level minus x before). who: somebody else than G.me gets the name written under it
//   G.third.pulse([r, g, b])                    one soft ring of light running outwards
//   G.third.tapped          a Set of functions, called with every tap; one that returns true keeps the tap for itself
// Event 'feel' of G.me comes here by itself. While a fight is on it waits for the pause between two exchanges, while the eyes are shut until they open
const css = `
#third{position:fixed;z-index:4;left:50%;top:max(4px,env(safe-area-inset-top));width:56px;height:56px;margin:0 0 0 -28px;padding:0;border:0;border-radius:50%;background:none;color:#ffd9a0;opacity:0;visibility:hidden;transition:opacity .5s,visibility .5s,transform .5s;cursor:pointer;touch-action:none}
#third.on{opacity:1;visibility:visible}
#third.on.far{opacity:.6;transform:scale(.66);pointer-events:none}
#third.on.dim{opacity:.42}
#third:focus{outline:none}
#third:focus-visible{outline:2px solid #ffd9a0;outline-offset:-3px}
#third canvas{position:absolute;left:-16px;top:-16px;width:88px;height:88px;pointer-events:none;touch-action:none;cursor:inherit}
#haze{position:fixed;inset:0;width:100%;height:100%;pointer-events:none;display:none}
#felt,#shutit{position:fixed;z-index:3;left:50%;top:calc(max(4px,env(safe-area-inset-top)) + 66px);transform:translateX(-50%);pointer-events:none;opacity:0;visibility:hidden;transition:opacity .45s,visibility .45s;color:#fff6ea;font:500 15px/1.2 "Iowan Old Style","Palatino Linotype",Palatino,Georgia,serif;text-shadow:0 1px 2px #120603e6,0 0 5px #120603b0,0 0 14px #12060380;white-space:nowrap}
#felt{padding:0 6px;border-radius:14px;background:#160b0670;box-shadow:0 0 12px 9px #160b0670}
#shutit{top:calc(max(4px,env(safe-area-inset-top)) + 54px);padding:12px 40px;background:radial-gradient(closest-side,#120a0699 30%,#120a0600)}
#felt.on,#shutit.on{opacity:1;visibility:visible}
#felt,#felt div{display:grid;gap:6px;justify-items:center}
#felt .r{grid-template-columns:116px 92px 14px;gap:9px;align-items:center;justify-items:stretch}#felt .r svg{justify-self:center}
#felt .r b{font-weight:500;text-align:right}
#felt .r span{position:relative;height:6px;border-radius:3px;overflow:hidden;background:#fff6ea38;box-shadow:0 0 0 .5px #0006}
#felt .r i,#felt .r u{position:absolute;left:0;top:0;width:100%;height:100%;transform:scaleX(0);transform-origin:0 50%}
#felt .r i{background:var(--c)}
#felt .r u{background:var(--l)}
#felt svg{display:block;width:14px;height:15px;overflow:visible;fill:none;stroke:var(--l);stroke-width:1.9;stroke-linecap:round;stroke-linejoin:round}
#felt svg .k{stroke:#1a0a0499;stroke-width:4.6}
#felt em{font-size:.9em;color:#ffe9c8}#felt em:empty{display:none}
@media (max-height:480px) and (min-width:480px){
 #felt .all{grid-auto-flow:column;gap:20px}#felt{gap:4px;font-size:14px}
 #felt .r{grid-template-columns:auto 14px;gap:4px 6px;justify-content:space-between;width:112px}
 #felt .r b{text-align:left}#felt .r svg{grid-area:1/2}#felt .r span{grid-area:2/1/3/3}
}
@media (min-width:1000px) and (min-height:600px){#felt,#shutit{font-size:18px}#felt .r{grid-template-columns:138px 120px 14px;gap:11px}}
@media (max-width:350px){#felt{font-size:13.5px}#felt .r{grid-template-columns:96px 66px 14px;gap:7px}}
@media (prefers-reduced-motion:reduce){#third,#felt,#shutit{transition:none}}`;
const { sin, cos, min, max, abs, PI, atan2, asin, exp, ceil } = Math, sat = x => min(1, max(0, x)), ease = k => k * k * (3 - 2 * k), TAU = 2 * PI, tri = x => asin(sin(x) * .999) / 1.5708;
const rgba = (c, a) => `rgba(${c.map(v => Math.round(255 * sat(v))).join()},${sat(a).toFixed(3)})`, light = (c, k) => c.map(v => v + (1 - v) * k), NAME = { him: 'Max', her: 'Kuan Yin' };
// the way each feeling bends the ring at the angle a, about -1..1; p runs with its own speed. n waves as in feel.js
const BEND = {
  anger: (a, p, n) => { const s = tri(n * a + p); return (s > 0 ? s * 1.25 : s * .7) * (.78 + .34 * sin(4 * a - p * .43) + .2 * sin(7 * a + p * .7)); },
  sadness: (a, p, n) => .62 * sin(n * a + p) + .45 * sin(2 * a - p * .6) + .5 * max(0, sin(a)) * (1 + .35 * sin(p * .8)),   // heavy below
  fear: (a, p, n) => (.85 * tri(n * a + p) + .6 * sin((n + 6) * a - p * 1.7)) * (.65 + .5 * sin(3 * a + p * .31)),
  embarrassment: (a, p, n) => sin(n * a + p) * (.72 + .4 * sin(p * 2.3 + a)) + .3 * sin((n + 3) * a - p * 1.9),
  manifestation: (a, p, n) => 1.35 * max(0, cos((n * a + p * .5) / 2)) ** 6 + 1.35 * max(0, -cos((n * a + p * .5) / 2)) ** 6 - .25,
  gratitude: (a, p, n) => .55 * sin(n * a + p) + .4 * sin(2 * a - p * .5)
};

export default function (G) {
  const doc = document, F = G.feel, still = !!G.still, IDS = F?.list?.map(e => e.id) ?? []; doc.head.append(Object.assign(doc.createElement('style'), { textContent: css }));
  const el = Object.assign(doc.createElement('button'), { id: 'third', type: 'button' }), cv = doc.createElement('canvas'), haze = Object.assign(doc.createElement('canvas'), { id: 'haze' }), felt = Object.assign(doc.createElement('div'), { id: 'felt' }), hint = Object.assign(doc.createElement('div'), { id: 'shutit' });
  cv.setAttribute('aria-hidden', 'true'); haze.setAttribute('aria-hidden', 'true'); felt.setAttribute('aria-hidden', 'true'); hint.setAttribute('role', 'status'); el.append(cv); G.canvas ? G.canvas.after(haze) : doc.body.prepend(haze); doc.body.append(el, felt, hint);   // the haze lies under the eyelids and everything that is written
  const PX = 88, C = PX / 2, R = 15.2, LW = 25, g = cv.getContext('2d'); let dpr = 0; const sharp = () => { const d = min(3, max(1, devicePixelRatio || 1)); if (d !== dpr) { dpr = d; cv.width = cv.height = ceil(PX * d); } }; sharp();

  // ==== what is felt, softly followed. w: the share of each feeling in the shape, p: where its waves stand
  const w = {}, p = {}, tint = [1, .86, .62]; for (const id of IDS) { w[id] = 0; p[id] = 0; } let energy = 0, breath = 0, first = true;
  const calmNow = { colour: tint, energy: 0, top: null }, mood = () => F?.mood?.(G.me) ?? calmNow;
  function follow(dt) {
    const m = mood(), L = F?.levels?.(G.me) ?? {}, k = first ? 1 : 1 - exp(-3 * dt); let sum = .10; const x = {}; for (const id of IDS) { x[id] = max(0, L[id] - F.rest[id] - .015) ** 1.3 * 3; sum += x[id]; }
    const at = G.mind?.open ? F.by[G.mind.at] : null; let col = m.colour, en = m.energy; if (at) { x[at.id] += 2.2 * sum; sum *= 3.2; col = col.map((v, i) => v + (at.colour[i] - v) * .8); en = max(en, .18 + .8 * (L[at.id] ?? 0)); }   // inside a feeling, that one leads
    for (const id of IDS) { w[id] += (x[id] / sum - w[id]) * k; if (!still) p[id] += F.by[id].wave.rate * dt; } for (let i = 0; i < 3; i++) tint[i] += (col[i] - tint[i]) * k; energy += (sat((en - .09) / .8) - energy) * k; if (!still) breath += dt * (.85 + .9 * energy); first = false;
  }
  const bend = (a, off, slow = 1) => { let r = 0; for (const id of IDS) if (w[id] > .01) { const v = F.by[id].wave; r += w[id] * v.amp * BEND[id](a, p[id] * slow + off, v.n); } return r; };

  // ==== the ring
  const N = 198, COS = [], SIN = []; for (let i = 0; i < N; i++) { COS.push(cos(i / N * TAU)); SIN.push(sin(i / N * TAU)); }
  let lid = 1, lidTo = 1, shut = false, wink = 0, beat = 0, beatC = tint;
  const loop = (r, k, off, turn = 0) => { g.beginPath(); for (let i = 0; i < N; i++) { const a = i / N * TAU, q = r * (1 + .022 * sin(4 * a + breath * .5 + off) * (1 - energy * .6) + 1.75 * k * bend(a + turn, off)); i ? g.lineTo(COS[i] * q, SIN[i] * q) : g.moveTo(COS[i] * q, SIN[i] * q); } g.closePath(); };
  const glow = (r0, r1, stops) => { const f = g.createRadialGradient(0, 0, r0, 0, 0, r1); for (const [k, c] of stops) f.addColorStop(k, c); g.fillStyle = f; g.beginPath(); g.arc(0, 0, r1, 0, TAU); g.fill(); };
  const TALL = 21, lidY = (u, h, sag, up) => (1 - u * u) * (up ? sag - h : sag + h);   // u -1 .. 1 along the lid
  function eye() {
    sharp(); g.setTransform(dpr, 0, 0, dpr, C * dpr, C * dpr); g.clearRect(-C, -C, PX, PX); const e = energy, c = tint, hi = light(c, .64 - .22 * e), b = sin(breath), sh = still ? 0 : (w.fear ?? 0) * .55, open = ease(sat(lid)); g.lineJoin = 'round'; g.lineCap = 'round';
    g.save(); g.scale(1, .45 + .55 * open); glow(0, 34, [[0, 'rgba(22,10,5,.56)'], [.40, 'rgba(22,10,5,.46)'], [.52, 'rgba(22,10,5,.24)'], [.74, 'rgba(22,10,5,.08)'], [1, 'rgba(22,10,5,0)']]); g.restore();   // a little dusk under it, for white walls and bright sky
    if (sh > .01) g.translate(sin(p.fear * 5.3) * sh, sin(p.fear * 7.1 + 1) * sh);
    if (open > .02) {
      g.save(); if (open < .985) { const h = TALL * 1.25 * open, sag = 5 * (1 - open); g.beginPath(); for (let i = 0; i <= 24; i++) g.lineTo((i / 12 - 1) * LW, lidY(i / 12 - 1, h, sag, true)); for (let i = 24; i >= 0; i--) g.lineTo((i / 12 - 1) * LW, lidY(i / 12 - 1, h, sag, false)); g.clip(); }
      glow(5, 35 + 3 * e, [[0, rgba(c, 0)], [.30, rgba(c, .30 + .18 * e + .05 * b)], [.50, rgba(c, .15 + .10 * e)], [.74, rgba(c, .04 + .05 * e)], [1, rgba(c, 0)]]);
      const gr = w.gratitude ?? 0, mf = w.manifestation ?? 0;
      if (mf > .04) { const q = p.manifestation, f = g.createRadialGradient(0, 0, R + 1, 0, 0, 34); f.addColorStop(0, rgba(light(c, .5), .85 * mf)); f.addColorStop(1, rgba(c, 0)); g.fillStyle = f; for (let i = 0; i < 16; i++) { const a = i / 16 * TAU - q * .0625, l = (i % 2 ? 23.5 : 29.5) + 2.2 * sin(q * 1.3 + i * 2.1), t = i % 2 ? .035 : .055; g.beginPath(); g.moveTo(cos(a - t) * (R + 1.5), sin(a - t) * (R + 1.5)); g.lineTo(cos(a) * l, sin(a) * l); g.lineTo(cos(a + t) * (R + 1.5), sin(a + t) * (R + 1.5)); g.fill(); } }   // golden rays
      if (gr > .04) for (let i = 0; i < 3; i++) { const k = ((p.gratitude * .16 + i / 3) % 1 + 1) % 1; g.strokeStyle = rgba(light(i % 2 ? c : [1, .82, .4], .25), gr * .75 * sin(k * PI)); g.lineWidth = 1.2; g.beginPath(); g.arc(0, 0, R + 1.5 + 13 * k, 0, TAU); g.stroke(); }   // slow rings, green and gold
      loop(R, 1, 0); { const f = g.createRadialGradient(0, 0, 3, 0, 0, R * 1.2); f.addColorStop(0, rgba(c, 0)); f.addColorStop(.55, rgba(c, .16 + .1 * e)); f.addColorStop(1, rgba(c, .52)); g.fillStyle = f; g.fill(); }
      g.lineWidth = .7; for (let i = 0; i < 28; i++) { const a = i / 28 * TAU + breath * .04, r0 = 6.6 + .9 * sin(i * 2.4), r1 = R - 2.6 + 1.2 * sin(i * 5.1); g.strokeStyle = rgba(hi, .17 + .12 * sin(i * 1.7 + breath * .7)); g.beginPath(); g.moveTo(cos(a) * r0, sin(a) * r0); g.lineTo(cos(a + .07) * r1, sin(a + .07) * r1); g.stroke(); }   // the iris
      g.strokeStyle = rgba(c, .30); g.lineWidth = 3.4; loop(R + .4, 1.25, 1.7, .21); g.stroke(); g.strokeStyle = rgba(light(c, .15), .62); g.lineWidth = 1.5; loop(R + .2, -.8, 2.6, -.13); g.stroke(); g.strokeStyle = rgba(hi, .96); g.lineWidth = 1.25; loop(R, 1, 0); g.stroke();
      const pr = (6 + .5 * b + 1.3 * e) * (1 + .35 * beat); glow(0, pr * 1.75, [[0, 'rgba(255,253,246,1)'], [.22, rgba(light(c, .88), .98)], [.46, rgba(light(c, .45), .60)], [1, rgba(c, 0)]]);   // the pupil is light
      g.restore();
    }
    if (beat > .01) { const k = 1 - beat; g.strokeStyle = rgba(light(beatC, .35), beat * .9); g.lineWidth = 2.6 * beat + .4; g.beginPath(); if (open > .5) g.arc(0, 0, R + 2 + 18 * ease(k), 0, TAU); else g.ellipse(0, 3, 25 + 12 * k, 4 + 9 * k, 0, 0, TAU); g.stroke(); }
    // the lids: wide open only their corners show, shut they are one thin line with light behind it
    const s = 1 - open, h = TALL * open, sag = 5 * s, line = up => { g.beginPath(); for (let i = 0; i <= 48; i++) { const u = i / 24 - 1, q = 1 - u * u, y = lidY(u, h, sag, up) + (s > .5 ? q * 15 * bend(u * 1.5 + 1.57, 0, .6) * (2 * s - 1) : 0) + .4 * sin(breath + u * 2.4) * q * s; i ? g.lineTo(u * LW, y) : g.moveTo(u * LW, y); } };
    if (s > .5) { g.save(); g.scale(1, .5); glow(0, 36, [[0, rgba(c, (.62 + .1 * b) * s)], [.45, rgba(c, .24 * s)], [1, rgba(c, 0)]]); g.restore(); }
    const ink = (col, a) => { const f = g.createLinearGradient(-LW - .5, 0, LW + .5, 0), m = a * s; f.addColorStop(0, rgba(col, 0)); f.addColorStop(.07, rgba(col, a)); f.addColorStop(.30, rgba(col, m)); f.addColorStop(.70, rgba(col, m)); f.addColorStop(.93, rgba(col, a)); f.addColorStop(1, rgba(col, 0)); return f; };
    for (const up of open < .05 ? [true] : [true, false]) { line(up); if (s > .1) { g.strokeStyle = ink(c, .22 * s); g.lineWidth = 6.5; g.stroke(); g.strokeStyle = ink(c, .5 * s); g.lineWidth = 3.2; g.stroke(); } g.strokeStyle = ink(light(c, .7), .72 + .28 * s); g.lineWidth = 1.2 + .5 * s; g.stroke(); }
  }

  // ==== the veil in front of the picture: 48 x 84 soft pixels, stretched. Strongest at the rim and across the top, nothing in the middle
  const hz = haze.getContext('2d'), BINS = 256, reach = new Float32Array(BINS), reach2 = new Float32Array(BINS), drape = new Float32Array(96); let HW = 0, HH = 0, img, rho, bin, veil = 0, veilOn = false;
  function field() {
    const tall = innerHeight >= innerWidth, W = tall ? 48 : 84, H = tall ? 84 : 48; if (W === HW) return; HW = haze.width = W; HH = haze.height = H; img = hz.createImageData(W, H); rho = new Float32Array(W * H); bin = new Uint8Array(W * H);
    for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) { const u = (x + .5) / W * 2 - 1, v = (y + .5) / H * 2 - 1, i = y * W + x; rho[i] = (abs(u) ** 3 + abs(v) ** 3) ** (1 / 3); bin[i] = (atan2(v, u) / TAU + 1) % 1 * BINS; }
  } field(); addEventListener('resize', field);
  function mist() {
    const c = light(tint, .16), c2 = light(tint, .46), S = veil * 255, D = img.data; for (let i = 0; i < BINS; i++) { const a = i / BINS * TAU; reach[i] = .72 - 1.0 * bend(a, 0, .42) - .025 * sin(3 * a + breath * .6); reach2[i] = .80 + 1.2 * bend(-a + .7, 1.9, .3) - .03 * sin(2 * a - breath * .5); }
    for (let x = 0; x < HW; x++) { const u = x / HW; drape[x] = .13 + .55 * bend(u * 2.6 + .3, 0, .4) + .018 * sin(u * 9 + breath * .7) + .02 * sin(u * 4 - breath * .4); }
    for (let y = 0, i = 0; y < HH; y++) { const v = (y + .5) / HH; for (let x = 0; x < HW; x++, i++) { const r = rho[i], b = bin[i], q = sat((r - reach[b]) / (1.08 - reach[b])), s = sat((r - reach2[b]) / .30), d = max(.03, drape[x]), t = v < d ? 1 - v / d : 0, A = min(1, .62 * q * (1.6 - .6 * q) + .28 * s * s + .5 * t * t), j = i * 4, k = sat(s * .8 + t * .5); D[j] = 255 * (c[0] + (c2[0] - c[0]) * k); D[j + 1] = 255 * (c[1] + (c2[1] - c[1]) * k); D[j + 2] = 255 * (c[2] + (c2[2] - c[2]) * k); D[j + 3] = S * A + .5; } }
    hz.putImageData(img, 0, 0);
  }

  // ==== how a deed moved the feelings: at most three slim bars
  const wait = new Map(); const all = Object.assign(doc.createElement('div'), { className: 'all' }), tail = doc.createElement('em'); felt.append(all, tail); let waitAge = 0, waitWho = null, waitSecs = 0, also = false, waitForced = false, rows = [], up = 0, hold = 0, shown = false, partner = {};
  const other = () => G.other ?? G.pair?.find(q => q !== G.me), colour = id => F.by[id]?.colour ?? tint, pulse = c => { beat = 1; beatC = c; };
  const arrow = d => { const n = abs(d) > .095 ? 2 : 1, y = n > 1 ? [5.5, 10] : [7.7], s = d > 0 ? 1 : -1; return `<svg viewBox="0 0 14 15">${['k', 'l'].map(k => `<path class="${k}" d="${y.map(q => `M3 ${q + 2 * s}L7 ${q - 2 * s}L11 ${q + 2 * s}`).join('')}"/>`).join('')}</svg>`; };
  // several changes close together become one: from where the first began to where the last went
  function note(d, who, secs) { if (who !== waitWho) wait.clear(); waitWho = who; for (const id in d) { if (!F.by[id]) continue; const to = F.level(id, who), q = wait.get(id); if (q) q.to = to; else wait.set(id, { id, from: sat(to - d[id]), to }); } waitSecs = secs ?? 0; }
  const make = q => { const n = doc.createElement('div'); n.className = 'r'; n.innerHTML = `<b>${F.by[q.id].name}</b><span><i></i><u></u></span>`; const c = colour(q.id); n.style.setProperty('--c', rgba(c, 1)); n.style.setProperty('--l', rgba(light(c, .58), 1)); const r = { ...q, n, i: n.querySelector('i'), u: n.querySelector('u'), at: q.from, sign: 0 }; point(r); return r; };
  const point = r => { const d = r.to - r.from, s = (d > 0 ? 1 : -1) * (abs(d) > .095 ? 2 : 1); if (s === r.sign) return; r.sign = s; r.n.querySelector('svg')?.remove(); r.n.insertAdjacentHTML('beforeend', arrow(d)); };
  const wide = x => x ** .72, drawRow = r => { const a = wide(min(r.from, r.at)), b = wide(max(r.from, r.at)), d = r.to < r.from ? 1 - .42 * sat((r.from - r.at) / max(.001, r.from - r.to)) : 1; r.i.style.transform = `scaleX(${a.toFixed(4)})`; r.u.style.transform = `translateX(${(a * 100).toFixed(2)}%) scaleX(${(b - a).toFixed(4)})`; r.u.style.opacity = d.toFixed(2); };   // what came is bright and stays, what went is bright and fades. A little more room for the low levels, where most of life happens
  function show() {
    const same = shown && felt.who === waitWho; if (!same) { rows = []; up = 0; } felt.forced = waitForced; waitForced = false; let L = [...wait.values()]; wait.clear(); for (const q of L) { const r = rows.find(r => r.id === q.id); if (r) { r.to = q.to; point(r); } } L = L.filter(q => abs(q.to - q.from) > .012 && !rows.some(r => r.id === q.id)).sort((a, b) => abs(b.to - b.from) - abs(a.to - a.from));
    for (const q of L) { if (rows.length < 3) rows.push(make(q)); else { const k = rows.reduce((m, r, i) => abs(r.to - r.from) < abs(rows[m].to - rows[m].from) ? i : m, 0); if (abs(rows[k].to - rows[k].from) < abs(q.to - q.from) * .7) rows[k] = make(q); } }
    if (!rows.length) return; const o = other(), mine = waitWho === G.me, say = !mine ? NAME[waitWho?.id] ?? '' : also && o && G.mode !== 'fight' ? `${NAME[o.id] ?? ''} feels it too` : ''; felt.who = waitWho; all.replaceChildren(...rows.map(r => r.n)); tail.textContent = say; rows.forEach(drawRow);
    const big = rows.reduce((m, r) => abs(r.to - r.from) > abs(m.to - m.from) ? r : m); pulse(colour(big.id)); shown = true; felt.classList.add('on'); hold = max(hold, up + (waitSecs || (G.mode === 'fight' ? 2.4 : up ? 2.4 : 3.2)));
  }
  const hide = () => { shown = false; hold = 0; also = false; felt.classList.remove('on'); };
  G.on('feel', e => { if (!e || e.quiet || !e.by) return; if (e.who && e.who !== G.me) { if ((wait.size || shown) && Object.values(e.by).reduce((s, x) => s + abs(x), 0) > .045) { also = true; if (shown && felt.who === G.me && G.mode !== 'fight') tail.textContent = `${NAME[e.who.id] ?? ''} feels it too`; } return; } const d = {}; for (const id in e.by) if (abs(e.by[id]) >= .015) d[id] = e.by[id]; if (!Object.keys(d).length) return; const o = other(); if (o) { let s = 0; const L = F.levels(o); for (const id in d) s += abs(L[id] - (partner[id] ?? L[id])); if (s > .045) also = true; } if (!wait.size) waitAge = 0; note(d, G.me); });
  G.on('swap', () => { wink = 1; if (wait.size && !waitForced && waitWho !== G.me) wait.clear(); if (shown && !felt.forced) hide(); });

  // ==== the first time: how to close the eyes
  const S = (G.state ??= {}).feel ??= {}; let quiet = 0, told = 0, device = null; const speaks = () => sayBox?.classList.contains('on'), sayBox = doc.querySelector('#ui .say'), HOW = { touch: 'Swipe down to close your eyes.', keys: 'Press X to close your eyes.', pad: 'Press the right stick to close your eyes.' };
  function teach(dt) {
    if (S.told) { if (told) { told = 0; hint.classList.remove('on'); } return; } if (G.mind?.open) { S.told = 1; return; }
    const free = G.story?.begun && !G.story.talking && !speaks() && G.mode === 'walk' && !G.ui?.choosing && !G.interact?.busy && !G.demons?.current && !shown && !wait.size && G.mind?.enter && (told || G.mind.can?.() !== false);
    if (!free) { quiet = 0; if (told) { if (told > 3) S.told = 1; told = 0; hint.classList.remove('on'); } return; } if ((quiet += dt) < 5) return;
    if (!told) { hint.textContent = HOW[device ?? (matchMedia('(pointer: coarse)').matches ? 'touch' : 'keys')] ?? HOW.keys; hint.classList.add('on'); pulse(tint); } if ((told += dt) > 6) S.told = 1;
  }

  // ==== the tap. A finger counts when it leaves, also while another one walks (phones make no click of a second finger), and a swipe down that begins on the eye counts as well
  const tapped = new Set(); let from = null, done = -1e9, shutAt = -1e9; G.on('mind', s => { if (s === 'close') shutAt = performance.now(); }); const kill = e => e.stopPropagation();
  async function tap() { let mine = false; for (const f of tapped) try { mine = f() === true || mine; } catch (e) { console.error('third', e); } if (mine) return; const m = G.mind; if (!m) return; try { if (m.open) return performance.now() - shutAt < 700 ? undefined : await m.leave?.();   /* the second of two quick taps */ if (G.mode === 'intro' || G.mode === 'fight' || m.can?.() === false) { wink = 1; return; } S.told = 1; await m.enter?.(); } catch (e) { console.error('third', e); } }
  el.addEventListener('pointerdown', e => { kill(e); if (e.pointerType !== 'mouse') from = { id: e.pointerId, x: e.clientX, y: e.clientY }; });
  el.addEventListener('pointerup', e => { kill(e); if (from?.id !== e.pointerId) return; const dx = e.clientX - from.x, dy = e.clientY - from.y, ok = abs(dx) < 26 && abs(dy) < 26 || dy > 26 && dy > 1.5 * abs(dx); from = null; done = performance.now(); if (ok) tap(); });
  el.addEventListener('pointercancel', e => { kill(e); from = null; }); for (const n of ['pointermove', 'mousedown', 'mouseup', 'contextmenu']) el.addEventListener(n, kill);
  el.addEventListener('keydown', e => { if (e.code === 'Enter' || e.code === 'Space' || e.code === 'NumpadEnter') kill(e); });   // for the button, not for what stands in front of the player
  el.addEventListener('click', e => { kill(e); if (e.detail) { el.blur(); G.canvas?.focus?.({ preventScroll: true }); } if (performance.now() - done < 700) return; tap(); });

  // ==== every frame
  let cls = '', dimT = 0, label = '', ringT = 1, hazeT = 1, wasOpen = false; const RING = still ? .15 : 1 / 32, MIST = still ? .3 : 1 / 13;
  G.addUpdate((dt, i) => {
    if (i?.device && (i.press?.size || i.taps?.length || abs(i.x) + abs(i.y) > .1 || i.lookX || i.lookY)) device = i.device; const f = G.fight?.now, asks = !!f && (f.choosing != null || f.held), inside = !!G.mind?.open, intro = G.mode === 'intro', fight = G.mode === 'fight';
    if (inside !== wasOpen) { wasOpen = inside; third.closed = inside; if (!inside) waitAge = -.7; }
    if (inside || G.mode !== 'walk' || G.mind?.can?.() !== false) dimT = 0; else dimT += dt; const c = intro || asks || G.trade?.bare ? '' : fight || G.trade?.on ? 'on far' : dimT > .4 ? 'on dim' : 'on'; /* pale while the eyes can't be shut */ if (c !== cls) { cls = c; el.className = c; } const seen = c !== ''; follow(dt);
    const top = mood().top, l = shut ? 'Open your eyes' : `Your third eye, ${top && energy > .02 ? 'mostly ' + F.by[top].name.toLowerCase() : 'calm'}. Close your eyes`; if (l !== label) el.setAttribute('aria-label', label = l);
    if (wink) { wink = max(0, wink - dt / .34); } lidTo = shut ? 0 : wink ? min(1, abs(wink * 2 - 1)) : 1; lid = still ? lidTo : lid < lidTo ? min(lidTo, lid + dt / (wink ? .1 : .5)) : max(lidTo, lid - dt / (wink ? .1 : .45)); beat = max(0, beat - dt / 1.1);
    if (seen && (ringT += dt) >= RING) { ringT = min(ringT - RING, RING); eye(); }
    const aim = intro || inside || asks ? 0 : .138 * (1 - exp(-3.8 * energy)) * (fight ? .5 : G.demons?.current && !G.demons.current.friend ? .6 : 1); veil += (aim - veil) * (1 - exp(-(inside ? 6 : 1.8) * dt)); const on = veil > .004; if (on !== veilOn) { veilOn = on; haze.style.display = on ? 'block' : 'none'; hazeT = 1; } if (on && (hazeT += dt) >= MIST) { hazeT = min(hazeT - MIST, MIST); mist(); }
    if (wait.size) { waitAge += dt; const may = !intro && !asks && (waitForced || !inside && (!fight || !f || f.pause || f.leaving)); if (may && waitAge > .16) { show(); } }
    if (shown) { up += dt; if ((asks || intro) && up < 1) for (const r of rows) if (!wait.has(r.id)) { waitWho = felt.who; wait.set(r.id, { id: r.id, from: r.from, to: r.to }); } if (asks || intro || up > hold || inside && !felt.forced) hide(); const k = still ? 1 : 1 - exp(-3.6 * dt); if (up > .4 || still) for (const r of rows) if (abs(r.to - r.at) > 1e-4) { r.at += (r.to - r.at) * k; drawRow(r); } }
    const o = other(); if (o && F) partner = F.levels(o); teach(dt);
  });
  const third = G.third = { el, tapped, get closed() { return shut; }, set closed(v) { shut = !!v; }, pulse: c => pulse(c ?? tint),
    flash(by, { who = G.me, secs } = {}) { if (typeof who === 'string') who = G[who] ?? G.me; if (!F || !by) return; if (!wait.size) waitAge = 0; note(by, who, secs); waitForced = true; } };
}
